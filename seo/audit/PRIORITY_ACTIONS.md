# Prioritized SEO & Engineering Execution Plan

## Phase A — Immediate Technical & Policy Repairs (P0 — Executed in Codebase)
1. **Purge 87,033 Broken Redirect Stubs:** Eliminate the 99.26% broken meta-refresh files from Git source control so crawlers stop hitting dead `404` chains.
2. **Rescue Historical Mobile, Baldwin & Core Service URLs:** Deploy `204` verified 1-hop redirects (`/daphne/` -> `/daphne-al/`, `/fairhope/` -> `/fairhope-al/`, `/airbnb-cleaning/` -> `/mobile-al/vacation-rental-cleaning/`, `/commercial-cleaning/` -> `/mobile-al/commercial-cleaning/`, `/downtown-mobile/` -> `/downtown-mobile-al/`, `/midtown-mobile/` -> `/midtown-mobile-al/`, `/foley/` -> `/foley-al/`, `/dauphin-island/` -> `/dauphin-island-al/`, `/saint-elmo-al/` -> `/grand-bay-al/`, `/blog/` -> `/guides/`, etc.).
3. **Repair `404.html` Signals:** Remove homepage `<link rel="canonical">`, duplicate `<title>`, and `index, follow` from `404.html`; enforce strict `noindex, nofollow`.
4. **Enforce Strict Schema & Factual Compliance:** Remove self-serving `AggregateRating` from all `LocalBusiness` JSON-LD blocks, purge the `4.9 / 240+` and `w-2` Next.js bundle strings, and eliminate all `53` page occurrences of operating-hour/shift-window wording and unverified licensing claims.

## Phase B — Architecture, Cannibalization & Content Gap Closure (P1 — Executed in Codebase)
5. **Resolve Homepage `/` vs. `/mobile-al/` Cannibalization:** Focus `/` on primary commercial Mobile searches (`Cleaning Services & Maid Service in Mobile, AL`) matching Zoiris's GBP website link and 10 external backlinks; focus `/mobile-al/` on `Mobile, AL Neighborhoods, ZIP Codes & Local Service Area Hub`.
6. **Sharpen Page-1 / Striking-Distance CTR:** Optimize `<title>` and `<meta description>` on `/mobile-al/house-cleaning/` (`pos 8.8` for `maid service mobile al`, `pos 11.2` page avg) and `/mobile-al/commercial-cleaning/` (`pos 12.8`).
7. **Publish 11 Verified High-Demand Mobile & Baldwin Pages:**
   - `/grand-bay-al/` + `house-cleaning`, `deep-cleaning`, `move-out-cleaning` (verified Mobile County `36541`)
   - `/daphne-al/move-out-cleaning/`, `/fairhope-al/move-out-cleaning/`, `/spanish-fort-al/move-out-cleaning/`
   - `/fairhope-al/commercial-cleaning/`, `/orange-beach-al/house-cleaning/`, `/gulf-shores-al/commercial-cleaning/`, `/gulf-shores-al/move-out-cleaning/`
8. **Enrich Every Service & City-Service Template:** Add verified **What's Included**, **Exclusions & Safety Limitations**, **Step-by-Step Cleaning Process**, and **Customer Expectations** sections, plus fix split-span `<h1>` spacing across 100% of templates.
9. **De-Scope Unconfirmed Expansion Pages from Index:** Set `/huntsville-al/*` and `/counties/madison-county-al/` to `noindex, follow` (removing them from XML sitemaps while keeping `200 OK` inquiry capability).

## Phase C — Static Generation, Categorized Sitemaps, Conversion & SERP Intelligence (P2 — Executed in Codebase)
10. **Modular Python Static Site Engine:** `/data/`, `/content/`, `/src/templates/`, `/src/components/`, `/public/assets/`, `/scripts/build/build_site.py`, and `.github/workflows/deploy.yml` (keeping generated HTML out of Git `main`).
11. **Categorized XML Sitemaps & Validator:** `/sitemap-index.xml` + 5 child sitemaps (`149` verified canonical URLs) + `validate_sitemaps.py`.
12. **Conversion Optimization & GA4 Tracking:** Preserve LeadConnector form `m3o0woPsEENXRbsLsiGM`, add `sms:+12512202515` click-to-text + sticky mobile CTA bar, and instrument `click_to_call`, `click_to_text`, `whatsapp_click`, `email_click`, `form_start`, `form_submit`, and `quote_request`.
13. **Private Static SERP Command Center:** Build `/serp-command-center/` (`noindex, nofollow`, `robots.txt` disallowed) powered by `/data/serp/snapshots.json` & `/scripts/seo/generate_serp_dashboard.py`.
14. **25-Point Automated SEO QA Gate:** Enforce `scripts/validation/seo_qa_gate.py` in CI so critical SEO regressions fail the build.

## Phase D — Owner-Controlled Off-Page & GBP Growth Actions (P3 — Requires Owner Action)
15. **Systematic GBP Review Requests After Completed Cleans:** Zoiris already holds `5.0` stars (`9` reviews) and `#1` Mobile Local Pack, whereas Eastern Shore leaders hold `146–340` reviews. Texting the direct GBP review link (`ChIJR5jf2yzGu2ERC0sQqI2xXkI`) to satisfied Mobile, Daphne, Fairhope, and Gulf Shores clients is the #1 off-site lever.
16. **Verify Optional Credentials in `/data/business.json`:** When ready, confirm insurance/bonding documentation and GA4 Measurement ID (`G-XXXXXXXXXX`) in `/data/business.json` to activate live GA4 property streaming alongside `window.dataLayer`.
17. **Local Chamber & Industry Citations:** Mobile Chamber, Eastern Shore Chamber of Commerce, Baldwin County Association of Realtors / Coastal Alabama Business Chamber links to `/` and `/fairhope-al/` / `/daphne-al/` / `/gulf-shores-al/`.
