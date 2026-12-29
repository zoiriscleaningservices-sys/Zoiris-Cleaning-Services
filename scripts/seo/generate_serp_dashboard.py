import csv
import html
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(REPO, "data")
AUDIT_DIR = os.path.join(REPO, "seo", "audit")


def esc(v) -> str:
    return html.escape(str(v if v is not None else "—"))


def generate_serp_command_center(dist_dir: str) -> str:
    """
    Build the Private Static SERP Command Center at /dist/serp-command-center/index.html.
    Strictly marked noindex, nofollow, excluded from sitemaps, and disallowed in robots.txt.
    """
    with open(os.path.join(DATA_DIR, "serp", "snapshots.json"), "r", encoding="utf-8") as f:
        snap = json.load(f)

    comp_rows = []
    comp_csv = os.path.join(AUDIT_DIR, "COMPETITOR_ANALYSIS.csv")
    if os.path.exists(comp_csv):
        with open(comp_csv, "r", encoding="utf-8") as f:
            comp_rows = list(csv.DictReader(f))

    kw_rows = []
    kw_csv = os.path.join(AUDIT_DIR, "KEYWORD_MAP.csv")
    if os.path.exists(kw_csv):
        with open(kw_csv, "r", encoding="utf-8") as f:
            kw_rows = list(csv.DictReader(f))

    obs_tr = []
    for o in snap["serpObservations"]:
        pos = f"#{o['zoirisPosition']}" if o["zoirisPosition"] is not None else "Outside Top 20 / Pack"
        badge_cls = "bg-emerald-500/20 text-emerald-300 border-emerald-400/30" if (o["zoirisPosition"] and o["zoirisPosition"] <= 10) else ("bg-amber-500/20 text-amber-200 border-amber-400/30" if o["zoirisPosition"] else "bg-slate-800 text-slate-300 border-slate-700")
        obs_tr.append(
            f"<tr data-loc='{esc(o['location'])}' data-surface='{esc(o['surface'])}' class='border-b border-white/10 hover:bg-white/[0.03]'>"
            f"<td class='p-3 font-semibold text-white'>{esc(o['keyword'])}</td>"
            f"<td class='p-3 font-mono text-xs text-[#BAE6FD]'>{esc(o['location'])}</td>"
            f"<td class='p-3 text-xs text-slate-300'>{esc(o['device'])}</td>"
            f"<td class='p-3 text-xs'>{esc(o['surface'])}</td>"
            f"<td class='p-3'><span class='inline-block rounded-full border px-2.5 py-0.5 font-mono text-xs font-semibold {badge_cls}'>{esc(pos)}</span></td>"
            f"<td class='p-3 font-mono text-xs text-slate-300'>{esc(o['zoirisLandingPage'])}</td>"
            f"<td class='p-3 text-xs text-slate-300'>{esc(o['topCompetitor'])}</td>"
            f"<td class='p-3 font-mono text-[11px] text-slate-400'>{esc(o['observedAt'])}<br/>{esc(o['dataSource'])}</td>"
            f"</tr>"
        )

    comp_tr = []
    for c in comp_rows:
        comp_tr.append(
            f"<tr class='border-b border-white/10 hover:bg-white/[0.03]'>"
            f"<td class='p-3 font-semibold text-white'>{esc(c['competitor_name'])}<br/><span class='font-mono text-[11px] text-[#38BDF8]'>{esc(c['domain'])}</span></td>"
            f"<td class='p-3 text-xs text-slate-300'>{esc(c['primary_markets'])}</td>"
            f"<td class='p-3 font-mono text-xs text-amber-300'>{esc(c['gbp_rating'])}★ ({esc(c['gbp_reviews'])})</td>"
            f"<td class='p-3 text-xs text-emerald-200'>{esc(c['local_pack_positions_observed'])}</td>"
            f"<td class='p-3 text-xs text-slate-200'>{esc(c['organic_positions_observed'])}</td>"
            f"<td class='p-3 font-mono text-xs text-slate-300'>{esc(c['visible_word_count'])}w · {esc(c['sitemap_url_count'])}</td>"
            f"<td class='p-3 text-xs text-slate-300'>{esc(c['weaknesses_and_gaps'])}</td>"
            f"</tr>"
        )

    ctr_cards = "".join(
        f"<div class='rounded-2xl border border-amber-400/25 bg-amber-500/[0.07] p-4'>"
        f"<p class='font-mono text-[11px] uppercase text-amber-300'>High-Imp / Low-CTR · Pos {esc(x['position'])}</p>"
        f"<p class='mt-1 font-display text-base font-semibold text-white'>{esc(x['query'])}</p>"
        f"<p class='mt-1 font-mono text-xs text-slate-300'>{esc(x['impressions28d'])} imp · {esc(x['clicks28d'])} clicks · Target: {esc(x['targetUrl'])}</p>"
        f"<p class='mt-2 text-xs text-slate-200'><strong>Action:</strong> {esc(x['actionTaken'])}</p></div>"
        for x in snap["alerts"]["highImpLowCtr"]
    )

    recov_tr = "".join(
        f"<tr class='border-b border-white/10'>"
        f"<td class='p-2.5 font-mono text-xs text-rose-300'>{esc(r['legacyUrl'])}</td>"
        f"<td class='p-2.5 font-mono text-xs text-white'>{esc(r['clicks'])} clicks / {esc(r['impressions'])} imp</td>"
        f"<td class='p-2.5 text-xs text-slate-400'>{esc(r['prevStatus'])}</td>"
        f"<td class='p-2.5 font-mono text-xs text-emerald-300'>{esc(r['newStatus'])}</td></tr>"
        for r in snap["alerts"]["lostEquityRecovered"]
    )

    zero_cards = "".join(
        f"<div class='rounded-xl border border-white/12 bg-white/[0.03] p-4'>"
        f"<p class='font-mono text-[11px] text-[#38BDF8] uppercase'>{esc(z['gscBucket'])}</p>"
        f"<p class='mt-1 font-mono text-xs font-semibold text-white'>{esc(z['url'])}</p>"
        f"<p class='mt-1.5 text-xs text-slate-300'>{esc(z['action'])}</p></div>"
        for z in snap["alerts"]["zeroImpressionWatchlist"]
    )

    kw_tr = "".join(
        f"<tr data-kw-city='{esc(k['city'])}' class='border-b border-white/10 hover:bg-white/[0.03]'>"
        f"<td class='p-2.5 font-semibold text-white'>{esc(k['primary_keyword'])}</td>"
        f"<td class='p-2.5 text-xs text-[#BAE6FD]'>{esc(k['city'])}</td>"
        f"<td class='p-2.5 text-xs text-slate-300'>{esc(k['service_category'])}</td>"
        f"<td class='p-2.5 text-xs text-slate-300'>{esc(k['search_intent'])}</td>"
        f"<td class='p-2.5 font-mono text-xs text-amber-200'>{esc(k['gsc_current_position'] or 'New/Track')}</td>"
        f"<td class='p-2.5 font-mono text-xs text-emerald-300'>{esc(k['target_landing_page'])}</td>"
        f"<td class='p-2.5 text-xs text-slate-300'>{esc(k['cannibalization_and_optimization_strategy'])}</td></tr>"
        for k in kw_rows
    )

    b = snap["gscBaseline"]
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Private SERP Command Center | Zoiris SEO Intelligence</title>
  <meta name="robots" content="noindex, nofollow, noarchive"/>
  <meta name="googlebot" content="noindex, nofollow, noarchive"/>
  <link rel="icon" href="/favicon.ico" sizes="any"/>
  <link rel="stylesheet" href="/assets/css/base.css"/>
</head>
<body class="min-h-screen bg-[#090A14] text-slate-200 antialiased">
  <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
    <div class="flex flex-col justify-between gap-4 border-b border-white/15 pb-6 md:flex-row md:items-center">
      <div>
        <span class="inline-block rounded-full border border-rose-400/40 bg-rose-500/15 px-3 py-1 font-mono text-[11px] font-semibold uppercase text-rose-200">Private Internal Dashboard · Noindex / Disallowed in robots.txt</span>
        <h1 class="mt-3 font-display text-3xl font-semibold text-white sm:text-4xl">Zoiris Static SERP Command Center</h1>
        <p class="mt-1 text-xs text-slate-400">Snapshot Generated: {esc(snap['generatedAt'])} · {esc(snap['dataSourceDisclosure'])}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <a href="/" class="rounded-full border border-white/20 px-4 py-2 font-mono text-xs text-white hover:border-[#38BDF8]">← Live Site</a>
      </div>
    </div>

    <!-- 1. GSC Visibility Trend Snapshot -->
    <section class="mt-8">
      <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-[#38BDF8] uppercase">01 · Verified Search Console Visibility Trajectory</h2>
      <div class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div class="rounded-2xl border border-white/12 bg-white/[0.04] p-5">
          <p class="font-mono text-[11px] text-slate-400 uppercase">Last 7 Days ({esc(b['last7Days']['period'])})</p>
          <p class="mt-2 font-display text-2xl font-semibold text-white">{b['last7Days']['clicks']} Clicks · {b['last7Days']['impressions']} Imp</p>
          <p class="mt-1 font-mono text-xs text-emerald-300">CTR {esc(b['last7Days']['ctr'])} · Avg Pos {b['last7Days']['avgPosition']}</p>
        </div>
        <div class="rounded-2xl border border-white/12 bg-white/[0.04] p-5">
          <p class="font-mono text-[11px] text-slate-400 uppercase">Last 28 Days (vs Prior 28d)</p>
          <p class="mt-2 font-display text-2xl font-semibold text-white">{b['last28Days']['clicks']} Clicks <span class="text-xs text-emerald-300">(vs {b['last28Days']['prevClicks']})</span></p>
          <p class="mt-1 font-mono text-xs text-[#BAE6FD]">{b['last28Days']['impressions']} Imp · CTR {esc(b['last28Days']['ctr'])} (vs {esc(b['last28Days']['prevCtr'])})</p>
        </div>
        <div class="rounded-2xl border border-white/12 bg-white/[0.04] p-5">
          <p class="font-mono text-[11px] text-slate-400 uppercase">16-Month Historical Baseline</p>
          <p class="mt-2 font-display text-2xl font-semibold text-white">{b['last16Months']['clicks']} Clicks</p>
          <p class="mt-1 font-mono text-xs text-slate-300">{b['last16Months']['impressions']} Imp · Avg Pos {b['last16Months']['avgPosition']}</p>
        </div>
        <div class="rounded-2xl border border-emerald-400/25 bg-emerald-500/[0.07] p-5">
          <p class="font-mono text-[11px] text-emerald-300 uppercase">Canonical Sitemap Reconstruction</p>
          <p class="mt-2 font-display text-2xl font-semibold text-white">{b['indexing']['submittedSitemapUrls']} Verified URLs</p>
          <p class="mt-1 font-mono text-xs text-emerald-200">107 already indexed · 87,033 dead stubs purged</p>
        </div>
      </div>
    </section>

    <!-- 2. Per-Location & Per-Surface (Organic vs Local Pack) SERP Matrix -->
    <section class="mt-10">
      <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-[#38BDF8] uppercase">02 · Independent Location × Surface SERP Observations (Organic vs Local Pack)</h2>
          <p class="mt-1 text-xs text-slate-400">Filter observations by verified service location or search surface. National rankings are never substituted for local Mobile/Baldwin markets.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <select id="loc-filter" aria-label="Filter by location" class="rounded-xl border border-white/20 bg-[#0D1120] px-3 py-2 font-mono text-xs text-white">
            <option value="ALL">All Locations</option>
            <option value="Mobile, AL">Mobile, AL</option>
            <option value="Daphne, AL">Daphne, AL</option>
            <option value="Fairhope, AL">Fairhope, AL</option>
            <option value="Spanish Fort, AL">Spanish Fort, AL</option>
            <option value="Gulf Shores, AL">Gulf Shores, AL</option>
          </select>
          <select id="surf-filter" aria-label="Filter by surface" class="rounded-xl border border-white/20 bg-[#0D1120] px-3 py-2 font-mono text-xs text-white">
            <option value="ALL">All Surfaces (Organic + Maps)</option>
            <option value="Local Pack">Google Local Pack Only</option>
            <option value="Organic">Google Organic Only</option>
          </select>
        </div>
      </div>
      <div class="mt-4 overflow-x-auto rounded-2xl border border-white/12 bg-white/[0.02]">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-white/15 bg-white/[0.04] font-mono text-[11px] uppercase text-slate-300">
            <tr>
              <th class="p-3">Exact Keyword</th>
              <th class="p-3">Location</th>
              <th class="p-3">Device</th>
              <th class="p-3">Search Surface</th>
              <th class="p-3">Zoiris Pos</th>
              <th class="p-3">Landing Page</th>
              <th class="p-3">Observed Leader / Competitor</th>
              <th class="p-3">Timestamp &amp; Source</th>
            </tr>
          </thead>
          <tbody id="serp-obs-body">{''.join(obs_tr)}</tbody>
        </table>
      </div>
    </section>

    <!-- 3. Alerts: High-Imp/Low-CTR, Cannibalization & Legacy Equity Recovery -->
    <section class="mt-10 grid grid-cols-1 gap-8 lg:grid-cols-2">
      <div>
        <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-amber-300 uppercase">03 · High-Impression / Low-CTR &amp; Page-2 Striking Distance</h2>
        <div class="mt-4 space-y-3">{ctr_cards}</div>
      </div>
      <div>
        <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-emerald-300 uppercase">04 · Cannibalization &amp; Historical 404 Equity Recovery</h2>
        <div class="mt-4 rounded-2xl border border-emerald-400/25 bg-emerald-500/[0.06] p-4 text-xs">
          <p class="font-mono uppercase text-emerald-300">Cannibalization Alert Resolved</p>
          <p class="mt-1 text-white"><strong>Query:</strong> cleaning services mobile al — Homepage <code>/</code> retains primary commercial Mobile title/H1 while <code>/mobile-al/</code> is now differentiated as <em>Mobile, AL Service Areas &amp; Neighborhood Cleaning Hub</em>.</p>
        </div>
        <div class="mt-4 overflow-x-auto rounded-2xl border border-white/12 bg-white/[0.02]">
          <table class="w-full text-left text-xs">
            <thead class="border-b border-white/15 bg-white/[0.04] font-mono text-[10px] uppercase text-slate-300">
              <tr><th class="p-2.5">Legacy URL</th><th class="p-2.5">GSC History</th><th class="p-2.5">Prior State</th><th class="p-2.5">Resolution</th></tr>
            </thead>
            <tbody>{recov_tr}</tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- 4. Zero-Impression Crawl Watchlist & Conversion Attribution Status -->
    <section class="mt-10 grid grid-cols-1 gap-8 lg:grid-cols-2">
      <div>
        <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-[#38BDF8] uppercase">05 · Zero-Impression &amp; Stale-Crawl Watchlist</h2>
        <div class="mt-4 space-y-3">{zero_cards}</div>
      </div>
      <div>
        <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-purple-300 uppercase">06 · Conversion &amp; Lead Attribution Readiness</h2>
        <div class="mt-4 rounded-2xl border border-white/12 bg-white/[0.03] p-5 text-xs leading-relaxed text-slate-300">
          <p class="text-sm font-semibold text-white">Active Zero-PII GA4 / dataLayer Events Instrumented Sitewide:</p>
          <ul class="mt-3 grid grid-cols-2 gap-2 font-mono text-[11px] text-[#BAE6FD]">
            <li>✓ click_to_call</li>
            <li>✓ click_to_text (SMS)</li>
            <li>✓ whatsapp_click</li>
            <li>✓ email_click</li>
            <li>✓ quote_request</li>
            <li>✓ form_start</li>
            <li>✓ form_submit (LeadConnector)</li>
            <li>✓ sessionStorage Organic Landing Path</li>
          </ul>
          <p class="mt-4 text-slate-300"><strong>Recommended Next Action:</strong> Paste your GA4 stream ID (<code>G-XXXXXXXXXX</code>) into <code>/data/business.json</code> &rarr; <code>analytics.ga4MeasurementId</code> to stream live clicks-to-leads conversion rates per landing page.</p>
        </div>
      </div>
    </section>

    <!-- 5. Competitor Intelligence Benchmark -->
    <section class="mt-10">
      <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-[#38BDF8] uppercase">07 · Mobile &amp; Baldwin Competitor Intelligence Matrix</h2>
      <div class="mt-4 overflow-x-auto rounded-2xl border border-white/12 bg-white/[0.02]">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-white/15 bg-white/[0.04] font-mono text-[11px] uppercase text-slate-300">
            <tr>
              <th class="p-3">Competitor</th>
              <th class="p-3">Markets</th>
              <th class="p-3">GBP Rating</th>
              <th class="p-3">Local Pack</th>
              <th class="p-3">Organic</th>
              <th class="p-3">Depth &amp; Sitemap</th>
              <th class="p-3">Observed Gap Zoiris Exploits</th>
            </tr>
          </thead>
          <tbody>{''.join(comp_tr)}</tbody>
        </table>
      </div>
    </section>

    <!-- 6. Full Service × Location Keyword Map -->
    <section class="mt-10">
      <h2 class="font-mono text-xs font-semibold tracking-[0.2em] text-[#38BDF8] uppercase">08 · Master Keyword &amp; Intent Assignment Map ({len(kw_rows)} Core Clusters)</h2>
      <div class="mt-4 overflow-x-auto rounded-2xl border border-white/12 bg-white/[0.02]">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-white/15 bg-white/[0.04] font-mono text-[11px] uppercase text-slate-300">
            <tr>
              <th class="p-2.5">Primary Keyword</th>
              <th class="p-2.5">City</th>
              <th class="p-2.5">Service</th>
              <th class="p-2.5">Intent</th>
              <th class="p-2.5">GSC Pos</th>
              <th class="p-2.5">Assigned Canonical URL</th>
              <th class="p-2.5">Strategy</th>
            </tr>
          </thead>
          <tbody>{kw_tr}</tbody>
        </table>
      </div>
    </section>
  </div>

  <script>
    (function(){{
      var lf = document.getElementById("loc-filter");
      var sf = document.getElementById("surf-filter");
      function filterRows(){{
        var lv = lf.value;
        var sv = sf.value;
        document.querySelectorAll("#serp-obs-body tr").forEach(function(tr){{
          var okL = (lv === "ALL" || tr.getAttribute("data-loc") === lv);
          var okS = (sv === "ALL" || (tr.getAttribute("data-surface") || "").indexOf(sv) !== -1);
          tr.style.display = (okL && okS) ? "" : "none";
        }});
      }}
      lf.addEventListener("change", filterRows);
      sf.addEventListener("change", filterRows);
    }})();
  </script>
</body>
</html>
"""
    out_dir = os.path.join(dist_dir, "serp-command-center")
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "index.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(html_doc)
    return out_file
