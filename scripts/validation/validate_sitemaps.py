import os
import re
import sys
import xml.etree.ElementTree as ET

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST_DIR = os.path.join(REPO, "dist")
DOMAIN = "https://www.zoiriscleaningservices.com"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def url_to_dist_file(u: str) -> str:
    path = u[len(DOMAIN):]
    if path == "/":
        return os.path.join(DIST_DIR, "index.html")
    if path.endswith(".html"):
        return os.path.join(DIST_DIR, path.lstrip("/").replace("/", os.sep))
    return os.path.join(DIST_DIR, path.strip("/").replace("/", os.sep), "index.html")


def validate_sitemaps(dist_dir: str = DIST_DIR) -> tuple:
    errors = []

    idx_path = os.path.join(dist_dir, "sitemap-index.xml")
    alias_path = os.path.join(dist_dir, "sitemap.xml")
    for p in (idx_path, alias_path):
        if not os.path.exists(p):
            errors.append(f"Missing sitemap index: {p}")

    if errors:
        return False, errors, {}

    tree = ET.parse(idx_path)
    root = tree.getroot()
    child_locs = [el.text.strip() for el in root.findall("sm:sitemap/sm:loc", NS)]
    if len(child_locs) < 4:
        errors.append(f"Expected categorized child sitemaps in sitemap-index.xml, found {len(child_locs)}")

    all_sitemap_urls = []
    seen = set()
    date_re = re.compile(r"^\d{4}-\d{2}-\d{2}$")

    for cloc in child_locs:
        if not cloc.startswith(DOMAIN + "/sitemaps/"):
            errors.append(f"Invalid child sitemap loc: {cloc}")
            continue
        cfile = os.path.join(dist_dir, cloc[len(DOMAIN) + 1:].replace("/", os.sep))
        if not os.path.exists(cfile):
            errors.append(f"Child sitemap file missing on disk: {cfile}")
            continue
        ctree = ET.parse(cfile)
        croot = ctree.getroot()
        for uel in croot.findall("sm:url", NS):
            loc_el = uel.find("sm:loc", NS)
            lm_el = uel.find("sm:lastmod", NS)
            if loc_el is None or not loc_el.text:
                errors.append(f"Empty <loc> in {cfile}")
                continue
            u = loc_el.text.strip()
            if not u.startswith(DOMAIN + "/"):
                errors.append(f"Non-HTTPS or wrong-host URL in sitemap: {u}")
            if u in seen:
                errors.append(f"Duplicate URL across sitemaps: {u}")
            seen.add(u)
            all_sitemap_urls.append(u)

            if lm_el is None or not lm_el.text or not date_re.match(lm_el.text.strip()):
                errors.append(f"Invalid or missing <lastmod> on {u}")

            f_on_disk = url_to_dist_file(u)
            if not os.path.exists(f_on_disk):
                errors.append(f"Sitemap URL missing in dist output (404): {u}")
            else:
                with open(f_on_disk, "r", encoding="utf-8") as hf:
                    raw = hf.read()
                if 'http-equiv="refresh"' in raw.lower():
                    errors.append(f"Redirected URL mistakenly included in sitemap: {u}")
                m_rob = re.search(r'<meta name="robots" content="([^"]*)"', raw, re.IGNORECASE)
                if not m_rob or "noindex" in m_rob.group(1).lower():
                    errors.append(f"Noindex URL mistakenly included in sitemap: {u}")
                m_can = re.search(r'<link rel="canonical" href="([^"]*)"', raw, re.IGNORECASE)
                if not m_can or m_can.group(1).strip() != u:
                    errors.append(f"Incorrect canonical destination for sitemap URL {u}: {m_can.group(1) if m_can else 'MISSING'}")

    # Reverse check: ensure NO indexable HTML page in dist is missing from sitemaps, and collect internal link graph
    inbound = {u: 0 for u in seen}
    indexable_on_disk = set()
    for dirpath, _, filenames in os.walk(dist_dir):
        for fn in filenames:
            if not fn.endswith(".html"):
                continue
            full_p = os.path.join(dirpath, fn)
            rel = os.path.relpath(full_p, dist_dir).replace("\\", "/")
            if rel == "index.html":
                upath = "/"
            elif rel.endswith("/index.html"):
                upath = "/" + rel[:-len("index.html")]
            else:
                upath = "/" + rel

            with open(full_p, "r", encoding="utf-8") as hf:
                raw = hf.read()

            # Count outgoing internal links from non-redirect pages
            if 'http-equiv="refresh"' not in raw.lower():
                for href in re.findall(r'href="([^"#?]+)', raw):
                    target = None
                    if href.startswith("/") and not href.startswith("//"):
                        target = DOMAIN + href
                    elif href.startswith(DOMAIN):
                        target = href
                    if target in inbound and target != (DOMAIN + upath):
                        inbound[target] += 1

            m_rob = re.search(r'<meta name="robots" content="([^"]*)"', raw, re.IGNORECASE)
            rob = m_rob.group(1).lower() if m_rob else ""
            if "noindex" not in rob and 'http-equiv="refresh"' not in raw.lower():
                full_u = DOMAIN + upath
                indexable_on_disk.add(full_u)
                if full_u not in seen:
                    errors.append(f"Published indexable page missing from XML sitemaps: {full_u}")

    undiscoverable = [u for u, cnt in inbound.items() if cnt == 0 and u != f"{DOMAIN}/"]
    if undiscoverable:
        errors.append(f"Sitemap URLs not internally discoverable (orphans): {undiscoverable}")

    robots_path = os.path.join(dist_dir, "robots.txt")
    if not os.path.exists(robots_path):
        errors.append("Missing dist/robots.txt")
    else:
        rtxt = open(robots_path, "r", encoding="utf-8").read()
        if f"Sitemap: {DOMAIN}/sitemap-index.xml" not in rtxt:
            errors.append("robots.txt missing Sitemap: https://www.zoiriscleaningservices.com/sitemap-index.xml")
        if "serp-command-center" in rtxt or "private" in rtxt.lower():
            errors.append("robots.txt must not advertise private paths (robots.txt is public and is not access control)")

    stats = {
        "child_sitemaps_count": len(child_locs),
        "validated_sitemap_urls": len(seen),
        "indexable_html_pages_on_disk": len(indexable_on_disk),
        "orphan_sitemap_urls": len(undiscoverable),
    }
    return (len(errors) == 0), errors, stats


if __name__ == "__main__":
    ok, errs, st = validate_sitemaps()
    print("Sitemap Validation Stats:", st)
    if not ok:
        for e in errs:
            print("  [SITEMAP ERROR]", e)
        sys.exit(1)
    print("XML SITEMAP VALIDATION PASSED 100%.")
