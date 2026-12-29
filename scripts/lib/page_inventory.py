"""Published-page inventory derived from curated source data (no HTML parsing required)."""
import json
import os

from zoiris_data import DATA, REPO, load_location_pages

CONTENT = os.path.join(REPO, "content")


def published_pages():
    """Return {url_path: {"robots":..., "kind":..., "city_slug":..., "service_slug":...}} for every page the build renders."""
    out = {}
    with open(os.path.join(DATA, "pages.json"), encoding="utf-8") as f:
        for url, rec in json.load(f).items():
            out[url] = {"robots": rec.get("robots", "index, follow"), "kind": "core", "city_slug": "", "service_slug": ""}
    sdir = os.path.join(DATA, "services")
    for fn in os.listdir(sdir):
        if fn.endswith(".json"):
            s = json.load(open(os.path.join(sdir, fn), encoding="utf-8"))
            out[s["canonicalUrl"]] = {"robots": "index, follow", "kind": "master_service", "city_slug": "mobile-al" if s["canonicalUrl"].startswith("/mobile-al/") else "", "service_slug": s["slug"]}
    for slug, loc in load_location_pages().items():
        out[loc["urlPath"]] = {"robots": loc["robots"], "kind": "location_hub", "city_slug": slug, "service_slug": ""}
        for sp in loc["spokes"]:
            out[sp["urlPath"]] = {"robots": loc["robots"], "kind": "service_location", "city_slug": slug, "service_slug": sp["serviceSlug"]}
    rdir = os.path.join(CONTENT, "resources")
    for fn in os.listdir(rdir):
        if fn.endswith(".json"):
            g = json.load(open(os.path.join(rdir, fn), encoding="utf-8"))
            out[g["urlPath"]] = {"robots": "index, follow", "kind": "guide", "city_slug": "", "service_slug": ""}
    zdir = os.path.join(DATA, "zips")
    if os.path.isdir(zdir):
        zfiles = [fn for fn in sorted(os.listdir(zdir)) if fn.endswith(".json")]
        if zfiles:
            out["/zip/"] = {"robots": "index, follow", "kind": "zip_hub", "city_slug": "", "service_slug": ""}
            for fn in zfiles:
                z = json.load(open(os.path.join(zdir, fn), encoding="utf-8"))
                out[z["urlPath"]] = {
                    "robots": z.get("robots", "index, follow"),
                    "kind": "zip_page",
                    "city_slug": z.get("primaryHubSlug", ""),
                    "service_slug": "",
                    "zip_code": z["zip"],
                }
    return out
