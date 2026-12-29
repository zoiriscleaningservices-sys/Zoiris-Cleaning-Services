# Master SEO Reconstruction & Competitive Intelligence Audit
**Project:** Zoiris Cleaning Services LLC (`https://www.zoiriscleaningservices.com/`)
**Audit Date:** December 29, 2026
**Primary Market:** Mobile, Alabama (`Mobile County`) | **Secondary Market:** Baldwin County, Alabama

---

## 1. Verified Business Identity & Anti-Fabrication Ledger

All sitewide content, metadata, and structured data reference `/data/business.json` as a single verified source of truth:

| Field | Verified Value | Provenance / Verification Status |
| :--- | :--- | :--- |
| **Legal Name** | `Zoiris Cleaning Services LLC` | Owner brief & site legal disclosures (Verified) |
| **Public Brand Name** | `Zoiris Cleaning Services` (`Zoiris Cleaning Services Mobile AL` on GBP) | Live Google Business Profile `ChIJR5jf2yzGu2ERC0sQqI2xXkI` (Verified) |
| **Canonical Website** | `https://www.zoiriscleaningservices.com/` | GSC `sc-domain:zoiriscleaningservices.com` & `CNAME` (Verified) |
| **Primary Telephone / SMS** | `251-220-2515` (`+1-251-220-2515`) | Owner brief & live GBP panel (Verified) |
| **WhatsApp** | `https://wa.me/12512202515` | Live contact integration (Verified) |
| **Email** | `zoiriscleaningservices@gmail.com` | Owner brief & live contact pages (Verified) |
| **Business Model** | Service-Area Business (crews travel to client properties; no public storefront) | Live GBP panel displays service area with no street address (Verified) |
| **Google Rating & Reviews** | `5.0` stars across `9` Google reviews (`6` with written text) | Live GBP inspection Dec 29, 2026 (Verified — used in visible copy only; **removed** from self-serving `LocalBusiness` JSON-LD; conflicting `4.9 / 240+` JS bundle string purged) |
| **Languages** | English and Spanish (`Español`) | Owner brief (Verified) |
| **Pricing Display Policy** | **No public dollar prices** (`Personalized cleaning estimates`) | Standing owner rule (Enforced across 100% of pages & guides) |
| **Operating Hours Display Policy** | **No public hours or shift durations** (`Book / request estimate online`) | Standing owner rule (53 legacy `after-hours` / `10 AM to 4 PM` occurrences purged) |
| **Licensing / Bonding / Insurance / W-2** | `REQUIRES_VERIFICATION` | Omitted from public claims (`1` `licensed`, `1` `hospital-grade`, and JS `w-2` strings removed until owner supplies documentation) |

---

## 2. First-Party Google Search Console Baseline (Dec 29, 2026)

| Time Window | Clicks | Impressions | Average CTR | Average Position | Notes |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Last 7 Days** (`Dec 21–27, 2026`) | **13** | **459** | **2.8%** | **20.7** | Post-Dec 22 rebuild; Mobile hubs already testing Pos 2.0–6.7 |
| **Last 28 Days** (`Nov 30–Dec 27, 2026`) | **20** | **1,420** | **1.4%** | **26.7** | Up from 12 clicks (+66.7%) & 0.6% CTR in prior 28 days |
| **Last 3 Months** | **46** | **6,140** | **0.7%** | **22.3** | Transitional period during programmatic de-indexing |
| **Last 16 Months** (`Full Export`) | **1,206** | **231,827** | **0.5%** | **20.2** | Historical programmatic footprint across 503 Alabama cities |

### Immediate High-Leverage Search Signals
- **Google Maps / Local 3-Pack Dominance in Mobile:** Live Dec 29, 2026 Google US SERP checks confirm `Zoiris Cleaning Services Mobile AL` ranks **#1 in the Local 3-Pack** for both `cleaning services Mobile AL` and `house cleaning Mobile AL`.
- **Page-1 Zero-Click Opportunity:** `maid service mobile al` earned **55 impressions at average position 8.8** (+40 impressions for `maid services mobile al`) in the Last 28 Days with **0 clicks**—a classic title/snippet & cannibalization win.
- **Page-2 Striking Distance:** `house cleaning mobile al` averages **position 14.6** in GSC (**#18** live organic), `/mobile-al/house-cleaning/` averages **position 11.2** (`6.7` in last 7 days), and `/mobile-al/commercial-cleaning/` averages **position 12.8**.
- **External Backlink Profile (GSC Links Report):** **11 external links** from **7 referring domains** (`alabamabusinessesnearme.com`, `kluiq.com`, `ora.ai`, `storageowneradvisor.com`, `callchang.com`, `mapquest.com`, `whosmypro.com`) pointing to `/` (`10` links) and `/fairhope-al/` (`1` link).

---

## 3. Forensic Resolution of the "7,624 Indexed vs. 145 Sitemap URLs" Discrepancy

1. **Historical Programmatic Expansion:** Earlier in 2026, the repository published `15,209–57,044` programmatic city×service×modifier pages across `503` Alabama municipalities, putting `~7,624–8,630` URLs into Google's index.
2. **Incomplete Dec 22 Static Export:** On Dec 22, 2026, a compiled Next.js static export (`145` indexable pages in `sitemap.xml`) was committed directly over `main` **without source files** (`0` `.tsx`/`package.json` files) and **without deleting `87,684` legacy `<meta http-equiv="refresh">` HTML redirect stubs**.
3. **Why 99.26% of Stubs Broke:** `87,033` of those `87,684` HTML stubs in `HEAD` redirect to deleted `404` city-service paths (e.g., `/abbeville-al/35099-airbnb-cleaning/` -> `/abbeville-al/airbnb-cleaning/` -> `404`), while `749` historical GSC-active URLs—including `/daphne/` (`4,743` imp), `/airbnb-cleaning/` (`4,170` imp), `/fairhope/` (`4,012` imp), `/midtown-mobile/` (`2,939` imp), `/commercial-cleaning/` (`2,545` imp), `/downtown-mobile` (pos `4.86`), and `/dauphin-island/` (pos `9.43`)—were dropped directly to `404`!
4. **Why `404.html` Compounded the Confusion:** `/404.html` contained duplicate `<title>` tags, conflicting `noindex` + `index, follow` meta tags, and `<link rel="canonical" href="https://www.zoiriscleaningservices.com/">`.

---

## 4. Competitive Landscape Summary (Organic vs. Local Pack)

> **Data Provenance Note:** The Semrush MCP plugin is currently unauthenticated in this workspace (`semrush_mcp` not signed in). Per Phase 2 & Phase 17 rules, zero Semrush metrics were estimated or fabricated; instead, we executed direct first-party GSC exports + live Dec 29, 2026 Google US SERP & DOM/sitemap crawls across 6 target SERPs and 10+ competitors (full dataset in `/seo/audit/COMPETITOR_ANALYSIS.csv`).

- **Mobile Residential (`cleaning services Mobile AL`, `house cleaning Mobile AL`):** Local independents (`Simply Spotless` #1 organic / 45 reviews; `Mandy's Cleaning` #2–#3 organic / 174 reviews on a 215-word 2009 static site with 0 H1s and 0 forms!) and national franchises (`The Maids` #4 / 1,218 words; `Merry Maids` #9 / 202 reviews) win organic Top 10 via **clean, zero-bloat domains** and **homepage focus**. Fixing Zoiris's `/` vs. `/mobile-al/` cannibalization and shedding the 87,033 dead stubs unlocks `/` and `/mobile-al/house-cleaning/` to match Zoiris's #1 Local Pack strength.
- **Eastern Shore (`Daphne`, `Fairhope`, `Spanish Fort`):** Dominated in Local Pack by high-review local specialists (`Sweet Home Cleaning` 340 reviews, `Hope Cleaning Co.` 251 reviews on a 134-word page, `LumiShine` 226 reviews, `Two Mamas` 146 reviews) and in Daphne Organic #1 by `Two Maids` (352 words, 0 JSON-LD). Zoiris wins on **content depth, move-out/luxury-estate/commercial specialization, and contract-free bilingual flexibility**, while building Eastern Shore review velocity over time.
- **Pleasure Island (`Gulf Shores`, `Orange Beach`, `Fort Morgan`):** `The Cleaning Mermaids` ranks #1 organic for `vacation rental cleaning Gulf Shores AL` with only **30 Google reviews** by deploying **1,153 words of hyper-specific coastal turnover process copy** + condo-focused architecture—while refusing full-time residential & commercial clients. Zoiris captures both coastal STR hosts and year-round Ono Island / Craft Farms homeowners.
- **Commercial B2B (`commercial cleaning Mobile AL`):** National franchises (`Jani-King`, `Coverall`, `Office Pride`, `Stratus`) push multi-year contracts; Zoiris's **contract-free commercial, medical/dental, and VCT floor care** directly addresses local SMB friction.

---

## 5. Reconstruction Architecture & Measurable Targets

1. **Clean Modular Static Engine:** Zero-dependency Python static generator (`/scripts/build/build_site.py`) compiling `/data/`, `/content/`, `/src/templates/`, `/src/components/`, and `/public/assets/` into pre-rendered static HTML (`/dist`), cutting `2.2 MB` of opaque Next.js/MapLibre JS down to `~10 KB` of progressive-enhancement vanilla JS.
2. **149 Verified Indexable Pages + 204 Curated 1-Hop Equity Redirects:** Expands verified Mobile/Baldwin coverage (adding `Grand Bay, AL` + 7 missing Eastern Shore & Pleasure Island move-out/residential/commercial pages), sets unconfirmed North Alabama (`Huntsville` / `Madison County`) to `noindex, follow`, deletes `87,033` dead stubs, and recovers historical URL equity in 1 hop.
3. **Categorized XML Sitemaps, 25-Point QA Gate, GA4 Event Tracking & Private SERP Command Center:** Automated build-time validation guarantees 100% deterministic technical compliance before every deployment.
