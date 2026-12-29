# Cloudflare R2 + Worker Deployment Report
**Generated:** 2026-12-29

## Status
- **Implemented and tested locally:** R2 publisher (`scripts/deploy/r2_publish.py`), Worker (`workers/site-router/`), staging workflow (`.github/workflows/cloudflare-deploy.yml`, manual dispatch only).
- **Not deployed to Cloudflare:** no Cloudflare account credentials exist in this environment, and DNS/billing changes require owner authorization. Production remains on GitHub Pages (deployed by the existing workflow).

## Object layout
`pages/index.html`, `pages/<route>/index.html`, `pages/404.html` · `static/...` shared assets & root files · `config/redirects.json` (179 verified 301s) · `private/...` dashboard + shards · `manifests/current.json`, `manifests/releases/<id>.json` · `backups/<id>/...`

## Worker behaviour (all unit/integration tested)
Clean URL -> object mapping; trailing-slash and double-slash 301 normalization; apex/http -> `https://www` single-hop 301; true HTTP 301 for legacy redirects (GitHub Pages can only do meta refresh); real 404 status with the 404 page; correct content types; ETag/304; HEAD; 405 for other methods; edge caching of public HTML (MISS -> HIT without R2 read), never for private responses; Access-JWT protection for private prefixes.

## Publisher behaviour (tested)
- Manifest diff -> uploads only changed objects (republish of unchanged build: 0 uploads; one changed page: 1 upload).
- Delta backups of every overwritten/deleted object -> `rollback <release_id>` restores exact previous bytes and manifest (tested).
- Redirect stub HTML is not uploaded as pages; GitHub-only artefacts (`_redirects`, `_headers`, `CNAME`, `.nojekyll`) excluded.
- SigV4 signing implementation matches the AWS published test vector. Live R2 calls have **not** been exercised (no credentials).

## Staging results
Local R2-compatible bucket publish: 447 objects; Worker integration over the real build: 11/11 (every sitemap URL 200 + self-canonical + one H1; all 179 redirects single 301 to live 200 pages; coverage-gated and legacy URLs 404; private data 403 without / 200 with Access token).

## Owner-authorized migration steps
1. Create R2 buckets `zoiris-site-staging`, `zoiris-site-production` and an R2 API token; add secrets `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and variables `R2_BUCKET_*`, `ACCESS_TEAM_DOMAIN`, `ACCESS_AUD`.
2. Run "Cloudflare R2 + Worker Deployment" with `staging`; test `*.workers.dev`.
3. Add the zone to Cloudflare (nameserver change = owner decision), enable the Worker routes in `wrangler.toml`, run with `production`.
4. Keep GitHub Pages as rollback until production is verified.
