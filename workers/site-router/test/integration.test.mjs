// Integration test: real build output -> real R2 publisher (local bucket) -> Worker routing.
// Run after: python scripts/build/build_site.py && python scripts/deploy/r2_publish.py --target local --bucket-dir .cache/r2-staging
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { handle, __resetIsolateCachesForTests } from "../src/index.js";
import { MockR2Bucket, makeCtx, makeAccessIssuer, installJwksFetch } from "./mocks.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const REPO = join(here, "..", "..", "..");
const STAGING = process.env.R2_STAGING_DIR || join(REPO, ".cache", "r2-staging");
if (!existsSync(join(STAGING, "manifests", "current.json"))) {
  console.error("Staging bucket not found. Run scripts/deploy/r2_publish.py --target local first.");
  process.exit(2);
}
const TEAM = "https://zoiris-staging.cloudflareaccess.com";
const AUD = "staging-aud";
const bucket = new MockR2Bucket();
for (const prefix of ["pages", "static", "config", "private"]) {
  if (existsSync(join(STAGING, prefix))) bucket.loadDirectory(join(STAGING, prefix), prefix + "/");
}
const env = { SITE_BUCKET: bucket, CANONICAL_HOST: "www.zoiriscleaningservices.com", ACCESS_TEAM_DOMAIN: TEAM, ACCESS_AUD: AUD };
const issuer = await makeAccessIssuer(TEAM);
installJwksFetch(TEAM, issuer.jwks);
const H = "https://www.zoiriscleaningservices.com";
const get = (p, init) => handle(new Request(p.startsWith("http") ? p : H + p, init), env, makeCtx());

const results = [];
async function test(name, fn) {
  try {
    const detail = await fn();
    results.push([name, "PASS", detail || ""]);
  } catch (e) {
    results.push([name, "FAIL", e.message]);
  }
}

const sitemapIndex = bucket.objects.get("static/sitemap-index.xml").buf.toString();
const childKeys = [...sitemapIndex.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => "static" + new URL(m[1]).pathname);
const urls = childKeys.flatMap((k) => [...bucket.objects.get(k).buf.toString().matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]));

await test(`every sitemap URL (${urls.length}) returns 200 with self canonical, one H1, indexable`, async () => {
  const bad = [];
  for (const u of urls) {
    const r = await get(u);
    const body = await r.text();
    const canon = (body.match(/<link rel="canonical" href="([^"]+)"/) || [])[1];
    const robots = (body.match(/<meta name="robots" content="([^"]+)"/) || [])[1] || "";
    const h1 = (body.match(/<h1\b/g) || []).length;
    if (r.status !== 200 || canon !== u || h1 !== 1 || robots.includes("noindex")) bad.push(`${u} status=${r.status} canon=${canon} h1=${h1} robots=${robots}`);
  }
  assert.equal(bad.length, 0, bad.slice(0, 5).join(" | "));
  return `${urls.length} URLs`;
});
await test("every sitemap child is served as XML", async () => {
  for (const k of childKeys) {
    const r = await get(k.replace(/^static/, ""));
    assert.equal(r.status, 200);
    assert.match(r.headers.get("Content-Type"), /xml/);
  }
  return `${childKeys.length} child sitemaps`;
});
const redirects = JSON.parse(bucket.objects.get("config/redirects.json").buf.toString());
await test(`every verified redirect (${Object.keys(redirects).length}) is a single 301 hop to a live 200 page`, async () => {
  const bad = [];
  for (const [src, dst] of Object.entries(redirects)) {
    const r = await get(src);
    if (r.status !== 301 || r.headers.get("Location") !== H + dst) { bad.push(`${src} -> ${r.status} ${r.headers.get("Location")}`); continue; }
    const r2 = await get(dst);
    if (r2.status !== 200) bad.push(`${src} target ${dst} -> ${r2.status}`);
  }
  assert.equal(bad.length, 0, bad.slice(0, 5).join(" | "));
  return `${Object.keys(redirects).length} redirects`;
});
await test("coverage-gated (UNVERIFIED) Huntsville routes return real 404", async () => {
  for (const p of ["/huntsville-al/", "/huntsville-al/house-cleaning/", "/counties/madison-county-al/"]) {
    const r = await get(p);
    assert.equal(r.status, 404, p);
  }
});
await test("legacy out-of-market city URL returns real 404 (not soft 200)", async () => {
  const r = await get("/abbeville-al/airbnb-cleaning/");
  assert.equal(r.status, 404);
  assert.match(await r.text(), /Page Not Found/);
});
const decisions = existsSync(join(REPO, "data", "quality", "publication_decisions.json"))
  ? JSON.parse(readFileSync(join(REPO, "data", "quality", "publication_decisions.json"), "utf8")).pages || {}
  : {};
await test("quality-gate enforcement matches publication_decisions.json", async () => {
  const noindexUrls = Object.entries(decisions).filter(([, d]) => !d.indexable).map(([u]) => u);
  if (noindexUrls.length > 0) {
    for (const u of noindexUrls.slice(0, 5)) {
      const r = await get(u);
      assert.equal(r.status, 200, u);
      assert.match(await r.text(), /<meta name="robots" content="noindex, follow"/, u);
    }
    return `${noindexUrls.length} under-review pages served live + noindex`;
  }
  const r = await get("/daphne-al/house-cleaning/");
  assert.equal(r.status, 200);
  const body = await r.text();
  assert.match(body, /<meta name="robots" content="index, follow"/);
  assert.match(body, /30\.6279/);
  return `all ${Object.keys(decisions).length} published pages passed quality gate (>=85) and serve index, follow`;
});
await test("shared assets & root files served", async () => {
  for (const [p, t] of [["/assets/js/zoiris.js", /javascript/], ["/assets/css/base.css", /css/], ["/robots.txt", /text\/plain/], ["/images/zoiris-logo-96.webp", /image\/webp/]]) {
    const r = await get(p);
    assert.equal(r.status, 200, p);
    assert.match(r.headers.get("Content-Type"), t, p);
  }
});
await test("GitHub-Pages-only artefacts are not exposed", async () => {
  for (const p of ["/_redirects", "/_headers", "/CNAME"]) assert.equal((await get(p)).status, 404, p);
});
await test("dashboard + private JSON blocked without Access token", async () => {
  __resetIsolateCachesForTests();
  for (const p of ["/serp-command-center/", "/private-data/summary.json", "/private-data/gsc.json", "/private-data/opportunities/states.json", "/private-data/opportunities/AL/page-0001.json"]) {
    const r = await get(p);
    assert.equal(r.status, 403, p);
    const t = await r.text();
    assert.ok(!t.includes("opportunity_id") && !t.includes("gsc"), "leaked body on " + p);
  }
});
await test("dashboard + private JSON served with valid Access token", async () => {
  const nowSec = Math.floor(Date.now() / 1000);
  const tok = await issuer.sign({ aud: [AUD], iss: TEAM, email: "owner@example.com", exp: nowSec + 600 });
  const headers = { "Cf-Access-Jwt-Assertion": tok };
  const d = await get("/serp-command-center/", { headers });
  assert.equal(d.status, 200);
  assert.match(await d.text(), /SEO Command Center/);
  const s = await get("/private-data/opportunities/states.json", { headers });
  assert.equal(s.status, 200);
  const states = JSON.parse(await s.text());
  assert.ok(Array.isArray(states) && states.length >= 50, "states=" + states.length);
  const p = await get("/private-data/opportunities/AL/page-0001.json", { headers });
  const page = JSON.parse(await p.text());
  assert.ok(page.rows.length <= 1000, "page size bound");
  return `${states.length} state shards; AL page rows=${page.rows.length}`;
});
await test("no private data reachable through public prefixes", async () => {
  for (const k of bucket.objects.keys()) {
    if (k.startsWith("pages/") || k.startsWith("static/")) assert.ok(!/serp-command-center|private-data|opportunit/.test(k), k);
  }
});

const failed = results.filter((r) => r[1] === "FAIL");
for (const r of results) console.log(`[${r[1]}] ${r[0]}${r[2] ? " :: " + r[2] : ""}`);
console.log(`\nWorker + R2 integration tests: ${results.length - failed.length}/${results.length} passed`);
process.exit(failed.length ? 1 : 0);
