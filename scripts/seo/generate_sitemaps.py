import hashlib
import json
import os
from datetime import datetime, timezone
from xml.sax.saxutils import escape

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(REPO, "data")
DOMAIN = "https://www.zoiriscleaningservices.com"
LEDGER_PATH = os.path.join(DATA_DIR, "sitemap_lastmod_ledger.json")


def generate_all_sitemaps(dist_dir: str, built_pages: list) -> dict:
    """
    Generate categorized XML sitemaps in dist/sitemaps/*.xml + dist/sitemap-index.xml + dist/sitemap.xml.
    Only includes intended indexable (robots='index, follow'), self-canonical HTTP-200 pages.
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    old_ledger = {}
    if os.path.exists(LEDGER_PATH):
        try:
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                old_ledger = json.load(f)
        except Exception:
            old_ledger = {}

    new_ledger = {}
    buckets = {
        "sitemap-pages.xml": [],
        "sitemap-services.xml": [],
        "sitemap-locations.xml": [],
        "sitemap-service-locations.xml": [],
        "sitemap-resources.xml": [],
    }

    for pg in sorted(built_pages, key=lambda x: x["url_path"]):
        if not pg.get("indexable"):
            continue
        up = pg["url_path"]
        full_url = DOMAIN + up
        content_hash = hashlib.sha256(pg["semantic_fingerprint"].encode("utf-8")).hexdigest()[:16]
        prev = old_ledger.get(up)
        if prev and prev.get("hash") == content_hash:
            lastmod = prev["lastmod"]
        else:
            lastmod = today
        new_ledger[up] = {"hash": content_hash, "lastmod": lastmod}

        cat = pg["sitemap_category"]
        buckets[f"sitemap-{cat}.xml"].append((full_url, lastmod))

    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(new_ledger, f, indent=2, sort_keys=True)

    sitemaps_dir = os.path.join(dist_dir, "sitemaps")
    os.makedirs(sitemaps_dir, exist_ok=True)

    child_meta = []
    for fname, items in buckets.items():
        if not items:
            continue
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]
        latest_mod = max(lm for _, lm in items)
        for loc, lm in items:
            lines.append(f"  <url><loc>{escape(loc)}</loc><lastmod>{lm}</lastmod></url>")
        lines.append("</urlset>")
        with open(os.path.join(sitemaps_dir, fname), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        child_meta.append((f"{DOMAIN}/sitemaps/{fname}", latest_mod, len(items)))

    index_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for sloc, slm, _ in child_meta:
        index_lines.append(f"  <sitemap><loc>{escape(sloc)}</loc><lastmod>{slm}</lastmod></sitemap>")
    index_lines.append("</sitemapindex>")
    index_xml = "\n".join(index_lines) + "\n"

    # Write both /sitemap-index.xml (primary) and /sitemap.xml (compatibility alias for existing GSC registration)
    with open(os.path.join(dist_dir, "sitemap-index.xml"), "w", encoding="utf-8") as f:
        f.write(index_xml)
    with open(os.path.join(dist_dir, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(index_xml)

    # Write clean robots.txt disallowing private SERP Command Center & referencing sitemap-index.xml
    robots_txt = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /serp-command-center/\n\n"
        f"Sitemap: {DOMAIN}/sitemap-index.xml\n"
        f"Sitemap: {DOMAIN}/sitemap.xml\n"
    )
    with open(os.path.join(dist_dir, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots_txt)

    return {
        "total_indexable_urls": sum(c for _, _, c in child_meta),
        "children": [{"url": u, "lastmod": lm, "count": c} for u, lm, c in child_meta],
    }
