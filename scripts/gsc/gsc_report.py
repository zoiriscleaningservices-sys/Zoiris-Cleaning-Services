"""
Search Console reporting from first-party exports (intel/gsc/*.zip, gitignored - never committed).

Produces .cache/gsc/gsc_report.json with:
  * site totals + last-28 vs prior-28 day trend (Chart.csv daily series)
  * branded vs non-branded, service and location query classification
  * alerts: high impressions / low CTR, page-one opportunities, site visibility decline,
    unexpected 404s (in-market URLs Google still reports that we neither publish nor redirect),
    published pages with no Search Console impressions in the export
Limits (documented, not hidden): exports do not contain query x page pairs, so keyword
cannibalization requires the Search Console API (service-account credentials not available).
"""
import csv
import glob
import io
import json
import os
import sys
import zipfile
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from zoiris_data import REPO, read_csv, load_services  # noqa: E402
from page_inventory import published_pages  # noqa: E402

INTEL = os.path.join(REPO, "intel", "gsc")
OUT = os.path.join(REPO, ".cache", "gsc")
DOMAIN = "https://www.zoiriscleaningservices.com"


def table(z, name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))


def pct(s):
    return float(str(s).replace("%", "") or 0)


def build():
    zips = sorted(glob.glob(os.path.join(INTEL, "*.zip")))
    if not zips:
        raise SystemExit("BLOCKED: no Search Console export in intel/gsc/ (export Performance > 16 months as CSV)")
    src = zips[-1]
    z = zipfile.ZipFile(src)
    queries, pages_tbl, chart = table(z, "Queries.csv"), table(z, "Pages.csv"), table(z, "Chart.csv")

    services = load_services()
    phrases = sorted({s["keyword_phrase"] for s in services} | {"cleaning service", "cleaning services", "maid", "cleaners", "janitorial"}, key=len, reverse=True)
    cov = read_csv(os.path.join(REPO, "data", "coverage", "market_coverage_al.csv"))
    verified_names = sorted({r["name"].lower() for r in cov if r["status"] == "VERIFIED_ACTIVE"}, key=len, reverse=True)

    def classify(q):
        ql = q.lower()
        return {
            "branded": "zoiris" in ql,
            "service": next((p for p in phrases if p in ql), ""),
            "location": next((n for n in verified_names if n in ql), ""),
        }

    q_rows = []
    for r in queries:
        c = classify(r["Top queries"])
        q_rows.append({"query": r["Top queries"], "clicks": int(r["Clicks"]), "impressions": int(r["Impressions"]),
                       "ctr": pct(r["CTR"]), "position": float(r["Position"]), **c})

    # Daily trend
    daily = []
    for r in chart:
        try:
            daily.append((date.fromisoformat(r["Date"]), int(r["Clicks"]), int(r["Impressions"])))
        except Exception:
            continue
    daily.sort()
    trend = {}
    if daily:
        end = daily[-1][0]
        cur = [d for d in daily if d[0] > end - timedelta(days=28)]
        prev = [d for d in daily if end - timedelta(days=56) < d[0] <= end - timedelta(days=28)]
        trend = {"window_end": end.isoformat(), "last28_clicks": sum(d[1] for d in cur), "last28_impressions": sum(d[2] for d in cur),
                 "prev28_clicks": sum(d[1] for d in prev), "prev28_impressions": sum(d[2] for d in prev)}

    pub = published_pages()
    indexable = {u for u, p in pub.items() if "noindex" not in p["robots"]}
    redirects = {r["source"] for r in json.load(open(os.path.join(REPO, "data", "redirects.json"), encoding="utf-8"))}
    in_market_slugs = {r["published_site_slug"] for r in cov if r["published_site_slug"] and r["status"] == "VERIFIED_ACTIVE"}
    gsc_paths = {}
    for r in pages_tbl:
        p = r["Top pages"].replace(DOMAIN, "").replace("http://www.zoiriscleaningservices.com", "").replace("https://zoiriscleaningservices.com", "") or "/"
        p = p.split("#")[0].split("?")[0] or "/"
        gsc_paths[p] = r

    alerts = []
    for q in q_rows:
        if q["impressions"] >= 20 and q["ctr"] < 1.0 and q["position"] <= 20:
            alerts.append({"type": "HIGH_IMPRESSIONS_LOW_CTR", "query": q["query"], "impressions": q["impressions"], "ctr": q["ctr"], "position": q["position"]})
        if 8 <= q["position"] <= 20 and q["impressions"] >= 10 and not q["branded"]:
            alerts.append({"type": "PAGE_ONE_OPPORTUNITY", "query": q["query"], "impressions": q["impressions"], "position": q["position"]})
    if trend and trend["prev28_impressions"] and trend["last28_impressions"] < 0.8 * trend["prev28_impressions"]:
        alerts.append({"type": "SITE_VISIBILITY_DECLINE", "detail": trend})
    unexpected_404 = []
    for p, r in gsc_paths.items():
        norm = p if p.endswith("/") or "." in p.rsplit("/", 1)[-1] else p + "/"
        if norm in pub or p in pub or norm in redirects or p in redirects:
            continue
        seg = norm.strip("/").split("/")[0] if norm.strip("/") else ""
        if seg in in_market_slugs:
            unexpected_404.append({"url": p, "clicks": int(r["Clicks"]), "impressions": int(r["Impressions"])})
    for u in unexpected_404:
        alerts.append({"type": "UNEXPECTED_404_IN_MARKET", **u})
    no_impr = sorted(u for u in indexable if u not in gsc_paths)

    nb = [q for q in q_rows if not q["branded"]]
    report = {
        "source_export": os.path.basename(src),
        "totals_16_month_export": {"queries": len(q_rows), "clicks": sum(q["clicks"] for q in q_rows), "impressions": sum(q["impressions"] for q in q_rows)},
        "branded": {"clicks": sum(q["clicks"] for q in q_rows if q["branded"]), "impressions": sum(q["impressions"] for q in q_rows if q["branded"])},
        "non_branded": {"clicks": sum(q["clicks"] for q in nb), "impressions": sum(q["impressions"] for q in nb)},
        "service_queries": sum(1 for q in q_rows if q["service"]),
        "verified_location_queries": sum(1 for q in q_rows if q["location"]),
        "trend": trend,
        "alerts": alerts,
        "published_pages_without_impressions_in_export": no_impr,
        "top_non_branded_queries": sorted(nb, key=lambda q: -q["impressions"])[:50],
        "limitations": [
            "Export tables are independent (no query x page pairs): keyword cannibalization needs the Search Console API.",
            "Export is a 16-month cumulative window; page-level trends need the API with date ranges.",
            "Indexing state is captured from the Page Indexing UI snapshot (data/gsc/indexing_snapshots.csv).",
        ],
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "gsc_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print({"source": report["source_export"], "alerts": len(alerts), "unexpected_404_in_market": len(unexpected_404),
           "published_without_impressions": len(no_impr), "trend": trend})
    return report


if __name__ == "__main__":
    build()
