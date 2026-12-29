# Static Architecture Report
**Generated:** 2026-12-29

## Source vs output
- Git tracks **source only** (~250 files: templates, components, structured data, generators, validators, Worker, audit docs). Generated HTML (`dist/`), private output (`dist-private/`), caches and Search Console exports are gitignored.
- Every published URL is its own fully rendered HTML document (title, description, canonical, robots, H1, main content, JSON-LD, CTAs, OG tags) in the initial response; no client-side content insertion.
- Shared assets (one CSS, one JS, fonts, images) are stored once and referenced by every page.

## Pipeline
`build_coverage.py` -> `build_opportunity_graph.py` -> `serp_engine.py snapshot` -> `gsc_report.py` (if export present) -> `build_site.py` -> `score_pages.py --write-decisions` -> `build_site.py` (applies gate) -> `run_full_qa.py` -> deploy (GitHub Pages today; `r2_publish.py` + Worker when authorized).

## Gates built into generation
1. **Coverage gate** - locations whose coverage status is not `VERIFIED_ACTIVE` are not rendered.
2. **Quality gate** - pages below 85 (without owner approval) render `noindex, follow` and are excluded from sitemaps.
3. **DOM integrity** - duplicate SVG gradient IDs are rewritten per page; one quote section per page (143 duplicate legacy quote sections removed by migration 001).

## Incremental engine (`IncrementalWriter`)
- Per-page input fingerprint = page data + exact city/service fields used + hash of shared templates/components/business data/generator code.
- Unchanged fingerprint + unchanged output size -> not rendered; unchanged bytes -> not written; files no longer produced -> deleted.
- Manifest: `.build-cache/build_manifest.json` (sha256, size, kind, indexable, sitemap category per file).
- Verified by `test_incremental_build.py` (7/7): no-change = 0 rendered / 0 written; single page edit = 1; service process edit = 17 dependent pages; shared component = all; removed page deleted; restore rebuilds.

## Page inventory
437 rendered content pages (437 indexable), 179 verified 1-hop redirects, 1 real 404 page, private dashboard + data shards in `dist-private/` only.
