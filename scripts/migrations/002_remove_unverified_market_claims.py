"""Data migration 002: remove published service claims for UNVERIFIED geographies (Huntsville / Madison County).

Coverage database status for Huntsville (P-0137000) and Madison County (C-01089) is UNVERIFIED (owner brief:
North Alabama markets are not confirmed). Pages for them are no longer rendered (coverage-driven publication),
so links and claims pointing to them are removed from the remaining content.
"""
import glob
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLOCKED_HREF = re.compile(r'<a\b[^>]*href="/(?:huntsville-al|counties/madison-county-al)/[^"]*"[^>]*>.*?</a>', re.S)


def remove_balanced(html, open_regex, tag):
    m = re.search(open_regex, html)
    if not m:
        return html, 0
    depth = 0
    for t in re.finditer(rf"<(/?){tag}\b[^>]*>", html[m.start():]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            end = m.start() + t.end()
            return html[:m.start()] + html[end:], 1
    raise ValueError("unbalanced")


def clean_html(h):
    n = 0
    h, k = remove_balanced(h, r'<section aria-labelledby="loc-north-al"', "section")
    n += k
    h, k = BLOCKED_HREF.subn("", h)
    n += k
    for old, new in (
        (", as well as select hubs like Huntsville.", "."),
        (", alongside regional coordination for Madison County.", "."),
        (" alongside regional coordination for Madison County", ""),
    ):
        if old in h:
            h = h.replace(old, new)
            n += 1
    h, k = re.subn(r"<li\b[^>]*>(?:(?!</li>).)*Huntsville(?:(?!</li>).)*</li>", "", h, flags=re.S)
    n += k
    return h, n


def walk(obj):
    n = 0
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if isinstance(v, str) and ("Huntsville" in v or "madison-county" in v or "Madison County" in v):
                if k == "mainContentHtml":
                    obj[k], c = clean_html(v)
                    n += c
                elif k in ("answer",):
                    obj[k] = v.replace(", as well as select hubs like Huntsville.", ".")
                    n += 1
            else:
                n += walk(v)
    elif isinstance(obj, list):
        for v in obj:
            n += walk(v)
    return n


def main():
    total = 0
    pages_path = os.path.join(REPO, "data", "pages.json")
    pages = json.load(open(pages_path, encoding="utf-8"))
    loc = pages.get("/locations/")
    if loc:
        loc["metaDescription"] = "Explore the 19 Mobile County & Baldwin County communities served by Zoiris: Mobile, Daphne, Fairhope, Spanish Fort, Gulf Shores & more."
    cty = pages.get("/counties/")
    if cty:
        cty["title"] = "Alabama Counties Served | Mobile & Baldwin County | Zoiris"
        cty["metaDescription"] = "Zoiris Cleaning Services covers Mobile County and Baldwin County, Alabama with contract-free residential, rental & commercial cleaning."
        cty["keywords"] = "Mobile County cleaning services,Baldwin County cleaning services,Eastern Shore cleaners,Zoiris Cleaning Services"
    total += walk(pages)
    with open(pages_path, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=2, ensure_ascii=False)
    for fpath in glob.glob(os.path.join(REPO, "data", "services", "*.json")) + [p for p in glob.glob(os.path.join(REPO, "data", "locations", "*.json")) if "huntsville" not in p]:
        obj = json.load(open(fpath, encoding="utf-8"))
        n = walk(obj)
        if n:
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(obj, f, indent=2, ensure_ascii=False)
        total += n
    print(f"Migration 002 applied {total} edits")


if __name__ == "__main__":
    main()
