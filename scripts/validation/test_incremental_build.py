"""
Incremental build + dependency tracking regression test.

Verifies (against the real build engine and real data, restoring every file afterwards):
  1. A no-change rebuild renders 0 pages and writes 0 files.
  2. Editing ONE city-service page's data re-renders exactly that page.
  3. Editing ONE service's shared process/exclusion data re-renders that service's master page + its city-service pages only.
  4. Editing a shared component (footer) re-renders every page.
  5. A page removed from data is deleted from dist (stale cleanup).
"""
import contextlib
import io
import json
import os
import shutil
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "build"))
import build_site  # noqa: E402

results = []


def check(name, cond, detail=""):
    results.append((name, "PASS" if cond else "FAIL", detail))


def quiet_build():
    with contextlib.redirect_stdout(io.StringIO()):
        return build_site.build_site()


@contextlib.contextmanager
def patched(path, mutate):
    original = open(path, "rb").read()
    try:
        mutate(path)
        yield
    finally:
        with open(path, "wb") as f:
            f.write(original)


def edit_json(path, fn):
    obj = json.load(open(path, encoding="utf-8"))
    fn(obj)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def main():
    base = quiet_build()
    s = quiet_build()["incremental_stats"]
    check("no-change rebuild renders 0 pages", s["rendered"] == 0, str(s))
    check("no-change rebuild writes 0 files", s["written"] == 0, str(s))

    daphne = os.path.join(REPO, "data", "locations", "daphne-al.json")
    with patched(daphne, lambda p: edit_json(p, lambda o: o["spokes"][0].__setitem__("metaDescription", o["spokes"][0]["metaDescription"] + " "))):
        s = quiet_build()["incremental_stats"]
        check("single city-service edit re-renders exactly 1 page", s["rendered"] == 1, str(s))
    quiet_build()

    svc = os.path.join(REPO, "data", "services", "deep-cleaning.json")
    cov = build_site.load_coverage_status()
    expected = 1
    for fn in os.listdir(os.path.join(REPO, "data", "locations")):
        loc = json.load(open(os.path.join(REPO, "data", "locations", fn), encoding="utf-8"))
        if cov.get(loc["slug"]) == "VERIFIED_ACTIVE":
            expected += sum(1 for sp in loc["spokes"] if sp["serviceSlug"] == "deep-cleaning")
    with patched(svc, lambda p: edit_json(p, lambda o: o["exclusionsAndLimitations"].append("Regression-test exclusion"))):
        s = quiet_build()["incremental_stats"]
        check(f"service process edit re-renders only dependent pages ({expected})", s["rendered"] == expected, str(s))
    quiet_build()

    footer = os.path.join(REPO, "src", "components", "footer.html")
    with patched(footer, lambda p: open(p, "a", encoding="utf-8").write("\n<!-- regression -->\n")):
        s = quiet_build()["incremental_stats"]
        check("shared component edit re-renders all pages", s["rendered"] == base["total_content_pages_built"], str(s))
    quiet_build()

    target = os.path.join(build_site.DIST_DIR, "fairhope-al", "commercial-cleaning", "index.html")
    fair = os.path.join(REPO, "data", "locations", "fairhope-al.json")
    with patched(fair, lambda p: edit_json(p, lambda o: o.__setitem__("spokes", [x for x in o["spokes"] if x["serviceSlug"] != "commercial-cleaning"]))):
        s = quiet_build()["incremental_stats"]
        check("removed page is deleted from dist (stale cleanup)", not os.path.exists(target) and s["deleted_stale"] >= 1, str(s))
    final = quiet_build()["incremental_stats"]
    check("restored page is rebuilt after data restore", os.path.exists(target), str(final))

    for r in results:
        print(f"[{r[1]}] {r[0]} :: {r[2]}")
    failed = [r for r in results if r[1] == "FAIL"]
    print(f"\nIncremental build tests: {len(results) - len(failed)}/{len(results)} passed")
    return not failed


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
