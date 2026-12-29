"""Shared loaders for Zoiris structured data (geo research DB, coverage, services)."""
import csv
import gzip
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(REPO, "data")
GEO = os.path.join(DATA, "geo")
COVERAGE = os.path.join(DATA, "coverage")

COVERAGE_STATUSES = ("VERIFIED_ACTIVE", "PLANNED_EXPANSION", "UNVERIFIED", "NOT_SERVED", "INACTIVE")


def read_csv(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows, gz=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if gz:
        import io
        with open(path, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as g:
                with io.TextIOWrapper(g, encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                    w.writeheader()
                    w.writerows(rows)
    else:
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)


def slugify(s):
    s = s.lower().replace("&", " and ").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def load_geo():
    return {
        "states": read_csv(os.path.join(GEO, "states.csv")),
        "counties": read_csv(os.path.join(GEO, "counties.csv")),
        "metros": read_csv(os.path.join(GEO, "metros.csv")),
        "places": read_csv(os.path.join(GEO, "places.csv.gz")),
        "zctas": read_csv(os.path.join(GEO, "zctas.csv.gz")),
        "communities_al": read_csv(os.path.join(GEO, "communities_al.csv.gz")),
    }


def load_services():
    return read_csv(os.path.join(COVERAGE, "services.csv"))


def load_coverage_overrides():
    return read_csv(os.path.join(COVERAGE, "coverage_overrides.csv"))


def load_location_pages():
    """Return {slug: location_json} for curated location data files."""
    out = {}
    d = os.path.join(DATA, "locations")
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".json"):
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                obj = json.load(f)
            out[obj["slug"]] = obj
    return out
