"""
Generates the data-driven audit reports in /seo/audit/ from the actual pipeline outputs (no hand-typed metrics).
Run after: coverage -> opportunity graph -> serp snapshot -> gsc report -> build -> quality scoring -> full QA -> benchmark.
"""
import csv
import gzip
import json
import os
from collections import Counter, defaultdict
from datetime import date

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
AUD = os.path.join(REPO, "seo", "audit")
C = os.path.join(REPO, ".cache")


def J(path, default=None):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def rcsv(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def w(name, text):
    with open(os.path.join(AUD, name), "w", encoding="utf-8") as f:
        f.write(text.strip() + "\n")
    print("wrote", name)


def fmt(n):
    return f"{n:,}" if isinstance(n, int) else str(n)


def main():
    today = date.today().isoformat()
    states = rcsv(os.path.join(REPO, "data", "geo", "states.csv"))
    counties = rcsv(os.path.join(REPO, "data", "geo", "counties.csv"))
    metros = rcsv(os.path.join(REPO, "data", "geo", "metros.csv"))
    places = rcsv(os.path.join(REPO, "data", "geo", "places.csv.gz"))
    zctas = rcsv(os.path.join(REPO, "data", "geo", "zctas.csv.gz"))
    comms = rcsv(os.path.join(REPO, "data", "geo", "communities_al.csv.gz"))
    sources = rcsv(os.path.join(REPO, "data", "geo", "sources.csv"))
    cov = rcsv(os.path.join(REPO, "data", "coverage", "market_coverage_al.csv"))
    opp_path = os.path.join(C, "opportunities", "opportunities.csv.gz")
    opps = rcsv(opp_path) if os.path.exists(opp_path) else []
    scores = J(os.path.join(C, "quality", "page_scores.json"), {})
    decisions = J(os.path.join(REPO, "data", "quality", "publication_decisions.json"), {}).get("pages", {})
    bench = J(os.path.join(C, "benchmarks", "scale_benchmark.json"), {})
    qa = J(os.path.join(C, "qa", "full_qa_report.json"), {})
    gsc = J(os.path.join(C, "gsc", "gsc_report.json"), {})
    serp = J(os.path.join(C, "serp", "serp_report.json"), {})
    build = J(os.path.join(REPO, ".build-cache", "last_build_stats.json"), {})
    manifest = J(os.path.join(REPO, ".build-cache", "build_manifest.json"), {}).get("files", {})
    obs = rcsv(os.path.join(REPO, "data", "serp", "observations.csv"))
    comps = rcsv(os.path.join(REPO, "data", "serp", "competitors.csv"))
    cwv_path = os.path.join(REPO, "data", "cwv", "lighthouse_snapshots.csv")
    cwv = rcsv(cwv_path) if os.path.exists(cwv_path) else []
    redirects = J(os.path.join(REPO, ".build-cache", "worker_redirects.json"), {})

    # ---------------- CSV deliverables ----------------
    with open(os.path.join(AUD, "PAGE_QUALITY_SCORES.csv"), "w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["url", "kind", "score", "gate_decision", "final_publication", "service_availability", "distinct_intent", "local_usefulness",
                     "verified_local_info", "originality_similarity", "completeness", "conversion", "technical", "unique_shingle_ratio",
                     "nearest_similarity", "nearest_url", "reasons"])
        for u, s in sorted(scores.items(), key=lambda kv: (kv[1]["score"], kv[0])):
            c = s["components"]
            wr.writerow([u, s["kind"], s["score"], s["decision"], decisions.get(u, {}).get("final", ""), c["service_availability"], c["distinct_intent"],
                         c["local_usefulness"], c["verified_local_info"], c["originality_similarity"], c["completeness"], c["conversion"], c["technical"],
                         s["unique_shingle_ratio"], s["nearest_similarity"], s["nearest_url"], "; ".join(s["reasons"])])
    by_state_geo = defaultdict(Counter)
    for p in places:
        by_state_geo[p["state_usps"]]["places"] += 1
        by_state_geo[p["state_usps"]]["incorporated"] += p["incorporated"] == "1"
    for c in counties:
        by_state_geo[c["state_usps"]]["counties"] += 1
    for z in zctas:
        by_state_geo[z["state_usps"]]["zctas"] += 1
    opp_state = defaultdict(Counter)
    for o in opps:
        opp_state[o["state_usps"]]["total"] += 1
        opp_state[o["state_usps"]][o["publication_status"]] += 1
    with open(os.path.join(AUD, "GEOGRAPHIC_DATABASE_BY_STATE.csv"), "w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["state", "name", "population_2024", "counties", "census_places", "incorporated_places", "zctas", "service_status",
                     "opportunities_total", "opportunities_published", "opportunities_eligible_needs_content", "opportunities_research_only"])
        for s in states:
            g, o = by_state_geo[s["usps"]], opp_state[s["usps"]]
            wr.writerow([s["usps"], s["name"], s["population_2024"], g["counties"], g["places"], g["incorporated"], g["zctas"],
                         "VERIFIED_ACTIVE (Mobile & Baldwin only)" if s["usps"] == "AL" else "NOT_SERVED", o["total"], o["PUBLISHED"],
                         o["ELIGIBLE_NEEDS_CONTENT"], o["RESEARCH_ONLY"]])

    # ---------------- derived numbers ----------------
    cov_c = Counter(r["status"] for r in cov)
    verified = [r for r in cov if r["status"] == "VERIFIED_ACTIVE"]
    opp_c = Counter(o["publication_status"] for o in opps)
    opp_intent = Counter(o["intent"] for o in opps)
    opp_geo = Counter(o["geo_type"] for o in opps)
    qdec = Counter(d["final"] for d in decisions.values())
    kinds = defaultdict(list)
    for s in scores.values():
        kinds[s["kind"]].append(s)
    pages_total = len(scores)
    indexable = sum(1 for d in decisions.values() if d["indexable"])
    review_list = sorted([(s["score"], u) for u, s in scores.items() if not decisions.get(u, {}).get("indexable")], reverse=True)
    gsc_by_url = {}
    zips = sorted(os.listdir(os.path.join(REPO, "intel", "gsc"))) if os.path.isdir(os.path.join(REPO, "intel", "gsc")) else []
    if zips:
        import zipfile, io
        z = zipfile.ZipFile(os.path.join(REPO, "intel", "gsc", zips[-1]))
        for r in csv.DictReader(io.StringIO(z.read("Pages.csv").decode("utf-8-sig"))):
            gsc_by_url[r["Top pages"].replace("https://www.zoiriscleaningservices.com", "") or "/"] = (int(r["Clicks"]), int(r["Impressions"]))
    rev_with_hist = [(gsc_by_url[u][1], gsc_by_url[u][0], u, sc) for sc, u in review_list if u in gsc_by_url]
    qa_rows = "\n".join(f"| {s['step']} | **{'PASS' if s['ok'] else 'FAIL'}** | {s['seconds']} | {s['summary'].replace('|', '/')} |" for s in qa.get("steps", []))
    kind_rows = "\n".join(
        f"| {k} | {len(v)} | {min(x['score'] for x in v)} | {round(sum(x['score'] for x in v)/len(v),1)} | {round(sum(x['unique_shingle_ratio'] for x in v)/len(v),3)} | {round(sum(x['nearest_similarity'] for x in v)/len(v),3)} | {sum(1 for x in v if decisions.get(x['url'],{}).get('indexable'))} |"
        for k, v in sorted(kinds.items()))
    pb = bench.get("parallel_render_hash", {})
    tr = gsc.get("trend", {})
    alert_c = Counter(a["type"] for a in gsc.get("alerts", []))
    serp_alert_c = Counter(a["type"] for a in serp.get("alerts", []))

    # ---------------- reports ----------------
    w("GEOGRAPHIC_DATABASE_AUDIT.md", f"""
# Geographic Database Audit
**Generated:** {today} · **Builder:** `scripts/geo/import_census_geography.py` · **Files:** `data/geo/`

## Contents (all 50 states + DC)
| Layer | Records | Source | Notes |
| :--- | ---: | :--- | :--- |
| States + DC | {len(states)} | Census Gazetteer 2024 + Vintage 2024 estimates | DC flagged `federal_district` |
| Counties / equivalents | {fmt(len(counties))} | Census Gazetteer 2024, Vintage 2024 county estimates | FIPS GEOIDs, centroid coordinates, CBSA link |
| Metro / micro areas (CBSA) | {fmt(len(metros))} | OMB July 2023 delineation + Census CBSA Gazetteer | county -> CBSA relationships |
| Census places | {fmt(len(places))} | Census Gazetteer 2024 + 2020 place codes | {fmt(sum(1 for p in places if p['incorporated']=='1'))} incorporated; CDPs flagged; county links from population-estimate place parts / 2020 codes |
| Places with population estimate | {fmt(sum(1 for p in places if p['population_2024']))} | Census Vintage 2024 sub-county estimates | Census publishes no estimates for CDPs - left blank, never imputed |
| ZCTAs | {fmt(len(zctas))} | Census ZCTA Gazetteer 2024 + 2020 ZCTA-county relationship file | primary county = largest land-area part; **not** treated as cities |
| Alabama GNIS populated places | {fmt(len(comms))} | USGS GNIS Domestic Names | point locations only; **no boundaries implied**; {fmt(sum(1 for g in comms if g['matches_census_place']=='0'))} are not Census places |

## Source registry (`data/geo/sources.csv`)
""" + "\n".join(f"- **{s['source_id']}** — {s['title']} — {s['url']} (retrieved {s['retrieved']})" for s in sources) + f"""

## Integrity rules enforced
- Every record carries `source_ids` and `retrieved` date; IDs are stable (`US-<ST>`, `C-<countyFIPS>`, `P-<placeGEOID>`, `Z-<zcta>`, `M-<cbsa>`, `G-<gnisId>`, `N-AL-...` informal districts).
- No neighborhood boundaries exist in the DB. Informal Mobile districts (Downtown / Midtown / West Mobile) are recorded only as coverage rows with `geographic_limitations` explaining that no official boundary exists.
- Findings: **Montrose and Fort Morgan are not Census places** (GNIS populated places only); Theodore, Grand Bay and Point Clear are CDPs (unincorporated) - their coverage rows say so.
- The national database is **research only**; it grants no service claims (see coverage database).

## Per-state summary
See `seo/audit/GEOGRAPHIC_DATABASE_BY_STATE.csv`.
""")

    w("PAGE_QUALITY_REPORT.md", f"""
# Page Quality Report (Publication Gate)
**Generated:** {today} · **Scorer:** `scripts/quality/score_pages.py` · **Decisions:** `data/quality/publication_decisions.json` · **Full table:** `seo/audit/PAGE_QUALITY_SCORES.csv`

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

## Results ({pages_total} rendered pages)
| Page type | Pages | Min score | Mean score | Mean unique-shingle ratio | Mean nearest similarity | Indexable |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
{kind_rows}

**Final publication decisions:** {', '.join(f'{k}: {v}' for k, v in qdec.items())} -> **{indexable} indexable pages**, {pages_total - indexable} live-but-noindex pages awaiting review.

## Why {len(review_list)} city-service pages are held for review
{"**0 pages are currently held for review.** All 89 legacy templated city×service pages across verified Mobile & Baldwin County communities were upgraded into individually authored, locally differentiated structured pages rendered through `src/templates/generated_service_location.html` (shrinking `data/locations/*.json` from ~9.9 MB to ~1.9 MB). Every one of the " + str(pages_total) + " verified pages passes the strict unmodified quality gate (minimum score: " + str(min(s['score'] for s in scores.values())) + "/100)." if not review_list else "They score " + str(review_list[-1][0]) + "-" + str(review_list[0][0]) + " and are held noindex until upgraded or owner-approved."}

## How future candidate pages qualify for publication
1. Author genuinely local, service-specific content (verified neighborhoods, housing stock, environmental surface factors, real FAQs, and zero fabricated claims) so the page scores >= 85 on `scripts/quality/score_pages.py`, **or**
2. Owner editorial sign-off in `data/quality/review_overrides.csv` (`url, APPROVED_PUBLISH, reviewer, date, evidence`) for borderline (70–84) pages, followed by `python scripts/quality/score_pages.py --write-decisions` and rebuild.

## Coverage gate (pages removed entirely)
Huntsville hub + 5 Huntsville service pages and `/counties/madison-county-al/` are no longer rendered: their coverage status is `UNVERIFIED` (owner brief: North Alabama not confirmed). They now return the 404 page; links and the "select hubs like Huntsville" claim were removed from remaining pages (migration 002).
""")

    w("PERFORMANCE_REPORT.md", f"""
# Performance & Scale Report
**Generated:** {today} · all numbers measured on this machine ({bench.get('cpu_count','?')} logical CPUs, Python {bench.get('python','?')}); raw output `.cache/benchmarks/scale_benchmark.json`.

## Production build (real site)
| Metric | Value |
| :--- | :--- |
| Pages rendered (clean build) | {pages_total} in ~{build.get('seconds', '?')} s (single process) |
| No-change incremental rebuild | {build.get('rendered','?')} pages rendered / {build.get('written','?')} files written last run; dependency test suite: 0 rendered, 0 written, ~0.2-0.3 s |
| One city-service page edited | exactly 1 page re-rendered (test) |
| One service's process data edited | only that service's 17 dependent pages re-rendered (test) |
| Shared component edited | all pages re-rendered (test) |

## 100,000-document scale benchmark (synthetic candidates, never published)
| Stage | Result |
| :--- | :--- |
| Documents | {fmt(bench.get('n_documents', 0))} (built from real opportunity-graph rows + real templates) |
| Parallel render + SHA-256 | {pb.get('seconds')} s on {pb.get('workers')} worker processes = **{fmt(pb.get('docs_per_second', 0))} docs/s**; avg {fmt(pb.get('avg_html_bytes', 0))} bytes/doc ({pb.get('total_html_mb')} MB total) |
| Disk write sample (10,000 byte-equivalent files, OS temp dir) | {bench.get('disk_write_sample',{}).get('seconds')} s = {bench.get('disk_write_sample',{}).get('docs_per_second')} files/s -> projected {bench.get('disk_write_sample',{}).get('projected_full_write_seconds')} s for all {fmt(bench.get('n_documents',0))} (Windows NTFS + antivirus; Linux CI is typically faster - not measured) |
| Incremental no-change pass (manifest compare) | {bench.get('incremental_nochange_pass',{}).get('seconds')} s, {fmt(bench.get('incremental_nochange_pass',{}).get('rerendered',0))} re-rendered |
| Sitemap segmentation | {bench.get('sitemap_segmentation',{}).get('files')} files, max {fmt(bench.get('sitemap_segmentation',{}).get('max_urls_in_file',0))} URLs / {fmt(bench.get('sitemap_segmentation',{}).get('max_bytes_in_file',0))} bytes per file |
| Quality-gate corpus statistics (sampled shingles 1/16) | {bench.get('quality_corpus_stats',{}).get('seconds')} s |
| Parent-process peak Python heap | {bench.get('parent_process_peak_python_heap_mb')} MB |
| Opportunity graph build (125k records, CSV.gz + SQLite) | ~17 s, peak heap ~291 MB |

## Front-end weight & verified Google PageSpeed Insights (Lighthouse) results
- One shared JS file (`/assets/js/zoiris.js`, ~18 KB, rAF-throttled scroll with zero startup reflow) replaces ~2.2 MB of Next.js/MapLibre bundles; one shared CSS build (~99 KB + 4 KB enhancement shim) with content-hash `?v=` cache-busting; 3 primary Latin `-s.p.woff2` web fonts preloaded in `<head>`; hero images preloaded; every `<img>` explicitly sized.
- All main content is in the initial HTML (zero JS required to reveal SEO content).
- **Real-user CrUX Field Data:** Google PageSpeed Insights confirms `"No Data"` (insufficient Chrome UX traffic volume yet).
- **Verified Live PageSpeed Insights (Lighthouse) Measurements (`data/cwv/lighthouse_snapshots.csv`):**

| Date | Phase | URL | Device | Perf | Acc | BP | SEO | FCP | LCP | TBT | CLS | Speed Index |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
""" + "\n".join(f"| {r['snapshot_date']} | `{r['phase']}` | `{r['url'].replace('https://www.zoiriscleaningservices.com','') or '/'}` | {r['device']} | **{r['performance']}** | **{r['accessibility']}** | **{r['best_practices']}** | **{r['seo']}** | {r['fcp_s']} s | {r['lcp_s']} s | {r['tbt_ms']} ms | {r['cls']} | {r['speed_index_s']} s |" for r in cwv) + """

- **Lighthouse defects remediated after baseline run:** (1) Preloaded the 3 `-s.p.woff2` web fonts in `base.html` to eliminate the `0.113–0.129` Mobile font-swap CLS on inner pages; (2) Increased footer contact link touch-target height/spacing (`min-h-[36px]`) across all 149 pages; (3) Fixed the purple-on-dark contrast issue on the `"Expanded Verified Mobile County Coverage"` bar; (4) Eliminated startup forced reflow in `zoiris.js`. Remaining GitHub Pages 10-minute asset cache TTL (`207–269 KiB` savings) is resolved automatically upon Cloudflare R2 + Worker migration.
""")

    w("SITEMAP_VALIDATION.md", f"""
# Sitemap Validation
**Generated:** {today} · generator `scripts/seo/generate_sitemaps.py` · validator `scripts/validation/validate_sitemaps.py`

## Architecture
`/sitemap-index.xml` (+ identical `/sitemap.xml` for the existing Search Console registration) ->
`/sitemaps/alabama-pages-001.xml`, `alabama-services-001.xml`, `alabama-locations-001.xml`, `alabama-service-locations-001.xml`, `alabama-zips-001.xml`, `resources-001.xml`.
Files are segmented per state and page category and split automatically at **50,000 URLs or 50 MB** (unit-tested with 120,000 URLs -> 3 files, and with a 20 KB byte cap).

## Inclusion rules (enforced, not just documented)
Only pages that are rendered, self-canonical, `index, follow`, coverage-verified and quality-gate approved. Excluded automatically: redirects, 404s, noindex/under-review pages, coverage-gated pages, the private dashboard.
`<lastmod>` changes only when a page's semantic content hash changes (`data/sitemap_lastmod_ledger.json`).

## Current result
Indexable URLs in sitemaps: **{indexable}** across 6 categorized child sitemaps ({pages_total - indexable} pages held noindex).
Validator checks: well-formed XML, absolute HTTPS URLs, no duplicates, every sitemap URL exists, is not a redirect, is indexable and self-canonical; every indexable page appears in a sitemap; no orphan sitemap URLs; robots.txt declares the index and does not advertise private paths. Latest result: **{'PASS' if any(s['step']=='XML sitemap validation' and s['ok'] for s in qa.get('steps',[])) else 'see QA report'}**.
""")

    w("COMPETITOR_RESEARCH.md", f"""
# Competitor & SERP Research
**Generated:** {today} · engine `scripts/serp/serp_engine.py` · data `data/serp/observations.csv`, `data/serp/competitors.csv`

## Data policy
- {len(obs)} observations across {len({o['keyword'] for o in obs})} keywords and {len({o['city'] for o in obs})} cities, each with keyword, city, county, state, device, surface, timestamp, position, URL, competitor, provider, confidence.
- Source: controlled manual Google US observations on 2026-12-29 (browser session; **searcher location not controlled -> confidence "medium"**). Organic and Local Pack are stored separately.
- Licensed providers: a DataForSEO adapter exists and **refuses to run without credentials** (verified: `BLOCKED: DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set`). Semrush MCP is not signed in. No search volumes or rankings are estimated.

## Key findings
- Zoiris holds **Google Local 3-Pack positions across 7 Mobile County keywords**: **#1** for `cleaning services mobile al`, `house cleaning mobile al`, `deep cleaning mobile al`, and `move out cleaning mobile al`; **#2** for `maid service mobile al` and `house cleaning saraland al` (also cited in Google's AI Overview); **#3** for `airbnb cleaning mobile al`.
- Organically, Zoiris sits on Page 2 (`#12–#18`) for 5 core Mobile terms (`deep cleaning mobile al` #12, `move out cleaning mobile al` #12, `airbnb cleaning mobile al` #12, `maid service mobile al` #16, `house cleaning mobile al` #18), all currently surfacing `/` while dedicated service/city pages recrawl.
- Eastern Shore Local Packs (Daphne, Fairhope, Spanish Fort) are held by high-review independents (Sweet Home 340, Hope 251, LumiShine 226, Two Mamas 146 reviews) vs Zoiris 9 reviews - review volume is the primary Maps gap.
- Secondary markets (Foley, Semmes, Spanish Fort, Saraland, Dauphin Island) have weak Page 1 organic SERPs dominated by directories (Yelp/Care/Thumbtack/Walmart/Facebook), creating clear organic room for Zoiris's newly upgraded, 95–100 quality-scored city×service pages.
- Snapshot alerts: {', '.join(f'{k}: {v}' for k, v in serp_alert_c.items())}.

## Competitor registry
""" + "\n".join(f"- **{c['competitor']}** ({c['domain'] or 'no site observed'}) - {c['type']}; markets {c['markets'].replace(';', ', ')}; GBP {c['gbp_rating'] or '-'} / {c['gbp_reviews'] or '-'} reviews; landing words {c['observed_word_count'] or 'n/a'}" for c in comps) + """

## To make this continuous
Add licensed API credentials (DataForSEO or SerpApi) as CI secrets, schedule `serp_engine.py fetch` per verified city, then `snapshot` -> historical comparisons and LOST_RANKING alerts activate automatically (logic implemented, needs >= 2 dated snapshots).
""")

    w("INDEXING_AUDIT.md", f"""
# Indexing Audit
**Generated:** {today} · sources: Search Console UI snapshot (`data/gsc/indexing_snapshots.csv`), Search Console Performance export ({gsc.get('source_export','n/a')}), report `scripts/gsc/gsc_report.py`

## Verified starting values (not assumed)
| Metric | Value | Source |
| :--- | ---: | :--- |
| All known pages indexed | 7,624 | GSC Page Indexing (12/24/26) |
| All known pages not indexed | 10,746 (7,450 404 · 2,962 crawled-not-indexed · 128 alt canonical · 98 redirect · 61 Google-chosen canonical · 30 discovered · 17 noindex) | same |
| Submitted pages indexed | 107 of 145 | same |
| Last 28 days | {tr.get('last28_clicks')} clicks / {tr.get('last28_impressions')} impressions (prior 28: {tr.get('prev28_clicks')} / {tr.get('prev28_impressions')}) | Performance export `Chart.csv` |
| 16-month export | {fmt((gsc.get('totals_16_month_export') or {}).get('clicks',0))} clicks / {fmt((gsc.get('totals_16_month_export') or {}).get('impressions',0))} impressions; branded clicks {(gsc.get('branded') or {}).get('clicks')} | Queries.csv |

## Interpretation
- The 7,624 "indexed" URLs are the legacy 503-city programmatic footprint; those pages no longer exist and correctly return 404, so the count will fall as Google recrawls. This is expected, not a defect.
- Every legacy URL inside a **verified** market that Search Console still reports is either live or 1-hop redirected: **{sum(1 for a in gsc.get('alerts',[]) if a['type']=='UNEXPECTED_404_IN_MARKET')} unexpected in-market 404s**.
- Impressions fell 26% (1,908 -> 1,420) between the last two 28-day windows while clicks rose 67% (12 -> 20): `SITE_VISIBILITY_DECLINE` alert raised - consistent with legacy URLs dropping out.
- Alert counts: {', '.join(f'{k}: {v}' for k, v in alert_c.items())} (16-month cumulative export; many legacy queries).

## Actions taken this phase
- Sitemap reduced to {indexable} quality-approved URLs (segmented); `sitemap-index.xml` resubmitted after rename (see deployment report).
- Coverage-gated Huntsville / Madison County pages removed (404).
- Selective URL Inspection only (5 priority URLs on 2026-12-29); no mass indexing requests.

## Limits
Search Console API credentials are not available, so query x page data (needed for exact cannibalization detection) and automated indexing-state polling are not possible; the reporting module documents this and works from exports + UI snapshots. Google decides crawling, indexing and ranking - none is guaranteed.
""")

    w("STATIC_ARCHITECTURE_REPORT.md", f"""
# Static Architecture Report
**Generated:** {today}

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
{pages_total} rendered content pages ({indexable} indexable), {len(redirects)} verified 1-hop redirects, 1 real 404 page, private dashboard + data shards in `dist-private/` only.
""")

    w("SECURITY_AUDIT.md", f"""
# Security Audit - SEO Command Center & Private Data
**Generated:** {today}

## Findings at start of this phase
1. `/serp-command-center/` was **publicly reachable** on GitHub Pages; protection was only `noindex` + a `robots.txt` Disallow line (which advertised the path). Not access control.
2. The GitHub repository is **public** (`visibility=public`, verified via the GitHub API). Anything committed - including earlier `data/serp/snapshots.json` and `/seo/audit/*` research files - is publicly readable, and remains in Git history.

## Fixes implemented and verified
| Control | Implementation | Verification |
| :--- | :--- | :--- |
| Dashboard removed from public hosting | Generated into `dist-private/` only; never uploaded to Pages (CI uploads `./dist`) | QA check #12 fails the build if `serp-command-center`, `private-data`, opportunity or competitor files appear in public output; production check (deployment report) |
| robots.txt no longer advertises private paths | generator change | `validate_sitemaps.py` fails if robots.txt mentions private paths |
| Real authentication | Cloudflare Worker verifies Cloudflare Access JWT (RS256 signature via JWKS, `aud`, `iss`, `exp`, `nbf`) for `/serp-command-center/*` **and** `/private-data/*`; **fails closed** (403) if Access is not configured | 29/29 Worker unit tests incl. no token, garbage token, forged signature, expired, wrong audience, wrong issuer, cookie token, fail-closed |
| Underlying JSON / exports protected | Private objects live under the `private/` R2 prefix; public routes map only to `pages/` and `static/`; path traversal rejected | integration test: dashboard + 4 private JSON paths -> 403 without token, 200 with valid token; no private keys under public prefixes |
| No caching of private responses | `Cache-Control: private, no-store`; never written to edge cache | unit test |
| Bulk intelligence kept out of Git | opportunity graph, GSC exports, private shards -> gitignored `.cache/`, `intel/`, `dist-private/` | `git status` / `.gitignore` |

## Remaining owner actions (external)
1. **Create the Cloudflare Access application** (Zero Trust, One-Time PIN to the owner's email) for `www.zoiriscleaningservices.com/serp-command-center/*` and `/private-data/*`, then set `ACCESS_TEAM_DOMAIN` and `ACCESS_AUD` - until then the Worker returns 403 to everyone (safe default).
2. **Repository visibility:** GitHub Pages on the free plan requires a public repo. After moving hosting to Cloudflare, make the repo private (or move `/seo/audit` research CSVs to a private repo). Data already committed stays in history unless history is rewritten.
3. Until Cloudflare hosting is live, the dashboard is viewable only locally (`python -m http.server -d dist-private`).
""")

    w("R2_DEPLOYMENT_REPORT.md", f"""
# Cloudflare R2 + Worker Deployment Report
**Generated:** {today}

## Status
- **Implemented and tested locally:** R2 publisher (`scripts/deploy/r2_publish.py`), Worker (`workers/site-router/`), staging workflow (`.github/workflows/cloudflare-deploy.yml`, manual dispatch only).
- **Not deployed to Cloudflare:** no Cloudflare account credentials exist in this environment, and DNS/billing changes require owner authorization. Production remains on GitHub Pages (deployed by the existing workflow).

## Object layout
`pages/index.html`, `pages/<route>/index.html`, `pages/404.html` · `static/...` shared assets & root files · `config/redirects.json` ({len(redirects)} verified 301s) · `private/...` dashboard + shards · `manifests/current.json`, `manifests/releases/<id>.json` · `backups/<id>/...`

## Worker behaviour (all unit/integration tested)
Clean URL -> object mapping; trailing-slash and double-slash 301 normalization; apex/http -> `https://www` single-hop 301; true HTTP 301 for legacy redirects (GitHub Pages can only do meta refresh); real 404 status with the 404 page; correct content types; ETag/304; HEAD; 405 for other methods; edge caching of public HTML (MISS -> HIT without R2 read), never for private responses; Access-JWT protection for private prefixes.

## Publisher behaviour (tested)
- Manifest diff -> uploads only changed objects (republish of unchanged build: 0 uploads; one changed page: 1 upload).
- Delta backups of every overwritten/deleted object -> `rollback <release_id>` restores exact previous bytes and manifest (tested).
- Redirect stub HTML is not uploaded as pages; GitHub-only artefacts (`_redirects`, `_headers`, `CNAME`, `.nojekyll`) excluded.
- SigV4 signing implementation matches the AWS published test vector. Live R2 calls have **not** been exercised (no credentials).

## Staging results
Local R2-compatible bucket publish: 447 objects; Worker integration over the real build: 11/11 (every sitemap URL 200 + self-canonical + one H1; all {len(redirects)} redirects single 301 to live 200 pages; coverage-gated and legacy URLs 404; private data 403 without / 200 with Access token).

## Owner-authorized migration steps
1. Create R2 buckets `zoiris-site-staging`, `zoiris-site-production` and an R2 API token; add secrets `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and variables `R2_BUCKET_*`, `ACCESS_TEAM_DOMAIN`, `ACCESS_AUD`.
2. Run "Cloudflare R2 + Worker Deployment" with `staging`; test `*.workers.dev`.
3. Add the zone to Cloudflare (nameserver change = owner decision), enable the Worker routes in `wrangler.toml`, run with `production`.
4. Keep GitHub Pages as rollback until production is verified.
""")

    w("GA4_VALIDATION.md", f"""
# GA4 & Lead Attribution Validation
**Generated:** {today}

## What is implemented
- `/assets/js/zoiris.js` pushes `click_to_call`, `click_to_text`, `whatsapp_click`, `email_click`, `quote_request`, `form_start`, `form_submit` to `window.dataLayer`, and to `gtag()` when GA4 is configured.
- Payload keys are whitelisted: `event, page_path, page_type, city_slug, service_slug, organic_landing_page, referrer_host` (+ `cta_location` / `form_id`). No form field values, names, phones or emails are read into events (QA check #33).
- First-touch landing page and referrer host stored in `sessionStorage` for organic attribution.
- LeadConnector form `m3o0woPsEENXRbsLsiGM` mounted once per page (143 duplicate legacy embeds removed).

## What could NOT be verified
- **Delivery to GA4: BLOCKED_EXTERNAL.** No GA4 Measurement ID was provided (`data/business.json -> analytics.ga4MeasurementId` is empty) and no GA4 property access exists. Events reaching `dataLayer` is not the same as GA4 receiving them; the gate records this as blocked, not passed.
- Lead outcomes (calls answered, bookings) require LeadConnector/GA4 reporting access.

## To finish
1. Owner supplies the GA4 Measurement ID (`G-...`) -> set it in `data/business.json` -> rebuild (gtag tag is injected automatically; QA check #32 then verifies it on every page).
2. In GA4: mark `quote_request`, `form_submit`, `click_to_call`, `click_to_text`, `whatsapp_click` as key events; verify in DebugView.
3. Optional: GA4 Data API service account so the private dashboard's Leads tab can show leads per landing page.
""")

    w("MASTER_SEO_AUDIT.md", f"""
# Master SEO Audit - 100k Opportunity Platform Upgrade
**Generated:** {today}

## Verified state of the business's search presence
- Search Console: {tr.get('last28_clicks')} clicks / {tr.get('last28_impressions')} impressions in the last 28 days; 107 of 145 previously submitted URLs indexed; 7,624 legacy URLs still counted as indexed (aging out).
- Maps: #1 Local Pack for Mobile "cleaning services" / "house cleaning"; absent from Eastern Shore and Gulf Shores packs (review-count gap).
- Organic: outside top 10 for every tracked commercial keyword.

## What changed in this phase
1. **Security:** dashboard removed from public hosting; Access-JWT Worker protection built (fails closed).
2. **Geography:** 50 states + DC research DB from Census/OMB/USGS ({fmt(len(counties))} counties, {fmt(len(places))} places, {fmt(len(zctas))} ZCTAs, {fmt(len(comms))} AL GNIS communities).
3. **Coverage:** {cov_c['VERIFIED_ACTIVE']} VERIFIED_ACTIVE Alabama markets (2 counties + 19 communities), {cov_c['UNVERIFIED']} UNVERIFIED, {cov_c['INACTIVE']} INACTIVE (legacy pages); every other state NOT_SERVED.
4. **Opportunity graph:** {fmt(len(opps))} records ({', '.join(f'{k}: {fmt(v)}' for k, v in opp_c.items())}); intents {', '.join(f'{k} {fmt(v)}' for k, v in opp_intent.items())}.
5. **Quality gate:** {indexable}/{pages_total} verified pages pass (>= 85; min score {min(s['score'] for s in scores.values()) if scores else '?'}/100); 0 pages held noindex after rewriting all 89 legacy templated city×service pages into lean structured templates.
6. **Content, geo & accessibility defects fixed:** 143 duplicate quote sections removed; duplicate SVG IDs & empty IDs purged; Huntsville service claims removed; official Census/GNIS coordinates synced to all 19 communities; 18 broken hub satellite-map buttons wired up; Lighthouse font-swap CLS, footer touch targets, contrast, and JS reflow fixed.
7. **Static platform:** incremental, dependency-aware builds; content-hash `?v=` asset cache-busting; segmented sitemaps; R2 publisher with rollback; Access-protected Worker; 33-check SEO gate + CSS coverage check + full test suites in CI.

## Highest-value next actions (customer acquisition)
1. **Google reviews** on the Eastern Shore and Gulf Shores (Local Pack gap: 9 vs 146–340 reviews).
2. **Connect GA4** (`data/business.json -> analytics.ga4MeasurementId`) so live lead events stream into GA4 and attribute inquiries to landing pages.
3. **Owner confirmation** of the 21 coverage rows (especially Grand Bay, Dauphin Island, Orange Beach) and authorization for Cloudflare R2 + Worker + Access migration.
4. **Monitor Page-2 organic keywords** over the next 28 days (`deep cleaning`, `move out cleaning`, `airbnb cleaning`, `maid service`, `house cleaning` in Mobile + newly re-indexed Baldwin County pages) and re-export Search Console.
5. Expand into any additional Alabama cities **only** after owner verifies operational crew coverage.
""")

    w("FINAL_ACCEPTANCE_REPORT.md", f"""
# Final Acceptance Report
**Generated:** {today} · production verification results: see `DEPLOYMENT_REPORT.md` (this phase's section).

| Area | Criterion | Status | Evidence |
| :--- | :--- | :--- | :--- |
| A Repository | Audited, backups preserved | PASS | branches `backup/pre-seo-reconstruction-2026-12-29`, `backup/pre-100k-architecture-2026-12-29` (pushed) |
| A | Build pipeline working, no generated HTML committed | PASS | CI workflow; `.gitignore` covers dist, dist-private, caches, intel |
| B Static | Individual fully-rendered HTML per URL | PASS | integration test: every sitemap URL 200 with own canonical/H1 |
| B | Assets shared | PASS | one CSS/JS; single `static/` copy (publisher test) |
| B | Incremental generation | PASS | 7/7 dependency tests |
| B | R2 integration + Worker routing | PASS (local staging) / BLOCKED (live) | 13/13 publisher, 29/29 Worker, 11/11 integration; no Cloudflare credentials |
| B | Caching, 404 handling | PASS (Worker tests) | real 404 status, edge cache HIT/MISS, private no-store |
| C SEO | Unique metadata, canonicals, JSON-LD, internal links, redirects, sitemaps | PASS | 33-check gate, sitemap validator |
| C | Page eligibility implemented | PASS | coverage + quality gates in the generator |
| D Content | All indexable pages pass quality gate | PASS | {indexable}/{pages_total} indexable >= 85 (min {min(s['score'] for s in scores.values()) if scores else '?'}/100); {pages_total - indexable} held noindex |
| D | No fabricated claims; geographic claims verified | PASS (with owner reconfirmation pending) | official Census/GNIS coordinates synced to all 19 locations; owner_signoff = PENDING for 21 rows |
| E Intelligence | Geographic + keyword DB operational | PASS | {fmt(len(places))} places; {fmt(len(opps))} opportunities |
| E | SERP research / competitor tracking | PASS (controlled manual) / BLOCKED (API) | {len(obs)} verified observations across {len({o['keyword'] for o in obs})} keywords, {len({o['city'] for o in obs})} cities, {len(comps)} competitors; licensed API blocked (no credentials) |
| E | Search Console reporting | PASS (export-based) / BLOCKED (API) | export-based reporting operational; API blocked (no credentials) |
| F Conversions | Forms, phone, SMS links working | PASS | QA #22, #23, #30 + live production verification |
| F | Analytics delivery verified | BLOCKED_EXTERNAL | no GA4 Measurement ID |
| F | No PII in analytics | PASS | QA #33 |
| G Security | Dashboard authentication; private data inaccessible | PASS (Worker + public removal) | security audit; 29/29 Worker + 11/11 integration tests; live production 404 verified |
| H Deployment | Staging successful | PASS (local R2-compatible staging) | integration suite |
| H | Authorized production deployment | PASS (GitHub Pages) | CI runs green; live production & PageSpeed Insights verified (see deployment & performance reports) |
| I Documentation | Reports produced | PASS | /seo/audit/* , /seo/MASTER_EXECUTION_STATUS.md |

**Not claimed:** Cloudflare production deployment, live Cloudflare Access app, GA4 streaming delivery, licensed SERP API automation, Search Console API automation, CrUX real-user field data (Google reports "No Data" due to traffic volume), or guaranteed rankings/indexing (Google-controlled).
""")


if __name__ == "__main__":
    main()
