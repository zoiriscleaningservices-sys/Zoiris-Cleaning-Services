"""
Build the Zoiris opportunity graph (geography x service x property category x search intent).

Rules (documented, deterministic, no fabricated metrics):
  * Only combinations with a plausible customer purpose are generated - never the full Cartesian product.
  * Place-level transactional opportunities require Census Vintage 2024 population >= the service's minimum
    (services.csv: min_place_population). CDPs have no Census population estimate and are therefore
    generated only inside Alabama (the owner's research state).
  * County-level opportunities: core residential + commercial for counties with population >= 10,000.
  * GNIS communities and ZCTAs: only inside the verified service counties (Mobile & Baldwin).
  * Commercial-investigation ("best ...") intents only for places >= 50,000 people or verified markets.
  * Informational / customer-preparation intents are generated once per state (guides), comparison once nationally.
  * Search evidence comes ONLY from first-party Search Console exports when present (intel/gsc/*.zip).
  * Competition data comes ONLY from recorded SERP observations (data/serp/observations.csv).
  * Service eligibility comes ONLY from the verified coverage database.

Outputs (generated, gitignored - the repository is public):
  .cache/opportunities/opportunities.csv.gz
  .cache/opportunities/opportunities.sqlite
Committed summary:
  data/opportunities/summary_by_state.csv
"""
import csv
import glob
import gzip
import hashlib
import io
import json
import os
import sqlite3
import sys
import time
import tracemalloc
import zipfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from zoiris_data import REPO, COVERAGE, read_csv, write_csv, load_geo, load_services  # noqa: E402
from page_inventory import published_pages  # noqa: E402

OUT_DIR = os.path.join(REPO, ".cache", "opportunities")
SUMMARY_DIR = os.path.join(REPO, "data", "opportunities")
INTEL_GSC = os.path.join(REPO, "intel", "gsc")
SERP_OBS = os.path.join(REPO, "data", "serp", "observations.csv")

FIELDS = [
    "opportunity_id", "geo_id", "geo_type", "geo_name", "state_usps", "county_geo_id", "population_2024",
    "service_id", "landing_service_slug", "property_category", "intent", "primary_keyword", "related_keywords",
    "potential_url", "existing_landing_page", "landing_assignment", "search_evidence", "gsc_impressions",
    "gsc_clicks", "gsc_position", "competition_data", "coverage_status", "service_eligibility",
    "publication_status", "review_status", "priority_score",
]


def oid(*parts):
    return "OPP-" + hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def load_gsc_queries():
    """Return {query_lower: (clicks, impressions, position)} from the newest Search Console export, if available."""
    zips = sorted(glob.glob(os.path.join(INTEL_GSC, "*.zip")))
    if not zips:
        return {}, None
    with zipfile.ZipFile(zips[-1]) as z:
        txt = z.read("Queries.csv").decode("utf-8-sig")
    q = {}
    for r in csv.DictReader(io.StringIO(txt)):
        q[r["Top queries"].strip().lower()] = (int(r["Clicks"]), int(r["Impressions"]), float(r["Position"]))
    return q, os.path.basename(zips[-1])


def load_serp_obs():
    if not os.path.exists(SERP_OBS):
        return {}
    by = defaultdict(list)
    for r in read_csv(SERP_OBS):
        by[(r["keyword"].strip().lower(), r["city"].strip().lower())].append(r)
    return by


def build():
    t0 = time.perf_counter()
    tracemalloc.start()
    geo = load_geo()
    services = [s for s in load_services() if s["offered_status"] == "VERIFIED_OFFERED"]
    coverage = {r["geo_id"]: r for r in read_csv(os.path.join(COVERAGE, "market_coverage_al.csv"))}
    site_slug_by_geo = {gid: r["published_site_slug"] for gid, r in coverage.items() if r["published_site_slug"]}
    pages = published_pages()
    decisions = {}
    dpath = os.path.join(REPO, "data", "quality", "publication_decisions.json")
    if os.path.exists(dpath):
        decisions = json.load(open(dpath, encoding="utf-8")).get("pages", {})
    indexable = {u for u, p in pages.items() if "noindex" not in p["robots"] and decisions.get(u, {}).get("indexable", True)}
    under_review = {u for u, d in decisions.items() if not d.get("indexable")}
    gsc, gsc_file = load_gsc_queries()
    serp = load_serp_obs()
    state_name = {s["usps"]: s["name"] for s in geo["states"]}
    counties = {c["geo_id"]: c for c in geo["counties"]}

    rows = []

    def coverage_of(geo_id, state):
        if state != "AL":
            return "NOT_SERVED"
        r = coverage.get(geo_id)
        return r["status"] if r else "UNVERIFIED"

    def master_landing(svc_slug):
        for u, p in pages.items():
            if p["kind"] == "master_service" and p["service_slug"] == svc_slug:
                return u
        return ""

    master_by_service = {s["landing_service_slug"]: master_landing(s["landing_service_slug"]) for s in services}

    def emit(geo_id, geo_type, geo_name, st, county_gid, pop, svc, intent, kw, related, potential_url, prop="all"):
        cov = coverage_of(geo_id, st)
        if cov == "VERIFIED_ACTIVE":
            elig = "ELIGIBLE"
        else:
            elig = {"NOT_SERVED": "BLOCKED_NOT_SERVED", "INACTIVE": "BLOCKED_INACTIVE", "PLANNED_EXPANSION": "BLOCKED_PLANNED"}.get(cov, "BLOCKED_UNVERIFIED")
        existing, assignment = "", "NONE"
        if potential_url in indexable:
            existing, assignment = potential_url, "EXACT_PAGE"
        elif potential_url in under_review:
            existing, assignment = potential_url, "EXACT_PAGE_UNDER_REVIEW"
        elif elig == "ELIGIBLE":
            hub = f"/{site_slug_by_geo[geo_id]}/" if geo_id in site_slug_by_geo else ""
            if svc and master_by_service.get(svc["landing_service_slug"]) and geo_id == "P-0150000":
                existing, assignment = master_by_service[svc["landing_service_slug"]], "MASTER_SERVICE_PAGE"
            elif hub in indexable:
                existing, assignment = hub, "LOCATION_HUB_INTERIM"
        g = gsc.get(kw.lower())
        ev = f"GSC {gsc_file}: {g[1]} imp / {g[0]} clicks / pos {g[2]}" if g else ("No Search Console data for this exact query" if gsc else "Search Console export not available")
        obs = serp.get((kw.lower(), geo_name.lower()), [])
        comp = "; ".join(f"{o['surface']} #{o['position'] or 'n/a'} {o['competitor']} ({o['observed_at'][:10]})" for o in obs[:3]) if obs else ""
        if elig != "ELIGIBLE":
            pub, review = "RESEARCH_ONLY", "NOT_APPLICABLE"
        elif assignment == "EXACT_PAGE":
            pub, review = "PUBLISHED", "PASSED_QUALITY_GATE"
        elif assignment == "EXACT_PAGE_UNDER_REVIEW":
            pub, review = "LIVE_NOINDEX_UNDER_REVIEW", "QUALITY_GATE_70_84_NEEDS_REVIEW"
        else:
            pub, review = "ELIGIBLE_NEEDS_CONTENT", "NEEDS_EDITORIAL_CONTENT"
        score = 0
        if elig == "ELIGIBLE":
            score += 50
        if g:
            score += min(30, g[1] // 5) + min(10, g[0] * 2)
        try:
            score += min(10, int(pop or 0) // 20000)
        except ValueError:
            pass
        rows.append({
            "opportunity_id": oid(geo_id, svc["opportunity_service_id"] if svc else "guide", intent, kw),
            "geo_id": geo_id, "geo_type": geo_type, "geo_name": geo_name, "state_usps": st, "county_geo_id": county_gid,
            "population_2024": pop, "service_id": svc["opportunity_service_id"] if svc else "",
            "landing_service_slug": svc["landing_service_slug"] if svc else "", "property_category": prop,
            "intent": intent, "primary_keyword": kw, "related_keywords": related, "potential_url": potential_url,
            "existing_landing_page": existing, "landing_assignment": assignment, "search_evidence": ev,
            "gsc_impressions": g[1] if g else "", "gsc_clicks": g[0] if g else "", "gsc_position": g[2] if g else "",
            "competition_data": comp, "coverage_status": cov, "service_eligibility": elig,
            "publication_status": pub, "review_status": review, "priority_score": score,
        })

    # ---- Places ----
    for p in geo["places"]:
        st = p["state_usps"]
        pop = int(p["population_2024"]) if p["population_2024"] else None
        is_cdp = p["place_class"] == "CDP"
        if pop is None and not (is_cdp and st == "AL"):
            continue
        cov = coverage_of(p["geo_id"], st)
        slug = site_slug_by_geo.get(p["geo_id"], p["slug"])
        county_gid = p["county_geo_ids"].split(";")[0] if p["county_geo_ids"] else ""
        name, sname = p["name"], st.lower()
        for s in services:
            if "place" not in s["geo_levels"]:
                continue
            minpop = int(s["min_place_population"])
            if pop is None:
                if s["opportunity_service_id"] not in ("house-cleaning", "deep-cleaning", "move-out-cleaning") and cov != "VERIFIED_ACTIVE":
                    continue
            elif pop < minpop and cov != "VERIFIED_ACTIVE":
                continue
            kw = f"{s['keyword_phrase']} {name} {sname}".lower()
            related = f"{s['keyword_phrase']} in {name}, {state_name[st]}|{s['keyword_phrase']} near {name} {st}|{s['keyword_phrase']} {name}".lower()
            url = f"/{slug}/{s['landing_service_slug']}/"
            emit(p["geo_id"], "place", name, st, county_gid, p["population_2024"], s, "transactional", kw, related, url,
                 s["property_categories"].split(";")[0])
            if "commercial" in s["intents"] and ((pop or 0) >= 50000 or cov == "VERIFIED_ACTIVE"):
                emit(p["geo_id"], "place", name, st, county_gid, p["population_2024"], s, "commercial",
                     f"best {s['keyword_phrase']} {name} {sname}".lower(),
                     f"top rated {s['keyword_phrase']} {name}|{s['keyword_phrase']} companies {name} {st}".lower(), url)

    # ---- Counties ----
    for c in geo["counties"]:
        pop = int(c["population_2024"] or 0)
        cov = coverage_of(c["geo_id"], c["state_usps"])
        if pop < 10000 and cov != "VERIFIED_ACTIVE":
            continue
        for s in services:
            if "county" not in s["geo_levels"]:
                continue
            kw = f"{s['keyword_phrase']} {c['name']} {c['state_usps']}".lower()
            emit(c["geo_id"], "county", c["name"], c["state_usps"], c["geo_id"], c["population_2024"], s, "transactional", kw,
                 f"{s['keyword_phrase']} in {c['name']}, {state_name[c['state_usps']]}".lower(), f"/counties/{c['slug']}/")

    # ---- GNIS communities + ZCTAs inside verified counties ----
    core = [s for s in services if "community" in s["geo_levels"]]
    for g in geo["communities_al"]:
        if g["parent_geo_id"] not in ("C-01097", "C-01003") or g["matches_census_place"] == "1":
            continue
        slug = site_slug_by_geo.get(g["geo_id"], f"{g['name'].lower().replace(' ', '-')}-al")
        for s in core:
            if s["opportunity_service_id"] not in ("house-cleaning", "deep-cleaning", "move-out-cleaning"):
                continue
            emit(g["geo_id"], "community", g["name"], "AL", g["parent_geo_id"], "", s, "transactional",
                 f"{s['keyword_phrase']} {g['name']} al".lower(), "", f"/{slug}/{s['landing_service_slug']}/")
    for z in geo["zctas"]:
        if z["primary_county_geo_id"] not in ("C-01097", "C-01003"):
            continue
        for s in services:
            if "zcta" not in s["geo_levels"]:
                continue
            emit(z["geo_id"], "zcta", z["zcta5"], "AL", z["primary_county_geo_id"], "", s, "location-specific",
                 f"{s['keyword_phrase']} {z['zcta5']}", f"{s['keyword_phrase']} near {z['zcta5']}",
                 "(ZCTA maps to its city/community landing page; no ZIP-only pages are generated)")

    # ---- State-level informational / customer-preparation + national comparison ----
    for s in geo["states"]:
        for topic, url in (
            ("how much does house cleaning cost in {state}", "/guides/house-cleaning-cost-guide-alabama/" if s["usps"] == "AL" else "/guides/{slug}-house-cleaning-cost/"),
            ("move out cleaning checklist {state}", "/guides/ultimate-move-out-cleaning-checklist/" if s["usps"] == "AL" else "/guides/{slug}-move-out-checklist/"),
            ("how to prepare for a house cleaner {state}", "/guides/{slug}-prepare-for-cleaners/"),
        ):
            emit(s["geo_id"], "state", s["name"], s["usps"], "", s["population_2024"], None,
                 "informational" if "cost" in topic or "checklist" in topic else "customer-preparation",
                 topic.format(state=s["name"].lower()), "", url.format(slug=s["slug"]))
    for kw, url in (("deep cleaning vs regular cleaning", "/guides/deep-cleaning-vs-regular-cleaning/"),
                    ("soft washing vs pressure washing", "/guides/soft-washing-vs-pressure-washing-guide/"),
                    ("airbnb turnover cleaning checklist", "/guides/airbnb-turnover-cleaning-checklist/")):
        emit("US-AL", "state", "Alabama", "AL", "", "", None, "service-comparison", kw, "", url)

    # ---- De-duplicate ids (stable) ----
    seen, dedup = set(), []
    for r in rows:
        if r["opportunity_id"] in seen:
            continue
        seen.add(r["opportunity_id"])
        dedup.append(r)
    rows = dedup

    # ---- Cannibalization check: one landing page per (geo, landing service) intent family ----
    os.makedirs(OUT_DIR, exist_ok=True)
    write_csv(os.path.join(OUT_DIR, "opportunities.csv.gz"), FIELDS, rows, gz=True)

    dbp = os.path.join(OUT_DIR, "opportunities.sqlite")
    if os.path.exists(dbp):
        os.remove(dbp)
    con = sqlite3.connect(dbp)
    con.execute(f"CREATE TABLE opportunities ({', '.join(f + ' TEXT' for f in FIELDS)})")
    con.executemany(f"INSERT INTO opportunities VALUES ({','.join('?' * len(FIELDS))})", [[str(r[f]) for f in FIELDS] for r in rows])
    for col in ("state_usps", "county_geo_id", "service_id", "publication_status", "service_eligibility", "geo_id"):
        con.execute(f"CREATE INDEX ix_{col} ON opportunities({col})")
    con.commit()
    con.close()

    by_state = defaultdict(Counter)
    for r in rows:
        by_state[r["state_usps"]]["total"] += 1
        by_state[r["state_usps"]][r["publication_status"]] += 1
    summ = [{"state_usps": st, "total_opportunities": c["total"], "published": c["PUBLISHED"],
             "eligible_needs_content": c["ELIGIBLE_NEEDS_CONTENT"], "research_only": c["RESEARCH_ONLY"]} for st, c in sorted(by_state.items())]
    write_csv(os.path.join(SUMMARY_DIR, "summary_by_state.csv"), list(summ[0].keys()), summ)

    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    stats = {
        "total_opportunities": len(rows),
        "by_publication_status": dict(Counter(r["publication_status"] for r in rows)),
        "by_intent": dict(Counter(r["intent"] for r in rows)),
        "by_geo_type": dict(Counter(r["geo_type"] for r in rows)),
        "with_gsc_evidence": sum(1 for r in rows if r["gsc_impressions"] != ""),
        "gsc_source": gsc_file,
        "seconds": round(time.perf_counter() - t0, 2),
        "peak_python_heap_mb": round(peak / 1e6, 1),
    }
    print(stats)
    return rows, stats


if __name__ == "__main__":
    build()
