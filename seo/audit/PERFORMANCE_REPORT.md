# Performance & Scale Report
**Generated:** 2026-12-29 · all numbers measured on this machine (16 logical CPUs, Python 3.12.10); raw output `.cache/benchmarks/scale_benchmark.json`.

## Production build (real site)
| Metric | Value |
| :--- | :--- |
| Pages rendered (clean build) | 149 in ~1.0 s (single process) |
| No-change incremental rebuild | 2 pages rendered / 2 files written last run; dependency test suite: 0 rendered, 0 written, ~0.2-0.3 s |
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

## Front-end weight (real pages)
- One shared JS file (`/assets/js/zoiris.js`, ~18 KB) replaces ~2.2 MB of Next.js/MapLibre bundles; one shared CSS file (~99 KB, Tailwind build); fonts/images shared, never duplicated per page.
- All main content is in the initial HTML (no client rendering); hero images preloaded; every `<img>` has width/height (CLS guard).
- **Not measured:** field Core Web Vitals (Search Console reports "not enough usage data") and Lighthouse lab runs (npm/Lighthouse unavailable in this environment: PowerShell blocks npm scripts). QA check #31 enforces a static performance budget as a proxy.
