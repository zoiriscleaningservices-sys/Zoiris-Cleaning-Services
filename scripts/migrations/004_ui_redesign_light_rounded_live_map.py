"""
Migration 004: Bright, rounded, smooth-scrolling visual overhaul + live interactive homepage satellite map.

1. Removes the 4 corner-bracket hero frame ("little square thing on every corner") across all pages.
2. Softens heavy dark hero scrims so bright sunlit luxury photography shines cleanly while preserving AAA contrast.
3. Replaces the dead dark/square homepage #areas section with a bright, rounded, fully interactive live satellite map
   that auto-loads on scroll and flies to Mobile Metro, Mobile Neighborhoods, Eastern Shore, and Coastal Beaches.
4. Normalizes remaining JSX casing (noValidate/inputMode/maxLength) and rounds #zip-check controls.
"""
import glob, json, os, re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

CORNER_BRACKET_RE = re.compile(
    r'<div aria-hidden="true" class="pointer-events-none absolute inset-4 z-\[1\] hidden border border-white/\[0\.07\] sm:inset-7 sm:block">.*?</div>',
    re.S,
)
DARK_HERO_SCRIM_RE = re.compile(
    r'class="absolute inset-0 bg-\[radial-gradient\(ellipse_at_center,rgba\(9,10,20,0\.7[0-9]|0\.8[0-9]\).*?\)\]"',
)

LIGHTER_SCRIM = 'class="absolute inset-0" style="background:radial-gradient(ellipse at center,rgba(14,19,40,0.46) 0%,rgba(14,19,40,0.36) 52%,rgba(14,19,40,0.72) 100%)"'


def clean_visuals(h: str) -> str:
    h = CORNER_BRACKET_RE.sub("", h)
    # Soften heavy legacy hero dark scrims
    h = re.sub(
        r'class="absolute inset-0 bg-\[radial-gradient\(ellipse_at_center,rgba\(9,10,20,0\.[78]\d?\)_0%,rgba\(9,10,20,0\.6\d?\)_52%,rgba\(9,10,20,0\.[89]\d?\)_100%\)\]"',
        LIGHTER_SCRIM,
        h,
    )
    h = h.replace("noValidate=\"\"", "novalidate").replace("inputMode=", "inputmode=").replace("maxLength=", "maxlength=")
    return h


def build_interactive_home_areas() -> str:
    def pills(items):
        out = []
        for name, slug, lat, lng, zoom, badge in items:
            coords = f"{abs(lat):.4f}° N, {abs(lng):.4f}° W"
            out.append(
                f'<button type="button" data-map-dest="1" data-name="{name}" data-href="/{slug}/" '
                f'data-lat="{lat}" data-lng="{lng}" data-zoom="{zoom}" data-badge="{badge}" data-coords="{coords}" '
                f'class="inline-flex min-h-[36px] items-center gap-1.5 rounded-full border border-[#0D0F18]/12 bg-[#F8F7F4] px-3.5 py-1.5 text-xs font-semibold text-[#090A14] transition-colors hover:border-[#4B39B8] hover:bg-[#4B39B8] hover:text-white">{name} ↗</button>'
            )
        return "".join(out)

    p_mobile = pills([
        ("Mobile, AL", "mobile-al", 30.6682, -88.1079, 12, "Primary Hub"),
        ("Downtown Mobile", "downtown-mobile-al", 30.6915, -88.0431, 14, "Mobile Core"),
        ("Midtown Mobile", "midtown-mobile-al", 30.6848, -88.0815, 14, "Historic District"),
        ("West Mobile", "west-mobile-al", 30.6762, -88.2044, 13, "Mobile Suburbs"),
        ("Saraland", "saraland-al", 30.8546, -88.1098, 13, "North Mobile County"),
        ("Semmes", "semmes-al", 30.7962, -88.2476, 13, "West Mobile County"),
        ("Theodore", "theodore-al", 30.5387, -88.1876, 13, "South Mobile County"),
        ("Satsuma", "satsuma-al", 30.8579, -88.0634, 13, "North Mobile County"),
        ("Grand Bay", "grand-bay-al", 30.4721, -88.3444, 13, "SW Mobile County"),
    ])
    p_eastern = pills([
        ("Daphne", "daphne-al", 30.6279, -87.8721, 13, "Eastern Shore"),
        ("Fairhope", "fairhope-al", 30.5209, -87.8791, 13, "Eastern Shore"),
        ("Spanish Fort", "spanish-fort-al", 30.7230, -87.8659, 13, "Eastern Shore"),
        ("Point Clear", "point-clear-al", 30.4861, -87.9111, 14, "Bayfront Estates"),
        ("Montrose", "montrose-al", 30.5657, -87.9017, 14, "Bayfront Bluffs"),
        ("Foley", "foley-al", 30.3971, -87.6685, 13, "South Baldwin"),
    ])
    p_beaches = pills([
        ("Gulf Shores", "gulf-shores-al", 30.2772, -87.7024, 13, "Pleasure Island"),
        ("Orange Beach", "orange-beach-al", 30.2940, -87.5954, 13, "Pleasure Island"),
        ("Fort Morgan", "fort-morgan-al", 30.2285, -88.0231, 13, "Coastal Peninsula"),
        ("Dauphin Island", "dauphin-island-al", 30.2509, -88.1713, 13, "Barrier Island"),
    ])

    return (
        '<section id="areas" data-surface="light" aria-labelledby="areas-heading" class="scroll-mt-20 overflow-x-clip bg-[#F8F7F4] py-20 text-[#0D0F18] sm:py-28">'
        '<div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">'
        '<div class="mx-auto max-w-3xl text-center">'
        '<p class="inline-flex items-center justify-center gap-2 font-mono text-xs font-semibold tracking-[0.22em] text-[#4B39B8] uppercase">06 / Live Aerial Service Geography</p>'
        '<h2 id="areas-heading" class="mt-3 font-display text-3xl font-semibold tracking-[-0.03em] text-[#090A14] sm:text-5xl lg:leading-[1.06]">Serving Mobile, Mobile Bay &amp; Baldwin County.</h2>'
        '<p class="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-[#4C5166]">Explore our verified Gulf Coast coverage live from satellite view. Pick any region or city below to center the map and open its local cleaning page.</p>'
        '<div class="mt-5 flex flex-wrap items-center justify-center gap-3">'
        '<button id="z-home-map-reset" type="button" class="inline-flex min-h-[40px] items-center gap-2 rounded-full border border-[#0D0F18]/15 bg-white px-5 py-2 text-xs font-semibold text-[#090A14] shadow-sm transition-colors hover:border-[#4B39B8] hover:text-[#4B39B8]">Mobile Bay Overview</button>'
        '<a href="/locations/" class="inline-flex min-h-[40px] items-center gap-2 rounded-full bg-[#4B39B8] px-5 py-2 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-[#5E49D6]">Browse All Cities, Neighborhoods &amp; ZIPs →</a>'
        '</div></div>'
        '<div class="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-12">'
        '<div class="lg:col-span-8">'
        '<div class="overflow-hidden rounded-3xl border border-[#0D0F18]/12 bg-white shadow-lg">'
        '<div id="z-home-map-stage" class="relative h-[340px] w-full bg-[#131830] sm:h-[440px]">'
        '<div class="flex h-full w-full flex-col items-center justify-center p-6 text-center text-white">'
        '<p class="font-mono text-xs tracking-[0.2em] text-[#38BDF8] uppercase">30.6550° N · 88.0150° W</p>'
        '<p class="mt-2 font-display text-2xl font-semibold text-white">Mobile Bay &amp; Baldwin County Satellite</p>'
        '<button id="z-home-map-launch" type="button" class="mt-5 rounded-full bg-[#4B39B8] px-6 py-3 text-xs font-semibold tracking-[0.14em] text-white uppercase hover:bg-[#5E49D6]">Load Live Satellite Map</button>'
        '</div></div>'
        '<div class="flex flex-col items-center justify-between gap-4 border-t border-[#0D0F18]/10 bg-white px-6 py-4 text-center sm:flex-row sm:text-left">'
        '<div>'
        '<p id="z-map-dest-coords" class="font-mono text-[10px] font-semibold tracking-[0.16em] text-[#4B39B8] uppercase">Selected Destination · 30.6682° N, 88.1079° W</p>'
        '<div class="mt-1 flex flex-wrap items-center justify-center gap-2 sm:justify-start">'
        '<h3 id="z-map-dest-title" class="font-display text-lg font-semibold text-[#090A14]">Mobile, Alabama</h3>'
        '<span id="z-map-dest-badge" class="rounded-full bg-[#4B39B8]/10 px-3 py-0.5 font-mono text-[10px] font-semibold text-[#4B39B8]">Confirmed Primary Service Area</span>'
        '</div></div>'
        '<a id="z-map-dest-link" href="/mobile-al/" class="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 rounded-full bg-[#4B39B8] px-5 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-[#5E49D6]">Open Local Page →</a>'
        '</div></div></div>'
        '<div class="flex min-w-0 flex-col justify-between gap-5 lg:col-span-4">'
        '<div class="rounded-3xl border border-[#0D0F18]/12 bg-white p-5 shadow-md">'
        '<div role="tablist" aria-label="Service Area Regions" class="grid grid-cols-2 gap-2">'
        '<button type="button" role="tab" aria-selected="true" data-map-tab="mobile" class="rounded-2xl border border-[#4B39B8] bg-[#4B39B8] px-3.5 py-2.5 text-left text-xs font-semibold text-white shadow-sm transition-all"><span class="block">Mobile Metro</span><span class="mt-0.5 block font-mono text-[10px] opacity-80">Core Zone</span></button>'
        '<button type="button" role="tab" aria-selected="false" data-map-tab="eastern" class="rounded-2xl border border-[#0D0F18]/12 bg-white px-3.5 py-2.5 text-left text-xs font-semibold text-[#090A14] transition-all hover:border-[#4B39B8]"><span class="block">Eastern Shore</span><span class="mt-0.5 block font-mono text-[10px] text-slate-600">Baldwin County</span></button>'
        '<button type="button" role="tab" aria-selected="false" data-map-tab="beaches" class="rounded-2xl border border-[#0D0F18]/12 bg-white px-3.5 py-2.5 text-left text-xs font-semibold text-[#090A14] transition-all hover:border-[#4B39B8]"><span class="block">Beaches &amp; Islands</span><span class="mt-0.5 block font-mono text-[10px] text-slate-600">Coastal Homes</span></button>'
        '<a href="/locations/" class="rounded-2xl border border-[#0D0F18]/12 bg-[#F8F7F4] px-3.5 py-2.5 text-left text-xs font-semibold text-[#4B39B8] transition-all hover:border-[#4B39B8]"><span class="block">All Areas &amp; ZIPs</span><span class="mt-0.5 block font-mono text-[10px] text-slate-600">Full Directory →</span></a>'
        '</div>'
        '<div data-map-panel="mobile" class="mt-5">'
        '<p class="text-xs leading-relaxed text-[#4C5166]">Select any Mobile County hub to center the live satellite view:</p>'
        f'<div class="mt-3 flex flex-wrap gap-2">{p_mobile}</div>'
        '</div>'
        '<div data-map-panel="eastern" hidden class="mt-5">'
        '<p class="text-xs leading-relaxed text-[#4C5166]">Select any Eastern Shore &amp; Central/South Baldwin hub:</p>'
        f'<div class="mt-3 flex flex-wrap gap-2">{p_eastern}</div>'
        '</div>'
        '<div data-map-panel="beaches" hidden class="mt-5">'
        '<p class="text-xs leading-relaxed text-[#4C5166]">Select any Gulf Coast island or beach community:</p>'
        f'<div class="mt-3 flex flex-wrap gap-2">{p_beaches}</div>'
        '</div></div>'
        '<div class="rounded-3xl border border-[#0D0F18]/10 bg-white p-5 text-xs leading-relaxed text-[#4C5166] shadow-sm">'
        '<p><strong class="text-[#090A14]">Service-Area Business:</strong> Mobile crews travel directly to residential and commercial properties across Mobile County and Baldwin County. Reference hub: Downtown Mobile (36602).</p>'
        '<p class="mt-3"><a id="z-map-ext-link" href="https://www.google.com/maps/search/?api=1&amp;query=Mobile%2C%20Alabama" target="_blank" rel="noopener noreferrer" class="font-mono text-[11px] font-semibold text-[#4B39B8] underline">Open Area in Google Maps →</a></p>'
        '</div></div></div></div></section>'
    )


def main():
    touched = 0
    # 1. Core pages.json
    pg_path = os.path.join(REPO, "data", "pages.json")
    pg = json.load(open(pg_path, encoding="utf-8"))
    for url_p, rec in pg.items():
        h = rec.get("mainContentHtml", "")
        h2 = clean_visuals(h)
        if url_p == "/":
            # Replace dead dark/square #areas section with bright, rounded live interactive satellite map
            h2, n = re.subn(r'<section id="areas"[^>]*>.*?</section>', build_interactive_home_areas(), h2, count=1, flags=re.S)
            assert n == 1, "Failed to replace homepage #areas section"
            # Round #zip-check input and submit button
            h2 = h2.replace(
                'class="w-full border border-[#1A1C26]/18 bg-[#F6F4EF] py-3.5 pr-4 pl-11',
                'class="w-full rounded-full border border-[#1A1C26]/18 bg-[#F6F4EF] py-3.5 pr-4 pl-11',
            )
            h2 = h2.replace(
                'class="inline-flex shrink-0 items-center justify-center bg-[#090A14] px-6 py-3.5',
                'class="inline-flex shrink-0 items-center justify-center rounded-full bg-[#4B39B8] px-6 py-3.5',
            )
        if h2 != h:
            rec["mainContentHtml"] = h2
            touched += 1
    with open(pg_path, "w", encoding="utf-8") as f:
        json.dump(pg, f, indent=2, ensure_ascii=False)

    # 2. Services & Locations (strip corner brackets + lighten hero scrims)
    for pat in ("data/services/*.json", "data/locations/*.json"):
        for p in sorted(glob.glob(os.path.join(REPO, pat))):
            if "huntsville" in p:
                continue
            d = json.load(open(p, encoding="utf-8"))
            h = d.get("mainContentHtml", "")
            if h:
                h2 = clean_visuals(h)
                if h2 != h:
                    d["mainContentHtml"] = h2
                    touched += 1
                    with open(p, "w", encoding="utf-8") as f:
                        json.dump(d, f, indent=2, ensure_ascii=False)
    print({"files_visually_upgraded": touched})


if __name__ == "__main__":
    main()
