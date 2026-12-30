"""QA: every CSS class used by Zoiris templates/components/generator must exist in the shipped stylesheets.

The base stylesheet is a purged Tailwind build from the legacy site, so new markup can silently reference classes that
do not exist (this caused the broken mobile CTA bar found in production on 2026-12-29). Fails on any missing class.
"""
import glob
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CSS = "".join(open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(REPO, "public", "assets", "css", "*.css")))
ALLOW = {
    "z-faq-details", "z-faq-chevron", "compare", "compare-beam", "compare-seam",
    "has-mobile-cta-bar", "__variable_430022", "__variable_8ab06a", "__variable_57cfca",
    "lucide", "group", "peer",
}  # styled via descendant selectors or semantic/JS hooks


def esc(c):
    return re.sub(r"([:/\[\]().#%,!&'=*+>~@])", r"\\\1", c)


def main():
    files = (
        glob.glob(os.path.join(REPO, "src", "components", "*.html"))
        + glob.glob(os.path.join(REPO, "src", "templates", "*.html"))
        + [os.path.join(REPO, "scripts", "build", "build_site.py")]
    )
    dist_dir = os.path.join(REPO, "dist")
    if os.path.isdir(dist_dir):
        files += glob.glob(os.path.join(dist_dir, "**", "*.html"), recursive=True)
    missing = {}
    checked = {}
    for f in files:
        raw = open(f, encoding="utf-8").read()
        if 'http-equiv="refresh"' in raw.lower():
            continue
        for attr in re.findall(r'class="([^"{}]+)"', raw):
            for c in attr.split():
                if c in ALLOW or c.startswith("lucide-") or c.startswith("z-"):
                    continue
                ok = checked.get(c)
                if ok is None:
                    ok = ("." + esc(c)) in CSS
                    checked[c] = ok
                if not ok:
                    missing.setdefault(c, set()).add(os.path.relpath(f, REPO))
    for c, fs in sorted(missing.items()):
        print(f"MISSING CSS CLASS: {c} <- {', '.join(sorted(fs)[:5])}")
    print(f"CSS class coverage: {'PASS' if not missing else 'FAIL'} ({len(missing)} missing)")
    return not missing


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
