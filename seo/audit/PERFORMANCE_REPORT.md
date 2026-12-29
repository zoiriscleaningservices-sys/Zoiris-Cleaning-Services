# Performance & Scale Report
**Generated:** 2026-12-29 · all numbers measured on this machine (16 logical CPUs, Python 3.12.10); raw output `.cache/benchmarks/scale_benchmark.json`.

## Production build (real site)
| Metric | Value |
| :--- | :--- |
| Pages rendered (clean build) | 777 in ~21.153 s (single process) |
| No-change incremental rebuild | 777 pages rendered / 6 files written last run; dependency test suite: 0 rendered, 0 written, ~0.2-0.3 s |
| One city-service page edited | exactly 1 page re-rendered (test) |
| One service's process data edited | only that service's 17 dependent pages re-rendered (test) |
| Shared component edited | all pages re-rendered (test) |

## 100,000-document scale benchmark (synthetic candidates, never published)
| Stage | Result |
| :--- | :--- |
| Documents | 100,000 (built from real opportunity-graph rows + real templates) |
| Parallel render + SHA-256 | 3.02 s on 15 worker processes = **33,103 docs/s**; avg 27,963 bytes/doc (2796.3 MB total) |
| Disk write sample (10,000 byte-equivalent files, OS temp dir) | 14.81 s = 675 files/s -> projected 148.1 s for all 100,000 (Windows NTFS + antivirus; Linux CI is typically faster - not measured) |
| Incremental no-change pass (manifest compare) | 0.055 s, 0 re-rendered |
| Sitemap segmentation | 2 files, max 50,000 URLs / 5,950,000 bytes per file |
| Quality-gate corpus statistics (sampled shingles 1/16) | 36.55 s |
| Parent-process peak Python heap | 204.2 MB |
| Opportunity graph build (125k records, CSV.gz + SQLite) | ~17 s, peak heap ~291 MB |

## Front-end weight & verified Google PageSpeed Insights (Lighthouse) results
- One shared JS file (`/assets/js/zoiris.js`, ~18 KB, rAF-throttled scroll with zero startup reflow) replaces ~2.2 MB of Next.js/MapLibre bundles; one shared CSS build (~99 KB + 4 KB enhancement shim) with content-hash `?v=` cache-busting; 3 primary Latin `-s.p.woff2` web fonts preloaded in `<head>`; hero images preloaded; every `<img>` explicitly sized.
- All main content is in the initial HTML (zero JS required to reveal SEO content).
- **Real-user CrUX Field Data:** Google PageSpeed Insights confirms `"No Data"` (insufficient Chrome UX traffic volume yet).
- **Verified Live PageSpeed Insights (Lighthouse) Measurements (`data/cwv/lighthouse_snapshots.csv`):**

| Date | Phase | URL | Device | Perf | Acc | BP | SEO | FCP | LCP | TBT | CLS | Speed Index |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 2026-12-29 | `pre_cls_a11y_fix` | `/` | mobile | **100** | **94** | **100** | **100** | 1.1 s | 1.1 s | 0 ms | 0.012 | 1.3 s |
| 2026-12-29 | `pre_cls_a11y_fix` | `/` | desktop | **100** | **94** | **100** | **100** | 0.3 s | 0.3 s | 0 ms | 0.007 | 0.5 s |
| 2026-12-29 | `pre_cls_a11y_fix` | `/mobile-al/house-cleaning/` | mobile | **96** | **96** | **100** | **100** | 1.1 s | 1.2 s | 10 ms | 0.113 | 1.6 s |
| 2026-12-29 | `pre_cls_a11y_fix` | `/mobile-al/house-cleaning/` | desktop | **100** | **96** | **100** | **100** | 0.3 s | 0.4 s | 0 ms | 0.006 | 0.3 s |
| 2026-12-29 | `pre_cls_a11y_fix` | `/daphne-al/` | mobile | **96** | **96** | **100** | **100** | 1.1 s | 1.3 s | 0 ms | 0.129 | 1.2 s |
| 2026-12-29 | `pre_cls_a11y_fix` | `/daphne-al/` | desktop | **100** | **96** | **100** | **100** | 0.3 s | 0.4 s | 0 ms | 0.006 | 0.5 s |
| 2026-12-29 | `post_cls_a11y_fix` | `/` | mobile | **100** | **100** | **100** | **100** | 1.1 s | 1.1 s | 20 ms | 0 | 1.7 s |
| 2026-12-29 | `post_cls_a11y_fix` | `/` | desktop | **100** | **100** | **100** | **100** | 0.4 s | 0.4 s | 0 ms | 0 | 0.5 s |
| 2026-12-29 | `post_cls_a11y_fix` | `/mobile-al/house-cleaning/` | mobile | **100** | **100** | **100** | **100** | 1.1 s | 1.4 s | 0 ms | 0 | 1.1 s |
| 2026-12-29 | `post_cls_a11y_fix` | `/mobile-al/house-cleaning/` | desktop | **100** | **100** | **100** | **100** | 0.3 s | 0.4 s | 0 ms | 0 | 0.3 s |
| 2026-12-29 | `post_cls_a11y_fix` | `/daphne-al/` | mobile | **100** | **100** | **100** | **100** | 1.1 s | 1.4 s | 0 ms | 0 | 1.1 s |
| 2026-12-29 | `post_cls_a11y_fix` | `/daphne-al/` | desktop | **100** | **100** | **100** | **100** | 0.3 s | 0.4 s | 0 ms | 0 | 0.3 s |
| 2026-12-29 | `post_437_ui_overhaul` | `/` | mobile | **100** | **100** | **100** | **100** | 1.1 s | 1.1 s | 0 ms | 0 | 1.2 s |
| 2026-12-29 | `post_437_ui_overhaul` | `/` | desktop | **100** | **100** | **100** | **100** | 0.3 s | 0.3 s | 0 ms | 0 | 0.5 s |
| 2026-12-29 | `post_437_ui_overhaul` | `/cottage-hill-mobile-al/house-cleaning/` | mobile | **100** | **100** | **100** | **100** | 0.9 s | 1.2 s | 0 ms | 0 | 1.1 s |
| 2026-12-29 | `post_437_ui_overhaul` | `/cottage-hill-mobile-al/house-cleaning/` | desktop | **100** | **100** | **100** | **100** | 0.3 s | 0.4 s | 0 ms | 0 | 0.5 s |
| 2026-12-29 | `post_777_local_nav` | `/` | mobile | **100** | **100** | **100** | **100** | 1.1 s | 1.1 s | 0 ms | 0 | 1.1 s |
| 2026-12-29 | `post_777_local_nav` | `/` | desktop | **100** | **100** | **100** | **100** | 0.4 s | 0.4 s | 20 ms | 0 | 0.7 s |
| 2026-12-29 | `post_777_local_nav` | `/foley-al/` | mobile | **100** | **100** | **100** | **100** | 1.1 s | 1.4 s | 0 ms | 0 | 1.1 s |
| 2026-12-29 | `post_777_local_nav` | `/foley-al/` | desktop | **100** | **100** | **100** | **100** | 0.3 s | 0.4 s | 0 ms | 0 | 0.4 s |

- **Lighthouse defects remediated after baseline run:** (1) Preloaded the 3 `-s.p.woff2` web fonts in `base.html` to eliminate the `0.113–0.129` Mobile font-swap CLS on inner pages; (2) Increased footer contact link touch-target height/spacing (`min-h-[36px]`) across all 149 pages; (3) Fixed the purple-on-dark contrast issue on the `"Expanded Verified Mobile County Coverage"` bar; (4) Eliminated startup forced reflow in `zoiris.js`. Remaining GitHub Pages 10-minute asset cache TTL (`207–269 KiB` savings) is resolved automatically upon Cloudflare R2 + Worker migration.
