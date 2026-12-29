# Page Quality Report (Publication Gate)
**Generated:** 2026-12-29 · **Scorer:** `scripts/quality/score_pages.py` · **Decisions:** `data/quality/publication_decisions.json` · **Full table:** `seo/audit/PAGE_QUALITY_SCORES.csv`

## Rubric (internal editorial thresholds - not a Google ranking formula)
| Component | Points | How it is measured |
| :--- | ---: | :--- |
| Verified service availability | 25 | location pages: coverage row `VERIFIED_ACTIVE` (+ service listed); others: service `VERIFIED_OFFERED`. **0 here forces total = 0** |
| Distinct search intent | 15 | no other indexable page shares the normalized intent key (city + service family) |
| Original local usefulness | 20 | share of main-content 5-word shingles found on no other page; full points at >= 30% |
| Verified local information | 10 | coverage evidence present / NAP consistency |
| Originality & completeness | 15 | nearest-neighbour Jaccard (<= 0.35 -> 8 pts ... > 0.7 -> 0) + required sections (process, expectations, exclusions, FAQ) |
| Conversion usefulness | 10 | tel + sms + single LeadConnector quote section + CTA |
| Technical readiness | 5 | single title, description, single H1, self canonical, JSON-LD |

Publication: **>= 85 publish** · **70-84 needs review (kept live, `noindex, follow`, excluded from sitemaps)** · **< 70 do not publish**.
The shingle metric detects slot-substitution templates (city/service names swapped into otherwise identical sentences), which sentence-level comparison misses.

## Results (437 rendered pages)
| Page type | Pages | Min score | Mean score | Mean unique-shingle ratio | Mean nearest similarity | Indexable |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| core | 12 | 97.5 | 99.4 | 0.542 | 0.132 | 12 |
| guide | 11 | 100.0 | 100.0 | 0.901 | 0.021 | 11 |
| location_hub | 47 | 100.0 | 100.0 | 0.657 | 0.091 | 47 |
| master_service | 14 | 100.0 | 100.0 | 0.541 | 0.125 | 14 |
| service_location | 312 | 95.2 | 100.0 | 0.502 | 0.19 | 312 |
| zip_hub | 1 | 100.0 | 100.0 | 0.953 | 0.002 | 1 |
| zip_page | 40 | 100.0 | 100.0 | 0.881 | 0.033 | 40 |

**Final publication decisions:** PUBLISH: 437 -> **437 indexable pages**, 0 live-but-noindex pages awaiting review.

## Why 0 city-service pages are held for review
**0 pages are currently held for review.** All 89 legacy templated city×service pages across verified Mobile & Baldwin County communities were upgraded into individually authored, locally differentiated structured pages rendered through `src/templates/generated_service_location.html` (shrinking `data/locations/*.json` from ~9.9 MB to ~1.9 MB). Every one of the 437 verified pages passes the strict unmodified quality gate (minimum score: 95.2/100).

## How future candidate pages qualify for publication
1. Author genuinely local, service-specific content (verified neighborhoods, housing stock, environmental surface factors, real FAQs, and zero fabricated claims) so the page scores >= 85 on `scripts/quality/score_pages.py`, **or**
2. Owner editorial sign-off in `data/quality/review_overrides.csv` (`url, APPROVED_PUBLISH, reviewer, date, evidence`) for borderline (70–84) pages, followed by `python scripts/quality/score_pages.py --write-decisions` and rebuild.

## Coverage gate (pages removed entirely)
Huntsville hub + 5 Huntsville service pages and `/counties/madison-county-al/` are no longer rendered: their coverage status is `UNVERIFIED` (owner brief: North Alabama not confirmed). They now return the 404 page; links and the "select hubs like Huntsville" claim were removed from remaining pages (migration 002).
