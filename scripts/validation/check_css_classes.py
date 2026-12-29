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
ALLOW = {"z-faq-details", "z-faq-chevron"}  # styled via descendant selectors in zoiris-enhancements.css


def esc(c):
    return re.sub(r"([:/\[\]().#%,!&'=*+>~@])", r"\\\1", c)


def main():
    files = glob.glob(os.path.join(REPO, "src", "components", "*.html")) + glob.glob(os.path.join(REPO, "src", "templates", "*.html")) \
        + [os.path.join(REPO, "scripts", "build", "build_site.py")]
    missing = {}
    for f in files:
        for attr in re.findall(r'class="([^"{}]+)"', open(f, encoding="utf-8").read()):
            for c in attr.split():
                if c not in ALLOW and "." + esc(c) not in CSS:
                    missing.setdefault(c, set()).add(os.path.basename(f))
    for c, fs in sorted(missing.items()):
        print(f"MISSING CSS CLASS: {c} <- {', '.join(sorted(fs))}")
    print(f"CSS class coverage: {'PASS' if not missing else 'FAIL'} ({len(missing)} missing)")
    return not missing


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
