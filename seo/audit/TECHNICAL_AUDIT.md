# Technical SEO Audit (Evidence-Labeled)
**Domain:** `https://www.zoiriscleaningservices.com/`
**Audit Date:** December 29, 2026

## 1. Evidence Coverage & Provenance

| Evidence Class | Source | Scope | Snapshot / Date | Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Repository Crawl** | `git ls-tree -r HEAD` (`dce2a665e90`) & `audit_145_pages_content.py` | Full repository (`88,172` files; `156` real HTML; `87,684` stubs; `60` `_next` assets) | `2026-12-29` | Static repository inspection prior to edge CDN headers |
| **Google Search Console** | `sc-domain:zoiriscleaningservices.com` (UI + 16m CSV Export) | Full domain (`18,370` known URLs; `145` submitted URLs; `1,000` top perf rows) | `2026-12-24` / `2026-12-29` | GSC Performance CSV caps exports at 1,000 rows per table |
| **Live Browser & SERP** | Rendered DOM + Google US Organic & Local Pack | 6 core Mobile/Baldwin SERPs + GBP + 6 competitor sites | `2026-12-29` | Search personalization minimized; Semrush MCP not connected |

---

## 2. Prioritized Technical Remediation Table

| Priority | Module | Affected URL or Pattern | Retrieved Evidence | Classification | Remediation Executed | Confidence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P0 — Fix Now** | Redirects & Crawl Budget | `87,033` HTML files (`/*-al/35099-*`, `/*-al/affordable-*`, `/*-al/best-*`, `/*-al/top-rated-*`) | `87,033 / 87,684` (`99.26%`) meta-refresh stubs point to deleted `404` targets; `9%` of GSC 90-day crawls hit `404` | Confirmed Defect | Remove all `87,033` dead stubs; generate `204` verified 1-hop redirects + `_redirects` rules pointing 100% to live `200 OK` pages | High |
| **P0 — Fix Now** | 404 Indexability & Canonicals | `/404.html` & `/404/index.html` (served across `7,450` GSC 404 URLs) | Contains 2 `<title>` tags, both `noindex` AND `index, follow`, plus `<link rel="canonical" href="https://www.zoiriscleaningservices.com/">` | Platform-Standard Failure | Emit single `<title>`, single `<meta name="robots" content="noindex, nofollow">`, and zero canonical tag on `404.html` | High |
| **P0 — Fix Now** | Historical Equity Recovery | `749` historical GSC URLs (`/daphne/`, `/fairhope/`, `/airbnb-cleaning/`, `/midtown-mobile/`, `/commercial-cleaning/`, `/downtown-mobile`, `/dauphin-island/`, `/foley/`, `/blog/`) | `533` historical clicks & `118,095` impressions returning `404` after Dec 22 export | Confirmed Defect | Restore 1-hop redirects for all verified Mobile/Baldwin/service/utility legacy URLs (`REDIRECT_MAP.csv`) | High |
| **P0 — Fix Now** | Structured Data Policy | `136 / 145` indexable pages + `_next/static/chunks/528-*.js` | `136` pages declare self-serving `AggregateRating` on `LocalBusiness`; chunk `528` hardcodes `ratingValue:"4.9",reviewCount:"240+"` vs GBP `5.0 / 9` | Platform Policy Risk & Factual Conflict | Remove self-serving `AggregateRating`/`Review` from `LocalBusiness` JSON-LD across 100% of pages; purge compiled Next.js chunks | High |
| **P0 — Fix Now** | Owner Business Rules | `53` indexable pages + `2` pages with unverified claims | `54` occurrences of `after-hours`, `8` of `10 AM to 4 PM`, `1` of `24 hours`, `1` `licensed`, `1` `hospital-grade`, JS `w-2` | Confirmed Business Rule Defect | Purge 100% of hours, time windows, prices, and unverified credential claims across all templates & JSON data | High |
| **P1 — Fix Next** | Cannibalization & Headings | `/` vs `/mobile-al/`; `140+` split-span `<h1>` tags | Both `/` and `/mobile-al/` target `Cleaning Services in Mobile, AL`; adjacent `<span>` tags in `<h1>` serialize without space (`Cleaning Servicesin Daphne`) | Confirmed Template Defect | Differentiate `/mobile-al/` as Mobile Neighborhoods & Metro Hub; insert space between block `<span>` lines in all `<h1>` tags | High |
| **P1 — Fix Next** | Geographic Authority | `/huntsville-al/*` (`6` pages) & `/counties/madison-county-al/` | `66` GSC impressions at avg pos `76.6`, `0` clicks; outside verified Mobile/Baldwin crew radius | Analyst Judgment + Owner Brief Rule | Apply `noindex, follow` and exclude from XML sitemaps until dedicated Huntsville operations are verified | High |
| **P1 — Fix Next** | Core Web Vitals & JS Payload | All `145` pages (`_next/static/chunks/*.js`, `maplibre-gl-worker.js`) | `~2.2 MB` of React/Next/MapLibre JS + `opacity-0` SSR dividers requiring JS to reveal | Performance & Rendering Defect | Replace with pre-rendered static HTML (`opacity-100` by default) + `~10 KB` vanilla JS (`/assets/js/zoiris.js`) | High |
| **P1 — Fix Next** | XML Sitemaps | `/sitemap.xml` | Flat single file (`145` URLs) with uniform `2026-12-22` `lastmod`, `<changefreq>`, `<priority>`, and 7 unconfirmed Huntsville URLs | Technical Architecture Upgrade | Build `/sitemap-index.xml` + 5 categorized sitemaps (`149` verified Mobile/Baldwin canonical URLs) + `/sitemap.xml` index alias | High |
| **P1 — Fix Next** | Conversion Analytics | All `145` pages | `0` GA4 / `dataLayer` tracking listeners; missing dedicated `sms:` click-to-text CTA | Measurement Gap | Add zero-PII GA4 + `dataLayer` module tracking all 7 required lead events + mobile sticky contact bar | High |
