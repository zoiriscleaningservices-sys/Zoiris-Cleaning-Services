# Google Search Console Indexing & URL Reconciliation Report
**Property:** `sc-domain:zoiriscleaningservices.com`
**GSC Snapshot Date:** December 24, 2026 (Inspected Live December 29, 2026)

---

## 1. Verified Indexing Breakdown: `All Known Pages` vs. `All Submitted Pages`

| GSC Scope | Indexed URLs | Not Indexed URLs | Total Tracked URLs | Interpretation |
| :--- | ---: | ---: | ---: | :--- |
| **All Known Pages** | **7,624** | **10,746** | **18,370** | Residual ledger from the Mar–Nov 2026 503-city programmatic build (`15,209–57,044` historical URLs) |
| **All Submitted Pages** (`sitemap.xml` = `145`) | **107** | **38** | **145** | **73.8% indexed** within 6 days of Dec 22 submission (`30` awaiting first crawl, `8` stale pre-Dec-22 crawl dates) |

---

## 2. Detailed Diagnosis of All 7 GSC Exclusion Reasons (`All Known Pages`)

| GSC Reason | Source | Validation | URL Count | Root Cause & Exact Sample URLs | Engineered Resolution |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **Not found (404)** | Website | Failed (12/18/26) | **7,450** | Deleted unserved rural Alabama programmatic pages (`/reece-city-al/`, `/calvert-al/`, `/piedmont-al/`, `/boligee-al/`, `/lockhart-al/property-management-janitorial/`) **PLUS** accidentally deleted Mobile/Baldwin legacy URLs (`/daphne/`, `/fairhope/`, `/airbnb-cleaning/`) | **Split treatment:** (1) Unserved rural AL cities *should* return clean `noindex` `404` so Google drops the 7,624 ghost pages cleanly (mass-redirecting unrelated cities causes Google Soft-404 penalties); (2) All `204` legitimate Mobile/Baldwin/service URLs now 1-hop redirect to live `200 OK` pages; (3) Fixed `404.html` so 404s no longer canonicalize to `/`. |
| **Crawled - currently not indexed** | Google systems | Failed (11/27/26) | **2,962** | Thin legacy rural Alabama pages crawled before Dec 22 (`/geraldine-al/`, `/boaz-al/laundry-services/`, `/helena-al/school-daycare-cleaning/`) + `/favicon.ico` + **5 submitted pages** not yet recrawled since Jul–Nov (`/services/medical-dental-facility-cleaning/` [Nov 18], `/gulf-shores-al/house-cleaning/` [Sep 21], `/west-mobile-al/carpet-cleaning/` [Sep 11], `/spanish-fort-al/deep-cleaning/` [Jul 23], `/satsuma-al/deep-cleaning/` [Jul 9]) | Upgraded content depth, internal hub links, and categorized sitemaps trigger fresh recrawls on the 5 valid submitted URLs while legacy unserved URLs naturally age out via clean `404`. |
| **Alternate page with proper canonical tag** | Website | Failed (11/23/26) | **128** | `/index.html` + legacy modifier URLs (`/morris-al/gym-fitness-center-cleaning/`, `/irondale-al/pressure-washing/`) canonicalized prior to deletion | Normal canonical consolidation for `/index.html` -> `/`; legacy rural stubs removed. |
| **Page with redirect** | Website | Failed (11/23/26) | **98** | Protocol/host redirects (`http://www.zoiriscleaningservices.com/`, `http://zoiriscleaningservices.com/`) + legacy stub redirects | Expected and healthy for HTTP->HTTPS & legacy 1-hop redirects (excluded from sitemaps). |
| **Duplicate, Google chose different canonical than user** | Google systems | Started (11/17/26) | **61** | Near-duplicate pre-Dec-22 programmatic city/blog/contact pages (`/montgomery-al/blog/`, `/north-johns-al/house-cleaning/`) | Resolved by eliminating repetitive city-swap pages and differentiating every verified Mobile/Baldwin page. |
| **Discovered - currently not indexed** | Google systems | Started | **30** | All 30 are new Dec 22 sitemap pages awaiting initial Googlebot fetch (`/about/`, `/daphne-al/medical-dental-facility-cleaning/`, `/foley-al/*`) | Eliminating `87,033` dead redirect stubs + linking from `/locations/`, `/services/`, and county/city hubs focuses crawl budget directly on these 30 pages. |
| **Excluded by ‘noindex’ tag** | Website | Failed | **17** | 9 `/services/*` redirect pages + utility routes | Intentional `noindex, follow` on redirect & expansion-inquiry routes; strictly excluded from XML sitemaps. |

---

## 3. Diagnosis of the 3 "Not Found (404)" URLs Under `All Submitted Pages`
All 3 submitted URLs flagged as `404` in GSC had **stale pre-rebuild crawl timestamps**:
- `/contact/` — last crawled **Aug 24, 2026**
- `/services/carpet-cleaning/` — last crawled **Jul 11, 2026**
- `/services/gutter-cleaning/` — last crawled **Jul 9, 2026**

All three exist as valid, internally linked `200 OK` canonical pages in our static build and categorized sitemaps (`/sitemaps/sitemap-pages.xml` and `/sitemaps/sitemap-services.xml`), ready for URL Inspection / recrawl.
