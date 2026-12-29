"""One-off data migration: remove legacy embedded #quote sections from harvested mainContentHtml.

The harvested legacy HTML still contained its own <section id="quote"> (the original split regex used
'\\b' after a double quote, which never matches). Rendering then produced TWO quote sections / LeadConnector
embeds and duplicate id="quote" attributes on 143 pages. The shared quote_section.html component is the
single source of truth.
"""
import glob
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OPEN_RE = re.compile(r'(<div data-surface="dark">\s*)?<section id="quote"[\s>]')


def strip_quote(html):
    removed = 0
    while True:
        m = OPEN_RE.search(html)
        if not m:
            return html, removed
        start = m.start()
        sec_start = html.index("<section", start)
        depth, i = 0, sec_start
        tag = re.compile(r"<(/?)section\b[^>]*>")
        end = None
        for t in tag.finditer(html, sec_start):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                end = t.end()
                break
        if end is None:
            raise ValueError("unbalanced quote section")
        if m.group(1):  # wrapper <div data-surface="dark"> -> drop its closing </div>
            tail = re.match(r"\s*</div>", html[end:])
            if tail:
                end += tail.end()
        html = html[:start] + html[end:]
        removed += 1


def migrate_obj(obj):
    n = 0
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "mainContentHtml" and isinstance(v, str):
                obj[k], r = strip_quote(v)
                n += r
            else:
                n += migrate_obj(v)
    elif isinstance(obj, list):
        for v in obj:
            n += migrate_obj(v)
    return n


def main():
    files = [os.path.join(REPO, "data", "pages.json")] + glob.glob(os.path.join(REPO, "data", "services", "*.json")) \
        + glob.glob(os.path.join(REPO, "data", "locations", "*.json")) + glob.glob(os.path.join(REPO, "content", "resources", "*.json"))
    total = 0
    for f in files:
        obj = json.load(open(f, encoding="utf-8"))
        n = migrate_obj(obj)
        if n:
            with open(f, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, indent=2, ensure_ascii=False)
        total += n
    print(f"Removed {total} legacy embedded quote sections across {len(files)} data files")


if __name__ == "__main__":
    main()
