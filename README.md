# Zoiris Cleaning Services LLC — Repository

Source repository for https://www.zoiriscleaningservices.com/ (residential & commercial cleaning, Mobile County and Baldwin County, Alabama).
**This repository is public** — never commit credentials, Search Console exports or private intelligence (see `.gitignore`).

## Layout
```text
.github/workflows/deploy.yml            CI: coverage -> opportunity graph -> build -> full QA -> GitHub Pages (public dist only)
.github/workflows/cloudflare-deploy.yml Manual, owner-authorized R2 + Worker deployment (staging/production/rollback)
content/                                guides + verified Google-review case studies
data/business.json                      verified business identity & content guardrails (no prices / hours / self-serving ratings)
data/geo/                               50-state + DC research geography (Census Gazetteer 2024, Vintage 2024 estimates, OMB CBSA, ZCTA, USGS GNIS AL)
data/coverage/                          verified service-coverage database (VERIFIED_ACTIVE / PLANNED_EXPANSION / UNVERIFIED / NOT_SERVED / INACTIVE)
data/locations/, data/services/, data/pages.json   curated page content
data/quality/                           publication decisions + owner review overrides
data/serp/                              SERP observations (organic vs Local Pack) + competitor registry
data/gsc/                               Search Console indexing snapshots
scripts/geo|coverage|opportunities|serp|gsc|quality|build|seo|deploy|validation|reports|migrations
src/templates, src/components           reusable HTML templates/components
workers/site-router/                    Cloudflare Worker (R2 static serving, redirects, 404, cache, Access-JWT auth) + tests
seo/audit/, seo/MASTER_EXECUTION_STATUS.md   audits, validation reports, progress ledger
```

## Pipeline
```bash
python scripts/coverage/build_coverage.py
python scripts/opportunities/build_opportunity_graph.py     # 125k+ opportunity records (gitignored output)
python scripts/serp/serp_engine.py snapshot
python scripts/gsc/gsc_report.py                            # needs a Search Console export in intel/gsc/
python scripts/build/build_site.py                          # incremental; --force for a clean build
python scripts/quality/score_pages.py --write-decisions     # publication gate
python scripts/build/build_site.py
python scripts/validation/run_full_qa.py --with-incremental # blocks deployment on any failure
python scripts/deploy/r2_publish.py --target local --bucket-dir .cache/r2-staging   # staging bucket
python scripts/reports/generate_audit_reports.py
```
Worker tests: `node workers/site-router/test/router.test.mjs` and `node workers/site-router/test/integration.test.mjs`.
Private dashboard preview (local only): `python -m http.server 8080 -d dist-private` → http://localhost:8080/serp-command-center/
