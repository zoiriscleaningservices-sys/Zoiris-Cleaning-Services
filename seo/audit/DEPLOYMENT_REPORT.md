# Static Architecture, CI/CD & Commercial Hosting Evaluation Report

## 1. Repository & Build Architecture Transformation

| Metric | Previous State (`HEAD = dce2a665e90`) | Reconstructed Architecture |
| :--- | :--- | :--- |
| **Files in Git `main`** | **88,172** (`87,684` HTML stubs + `156` compiled Next.js HTML + `332` assets; **0 source files**) | **~235 clean source, data, audit, asset & script files** (`0` generated HTML files tracked in `main`!) |
| **Static Build Time** | Unreproducible (Next.js source was missing from repo) | **< 2.0 seconds** via zero-dependency Python 3 (`python scripts/build/build_site.py`) |
| **Client-Side JS Weight** | `~2,210 KB` across 42 Next.js/React/MapLibre chunks | **~10 KB** single progressive-enhancement `/assets/js/zoiris.js` |
| **CI/CD Quality Gate** | None (broken stubs & `404.html` bug shipped directly to production) | `.github/workflows/deploy.yml` runs `build_site.py` -> `validate_sitemaps.py` -> `seo_qa_gate.py` (25 checks) -> deploys `/dist` |

### Clean Source Directory Layout
- `/data/business.json` — Single verified business source of truth
- `/data/services/*.json` — 14 structured service definitions (inclusions, exclusions, process, expectations, FAQs)
- `/data/locations/*.json` — 20 structured location definitions (19 verified Mobile/Baldwin hubs + 1 `noindex` Huntsville inquiry config)
- `/data/serp/snapshots.json` — Timestamped per-location SERP & Local Pack observations + GSC baseline for the Private SERP Command Center
- `/content/resources/*.json` — 5 comprehensive Gulf Coast cleaning guides
- `/content/case-studies/*.json` — Verified Google Review client walkthrough vignettes
- `/src/templates/` & `/src/components/` — Reusable HTML templates and UI components
- `/public/` — Static WebP imagery, self-hosted Woff2 fonts, compiled CSS, vanilla JS, `CNAME`, verification keys
- `/scripts/build/`, `/scripts/seo/`, `/scripts/validation/` — Deterministic generator, sitemap builder, SERP Command Center builder, and 25-point QA suite

---

## 2. Commercial Production Hosting Evaluation (GitHub Pages vs. Commercial Edge CDNs)

Per Phase 6 requirements, we evaluated GitHub Pages against commercial static edge platforms for `zoiriscleaningservices.com`:

| Capability | GitHub Pages (Current Host) | Cloudflare Pages (Recommended Upgrade) | Netlify | Vercel |
| :--- | :--- | :--- | :--- | :--- |
| **Server-Side HTTP `301` & `410` Redirects** | **No** — only HTML `<meta http-equiv="refresh">` (HTTP 200) | **Yes** — native `_redirects` (`2,000+` static + wildcard rules at edge) | **Yes** — native `_redirects` & `netlify.toml` | **Yes** — `vercel.json` redirects |
| **Custom Security & Cache Headers (`_headers`)** | **No** (fixed 10-min `max-age=600` cache) | **Yes** — immutable `1-year` asset cache + CSP/HSTS headers via `_headers` | **Yes** — `_headers` support | **Yes** — `vercel.json` headers |
| **Commercial Usage Terms** | Intended primarily for developer/project sites; soft 100 GB/mo bandwidth limit | **Commercial-ready** on Free & Pro tiers; unmetered static bandwidth across 300+ edge PoPs | Commercial-ready (100 GB free / Pro $19/mo) | **Pro plan ($20/mo) required** for commercial business websites (Hobby is non-commercial only) |
| **Private Dashboard Access Control** | Public obscurity + `noindex` / `robots.txt` only | **Cloudflare Zero Trust Access (Free up to 50 users)** can gate `/serp-command-center/*` behind Google/email OTP login! | Password protection on Pro tier | Deployment protection on Pro tier |
| **Gulf Coast Edge TTFB (Atlanta / Miami / Dallas PoPs)** | ~85–120 ms (Fastly CDN, 10-min TTL) | **~15–35 ms** | ~35–65 ms | ~30–60 ms |

### Engineering Recommendation
1. **Immediate Zero-Downtime Deployment Today:** Deploy `/dist` seamlessly via **GitHub Actions Pages workflow** (`.github/workflows/deploy.yml`) so `https://www.zoiriscleaningservices.com/` receives every technical, content, schema, sitemap, conversion, and redirect fix immediately without changing DNS records.
2. **Ready-to-Activate Cloudflare Pages Migration Artifacts Included:** `build_site.py` automatically generates production-ready `/dist/_redirects` (true HTTP `301` rules for all `204` legacy routes) and `/dist/_headers` (immutable asset caching + `X-Robots-Tag: noindex, nofollow` on `/serp-command-center/*` and `/huntsville-al/*`). Connecting the GitHub repo to **Cloudflare Pages** (build command: `python3 scripts/build/build_site.py`, output dir: `dist`) upgrades all redirects to true edge HTTP `301`s and lets you lock `/serp-command-center/` behind Cloudflare Access email authentication at $0/month.


---

## 3. 100K-Platform Phase — Production Deployment & Verification (2026-12-29)

| Item | Result |
|---|---|
| Security hotfix commit `17bb79c` | Deployed via GitHub Actions (run #3 succeeded) |
| Platform commit `8047f4e` | Deployed (run #4: build-and-validate 52 s, deploy succeeded) |
| `/serp-command-center/`, `/private-data/summary.json` | 404 in production (not in public artifact) |
| `/huntsville-al/*`, Madison County hub | 404 (coverage gate) |
| `robots.txt` + `sitemap-index.xml` | Correct; 5 child sitemaps, 61 canonical indexable URLs |
| `/daphne-al/house-cleaning/` (under review) | `noindex, follow`, not in sitemaps |
| `/`, `/grand-bay-al/` | Indexable, self-canonical |
| Quote form | 1 LeadConnector iframe (`m3o0woPsEENXRbsLsiGM`) per page; no duplicate IDs |
| Mobile 390 px | No horizontal overflow |
| Search Console | `sitemap-index.xml` resubmitted — Success; child sitemaps pending fetch |

### Defect found in production and fixed
- **Mobile CTA bar** rendered as a stacked, transparent 197 px block because 47 Tailwind utility classes used by new templates were absent from the purged legacy CSS. Fixed with a utility shim in `public/assets/css/zoiris-enhancements.css`; a new QA step (`check_css_classes.py`) now fails the build if any template class is missing from shipped CSS.
- **27 empty `id=""` attributes** → stripped at build (0 remaining).

### Not verifiable in this environment
- GA4 delivery (no Measurement ID configured: `data/business.json → ga4MeasurementId` is empty).
- Cloudflare R2/Worker production (no credentials, no DNS authorization) — fully tested against a local R2-compatible bucket instead.

### Re-verification after fixes (commits `db8ae55`, `6bd7071`)
| Check | Result |
|---|---|
| CI run #5 (`db8ae55`) | build-and-validate ✅ 47 s, deploy ✅ |
| CI run #6 (`6bd7071`) | build-and-validate ✅ 48 s, deploy ✅ |
| First mobile re-check | Still stacked — cause: browser reused cached `zoiris-enhancements.css` (GitHub Pages `max-age=600`, unversioned name). Fix: build now appends content-hash `?v=` to shared CSS/JS. |
| Mobile CTA bar 390×844, `/` and `/mobile-al/house-cleaning/` | **Fixed**: 375×65 px, 4 buttons in one row (each 81.75×44 px), solid dark background, readable text, no overflow |
| Stylesheet links | `/assets/css/base.css?v=d553ad4dcd`, `/assets/css/zoiris-enhancements.css?v=6c5fd4a35c` |
| "Dark box" over quote form | **Not a site defect** — the verification browser masks every cross-origin iframe (LeadConnector, Google Maps, YouTube on w3schools all render as the same navy box). The form URL loaded directly renders correctly (Name, Phone, Email, Turnstile, consent, Submit). A light canvas behind the iframe was added defensively. |

### Final 149-Page Upgrade & Post-Fix PageSpeed Verification (commit `459f0d0`, CI Run `#8`)
| Check | Result |
|---|---|
| CI Run `#8` (`459f0d0`) | `build-and-validate` ✅ 57 s, `deploy` ✅ 9 s (1 m 22 s total) |
| Segmented XML sitemaps live | **149 canonical URLs** (`alabama-pages-001.xml`: 9, `alabama-services-001.xml`: 14, `alabama-locations-001.xml`: 21, `alabama-service-locations-001.xml`: **99**, `resources-001.xml`: 6) |
| `/daphne-al/house-cleaning/` (390×844 mobile) | HTTP 200, `index, follow`, official Census coordinates `30.6279;-87.8721`, bespoke Daphne copy visible, 65 px single-row CTA bar, 0 overflow |
| `/orange-beach-al/vacation-rental-cleaning/` | HTTP 200, `index, follow`, bespoke Orange Beach copy (`Perdido Beach`, `Ono Island`, `Terry Cove`) verified |
| `/daphne-al/` `"Launch 3D Satellite View"` button | **Fixed**: click now mounts Google Maps iframe at `30.6279, -87.8721` (0 → 1 iframe) |
| `/serp-command-center/` & `/huntsville-al/` | Real HTTP `404` |
| Google PageSpeed Insights (`/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0**, 3/3 Agentic Browsing |
| Google PageSpeed Insights (`/mobile-al/house-cleaning/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0** (down from 0.113), 3/3 Agentic Browsing |
| Google PageSpeed Insights (`/daphne-al/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0** (down from 0.129), 3/3 Agentic Browsing |
| Google Search Console Sitemaps | `sitemap-index.xml` resubmitted (`Success`; async crawl rolling up child `alabama-service-locations-001.xml` from 11 → 99 URLs) |

### Phase II UI Redesign & 437-Page Hyper-Local Expansion (commits `3b89262`, `17a733c`, CI Runs `#10` & `#11`)
| Check | Result |
|---|---|
| CI Run `#10` (`3b89262`) & Run `#11` (`17a733c`) | `build-and-validate` ✅ 1 m 2 s, `deploy` ✅ 10 s (1 m 31 s total) |
| Segmented XML sitemaps live | **437 canonical URLs** across **6 child sitemaps** (`alabama-pages-001.xml`: 9, `alabama-services-001.xml`: 14, `alabama-locations-001.xml`: **49**, `alabama-service-locations-001.xml`: **312**, `alabama-zips-001.xml`: **41**, `resources-001.xml`: **12**) |
| Homepage UI overhaul (`/`, Desktop `1280px` & Mobile `390px`) | 0 hero corner-bracket overlays, lighter luminous hero scrims, rounded cards/buttons, GPU-composited scroll reveals (0 shaking, CLS 0), compact 3-column footer (`382.5px` desktop), `0` horizontal mobile overflow (`375px <= 390px`) |
| Live Google Satellite Map (`#areas` + city/ZIP hubs) | Auto-mounts on scroll (`iframe[src*="maps.google.com"]` count = 1); all 4 ARIA region tabs (`Mobile Metro`, `Eastern Shore`, `Beaches & Islands`, `Neighborhoods`) + destination pills (e.g., `Daphne`, `Fairhope`, `Cottage Hill`) update map `src` and destination card cleanly |
| ZIP Checker (`#zip-check`) | Entering `36609` confirms `Cottage Hill & West Mobile, AL` with direct link to `/zip/36609/`; all 40 Mobile & Baldwin ZCTAs verified |
| Legacy GSC Equity Reclamation | **25** prior redirect routes reclaimed as live HTTP `200` canonical community/service pages + **25** legacy redirects upgraded to exact closer pages + **179** clean 1-hop redirects |
| Quality Gate (`scripts/quality/score_pages.py`) | **437 / 437 PASS** (`min_score = 95.2/100`, `0` pages held `noindex`, `0` missing CSS classes, `33/33` SEO checks) |
| Google PageSpeed Insights (`/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0**, **TBT = 0 ms**, **Agentic Browsing 3/3** (Mobile LCP `1.1 s`, Desktop LCP `0.3 s`) |
| Google PageSpeed Insights (`/cottage-hill-mobile-al/house-cleaning/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0**, **TBT = 0 ms**, **Agentic Browsing 3/3** (Mobile LCP `1.2 s`, Desktop LCP `0.4 s`) |
| Google Search Console Sitemaps | All **6/6** child sitemaps under `sitemap-index.xml` show `Success` (`Dec 29, 2026`), including `alabama-zips-001.xml` (`41` discovered URLs) |

### Phase III Insulated Per-Location Navigation & 777-Page 14×47 Matrix (commits `dfba9bc`, `4e6af9b`, CI Runs `#13` & `#15`)
| Check | Result |
|---|---|
| CI Run `#15` (`4e6af9b`) | `build-and-validate` ✅ 1 m 34 s, `deploy` ✅ 9 s (1 m 58 s total) |
| Segmented XML sitemaps live | **777 canonical URLs** across **6 child sitemaps** (`alabama-pages-001.xml`: 9, `alabama-services-001.xml`: 14, `alabama-locations-001.xml`: 49, `alabama-service-locations-001.xml`: **652**, `alabama-zips-001.xml`: 41, `resources-001.xml`: 12) |
| Complete 14 × 47 Local Service Coverage | **100%** of all **47 verified Mobile & Baldwin communities** have all **14/14** dedicated local service pages live (`658` total city/neighborhood×service pages, `0` remaining unbuilt eligible opportunities) |
| Insulated Local Micro-Site Navigation | Verified live across `/foley-al/` → `/foley-al/gutter-cleaning/` → `Home` returns to `/foley-al/`; `Services ▾` shows all 14 local services; `Locations ▾` shows exact 8 closest real same-county neighbors by Haversine distance; clicking `Magnolia Springs` automatically switches Home, Services, Locations, Mobile Drawer & Footer to Magnolia Springs |
| Unified Flow, 3D Satellite Map & Contact Cleanup | `0` legacy jagged SVG dividers, `0` WhatsApp/SMS links across all 777 pages, 3D Esri MapLibre satellite map with **21** clickable location pins & glowing Mobile Bay arcs (`/` & local hubs), Mobile `390×844` `0` overflow |
| Quality Gate (`scripts/quality/score_pages.py`) | **777 / 777 PASS** (`min_score = 93.9/100`, `0` pages held `noindex`, `0` missing CSS classes, `33/33` SEO checks) |
| Google PageSpeed Insights (`/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0**, **Agentic Browsing 3/3** |
| Google PageSpeed Insights (`/foley-al/` Mobile & Desktop) | **100 Perf / 100 Acc / 100 BP / 100 SEO**, **CLS = 0**, **TBT = 0 ms**, **Agentic Browsing 3/3** |
| Google Search Console Sitemaps | `sitemap-index.xml` resubmitted (`Success`; all 6/6 child sitemaps `Success`) |
