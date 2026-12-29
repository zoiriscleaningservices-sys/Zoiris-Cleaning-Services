/**
 * Zoiris Cleaning Services — Edge Router (Cloudflare Worker)
 *
 * Serves PRE-RENDERED static HTML from Cloudflare R2. It never renders page content itself.
 *
 * R2 object layout (written by scripts/deploy/r2_publish.py):
 *   pages/index.html                         -> "/"
 *   pages/<route>/index.html                 -> "/<route>/"
 *   pages/404.html                           -> real 404 body
 *   static/<path>                            -> shared assets & root files (/assets/*, /images/*, /sitemaps/*, /robots.txt ...)
 *   config/redirects.json                    -> { "/old/": "/new/" } verified 1-hop 301 map
 *   private/serp-command-center/...          -> private dashboard (Access-protected)
 *   private/private-data/...                 -> private JSON shards (Access-protected)
 *
 * Private routes require a valid Cloudflare Access JWT (RS256, audience + issuer + expiry checked).
 * If Access is not configured the Worker FAILS CLOSED (403).
 */

const PRIVATE_PREFIXES = ["/serp-command-center/", "/private-data/"];

const CONTENT_TYPES = {
  html: "text/html; charset=utf-8",
  css: "text/css; charset=utf-8",
  js: "application/javascript; charset=utf-8",
  mjs: "application/javascript; charset=utf-8",
  json: "application/json; charset=utf-8",
  xml: "application/xml; charset=utf-8",
  txt: "text/plain; charset=utf-8",
  webp: "image/webp",
  png: "image/png",
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  svg: "image/svg+xml",
  ico: "image/x-icon",
  woff2: "font/woff2",
  webmanifest: "application/manifest+json",
};

const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "X-Frame-Options": "SAMEORIGIN",
  "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
  "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
};

// Isolate-level caches (survive across requests within one isolate).
let redirectCache = { loadedAt: 0, map: null };
let jwksCache = { loadedAt: 0, keys: null, team: null };

function extOf(path) {
  const last = path.split("/").pop() || "";
  const i = last.lastIndexOf(".");
  return i > 0 ? last.slice(i + 1).toLowerCase() : "";
}

/** Normalize a request path; returns null for unsafe paths. */
export function normalizePath(rawPath) {
  let p;
  try {
    p = decodeURIComponent(rawPath);
  } catch (_) {
    return null;
  }
  if (p.includes("\0") || p.includes("\\")) return null;
  const parts = [];
  for (const seg of p.split("/")) {
    if (seg === "" || seg === ".") continue;
    if (seg === "..") return null; // never allow traversal
    parts.push(seg);
  }
  const trailing = p.endsWith("/") || parts.length === 0;
  return "/" + parts.join("/") + (trailing && parts.length ? "/" : "");
}

/** Map a normalized public path to an R2 key. Public routes can never resolve into private/. */
export function publicKeyFor(path) {
  if (path === "/") return "pages/index.html";
  if (path.endsWith("/")) return `pages${path}index.html`;
  if (extOf(path)) return `static${path}`;
  return null; // extensionless without slash -> slash redirect candidate
}

function isPrivate(path) {
  return PRIVATE_PREFIXES.some((pre) => path === pre.slice(0, -1) || path.startsWith(pre));
}

function baseHeaders(extra = {}) {
  const h = new Headers(SECURITY_HEADERS);
  for (const [k, v] of Object.entries(extra)) h.set(k, v);
  return h;
}

function cacheControlFor(key, status) {
  if (status === 404) return "public, max-age=60, s-maxage=300";
  if (key.startsWith("pages/")) return "public, max-age=300, s-maxage=3600, stale-while-revalidate=86400";
  if (key.startsWith("static/sitemaps/") || /static\/(sitemap|robots|llms)/.test(key)) return "public, max-age=600, s-maxage=3600";
  return "public, max-age=86400, s-maxage=604800, stale-while-revalidate=86400";
}

async function objectResponse(env, request, key, { status = 200, cacheControl, extraHeaders = {} } = {}) {
  const obj = await env.SITE_BUCKET.get(key, status === 200 ? { onlyIf: request.headers } : undefined);
  if (obj === null) return null;
  const headers = baseHeaders(extraHeaders);
  headers.set("Content-Type", CONTENT_TYPES[extOf(key)] || "application/octet-stream");
  headers.set("Cache-Control", cacheControl || cacheControlFor(key, status));
  if (obj.httpEtag) headers.set("ETag", obj.httpEtag);
  // R2 returns an object without a body when an onlyIf precondition (If-None-Match) matches.
  const notModified = status === 200 && !("body" in obj && obj.body !== undefined && obj.body !== null);
  if (notModified) return new Response(null, { status: 304, headers });
  const body = request.method === "HEAD" ? null : obj.body;
  return new Response(body, { status, headers });
}

async function loadRedirects(env, now) {
  if (redirectCache.map && now - redirectCache.loadedAt < 300_000) return redirectCache.map;
  const obj = await env.SITE_BUCKET.get("config/redirects.json");
  let map = {};
  if (obj) {
    try {
      map = JSON.parse(await obj.text());
    } catch (_) {
      map = {};
    }
  }
  redirectCache = { loadedAt: now, map };
  return map;
}

function redirect(location, status = 301) {
  return new Response(null, { status, headers: baseHeaders({ Location: location, "Cache-Control": "public, max-age=3600" }) });
}

function forbidden(reason) {
  return new Response("403 Forbidden — authentication required.", {
    status: 403,
    headers: baseHeaders({
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "private, no-store",
      "X-Robots-Tag": "noindex, nofollow, noarchive",
      "X-Zoiris-Auth": reason,
    }),
  });
}

// ---------------- Cloudflare Access JWT verification ----------------
function b64urlToBytes(s) {
  const pad = s.length % 4 === 2 ? "==" : s.length % 4 === 3 ? "=" : "";
  const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/") + pad);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function readCookie(header, name) {
  if (!header) return null;
  for (const part of header.split(";")) {
    const [k, ...v] = part.trim().split("=");
    if (k === name) return v.join("=");
  }
  return null;
}

async function getJwks(env, now) {
  const team = env.ACCESS_TEAM_DOMAIN.replace(/\/$/, "");
  if (jwksCache.keys && jwksCache.team === team && now - jwksCache.loadedAt < 3_600_000) return jwksCache.keys;
  const res = await fetch(`${team}/cdn-cgi/access/certs`);
  if (!res.ok) throw new Error(`JWKS fetch failed ${res.status}`);
  const data = await res.json();
  jwksCache = { loadedAt: now, keys: data.keys || [], team };
  return jwksCache.keys;
}

export async function verifyAccessJwt(token, env, now = Date.now()) {
  if (!env.ACCESS_TEAM_DOMAIN || !env.ACCESS_AUD) return { ok: false, reason: "access-not-configured" };
  if (!token) return { ok: false, reason: "missing-token" };
  const parts = token.split(".");
  if (parts.length !== 3) return { ok: false, reason: "malformed-token" };
  let header, payload;
  try {
    header = JSON.parse(new TextDecoder().decode(b64urlToBytes(parts[0])));
    payload = JSON.parse(new TextDecoder().decode(b64urlToBytes(parts[1])));
  } catch (_) {
    return { ok: false, reason: "malformed-token" };
  }
  if (header.alg !== "RS256") return { ok: false, reason: "bad-alg" };
  let keys;
  try {
    keys = await getJwks(env, now);
  } catch (_) {
    return { ok: false, reason: "jwks-unavailable" };
  }
  const jwk = keys.find((k) => k.kid === header.kid);
  if (!jwk) return { ok: false, reason: "unknown-kid" };
  const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  const valid = await crypto.subtle.verify(
    "RSASSA-PKCS1-v1_5",
    key,
    b64urlToBytes(parts[2]),
    new TextEncoder().encode(`${parts[0]}.${parts[1]}`)
  );
  if (!valid) return { ok: false, reason: "bad-signature" };
  const nowSec = Math.floor(now / 1000);
  if (typeof payload.exp !== "number" || payload.exp <= nowSec) return { ok: false, reason: "expired" };
  if (typeof payload.nbf === "number" && payload.nbf > nowSec + 60) return { ok: false, reason: "not-yet-valid" };
  const aud = Array.isArray(payload.aud) ? payload.aud : [payload.aud];
  if (!aud.includes(env.ACCESS_AUD)) return { ok: false, reason: "bad-audience" };
  if (payload.iss !== env.ACCESS_TEAM_DOMAIN.replace(/\/$/, "")) return { ok: false, reason: "bad-issuer" };
  return { ok: true, email: payload.email || "" };
}

// ---------------- Main handler ----------------
export async function handle(request, env, ctx, now = Date.now()) {
  const url = new URL(request.url);
  const canonicalHost = env.CANONICAL_HOST || "www.zoiriscleaningservices.com";

  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("405 Method Not Allowed", { status: 405, headers: baseHeaders({ Allow: "GET, HEAD" }) });
  }

  // Canonical scheme + hostname normalization (single 301 hop).
  if (url.hostname !== canonicalHost || url.protocol !== "https:") {
    if (env.ALLOW_NONCANONICAL_HOST !== "1") {
      return redirect(`https://${canonicalHost}${url.pathname}${url.search}`, 301);
    }
  }

  const path = normalizePath(url.pathname);
  if (path === null) return notFound(env, request);
  if (path !== url.pathname && path !== decodeURIComponent(url.pathname)) {
    return redirect(`https://${canonicalHost}${path}${url.search}`, 301);
  }

  // ---- Private routes: authenticate, never cache ----
  if (isPrivate(path)) {
    const token = request.headers.get("Cf-Access-Jwt-Assertion") || readCookie(request.headers.get("Cookie"), "CF_Authorization");
    const auth = await verifyAccessJwt(token, env, now);
    if (!auth.ok) return forbidden(auth.reason);
    const pkey = `private${path.endsWith("/") ? path + "index.html" : path}`;
    const res = await objectResponse(env, request, pkey, {
      cacheControl: "private, no-store",
      extraHeaders: { "X-Robots-Tag": "noindex, nofollow, noarchive" },
    });
    return res || new Response("Not found", { status: 404, headers: baseHeaders({ "Cache-Control": "private, no-store" }) });
  }

  // ---- Verified 1-hop redirects ----
  const redirects = await loadRedirects(env, now);
  const target = redirects[path] || (path.endsWith("/") ? null : redirects[path + "/"]);
  if (target) return redirect(`https://${canonicalHost}${target}`, 301);

  // ---- Edge cache (public GET only) ----
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const cacheKey = new Request(`https://${canonicalHost}${path}`, { method: "GET" });
  if (cache && request.method === "GET" && !request.headers.get("If-None-Match")) {
    const hit = await cache.match(cacheKey);
    if (hit) {
      const r = new Response(hit.body, hit);
      r.headers.set("X-Zoiris-Cache", "HIT");
      return r;
    }
  }

  const key = publicKeyFor(path);
  let res = null;
  if (key) {
    res = await objectResponse(env, request, key);
  } else {
    // Extensionless path without trailing slash: redirect to the slash form if that page exists.
    const head = await env.SITE_BUCKET.head(`pages${path}/index.html`);
    if (head) return redirect(`https://${canonicalHost}${path}/${url.search}`, 301);
  }
  if (!res) return notFound(env, request);

  if (cache && request.method === "GET" && res.status === 200) {
    res.headers.set("X-Zoiris-Cache", "MISS");
    ctx && ctx.waitUntil && ctx.waitUntil(cache.put(cacheKey, res.clone()));
  }
  return res;
}

async function notFound(env, request) {
  const res = await objectResponse(env, request, "pages/404.html", {
    status: 404,
    extraHeaders: { "X-Robots-Tag": "noindex" },
  });
  return res || new Response("404 Not Found", { status: 404, headers: baseHeaders({ "Content-Type": "text/plain; charset=utf-8" }) });
}

export function __resetIsolateCachesForTests() {
  redirectCache = { loadedAt: 0, map: null };
  jwksCache = { loadedAt: 0, keys: null, team: null };
}

export default {
  async fetch(request, env, ctx) {
    try {
      return await handle(request, env, ctx);
    } catch (err) {
      return new Response("500 Internal Server Error", { status: 500, headers: baseHeaders({ "Cache-Control": "no-store" }) });
    }
  },
};
