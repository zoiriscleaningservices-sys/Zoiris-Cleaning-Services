// Unit tests for the Zoiris edge router. Run: node workers/site-router/test/router.test.mjs
import assert from "node:assert/strict";
import { handle, normalizePath, publicKeyFor, __resetIsolateCachesForTests } from "../src/index.js";
import { MockR2Bucket, MockCache, makeCtx, makeAccessIssuer, installJwksFetch } from "./mocks.mjs";

const TEAM = "https://zoiris-test.cloudflareaccess.com";
const AUD = "test-aud-123";
const results = [];
async function test(name, fn) {
  try {
    await fn();
    results.push([name, "PASS"]);
  } catch (e) {
    results.push([name, "FAIL", e.message]);
  }
}

function freshEnv(extra = {}) {
  const b = new MockR2Bucket();
  b.put("pages/index.html", "<!DOCTYPE html><title>Home</title><h1>Cleaning Services in Mobile, AL</h1>");
  b.put("pages/mobile-al/house-cleaning/index.html", "<!DOCTYPE html><title>House</title><h1>House Cleaning</h1>");
  b.put("pages/daphne-al/index.html", "<!DOCTYPE html><title>Daphne</title>");
  b.put("pages/404.html", "<!DOCTYPE html><title>Page Not Found (404)</title>");
  b.put("static/assets/css/base.css", "body{color:#000}");
  b.put("static/sitemap-index.xml", "<?xml version=\"1.0\"?><sitemapindex/>");
  b.put("config/redirects.json", JSON.stringify({ "/daphne/": "/daphne-al/" }));
  b.put("private/serp-command-center/index.html", "<!DOCTYPE html><title>Private SERP Command Center</title>");
  b.put("private/private-data/opportunities/AL/page-0001.json", JSON.stringify({ secret: "internal-seo-data" }));
  return { SITE_BUCKET: b, CANONICAL_HOST: "www.zoiriscleaningservices.com", ACCESS_TEAM_DOMAIN: TEAM, ACCESS_AUD: AUD, ...extra };
}
const req = (path, init = {}, host = "https://www.zoiriscleaningservices.com") => new Request(host + path, init);

const issuer = await makeAccessIssuer(TEAM);
const attacker = await makeAccessIssuer(TEAM, "test-kid-1"); // same kid, different private key
installJwksFetch(TEAM, issuer.jwks);
const nowSec = Math.floor(Date.now() / 1000);
const goodClaims = { aud: [AUD], iss: TEAM, email: "owner@example.com", exp: nowSec + 3600, iat: nowSec };

await test("normalizePath rejects traversal and collapses slashes", () => {
  assert.equal(normalizePath("/a//b/"), "/a/b/");
  assert.equal(normalizePath("/a/../b/"), null);
  assert.equal(normalizePath("/%2e%2e/private/"), null);
  assert.equal(normalizePath("/"), "/");
});
await test("publicKeyFor never maps into private/ prefix", () => {
  assert.equal(publicKeyFor("/private/serp-command-center/index.html"), "static/private/serp-command-center/index.html");
  assert.equal(publicKeyFor("/mobile-al/"), "pages/mobile-al/index.html");
});
await test("GET / serves prebuilt HTML 200", async () => {
  const r = await handle(req("/"), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.match(r.headers.get("Content-Type"), /text\/html/);
  assert.match(await r.text(), /Cleaning Services in Mobile, AL/);
  assert.match(r.headers.get("Cache-Control"), /s-maxage=3600/);
});
await test("Nested page served from pages/<route>/index.html", async () => {
  const r = await handle(req("/mobile-al/house-cleaning/"), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.match(await r.text(), /House Cleaning/);
});
await test("Missing trailing slash -> single 301 to slash form", async () => {
  const r = await handle(req("/mobile-al/house-cleaning"), freshEnv(), makeCtx());
  assert.equal(r.status, 301);
  assert.equal(r.headers.get("Location"), "https://www.zoiriscleaningservices.com/mobile-al/house-cleaning/");
});
await test("Double slashes normalized with 301", async () => {
  const r = await handle(req("/mobile-al//house-cleaning/"), freshEnv(), makeCtx());
  assert.equal(r.status, 301);
  assert.equal(r.headers.get("Location"), "https://www.zoiriscleaningservices.com/mobile-al/house-cleaning/");
});
await test("Apex host -> 301 to www canonical", async () => {
  const r = await handle(req("/daphne-al/", {}, "https://zoiriscleaningservices.com"), freshEnv(), makeCtx());
  assert.equal(r.status, 301);
  assert.equal(r.headers.get("Location"), "https://www.zoiriscleaningservices.com/daphne-al/");
});
await test("HTTP -> 301 to HTTPS", async () => {
  const r = await handle(req("/", {}, "http://www.zoiriscleaningservices.com"), freshEnv(), makeCtx());
  assert.equal(r.status, 301);
  assert.equal(r.headers.get("Location"), "https://www.zoiriscleaningservices.com/");
});
await test("Verified legacy redirect returns 301 (true HTTP status)", async () => {
  const r = await handle(req("/daphne/"), freshEnv(), makeCtx());
  assert.equal(r.status, 301);
  assert.equal(r.headers.get("Location"), "https://www.zoiriscleaningservices.com/daphne-al/");
  const r2 = await handle(req("/daphne"), freshEnv(), makeCtx());
  assert.equal(r2.status, 301);
});
await test("Unknown route returns real 404 status with 404 body + noindex", async () => {
  const r = await handle(req("/abbeville-al/airbnb-cleaning/"), freshEnv(), makeCtx());
  assert.equal(r.status, 404);
  assert.match(await r.text(), /Page Not Found/);
  assert.equal(r.headers.get("X-Robots-Tag"), "noindex");
});
await test("Shared asset served with correct type and long cache", async () => {
  const r = await handle(req("/assets/css/base.css"), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.match(r.headers.get("Content-Type"), /text\/css/);
  assert.match(r.headers.get("Cache-Control"), /max-age=86400/);
});
await test("Sitemap served as XML", async () => {
  const r = await handle(req("/sitemap-index.xml"), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.match(r.headers.get("Content-Type"), /application\/xml/);
});
await test("Public route cannot read private objects (static/private/...)", async () => {
  const r = await handle(req("/private/serp-command-center/index.html"), freshEnv(), makeCtx());
  assert.equal(r.status, 404);
});
await test("Encoded traversal into private returns 404", async () => {
  const r = await handle(req("/%2e%2e/private/private-data/opportunities/AL/page-0001.json"), freshEnv(), makeCtx());
  assert.ok([301, 404].includes(r.status), `status ${r.status}`);
  if (r.status === 301) {
    const r2 = await handle(new Request(r.headers.get("Location")), freshEnv(), makeCtx());
    assert.notEqual(r2.status, 200);
  }
});
await test("Dashboard without auth -> 403 no-store", async () => {
  __resetIsolateCachesForTests();
  const r = await handle(req("/serp-command-center/"), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
  assert.equal(r.headers.get("Cache-Control"), "private, no-store");
  assert.doesNotMatch(await r.text(), /Command Center/);
});
await test("Private JSON shard without auth -> 403", async () => {
  const r = await handle(req("/private-data/opportunities/AL/page-0001.json"), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
  assert.doesNotMatch(await r.text(), /internal-seo-data/);
});
await test("Forged token (wrong signing key) -> 403", async () => {
  const forged = await attacker.sign(goodClaims);
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": forged } }), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
  assert.equal(r.headers.get("X-Zoiris-Auth"), "bad-signature");
});
await test("Garbage token -> 403", async () => {
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": "abc.def.ghi" } }), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
});
await test("Expired token -> 403", async () => {
  const t = await issuer.sign({ ...goodClaims, exp: nowSec - 10 });
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": t } }), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
  assert.equal(r.headers.get("X-Zoiris-Auth"), "expired");
});
await test("Wrong audience -> 403", async () => {
  const t = await issuer.sign({ ...goodClaims, aud: ["some-other-app"] });
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": t } }), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
  assert.equal(r.headers.get("X-Zoiris-Auth"), "bad-audience");
});
await test("Wrong issuer -> 403", async () => {
  const t = await issuer.sign({ ...goodClaims, iss: "https://evil.cloudflareaccess.com" });
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": t } }), freshEnv(), makeCtx());
  assert.equal(r.status, 403);
});
await test("Valid Access token -> dashboard 200, private no-store, noindex", async () => {
  const t = await issuer.sign(goodClaims);
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": t } }), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("Cache-Control"), "private, no-store");
  assert.equal(r.headers.get("X-Robots-Tag"), "noindex, nofollow, noarchive");
  assert.match(await r.text(), /Private SERP Command Center/);
});
await test("Valid token via CF_Authorization cookie -> private JSON 200", async () => {
  const t = await issuer.sign(goodClaims);
  const r = await handle(req("/private-data/opportunities/AL/page-0001.json", { headers: { Cookie: `foo=1; CF_Authorization=${t}` } }), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.match(await r.text(), /internal-seo-data/);
});
await test("Access NOT configured -> fail closed 403 even with token", async () => {
  const t = await issuer.sign(goodClaims);
  const env = freshEnv({ ACCESS_TEAM_DOMAIN: "", ACCESS_AUD: "" });
  const r = await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": t } }), env, makeCtx());
  assert.equal(r.status, 403);
  assert.equal(r.headers.get("X-Zoiris-Auth"), "access-not-configured");
});
await test("Edge cache MISS then HIT for public HTML", async () => {
  globalThis.caches = { default: new MockCache() };
  const env = freshEnv();
  const ctx = makeCtx();
  const r1 = await handle(req("/daphne-al/"), env, ctx);
  assert.equal(r1.headers.get("X-Zoiris-Cache"), "MISS");
  await r1.text();
  await ctx.flush();
  const getsBefore = env.SITE_BUCKET.gets;
  const r2 = await handle(req("/daphne-al/"), env, makeCtx());
  assert.equal(r2.headers.get("X-Zoiris-Cache"), "HIT");
  assert.equal(env.SITE_BUCKET.gets, getsBefore, "HIT must not read R2");
  delete globalThis.caches;
});
await test("Private responses are never written to edge cache", async () => {
  const cache = new MockCache();
  globalThis.caches = { default: cache };
  const t = await issuer.sign(goodClaims);
  const ctx = makeCtx();
  await handle(req("/serp-command-center/", { headers: { "Cf-Access-Jwt-Assertion": t } }), freshEnv(), ctx);
  await ctx.flush();
  assert.equal([...cache.store.keys()].filter((k) => k.includes("serp-command-center")).length, 0);
  delete globalThis.caches;
});
await test("If-None-Match matching ETag -> 304", async () => {
  const env = freshEnv();
  const r1 = await handle(req("/"), env, makeCtx());
  const etag = r1.headers.get("ETag");
  const r2 = await handle(req("/", { headers: { "If-None-Match": etag } }), env, makeCtx());
  assert.equal(r2.status, 304);
});
await test("HEAD returns headers without body", async () => {
  const r = await handle(req("/", { method: "HEAD" }), freshEnv(), makeCtx());
  assert.equal(r.status, 200);
  assert.equal(r.body, null);
});
await test("POST -> 405", async () => {
  const r = await handle(req("/", { method: "POST", body: "x" }), freshEnv(), makeCtx());
  assert.equal(r.status, 405);
});

const failed = results.filter((r) => r[1] === "FAIL");
for (const r of results) console.log(`[${r[1]}] ${r[0]}${r[2] ? " :: " + r[2] : ""}`);
console.log(`\nWorker unit tests: ${results.length - failed.length}/${results.length} passed`);
process.exit(failed.length ? 1 : 0);
