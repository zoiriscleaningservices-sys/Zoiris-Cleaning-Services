import hashlib
import html
import json
import os
import re
import shutil
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(REPO, "data")
CONTENT_DIR = os.path.join(REPO, "content")
SRC_DIR = os.path.join(REPO, "src")
PUBLIC_DIR = os.path.join(REPO, "public")
DIST_DIR = os.path.join(REPO, "dist")
# Private artifacts (SEO Command Center + intelligence data) are NEVER written into the public dist.
# They are only published behind authenticated Cloudflare Worker routes (see /workers/).
PRIVATE_DIST_DIR = os.path.join(REPO, "dist-private")

sys.path.insert(0, os.path.join(REPO, "scripts", "seo"))
from generate_sitemaps import generate_all_sitemaps
from generate_serp_dashboard import generate_serp_command_center


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


BUILD_CACHE = os.path.join(REPO, ".build-cache")
MANIFEST_PATH = os.path.join(BUILD_CACHE, "build_manifest.json")
SHARED_DEP_FILES = [
    os.path.join(SRC_DIR, "templates", "base.html"),
    os.path.join(SRC_DIR, "templates", "generated_city_hub.html"),
    os.path.join(SRC_DIR, "templates", "generated_service_location.html"),
    os.path.join(SRC_DIR, "templates", "generated_zip_page.html"),
    os.path.join(SRC_DIR, "templates", "generated_zip_hub.html"),
    os.path.join(SRC_DIR, "components", "header.html"),
    os.path.join(SRC_DIR, "components", "footer.html"),
    os.path.join(SRC_DIR, "components", "quote_section.html"),
    os.path.join(SRC_DIR, "components", "mobile_cta_bar.html"),
    os.path.join(SRC_DIR, "components", "service_standards_block.html"),
    os.path.join(DATA_DIR, "business.json"),
    os.path.abspath(__file__),
]

# Shared assets referenced with a content-hash query (?v=) so a deploy can never be paired with a stale
# browser/CDN-cached stylesheet or script (GitHub Pages serves assets with max-age=600 under a fixed name).
VERSIONED_ASSETS = ["/assets/css/base.css", "/assets/css/zoiris-enhancements.css", "/assets/js/zoiris.js"]
SHARED_DEP_FILES += [os.path.join(PUBLIC_DIR, *a.strip("/").split("/")) for a in VERSIONED_ASSETS]


def version_asset_refs(html: str) -> str:
    for a in VERSIONED_ASSETS:
        p = os.path.join(PUBLIC_DIR, *a.strip("/").split("/"))
        if os.path.exists(p):
            v = file_sha256(p)[:10]
            html = html.replace(f'"{a}"', f'"{a}?v={v}"')
    return html


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class IncrementalWriter:
    """Content-hash incremental output writer with dependency fingerprints and stale-file cleanup.

    * Pages whose input fingerprint (page data + shared template/component/business deps) is unchanged and whose
      output file still matches the recorded hash are NOT re-rendered.
    * Files are only written when their bytes change (preserves mtimes; minimizes uploads).
    * Files left in dist that the current build did not produce are deleted (no stale routes).
    """

    def __init__(self, dist_dir: str, force: bool = False):
        self.dist = dist_dir
        os.makedirs(dist_dir, exist_ok=True)
        self.old = {}
        if os.path.exists(MANIFEST_PATH) and not force:
            try:
                self.old = json.load(open(MANIFEST_PATH, encoding="utf-8")).get("files", {})
            except Exception:
                self.old = {}
        self.new = {}
        self.stats = {"rendered": 0, "skipped_unchanged_inputs": 0, "written": 0, "unchanged_output": 0, "deleted_stale": 0}
        self.deps_hash = sha256_bytes(b"".join(open(p, "rb").read() for p in SHARED_DEP_FILES if os.path.exists(p)))

    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.dist).replace(os.sep, "/")

    def page_fingerprint(self, payload: dict) -> str:
        return sha256_bytes((self.deps_hash + json.dumps(payload, sort_keys=True, default=str)).encode("utf-8"))

    def can_skip(self, path: str, fingerprint: str) -> bool:
        rec = self.old.get(self.rel(path))
        # Cheap check (fingerprint + existence + size). Full content verification happens in QA (manifest hash audit).
        if rec and rec.get("fingerprint") == fingerprint and os.path.exists(path) and os.path.getsize(path) == rec.get("size"):
            self.new[self.rel(path)] = rec
            self.stats["skipped_unchanged_inputs"] += 1
            return True
        return False

    def write(self, path: str, data, fingerprint: str = "", meta: dict = None):
        b = data.encode("utf-8") if isinstance(data, str) else data
        digest = sha256_bytes(b)
        prev = self.old.get(self.rel(path))
        if os.path.exists(path) and os.path.getsize(path) == len(b) and ((prev and prev.get("sha256") == digest) or file_sha256(path) == digest):
            self.stats["unchanged_output"] += 1
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(b)
            self.stats["written"] += 1
        rec = {"sha256": digest, "size": len(b)}
        if fingerprint:
            rec["fingerprint"] = fingerprint
        if meta:
            rec.update(meta)
        self.new[self.rel(path)] = rec

    def claim(self, path: str, meta: dict = None):
        """Register a file written by another generator (sitemaps, robots.txt ...)."""
        with open(path, "rb") as f:
            b = f.read()
        rec = {"sha256": sha256_bytes(b), "size": len(b)}
        if meta:
            rec.update(meta)
        self.new[self.rel(path)] = rec

    def sync_tree(self, src_root: str):
        for root, _, files in os.walk(src_root):
            for fn in files:
                sp = os.path.join(root, fn)
                dp = os.path.join(self.dist, os.path.relpath(sp, src_root))
                st = os.stat(sp)
                prev = self.old.get(self.rel(dp))
                if prev and prev.get("src_mtime") == st.st_mtime_ns and prev.get("size") == st.st_size and os.path.exists(dp) and os.path.getsize(dp) == st.st_size:
                    self.new[self.rel(dp)] = prev
                    self.stats["unchanged_output"] += 1
                    continue
                self.write(dp, open(sp, "rb").read(), meta={"kind": "asset", "src_mtime": st.st_mtime_ns})

    def finish(self, stats_extra: dict = None) -> dict:
        for root, _, files in os.walk(self.dist):
            for fn in files:
                p = os.path.join(root, fn)
                if self.rel(p) not in self.new:
                    os.remove(p)
                    self.stats["deleted_stale"] += 1
        for root, dirs, files in os.walk(self.dist, topdown=False):
            if root != self.dist and not os.listdir(root):
                os.rmdir(root)
        os.makedirs(BUILD_CACHE, exist_ok=True)
        with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
            json.dump({"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "deps_hash": self.deps_hash, "files": self.new}, f, indent=0, sort_keys=True)
        out = dict(self.stats)
        if stats_extra:
            out.update(stats_extra)
        with open(os.path.join(BUILD_CACHE, "last_build_stats.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        return out


def load_coverage_status():
    """Coverage-driven publication: {site_slug or county slug: status}."""
    path = os.path.join(DATA_DIR, "coverage", "market_coverage_al.csv")
    status = {}
    if os.path.exists(path):
        import csv as _csv
        with open(path, encoding="utf-8") as f:
            for r in _csv.DictReader(f):
                if r["published_site_slug"]:
                    status[r["published_site_slug"]] = r["status"]
                if r["geo_type"] == "county":
                    status["county:" + r["slug"]] = r["status"]
    return status


def esc(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


_SVG_BLOCK = re.compile(r"<svg\b.*?</svg>", re.S)
_ID_ATTR = re.compile(r'\sid="([^"]+)"')


def dedupe_svg_ids(doc: str) -> str:
    """Reused inline SVG dividers repeat gradient ids (invalid HTML). Rename repeats per <svg> block, updating url(#id)/href refs."""
    seen = set(_ID_ATTR.findall(_SVG_BLOCK.sub("", doc)))  # ids outside SVGs are authoritative
    counter = {}

    def fix(m):
        block = m.group(0)
        for i in _ID_ATTR.findall(block):
            if i in seen:
                counter[i] = counter.get(i, 1) + 1
                new = f"{i}-{counter[i]}"
                block = block.replace(f'id="{i}"', f'id="{new}"').replace(f"url(#{i})", f"url(#{new})").replace(f'href="#{i}"', f'href="#{new}"')
            else:
                seen.add(i)
        return block

    return _SVG_BLOCK.sub(fix, doc)


def url_path_to_dist_file(dist_dir: str, url_path: str) -> str:
    clean = url_path.strip()
    if clean == "/":
        return os.path.join(dist_dir, "index.html")
    if clean.endswith(".html"):
        return os.path.join(dist_dir, clean.lstrip("/").replace("/", os.sep))
    return os.path.join(dist_dir, clean.strip("/").replace("/", os.sep), "index.html")


def build_json_ld(business: dict, url_path: str, title: str, desc: str, og_img_abs: str, breadcrumbs: list, faqs: list, service_obj: dict = None, city_obj: dict = None) -> str:
    domain = business["canonicalHost"]
    page_url = domain + url_path
    org_id = f"{domain}/#organization"
    lb_id = f"{domain}/#localbusiness"
    ws_id = f"{domain}/#website"
    wp_id = f"{page_url}#webpage"

    graph = []

    # Organization node on Homepage & About
    if url_path in ("/", "/about/", "/contact/"):
        graph.append({
            "@type": "Organization",
            "@id": org_id,
            "name": business["brandName"],
            "legalName": business["legalName"],
            "url": f"{domain}/",
            "logo": {"@type": "ImageObject", "url": f"{domain}/images/zoiris-logo.png"},
            "telephone": business["telephoneE164"],
            "email": business["email"],
            "contactPoint": [{
                "@type": "ContactPoint",
                "telephone": business["telephoneE164"],
                "email": business["email"],
                "contactType": "customer service",
                "areaServed": ["Mobile County, AL", "Baldwin County, AL"],
                "availableLanguage": business["languages"],
            }],
            "sameAs": [s["url"] for s in business["socialProfiles"]],
        })

    # Truthful Service-Area LocalBusiness / HousekeepingService (ZERO self-serving AggregateRating, ZERO fake street office per city!)
    area_served = [
        {"@type": "AdministrativeArea", "name": "Mobile County, Alabama"},
        {"@type": "AdministrativeArea", "name": "Baldwin County, Alabama"},
        {"@type": "City", "name": "Mobile, AL"},
        {"@type": "City", "name": "Daphne, AL"},
        {"@type": "City", "name": "Fairhope, AL"},
        {"@type": "City", "name": "Spanish Fort, AL"},
        {"@type": "City", "name": "Foley, AL"},
        {"@type": "City", "name": "Gulf Shores, AL"},
        {"@type": "City", "name": "Orange Beach, AL"},
        {"@type": "City", "name": "Saraland, AL"},
        {"@type": "City", "name": "Semmes, AL"},
        {"@type": "City", "name": "Theodore, AL"},
        {"@type": "City", "name": "Satsuma, AL"},
        {"@type": "City", "name": "Grand Bay, AL"},
        {"@type": "City", "name": "Dauphin Island, AL"},
    ]
    if city_obj and city_obj.get("verifiedOperationalCoverage"):
        area_served = [
            {
                "@type": "City",
                "name": f"{city_obj['name']}, Alabama",
                "geo": {
                    "@type": "GeoCoordinates",
                    "latitude": city_obj["geo"]["lat"],
                    "longitude": city_obj["geo"]["lng"],
                },
            },
            {"@type": "AdministrativeArea", "name": f"{city_obj['county']}, Alabama"},
        ]

    graph.append({
        "@type": ["LocalBusiness", "HousekeepingService"],
        "additionalType": "https://schema.org/CleaningService",
        "@id": lb_id,
        "name": business["brandName"],
        "legalName": business["legalName"],
        "url": f"{domain}/",
        "image": f"{domain}/images/precision-cleaning-detail.jpg",
        "logo": {"@type": "ImageObject", "url": f"{domain}/images/zoiris-logo.png"},
        "telephone": business["telephoneE164"],
        "email": business["email"],
        "availableLanguage": business["languages"],
        "areaServed": area_served,
        "sameAs": [s["url"] for s in business["socialProfiles"]],
    })

    graph.append({
        "@type": "WebSite",
        "@id": ws_id,
        "url": f"{domain}/",
        "name": business["brandName"],
        "inLanguage": ["en-US", "es-US"],
    })

    wp_node = {
        "@type": "WebPage",
        "@id": wp_id,
        "url": page_url,
        "name": title,
        "description": desc,
        "isPartOf": {"@id": ws_id},
        "about": {"@id": lb_id},
        "primaryImageOfPage": {"@type": "ImageObject", "url": og_img_abs},
    }
    graph.append(wp_node)

    if service_obj:
        svc_area = area_served
        svc_name = service_obj["name"]
        if city_obj:
            svc_name = f"{service_obj['name']} in {city_obj['name']}, AL"
        graph.append({
            "@type": "Service",
            "@id": f"{page_url}#service",
            "name": svc_name,
            "serviceType": service_obj.get("kicker", "Cleaning Service"),
            "description": desc,
            "url": page_url,
            "provider": {"@id": lb_id},
            "areaServed": svc_area,
        })

    if breadcrumbs:
        items = []
        for idx, b in enumerate(breadcrumbs, start=1):
            burl = b["url"]
            if not burl.startswith("http"):
                burl = domain + (burl if burl.startswith("/") else "/" + burl)
            items.append({
                "@type": "ListItem",
                "position": idx,
                "name": b["name"],
                "item": burl,
            })
        graph.append({
            "@type": "BreadcrumbList",
            "@id": f"{page_url}#breadcrumb",
            "itemListElement": items,
        })

    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return f'<script type="application/ld+json">{payload}</script>'


def render_standards_component(tpl: str, svc: dict, city_name: str = "") -> str:
    heading = f"How We Execute {svc['name']}" + (f" in {city_name}, AL" if city_name else "")
    steps_html = []
    for st in svc["cleaningProcess"]:
        steps_html.append(
            f'<div class="z-chamfer-sm border border-[#0D0F18]/12 bg-white p-6">'
            f'<span class="font-mono text-xs font-semibold tracking-[0.2em] text-[#4B39B8]">STEP {esc(st["step"])}</span>'
            f'<h3 class="mt-2 font-display text-lg font-semibold text-[#090A14]">{esc(st["title"])}</h3>'
            f'<p class="mt-2 text-sm leading-relaxed text-[#3B3F54]">{esc(st["detail"])}</p>'
            f'</div>'
        )
    exp_html = "".join(f'<li class="flex items-start gap-2.5"><span class="mt-1 text-[#4B39B8]">✓</span><span>{esc(x)}</span></li>' for x in svc["customerExpectations"])
    exc_html = "".join(f'<li class="flex items-start gap-2.5"><span class="mt-1 text-slate-400">•</span><span>{esc(x)}</span></li>' for x in svc["exclusionsAndLimitations"])
    return (
        tpl.replace("{{STANDARDS_HEADING}}", esc(heading))
        .replace("{{PROCESS_STEPS_HTML}}", "".join(steps_html))
        .replace("{{EXPECTATIONS_LIST_HTML}}", exp_html)
        .replace("{{EXCLUSIONS_LIST_HTML}}", exc_html)
    )


def render_breadcrumbs_li(breadcrumbs: list) -> str:
    parts = []
    for idx, b in enumerate(breadcrumbs):
        is_last = idx == len(breadcrumbs) - 1
        sep = '' if idx == 0 else '<span aria-hidden="true" class="text-white/35">/</span>'
        if is_last:
            parts.append(f'<li class="inline-flex items-center gap-2">{sep}<span class="text-[#BAE6FD]" aria-current="page">{esc(b["name"])}</span></li>')
        else:
            parts.append(f'<li class="inline-flex items-center gap-2">{sep}<a class="transition-colors hover:text-[#38BDF8]" href="{esc(b["url"])}">{esc(b["name"])}</a></li>')
    return "".join(parts)


def render_faq_details(faqs: list) -> str:
    items = []
    for idx, f in enumerate(faqs):
        open_attr = " open" if idx == 0 else ""
        items.append(
            f'<details class="z-faq-details rounded-2xl border border-[#0D0F18]/12 bg-white p-6"{open_attr}>'
            f'<summary class="flex items-center justify-between gap-4 font-display text-base font-semibold text-[#090A14]">'
            f'<span>{esc(f["question"])}</span>'
            f'<span class="z-faq-chevron font-mono text-xs text-[#4B39B8] transition-transform">▼</span>'
            f'</summary>'
            f'<p class="mt-3 text-sm leading-relaxed text-[#3B3F54]">{esc(f["answer"])}</p>'
            f'</details>'
        )
    return "".join(items)


def build_llms_files(dist_dir: str, business: dict, services: dict, locations: list):
    llms = [
        f"# {business['legalName']}",
        "",
        "> Contract-free residential housekeeping, top-to-bottom deep cleaning, move-in/move-out resets, coastal vacation rental turnovers, commercial office janitorial, post-construction cleanup, and exterior soft washing across Mobile County and Baldwin County, Alabama. Bilingual English & Español local coordination.",
        "",
        "## Verified Business Identity",
        f"- Legal Business Name: {business['legalName']}",
        f"- Website: {business['websiteUrl']}",
        f"- Telephone / SMS: {business['telephoneDisplay']} ({business['telephoneHref']})",
        f"- WhatsApp: {business['whatsappHref']}",
        f"- Email: {business['email']}",
        f"- Business Model: {business['businessModel']}",
        "- Pricing & Scheduling Policy: Personalized room-by-room cleaning estimates with contract-free scheduling (request an estimate via website form, phone, SMS, or WhatsApp).",
        f"- Verified Google Business Profile Rating: {business['verifiedGoogleReviewsSummary']['ratingValue']} stars across {business['verifiedGoogleReviewsSummary']['reviewCount']} Google reviews",
        "",
        "## Core Cleaning Services",
    ]
    for slug, s in sorted(services.items()):
        llms.append(f"- [{s['name']}]({business['canonicalHost']}{s['canonicalUrl']}): {s['metaDescription']}")
    llms.append("")
    llms.append("## Verified Mobile & Baldwin County Service Hubs")
    for loc in sorted(locations, key=lambda x: x["slug"]):
        if not loc.get("verifiedOperationalCoverage"):
            continue
        llms.append(f"- [{loc['name']}, AL ({loc['county']})]({business['canonicalHost']}{loc['urlPath']}): {loc['metaDescription']}")

    txt = "\n".join(llms) + "\n"
    with open(os.path.join(dist_dir, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(txt)
    with open(os.path.join(dist_dir, "llms-full.txt"), "w", encoding="utf-8") as f:
        f.write(txt)


def build_site(dist_dir: str = DIST_DIR, force: bool = False) -> dict:
    t_start = time.perf_counter()
    writer = IncrementalWriter(dist_dir, force=force)
    writer.sync_tree(PUBLIC_DIR)
    coverage_status = load_coverage_status()
    unpublished = []
    gated_noindex = []
    qd_path = os.path.join(DATA_DIR, "quality", "publication_decisions.json")
    quality_decisions = json.load(open(qd_path, encoding="utf-8"))["pages"] if os.path.exists(qd_path) else {}

    business = json.loads(read_text(os.path.join(DATA_DIR, "business.json")))
    pages_db = json.loads(read_text(os.path.join(DATA_DIR, "pages.json")))
    redirects = json.loads(read_text(os.path.join(DATA_DIR, "redirects.json")))

    services = {}
    for fn in sorted(os.listdir(os.path.join(DATA_DIR, "services"))):
        if fn.endswith(".json"):
            sobj = json.loads(read_text(os.path.join(DATA_DIR, "services", fn)))
            services[sobj["slug"]] = sobj

    locations = []
    for fn in sorted(os.listdir(os.path.join(DATA_DIR, "locations"))):
        if fn.endswith(".json"):
            locations.append(json.loads(read_text(os.path.join(DATA_DIR, "locations", fn))))

    guides = []
    for fn in sorted(os.listdir(os.path.join(CONTENT_DIR, "resources"))):
        if fn.endswith(".json"):
            guides.append(json.loads(read_text(os.path.join(CONTENT_DIR, "resources", fn))))

    zips_list = []
    zips_dir = os.path.join(DATA_DIR, "zips")
    if os.path.isdir(zips_dir):
        for fn in sorted(os.listdir(zips_dir)):
            if fn.endswith(".json"):
                zips_list.append(json.loads(read_text(os.path.join(zips_dir, fn))))
    valid_zip_codes = {z["zip"] for z in zips_list}

    # Load components & templates
    base_tpl = version_asset_refs(read_text(os.path.join(SRC_DIR, "templates", "base.html")))
    hub_tpl = read_text(os.path.join(SRC_DIR, "templates", "generated_city_hub.html"))
    spoke_tpl = read_text(os.path.join(SRC_DIR, "templates", "generated_service_location.html"))
    zip_page_tpl = read_text(os.path.join(SRC_DIR, "templates", "generated_zip_page.html"))
    zip_hub_tpl = read_text(os.path.join(SRC_DIR, "templates", "generated_zip_hub.html"))
    tpl_404 = version_asset_refs(read_text(os.path.join(SRC_DIR, "templates", "404.html")))
    tpl_redirect = read_text(os.path.join(SRC_DIR, "templates", "redirect.html"))

    header_comp = read_text(os.path.join(SRC_DIR, "components", "header.html"))
    standards_comp = read_text(os.path.join(SRC_DIR, "components", "service_standards_block.html"))
    quote_comp = read_text(os.path.join(SRC_DIR, "components", "quote_section.html"))
    mobile_bar_comp = read_text(os.path.join(SRC_DIR, "components", "mobile_cta_bar.html"))
    footer_comp = read_text(os.path.join(SRC_DIR, "components", "footer.html"))

    ga4_id = (business.get("analytics", {}).get("ga4MeasurementId") or "").strip()
    ga4_script = ""
    if ga4_id:
        ga4_script = (
            f'<script async src="https://www.googletagmanager.com/gtag/js?id={esc(ga4_id)}"></script>'
            f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag("js",new Date());gtag("config","{esc(ga4_id)}");</script>'
        )

    built_pages = []
    domain = business["canonicalHost"]

    def write_page(url_path: str, title: str, desc: str, robots: str, main_html: str, page_type: str, sitemap_cat: str,
                   og_img: str = "/images/precision-cleaning-detail.jpg", og_alt: str = "Zoiris Cleaning Services in Mobile and Baldwin County, Alabama",
                   hero_desk: str = "", hero_mob: str = "", geo_place: str = "Mobile, Alabama", geo_lat: float = 30.6954, geo_lng: float = -88.0399,
                   breadcrumbs: list = None, faqs: list = None, service_obj: dict = None, city_obj: dict = None, include_quote: bool = True, standards_html: str = ""):
        out_f = url_path_to_dist_file(dist_dir, url_path)
        # Publication gate: pages that have not passed the quality rubric (or owner review) stay live for users but are not indexable.
        gate = quality_decisions.get(url_path)
        if gate and not gate["indexable"] and "noindex" not in robots.lower():
            robots = "noindex, follow"
            gated_noindex.append(url_path)
        indexable = ("noindex" not in robots.lower())
        page_meta = {"kind": page_type, "url": url_path, "indexable": indexable, "sitemap_category": sitemap_cat, "state": "AL"}
        # Fingerprint only the inputs this page actually renders (city/service objects reduced to the fields used).
        fp = writer.page_fingerprint({
            "url": url_path, "title": title, "desc": desc, "robots": robots, "main": main_html, "type": page_type,
            "og": [og_img, og_alt], "hero": [hero_desk, hero_mob], "geo": [geo_place, geo_lat, geo_lng],
            "bc": breadcrumbs, "faqs": faqs, "quote": include_quote, "standards": standards_html, "ga4": ga4_script,
            "svc": {k: service_obj.get(k) for k in ("slug", "name", "kicker")} if service_obj else None,
            "city": {k: city_obj.get(k) for k in ("slug", "name", "county", "geo", "verifiedOperationalCoverage")} if city_obj else None,
        })
        built_pages.append({
            "url_path": url_path,
            "dist_file": out_f,
            "indexable": indexable,
            "sitemap_category": sitemap_cat,
            "state": "AL",
            "kind": page_type,
            "fingerprint": fp,
            "semantic_fingerprint": f"{title}|{desc}|{sha256_bytes(main_html.encode('utf-8'))[:16]}|{sha256_bytes(standards_html.encode('utf-8'))[:16]}",
        })
        if writer.can_skip(out_f, fp):
            return
        writer.stats["rendered"] += 1
        is_home = (url_path == "/")
        lang_toggle = (
            '<div role="group" aria-label="Language switcher" class="hidden items-center rounded-full border border-white/18 bg-white/[0.06] p-0.5 text-[11px] font-semibold text-white/85 lg:inline-flex">'
            '<button type="button" data-lang-switch="en" aria-pressed="true" class="rounded-full bg-gradient-to-r from-[#4B39B8] to-[#00A8FF] px-2.5 py-1 uppercase text-white">EN</button>'
            '<button type="button" data-lang-switch="es" aria-pressed="false" class="rounded-full px-2.5 py-1 uppercase hover:text-white">ES</button>'
            '</div>'
        ) if is_home else ""
        hdr = header_comp.replace("{{LANG_TOGGLE_HTML}}", lang_toggle)

        preloads = []
        if hero_mob:
            preloads.append(f'<link rel="preload" as="image" href="{esc(hero_mob)}" type="image/webp" media="(max-width: 767px)" fetchpriority="high"/>')
        if hero_desk:
            preloads.append(f'<link rel="preload" as="image" href="{esc(hero_desk)}" type="image/webp" media="(min-width: 768px)" fetchpriority="high"/>')

        og_abs = og_img if og_img.startswith("http") else domain + og_img
        canon_url = domain + url_path
        canon_tag = f'<link rel="canonical" href="{esc(canon_url)}"/>'
        jld = build_json_ld(business, url_path, title, desc, og_abs, breadcrumbs or [], faqs or [], service_obj=service_obj, city_obj=city_obj)

        doc = (
            base_tpl
            .replace("{{TITLE}}", esc(title))
            .replace("{{META_DESCRIPTION}}", esc(desc))
            .replace("{{ROBOTS}}", esc(robots))
            .replace("{{CANONICAL_TAG}}", canon_tag)
            .replace("{{GEO_PLACENAME}}", esc(geo_place))
            .replace("{{GEO_LAT}}", str(geo_lat))
            .replace("{{GEO_LNG}}", str(geo_lng))
            .replace("{{OG_URL}}", esc(canon_url))
            .replace("{{OG_IMAGE_ABS}}", esc(og_abs))
            .replace("{{OG_IMAGE_ALT}}", esc(og_alt))
            .replace("{{HERO_PRELOAD_TAGS}}", "\n  ".join(preloads))
            .replace("{{GA4_HEAD_SCRIPT}}", ga4_script)
            .replace("{{JSON_LD_SCRIPT}}", jld)
            .replace("{{PAGE_TYPE}}", esc(page_type))
            .replace("{{CITY_SLUG}}", esc(city_obj["slug"] if city_obj else ""))
            .replace("{{SERVICE_SLUG}}", esc(service_obj["slug"] if service_obj else ""))
            .replace("{{HEADER_HTML}}", hdr)
            .replace("{{MAIN_HTML}}", main_html)
            .replace("{{SERVICE_STANDARDS_HTML}}", standards_html)
            .replace("{{QUOTE_SECTION_HTML}}", quote_comp if include_quote else "")
            .replace("{{FOOTER_HTML}}", footer_comp)
            .replace("{{MOBILE_CTA_BAR_HTML}}", mobile_bar_comp)
        )

        writer.write(out_f, re.sub(r'\sid=""', "", dedupe_svg_ids(doc)), fingerprint=fp, meta=page_meta)

    # 1. Build Core & County Pages (from /data/pages.json)
    for url_p, rec in sorted(pages_db.items()):
        if url_p.startswith("/counties/") and url_p != "/counties/":
            cslug = url_p.strip("/").split("/")[-1]
            if coverage_status.get("county:" + cslug) != "VERIFIED_ACTIVE":
                unpublished.append((url_p, coverage_status.get("county:" + cslug, "UNKNOWN")))
                continue
            scat = "locations"
            ptype = "county_hub"
        elif url_p == "/guides/":
            scat = "resources"
            ptype = "guides_hub"
        else:
            scat = "pages"
            ptype = "home" if url_p == "/" else "core_page"
        inc_quote = url_p not in ("/privacy/", "/terms/")
        write_page(
            url_path=url_p,
            title=rec["title"],
            desc=rec["metaDescription"],
            robots=rec["robots"],
            main_html=rec["mainContentHtml"],
            page_type=ptype,
            sitemap_cat=scat,
            og_img=rec["ogImage"],
            og_alt=rec["ogAlt"],
            hero_desk=rec["heroDesktop"],
            hero_mob=rec["heroMobile"],
            geo_lat=rec["geo"]["lat"],
            geo_lng=rec["geo"]["lng"],
            breadcrumbs=rec["breadcrumbs"],
            faqs=rec["faqs"],
            include_quote=inc_quote,
        )

    # 2. Build 14 Master Service Pages (from /data/services/*.json)
    for slug, sobj in sorted(services.items()):
        st_html = render_standards_component(standards_comp, sobj)
        write_page(
            url_path=sobj["canonicalUrl"],
            title=sobj["seoTitle"],
            desc=sobj["metaDescription"],
            robots="index, follow",
            main_html=sobj["mainContentHtml"],
            page_type="master_service",
            sitemap_cat="services",
            og_img=sobj["ogImage"],
            og_alt=sobj["ogAlt"],
            hero_desk=sobj["heroDesktop"],
            hero_mob=sobj["heroMobile"],
            breadcrumbs=sobj["breadcrumbs"],
            faqs=sobj["faqs"],
            service_obj=sobj,
            standards_html=st_html,
        )

    # 3. Build 20 Location Hubs & All City × Service Spokes (from /data/locations/*.json)
    for loc in sorted(locations, key=lambda x: x["slug"]):
        if coverage_status.get(loc["slug"]) != "VERIFIED_ACTIVE":
            # Coverage-driven publication: no pages for UNVERIFIED / NOT_SERVED / INACTIVE geographies.
            unpublished.append((loc["urlPath"], coverage_status.get(loc["slug"], "NO_COVERAGE_ROW")))
            unpublished.extend((sp["urlPath"], "parent_unverified") for sp in loc["spokes"])
            continue
        c_place = f"{loc['name']}, Alabama"
        if loc.get("isGeneratedHub"):
            # Render from generated_city_hub.html template (e.g. Grand Bay, Spring Hill, Cottage Hill, etc.)
            nh_html = "".join(f"<li>✓ {esc(n)}</li>" for n in loc["neighborhoods"])
            cor_html = "".join(f"<li>• {esc(c)}</li>" for c in loc["corridors"])
            zips_html = "".join(
                (f'<a href="/zip/{esc(z)}/" class="rounded-full border border-[#4B39B8]/25 bg-white px-3.5 py-1.5 font-mono text-xs font-semibold text-[#4B39B8] transition-colors hover:border-[#4B39B8] hover:bg-[#4B39B8] hover:text-white">{esc(z)} →</a>'
                 if z in valid_zip_codes else
                 f'<span class="rounded-full border border-[#0D0F18]/15 bg-white px-3 py-1 font-mono text-xs font-semibold text-[#090A14]">{esc(z)}</span>')
                for z in loc["zipCodes"]
            )
            deep_paras = loc.get("localParagraphs") or []
            deep_dive_html = (
                '<div class="mx-auto mt-10 max-w-4xl rounded-3xl border border-[#0D0F18]/10 bg-white p-7 shadow-sm sm:p-9">'
                f'<p class="font-mono text-[11px] font-semibold tracking-[0.2em] text-[#4B39B8] uppercase">{esc(loc.get("localGuideEyebrow", "Local Property & Cleaning Brief"))}</p>'
                f'<h3 class="mt-2 font-display text-2xl font-semibold text-[#090A14]">{esc(loc.get("localGuideHeading", "How Our Crews Care for " + loc["name"] + " Properties"))}</h3>'
                '<div class="mt-4 space-y-3.5 text-[15px] leading-relaxed text-[#2D3142]">'
                + "".join(f"<p>{esc(p)}</p>" for p in deep_paras)
                + "</div></div>"
            ) if deep_paras else ""
            cards_html = "".join(
                f'<a href="{esc(sp["urlPath"])}" class="z-chamfer-sm z-card-lift block border border-[#0D0F18]/12 bg-white p-6 shadow-sm transition-all hover:border-[#4B39B8]">'
                f'<p class="font-mono text-[11px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">{esc(loc["name"])}, AL</p>'
                f'<h3 class="mt-2 font-display text-xl font-semibold text-[#090A14]">{esc(sp["serviceName"])}</h3>'
                f'<p class="mt-2 text-sm leading-relaxed text-[#3B3F54]">{esc(sp["heroLead"])}</p>'
                f'<span class="mt-4 inline-block font-mono text-xs font-semibold text-[#4B39B8]">Explore Service →</span></a>'
                for sp in loc["spokes"]
            )
            near_html = "".join(
                f'<a href="{esc(nb["href"])}" class="rounded-full border border-[#0D0F18]/15 bg-white px-4 py-2 text-xs font-semibold text-[#090A14] hover:border-[#4B39B8] hover:text-[#4B39B8]">{esc(nb["name"])} →</a>'
                for nb in loc["nearbyLocations"]
            )
            hub_main = (
                hub_tpl
                .replace("{{HERO_MOBILE}}", esc(loc["heroMobile"]))
                .replace("{{HERO_DESKTOP}}", esc(loc["heroDesktop"]))
                .replace("{{HERO_ALT}}", esc(loc["ogAlt"]))
                .replace("{{BREADCRUMB_ITEMS_HTML}}", render_breadcrumbs_li(loc["breadcrumbs"]))
                .replace("{{EYEBROW}}", esc(f"{loc['county']} · Verified Local Coverage"))
                .replace("{{H1_LINE1}}", "Cleaning Services")
                .replace("{{H1_LINE2}}", esc(f"in {loc['name']}, Alabama"))
                .replace("{{HERO_LEAD}}", esc(loc["metaDescription"]))
                .replace("{{COUNTY_LABEL}}", esc(loc["county"]))
                .replace("{{CITY_NAME}}", esc(loc["name"]))
                .replace("{{HUB_DEEP_DIVE_HTML}}", deep_dive_html)
                .replace("{{CLIMATE_HEADLINE}}", esc(loc["climateHeadline"]))
                .replace("{{CLIMATE_BODY}}", esc(loc["climateBody"]))
                .replace("{{HOUSING_MIX}}", esc(loc["housingMix"]))
                .replace("{{NEIGHBORHOODS_HTML}}", nh_html)
                .replace("{{CORRIDORS_HTML}}", cor_html)
                .replace("{{ZIPS_HTML}}", zips_html)
                .replace("{{CITY_SPOKE_CARDS_HTML}}", cards_html)
                .replace("{{NEARBY_LOCATIONS_HTML}}", near_html)
                .replace("{{GEO_LAT}}", str(loc["geo"]["lat"]))
                .replace("{{GEO_LNG}}", str(loc["geo"]["lng"]))
                .replace("{{GEO_LNG_ABS}}", str(abs(loc["geo"]["lng"])))
                .replace("{{FAQ_DETAILS_HTML}}", render_faq_details(loc["faqs"]))
            )
        else:
            hub_main = loc["mainContentHtml"]
            # Append cards for any newly added gap spokes on this city hub so every spoke has direct incoming hub links!
            if loc.get("extraSpokeLinks"):
                extra_cards = "".join(
                    f'<a href="{esc(el["href"])}" class="z-card-lift rounded-2xl border border-[#4B39B8]/25 bg-white p-5 text-left shadow-sm transition-all hover:border-[#4B39B8]">'
                    f'<p class="font-mono text-[10px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">Dedicated Local Service</p>'
                    f'<h3 class="mt-1 font-display text-lg font-semibold text-[#090A14]">{esc(el["label"])} →</h3>'
                    f'<p class="mt-1.5 text-xs leading-relaxed text-[#3B3F54]">{esc(el["summary"])}</p></a>'
                    for el in loc["extraSpokeLinks"]
                )
                hub_main += (
                    f'<section data-surface="light" class="border-t border-[#0D0F18]/10 bg-[#F8F7F4] py-12 text-[#0D0F18]">'
                    f'<div class="mx-auto max-w-7xl px-5 sm:px-6 lg:px-8">'
                    f'<h2 class="font-display text-2xl font-semibold text-[#090A14]">Additional Specialized Services in {esc(loc["name"])}, AL</h2>'
                    f'<div class="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">{extra_cards}</div></div></section>'
                )
            if loc.get("childCommunityLinks"):
                child_cards = "".join(
                    f'<a href="{esc(ch["href"])}" class="z-card-lift rounded-2xl border border-[#0D0F18]/12 bg-white p-5 text-left shadow-sm transition-all hover:border-[#4B39B8]">'
                    f'<p class="font-mono text-[10px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">{esc(ch.get("tag", "Neighborhood Hub"))}</p>'
                    f'<h3 class="mt-1 font-display text-lg font-semibold text-[#090A14]">{esc(ch["name"])} →</h3>'
                    f'<p class="mt-1.5 text-xs leading-relaxed text-[#3B3F54]">{esc(ch["summary"])}</p></a>'
                    for ch in loc["childCommunityLinks"]
                )
                hub_main += (
                    f'<section data-surface="light" class="border-t border-[#0D0F18]/10 bg-white py-12 text-[#0D0F18]">'
                    f'<div class="mx-auto max-w-7xl px-5 sm:px-6 lg:px-8">'
                    f'<p class="font-mono text-xs font-semibold tracking-[0.2em] text-[#4B39B8] uppercase">Hyper-Local Neighborhood &amp; Community Hubs</p>'
                    f'<h2 class="mt-2 font-display text-2xl font-semibold text-[#090A14]">Explore Dedicated Neighborhood Pages Near {esc(loc["name"])}, AL</h2>'
                    f'<div class="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">{child_cards}</div></div></section>'
                )

        write_page(
            url_path=loc["urlPath"],
            title=loc["seoTitle"],
            desc=loc["metaDescription"],
            robots=loc["robots"],
            main_html=hub_main,
            page_type="location_hub",
            sitemap_cat="locations",
            og_img=loc["ogImage"],
            og_alt=loc["ogAlt"],
            hero_desk=loc["heroDesktop"],
            hero_mob=loc["heroMobile"],
            geo_place=c_place,
            geo_lat=loc["geo"]["lat"],
            geo_lng=loc["geo"]["lng"],
            breadcrumbs=loc["breadcrumbs"],
            faqs=loc["faqs"],
            city_obj=loc,
        )

        # Build each city × service spoke
        all_city_spokes = list(loc["spokes"])
        if loc["slug"] == "mobile-al":
            sibling_links = [(s["name"], s["canonicalUrl"]) for s in services.values() if s["canonicalUrl"].startswith("/mobile-al/")] + [
                (services[sp["serviceSlug"]]["name"], sp["urlPath"]) for sp in all_city_spokes if sp["serviceSlug"] in services
            ]
        else:
            sibling_links = [
                (sp.get("serviceName") or services.get(sp["serviceSlug"], {}).get("name", sp["serviceSlug"]), sp["urlPath"])
                for sp in all_city_spokes
            ]

        for sp in all_city_spokes:
            parent_svc = services.get(sp["serviceSlug"])
            st_html = render_standards_component(standards_comp, parent_svc, city_name=loc["name"]) if parent_svc else ""

            if sp.get("isGeneratedGapSpoke"):
                sib_html = "".join(
                    f'<a href="{esc(shref)}" class="rounded-full border border-[#0D0F18]/15 bg-white px-4 py-2 text-xs font-semibold text-[#090A14] hover:border-[#4B39B8] hover:text-[#4B39B8]">{esc(sname)} in {esc(loc["name"])} →</a>'
                    for sname, shref in sibling_links if shref != sp["urlPath"]
                )
                paras_html = "".join(f"<p>{esc(p)}</p>" for p in sp["localParagraphs"])
                hl_items = sp.get("localHighlights") or []
                hl_html = (
                    '<div class="mt-7 rounded-2xl border border-[#4B39B8]/25 bg-white p-6">'
                    f'<p class="font-mono text-[11px] font-semibold tracking-[0.18em] text-[#4B39B8] uppercase">{esc(sp.get("localHighlightsLabel", "Local Property & Surface Priorities"))}</p>'
                    '<ul class="mt-3 space-y-2.5 text-sm leading-relaxed text-[#2D3142]">'
                    + "".join(f"<li>• {esc(x)}</li>" for x in hl_items)
                    + "</ul></div>"
                ) if hl_items else ""
                default_scoping = [
                    "Total square footage, bedroom/bathroom count, and floor types",
                    "Current condition, surface materials (marble, quartz, hardwood, LVP, tile), and requested add-ons",
                    "One-time reset vs. contract-free weekly, bi-weekly, or monthly schedule",
                    "Direct English & Español coordination with our local supervisors",
                ]
                scoping_bullets = "".join(f"<li>• {esc(b)}</li>" for b in (sp.get("scopingFactors") or default_scoping))
                guide_map = {
                    "house-cleaning": ("/guides/house-cleaning-cost-guide-alabama/", "Read: Alabama Cleaning Estimate Factors Guide →"),
                    "deep-cleaning": ("/guides/deep-cleaning-vs-regular-cleaning/", "Read: Deep Cleaning vs. Regular Cleaning Guide →"),
                    "move-out-cleaning": ("/guides/ultimate-move-out-cleaning-checklist/", "Read: Move-Out Cleaning Checklist →"),
                    "vacation-rental-cleaning": ("/guides/airbnb-turnover-cleaning-checklist/", "Read: Airbnb & Vacation Rental Turnover Checklist →"),
                    "pressure-washing": ("/guides/soft-washing-vs-pressure-washing-guide/", "Read: Soft Washing vs. Pressure Washing Guide →"),
                }
                gpair = guide_map.get(sp["serviceSlug"])
                guide_html = f'<p><a href="{esc(gpair[0])}" class="text-[#BAE6FD] underline hover:text-white">{esc(gpair[1])}</a></p>' if gpair else ""
                sp_main = (
                    spoke_tpl
                    .replace("{{HERO_MOBILE}}", esc(sp["heroMobile"]))
                    .replace("{{HERO_DESKTOP}}", esc(sp["heroDesktop"]))
                    .replace("{{HERO_ALT}}", esc(sp["ogAlt"]))
                    .replace("{{BREADCRUMB_ITEMS_HTML}}", render_breadcrumbs_li(sp["breadcrumbs"]))
                    .replace("{{EYEBROW}}", esc(sp["eyebrow"]))
                    .replace("{{H1_LINE1}}", esc(sp["h1Line1"]))
                    .replace("{{H1_LINE2}}", esc(sp["h1Line2"]))
                    .replace("{{HERO_LEAD}}", esc(sp["heroLead"]))
                    .replace("{{CITY_NAME}}", esc(loc["name"]))
                    .replace("{{LOCAL_HEADING}}", esc(sp["localHeading"]))
                    .replace("{{LOCAL_PARAGRAPHS_HTML}}", paras_html)
                    .replace("{{LOCAL_HIGHLIGHTS_HTML}}", hl_html)
                    .replace("{{LOCAL_NEIGHBORHOODS_NOTE}}", esc(sp["localNeighborhoodsNote"]))
                    .replace("{{SCOPING_HEADING}}", esc(sp.get("scopingHeading", "Personalized Scoping — Zero Locked Contracts")))
                    .replace("{{SCOPING_BULLETS_HTML}}", scoping_bullets)
                    .replace("{{PARENT_SERVICE_URL}}", esc(parent_svc["canonicalUrl"] if parent_svc else "/services/"))
                    .replace("{{SERVICE_NAME}}", esc(sp["serviceName"]))
                    .replace("{{CITY_HUB_URL}}", esc(loc["urlPath"]))
                    .replace("{{COUNTY_URL}}", esc(f"/counties/{loc['countySlug']}/"))
                    .replace("{{COUNTY_NAME}}", esc(loc["county"]))
                    .replace("{{RELATED_GUIDE_LINK_HTML}}", guide_html)
                    .replace("{{SIBLING_SERVICES_HTML}}", sib_html)
                    .replace("{{FAQ_DETAILS_HTML}}", render_faq_details(sp["faqs"]))
                )
            else:
                sp_main = sp["mainContentHtml"]
                # Also link any new sibling gap spokes on existing city-service pages
                if loc.get("extraSpokeLinks"):
                    sib_bar = "".join(
                        f'<a href="{esc(el["href"])}" class="rounded-full border border-[#4B39B8]/30 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#090A14] hover:border-[#4B39B8]">{esc(el["label"])} →</a>'
                        for el in loc["extraSpokeLinks"]
                    )
                    sp_main += f'<div class="bg-[#F6F4EF] px-5 py-6 text-center"><div class="mx-auto flex max-w-5xl flex-wrap items-center justify-center gap-2.5">{sib_bar}</div></div>'

            write_page(
                url_path=sp["urlPath"],
                title=sp["seoTitle"],
                desc=sp["metaDescription"],
                robots=loc["robots"],
                main_html=sp_main,
                page_type="service_location",
                sitemap_cat="service-locations",
                og_img=sp["ogImage"],
                og_alt=sp["ogAlt"],
                hero_desk=sp["heroDesktop"],
                hero_mob=sp["heroMobile"],
                geo_place=c_place,
                geo_lat=sp["geo"]["lat"],
                geo_lng=sp["geo"]["lng"],
                breadcrumbs=sp["breadcrumbs"],
                faqs=sp["faqs"],
                service_obj=parent_svc,
                city_obj=loc,
                standards_html=st_html,
            )

    # 4. Build Guides (from /content/resources/*.json)
    for g in sorted(guides, key=lambda x: x["slug"]):
        write_page(
            url_path=g["urlPath"],
            title=g["title"],
            desc=g["metaDescription"],
            robots="index, follow",
            main_html=g["mainContentHtml"],
            page_type="guide",
            sitemap_cat="resources",
            og_img=g["ogImage"],
            og_alt=g["ogAlt"],
            hero_desk=g["heroDesktop"],
            hero_mob=g["heroMobile"],
            breadcrumbs=g["breadcrumbs"],
            faqs=g["faqs"],
        )

    # 4b. Build Verified ZIP Code Directory (/zip/) & Individual ZCTA Pages (/zip/36xxx/)
    if zips_list:
        mob_cards = []
        bal_cards = []
        for z in sorted(zips_list, key=lambda x: x["zip"]):
            card = (
                f'<a href="{esc(z["urlPath"])}" class="z-card-lift flex flex-col justify-between rounded-2xl border border-[#0D0F18]/12 bg-white p-5 shadow-sm transition-all hover:border-[#4B39B8]">'
                f'<div><div class="flex items-center justify-between gap-2">'
                f'<span class="rounded-full bg-[#4B39B8]/10 px-3 py-1 font-mono text-xs font-bold text-[#4B39B8]">ZIP {esc(z["zip"])}</span>'
                f'<span class="font-mono text-[11px] text-[#4C5166]">{esc(z["landSqmi"])} sq mi</span></div>'
                f'<h3 class="mt-3 font-display text-lg font-semibold text-[#090A14]">{esc(z["areaLabel"])}</h3>'
                f'<p class="mt-1.5 text-xs leading-relaxed text-[#3B3F54]">{esc(z["cardSummary"])}</p></div>'
                f'<span class="mt-3 font-mono text-[11px] font-semibold text-[#4B39B8]">Explore ZIP {esc(z["zip"])} Coverage →</span></a>'
            )
            if z["countySlug"] == "mobile-county-al":
                mob_cards.append(card)
            else:
                bal_cards.append(card)

        zip_hub_main = (
            zip_hub_tpl
            .replace("{{MOBILE_ZIP_CARDS_HTML}}", "".join(mob_cards))
            .replace("{{BALDWIN_ZIP_CARDS_HTML}}", "".join(bal_cards))
        )
        write_page(
            url_path="/zip/",
            title="Verified Cleaning Service ZIP Codes in Mobile & Baldwin County, AL | Zoiris",
            desc="Browse all 40 verified Mobile County and Baldwin County Alabama ZIP codes served by Zoiris Cleaning Services. Residential, deep, move-out & commercial cleaning.",
            robots="index, follow",
            main_html=zip_hub_main,
            page_type="zip_hub",
            sitemap_cat="zips",
            og_img="/images/hero-luxury-interior.webp",
            og_alt="Mobile and Baldwin County verified Alabama ZIP codes directory",
            hero_desk="/images/hero-luxury-interior.webp",
            hero_mob="/images/hero-luxury-interior-mobile.webp",
            breadcrumbs=[
                {"name": "Home", "url": "/"},
                {"name": "Locations", "url": "/locations/"},
                {"name": "ZIP Codes", "url": "/zip/"},
            ],
        )

        for z in sorted(zips_list, key=lambda x: x["zip"]):
            places_html = "".join(f"<li>✓ {esc(pl)}</li>" for pl in z["placesAndRoads"])
            hub_links_html = "".join(
                f'<a href="{esc(hl["href"])}" class="rounded-full border border-[#4B39B8]/25 bg-[#F8F7F4] px-3.5 py-1.5 text-xs font-semibold text-[#090A14] hover:border-[#4B39B8] hover:text-[#4B39B8]">{esc(hl["name"])} →</a>'
                for hl in z["hubLinks"]
            )
            svc_cards_html = "".join(
                f'<a href="{esc(sc["href"])}" class="z-card-lift rounded-2xl border border-[#0D0F18]/12 bg-white p-6 shadow-sm transition-all hover:border-[#4B39B8]">'
                f'<p class="font-mono text-[10px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">ZIP {esc(z["zip"])} · {esc(z["county"])}</p>'
                f'<h3 class="mt-2 font-display text-lg font-semibold text-[#090A14]">{esc(sc["name"])}</h3>'
                f'<p class="mt-1.5 text-xs leading-relaxed text-[#3B3F54]">{esc(sc["summary"])}</p>'
                f'<span class="mt-3 inline-block font-mono text-[11px] font-semibold text-[#4B39B8]">View Service →</span></a>'
                for sc in z["serviceCards"]
            )
            paras_html = "".join(f"<p>{esc(p)}</p>" for p in z["localParagraphs"])
            z_main = (
                zip_page_tpl
                .replace("{{HERO_MOBILE}}", esc(z["heroMobile"]))
                .replace("{{HERO_DESKTOP}}", esc(z["heroDesktop"]))
                .replace("{{HERO_ALT}}", esc(z["ogAlt"]))
                .replace("{{BREADCRUMB_ITEMS_HTML}}", render_breadcrumbs_li(z["breadcrumbs"]))
                .replace("{{COUNTY_NAME}}", esc(z["county"]))
                .replace("{{COUNTY_URL}}", esc(f"/counties/{z['countySlug']}/"))
                .replace("{{ZIP_CODE}}", esc(z["zip"]))
                .replace("{{ZIP_AREA_LABEL}}", esc(z["areaLabel"]))
                .replace("{{HERO_LEAD}}", esc(z["heroLead"]))
                .replace("{{LAND_SQMI}}", esc(z["landSqmi"]))
                .replace("{{LOCAL_HEADING}}", esc(z["localHeading"]))
                .replace("{{LOCAL_PARAGRAPHS_HTML}}", paras_html)
                .replace("{{PLACES_LIST_HTML}}", places_html)
                .replace("{{HOUSING_HEADING}}", esc(z["housingHeading"]))
                .replace("{{HOUSING_BODY}}", esc(z["housingBody"]))
                .replace("{{HUB_LINKS_HTML}}", hub_links_html)
                .replace("{{SERVICE_CARDS_HTML}}", svc_cards_html)
                .replace("{{GEO_LAT}}", str(z["geo"]["lat"]))
                .replace("{{GEO_LNG}}", str(z["geo"]["lng"]))
                .replace("{{GEO_LNG_ABS}}", str(abs(z["geo"]["lng"])))
                .replace("{{FAQ_DETAILS_HTML}}", render_faq_details(z["faqs"]))
            )
            z_city_proxy = {
                "slug": z.get("primaryHubSlug", ""),
                "name": f"{z['areaLabel']} (ZIP {z['zip']})",
                "county": z["county"],
                "geo": z["geo"],
                "verifiedOperationalCoverage": True,
            }
            write_page(
                url_path=z["urlPath"],
                title=z["seoTitle"],
                desc=z["metaDescription"],
                robots=z.get("robots", "index, follow"),
                main_html=z_main,
                page_type="zip_page",
                sitemap_cat="zips",
                og_img=z["ogImage"],
                og_alt=z["ogAlt"],
                hero_desk=z["heroDesktop"],
                hero_mob=z["heroMobile"],
                geo_place=f"{z['areaLabel']} {z['zip']}, Alabama",
                geo_lat=z["geo"]["lat"],
                geo_lng=z["geo"]["lng"],
                breadcrumbs=z["breadcrumbs"],
                faqs=z["faqs"],
                city_obj=z_city_proxy,
            )

    # 5. Build Clean 404.html (NO canonical tag, single title, strict noindex, nofollow!)
    hdr_plain = header_comp.replace("{{LANG_TOGGLE_HTML}}", "")
    html_404 = tpl_404.replace("{{HEADER_HTML}}", hdr_plain).replace("{{FOOTER_HTML}}", footer_comp)
    writer.write(os.path.join(dist_dir, "404.html"), html_404, meta={"kind": "404"})

    # 6. Build Curated 1-Hop Equity Recovery Redirects (Static Fallbacks + Edge _redirects + Worker map)
    live_url_set = {p["url_path"] for p in built_pages}
    edge_redirect_lines = [
        "# Zoiris Cleaning Services LLC - Verified 1-Hop HTTP 301 Redirects (Cloudflare Pages / Netlify Ready)",
    ]
    worker_redirects = {}
    written_redirects = 0
    for r in redirects:
        src = r["source"].strip()
        dst = r["destination"].strip()
        if src in live_url_set or dst not in live_url_set or src in worker_redirects:
            continue
        out_f = url_path_to_dist_file(dist_dir, src)
        dst_abs = domain + dst
        rdoc = (
            tpl_redirect
            .replace("{{DEST_URL}}", esc(dst))
            .replace("{{DEST_ABS_URL}}", esc(dst_abs))
            .replace("{{DEST_URL_JSON}}", json.dumps(dst))
        )
        writer.write(out_f, rdoc, meta={"kind": "redirect", "url": src, "destination": dst})
        worker_redirects[src] = dst
        edge_redirect_lines.append(f"{src} {dst} 301")
        if src.endswith("/") and len(src) > 1:
            edge_redirect_lines.append(f"{src.rstrip('/')} {dst} 301")
        written_redirects += 1

    writer.write(os.path.join(dist_dir, "_redirects"), "\n".join(edge_redirect_lines) + "\n", meta={"kind": "edge_config"})
    os.makedirs(BUILD_CACHE, exist_ok=True)
    with open(os.path.join(BUILD_CACHE, "worker_redirects.json"), "w", encoding="utf-8") as f:
        json.dump(worker_redirects, f, indent=0, sort_keys=True)

    # 7. Write Edge Security, Cache & X-Robots-Tag _headers file
    headers_txt = (
        "/assets/*\n"
        "  Cache-Control: public, max-age=31536000, immutable\n"
        "/images/*\n"
        "  Cache-Control: public, max-age=31536000, immutable\n"
        "/404.html\n"
        "  X-Robots-Tag: noindex\n"
    )
    writer.write(os.path.join(dist_dir, "_headers"), headers_txt, meta={"kind": "edge_config"})

    # 8. Build Categorized XML Sitemaps + Clean robots.txt + llms.txt + Private SERP Command Center
    sitemap_summary = generate_all_sitemaps(dist_dir, built_pages)
    for sp in sitemap_summary["files"]:
        writer.claim(sp, meta={"kind": "sitemap"})
    published_locations = [l for l in locations if coverage_status.get(l["slug"]) == "VERIFIED_ACTIVE"]
    build_llms_files(dist_dir, business, services, published_locations)
    for fn in ("llms.txt", "llms-full.txt"):
        writer.claim(os.path.join(dist_dir, fn), meta={"kind": "root_file"})
    dashboard_path = generate_serp_command_center(PRIVATE_DIST_DIR)

    stats = writer.finish({"seconds": round(time.perf_counter() - t_start, 3), "pages": len(built_pages)})
    summary = {
        "total_content_pages_built": len(built_pages),
        "indexable_canonical_pages": sitemap_summary["total_indexable_urls"],
        "noindex_content_pages": sum(1 for p in built_pages if not p["indexable"]),
        "curated_1hop_redirects": written_redirects,
        "unpublished_by_coverage_gate": unpublished,
        "noindex_by_quality_gate": len(gated_noindex),
        "sitemaps": sitemap_summary["children"],
        "incremental_stats": stats,
        "serp_command_center": dashboard_path,
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    build_site(force="--force" in sys.argv)
