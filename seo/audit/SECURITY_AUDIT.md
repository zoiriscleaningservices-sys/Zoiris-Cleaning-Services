# Security Audit - SEO Command Center & Private Data
**Generated:** 2026-12-29

## Findings at start of this phase
1. `/serp-command-center/` was **publicly reachable** on GitHub Pages; protection was only `noindex` + a `robots.txt` Disallow line (which advertised the path). Not access control.
2. The GitHub repository is **public** (`visibility=public`, verified via the GitHub API). Anything committed - including earlier `data/serp/snapshots.json` and `/seo/audit/*` research files - is publicly readable, and remains in Git history.

## Fixes implemented and verified
| Control | Implementation | Verification |
| :--- | :--- | :--- |
| Dashboard removed from public hosting | Generated into `dist-private/` only; never uploaded to Pages (CI uploads `./dist`) | QA check #12 fails the build if `serp-command-center`, `private-data`, opportunity or competitor files appear in public output; production check (deployment report) |
| robots.txt no longer advertises private paths | generator change | `validate_sitemaps.py` fails if robots.txt mentions private paths |
| Real authentication | Cloudflare Worker verifies Cloudflare Access JWT (RS256 signature via JWKS, `aud`, `iss`, `exp`, `nbf`) for `/serp-command-center/*` **and** `/private-data/*`; **fails closed** (403) if Access is not configured | 29/29 Worker unit tests incl. no token, garbage token, forged signature, expired, wrong audience, wrong issuer, cookie token, fail-closed |
| Underlying JSON / exports protected | Private objects live under the `private/` R2 prefix; public routes map only to `pages/` and `static/`; path traversal rejected | integration test: dashboard + 4 private JSON paths -> 403 without token, 200 with valid token; no private keys under public prefixes |
| No caching of private responses | `Cache-Control: private, no-store`; never written to edge cache | unit test |
| Bulk intelligence kept out of Git | opportunity graph, GSC exports, private shards -> gitignored `.cache/`, `intel/`, `dist-private/` | `git status` / `.gitignore` |

## Remaining owner actions (external)
1. **Create the Cloudflare Access application** (Zero Trust, One-Time PIN to the owner's email) for `www.zoiriscleaningservices.com/serp-command-center/*` and `/private-data/*`, then set `ACCESS_TEAM_DOMAIN` and `ACCESS_AUD` - until then the Worker returns 403 to everyone (safe default).
2. **Repository visibility:** GitHub Pages on the free plan requires a public repo. After moving hosting to Cloudflare, make the repo private (or move `/seo/audit` research CSVs to a private repo). Data already committed stays in history unless history is rewritten.
3. Until Cloudflare hosting is live, the dashboard is viewable only locally (`python -m http.server -d dist-private`).
