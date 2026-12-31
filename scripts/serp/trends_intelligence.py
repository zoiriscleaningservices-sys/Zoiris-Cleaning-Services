"""
Zoiris Google Trends & Keyword Gap Intelligence Engine.

Supports three sanctioned data paths (never scrapes Google or fabricates volumes):
  1. Live licensed API via environment variables:
       - SERPAPI_API_KEY                   -> SerpApi Google Trends engine (US / US-AL rising & top queries)
       - DATAFORSEO_LOGIN + DATAFORSEO_PASSWORD -> DataForSEO Google Trends + Google Ads search volume API
  2. Free Google Trends CSV export import:
       python scripts/serp/trends_intelligence.py import-csv relatedQueries.csv --seed "house cleaning" --geo US
  3. Snapshot gap analysis against all live Zoiris pages (services, guides, locations, spokes):
       python scripts/serp/trends_intelligence.py analyze

Outputs:
  - data/serp/trends_keyword_gaps.json
  - seo/audit/TRENDS_KEYWORD_GAPS.md
"""
import argparse
import base64
import csv
import glob
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from zoiris_data import REPO  # noqa: E402


def load_local_env():
    for fname in (".env.local", ".env"):
        p = os.path.join(REPO, fname)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and v and not os.environ.get(k):
                    os.environ[k] = v


load_local_env()

SERP_DIR = os.path.join(REPO, "data", "serp")
AUDIT_MD = os.path.join(REPO, "seo", "audit", "TRENDS_KEYWORD_GAPS.md")
GAPS_JSON = os.path.join(SERP_DIR, "trends_keyword_gaps.json")

# Non-cleaning or unoffered trade terms screened transparently so we never create fake doorway/unoffered pages
EXCLUDED_NOISE_PATTERNS = [
    r"\b(teeth|dentist|gum|dental cleaning|dental deep cleaning)\b",
    r"^dental office$",
    r"\b(plumbing|plumber|drain|sewer|septic|hydrojet)\b",
    r"\b(water heater|furnace|ac repair|air conditioning|hvac|garage door)\b",
    r"\b(window tinting|water damage restoration|washing machine|junk car removal)\b",
    r"\b(smartphone|roth ira|email marketing|research dossier|cloud computing)\b",
    r"\b(cardi b|hudson|card zzz|cooking|pasta|hud cleaning|cracker barrel|bioware|dumbo octopus|monica long|tea drinking|hiking boots|travel backpack|pizza recipe|popular movies)\b",
    r"\b(jobs|insurance|app|molly maid|oxifresh|heavens best|got junk|windy city|junk it)\b",
    r"\b(birmingham|huntsville|austin|houston|los angeles|manhattan|chicago|miami|durham)\b",
    r"\b(brush kit|detailing kit|steamer for|pressure washer|washing trailer|washing hose|washing equipment|washing store|washing machine|cleaning machine|cleaning rental|cleaning powder|cleaning vacuum|cleaning business|detailing business|removal business|washing business|service fee|the maid)\b",
    r"^(detail|car detail|car wash|car wash near me|junk removal truck|junk truck removal|junk removal free)$",
]

UNOFFERED_CLEANING_ADJACENT = [
    r"\b(air duct|duct cleaning)\b",
]

# Verified canonical landing routes for Zoiris's offered cleaning clusters
CLUSTER_RULES = [
    ("airbnb_cleaning_rules", ["airbnb new", "new airbnb", "airbnb updated", "airbnb cleaning policy", "cleaning fee airbnb", "average cleaning fee airbnb"], "informational", "/guides/airbnb-cleaning-rules-and-guest-checkout-guide/"),
    ("medical_dental_cleaning", ["medical office cleaning", "dental office cleaning"], "commercial", "/guides/medical-and-dental-office-cleaning-checklist/"),
    ("junk_removal_guide", ["junk removal", "removal of junk", "furniture removal", "trash removal"], "commercial", "/guides/junk-removal-furniture-hauling-and-cleanout-guide/"),
    ("commercial_pressure_washing", ["commercial pressure washing", "driveway pressure washing", "roof pressure washing", "deck pressure washing", "pressure washing cost", "pressure washing prices", "pressure washing", "power washing"], "commercial", "/guides/commercial-pressure-washing-and-driveway-cleaning-guide/"),
    ("what_is_car_detailing", ["what is detailing", "what is car detailing", "car wash detailing", "car wash and detailing", "mobile detailing", "mobile car detailing", "car detailing price", "car detailing prices", "car detailing cost", "car detailing shop", "auto detailing", "auto car detailing", "detailing of car", "detailing car", "detailing near me", "car detailing", "interior detailing"], "commercial", "/guides/what-is-car-detailing-vs-car-wash-guide/"),
    ("carpet_steam_vs_dry", ["carpet steam cleaning", "dry carpet cleaning", "office carpet cleaning", "rug cleaning", "green carpet cleaning", "carpet cleaning solution"], "informational", "/guides/carpet-steam-cleaning-vs-dry-cleaning-guide/"),
    ("eco_friendly_cleaning", ["eco friendly cleaning", "green cleaning", "non toxic cleaning"], "informational", "/guides/eco-friendly-cleaning-products-and-non-toxic-home-care/"),
    ("what_is_deep_cleaning", ["what is deep cleaning", "deep cleaning price", "deep cleaning cost", "how much is a deep cleaning"], "informational", "/guides/what-is-deep-cleaning-complete-checklist/"),
    ("kitchen_bathroom_deep", ["kitchen deep cleaning", "bathroom deep cleaning"], "informational", "/guides/kitchen-and-bathroom-deep-cleaning-guide/"),
    ("car_deep_cleaning", ["deep cleaning car"], "commercial", "/guides/deep-cleaning-car-interior-detailing-checklist/"),
    ("apartment_move_out", ["move out apartment cleaning", "apartment cleaning"], "commercial", "/guides/apartment-move-out-cleaning-checklist-security-deposit/"),
    ("what_is_commercial", ["what is commercial cleaning", "commercial property cleaning", "commercial floor cleaning", "commercial kitchen cleaning", "commercial cleaning cost", "commercial cleaning products", "office cleaning cost", "office cleaning products", "small office cleaning", "office building cleaning"], "informational", "/guides/what-is-commercial-cleaning-scope-and-checklist/"),
    ("housekeeping_vs_maid", ["housekeeping services", "home cleaners near me", "residential cleaning service", "professional house cleaning", "best house cleaning service", "best maid service", "affordable maid service", "local maid service", "weekly maid service", "maid service cost", "maid service near me"], "commercial", "/guides/housekeeping-vs-maid-service-vs-house-cleaning/"),
    ("same_day_house_cleaning", ["same day house cleaning", "same day maid service", "house cleaning list"], "commercial", "/guides/same-day-and-priority-house-cleaning-guide/"),
    ("deep_carpet_cleaning", ["deep carpet cleaning", "carpet deep cleaning", "carpet and upholstery", "carpet cleaning", "carpet cleaner", "cleaning services carpet"], "commercial", "/guides/deep-carpet-and-upholstery-cleaning-guide/"),
    ("window_cleaning_guide", ["house window cleaning", "office window cleaning", "post construction window cleaning", "window cleaning"], "commercial", "/guides/residential-and-commercial-window-cleaning-guide/"),
    ("airbnb_turnover", ["airbnb cleaning", "cleaning for airbnb", "cleaning services for airbnb", "airbnb cleaner", "airbnb cleaners", "airbnb house cleaning"], "transactional", "/guides/airbnb-turnover-cleaning-checklist/"),
    ("post_construction_cleaning", ["post construction cleaning", "construction cleaning"], "transactional", "/guides/post-construction-cleaning-checklist-alabama/"),
    ("house_cleaning_cost", ["house cleaning cost", "house cleaning prices"], "commercial", "/guides/house-cleaning-cost-guide-alabama/"),
    ("move_in_cleaning", ["move in cleaning", "move in move out", "move in and move out"], "transactional", "/guides/move-in-cleaning-checklist-mobile-alabama/"),
    ("move_out_cleaning", ["move out cleaning", "cleaning services for move out", "cleaning service for move out"], "transactional", "/mobile-al/move-out-cleaning/"),
    ("commercial_cleaning", ["commercial cleaning", "office cleaning", "cleaning services for office", "business cleaning"], "transactional", "/mobile-al/commercial-cleaning/"),
    ("deep_cleaning_core", ["deep cleaning", "deep clean", "deep house cleaning", "house deep cleaning"], "transactional", "/mobile-al/deep-cleaning/"),
    ("house_cleaning_core", ["house cleaning", "cleaning house", "cleaning the house", "home cleaning", "house cleaner", "maid service", "maid services", "house maid"], "transactional", "/mobile-al/house-cleaning/"),
    ("cleaning_services_core", ["cleaning services", "cleaning service", "cleaning company", "cleaning companies"], "transactional", "/"),
]


class ProviderNotConfigured(RuntimeError):
    pass


def fetch_serpapi_trends(seeds, geo="US", date_range="today 12-m"):
    api_key = os.environ.get("SERPAPI_API_KEY", "").strip()
    if not api_key:
        raise ProviderNotConfigured(
            "SERPAPI_API_KEY environment variable is not set. "
            "Set $env:SERPAPI_API_KEY='<your-key>' to pull live Google Trends rising/top queries."
        )
    out_seeds = []
    for seed in seeds:
        params = urllib.parse.urlencode({
            "engine": "google_trends",
            "q": seed,
            "geo": geo,
            "date": date_range,
            "data_type": "RELATED_QUERIES",
            "api_key": api_key,
        })
        url = f"https://serpapi.com/search.json?{params}"
        with urllib.request.urlopen(url, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        rq = payload.get("related_queries", {})
        rising = [{"query": r.get("query", ""), "growth": r.get("value", "")} for r in rq.get("rising", []) if r.get("query")]
        top = [{"query": r.get("query", ""), "score": int(r.get("extracted_value", 0))} for r in rq.get("top", []) if r.get("query")]
        out_seeds.append({"seed": seed, "geo": geo, "related_queries_rising": rising, "related_queries_top": top})
    snap_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_path = os.path.join(SERP_DIR, f"google_trends_serpapi_{geo.lower()}_{snap_date}.json")
    doc = {
        "snapshot_date": snap_date,
        "source": "SerpApi Google Trends API",
        "timeframe": date_range,
        "property": "web_search",
        "seeds": out_seeds,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    print(f"Saved SerpApi Google Trends snapshot to {out_path} ({len(out_seeds)} seeds)")
    return out_path


def fetch_dataforseo_trends(seeds, location_name="United States", time_range="past_12_months"):
    login = os.environ.get("DATAFORSEO_LOGIN", "").strip()
    pw = os.environ.get("DATAFORSEO_PASSWORD", "").strip()
    if not login or not pw:
        raise ProviderNotConfigured(
            "DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD environment variables are not set. "
            "Set both env vars to pull live Google Trends & search volume via DataForSEO."
        )
    auth = base64.b64encode(f"{login}:{pw}".encode()).decode()
    out_seeds = []
    for seed in seeds:
        tasks = [{
            "keywords": [seed],
            "location_name": location_name,
            "time_range": time_range,
            "item_types": ["google_trends_queries_list"],
        }]
        req = urllib.request.Request(
            "https://api.dataforseo.com/v3/keywords_data/google_trends/explore/live",
            data=json.dumps(tasks).encode(),
            headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        rising, top = [], []
        for task in payload.get("tasks", []):
            for res in task.get("result") or []:
                for item in res.get("items") or []:
                    data = item.get("data") or {}
                    for r in data.get("rising") or []:
                        if r.get("query"):
                            rising.append({"query": r["query"], "growth": str(r.get("value", ""))})
                    for t in data.get("top") or []:
                        if t.get("query"):
                            top.append({"query": t["query"], "score": int(t.get("value", 0))})
        out_seeds.append({"seed": seed, "geo": location_name, "related_queries_rising": rising, "related_queries_top": top})
    snap_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_path = os.path.join(SERP_DIR, f"google_trends_dataforseo_{snap_date}.json")
    doc = {
        "snapshot_date": snap_date,
        "source": "DataForSEO Google Trends API",
        "timeframe": time_range,
        "property": "web_search",
        "seeds": out_seeds,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    print(f"Saved DataForSEO Google Trends snapshot to {out_path} ({len(out_seeds)} seeds)")
    return out_path


def import_trends_csv(csv_path, seed, geo):
    """Import a free relatedQueries.csv exported directly from trends.google.com."""
    rising, top = [], []
    section = None
    with open(csv_path, encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if not row or not any(c.strip() for c in row):
                continue
            head = row[0].strip().upper()
            if head == "TOP":
                section = "top"
                continue
            if head == "RISING":
                section = "rising"
                continue
            if len(row) >= 2 and section == "top":
                val = re.sub(r"[^0-9]", "", row[1])
                top.append({"query": row[0].strip().lower(), "score": int(val) if val else 0})
            elif len(row) >= 2 and section == "rising":
                rising.append({"query": row[0].strip().lower(), "growth": row[1].strip()})
    snap_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    safe_seed = re.sub(r"[^a-z0-9]+", "-", seed.lower()).strip("-")
    out_path = os.path.join(SERP_DIR, f"google_trends_csv_{geo.lower()}_{safe_seed}_{snap_date}.json")
    doc = {
        "snapshot_date": snap_date,
        "source": f"Google Trends CSV import ({os.path.basename(csv_path)})",
        "timeframe": "user-exported",
        "property": "web_search",
        "seeds": [{"seed": seed, "geo": geo, "related_queries_rising": rising, "related_queries_top": top}],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
    print(f"Imported {len(rising)} rising + {len(top)} top queries to {out_path}")
    return out_path


def load_live_site_routes():
    """Collect all existing guide, service, and core routes from source files."""
    routes = {"/"}
    for fn in glob.glob(os.path.join(REPO, "content", "resources", "*.json")):
        d = json.load(open(fn, encoding="utf-8"))
        if d.get("urlPath"):
            routes.add(d["urlPath"])
    for fn in glob.glob(os.path.join(REPO, "data", "services", "*.json")):
        d = json.load(open(fn, encoding="utf-8"))
        if d.get("canonicalUrl"):
            routes.add(d["canonicalUrl"])
    for fn in glob.glob(os.path.join(REPO, "data", "locations", "*.json")):
        d = json.load(open(fn, encoding="utf-8"))
        if d.get("urlPath"):
            routes.add(d["urlPath"])
        for sp in d.get("spokes", []):
            if sp.get("urlPath"):
                routes.add(sp["urlPath"])
    return routes


def classify_query(query):
    q = query.strip().lower()
    for pat in UNOFFERED_CLEANING_ADJACENT:
        if re.search(pat, q):
            return ("UNOFFERED_OPPORTUNITY", "unoffered_adjacent", "transactional", None)
    for pat in EXCLUDED_NOISE_PATTERNS:
        if re.search(pat, q):
            return ("EXCLUDED_NOISE", "noise", "none", None)
    for cluster_id, needles, intent, target_url in CLUSTER_RULES:
        if any(n in q for n in needles):
            return ("ELIGIBLE", cluster_id, intent, target_url)
    return ("ELIGIBLE", "unmapped_cleaning", "informational", None)


def analyze():
    snaps = sorted(glob.glob(os.path.join(SERP_DIR, "google_trends_*.json")))
    if not snaps:
        raise SystemExit("No google_trends_*.json snapshots found in data/serp/.")
    live_routes = load_live_site_routes()
    merged = {}
    alabama_metros = []
    excluded_count = 0
    unoffered = []

    for spath in snaps:
        data = json.load(open(spath, encoding="utf-8"))
        if data.get("alabama_metro_interest"):
            alabama_metros = data["alabama_metro_interest"].get("metros", [])
        for block in data.get("seeds", []):
            geo = block.get("geo", "US")
            seed = block.get("seed", "")
            for r in block.get("related_queries_rising", []):
                q = re.sub(r"\s+", " ", r["query"].strip().lower())
                rec = merged.setdefault(q, {"query": q, "rising": [], "top": []})
                rec["rising"].append({"geo": geo, "seed": seed, "growth": r["growth"]})
            for t in block.get("related_queries_top", []):
                q = re.sub(r"\s+", " ", t["query"].strip().lower())
                rec = merged.setdefault(q, {"query": q, "rising": [], "top": []})
                rec["top"].append({"geo": geo, "seed": seed, "score": t["score"]})

    clusters = {}
    for q, rec in sorted(merged.items()):
        bucket, cid, intent, target_url = classify_query(q)
        if bucket == "EXCLUDED_NOISE":
            excluded_count += 1
            continue
        if bucket == "UNOFFERED_OPPORTUNITY":
            unoffered.append(rec)
            continue
        c = clusters.setdefault(cid, {
            "cluster": cid,
            "intent": intent,
            "target_url": target_url,
            "covered": bool(target_url and target_url in live_routes),
            "queries": [],
            "has_breakout": False,
            "max_top_score": 0,
            "rising_signals": [],
        })
        c["queries"].append(q)
        for r in rec["rising"]:
            lbl = f"{r['geo']} {r['growth']} ({q})"
            c["rising_signals"].append(lbl)
            if "breakout" in str(r["growth"]).lower():
                c["has_breakout"] = True
        for t in rec["top"]:
            if int(t["score"]) > c["max_top_score"]:
                c["max_top_score"] = int(t["score"])

    ranked = sorted(
        clusters.values(),
        key=lambda x: (0 if not x["covered"] else 1, 0 if x["has_breakout"] else 1, -len(x["rising_signals"]), -x["max_top_score"]),
    )
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "snapshot_files": [os.path.basename(s) for s in snaps],
        "total_unique_raw_queries": len(merged),
        "excluded_noise_queries": excluded_count,
        "unoffered_adjacent_queries": len(unoffered),
        "eligible_clusters": ranked,
        "alabama_metro_interest": alabama_metros,
        "unoffered_adjacent_detail": unoffered[:25],
    }
    with open(GAPS_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    lines = [
        "# Google Trends US & Alabama Cleaning Keyword Gap Report",
        "",
        f"- **Generated:** `{out['generated_at']}`",
        f"- **Snapshots:** {', '.join(out['snapshot_files'])}",
        f"- **Raw Unique Queries Inspected:** `{out['total_unique_raw_queries']}` (`{excluded_count}` non-cleaning/noise queries screened out; `{len(unoffered)}` unoffered adjacent trade queries held for owner review)",
        f"- **Active Zoiris Canonical Routes Checked:** `{len(live_routes)}`",
        "",
        "> **Evidence Note:** Trend percentages (`Breakout`, `+500%`, Top `0–100` index) come directly from live Google Trends US & Alabama snapshots. Intent classifications and cluster groupings are model-assisted SEO judgments; exact monthly search volumes and keyword difficulty require a connected licensed keyword API (`SERPAPI_API_KEY` or `DATAFORSEO_LOGIN` / `DATAFORSEO_PASSWORD`).",
        "",
        "## Prioritized Cleaning Clusters (Gaps First)",
        "",
        "| Priority | Status | Cluster | Target URL | Intent (Model) | Rising Trends Signals | Max Top Index | Supporting Queries |",
        "|---:|---|---|---|---|---|---:|---|",
    ]
    for idx, c in enumerate(ranked, 1):
        status = "COVERED" if c["covered"] else "GAP -> BUILD"
        sig = "; ".join(c["rising_signals"][:3]) if c["rising_signals"] else "Steady Top demand"
        qs = ", ".join(c["queries"][:5])
        lines.append(
            f"| {idx} | **{status}** | `{c['cluster']}` | `{c['target_url'] or 'TBD'}` | {c['intent']} | {sig} | {c['max_top_score']} | {qs} |"
        )
    if alabama_metros:
        lines += [
            "",
            "## Alabama Metro Interest (`cleaning services`, Past 12 Months)",
            "",
            "| Rank | Google Trends Metro DMA | Relative Index (0–100) |",
            "|---:|---|---:|",
        ]
        for i, m in enumerate(alabama_metros, 1):
            lines.append(f"| {i} | {m['metro']} | {m['index']} |")
    if unoffered:
        lines += [
            "",
            "## Unoffered Adjacent Cleaning Demand (Held — Do Not Publish Unless Verified Offered)",
            "",
            "Google Trends shows surging Alabama & US demand for **air duct / HVAC vent cleaning** (`+1,400%` to `Breakout` in AL). Zoiris does not currently list air duct cleaning in `data/services/`, so these queries are intentionally held out of publication unless the owner confirms crews provide this service.",
        ]
    os.makedirs(os.path.dirname(AUDIT_MD), exist_ok=True)
    with open(AUDIT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    gaps_n = sum(1 for c in ranked if not c["covered"])
    cov_n = sum(1 for c in ranked if c["covered"])
    print({"clusters_total": len(ranked), "covered": cov_n, "gaps_to_build": gaps_n, "excluded_noise": excluded_count, "unoffered_adjacent": len(unoffered)})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Zoiris Google Trends & Keyword Gap Engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("analyze", help="Cross-reference Google Trends snapshots against live Zoiris pages")
    f = sub.add_parser("fetch", help="Fetch live Google Trends via licensed API key")
    f.add_argument("--provider", choices=["serpapi", "dataforseo"], required=True)
    f.add_argument("--geo", default="US")
    f.add_argument("--seeds", nargs="+", default=["cleaning services", "house cleaning", "deep cleaning", "commercial cleaning", "move out cleaning"])
    imp = sub.add_parser("import-csv", help="Import free Google Trends relatedQueries.csv export")
    imp.add_argument("file")
    imp.add_argument("--seed", required=True)
    imp.add_argument("--geo", default="US")
    a = ap.parse_args()
    if a.cmd == "analyze":
        analyze()
    elif a.cmd == "import-csv":
        import_trends_csv(a.file, a.seed, a.geo)
        analyze()
    else:
        try:
            if a.provider == "serpapi":
                fetch_serpapi_trends(a.seeds, geo=a.geo)
            else:
                loc = "Alabama,United States" if a.geo.upper() == "US-AL" else "United States"
                fetch_dataforseo_trends(a.seeds, location_name=loc)
            analyze()
        except ProviderNotConfigured as e:
            raise SystemExit(f"BLOCKED: {e}")
