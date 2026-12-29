# Sitemap Validation
**Generated:** 2026-12-29 · generator `scripts/seo/generate_sitemaps.py` · validator `scripts/validation/validate_sitemaps.py`

## Architecture
`/sitemap-index.xml` (+ identical `/sitemap.xml` for the existing Search Console registration) ->
`/sitemaps/alabama-pages-001.xml`, `alabama-services-001.xml`, `alabama-locations-001.xml`, `alabama-service-locations-001.xml`, `resources-001.xml`.
Files are segmented per state and page category and split automatically at **50,000 URLs or 50 MB** (unit-tested with 120,000 URLs -> 3 files, and with a 20 KB byte cap).

## Inclusion rules (enforced, not just documented)
Only pages that are rendered, self-canonical, `index, follow`, coverage-verified and quality-gate approved. Excluded automatically: redirects, 404s, noindex/under-review pages, coverage-gated pages, the private dashboard.
`<lastmod>` changes only when a page's semantic content hash changes (`data/sitemap_lastmod_ledger.json`).

## Current result
Indexable URLs in sitemaps: **61** (was 149). The 88 under-review pages remain reachable through internal links but are not submitted.
Validator checks: well-formed XML, absolute HTTPS URLs, no duplicates, every sitemap URL exists, is not a redirect, is indexable and self-canonical; every indexable page appears in a sitemap; no orphan sitemap URLs; robots.txt declares the index and does not advertise private paths. Latest result: **PASS**.
