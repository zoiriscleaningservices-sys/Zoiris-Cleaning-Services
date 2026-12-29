# Indexing Audit
**Generated:** 2026-12-29 · sources: Search Console UI snapshot (`data/gsc/indexing_snapshots.csv`), Search Console Performance export (zoiriscleaningservices.com-Performance-on-Search-2026-12-29.zip), report `scripts/gsc/gsc_report.py`

## Verified starting values (not assumed)
| Metric | Value | Source |
| :--- | ---: | :--- |
| All known pages indexed | 7,624 | GSC Page Indexing (12/24/26) |
| All known pages not indexed | 10,746 (7,450 404 · 2,962 crawled-not-indexed · 128 alt canonical · 98 redirect · 61 Google-chosen canonical · 30 discovered · 17 noindex) | same |
| Submitted pages indexed | 107 of 145 | same |
| Last 28 days | 20 clicks / 1420 impressions (prior 28: 12 / 1908) | Performance export `Chart.csv` |
| 16-month export | 256 clicks / 101,745 impressions; branded clicks 48 | Queries.csv |

## Interpretation
- The 7,624 "indexed" URLs are the legacy 503-city programmatic footprint; those pages no longer exist and correctly return 404, so the count will fall as Google recrawls. This is expected, not a defect.
- Every legacy URL inside a **verified** market that Search Console still reports is either live or 1-hop redirected: **0 unexpected in-market 404s**.
- Impressions fell 26% (1,908 -> 1,420) between the last two 28-day windows while clicks rose 67% (12 -> 20): `SITE_VISIBILITY_DECLINE` alert raised - consistent with legacy URLs dropping out.
- Alert counts: PAGE_ONE_OPPORTUNITY: 349, HIGH_IMPRESSIONS_LOW_CTR: 444, SITE_VISIBILITY_DECLINE: 1 (16-month cumulative export; many legacy queries).

## Actions taken this phase
- Sitemap reduced to 777 quality-approved URLs (segmented); `sitemap-index.xml` resubmitted after rename (see deployment report).
- Coverage-gated Huntsville / Madison County pages removed (404).
- Selective URL Inspection only (5 priority URLs on 2026-12-29); no mass indexing requests.

## Limits
Search Console API credentials are not available, so query x page data (needed for exact cannibalization detection) and automated indexing-state polling are not possible; the reporting module documents this and works from exports + UI snapshots. Google decides crawling, indexing and ranking - none is guaranteed.
