import hashlib
import json
import os
from collections import defaultdict
from datetime import datetime, timezone
from xml.sax.saxutils import escape

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(REPO, "data")
DOMAIN = "https://www.zoiriscleaningservices.com"
LEDGER_PATH = os.path.join(DATA_DIR, "sitemap_lastmod_ledger.json")

MAX_URLS_PER_SITEMAP = 50_000            # sitemaps.org / Google limit
MAX_BYTES_PER_SITEMAP = 50 * 1024 * 1024  # 50 MB uncompressed limit
STATE_SLUGS = {"AL": "alabama"}
CATEGORY_FILE = {
    "pages": "pages",
    "services": "services",
    "locations": "locations",
    "service-locations": "service-locations",
    "zips": "zips",
    "resources": "resources",
}

_HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
_TAIL = "</urlset>\n"


def url_entry(loc, lastmod):
    return f"  <url><loc>{escape(loc)}</loc><lastmod>{lastmod}</lastmod></url>\n"


def chunk_entries(entries, max_urls=MAX_URLS_PER_SITEMAP, max_bytes=MAX_BYTES_PER_SITEMAP):
    """Split (loc, lastmod) entries into sitemap bodies respecting both URL-count and byte limits."""
    chunks, cur, size = [], [], len(_HEAD) + len(_TAIL)
    for loc, lm in entries:
        e = url_entry(loc, lm)
        eb = len(e.encode("utf-8"))
        if cur and (len(cur) >= max_urls or size + eb > max_bytes):
            chunks.append(cur)
            cur, size = [], len(_HEAD) + len(_TAIL)
        cur.append((loc, lm, e))
        size += eb
    if cur:
        chunks.append(cur)
    return chunks


def segment_name(state, category, n):
    if category == "resources":
        return f"resources-{n:03d}.xml"
    return f"{STATE_SLUGS.get(state, state.lower())}-{CATEGORY_FILE[category]}-{n:03d}.xml"


def generate_all_sitemaps(dist_dir: str, built_pages: list) -> dict:
    """
    Segmented XML sitemaps:
      /sitemap-index.xml (+ /sitemap.xml alias for the existing Search Console registration)
      /sitemaps/<state>-<category>-NNN.xml, /sitemaps/resources-NNN.xml
    Only indexable, self-canonical pages are included. <lastmod> changes only when the page's semantic content hash changes.
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    old_ledger = {}
    if os.path.exists(LEDGER_PATH):
        try:
            old_ledger = json.load(open(LEDGER_PATH, encoding="utf-8"))
        except Exception:
            old_ledger = {}

    new_ledger = {}
    groups = defaultdict(list)
    for pg in sorted(built_pages, key=lambda x: x["url_path"]):
        if not pg.get("indexable"):
            continue
        up = pg["url_path"]
        content_hash = hashlib.sha256(pg["semantic_fingerprint"].encode("utf-8")).hexdigest()[:16]
        prev = old_ledger.get(up)
        lastmod = prev["lastmod"] if prev and prev.get("hash") == content_hash else today
        new_ledger[up] = {"hash": content_hash, "lastmod": lastmod}
        groups[(pg.get("state", "AL"), pg["sitemap_category"])].append((DOMAIN + up, lastmod))

    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(new_ledger, f, indent=2, sort_keys=True)

    sitemaps_dir = os.path.join(dist_dir, "sitemaps")
    os.makedirs(sitemaps_dir, exist_ok=True)
    files, child_meta = [], []
    order = ["pages", "services", "locations", "service-locations", "zips", "resources"]
    for (state, cat) in sorted(groups, key=lambda k: (k[0], order.index(k[1]) if k[1] in order else 99)):
        for i, chunk in enumerate(chunk_entries(groups[(state, cat)]), start=1):
            name = segment_name(state, cat, i)
            body = _HEAD + "".join(e for _, _, e in chunk) + _TAIL
            path = os.path.join(sitemaps_dir, name)
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != body:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(body)
            files.append(path)
            child_meta.append((f"{DOMAIN}/sitemaps/{name}", max(lm for _, lm, _ in chunk), len(chunk)))

    index_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    index_xml += "".join(f"  <sitemap><loc>{escape(u)}</loc><lastmod>{lm}</lastmod></sitemap>\n" for u, lm, _ in child_meta)
    index_xml += "</sitemapindex>\n"

    crawlers = [
        "*",
        "Googlebot",
        "Googlebot-Image",
        "Google-Extended",
        "Bingbot",
        "OAI-SearchBot",
        "GPTBot",
        "ChatGPT-User",
        "PerplexityBot",
        "ClaudeBot",
        "Applebot",
    ]
    crawler_blocks = "\n".join(f"User-agent: {ua}\nAllow: /\n" for ua in crawlers)
    sitemap_lines = [
        f"Sitemap: {DOMAIN}/sitemap-index.xml",
        f"Sitemap: {DOMAIN}/sitemap.xml",
        *(f"Sitemap: {u}" for u, _, _ in child_meta),
    ]
    robots_txt = (
        "# Zoiris Cleaning Services LLC - Mobile & Baldwin County, Alabama\n"
        f"# Canonical Host: {DOMAIN}/\n"
        f"# AI & Agentic Discovery: {DOMAIN}/llms.txt\n\n"
        f"{crawler_blocks}\n"
        + "\n".join(sitemap_lines)
        + "\n"
    )
    for name, content in (("sitemap-index.xml", index_xml), ("sitemap.xml", index_xml), ("robots.txt", robots_txt)):
        p = os.path.join(dist_dir, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        files.append(p)

    return {
        "total_indexable_urls": sum(c for _, _, c in child_meta),
        "children": [{"url": u, "lastmod": lm, "count": c} for u, lm, c in child_meta],
        "files": files,
    }
