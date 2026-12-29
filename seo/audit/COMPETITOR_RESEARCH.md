# Competitor & SERP Research
**Generated:** 2026-12-29 · engine `scripts/serp/serp_engine.py` · data `data/serp/observations.csv`, `data/serp/competitors.csv`

## Data policy
- 164 observations across 21 keywords and 10 cities, each with keyword, city, county, state, device, surface, timestamp, position, URL, competitor, provider, confidence.
- Source: controlled manual Google US observations on 2026-12-29 (browser session; **searcher location not controlled -> confidence "medium"**). Organic and Local Pack are stored separately.
- Licensed providers: a DataForSEO adapter exists and **refuses to run without credentials** (verified: `BLOCKED: DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set`). Semrush MCP is not signed in. No search volumes or rankings are estimated.

## Key findings
- Zoiris holds **Google Local 3-Pack positions across 7 Mobile County keywords**: **#1** for `cleaning services mobile al`, `house cleaning mobile al`, `deep cleaning mobile al`, and `move out cleaning mobile al`; **#2** for `maid service mobile al` and `house cleaning saraland al` (also cited in Google's AI Overview); **#3** for `airbnb cleaning mobile al`.
- Organically, Zoiris sits on Page 2 (`#12–#18`) for 5 core Mobile terms (`deep cleaning mobile al` #12, `move out cleaning mobile al` #12, `airbnb cleaning mobile al` #12, `maid service mobile al` #16, `house cleaning mobile al` #18), all currently surfacing `/` while dedicated service/city pages recrawl.
- Eastern Shore Local Packs (Daphne, Fairhope, Spanish Fort) are held by high-review independents (Sweet Home 340, Hope 251, LumiShine 226, Two Mamas 146 reviews) vs Zoiris 9 reviews - review volume is the primary Maps gap.
- Secondary markets (Foley, Semmes, Spanish Fort, Saraland, Dauphin Island) have weak Page 1 organic SERPs dominated by directories (Yelp/Care/Thumbtack/Walmart/Facebook), creating clear organic room for Zoiris's newly upgraded, 95–100 quality-scored city×service pages.
- Snapshot alerts: NOT_IN_ORGANIC_TOP_20: 16, THIN_COMPETITOR_IN_TOP_5: 11, PAGE_TWO_OPPORTUNITY: 5, NOT_IN_LOCAL_PACK: 11.

## Competitor registry
- **Mandy's Cleaning Service LLC** (mandysclean.com) - local_independent; markets Mobile, Saraland, Theodore, Semmes; GBP 4.9 / 174 reviews; landing words 215
- **Simply Spotless Cleaning Service** (simplyspotlessmobile.com) - local_independent; markets Mobile; GBP 5.0 / 45 reviews; landing words n/a
- **The Maids of Mobile** (maids.com) - national_franchise; markets Mobile, Fairhope; GBP 4.8 / 156 reviews; landing words 1218
- **Merry Maids of Mobile** (merrymaids.com) - national_franchise; markets Mobile, Daphne, Spanish Fort, Fairhope, Grand Bay; GBP 4.8 / 202 reviews; landing words 515
- **Two Maids (Daphne)** (twomaidscleaning.com) - national_franchise; markets Daphne, Fairhope, Spanish Fort, Foley, Gulf Shores; GBP - / - reviews; landing words 352
- **Hope Cleaning Co.** (hopecleaning.co) - local_independent; markets Fairhope, Daphne, Spanish Fort, Foley; GBP 4.9 / 251 reviews; landing words 134
- **Sweet Home Cleaning Service** (sweethomecleaningservice.com) - local_independent; markets Fairhope, Daphne, Spanish Fort, Gulf Shores; GBP 4.9 / 340 reviews; landing words n/a
- **Two Mamas Professional Cleaning Services** (twomamascleaning.com) - local_independent; markets Spanish Fort, Daphne, Fairhope; GBP 5.0 / 146 reviews; landing words n/a
- **The Cleaning Mermaids** (thecleaningmermaids.com) - str_specialist; markets Orange Beach, Gulf Shores; GBP 4.9 / 30 reviews; landing words 1153
- **Premier Cleaning & Janitorial LLC** (premierjanitors.com) - commercial_local; markets Mobile; GBP 5.0 / 43 reviews; landing words n/a
- **Jani-King** (janiking.com) - commercial_franchise; markets Mobile; GBP - / - reviews; landing words n/a
- **LumiShine House Cleaning** (lumishinecleaning.com) - local_independent; markets Daphne, Spanish Fort, Fairhope; GBP 4.8 / 226 reviews; landing words n/a
- **Miracle Maid Personnel** (miraclemaidpersonnel.com) - local_agency; markets Mobile, Saraland; GBP - / - reviews; landing words n/a
- **Maids a la Mode** (maidsalamode.com) - local_independent; markets Mobile, Saraland, Foley, Dauphin Island; GBP - / - reviews; landing words n/a
- **TipTop Kimble's Cleaning Service** (no site observed) - local_independent; markets Saraland, Mobile; GBP 5.0 / 91 reviews; landing words n/a
- **Beach Condo Cleaners** (beachcondocleaners.com) - str_specialist; markets Orange Beach, Gulf Shores, Dauphin Island; GBP 5.0 / 10 reviews; landing words n/a
- **Savvy Suds Cleaning Service** (savvysudscleaningmobile.com) - str_specialist; markets Mobile, Dauphin Island; GBP - / - reviews; landing words n/a
- **The Cleaning Authority** (thecleaningauthority.com) - national_franchise; markets Fairhope, Foley, Baldwin County; GBP - / - reviews; landing words n/a
- **Squeegee Squad - Mobile AL** (squeegeesquad.com) - exterior_franchise; markets Mobile, Mobile County; GBP 4.8 / 72 reviews; landing words n/a
- **Bay Windows** (baywindowcleaning.net) - exterior_local; markets Mobile; GBP 5.0 / 19 reviews; landing words n/a
- **Stratus Building Solutions** (stratusclean.com) - commercial_franchise; markets Mobile, Theodore, Semmes; GBP - / - reviews; landing words n/a
- **Kristie's Housecleaning LLC** (kristieshousecleaning.com) - local_independent; markets Foley, Gulf Shores; GBP 4.9 / 97 reviews; landing words n/a
- **Keeping Clean Services** (keepingclean.services) - local_independent; markets Mobile, Spanish Fort; GBP - / - reviews; landing words n/a

## To make this continuous
Add licensed API credentials (DataForSEO or SerpApi) as CI secrets, schedule `serp_engine.py fetch` per verified city, then `snapshot` -> historical comparisons and LOST_RANKING alerts activate automatically (logic implemented, needs >= 2 dated snapshots).
