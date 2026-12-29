"""
Zoiris geographic research database importer.

Builds /data/geo/* from authoritative public sources only:
  - US Census Bureau 2024 Gazetteer files (places, counties, ZCTAs, CBSAs)
  - US Census Bureau 2020 geographic reference codes (place -> county names)
  - US Census Bureau Vintage 2024 population estimates (incorporated places, counties, states)
  - OMB / Census July 2023 CBSA delineation file (county -> metro/micro area)
  - US Census Bureau 2020 ZCTA-to-county relationship file
  - USGS GNIS Domestic Names (Alabama populated places: recognized communities/neighborhood names, point only)

Nothing is invented. Fields that a source does not provide are left blank.
ZCTAs are Census statistical approximations of USPS ZIP delivery areas and are NOT treated as cities.

Usage:
  python scripts/geo/import_census_geography.py --download          # fetch sources into .cache/geo_raw then build
  python scripts/geo/import_census_geography.py --raw-dir <dir>      # build from an existing raw directory
"""
import argparse
import csv
import gzip
import io
import os
import re
import sys
import urllib.request
import zipfile
from collections import defaultdict
from datetime import date
from xml.etree import ElementTree as ET

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GEO_DIR = os.path.join(REPO, "data", "geo")
DEFAULT_RAW = os.path.join(REPO, ".cache", "geo_raw")

SOURCES = [
    ("CENSUS_GAZ_2024_PLACE", "US Census Bureau 2024 Gazetteer - Places", "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip", "places.zip"),
    ("CENSUS_GAZ_2024_COUNTY", "US Census Bureau 2024 Gazetteer - Counties", "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_counties_national.zip", "counties.zip"),
    ("CENSUS_GAZ_2024_ZCTA", "US Census Bureau 2024 Gazetteer - ZCTA5", "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_zcta_national.zip", "zcta.zip"),
    ("CENSUS_GAZ_2024_CBSA", "US Census Bureau 2024 Gazetteer - CBSA", "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_cbsa_national.zip", "cbsa.zip"),
    ("CENSUS_CODES_2020_PLACE", "US Census Bureau 2020 FIPS Place Codes (with county names)", "https://www2.census.gov/geo/docs/reference/codes2020/national_place2020.txt", "national_place2020.txt"),
    ("CENSUS_CODES_2020_COUNTY", "US Census Bureau 2020 FIPS County Codes", "https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt", "national_county2020.txt"),
    ("CENSUS_POPEST_V2024_SUB", "US Census Bureau Vintage 2024 Subcounty Population Estimates", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024.csv", "sub-est2024.csv"),
    ("CENSUS_POPEST_V2024_CO", "US Census Bureau Vintage 2024 County Population Estimates", "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv", "co-est2024-alldata.csv"),
    ("OMB_CBSA_DELINEATION_2023", "OMB/Census July 2023 CBSA Delineation (List 1)", "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx", "cbsa_delineation.xlsx"),
    ("CENSUS_REL_2020_ZCTA_COUNTY", "US Census Bureau 2020 ZCTA5-to-County Relationship File", "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt", "zcta_county_rel.txt"),
    ("USGS_GNIS_AL", "USGS GNIS Domestic Names - Alabama", "https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_AL_Text.zip", "gnis_al.zip"),
]

STATE_FIPS_50_PLUS_DC = {
    "01", "02", "04", "05", "06", "08", "09", "10", "11", "12", "13", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37",
    "38", "39", "40", "41", "42", "44", "45", "46", "47", "48", "49", "50", "51", "53", "54", "55", "56",
}

PLACE_SUFFIXES = [
    "city and borough", "consolidated government (balance)", "metropolitan government (balance)",
    "unified government (balance)", "metro government (balance)", "urban county", "city (balance)",
    "municipality", "borough", "village", "town", "city", "CDP", "plantation", "comunidad", "zona urbana",
    "corporation", "government",
]


def slugify(s: str) -> str:
    s = s.lower().replace("&", " and ").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def short_place_name(full: str) -> (str, str):
    for suf in PLACE_SUFFIXES:
        if full.endswith(" " + suf):
            return full[: -(len(suf) + 1)].strip(), suf
    return full, ""


def download_all(raw_dir: str):
    os.makedirs(raw_dir, exist_ok=True)
    for _, _, url, fname in SOURCES:
        dest = os.path.join(raw_dir, fname)
        if os.path.exists(dest) and os.path.getsize(dest) > 1000:
            continue
        print(f"Downloading {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "ZoirisGeoImporter/1.0 (+https://www.zoiriscleaningservices.com/)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
            f.write(r.read())


def read_zip_text(path: str, member_hint: str = ".txt") -> str:
    with zipfile.ZipFile(path) as z:
        name = [n for n in z.namelist() if n.endswith(member_hint)][0]
        return z.read(name).decode("utf-8", errors="replace")


def read_gazetteer(raw_dir: str, zip_name: str):
    txt = read_zip_text(os.path.join(raw_dir, zip_name))
    rows = []
    reader = csv.reader(io.StringIO(txt), delimiter="\t")
    header = [h.strip() for h in next(reader)]
    for row in reader:
        if not row:
            continue
        rows.append({header[i]: (row[i].strip() if i < len(row) else "") for i in range(len(header))})
    return rows


def parse_xlsx_first_sheet(path: str):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            sroot = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in sroot.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out = []
    for row in sheet.iter("{%s}row" % ns["m"]):
        vals = {}
        for c in row.findall("m:c", ns):
            ref = c.get("r", "")
            col = re.match(r"[A-Z]+", ref).group(0)
            v = c.find("m:v", ns)
            if v is None:
                isel = c.find("m:is", ns)
                text = "".join(t.text or "" for t in isel.iter("{%s}t" % ns["m"])) if isel is not None else ""
            elif c.get("t") == "s":
                text = shared[int(v.text)]
            else:
                text = v.text or ""
            vals[col] = text
        out.append(vals)
    return out


def fnum(v, nd=6):
    try:
        return f"{float(v):.{nd}f}"
    except Exception:
        return ""


def write_csv(path: str, fields, rows, gz=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if gz:
        # mtime=0 keeps gzip output byte-identical across runs (stable Git diffs)
        with open(path, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gzf:
                with io.TextIOWrapper(gzf, encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields)
                    w.writeheader()
                    w.writerows(rows)
    else:
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)


def build(raw_dir: str):
    retrieved = date.today().isoformat()

    # ---- Population estimates (Vintage 2024) ----
    state_pop, place_pop, place_counties_from_pop = {}, {}, defaultdict(set)
    with open(os.path.join(raw_dir, "sub-est2024.csv"), encoding="latin-1") as f:
        for r in csv.DictReader(f):
            if r["SUMLEV"] == "040":
                state_pop[r["STATE"]] = (r["NAME"], r["POPESTIMATE2024"])
            elif r["SUMLEV"] == "162":
                place_pop[r["STATE"] + r["PLACE"]] = r["POPESTIMATE2024"]
            elif r["SUMLEV"] == "157" and r["COUNTY"] != "000":
                place_counties_from_pop[r["STATE"] + r["PLACE"]].add(r["STATE"] + r["COUNTY"])
    county_pop = {}
    with open(os.path.join(raw_dir, "co-est2024-alldata.csv"), encoding="latin-1") as f:
        for r in csv.DictReader(f):
            if r["SUMLEV"] == "050":
                county_pop[r["STATE"] + r["COUNTY"]] = r["POPESTIMATE2024"]

    # ---- CBSA delineation (county -> CBSA) ----
    county_cbsa = {}
    cbsa_meta = {}
    rows = parse_xlsx_first_sheet(os.path.join(raw_dir, "cbsa_delineation.xlsx"))
    header_idx = next(i for i, r in enumerate(rows) if "CBSA Code" in r.values())
    hdr = rows[header_idx]
    col = {v: k for k, v in hdr.items()}
    for r in rows[header_idx + 1:]:
        code = r.get(col["CBSA Code"], "").strip()
        st = r.get(col["FIPS State Code"], "").strip().zfill(2)
        co = r.get(col["FIPS County Code"], "").strip().zfill(3)
        if not code or not st.strip("0"):
            continue
        county_cbsa[st + co] = code
        cbsa_meta[code] = (r.get(col["CBSA Title"], "").strip(), r.get(col["Metropolitan/Micropolitan Statistical Area"], "").strip())

    # ---- Counties ----
    gaz_counties = read_gazetteer(raw_dir, "counties.zip")
    counties_out = []
    county_by_state_name = {}
    state_usps = {}
    for r in gaz_counties:
        geoid = r["GEOID"]
        st = geoid[:2]
        if st not in STATE_FIPS_50_PLUS_DC:
            continue
        state_usps[st] = r["USPS"]
        county_by_state_name[(st, r["NAME"].lower())] = geoid
        cb = county_cbsa.get(geoid, "")
        counties_out.append({
            "geo_id": f"C-{geoid}",
            "county_fips": geoid,
            "state_usps": r["USPS"],
            "parent_geo_id": f"US-{r['USPS']}",
            "name": r["NAME"],
            "slug": f"{slugify(r['NAME'])}-{r['USPS'].lower()}",
            "metro_geo_id": f"M-{cb}" if cb else "",
            "population_2024": county_pop.get(geoid, ""),
            "lat": fnum(r["INTPTLAT"]),
            "lng": fnum(r["INTPTLONG"]),
            "land_sqmi": r["ALAND_SQMI"],
            "source_ids": "CENSUS_GAZ_2024_COUNTY;CENSUS_POPEST_V2024_CO;OMB_CBSA_DELINEATION_2023",
            "retrieved": retrieved,
        })
    counties_out.sort(key=lambda x: x["county_fips"])

    # ---- States ----
    states_out = []
    for st in sorted(STATE_FIPS_50_PLUS_DC):
        nm, pop = state_pop.get(st, ("", ""))
        usps = state_usps.get(st, "")
        states_out.append({
            "geo_id": f"US-{usps}",
            "state_fips": st,
            "usps": usps,
            "name": nm,
            "slug": slugify(nm),
            "kind": "federal_district" if st == "11" else "state",
            "population_2024": pop,
            "county_count": sum(1 for c in counties_out if c["county_fips"][:2] == st),
            "source_ids": "CENSUS_GAZ_2024_COUNTY;CENSUS_POPEST_V2024_SUB",
            "retrieved": retrieved,
        })

    # ---- Metros ----
    gaz_cbsa = {r["GEOID"]: r for r in read_gazetteer(raw_dir, "cbsa.zip")}
    metro_counts = defaultdict(int)
    for c in counties_out:
        if c["metro_geo_id"]:
            metro_counts[c["metro_geo_id"][2:]] += 1
    metros_out = []
    for code in sorted(metro_counts):
        title, kind = cbsa_meta.get(code, ("", ""))
        g = gaz_cbsa.get(code, {})
        metros_out.append({
            "geo_id": f"M-{code}",
            "cbsa_code": code,
            "name": title or g.get("NAME", ""),
            "kind": kind,
            "county_count_in_50_states_dc": metro_counts[code],
            "lat": fnum(g.get("INTPTLAT", "")),
            "lng": fnum(g.get("INTPTLONG", "")),
            "source_ids": "OMB_CBSA_DELINEATION_2023;CENSUS_GAZ_2024_CBSA",
            "retrieved": retrieved,
        })

    # ---- Places ----
    codes2020 = {}
    with open(os.path.join(raw_dir, "national_place2020.txt"), encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f, delimiter="|"):
            codes2020[r["STATEFP"] + r["PLACEFP"]] = r
    places_out = []
    for r in read_gazetteer(raw_dir, "places.zip"):
        geoid = r["GEOID"]
        st = geoid[:2]
        if st not in STATE_FIPS_50_PLUS_DC:
            continue
        short, suffix = short_place_name(r["NAME"])
        c2020 = codes2020.get(geoid, {})
        ptype = c2020.get("TYPE", "")
        incorporated = (r.get("FUNCSTAT", "") in ("A", "B", "C", "G")) and suffix != "CDP"
        cset = set(place_counties_from_pop.get(geoid, set()))
        if not cset and c2020.get("COUNTIES"):
            for cname in c2020["COUNTIES"].split("~~~"):
                g = county_by_state_name.get((st, cname.strip().lower()))
                if g:
                    cset.add(g)
        clist = sorted(cset)
        places_out.append({
            "geo_id": f"P-{geoid}",
            "place_geoid": geoid,
            "state_usps": r["USPS"],
            "name": short,
            "census_name": r["NAME"],
            "place_class": suffix or ptype,
            "incorporated": "1" if incorporated else "0",
            "funcstat": r.get("FUNCSTAT", ""),
            "slug": f"{slugify(short)}-{r['USPS'].lower()}",
            "parent_geo_id": f"C-{clist[0]}" if clist else f"US-{r['USPS']}",
            "county_geo_ids": ";".join(f"C-{c}" for c in clist),
            "population_2024": place_pop.get(geoid, ""),
            "lat": fnum(r["INTPTLAT"]),
            "lng": fnum(r["INTPTLONG"]),
            "land_sqmi": r["ALAND_SQMI"],
            "source_ids": "CENSUS_GAZ_2024_PLACE;CENSUS_CODES_2020_PLACE" + (";CENSUS_POPEST_V2024_SUB" if geoid in place_pop else ""),
            "retrieved": retrieved,
        })
    places_out.sort(key=lambda x: x["place_geoid"])

    # ---- ZCTAs ----
    zcta_parts = defaultdict(list)
    with open(os.path.join(raw_dir, "zcta_county_rel.txt"), encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f, delimiter="|"):
            z = r["GEOID_ZCTA5_20"]
            if not z:
                continue
            try:
                land = int(r["AREALAND_PART"] or 0)
            except ValueError:
                land = 0
            zcta_parts[z].append((land, r["GEOID_COUNTY_20"]))
    county_state = {c["county_fips"]: c["state_usps"] for c in counties_out}
    zctas_out = []
    for r in read_gazetteer(raw_dir, "zcta.zip"):
        z = r["GEOID"]
        parts = sorted(zcta_parts.get(z, []), reverse=True)
        parts = [p for p in parts if p[1][:2] in STATE_FIPS_50_PLUS_DC]
        if not parts:
            continue
        primary = parts[0][1]
        zctas_out.append({
            "geo_id": f"Z-{z}",
            "zcta5": z,
            "state_usps": county_state.get(primary, ""),
            "primary_county_geo_id": f"C-{primary}",
            "county_geo_ids": ";".join(sorted({f"C-{p[1]}" for p in parts})),
            "lat": fnum(r["INTPTLAT"]),
            "lng": fnum(r["INTPTLONG"]),
            "land_sqmi": r["ALAND_SQMI"],
            "note": "Census ZCTA (statistical approximation of a USPS ZIP area); not a city or neighborhood",
            "source_ids": "CENSUS_GAZ_2024_ZCTA;CENSUS_REL_2020_ZCTA_COUNTY",
            "retrieved": retrieved,
        })
    zctas_out.sort(key=lambda x: x["zcta5"])

    # ---- Alabama GNIS recognized communities / neighborhood names (point only, no boundaries) ----
    gnis_txt = read_zip_text(os.path.join(raw_dir, "gnis_al.zip"), "DomesticNames_AL.txt").lstrip("\ufeff")
    census_names_al = {(p["name"].lower(), p["parent_geo_id"]) for p in places_out if p["state_usps"] == "AL"}
    communities_out = []
    for r in csv.DictReader(io.StringIO(gnis_txt), delimiter="|"):
        if r.get("feature_class") != "Populated Place":
            continue
        cfips = "01" + (r.get("county_numeric") or "").zfill(3)
        parent = f"C-{cfips}"
        is_census_place = (r["feature_name"].lower(), parent) in census_names_al
        communities_out.append({
            "geo_id": f"G-{r['feature_id']}",
            "gnis_feature_id": r["feature_id"],
            "state_usps": "AL",
            "name": r["feature_name"],
            "parent_geo_id": parent,
            "county_name": r.get("county_name", ""),
            "matches_census_place": "1" if is_census_place else "0",
            "geo_type": "census_place_duplicate" if is_census_place else "community_or_neighborhood_name",
            "boundary": "NONE - GNIS point location only; no official boundary implied",
            "lat": fnum(r.get("prim_lat_dec", "")),
            "lng": fnum(r.get("prim_long_dec", "")),
            "source_ids": "USGS_GNIS_AL",
            "retrieved": retrieved,
        })
    communities_out.sort(key=lambda x: (x["parent_geo_id"], x["name"]))

    # ---- Write ----
    write_csv(os.path.join(GEO_DIR, "sources.csv"), ["source_id", "title", "url", "raw_file", "retrieved"],
              [{"source_id": s[0], "title": s[1], "url": s[2], "raw_file": s[3], "retrieved": retrieved} for s in SOURCES])
    write_csv(os.path.join(GEO_DIR, "states.csv"), list(states_out[0].keys()), states_out)
    write_csv(os.path.join(GEO_DIR, "metros.csv"), list(metros_out[0].keys()), metros_out)
    write_csv(os.path.join(GEO_DIR, "counties.csv"), list(counties_out[0].keys()), counties_out)
    write_csv(os.path.join(GEO_DIR, "places.csv.gz"), list(places_out[0].keys()), places_out, gz=True)
    write_csv(os.path.join(GEO_DIR, "zctas.csv.gz"), list(zctas_out[0].keys()), zctas_out, gz=True)
    write_csv(os.path.join(GEO_DIR, "communities_al.csv.gz"), list(communities_out[0].keys()), communities_out, gz=True)

    summary = {
        "states_and_dc": len(states_out),
        "counties": len(counties_out),
        "metros_micros": len(metros_out),
        "places": len(places_out),
        "incorporated_places": sum(1 for p in places_out if p["incorporated"] == "1"),
        "places_with_population_2024": sum(1 for p in places_out if p["population_2024"]),
        "zctas": len(zctas_out),
        "al_gnis_populated_places": len(communities_out),
    }
    print(summary)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default=DEFAULT_RAW)
    ap.add_argument("--download", action="store_true")
    a = ap.parse_args()
    if a.download:
        download_all(a.raw_dir)
    build(a.raw_dir)
