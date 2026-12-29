"""
Migration 006: Remove all WhatsApp & SMS/Text promotions site-wide per owner policy.
Business still accepts texts if a client chooses to text, but the website must NEVER promote
or mention WhatsApp or SMS/Texting — promote Phone (251) 220-2515, Email, and Estimate Form only.
"""
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Remove standalone WhatsApp anchor cards/buttons in pages.json
WA_LINK_RE = re.compile(r'<a\b[^>]*href="https://wa\.me/[^"]*"[^>]*>.*?</a>', re.S | re.I)

PHRASE_REPL = [
    # Exact compound phrases first (order matters!)
    (r"call or text \(251\) 220-2515, start a WhatsApp conversation, or email", "call (251) 220-2515 or email"),
    (r"Call \(251\) 220-2515 or message WhatsApp\.", "Call (251) 220-2515 or request a custom quote online."),
    (r"Direct phone and WhatsApp access to our local Mobile team at \(251\) 220-2515", "Direct phone access to our local Mobile team at (251) 220-2515"),
    (r"Direct bilingual owner/estate-manager communication via phone or WhatsApp", "Direct bilingual owner and estate-manager communication by phone or email"),
    (r"call \(251\) 220-2515 or message us via WhatsApp directly", "call (251) 220-2515 or email us directly"),
    (r"via our estimate form or message us on WhatsApp at \(251\) 220-2515", "via our estimate form or call us at (251) 220-2515"),
    (r"contact \(251\) 220-2515 via phone or WhatsApp", "call our team at (251) 220-2515"),
    (r"effortlessly via phone, text, or WhatsApp", "effortlessly by phone or email"),
    (r"via phone, text, or WhatsApp", "by phone or email"),
    (r"via call, text, or WhatsApp", "by phone or email"),
    (r"by phone, SMS, or WhatsApp", "by phone or email"),
    (r"direct phone, SMS, and WhatsApp communication", "direct local phone and email communication"),
    (r"direct phone, SMS, or WhatsApp confirmation", "direct phone or email confirmation"),
    (r"reachable by phone, SMS, or WhatsApp", "reachable directly by phone or email"),
    (r"via text or WhatsApp", "by phone or email"),
    (r"by text or WhatsApp", "by phone or email"),
    (r"direct text or WhatsApp photo alerts", "prompt photo alerts by email or phone"),
    (r"Prompt text/WhatsApp alerts for remote owners", "Prompt photo alerts by email for remote owners"),
    (r"Immediate host text/WhatsApp alerts", "Immediate host photo and email alerts"),
    (r"prompt text or WhatsApp notifications with photos", "prompt email notifications with photos"),
    (r"texting photo confirmation once your property is walkthrough-ready", "sending photo confirmation once your property is walkthrough-ready"),
    (r"texting remote owners photo updates immediately", "sending remote owners photo updates promptly"),
    (r"calling or texting \(251\) 220-2515", "calling (251) 220-2515"),
    (r"Calling or texting \(251\) 220-2515", "Calling (251) 220-2515"),
    (r"calling or texting us", "calling our office"),
    (r"Call or text our English and Español coordinators at \(251\) 220-2515", "Call our English and Español coordinators at (251) 220-2515"),
    (r"Call or text our bilingual team at \(251\) 220-2515", "Call our bilingual team at (251) 220-2515"),
    (r"Simply call or text \(251\) 220-2515", "Simply call (251) 220-2515"),
    (r"Call or text \(251\) 220-2515", "Call (251) 220-2515"),
    (r"call or text \(251\) 220-2515", "call (251) 220-2515"),
    (r"\bCall / Text\b", "Call"),
    (r"\bWhatsApp\b", "phone"),
]


def clean_str(s: str) -> str:
    out = WA_LINK_RE.sub("", s)
    for pat, repl in PHRASE_REPL:
        out = re.sub(pat, repl, out)
    return out


def walk(obj):
    changed = False
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if isinstance(v, str):
                nv = clean_str(v)
                if nv != v:
                    obj[k] = nv
                    changed = True
            elif isinstance(v, (dict, list)):
                if walk(v):
                    changed = True
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str):
                nv = clean_str(v)
                if nv != v:
                    obj[i] = nv
                    changed = True
            elif isinstance(v, (dict, list)):
                if walk(v):
                    changed = True
    return changed


def run():
    files = 0
    for sub in ("data", "content"):
        for dp, _, fns in os.walk(os.path.join(REPO, sub)):
            for fn in sorted(fns):
                if not fn.endswith(".json") or fn == "business.json":
                    continue
                p = os.path.join(dp, fn)
                data = json.load(open(p, encoding="utf-8"))
                if walk(data):
                    with open(p, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    files += 1
                    print("  cleaned:", os.path.relpath(p, REPO))
    print({"files_cleaned": files})


if __name__ == "__main__":
    run()
