"""
Private SEO Command Center generator (output: dist-private/, NEVER the public dist).

  dist-private/serp-command-center/index.html          app shell (vanilla JS, no data embedded)
  dist-private/private-data/summary.json               GSC report, indexing snapshot, coverage + quality summaries, alerts
  dist-private/private-data/opportunities/states.json  per-state counts (nationwide research overview)
  dist-private/private-data/opportunities/<ST>/page-NNNN.json   paginated opportunity shards (1,000 rows each)
  dist-private/private-data/quality.json, serp.json, competitors.json, coverage.json

Both prefixes are served only by the Cloudflare Worker after Cloudflare Access JWT verification.
The browser never receives the national dataset at once: it loads one state's shards on demand.
"""
import csv
import json
import os
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(REPO, ".cache")
PAGE_SIZE = 1000
SLIM = ["opportunity_id", "geo_name", "geo_type", "county_geo_id", "service_id", "intent", "primary_keyword", "potential_url",
        "existing_landing_page", "coverage_status", "service_eligibility", "publication_status", "priority_score", "gsc_impressions", "gsc_position"]


def _load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def _read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
    if os.path.exists(path) and open(path, encoding="utf-8").read() == data:
        return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(data)
    return True


def generate_serp_command_center(private_dir: str) -> str:
    pdata = os.path.join(private_dir, "private-data")
    produced = set()

    def w(rel, obj):
        p = os.path.join(pdata, *rel.split("/"))
        _write(p, obj)
        produced.add(os.path.abspath(p))

    # --- Opportunity shards from SQLite (if the graph has been built) ---
    states_summary = []
    county_names = {r["geo_id"]: r["name"] for r in _read_csv(os.path.join(REPO, "data", "geo", "counties.csv"))}
    dbp = os.path.join(CACHE, "opportunities", "opportunities.sqlite")
    if os.path.exists(dbp):
        con = sqlite3.connect(dbp)
        con.row_factory = sqlite3.Row
        for (st,) in con.execute("SELECT DISTINCT state_usps FROM opportunities ORDER BY state_usps"):
            rows = [dict(r) for r in con.execute(
                f"SELECT {','.join(SLIM)} FROM opportunities WHERE state_usps=? ORDER BY CAST(priority_score AS INTEGER) DESC, geo_name, service_id", (st,))]
            for r in rows:
                r["county"] = county_names.get(r.pop("county_geo_id"), "")
            pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
            for i in range(pages):
                w(f"opportunities/{st}/page-{i + 1:04d}.json", {"state": st, "page": i + 1, "pages": pages, "rows": rows[i * PAGE_SIZE:(i + 1) * PAGE_SIZE]})
            c = Counter(r["publication_status"] for r in rows)
            states_summary.append({"state": st, "total": len(rows), "pages": pages, "published": c["PUBLISHED"],
                                   "eligible_needs_content": c["ELIGIBLE_NEEDS_CONTENT"], "research_only": c["RESEARCH_ONLY"]})
        con.close()
    w("opportunities/states.json", states_summary)

    # --- Quality, SERP, competitors, coverage ---
    scores = _load_json(os.path.join(CACHE, "quality", "page_scores.json"), {})
    decisions = _load_json(os.path.join(REPO, "data", "quality", "publication_decisions.json"), {}).get("pages", {})
    quality = [{"url": u, "kind": s["kind"], "score": s["score"], "gate": s["decision"],
                "final": decisions.get(u, {}).get("final", ""), "unique_ratio": s["unique_shingle_ratio"],
                "nearest_similarity": s["nearest_similarity"], "nearest_url": s["nearest_url"], "reasons": s["reasons"]}
               for u, s in sorted(scores.items(), key=lambda kv: kv[1]["score"])]
    w("quality.json", quality)
    w("serp.json", {"observations": _read_csv(os.path.join(REPO, "data", "serp", "observations.csv")),
                    "report": _load_json(os.path.join(CACHE, "serp", "serp_report.json"), {})})
    w("competitors.json", _read_csv(os.path.join(REPO, "data", "serp", "competitors.csv")))
    cov = _read_csv(os.path.join(REPO, "data", "coverage", "market_coverage_al.csv"))
    w("coverage.json", [r for r in cov if r["status"] in ("VERIFIED_ACTIVE", "PLANNED_EXPANSION")] + [
        {"name": "Other Alabama geographies", "status": "UNVERIFIED/INACTIVE", "count": sum(1 for r in cov if r["status"] in ("UNVERIFIED", "INACTIVE"))}])

    gsc = _load_json(os.path.join(CACHE, "gsc", "gsc_report.json"), {})
    alerts_by_type = Counter(a["type"] for a in gsc.get("alerts", []))
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "gsc": {k: gsc.get(k) for k in ("source_export", "totals_16_month_export", "branded", "non_branded", "trend", "service_queries", "verified_location_queries", "limitations")},
        "gsc_alert_counts": dict(alerts_by_type),
        "gsc_alerts_sample": [a for a in gsc.get("alerts", []) if a["type"] != "HIGH_IMPRESSIONS_LOW_CTR"][:40] + [a for a in gsc.get("alerts", []) if a["type"] == "HIGH_IMPRESSIONS_LOW_CTR"][:40],
        "top_non_branded_queries": gsc.get("top_non_branded_queries", [])[:50],
        "published_without_impressions": gsc.get("published_pages_without_impressions_in_export", []),
        "indexing_snapshots": _read_csv(os.path.join(REPO, "data", "gsc", "indexing_snapshots.csv")),
        "coverage_counts": dict(Counter(r["status"] for r in cov)),
        "quality_counts": dict(Counter(q["final"] or q["gate"] for q in quality)),
        "opportunity_totals": {"states": len(states_summary), "records": sum(s["total"] for s in states_summary),
                               "eligible_needs_content": sum(s["eligible_needs_content"] for s in states_summary),
                               "published": sum(s["published"] for s in states_summary)},
        "leads": {"status": "NOT_CONNECTED", "detail": "No GA4 Measurement ID or GA4 Data API credentials configured. Conversion events fire into window.dataLayer; lead counts per landing page appear here once GA4 is connected."},
    }
    w("summary.json", summary)

    # remove stale shards (e.g., a state whose page count shrank)
    for root, _, files in os.walk(pdata):
        for fn in files:
            p = os.path.abspath(os.path.join(root, fn))
            if p not in produced:
                os.remove(p)

    app_dir = os.path.join(private_dir, "serp-command-center")
    os.makedirs(app_dir, exist_ok=True)
    out = os.path.join(app_dir, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(APP_HTML)
    return out


APP_HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Private SERP Command Center | Zoiris SEO Intelligence</title>
<meta name="robots" content="noindex, nofollow, noarchive"/>
<style>
:root{--bg:#090A14;--panel:#11142a;--line:#262a4a;--txt:#e5e7f2;--mute:#9aa0c0;--acc:#38BDF8;--pur:#4B39B8;--ok:#34d399;--warn:#fbbf24;--bad:#f87171}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.45 system-ui,Segoe UI,Roboto,sans-serif}
header{padding:18px 24px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:20px;margin:0}.badge{font:600 11px ui-monospace,monospace;padding:3px 8px;border-radius:99px;border:1px solid #f8717188;color:#fecaca}
nav{display:flex;gap:6px;flex-wrap:wrap;padding:10px 24px;border-bottom:1px solid var(--line)}
nav button{background:transparent;color:var(--mute);border:1px solid var(--line);border-radius:99px;padding:6px 12px;cursor:pointer}
nav button[aria-selected=true]{background:var(--pur);color:#fff;border-color:var(--pur)}
main{padding:20px 24px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px}.k{font:600 11px ui-monospace,monospace;color:var(--mute);text-transform:uppercase}
.v{font-size:22px;font-weight:650;margin-top:4px}table{width:100%;border-collapse:collapse;font-size:12.5px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mute);font-weight:600;position:sticky;top:0;background:var(--panel)}.tw{max-height:62vh;overflow:auto;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}select,input{background:#0d1022;color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:7px 9px}
.pager{display:flex;gap:8px;align-items:center;margin-top:10px}.pager button{background:var(--panel);color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:5px 10px;cursor:pointer}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}.mute{color:var(--mute)}code{font-size:12px;color:#bae6fd}
</style></head><body>
<header><div><span class="badge">PRIVATE · Cloudflare Access protected</span><h1>Zoiris SEO Command Center</h1><div class="mute" id="gen"></div></div></header>
<nav id="tabs"></nav><main id="view">Loading…</main>
<script>
const D="/private-data/";const S={};const tabs=["Overview","Opportunities","Quality","SERP","Competitors","Coverage","Leads"];
const $=(h)=>{const t=document.createElement("template");t.innerHTML=h.trim();return t.content.firstChild};
const esc=(s)=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function J(p){if(S[p])return S[p];const r=await fetch(D+p,{credentials:"same-origin"});if(!r.ok)throw new Error(p+" "+r.status);return S[p]=await r.json()}
function table(cols,rows){return `<div class="tw"><table><thead><tr>${cols.map(c=>`<th>${esc(c[0])}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(c=>`<td>${c[1](r)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`}
function pager(state,total,render){const pages=Math.max(1,Math.ceil(total/state.size));return `<div class="pager"><button data-p="-1">◀</button><span>Page ${state.page} / ${pages} · ${total} rows</span><button data-p="1">▶</button></div>`}
function bindPager(el,state,total,rerender){el.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>{const pages=Math.max(1,Math.ceil(total/state.size));state.page=Math.min(pages,Math.max(1,state.page+ +b.dataset.p));rerender()})}
const V={};
V.Overview=async(el)=>{const s=await J("summary.json");document.getElementById("gen").textContent="Data generated "+s.generated_at;const t=s.gsc.trend||{};
el.innerHTML=`<div class="grid">
<div class="card"><div class="k">Last 28 days (GSC)</div><div class="v">${t.last28_clicks??"—"} clicks · ${t.last28_impressions??"—"} imp</div><div class="mute">prev 28d: ${t.prev28_clicks??"—"} / ${t.prev28_impressions??"—"}</div></div>
<div class="card"><div class="k">16-month export</div><div class="v">${s.gsc.totals_16_month_export?.clicks??"—"} clicks</div><div class="mute">${s.gsc.totals_16_month_export?.impressions??"—"} impressions · branded ${s.gsc.branded?.clicks??"—"} clicks</div></div>
<div class="card"><div class="k">Opportunity graph</div><div class="v">${s.opportunity_totals.records.toLocaleString()}</div><div class="mute">${s.opportunity_totals.states} states · ${s.opportunity_totals.eligible_needs_content} eligible need content</div></div>
<div class="card"><div class="k">Quality gate</div><div class="v">${Object.entries(s.quality_counts).map(([k,v])=>k+": "+v).join(" · ")}</div></div>
<div class="card"><div class="k">Coverage (Alabama)</div><div class="v">${Object.entries(s.coverage_counts).map(([k,v])=>k.replace("_"," ")+": "+v).join(" · ")}</div></div>
<div class="card"><div class="k">Leads</div><div class="v warn">${s.leads.status}</div><div class="mute">${esc(s.leads.detail)}</div></div></div>
<h3>Indexing snapshots (Search Console UI)</h3>${table([["Date",r=>esc(r.snapshot_date)],["Scope",r=>esc(r.scope)],["Metric",r=>esc(r.metric)],["Value",r=>esc(r.value)],["Notes",r=>esc(r.notes)]],s.indexing_snapshots)}
<h3>Priority alerts</h3><div class="mute">${Object.entries(s.gsc_alert_counts).map(([k,v])=>k+": "+v).join(" · ")}</div>${table([["Type",r=>esc(r.type)],["Query / URL",r=>esc(r.query||r.url||"")],["Impr.",r=>esc(r.impressions??"")],["Pos.",r=>esc(r.position??"")],["Detail",r=>esc(r.detail?JSON.stringify(r.detail):(r.ctr!==undefined?"CTR "+r.ctr+"%":""))]],s.gsc_alerts_sample)}
<h3>Limitations</h3><ul>${(s.gsc.limitations||[]).map(l=>`<li class="mute">${esc(l)}</li>`).join("")}</ul>`};
V.Opportunities=async(el)=>{const states=await J("opportunities/states.json");const st={state:"AL",page:1,size:50,svc:"",status:"",q:"",county:""};
el.innerHTML=`<div class="grid">${states.slice().sort((a,b)=>b.total-a.total).slice(0,8).map(s=>`<div class="card"><div class="k">${s.state}</div><div class="v">${s.total.toLocaleString()}</div><div class="mute">published ${s.published} · eligible ${s.eligible_needs_content}</div></div>`).join("")}</div>
<div class="filters"><select id="fs">${states.map(s=>`<option ${s.state==="AL"?"selected":""}>${s.state}</option>`).join("")}</select>
<select id="fstatus"><option value="">All statuses</option><option>PUBLISHED</option><option>ELIGIBLE_NEEDS_CONTENT</option><option>RESEARCH_ONLY</option></select>
<input id="fsvc" placeholder="service id"/><input id="fcounty" placeholder="county"/><input id="fq" placeholder="city / keyword contains"/></div><div id="ot">Loading state…</div>`;
let rows=[];async function load(){rows=[];const first=await J(`opportunities/${st.state}/page-0001.json`);rows=first.rows.slice();for(let p=2;p<=first.pages;p++){rows=rows.concat((await J(`opportunities/${st.state}/page-${String(p).padStart(4,"0")}.json`)).rows)}render()}
function render(){const f=rows.filter(r=>(!st.status||r.publication_status===st.status)&&(!st.svc||r.service_id.includes(st.svc))&&(!st.county||(r.county||"").toLowerCase().includes(st.county))&&(!st.q||(r.geo_name+" "+r.primary_keyword).toLowerCase().includes(st.q)));
const page=f.slice((st.page-1)*st.size,st.page*st.size);const ot=el.querySelector("#ot");ot.innerHTML=table([["Keyword",r=>esc(r.primary_keyword)],["Geo",r=>esc(r.geo_name)+" <span class=mute>("+esc(r.geo_type)+")</span>"],["County",r=>esc(r.county)],["Service",r=>esc(r.service_id)],["Intent",r=>esc(r.intent)],["Eligibility",r=>`<span class="${r.service_eligibility==="ELIGIBLE"?"ok":"mute"}">${esc(r.service_eligibility)}</span>`],["Status",r=>esc(r.publication_status)],["Landing",r=>esc(r.existing_landing_page||r.potential_url)],["GSC",r=>esc(r.gsc_impressions?r.gsc_impressions+" imp @"+r.gsc_position:"")],["Priority",r=>esc(r.priority_score)]],page)+pager(st,f.length);bindPager(ot,st,f.length,render)}
el.querySelector("#fs").onchange=e=>{st.state=e.target.value;st.page=1;load()};el.querySelector("#fstatus").onchange=e=>{st.status=e.target.value;st.page=1;render()};
el.querySelector("#fsvc").oninput=e=>{st.svc=e.target.value.trim().toLowerCase();st.page=1;render()};el.querySelector("#fcounty").oninput=e=>{st.county=e.target.value.trim().toLowerCase();st.page=1;render()};el.querySelector("#fq").oninput=e=>{st.q=e.target.value.trim().toLowerCase();st.page=1;render()};load()};
V.Quality=async(el)=>{const q=await J("quality.json");const st={page:1,size:50,f:""};el.innerHTML=`<div class="filters"><select id="qf"><option value="">All decisions</option><option>PUBLISH</option><option>NEEDS_REVIEW</option><option>DO_NOT_PUBLISH</option></select></div><div id="qt"></div>`;
function render(){const f=q.filter(r=>!st.f||r.gate===st.f);const page=f.slice((st.page-1)*st.size,st.page*st.size);const qt=el.querySelector("#qt");qt.innerHTML=table([["Score",r=>`<b class="${r.score>=85?"ok":r.score>=70?"warn":"bad"}">${r.score}</b>`],["URL",r=>esc(r.url)],["Kind",r=>esc(r.kind)],["Final",r=>esc(r.final)],["Unique",r=>esc(r.unique_ratio)],["Nearest sim.",r=>esc(r.nearest_similarity)+" <span class=mute>"+esc(r.nearest_url)+"</span>"],["Reasons",r=>esc((r.reasons||[]).join("; "))]],page)+pager(st,f.length);bindPager(qt,st,f.length,render)}
el.querySelector("#qf").onchange=e=>{st.f=e.target.value;st.page=1;render()};render()};
V.SERP=async(el)=>{const s=await J("serp.json");const obs=s.observations;const st={page:1,size:50,city:"",surface:"",kw:"",comp:""};const cities=[...new Set(obs.map(o=>o.city))];const kws=[...new Set(obs.map(o=>o.keyword))];
el.innerHTML=`<p class="mute">${esc(s.report.limitations||"")}</p><div class="filters"><select id="sc"><option value="">All cities</option>${cities.map(c=>`<option>${esc(c)}</option>`).join("")}</select><select id="ss"><option value="">Organic + Local Pack</option><option value="organic">Organic</option><option value="local_pack">Local Pack</option></select><select id="sk"><option value="">All keywords</option>${kws.map(k=>`<option>${esc(k)}</option>`).join("")}</select><input id="sco" placeholder="competitor contains"/></div><div id="st"></div><h3>SERP alerts</h3>${table([["Type",a=>esc(a.type)],["Keyword",a=>esc(a.keyword)],["City",a=>esc(a.city)],["Detail",a=>esc(a.detail)]],s.report.alerts||[])}`;
function render(){const f=obs.filter(o=>(!st.city||o.city===st.city)&&(!st.surface||o.surface===st.surface)&&(!st.kw||o.keyword===st.kw)&&(!st.comp||o.competitor.toLowerCase().includes(st.comp)));const page=f.slice((st.page-1)*st.size,st.page*st.size);const t=el.querySelector("#st");
t.innerHTML=table([["Keyword",o=>esc(o.keyword)],["City",o=>esc(o.city)+", "+esc(o.state)],["Device",o=>esc(o.device)],["Surface",o=>esc(o.surface)],["Pos",o=>o.position?`<b class="${o.is_zoiris==="1"?"ok":""}">#${esc(o.position)}</b>`:'<span class="mute">not ranked</span>'],["Competitor",o=>(o.is_zoiris==="1"?"<b class=ok>":"")+esc(o.competitor)+(o.is_zoiris==="1"?"</b>":"")],["URL",o=>esc(o.ranking_url)],["Observed",o=>esc(o.observed_at)],["Provider / confidence",o=>esc(o.data_provider)+" · "+esc(o.confidence)]],page)+pager(st,f.length);bindPager(t,st,f.length,render)}
el.querySelector("#sc").onchange=e=>{st.city=e.target.value;st.page=1;render()};el.querySelector("#ss").onchange=e=>{st.surface=e.target.value;st.page=1;render()};el.querySelector("#sk").onchange=e=>{st.kw=e.target.value;st.page=1;render()};el.querySelector("#sco").oninput=e=>{st.comp=e.target.value.toLowerCase();st.page=1;render()};render()};
V.Competitors=async(el)=>{const c=await J("competitors.json");el.innerHTML=table([["Competitor",r=>esc(r.competitor)+"<br><span class=mute>"+esc(r.domain)+"</span>"],["Markets",r=>esc(r.markets)],["Type",r=>esc(r.type)],["GBP",r=>esc(r.gbp_rating?r.gbp_rating+"★ / "+r.gbp_reviews:"")],["Words on landing",r=>esc(r.observed_word_count)],["JSON-LD",r=>esc(r.json_ld_on_landing)],["Source",r=>esc(r.source)+" "+esc(r.first_observed)]],c)};
V.Coverage=async(el)=>{const c=await J("coverage.json");el.innerHTML=table([["Market",r=>esc(r.name)],["Status",r=>`<b class="${r.status==="VERIFIED_ACTIVE"?"ok":"mute"}">${esc(r.status)}</b>`],["Type",r=>esc(r.geo_type||"")],["Evidence",r=>esc(r.coverage_evidence||(r.count?r.count+" research records":""))],["Limitations",r=>esc(r.geographic_limitations||"")],["Verified",r=>esc(r.last_verified||"")],["Owner sign-off",r=>esc(r.owner_signoff||"")]],c)};
V.Leads=async(el)=>{const s=await J("summary.json");el.innerHTML=`<div class="card"><div class="k">Lead attribution</div><div class="v warn">${s.leads.status}</div><p class="mute">${esc(s.leads.detail)}</p><p>Instrumented events: <code>click_to_call</code> <code>click_to_text</code> <code>whatsapp_click</code> <code>email_click</code> <code>quote_request</code> <code>form_start</code> <code>form_submit</code></p></div>`};
const nav=document.getElementById("tabs");tabs.forEach(t=>{const b=$(`<button role="tab" aria-selected="false">${t}</button>`);b.onclick=()=>show(t);nav.appendChild(b)});
async function show(t){nav.querySelectorAll("button").forEach(b=>b.setAttribute("aria-selected",b.textContent===t));const el=document.getElementById("view");el.textContent="Loading…";try{await V[t](el)}catch(e){el.innerHTML=`<p class="bad">Could not load data (${esc(e.message)}). Access requires Cloudflare Access authentication.</p>`}}
show("Overview");
</script></body></html>
"""
