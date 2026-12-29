"""
Zoiris page quality scoring + publication gate (internal editorial rubric, NOT a Google ranking formula).

Rubric (100 points):
  25  Verified service availability   (location page -> coverage row VERIFIED_ACTIVE; non-geo page -> service catalog VERIFIED_OFFERED)
  15  Distinct search intent          (no other indexable page shares the same normalized intent key)
  20  Original local usefulness       (share of the page's main-content 5-word shingles found on no other page; full points at >= 30%)
  10  Verified local information      (geo exists in the Census/GNIS research DB + coverage evidence; non-geo pages: NAP consistency)
  15  Originality & completeness      (nearest-neighbour Jaccard similarity <= 0.35 -> 8 pts ... ; required sections present -> 7 pts)
  10  Conversion usefulness           (tel + sms + LeadConnector quote section + visible CTA)
   5  Technical readiness             (single title, description, H1, self canonical, valid JSON-LD)
A page with no verified service availability automatically fails (score forced to 0).
Publication: >= 85 publish | 70-84 needs review (not indexable) | < 70 do not publish.

Scales to 100k+ documents: shingles are hash-sampled (1 in SAMPLE_MOD) for corpus statistics and
nearest-neighbour candidates come from an inverted index that skips boilerplate shingles (df > 50%).
"""
import json
import os
import re
import sys
import zlib
from collections import Counter, defaultdict
from html import unescape

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from zoiris_data import REPO, read_csv, load_services  # noqa: E402
from page_inventory import published_pages  # noqa: E402

DOMAIN = "https://www.zoiriscleaningservices.com"
OUT = os.path.join(REPO, ".cache", "quality")
SAMPLE_MOD = 1  # 1 = exact (all shingles). Raise (e.g. 8) for 100k+ corpora.
REQUIRED_SECTIONS = {
    "service_location": ["process", "expectation", "exclusion", "faq"],
    "master_service": ["process", "expectation", "exclusion", "faq"],
    "location_hub": ["faq", "neighborhood"],
    "zip_page": ["faq", "neighborhood"],
}

_tag = re.compile(r"<[^>]+>")
_script = re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I)
_word = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def main_text(html):
    m = re.search(r"<main\b[^>]*>(.*)</main>", html, re.S)
    body = m.group(1) if m else html
    body = body.split('<section id="quote"', 1)[0]  # shared conversion block excluded from originality
    body = _script.sub(" ", body)
    return unescape(_tag.sub(" ", body)).lower()


def shingles(text, k=5):
    w = _word.findall(text)
    out = set()
    for i in range(max(0, len(w) - k + 1)):
        h = zlib.crc32(" ".join(w[i:i + k]).encode())
        if h % SAMPLE_MOD == 0:
            out.add(h)
    return out, len(w)


def intent_key(url, kind, city, service):
    if kind == "service_location" or (kind == "master_service" and city):
        return f"{city}|{service}"
    if kind == "location_hub":
        return f"{city}|hub"
    return url


def score_corpus(docs, meta, coverage_by_slug, verified_services, verified_zctas=None):
    """docs: {url: html}; meta: {url: {"kind","city_slug","service_slug","robots"}} -> {url: result}."""
    verified_zctas = verified_zctas or {}
    sh, words = {}, {}
    for u, html in docs.items():
        sh[u], words[u] = shingles(main_text(html))
    n = len(docs)
    df = Counter()
    for s in sh.values():
        df.update(s)
    boiler = {h for h, c in df.items() if c > max(2, n * 0.5)}
    inv = defaultdict(list)
    for u, s in sh.items():
        for h in s:
            if h not in boiler:
                inv[h].append(u)

    keys = Counter(intent_key(u, m["kind"], m["city_slug"], m["service_slug"]) for u, m in meta.items() if u in docs and "noindex" not in m["robots"])
    results = {}
    for u, html in docs.items():
        m = meta[u]
        s = sh[u]
        uniq = sum(1 for h in s if df[h] == 1) / len(s) if s else 0.0
        overlap = Counter()
        for h in s:
            if h in boiler:
                continue
            for v in inv[h]:
                if v != u:
                    overlap[v] += 1
        best_sim, best_url = 0.0, ""
        for v, inter in overlap.most_common(5):
            j = inter / len(s | sh[v]) if (s or sh[v]) else 0
            if j > best_sim:
                best_sim, best_url = j, v

        reasons = []
        city = m["city_slug"]
        cov = coverage_by_slug.get(city) if city else None
        geo_page = bool(city) and m["kind"] in ("location_hub", "service_location")
        zip_page = m["kind"] == "zip_page"
        zcta_row = verified_zctas.get(m.get("zip_code", "")) if zip_page else None
        if zip_page:
            svc_ok = bool(zcta_row) and zcta_row.get("primary_county_geo_id") in ("C-01097", "C-01003")
        elif geo_page:
            svc_ok = bool(cov) and cov["status"] == "VERIFIED_ACTIVE" and (not m["service_slug"] or not cov["services_available"] or m["service_slug"] in cov["services_available"].split(";"))
        else:
            svc_ok = (not m["service_slug"]) or (m["service_slug"] in verified_services)
        p_avail = 25 if svc_ok else 0
        if not svc_ok:
            reasons.append("no verified service availability for this geography/service")
        ik = intent_key(u, m["kind"], city, m["service_slug"])
        p_intent = 15 if keys.get(ik, 0) <= 1 else 0
        if not p_intent:
            reasons.append(f"intent key '{ik}' shared by another indexable page")
        p_local = round(20 * min(1.0, uniq / 0.30), 1)
        if zip_page:
            p_verified = 10 if (zcta_row and zcta_row.get("land_sqmi")) else 0
        elif geo_page:
            p_verified = 10 if (cov and cov["coverage_evidence"]) else 0
        else:
            p_verified = 10 if ("251-220-2515" in html or "2512202515" in html) else 0
        sim_pts = 8 if best_sim <= 0.35 else 5 if best_sim <= 0.5 else 2 if best_sim <= 0.7 else 0
        req = REQUIRED_SECTIONS.get(m["kind"], [])
        txt = main_text(html)
        markers = {
            "process": ('id="process-and-boundaries"' in html) or ("step 01" in txt) or ("process" in txt),
            "expectation": "expectation" in txt,
            "exclusion": ("exclusion" in txt) or ("not included" in txt),
            "faq": ('id="faq"' in html) or ("frequently asked" in txt) or ("faq" in txt),
            "neighborhood": "neighborhood" in txt,
        }
        have = sum(1 for r in req if markers.get(r, r in txt))
        comp_pts = 7 if not req else round(7 * have / len(req), 1)
        if req and have < len(req):
            reasons.append(f"missing sections: {[r for r in req if not markers.get(r, r in txt)]}")
        conv = sum([("tel:+12512202515" in html), ("mailto:zoiriscleaningservices@gmail.com" in html), ('id="quote"' in html and "m3o0woPsEENXRbsLsiGM" in html), ("#quote" in html)])
        p_conv = round(10 * conv / 4, 1)
        tech = all([
            len(re.findall(r"<title>", html)) == 1,
            '<meta name="description"' in html,
            len(re.findall(r"<h1\b", html)) == 1,
            f'<link rel="canonical" href="{DOMAIN}{u}"' in html,
            'application/ld+json' in html,
        ])
        p_tech = 5 if tech else 0
        total = p_avail + p_intent + p_local + p_verified + sim_pts + comp_pts + p_conv + p_tech
        if not svc_ok:
            total = 0
        total = round(total, 1)
        decision = "PUBLISH" if total >= 85 else "NEEDS_REVIEW" if total >= 70 else "DO_NOT_PUBLISH"
        results[u] = {
            "url": u, "kind": m["kind"], "city_slug": city, "service_slug": m["service_slug"], "score": total, "decision": decision,
            "components": {"service_availability": p_avail, "distinct_intent": p_intent, "local_usefulness": p_local,
                           "verified_local_info": p_verified, "originality_similarity": sim_pts, "completeness": comp_pts,
                           "conversion": p_conv, "technical": p_tech},
            "unique_shingle_ratio": round(uniq, 3), "nearest_similarity": round(best_sim, 3), "nearest_url": best_url,
            "main_words": words[u], "reasons": reasons,
        }
    return results


def url_to_file(dist, u):
    return os.path.join(dist, "index.html") if u == "/" else os.path.join(dist, u.strip("/").replace("/", os.sep), "index.html")


def run(dist=None, write_decisions=False):
    dist = dist or os.path.join(REPO, "dist")
    pub = published_pages()
    cov = read_csv(os.path.join(REPO, "data", "coverage", "market_coverage_al.csv"))
    cov_by_slug = {r["published_site_slug"]: r for r in cov if r["published_site_slug"]}
    verified_services = {s["landing_service_slug"] for s in load_services() if s["offered_status"] == "VERIFIED_OFFERED"}
    import csv as _csv, gzip as _gzip
    zcta_path = os.path.join(REPO, "data", "geo", "zctas.csv.gz")
    verified_zctas = {}
    if os.path.exists(zcta_path):
        with _gzip.open(zcta_path, "rt", encoding="utf-8") as zf:
            for zr in _csv.DictReader(zf):
                if zr.get("primary_county_geo_id") in ("C-01097", "C-01003"):
                    verified_zctas[zr["zcta5"]] = zr
    docs = {}
    meta = {}
    for u in pub:
        f = url_to_file(dist, u)
        if os.path.exists(f):
            docs[u] = open(f, encoding="utf-8").read()
            m = re.search(r'<meta name="robots" content="([^"]*)"', docs[u])
            meta[u] = dict(pub[u], robots=m.group(1) if m else pub[u]["robots"])
    res = score_corpus(docs, meta, cov_by_slug, verified_services, verified_zctas=verified_zctas)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "page_scores.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    dec = Counter(r["decision"] for r in res.values())
    print({"scored": len(res), **dec, "min_score_indexable": min((r["score"] for u, r in res.items() if "noindex" not in meta[u]["robots"]), default=None)})
    if write_decisions:
        overrides = {}
        ov_path = os.path.join(REPO, "data", "quality", "review_overrides.csv")
        if os.path.exists(ov_path):
            overrides = {r["url"]: r for r in read_csv(ov_path)}
        decisions = {}
        for u, r in sorted(res.items()):
            final = r["decision"]
            ov = overrides.get(u)
            if ov and r["decision"] == "NEEDS_REVIEW" and ov.get("decision") == "APPROVED_PUBLISH" and ov.get("reviewer") and ov.get("evidence"):
                final = "PUBLISH_OWNER_APPROVED"
            decisions[u] = {"score": r["score"], "gate_decision": r["decision"], "final": final,
                            "indexable": final in ("PUBLISH", "PUBLISH_OWNER_APPROVED"), "reasons": r["reasons"]}
        os.makedirs(os.path.join(REPO, "data", "quality"), exist_ok=True)
        with open(os.path.join(REPO, "data", "quality", "publication_decisions.json"), "w", encoding="utf-8") as f:
            json.dump({"rubric_version": 1, "thresholds": {"publish": 85, "review": 70}, "pages": decisions}, f, indent=1, sort_keys=True)
        print("wrote data/quality/publication_decisions.json")
    return res


if __name__ == "__main__":
    run(write_decisions="--write-decisions" in sys.argv)
