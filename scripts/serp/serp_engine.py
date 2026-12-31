"""
Zoiris SERP intelligence engine.

Data policy:
  * Every observation row records keyword, city, county, state, device, surface, timestamp, position,
    ranking URL, competitor, provider and confidence (data/serp/observations.csv, append-only).
  * Organic and Local Pack observations are stored and analysed separately (surface column).
  * Providers: "manual" CSV import (controlled manual research) is operational today.
    Licensed API providers (DataForSEO, SerpApi) are implemented as adapters that REFUSE to run
    without credentials - nothing is ever simulated or estimated.
  * No scraping of Google.

Commands:
  python scripts/serp/serp_engine.py snapshot          # roll observations into dated snapshots + alerts
  python scripts/serp/serp_engine.py import FILE.csv   # append validated manual observations
  python scripts/serp/serp_engine.py fetch --provider dataforseo --keywords-file kw.txt --location "Mobile,Alabama,United States"
"""
import argparse
import base64
import csv
import json
import os
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from zoiris_data import REPO, read_csv  # noqa: E402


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

OBS = os.path.join(REPO, "data", "serp", "observations.csv")
COMP = os.path.join(REPO, "data", "serp", "competitors.csv")
OUT = os.path.join(REPO, ".cache", "serp")
REQUIRED = ["observation_id", "keyword", "city", "county", "state", "device", "surface", "observed_at", "position",
            "ranking_url", "competitor", "is_zoiris", "data_provider", "confidence", "notes"]
SURFACES = {"organic", "local_pack"}


class ProviderNotConfigured(RuntimeError):
    pass


def validate_rows(rows):
    errs = []
    ids = set()
    for i, r in enumerate(rows, start=2):
        for f in REQUIRED:
            if f not in r:
                errs.append(f"row {i}: missing column {f}")
        if r.get("surface") not in SURFACES:
            errs.append(f"row {i}: surface must be one of {sorted(SURFACES)}")
        if r.get("position") not in ("", None):
            try:
                if int(r["position"]) < 1:
                    raise ValueError
            except ValueError:
                errs.append(f"row {i}: position must be a positive integer or blank (not ranked)")
        try:
            datetime.fromisoformat(r["observed_at"].replace("Z", "+00:00"))
        except Exception:
            errs.append(f"row {i}: observed_at must be ISO-8601")
        if not r.get("data_provider"):
            errs.append(f"row {i}: data_provider required")
        if r.get("observation_id") in ids:
            errs.append(f"row {i}: duplicate observation_id")
        ids.add(r.get("observation_id"))
    return errs


def snapshot():
    rows = read_csv(OBS)
    errs = validate_rows(rows)
    if errs:
        raise SystemExit("Invalid observations:\n" + "\n".join(errs[:20]))
    comps = {c["competitor"]: c for c in read_csv(COMP)}
    by_date = defaultdict(list)
    for r in rows:
        by_date[r["observed_at"][:10]].append(r)
    os.makedirs(os.path.join(OUT, "snapshots"), exist_ok=True)
    snaps = {}
    for d, rs in sorted(by_date.items()):
        snap = defaultdict(lambda: {"organic": [], "local_pack": [], "zoiris": {}})
        for r in rs:
            key = f"{r['keyword']}|{r['city']}|{r['state']}|{r['device']}"
            if r["is_zoiris"] == "1":
                snap[key]["zoiris"][r["surface"]] = int(r["position"]) if r["position"] else None
            else:
                snap[key][r["surface"]].append({"pos": int(r["position"]) if r["position"] else None, "competitor": r["competitor"], "url": r["ranking_url"]})
        snaps[d] = snap
        with open(os.path.join(OUT, "snapshots", f"{d}.json"), "w", encoding="utf-8") as f:
            json.dump(snap, f, indent=1)

    dates = sorted(snaps)
    alerts = []
    latest = snaps[dates[-1]]
    for key, v in latest.items():
        kw, city, st, dev = key.split("|")
        z = v["zoiris"]
        if z.get("local_pack") is None and v["local_pack"]:
            alerts.append({"type": "NOT_IN_LOCAL_PACK", "keyword": kw, "city": city, "detail": f"Local Pack held by {', '.join(c['competitor'] for c in v['local_pack'][:3])}"})
        if z.get("organic") is None:
            alerts.append({"type": "NOT_IN_ORGANIC_TOP_20", "keyword": kw, "city": city, "detail": "Zoiris landing page not observed in top 20"})
        elif z["organic"] > 10:
            alerts.append({"type": "PAGE_TWO_OPPORTUNITY", "keyword": kw, "city": city, "detail": f"Zoiris organic #{z['organic']}"})
        for c in v["organic"][:5]:
            meta = comps.get(c["competitor"], {})
            wc = meta.get("observed_word_count")
            if wc and wc.isdigit() and int(wc) < 400:
                alerts.append({"type": "THIN_COMPETITOR_IN_TOP_5", "keyword": kw, "city": city,
                               "detail": f"{c['competitor']} ranks #{c['pos']} with ~{wc} visible words (content-depth gap)"})
    if len(dates) > 1:
        prev = snaps[dates[-2]]
        for key, v in latest.items():
            for surf in SURFACES:
                a = prev.get(key, {}).get("zoiris", {}).get(surf)
                b = v["zoiris"].get(surf)
                if a and (b is None or b > a):
                    alerts.append({"type": "LOST_RANKING", "keyword": key.split("|")[0], "city": key.split("|")[1], "detail": f"{surf}: #{a} -> {'not ranked' if b is None else '#' + str(b)}"})
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "snapshot_dates": dates, "observation_count": len(rows),
              "keywords_tracked": len(latest), "alerts": alerts,
              "limitations": "Manual controlled observations; searcher location not controlled; no licensed SERP API credentials configured."}
    with open(os.path.join(OUT, "serp_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print({k: report[k] for k in ("snapshot_dates", "observation_count", "keywords_tracked")}, "alerts:", len(alerts))
    return report


def import_manual(path):
    new = read_csv(path)
    errs = validate_rows(read_csv(OBS) + new)
    if errs:
        raise SystemExit("Rejected import:\n" + "\n".join(errs[:20]))
    with open(OBS, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REQUIRED)
        for r in new:
            w.writerow({k: r.get(k, "") for k in REQUIRED})
    print(f"Imported {len(new)} observations")


def fetch_dataforseo(keywords, location_name, device="desktop"):
    """Licensed provider adapter. Requires DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD. Not exercised: no credentials available."""
    login, pw = os.environ.get("DATAFORSEO_LOGIN"), os.environ.get("DATAFORSEO_PASSWORD")
    if not login or not pw:
        raise ProviderNotConfigured("DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set - refusing to fabricate SERP data")
    tasks = [{"keyword": k, "location_name": location_name, "language_code": "en", "device": device, "depth": 20} for k in keywords]
    req = urllib.request.Request(
        "https://api.dataforseo.com/v3/serp/google/organic/live/advanced",
        data=json.dumps(tasks).encode(),
        headers={"Authorization": "Basic " + base64.b64encode(f"{login}:{pw}".encode()).decode(), "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def fetch_serpapi(keywords, location_name, city="Mobile", county="Mobile County", state="AL", device="desktop", record=False):
    """Licensed SerpApi Google Organic + Local Pack adapter. Requires SERPAPI_API_KEY."""
    api_key = os.environ.get("SERPAPI_API_KEY", "").strip()
    if not api_key:
        raise ProviderNotConfigured("SERPAPI_API_KEY not set - refusing to fabricate SERP data")
    ts = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    existing_ids = {r.get("observation_id") for r in read_csv(OBS)} if os.path.exists(OBS) else set()
    new_rows = []
    summaries = []
    for kw in keywords:
        params = urllib.parse.urlencode({
            "engine": "google",
            "q": kw,
            "location": location_name,
            "hl": "en",
            "gl": "us",
            "google_domain": "google.com",
            "device": device,
            "num": 20,
            "api_key": api_key,
        })
        with urllib.request.urlopen(f"https://serpapi.com/search.json?{params}", timeout=60) as r:
            payload = json.loads(r.read().decode("utf-8"))
        org = payload.get("organic_results") or []
        loc_places = (payload.get("local_results") or {}).get("places") or []
        z_org = None
        z_map = None
        top_org = []
        top_map = []
        slug_kw = "".join(ch if ch.isalnum() else "-" for ch in kw.lower()).strip("-")[:32]
        for p in loc_places[:5]:
            title = (p.get("title") or "").strip()
            pos = int(p.get("position") or (len(top_map) + 1))
            is_z = "zoiris" in title.lower() or "zoiriscleaningservices.com" in (p.get("links") or {}).get("website", "").lower()
            if is_z and z_map is None:
                z_map = pos
            top_map.append({"pos": pos, "title": title, "rating": p.get("rating"), "reviews": p.get("reviews"), "is_zoiris": is_z})
            oid = f"serpapi-{ts[:10]}-{slug_kw}-lp-{pos}"
            if oid not in existing_ids:
                existing_ids.add(oid)
                new_rows.append({
                    "observation_id": oid, "keyword": kw, "city": city, "county": county, "state": state,
                    "device": device, "surface": "local_pack", "observed_at": ts, "position": str(pos),
                    "ranking_url": (p.get("links") or {}).get("website", ""), "competitor": title,
                    "is_zoiris": "1" if is_z else "0", "data_provider": "serpapi", "confidence": "high",
                    "notes": f"rating={p.get('rating')} reviews={p.get('reviews')}",
                })
        for o in org[:20]:
            link = (o.get("link") or "").strip()
            pos = int(o.get("position") or (len(top_org) + 1))
            domain = urllib.parse.urlparse(link).netloc.replace("www.", "")
            is_z = "zoiriscleaningservices.com" in link.lower()
            if is_z and z_org is None:
                z_org = (pos, link)
            if pos <= 10 or is_z:
                top_org.append({"pos": pos, "domain": domain, "url": link, "title": o.get("title", ""), "is_zoiris": is_z})
            if pos <= 5 or is_z:
                oid = f"serpapi-{ts[:10]}-{slug_kw}-org-{pos}"
                if oid not in existing_ids:
                    existing_ids.add(oid)
                    new_rows.append({
                        "observation_id": oid, "keyword": kw, "city": city, "county": county, "state": state,
                        "device": device, "surface": "organic", "observed_at": ts, "position": str(pos),
                        "ranking_url": link, "competitor": "Zoiris Cleaning Services" if is_z else domain,
                        "is_zoiris": "1" if is_z else "0", "data_provider": "serpapi", "confidence": "high",
                        "notes": (o.get("title") or "")[:90],
                    })
        if z_org is None:
            oid = f"serpapi-{ts[:10]}-{slug_kw}-org-zmiss"
            if oid not in existing_ids:
                existing_ids.add(oid)
                new_rows.append({
                    "observation_id": oid, "keyword": kw, "city": city, "county": county, "state": state,
                    "device": device, "surface": "organic", "observed_at": ts, "position": "",
                    "ranking_url": "", "competitor": "Zoiris Cleaning Services", "is_zoiris": "1",
                    "data_provider": "serpapi", "confidence": "high", "notes": "Not in organic top 20",
                })
        summaries.append({
            "keyword": kw,
            "zoiris_local_pack": z_map,
            "zoiris_organic": z_org,
            "local_pack_top3": top_map[:3],
            "organic_top5": top_org[:5],
        })
    if record and new_rows:
        errs = validate_rows(read_csv(OBS) + new_rows)
        if errs:
            raise SystemExit("Rejected SerpApi observations:\n" + "\n".join(errs[:10]))
        with open(OBS, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=REQUIRED)
            for row in new_rows:
                w.writerow({k: row.get(k, "") for k in REQUIRED})
    return summaries


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("snapshot")
    p = sub.add_parser("import")
    p.add_argument("file")
    f = sub.add_parser("fetch")
    f.add_argument("--provider", choices=["dataforseo", "serpapi"], required=True)
    f.add_argument("--keywords-file")
    f.add_argument("--keywords", nargs="+")
    f.add_argument("--location", required=True)
    f.add_argument("--city", default="Mobile")
    f.add_argument("--county", default="Mobile County")
    f.add_argument("--state", default="AL")
    f.add_argument("--record", action="store_true")
    a = ap.parse_args()
    if a.cmd == "snapshot":
        snapshot()
    elif a.cmd == "import":
        import_manual(a.file)
    else:
        kws = list(a.keywords or [])
        if a.keywords_file:
            kws.extend(l.strip() for l in open(a.keywords_file, encoding="utf-8") if l.strip())
        if not kws:
            raise SystemExit("Provide --keywords or --keywords-file")
        try:
            if a.provider == "serpapi":
                res = fetch_serpapi(kws, a.location, city=a.city, county=a.county, state=a.state, record=a.record)
                print(json.dumps(res, indent=2))
                if a.record:
                    snapshot()
            else:
                print(json.dumps(fetch_dataforseo(kws, a.location))[:2000])
        except ProviderNotConfigured as e:
            raise SystemExit(f"BLOCKED: {e}")
