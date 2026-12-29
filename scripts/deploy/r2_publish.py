"""
Zoiris R2 static publisher: manifest-diffed, selective upload with delta backups and rollback.

Object layout (consumed by workers/site-router):
  pages/index.html, pages/<route>/index.html, pages/404.html      pre-rendered HTML (one object per page)
  static/<path>                                                    shared assets + root files (assets, images, sitemaps, robots.txt ...)
  config/redirects.json                                            verified 1-hop 301 map (true HTTP 301 at the edge)
  private/<path>                                                   dashboard + private data (served only after Access JWT verification)
  manifests/current.json                                           {key: sha256} of the live release
  manifests/releases/<release_id>.json                             full manifest per release
  backups/<release_id>/<key>                                       previous bytes of every object overwritten or deleted by that release

Rollback restores the backed-up objects for a release and deletes keys the release added, so it costs only the delta.

Storage backends:
  LocalBucket   - a directory that behaves like a bucket (used for staging + automated tests)
  R2Bucket      - Cloudflare R2 S3-compatible API with stdlib AWS SigV4 (requires R2_ACCOUNT_ID, R2_ACCESS_KEY_ID,
                  R2_SECRET_ACCESS_KEY, R2_BUCKET). Not exercised against a live bucket: no credentials available.

Usage:
  python scripts/deploy/r2_publish.py --target local --bucket-dir .cache/r2-staging     # staging publish
  python scripts/deploy/r2_publish.py --target r2 --dry-run                              # plan only
  python scripts/deploy/r2_publish.py --target local --bucket-dir ... --rollback <release_id>
"""
import argparse
import datetime
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(REPO, "dist")
DIST_PRIVATE = os.path.join(REPO, "dist-private")
BUILD_CACHE = os.path.join(REPO, ".build-cache")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8", ".xml": "application/xml; charset=utf-8", ".txt": "text/plain; charset=utf-8",
    ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml",
    ".ico": "image/x-icon", ".woff2": "font/woff2",
}
EXCLUDE_FROM_STATIC = {"_redirects", "_headers", ".nojekyll", "CNAME"}  # GitHub Pages / Netlify-only artefacts


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------------ storage backends
class LocalBucket:
    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def _p(self, key):
        if ".." in key.split("/"):
            raise ValueError("bad key")
        return os.path.join(self.root, *key.split("/"))

    def get(self, key):
        p = self._p(key)
        return open(p, "rb").read() if os.path.exists(p) else None

    def put(self, key, data, content_type=None):
        p = self._p(key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)

    def delete(self, key):
        p = self._p(key)
        if os.path.exists(p):
            os.remove(p)


class R2Bucket:
    """Minimal S3-compatible client for Cloudflare R2 using AWS Signature Version 4 (stdlib only)."""

    def __init__(self, account_id, access_key, secret_key, bucket, region="auto"):
        self.host = f"{account_id}.r2.cloudflarestorage.com"
        self.ak, self.sk, self.bucket, self.region = access_key, secret_key, bucket, region

    def _request(self, method, key, data=b"", content_type=None):
        path = "/" + self.bucket + "/" + urllib.parse.quote(key, safe="/-_.~")
        headers = {"Content-Type": content_type} if content_type else {}
        signed = sign_v4(method, self.host, path, "", headers, data, self.ak, self.sk, self.region, "s3",
                         datetime.datetime.now(datetime.timezone.utc))
        req = urllib.request.Request(f"https://{self.host}{path}", data=data if method == "PUT" else None, method=method, headers=signed)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return 404, b""
                if e.code < 500 or attempt == 3:
                    raise
            except urllib.error.URLError:
                if attempt == 3:
                    raise
            time.sleep(2 ** attempt)

    def get(self, key):
        status, body = self._request("GET", key)
        return None if status == 404 else body

    def put(self, key, data, content_type=None):
        self._request("PUT", key, data, content_type)

    def delete(self, key):
        self._request("DELETE", key)


def sign_v4(method, host, canonical_uri, query, headers, payload, access_key, secret_key, region, service, now):
    """AWS SigV4 (header auth). Returns the full header dict to send."""
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    datestamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(payload or b"").hexdigest()
    hdrs = {k.lower(): str(v).strip() for k, v in headers.items()}
    hdrs["host"] = host
    hdrs["x-amz-date"] = amz_date
    if service == "s3":
        hdrs["x-amz-content-sha256"] = payload_hash
    signed_headers = ";".join(sorted(hdrs))
    canonical_headers = "".join(f"{k}:{hdrs[k]}\n" for k in sorted(hdrs))
    canonical_request = "\n".join([method, canonical_uri, query, canonical_headers, signed_headers, payload_hash])
    scope = f"{datestamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical_request.encode()).hexdigest()])

    def hm(k, m):
        return hmac.new(k, m.encode(), hashlib.sha256).digest()

    k = hm(hm(hm(hm(("AWS4" + secret_key).encode(), datestamp), region), service), "aws4_request")
    signature = hmac.new(k, string_to_sign.encode(), hashlib.sha256).hexdigest()
    out = {k2: v for k2, v in hdrs.items() if k2 != "host"}
    out["Authorization"] = f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, SignedHeaders={signed_headers}, Signature={signature}"
    out["_canonical_request"] = canonical_request  # exposed for tests; stripped before sending
    out.pop("_canonical_request")
    return out


# ------------------------------------------------------------------ release planning
def desired_objects(dist=DIST, dist_private=DIST_PRIVATE, include_private=True):
    """Map the build output to R2 keys. Redirect stub HTML is NOT uploaded (the Worker returns real 301s)."""
    manifest = {}
    mpath = os.path.join(BUILD_CACHE, "build_manifest.json")
    kinds = json.load(open(mpath, encoding="utf-8"))["files"] if os.path.exists(mpath) else {}
    objs = {}
    for root, _, files in os.walk(dist):
        for fn in files:
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, dist).replace(os.sep, "/")
            if rel in EXCLUDE_FROM_STATIC:
                continue
            kind = kinds.get(rel, {}).get("kind", "")
            if kind == "redirect":
                continue
            if rel == "index.html" or rel.endswith("/index.html") or rel == "404.html":
                key = "pages/" + rel
            else:
                key = "static/" + rel
            objs[key] = p
    redirects_path = os.path.join(BUILD_CACHE, "worker_redirects.json")
    if os.path.exists(redirects_path):
        objs["config/redirects.json"] = redirects_path
    if include_private and os.path.isdir(dist_private):
        for root, _, files in os.walk(dist_private):
            for fn in files:
                p = os.path.join(root, fn)
                objs["private/" + os.path.relpath(p, dist_private).replace(os.sep, "/")] = p
    for k, p in objs.items():
        manifest[k] = sha256(open(p, "rb").read())
    return objs, manifest


def publish(bucket, dry_run=False, include_private=True, workers=8, release_id=None):
    t0 = time.perf_counter()
    objs, manifest = desired_objects(include_private=include_private)
    raw = bucket.get("manifests/current.json")
    current = json.loads(raw) if raw else {}
    to_put = sorted(k for k, h in manifest.items() if current.get(k) != h)
    to_delete = sorted(k for k in current if k not in manifest)
    release_id = release_id or datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    plan = {"release_id": release_id, "objects_total": len(manifest), "upload": len(to_put), "delete": len(to_delete),
            "unchanged": len(manifest) - len(to_put)}
    if dry_run:
        plan["dry_run"] = True
        return plan

    # Delta backup of everything this release overwrites or deletes (enables rollback).
    added = []
    for k in to_put + to_delete:
        prev = bucket.get(k) if k in current else None
        if prev is not None:
            bucket.put(f"backups/{release_id}/{k}", prev)
        elif k in to_put:
            added.append(k)

    def up(k):
        data = open(objs[k], "rb").read()
        if sha256(data) != manifest[k]:
            raise RuntimeError(f"content changed during publish: {k}")
        bucket.put(k, data, CONTENT_TYPES.get(os.path.splitext(k)[1], "application/octet-stream"))
        return k

    # Pages/assets first, config + manifest last so the Worker never sees a manifest pointing to missing objects.
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(up, [k for k in to_put if not k.startswith("config/")]))
    for k in to_put:
        if k.startswith("config/"):
            up(k)
    for k in to_delete:
        bucket.delete(k)
    release = {"release_id": release_id, "previous": raw.decode() if raw else "{}", "added": added,
               "changed_or_deleted": [k for k in to_put + to_delete if k not in added], "manifest": manifest}
    bucket.put(f"manifests/releases/{release_id}.json", json.dumps(release).encode())
    bucket.put("manifests/current.json", json.dumps(manifest, sort_keys=True).encode())
    plan["seconds"] = round(time.perf_counter() - t0, 2)
    return plan


def rollback(bucket, release_id):
    raw = bucket.get(f"manifests/releases/{release_id}.json")
    if not raw:
        raise SystemExit(f"Unknown release {release_id}")
    rel = json.loads(raw)
    restored = 0
    for k in rel["changed_or_deleted"]:
        prev = bucket.get(f"backups/{release_id}/{k}")
        if prev is not None:
            bucket.put(k, prev)
            restored += 1
    for k in rel["added"]:
        bucket.delete(k)
    bucket.put("manifests/current.json", rel["previous"].encode())
    return {"rolled_back": release_id, "restored": restored, "removed_added": len(rel["added"])}


def bucket_from_args(a):
    if a.target == "local":
        return LocalBucket(a.bucket_dir)
    need = ["R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET"]
    missing = [n for n in need if not os.environ.get(n)]
    if missing:
        raise SystemExit(f"BLOCKED: missing Cloudflare R2 credentials {missing}. Production upload requires owner-provided R2 API token.")
    return R2Bucket(os.environ["R2_ACCOUNT_ID"], os.environ["R2_ACCESS_KEY_ID"], os.environ["R2_SECRET_ACCESS_KEY"], os.environ["R2_BUCKET"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=["local", "r2"], default="local")
    ap.add_argument("--bucket-dir", default=os.path.join(REPO, ".cache", "r2-staging"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-private", action="store_true")
    ap.add_argument("--rollback")
    a = ap.parse_args()
    b = bucket_from_args(a)
    if a.rollback:
        print(json.dumps(rollback(b, a.rollback)))
    else:
        print(json.dumps(publish(b, dry_run=a.dry_run, include_private=not a.no_private)))
