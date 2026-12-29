"""
Scale benchmark for the Zoiris static platform (synthetic candidates - NEVER published).

Measures, on this machine, with real templates/components:
  1. Opportunity-graph sized workload: render N >= 100,000 full HTML documents in parallel worker processes
     (render + sha256 content hash per document, i.e. the incremental-build hot path).
  2. Disk write throughput for a 10,000-document sample (written to the OS temp dir, outside the repo).
  3. Incremental no-change pass over N fingerprints (manifest comparison only).
  4. Sitemap segmentation for N URLs (50,000-URL / 50 MB limits).
  5. Quality-gate corpus statistics (sampled shingles + boilerplate-pruned inverted index) over N documents.

Results are written to .cache/benchmarks/scale_benchmark.json and reported verbatim in PERFORMANCE_REPORT.md.
"""
import gzip
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import cpu_count

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "seo"))
sys.path.insert(0, os.path.join(REPO, "scripts", "quality"))

N = int(os.environ.get("ZOIRIS_BENCH_N", "100000"))
WRITE_SAMPLE = 10_000
_TPL = {}


def _init(tpl):
    _TPL.update(tpl)


def _render_batch(batch):
    out = []
    base = _TPL["base"]
    for spec in batch:
        main = (f'<section id="top"><h1><span class="block">{spec["service"]}</span> <span class="block">in {spec["place"]}, {spec["state"]}</span></h1>'
                f'<p>Synthetic benchmark document for {spec["service"].lower()} in {spec["place"]} ({spec["county"]}), population {spec["pop"]}. '
                f'Not published. Opportunity {spec["id"]}.</p></section>' + _TPL["standards"])
        doc = (base.replace("{{TITLE}}", f'{spec["service"]} in {spec["place"]}, {spec["state"]} | Zoiris')
               .replace("{{META_DESCRIPTION}}", f'{spec["service"]} in {spec["place"]}, {spec["state"]}. Benchmark.')
               .replace("{{ROBOTS}}", "noindex, nofollow")
               .replace("{{CANONICAL_TAG}}", f'<link rel="canonical" href="https://example.invalid{spec["url"]}"/>')
               .replace("{{HEADER_HTML}}", _TPL["header"]).replace("{{FOOTER_HTML}}", _TPL["footer"])
               .replace("{{QUOTE_SECTION_HTML}}", _TPL["quote"]).replace("{{MOBILE_CTA_BAR_HTML}}", _TPL["bar"])
               .replace("{{MAIN_HTML}}", main).replace("{{SERVICE_STANDARDS_HTML}}", ""))
        b = doc.encode("utf-8")
        out.append((spec["url"], hashlib.sha256(b).hexdigest(), len(b)))
    return out


def load_specs(n):
    rows = []
    path = os.path.join(REPO, ".cache", "opportunities", "opportunities.csv.gz")
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["service_id"]:
                rows.append({"id": r["opportunity_id"], "place": r["geo_name"], "state": r["state_usps"], "county": r["county_geo_id"],
                             "pop": r["population_2024"] or "n/a", "service": r["service_id"].replace("-", " ").title(),
                             "url": f'/bench/{r["state_usps"].lower()}/{r["opportunity_id"].lower()}/'})
    while len(rows) < n:  # only if the graph is smaller than n
        rows.extend(dict(r, id=r["id"] + "x", url=r["url"] + "x/") for r in rows[: n - len(rows)])
    return rows[:n]


def main():
    res = {"n_documents": N, "cpu_count": cpu_count(), "python": sys.version.split()[0]}
    rd = lambda p: open(os.path.join(REPO, p), encoding="utf-8").read()
    tpl = {"base": rd("src/templates/base.html"), "header": rd("src/components/header.html").replace("{{LANG_TOGGLE_HTML}}", ""),
           "footer": rd("src/components/footer.html"), "quote": rd("src/components/quote_section.html"),
           "bar": rd("src/components/mobile_cta_bar.html"), "standards": rd("src/components/service_standards_block.html")}

    tracemalloc.start()
    t = time.perf_counter()
    specs = load_specs(N)
    res["load_specs_seconds"] = round(time.perf_counter() - t, 2)

    workers = max(1, cpu_count() - 1)
    batches = [specs[i:i + 2000] for i in range(0, len(specs), 2000)]
    t = time.perf_counter()
    rendered = []
    with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(tpl,)) as ex:
        for part in ex.map(_render_batch, batches):
            rendered.extend(part)
    el = time.perf_counter() - t
    res["parallel_render_hash"] = {"workers": workers, "seconds": round(el, 2), "docs_per_second": round(len(rendered) / el),
                                   "avg_html_bytes": round(sum(r[2] for r in rendered) / len(rendered)),
                                   "total_html_mb": round(sum(r[2] for r in rendered) / 1e6, 1)}

    _init(tpl)
    tmp = tempfile.mkdtemp(prefix="zoiris_bench_")
    try:
        t = time.perf_counter()
        for spec in specs[:WRITE_SAMPLE]:
            p = os.path.join(tmp, spec["url"].strip("/").replace("/", os.sep), "index.html")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            base = _render_batch([spec])
            with open(p, "w", encoding="utf-8") as f:
                f.write("x" * base[0][2])
        el = time.perf_counter() - t
        res["disk_write_sample"] = {"docs": WRITE_SAMPLE, "seconds": round(el, 2), "docs_per_second": round(WRITE_SAMPLE / el),
                                    "projected_full_write_seconds": round(el * N / WRITE_SAMPLE, 1), "location": "OS temp dir"}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    manifest = {u: {"fingerprint": h, "size": s} for u, h, s in rendered}
    t = time.perf_counter()
    unchanged = sum(1 for u, h, s in rendered if manifest[u]["fingerprint"] == h)
    res["incremental_nochange_pass"] = {"seconds": round(time.perf_counter() - t, 3), "unchanged": unchanged, "rerendered": N - unchanged}

    from generate_sitemaps import chunk_entries
    t = time.perf_counter()
    chunks = chunk_entries([("https://www.zoiriscleaningservices.com" + u, "2026-12-29") for u, _, _ in rendered])
    res["sitemap_segmentation"] = {"seconds": round(time.perf_counter() - t, 2), "files": len(chunks),
                                   "max_urls_in_file": max(len(c) for c in chunks),
                                   "max_bytes_in_file": max(sum(len(e[2].encode()) for e in c) for c in chunks)}

    import score_pages as sp
    sp.SAMPLE_MOD = 16
    t = time.perf_counter()
    from collections import Counter, defaultdict
    df = Counter()
    sh = {}
    for spec in specs:
        text = (f'{spec["service"]} in {spec["place"]} {spec["state"]} synthetic benchmark document for {spec["service"].lower()} in '
                f'{spec["place"]} {spec["county"]} population {spec["pop"]} not published opportunity {spec["id"]} ') + sp.main_text(tpl["standards"])
        s, _ = sp.shingles(text)
        sh[spec["id"]] = s
        df.update(s)
    boiler = {h for h, c in df.items() if c > N * 0.5}
    inv = defaultdict(int)
    for s in sh.values():
        for h in s:
            if h not in boiler:
                inv[h] += 1
    res["quality_corpus_stats"] = {"seconds": round(time.perf_counter() - t, 2), "sample_mod": 16, "distinct_sampled_shingles": len(df),
                                   "boilerplate_shingles_pruned": len(boiler), "inverted_index_terms": len(inv)}
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    res["parent_process_peak_python_heap_mb"] = round(peak / 1e6, 1)
    os.makedirs(os.path.join(REPO, ".cache", "benchmarks"), exist_ok=True)
    with open(os.path.join(REPO, ".cache", "benchmarks", "scale_benchmark.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
