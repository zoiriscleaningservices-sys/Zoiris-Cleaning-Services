"""
Migration 005: Unified Seamless Flow
- Removes all 205 legacy jagged step-line SVG gradient divider bands across data/ and content/
  (including the double black stripe above homepage #faq and dark seams around #areas).
- Softens legacy border-t section divider strips so all light sections flow on one continuous canvas.
"""
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

DIVIDER_RE = re.compile(
    r'<div aria-hidden="true" class="relative w-full overflow-hidden py-3 bg-gradient-to-b[^>]*>.*?</div>\s*</div>',
    re.S,
)


def clean_html(html: str) -> tuple[str, int]:
    out, n = DIVIDER_RE.subn("", html)
    # Soften hard wall-to-wall section borders between light sections
    out = out.replace(
        '<div class="border-t border-[#0D0F18]/12 bg-[#F6F4EF] px-5 py-8 text-center">',
        '<div class="bg-transparent px-5 py-10 text-center">',
    )
    out = out.replace(
        'border-t border-[#0D0F18]/10 bg-[#F6F4EF]',
        'bg-[#F6F4EF]',
    )
    out = out.replace(
        'border-t border-[#0D0F18]/12 bg-[#F6F4EF]',
        'bg-[#F6F4EF]',
    )
    return out, n


def process_obj(obj) -> int:
    removed = 0
    if isinstance(obj, dict):
        if "mainContentHtml" in obj and isinstance(obj["mainContentHtml"], str):
            obj["mainContentHtml"], n = clean_html(obj["mainContentHtml"])
            removed += n
        for v in obj.values():
            if isinstance(v, (dict, list)):
                removed += process_obj(v)
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, (dict, list)):
                removed += process_obj(item)
    return removed


def run():
    files_changed = 0
    total_removed = 0
    for root_dir in [os.path.join(REPO, "data"), os.path.join(REPO, "content")]:
        for dp, _, fns in os.walk(root_dir):
            for fn in sorted(fns):
                if not fn.endswith(".json"):
                    continue
                p = os.path.join(dp, fn)
                raw = open(p, "r", encoding="utf-8").read()
                data = json.loads(raw)
                n = process_obj(data)
                if n > 0 or ("border-t border-[#0D0F18]/12 bg-[#F6F4EF] px-5 py-8" in raw):
                    with open(p, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    files_changed += 1
                    total_removed += n
    print({"files_updated": files_changed, "legacy_jagged_dividers_removed": total_removed})


if __name__ == "__main__":
    run()
