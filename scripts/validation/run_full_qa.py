"""
Full deployment QA orchestrator. Every step must pass or deployment is blocked.

  1. XML sitemap validation (structure, bijection with indexable pages, canonical consistency, orphans)
  2. SEO QA gate: 25 core checks + 8 extended checks (quality gate, geography, eligibility, cannibalization, DOM, perf, GA4, PII)
  3. Sitemap segmentation unit test (120,000 synthetic URLs -> files within 50,000 URLs / 50 MB)
  4. Worker unit tests (routing, canonical host, trailing slash, 301/404, cache, Access JWT auth)        [node]
  5. R2 publisher tests (SigV4 known-answer vector, delta upload, rollback)
  6. Staging publish to a local R2-compatible bucket + Worker integration over the REAL build          [node]
  7. Incremental build dependency tests (optional: --with-incremental; mutates and restores data files)

Writes .cache/qa/full_qa_report.json and appends a run summary to seo/audit/TECHNICAL_VALIDATION.md.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PY = sys.executable


def run(name, cmd, env=None):
    t = time.perf_counter()
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, env={**os.environ, **(env or {})})
    tail = (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
    return {"step": name, "ok": p.returncode == 0, "seconds": round(time.perf_counter() - t, 2), "summary": tail[0][:300],
            "output_tail": "\n".join((p.stdout + p.stderr).strip().splitlines()[-40:])}


def sitemap_chunk_test():
    sys.path.insert(0, os.path.join(REPO, "scripts", "seo"))
    from generate_sitemaps import chunk_entries, MAX_URLS_PER_SITEMAP, MAX_BYTES_PER_SITEMAP, _HEAD, _TAIL
    entries = [(f"https://www.zoiriscleaningservices.com/test/{i}/", "2026-12-29") for i in range(120_000)]
    chunks = chunk_entries(entries)
    overhead = len(_HEAD.encode()) + len(_TAIL.encode())
    sizes = [overhead + sum(len(e[2].encode()) for e in c) for c in chunks]
    ok = len(chunks) == 3 and max(len(c) for c in chunks) <= MAX_URLS_PER_SITEMAP and max(sizes) <= MAX_BYTES_PER_SITEMAP and sum(len(c) for c in chunks) == 120_000
    small = chunk_entries(entries[:1000], max_urls=50_000, max_bytes=20_000)
    ok2 = all(overhead + sum(len(e[2].encode()) for e in c) <= 20_000 for c in small) and len(small) > 1 and sum(len(c) for c in small) == 1000
    return {"step": "Sitemap segmentation (120k URLs; byte-limit split)", "ok": ok and ok2, "seconds": 0, "output_tail": "",
            "summary": f"{len(chunks)} files, max {max(len(c) for c in chunks)} URLs, max {max(sizes)} bytes; byte-limit split -> {len(small)} files"}


def main():
    steps = []
    steps.append(run("XML sitemap validation", [PY, "scripts/validation/validate_sitemaps.py"]))
    steps.append(run("SEO QA gate (25 core + extended checks)", [PY, "scripts/validation/seo_qa_gate.py"]))
    steps.append(run("CSS class coverage (templates vs shipped CSS)", [PY, "scripts/validation/check_css_classes.py"]))
    steps.append(sitemap_chunk_test())
    steps.append(run("Worker unit tests", ["node", "workers/site-router/test/router.test.mjs"]))
    steps.append(run("R2 publisher tests (SigV4, delta, rollback)", [PY, "scripts/validation/test_r2_publisher.py"]))
    staging = tempfile.mkdtemp(prefix="zoiris_r2_staging_")
    try:
        pub = run("Staging publish (local R2-compatible bucket)", [PY, "scripts/deploy/r2_publish.py", "--target", "local", "--bucket-dir", staging])
        steps.append(pub)
        if pub["ok"]:
            steps.append(run("Worker + R2 integration over real build", ["node", "workers/site-router/test/integration.test.mjs"], env={"R2_STAGING_DIR": staging}))
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    if "--with-incremental" in sys.argv:
        steps.append(run("Incremental build dependency tests", [PY, "scripts/validation/test_incremental_build.py"]))

    ok = all(s["ok"] for s in steps)
    os.makedirs(os.path.join(REPO, ".cache", "qa"), exist_ok=True)
    report = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "ok": ok, "steps": steps}
    with open(os.path.join(REPO, ".cache", "qa", "full_qa_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    md = ["", "## Full Deployment QA Run", f"**Run:** `{report['generated_at']}` — **Verdict:** **{'ALL STEPS PASSED' if ok else 'BLOCKED'}**", "",
          "| Step | Result | Seconds | Summary |", "| :--- | :---: | ---: | :--- |"]
    md += [f"| {s['step']} | **{'PASS' if s['ok'] else 'FAIL'}** | {s['seconds']} | {s['summary'].replace('|', '/')} |" for s in steps]
    with open(os.path.join(REPO, "seo", "audit", "TECHNICAL_VALIDATION.md"), "a", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    for s in steps:
        print(f"[{'PASS' if s['ok'] else 'FAIL'}] {s['step']} ({s['seconds']}s) :: {s['summary']}")
        if not s["ok"]:
            print(s["output_tail"])
    print("\nFULL QA:", "PASSED" if ok else "BLOCKED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
