"""
Migration 003:
1. Sync official US Census 2024 Gazetteer / USGS GNIS coordinates into all 19 verified location JSONs + spokes
   (fixing the legacy bug where 18 cities emitted Mobile's 30.6954, -88.0399).
2. Wire data-map-trigger + data-lat + data-lng onto the 18 dead "Launch 3D Satellite View" hub buttons.
3. Normalize React/Next.js JSX HTML attribute casing (srcSet -> srcset, fetchPriority -> fetchpriority).
4. Clean up earlier migration phrasing scars (>off-peak, Scheduled flexible evening and weekend).
5. Fix Lighthouse Accessibility contrast on the "Expanded Verified Mobile County Coverage" block.
"""
import csv, glob, gzip, json, os, re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Load authoritative coordinates from Census Gazetteer 2024 + USGS GNIS
places = {}
with gzip.open(os.path.join(REPO, "data", "geo", "places.csv.gz"), "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["state_usps"] == "AL" and r.get("lat") and r.get("lng"):
            places[r["geo_id"]] = (round(float(r["lat"]), 4), round(float(r["lng"]), 4))
comms = {}
with gzip.open(os.path.join(REPO, "data", "geo", "communities_al.csv.gz"), "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r.get("lat") and r.get("lng"):
            comms[r["geo_id"]] = (round(float(r["lat"]), 4), round(float(r["lng"]), 4))

# Informal Mobile districts (no official Census polygon; use established neighborhood reference points already on hubs)
DISTRICT_COORDS = {
    "downtown-mobile-al": (30.6915, -88.0431),
    "midtown-mobile-al": (30.6848, -88.0815),
    "west-mobile-al": (30.6762, -88.2044),
}

cov_by_slug = {}
with open(os.path.join(REPO, "data", "coverage", "market_coverage_al.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["published_site_slug"]:
            cov_by_slug[r["published_site_slug"]] = r


def clean_html_artifacts(h: str) -> str:
    h = h.replace("srcSet=", "srcset=").replace("fetchPriority=", "fetchpriority=")
    h = re.sub(r">off-peak\b", ">Off-peak", h)
    h = re.sub(r"\.\s+off-peak\b", ". Off-peak", h)
    h = h.replace("Scheduled flexible evening and weekend", "Scheduled off-peak")
    h = h.replace("reliable flexible evening and weekend", "reliable off-peak")
    h = h.replace("Cross-contamination-controlled flexible evening and weekend", "Cross-contamination-controlled off-peak")
    h = h.replace("flexible evening and weekend office janitorial", "off-peak office janitorial")
    h = h.replace("flexible evening and weekend commercial", "off-peak commercial")
    h = h.replace("flexible evening and weekend sanitation", "off-peak sanitation")
    h = h.replace("flexible evening and weekend care", "off-peak care")
    return h


def main():
    coords_fixed = 0
    maps_wired = 0
    html_files_cleaned = 0

    # 1. Location JSON files
    for p in sorted(glob.glob(os.path.join(REPO, "data", "locations", "*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        slug = d["slug"]
        if slug == "huntsville-al":
            continue
        changed = False
        cov = cov_by_slug.get(slug)
        gid = cov["geo_id"] if cov else ""
        auth = DISTRICT_COORDS.get(slug) or places.get(gid) or comms.get(gid)
        if auth:
            lat, lng = auth
            if d.get("geo", {}).get("lat") != lat or d.get("geo", {}).get("lng") != lng:
                d["geo"] = {"lat": lat, "lng": lng}
                coords_fixed += 1
                changed = True
            for sp in d.get("spokes", []):
                if sp.get("geo", {}).get("lat") != lat or sp.get("geo", {}).get("lng") != lng:
                    sp["geo"] = {"lat": lat, "lng": lng}
                    changed = True

        h = d.get("mainContentHtml", "")
        if h:
            h2 = clean_html_artifacts(h)
            if "Launch 3D Satellite View" in h2 and "data-map-trigger" not in h2:
                lat = d["geo"]["lat"]
                lng = d["geo"]["lng"]
                h2 = re.sub(
                    r'(<button\s+type="button")(\s+class="[^"]*">[^<]*<svg[^>]*>.*?</svg><span>Launch 3D Satellite View</span></button>)',
                    rf'\1 data-map-trigger="true" data-lat="{lat}" data-lng="{lng}"\2',
                    h2,
                    count=1,
                    flags=re.S,
                )
                if "data-map-trigger" in h2:
                    maps_wired += 1
            if h2 != h:
                d["mainContentHtml"] = h2
                html_files_cleaned += 1
                changed = True

        for sp in d.get("spokes", []):
            sh = sp.get("mainContentHtml", "")
            if sh:
                sh2 = clean_html_artifacts(sh)
                if sh2 != sh:
                    sp["mainContentHtml"] = sh2
                    changed = True

        if changed:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2, ensure_ascii=False)

    # 2. Service JSON files
    for p in sorted(glob.glob(os.path.join(REPO, "data", "services", "*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        h = d.get("mainContentHtml", "")
        h2 = clean_html_artifacts(h)
        if h2 != h:
            d["mainContentHtml"] = h2
            html_files_cleaned += 1
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2, ensure_ascii=False)

    # 3. Core pages.json (JSX casing + Lighthouse Accessibility contrast fix on Expanded Verified Mobile County Coverage)
    pg_path = os.path.join(REPO, "data", "pages.json")
    pg = json.load(open(pg_path, encoding="utf-8"))
    pg_changed = False
    for k, v in pg.items():
        h = v.get("mainContentHtml", "")
        h2 = clean_html_artifacts(h)
        # Fix dark-purple eyebrow on dark #090A14 background -> wrap in light ivory panel or use high-contrast cyan on dark
        old_bar = '<div class="mt-6 border-t border-[#0D0F18]/12 pt-5 text-center"><p class="font-mono text-[11px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">Expanded Verified Mobile County Coverage</p>'
        new_bar = '<div class="border-t border-[#0D0F18]/12 bg-[#F6F4EF] px-5 py-8 text-center"><p class="font-mono text-[11px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">Expanded Verified Mobile County Coverage</p>'
        if old_bar in h2:
            h2 = h2.replace(old_bar, new_bar)
        if h2 != h:
            v["mainContentHtml"] = h2
            pg_changed = True
            html_files_cleaned += 1
    if pg_changed:
        with open(pg_path, "w", encoding="utf-8") as f:
            json.dump(pg, f, indent=2, ensure_ascii=False)

    # 4. Guides
    for p in sorted(glob.glob(os.path.join(REPO, "content", "resources", "*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        h = d.get("mainContentHtml", "")
        h2 = clean_html_artifacts(h)
        if h2 != h:
            d["mainContentHtml"] = h2
            html_files_cleaned += 1
            with open(p, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2, ensure_ascii=False)

    print({"coords_fixed": coords_fixed, "maps_wired": maps_wired, "html_files_cleaned": html_files_cleaned})


if __name__ == "__main__":
    main()
