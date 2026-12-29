// Shared in-memory mocks for Cloudflare R2, Cache API, and Access JWKS (Node 18+ runtime).
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { createHash, webcrypto } from "node:crypto";

if (!globalThis.crypto) globalThis.crypto = webcrypto;

export class MockR2Bucket {
  constructor() {
    this.objects = new Map();
    this.gets = 0;
  }
  put(key, data) {
    const buf = typeof data === "string" ? Buffer.from(data) : Buffer.from(data);
    const etag = createHash("md5").update(buf).digest("hex");
    this.objects.set(key, { buf, etag });
  }
  async head(key) {
    const o = this.objects.get(key);
    return o ? { key, httpEtag: `"${o.etag}"`, size: o.buf.length } : null;
  }
  async get(key, opts) {
    this.gets++;
    const o = this.objects.get(key);
    if (!o) return null;
    const httpEtag = `"${o.etag}"`;
    const inm = opts && opts.onlyIf && opts.onlyIf.get ? opts.onlyIf.get("If-None-Match") : null;
    if (inm && inm === httpEtag) return { key, httpEtag }; // R2Object without body
    return {
      key,
      httpEtag,
      body: new Blob([o.buf]).stream(),
      text: async () => o.buf.toString("utf-8"),
    };
  }
  loadDirectory(rootDir, keyPrefix) {
    const walk = (d) => {
      for (const name of readdirSync(d)) {
        const p = join(d, name);
        if (statSync(p).isDirectory()) walk(p);
        else this.put(keyPrefix + relative(rootDir, p).split(sep).join("/"), readFileSync(p));
      }
    };
    walk(rootDir);
  }
}

export class MockCache {
  constructor() {
    this.store = new Map();
  }
  async match(req) {
    const r = this.store.get(req.url);
    return r ? r.clone() : undefined;
  }
  async put(req, res) {
    const body = await res.arrayBuffer();
    this.store.set(req.url, new Response(body, { status: res.status, headers: res.headers }));
  }
}

export function makeCtx() {
  const pending = [];
  return { waitUntil: (p) => pending.push(p), flush: () => Promise.all(pending) };
}

function b64url(bytes) {
  return Buffer.from(bytes).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export async function makeAccessIssuer(team, kid = "test-kid-1") {
  const kp = await crypto.subtle.generateKey(
    { name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" },
    true,
    ["sign", "verify"]
  );
  const jwk = await crypto.subtle.exportKey("jwk", kp.publicKey);
  jwk.kid = kid;
  jwk.alg = "RS256";
  jwk.use = "sig";
  async function sign(payload, overrideKey) {
    const header = { alg: "RS256", kid, typ: "JWT" };
    const h = b64url(Buffer.from(JSON.stringify(header)));
    const p = b64url(Buffer.from(JSON.stringify(payload)));
    const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", overrideKey || kp.privateKey, new TextEncoder().encode(`${h}.${p}`));
    return `${h}.${p}.${b64url(new Uint8Array(sig))}`;
  }
  return { jwks: { keys: [jwk] }, sign, team };
}

export function installJwksFetch(team, jwks) {
  globalThis.fetch = async (url) => {
    if (String(url) === `${team}/cdn-cgi/access/certs`) {
      return new Response(JSON.stringify(jwks), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    return new Response("unexpected fetch", { status: 599 });
  };
}
