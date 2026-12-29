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

## Results (149 rendered pages)
| Page type | Pages | Min score | Mean score | Mean unique-shingle ratio | Mean nearest similarity | Indexable |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| core | 12 | 97.5 | 99.4 | 0.547 | 0.116 | 12 |
| guide | 5 | 100.0 | 100.0 | 0.873 | 0.034 | 5 |
| location_hub | 19 | 100.0 | 100.0 | 0.351 | 0.193 | 19 |
| master_service | 14 | 100.0 | 100.0 | 0.545 | 0.145 | 14 |
| service_location | 99 | 75.5 | 80.9 | 0.069 | 0.446 | 11 |

**Final publication decisions:** PUBLISH: 61, NEEDS_REVIEW: 88 -> **61 indexable pages**, 88 live-but-noindex pages awaiting review.

## Why 88 city-service pages are held for review
They score 75.5-81.9. Each contains 278-848 words of sentences that appear nowhere else, **but** only ~7% of their 5-word phrases are unique: the legacy pages were assembled from a city template x service template with names substituted. That is the repetitive-cluster pattern the content rules prohibit, so the gate does not let them stay indexable without human review or new, genuinely local material.

Evidence on value (Search Console 16-month export): 10 of the 88 held pages ever received impressions (1455 impressions / 8 clicks in total). Priority rewrite queue:

| Impressions (16 mo) | Clicks | URL | Score |
| ---: | ---: | :--- | ---: |
| 736 | 2 | `/mobile-al/window-cleaning/` | 79.1 |
| 177 | 0 | `/mobile-al/pressure-washing/` | 79.5 |
| 123 | 0 | `/daphne-al/commercial-cleaning/` | 75.9 |
| 103 | 1 | `/orange-beach-al/vacation-rental-cleaning/` | 79.0 |
| 80 | 0 | `/spanish-fort-al/house-cleaning/` | 78.8 |
| 70 | 0 | `/west-mobile-al/pressure-washing/` | 81.5 |
| 66 | 0 | `/midtown-mobile-al/window-cleaning/` | 78.7 |
| 61 | 0 | `/foley-al/move-out-cleaning/` | 79.1 |
| 26 | 3 | `/dauphin-island-al/vacation-rental-cleaning/` | 81.1 |
| 13 | 2 | `/orange-beach-al/post-construction-cleanup/` | 79.4 |

## How a held page becomes indexable again
1. Rewrite it with genuinely local, service-specific material (real job photos, verified neighborhood/property facts, customer stories with permission) until it scores >= 85, **or**
2. Owner review: add a row to `data/quality/review_overrides.csv` (`url, APPROVED_PUBLISH, reviewer, date, evidence`) then run `python scripts/quality/score_pages.py --write-decisions` and rebuild.

## Coverage gate (pages removed entirely)
Huntsville hub + 5 Huntsville service pages and `/counties/madison-county-al/` are no longer rendered: their coverage status is `UNVERIFIED` (owner brief: North Alabama not confirmed). They now return the 404 page; links and the "select hubs like Huntsville" claim were removed from remaining pages (migration 002).
