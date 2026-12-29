# Competitor & SERP Research
**Generated:** 2026-12-29 · engine `scripts/serp/serp_engine.py` · data `data/serp/observations.csv`, `data/serp/competitors.csv`

## Data policy
- 52 observations across 6 keywords and 4 cities, each with keyword, city, county, state, device, surface, timestamp, position, URL, competitor, provider, confidence.
- Source: controlled manual Google US observations on 2026-12-29 (browser session; **searcher location not controlled -> confidence "medium"**). Organic and Local Pack are stored separately.
- Licensed providers: a DataForSEO adapter exists and **refuses to run without credentials** (verified: `BLOCKED: DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set`). Semrush MCP is not signed in. No search volumes or rankings are estimated.

## Key findings
- Zoiris holds **#1 in the Mobile Local Pack** for "cleaning services mobile al" and "house cleaning mobile al", but is outside the organic top 10 for every tracked keyword (best: #18 for "house cleaning mobile al").
- Eastern Shore Local Packs are held by high-review independents (Sweet Home 340, Hope 251, LumiShine 226, Two Mamas 146 reviews) vs Zoiris 9 reviews - review volume is the main Maps gap.
- Several top-5 organic competitors have thin landing pages (Mandy's ~215 words, Hope ~134, Two Maids Daphne ~352) - depth is beatable, but only with genuinely useful pages.
- Snapshot alerts: NOT_IN_ORGANIC_TOP_20: 5, THIN_COMPETITOR_IN_TOP_5: 5, PAGE_TWO_OPPORTUNITY: 1, NOT_IN_LOCAL_PACK: 4.

## Competitor registry
- **Mandy's Cleaning Service LLC** (mandysclean.com) - local_independent; markets Mobile, Saraland, Theodore, Semmes; GBP 4.9 / 174 reviews; landing words 215
- **Simply Spotless Cleaning Service** (simplyspotlessmobile.com) - local_independent; markets Mobile; GBP 5.0 / 45 reviews; landing words n/a
- **The Maids of Mobile** (maids.com) - national_franchise; markets Mobile, Fairhope; GBP - / - reviews; landing words 1218
- **Merry Maids of Mobile** (merrymaids.com) - national_franchise; markets Mobile, Daphne, Spanish Fort, Fairhope, Grand Bay; GBP 4.8 / 202 reviews; landing words 515
- **Two Maids (Daphne)** (twomaidscleaning.com) - national_franchise; markets Daphne, Fairhope, Spanish Fort, Foley, Gulf Shores; GBP - / - reviews; landing words 352
- **Hope Cleaning Co.** (hopecleaning.co) - local_independent; markets Fairhope, Daphne, Spanish Fort, Foley; GBP 4.9 / 251 reviews; landing words 134
- **Sweet Home Cleaning Service** (sweethomecleaningservice.com) - local_independent; markets Fairhope, Daphne, Spanish Fort, Gulf Shores; GBP 4.9 / 340 reviews; landing words n/a
- **Two Mamas Professional Cleaning Services** (twomamascleaning.com) - local_independent; markets Spanish Fort, Daphne, Fairhope; GBP 5.0 / 146 reviews; landing words n/a
- **The Cleaning Mermaids** (thecleaningmermaids.com) - str_specialist; markets Orange Beach, Gulf Shores; GBP 4.9 / 30 reviews; landing words 1153
- **Premier Cleaning & Janitorial LLC** (no site observed) - commercial_local; markets Mobile; GBP 5.0 / 43 reviews; landing words n/a
- **Jani-King** (janiking.com) - commercial_franchise; markets Mobile; GBP - / - reviews; landing words n/a

## To make this continuous
Add licensed API credentials (DataForSEO or SerpApi) as CI secrets, schedule `serp_engine.py fetch` per verified city, then `snapshot` -> historical comparisons and LOST_RANKING alerts activate automatically (logic implemented, needs >= 2 dated snapshots).
