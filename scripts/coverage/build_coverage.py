"""
Build the verified service-coverage database.

Policy (never inferred from the national research DB):
  - VERIFIED_ACTIVE   : explicit owner-confirmed market rows in data/coverage/coverage_overrides.csv
  - PLANNED_EXPANSION : explicit rows only (none until owner declares a planned market)
  - UNVERIFIED        : default for every other Alabama county/place/community (research only)
  - NOT_SERVED        : default for every geography outside Alabama
  - INACTIVE          : Alabama places that previously had programmatic pages but no verified coverage

Outputs:
  data/coverage/market_coverage_al.csv      (every Alabama county, Census place, and GNIS community in Mobile/Baldwin)
  data/coverage/market_coverage_states.csv  (state-level status summary for all 50 states + DC)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from zoiris_data import COVERAGE, read_csv, write_csv, load_geo, load_services  # noqa: E402

LEGACY_LIST = os.path.join(COVERAGE, "legacy_programmatic_city_slugs.txt")


def build():
    geo = load_geo()
    services = load_services()
    verified_service_slugs = sorted({s["landing_service_slug"] for s in services if s["offered_status"] == "VERIFIED_OFFERED"})
    overrides = {r["geo_id"]: r for r in read_csv(os.path.join(COVERAGE, "coverage_overrides.csv"))}
    legacy = set()
    if os.path.exists(LEGACY_LIST):
        legacy = {l.strip() for l in open(LEGACY_LIST, encoding="utf-8") if l.strip()}

    rows = []

    def add(geo_id, geo_type, name, parent, slug, default_status, default_note):
        o = overrides.get(geo_id)
        if o:
            status = o["status"]
            row = {
                "geo_id": geo_id, "geo_type": geo_type, "name": name, "parent_geo_id": parent, "slug": o.get("site_slug") or slug,
                "status": status, "services_available": o["services_available"] or ";".join(verified_service_slugs),
                "restrictions": o["restrictions"], "coverage_evidence": o["coverage_evidence"],
                "geographic_limitations": o["geographic_limitations"], "last_verified": o["last_verified"],
                "owner_signoff": o["owner_signoff"], "published_site_slug": o.get("site_slug", ""),
            }
        else:
            row = {
                "geo_id": geo_id, "geo_type": geo_type, "name": name, "parent_geo_id": parent, "slug": slug,
                "status": default_status, "services_available": "", "restrictions": "",
                "coverage_evidence": default_note, "geographic_limitations": "", "last_verified": "",
                "owner_signoff": "", "published_site_slug": "",
            }
        assert row["status"] in ("VERIFIED_ACTIVE", "PLANNED_EXPANSION", "UNVERIFIED", "NOT_SERVED", "INACTIVE"), row
        rows.append(row)

    for c in geo["counties"]:
        if c["state_usps"] == "AL":
            add(c["geo_id"], "county", c["name"], c["parent_geo_id"], c["slug"], "UNVERIFIED", "Research only - no owner-confirmed crew coverage")
    for p in geo["places"]:
        if p["state_usps"] != "AL":
            continue
        default = "INACTIVE" if p["slug"] in legacy else "UNVERIFIED"
        note = ("Previously had legacy programmatic pages (removed Dec 2026); no verified crew coverage"
                if default == "INACTIVE" else "Research only - no owner-confirmed crew coverage")
        add(p["geo_id"], "census_place:" + p["place_class"], p["name"], p["parent_geo_id"], p["slug"], default, note)
    for g in geo["communities_al"]:
        if g["parent_geo_id"] in ("C-01097", "C-01003") and g["matches_census_place"] == "0":
            add(g["geo_id"], "gnis_community", g["name"], g["parent_geo_id"], f"{g['name'].lower().replace(' ', '-')}-al",
                "UNVERIFIED", "GNIS populated place inside a verified county; individual availability not confirmed")
    # Informal districts are only present via overrides (no official boundary source exists)
    for gid, o in overrides.items():
        if gid.startswith("N-"):
            add(gid, "informal_city_district", o["name"], o["parent_geo_id"], o["site_slug"], "UNVERIFIED", "")

    missing = [gid for gid in overrides if gid not in {r["geo_id"] for r in rows}]
    if missing:
        raise SystemExit(f"Coverage overrides reference unknown geo_ids: {missing}")

    fields = list(rows[0].keys())
    write_csv(os.path.join(COVERAGE, "market_coverage_al.csv"), fields, rows)

    st_rows = []
    for s in geo["states"]:
        if s["usps"] == "AL":
            st_rows.append({"geo_id": s["geo_id"], "name": s["name"], "status": "VERIFIED_ACTIVE (partial: Mobile & Baldwin counties only)",
                            "verified_active_markets": sum(1 for r in rows if r["status"] == "VERIFIED_ACTIVE"),
                            "note": "All other Alabama geographies are UNVERIFIED/INACTIVE research records"})
        else:
            st_rows.append({"geo_id": s["geo_id"], "name": s["name"], "status": "NOT_SERVED", "verified_active_markets": 0,
                            "note": "National research market only - no service claims may be published"})
    write_csv(os.path.join(COVERAGE, "market_coverage_states.csv"), list(st_rows[0].keys()), st_rows)

    from collections import Counter
    summary = Counter(r["status"] for r in rows)
    print({"alabama_rows": len(rows), **summary})
    return rows


if __name__ == "__main__":
    build()
