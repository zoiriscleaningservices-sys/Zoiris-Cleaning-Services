"""
Private SEO Command Center generator (output: dist-private/, NEVER the public dist).

  dist-private/serp-command-center/index.html          app shell (vanilla JS, no data embedded)
  dist-private/private-data/summary.json               GSC report, indexing & CWV snapshots, coverage + quality summaries, actions
  dist-private/private-data/opportunities/states.json  per-state counts (nationwide research overview)
  dist-private/private-data/opportunities/<ST>/page-NNNN.json   paginated opportunity shards (1,000 rows each)
  dist-private/private-data/quality.json, serp.json, competitors.json, coverage.json, gsc.json

Both prefixes are served only by the Cloudflare Worker after Cloudflare Access JWT verification.
The browser never receives the national dataset at once: it loads one state shard at a time on demand.
"""
import csv
import json
import os
import sqlite3
from collections import Counter
from datetime import datetime, timezone

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(REPO, ".cache")
PAGE_SIZE = 1000
SLIM = [
    "opportunity_id", "geo_name", "geo_type", "county_geo_id", "service_id", "intent",
    "primary_keyword", "potential_url", "existing_landing_page", "coverage_status",
    "service_eligibility", "publication_status", "priority_score", "gsc_impressions", "gsc_position",
]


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
    decisions = _load_json(os.path.join(REPO, "data", "quality", "publication_decisions.json"), {}).get("pages", {})
    dbp = os.path.join(CACHE, "opportunities", "opportunities.sqlite")
    if os.path.exists(dbp):
        con = sqlite3.connect(dbp)
        con.row_factory = sqlite3.Row
        for (st,) in con.execute("SELECT DISTINCT state_usps FROM opportunities ORDER BY state_usps"):
            rows = [dict(r) for r in con.execute(
                f"SELECT {','.join(SLIM)} FROM opportunities WHERE state_usps=? ORDER BY CAST(priority_score AS INTEGER) DESC, geo_name, service_id",
                (st,),
            )]
            for r in rows:
                r["county"] = county_names.get(r.pop("county_geo_id"), "")
                lp = r.get("existing_landing_page") or ""
                if lp and lp in decisions:
                    r["index_status"] = "INDEXABLE" if decisions[lp].get("indexable") else "NOINDEX_REVIEW"
                elif r["publication_status"] == "PUBLISHED":
                    r["index_status"] = "INDEXABLE"
                else:
                    r["index_status"] = "NOT_PUBLISHED"
            pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
            for i in range(pages):
                w(
                    f"opportunities/{st}/page-{i + 1:04d}.json",
                    {"state": st, "page": i + 1, "pages": pages, "total_in_state": len(rows), "rows": rows[i * PAGE_SIZE:(i + 1) * PAGE_SIZE]},
                )
            c = Counter(r["publication_status"] for r in rows)
            states_summary.append({
                "state": st, "total": len(rows), "pages": pages,
                "published": c["PUBLISHED"],
                "under_review": c["LIVE_NOINDEX_UNDER_REVIEW"],
                "eligible_needs_content": c["ELIGIBLE_NEEDS_CONTENT"],
                "research_only": c["RESEARCH_ONLY"],
            })
        con.close()
    w("opportunities/states.json", states_summary)

    # --- Quality, SERP, competitors, coverage, GSC ---
    scores = _load_json(os.path.join(CACHE, "quality", "page_scores.json"), {})
    quality = [{
        "url": u, "kind": s["kind"], "score": s["score"], "gate": s["decision"],
        "final": decisions.get(u, {}).get("final", ""),
        "indexable": bool(decisions.get(u, {}).get("indexable", s["decision"] == "PUBLISH")),
        "unique_ratio": s["unique_shingle_ratio"],
        "nearest_similarity": s["nearest_similarity"], "nearest_url": s["nearest_url"], "reasons": s["reasons"],
    } for u, s in sorted(scores.items(), key=lambda kv: kv[1]["score"])]
    w("quality.json", quality)

    serp_obs = _read_csv(os.path.join(REPO, "data", "serp", "observations.csv"))
    serp_rep = _load_json(os.path.join(CACHE, "serp", "serp_report.json"), {})
    w("serp.json", {"observations": serp_obs, "report": serp_rep})
    w("competitors.json", _read_csv(os.path.join(REPO, "data", "serp", "competitors.csv")))

    cov = _read_csv(os.path.join(REPO, "data", "coverage", "market_coverage_al.csv"))
    w("coverage.json", [r for r in cov if r["status"] in ("VERIFIED_ACTIVE", "PLANNED_EXPANSION")] + [
        {"name": "Other Alabama geographies", "status": "UNVERIFIED/INACTIVE",
         "count": sum(1 for r in cov if r["status"] in ("UNVERIFIED", "INACTIVE"))}
    ])

    gsc = _load_json(os.path.join(CACHE, "gsc", "gsc_report.json"), {})
    w("gsc.json", {
        "source_export": gsc.get("source_export"),
        "totals_16_month_export": gsc.get("totals_16_month_export"),
        "branded": gsc.get("branded"),
        "non_branded": gsc.get("non_branded"),
        "trend": gsc.get("trend"),
        "top_non_branded_queries": gsc.get("top_non_branded_queries", []),
        "alerts": gsc.get("alerts", [])[:300],
        "published_without_impressions": gsc.get("published_pages_without_impressions_in_export", []),
        "limitations": gsc.get("limitations", []),
    })

    alerts_by_type = Counter(a["type"] for a in gsc.get("alerts", []))
    recommended_actions = [
        {"priority": "P0", "area": "Local Pack / Reviews", "action": "Request Google Business Profile reviews from satisfied Eastern Shore & Pleasure Island clients (current gap: 9 vs 146–340 reviews in Daphne/Fairhope Local Packs)."},
        {"priority": "P0", "area": "Analytics", "action": "Configure GA4 Measurement ID in data/business.json so the 7 zero-PII conversion events stream live into GA4 and attribute leads per landing page."},
        {"priority": "P1", "area": "Edge Hosting & Auth", "action": "Authorize Cloudflare R2 + Worker migration and Cloudflare Access One-Time PIN app to enable true HTTP 301s, long asset caching, and live dashboard authentication."},
        {"priority": "P1", "area": "Organic Page-2 Wins", "action": "Track organic movement on Mobile Page-2 queries (#12 deep cleaning, #12 move out cleaning, #12 airbnb cleaning, #16 maid service, #18 house cleaning) over the next 28 days."},
        {"priority": "P2", "area": "Continuous SERP", "action": "Connect licensed DataForSEO or SerpApi credentials in CI for automated weekly city-level SERP and Local Pack diffs."},
    ]
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "gsc": {k: gsc.get(k) for k in ("source_export", "totals_16_month_export", "branded", "non_branded", "trend", "service_queries", "verified_location_queries", "limitations")},
        "gsc_alert_counts": dict(alerts_by_type),
        "gsc_alerts_sample": [a for a in gsc.get("alerts", []) if a["type"] != "HIGH_IMPRESSIONS_LOW_CTR"][:40] + [a for a in gsc.get("alerts", []) if a["type"] == "HIGH_IMPRESSIONS_LOW_CTR"][:40],
        "indexing_snapshots": _read_csv(os.path.join(REPO, "data", "gsc", "indexing_snapshots.csv")),
        "lighthouse_snapshots": _read_csv(os.path.join(REPO, "data", "cwv", "lighthouse_snapshots.csv")),
        "coverage_counts": dict(Counter(r["status"] for r in cov)),
        "quality_counts": dict(Counter(q["final"] or q["gate"] for q in quality)),
        "opportunity_totals": {
            "states": len(states_summary),
            "records": sum(s["total"] for s in states_summary),
            "eligible_needs_content": sum(s["eligible_needs_content"] for s in states_summary),
            "published": sum(s["published"] for s in states_summary),
            "under_review": sum(s["under_review"] for s in states_summary),
        },
        "recommended_actions": recommended_actions,
        "leads": {
            "status": "NOT_CONNECTED",
            "detail": "No GA4 Measurement ID or GA4 Data API credentials configured. Conversion events fire into window.dataLayer; lead counts per landing page appear here once GA4 is connected.",
        },
    }
    w("summary.json", summary)

    # remove stale shards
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
h1{font-size:20px;margin:0}h3{margin:20px 0 8px;font-size:15px}.badge{font:600 11px ui-monospace,monospace;padding:3px 8px;border-radius:99px;border:1px solid #f8717188;color:#fecaca}
nav{display:flex;gap:6px;flex-wrap:wrap;padding:10px 24px;border-bottom:1px solid var(--line)}
nav button{background:transparent;color:var(--mute);border:1px solid var(--line);border-radius:99px;padding:6px 12px;cursor:pointer}
nav button[aria-selected=true]{background:var(--pur);color:#fff;border-color:var(--pur)}
main{padding:20px 24px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px}.k{font:600 11px ui-monospace,monospace;color:var(--mute);text-transform:uppercase}
.v{font-size:20px;font-weight:650;margin-top:4px}table{width:100%;border-collapse:collapse;font-size:12.5px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mute);font-weight:600;position:sticky;top:0;background:var(--panel)}.tw{max-height:60vh;overflow:auto;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}select,input{background:#0d1022;color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:7px 9px}
.pager{display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap}.pager button,.btn{background:var(--panel);color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:5px 10px;cursor:pointer}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}.mute{color:var(--mute)}code{font-size:12px;color:#bae6fd}
</style></head><body>
<header><div><span class="badge">PRIVATE · Cloudflare Access protected</span><h1>Zoiris SEO Command Center</h1><div class="mute" id="gen"></div></div></header>
<nav id="tabs"></nav><main id="view">Loading…</main>
<script>
const D="/private-data/";const S={};const tabs=["Overview","Opportunities","SERP","Competitors","Search Console","Quality","Coverage","Leads"];
const $=(h)=>{const t=document.createElement("template");t.innerHTML=h.trim();return t.content.firstChild};
const esc=(s)=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function J(p){if(S[p])return S[p];const r=await fetch(D+p,{credentials:"same-origin"});if(!r.ok)throw new Error(p+" "+r.status);return S[p]=await r.json()}
function table(cols,rows){return `<div class="tw"><table><thead><tr>${cols.map(c=>`<th>${esc(c[0])}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(c=>`<td>${c[1](r)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`}
function pager(state,total){const pages=Math.max(1,Math.ceil(total/state.size));return `<div class="pager"><button data-p="-1">◀</button><span>Page ${state.page} / ${pages} · ${total.toLocaleString()} rows</span><button data-p="1">▶</button></div>`}
function bindPager(el,state,total,rerender){el.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>{const pages=Math.max(1,Math.ceil(total/state.size));state.page=Math.min(pages,Math.max(1,state.page+ +b.dataset.p));rerender()})}
const V={};

V.Overview=async(el)=>{const s=await J("summary.json");document.getElementById("gen").textContent="Data generated "+s.generated_at;const t=s.gsc.trend||{};
el.innerHTML=`<div class="grid">
<div class="card"><div class="k">Last 28 days (GSC)</div><div class="v">${t.last28_clicks??"—"} clicks · ${t.last28_impressions??"—"} imp</div><div class="mute">prev 28d: ${t.prev28_clicks??"—"} / ${t.prev28_impressions??"—"}</div></div>
<div class="card"><div class="k">16-month export</div><div class="v">${s.gsc.totals_16_month_export?.clicks??"—"} clicks</div><div class="mute">${(s.gsc.totals_16_month_export?.impressions??0).toLocaleString()} impressions · branded ${s.gsc.branded?.clicks??"—"} clicks</div></div>
<div class="card"><div class="k">Opportunity graph</div><div class="v">${s.opportunity_totals.records.toLocaleString()}</div><div class="mute">${s.opportunity_totals.states} states · published ${s.opportunity_totals.published} · eligible ${s.opportunity_totals.eligible_needs_content}</div></div>
<div class="card"><div class="k">Quality gate</div><div class="v ok">${Object.entries(s.quality_counts).map(([k,v])=>k+": "+v).join(" · ")}</div></div>
<div class="card"><div class="k">Coverage (Alabama)</div><div class="v">${Object.entries(s.coverage_counts).map(([k,v])=>k.replace("_"," ")+": "+v).join(" · ")}</div></div>
<div class="card"><div class="k">Leads</div><div class="v warn">${s.leads.status}</div><div class="mute">${esc(s.leads.detail)}</div></div></div>
<h3>Recommended SEO actions</h3>${table([["Priority",r=>`<b>${esc(r.priority)}</b>`],["Area",r=>esc(r.area)],["Action",r=>esc(r.action)]],s.recommended_actions||[])}
<h3>Verified Lighthouse / Core Web Vitals (PageSpeed Insights)</h3>${table([["Date",r=>esc(r.snapshot_date)],["Phase",r=>esc(r.phase)],["URL",r=>esc(r.url.replace("https://www.zoiriscleaningservices.com",""))],["Device",r=>esc(r.device)],["Perf / Acc / BP / SEO",r=>`${r.performance} / ${r.accessibility} / ${r.best_practices} / ${r.seo}`],["LCP",r=>esc(r.lcp_s)+"s"],["CLS",r=>esc(r.cls)],["TBT",r=>esc(r.tbt_ms)+"ms"],["CrUX",r=>esc(r.crux_status)]],s.lighthouse_snapshots||[])}
<h3>Indexing snapshots (Search Console UI)</h3>${table([["Date",r=>esc(r.snapshot_date)],["Scope",r=>esc(r.scope)],["Metric",r=>esc(r.metric)],["Value",r=>esc(r.value)],["Notes",r=>esc(r.notes)]],s.indexing_snapshots||[])}`};

V.Opportunities=async(el)=>{const states=await J("opportunities/states.json");
const st={state:"AL",shard:1,shards:1,loadedAll:false,page:1,size:50,geoType:"",svc:"",status:"",idx:"",q:"",county:""};
el.innerHTML=`<div class="grid">${states.slice().sort((a,b)=>b.total-a.total).slice(0,8).map(s=>`<div class="card"><div class="k">${s.state}</div><div class="v">${s.total.toLocaleString()}</div><div class="mute">pub ${s.published} · eligible ${s.eligible_needs_content} · ${s.pages} shards</div></div>`).join("")}</div>
<div class="filters">
<select id="fs">${states.map(s=>`<option ${s.state==="AL"?"selected":""}>${s.state}</option>`).join("")}</select>
<select id="fgtype"><option value="">All geo types</option><option>place</option><option>county</option><option>community</option><option>zcta</option><option>state</option></select>
<select id="fstatus"><option value="">All pub statuses</option><option>PUBLISHED</option><option>LIVE_NOINDEX_UNDER_REVIEW</option><option>ELIGIBLE_NEEDS_CONTENT</option><option>RESEARCH_ONLY</option></select>
<select id="fidx"><option value="">All index statuses</option><option>INDEXABLE</option><option>NOINDEX_REVIEW</option><option>NOT_PUBLISHED</option></select>
<input id="fsvc" placeholder="service id"/><input id="fcounty" placeholder="county"/><input id="fq" placeholder="city / neighborhood / keyword"/>
<button class="btn" id="loadAll">Load all state shards</button></div><div id="shardInfo" class="mute"></div><div id="ot">Loading shard…</div>`;
let rows=[];
async function loadShard(num){st.loadedAll=false;st.shard=num;const d=await J(`opportunities/${st.state}/page-${String(num).padStart(4,"0")}.json`);st.shards=d.pages;rows=d.rows.slice();
el.querySelector("#shardInfo").textContent=`Viewing shard ${d.page}/${d.pages} (${rows.length.toLocaleString()} of ${(d.total_in_state||rows.length).toLocaleString()} ${st.state} opportunities — never loads 100k+ records at once).`;render();}
async function loadAllShards(){const first=await J(`opportunities/${st.state}/page-0001.json`);st.shards=first.pages;let all=first.rows.slice();
for(let p=2;p<=first.pages;p++){all=all.concat((await J(`opportunities/${st.state}/page-${String(p).padStart(4,"0")}.json`)).rows)}rows=all;st.loadedAll=true;
el.querySelector("#shardInfo").textContent=`Loaded all ${first.pages} shards for ${st.state} (${rows.length.toLocaleString()} rows).`;render();}
function render(){const f=rows.filter(r=>(!st.geoType||r.geo_type===st.geoType)&&(!st.status||r.publication_status===st.status)&&(!st.idx||r.index_status===st.idx)&&(!st.svc||r.service_id.includes(st.svc))&&(!st.county||(r.county||"").toLowerCase().includes(st.county))&&(!st.q||(r.geo_name+" "+r.primary_keyword).toLowerCase().includes(st.q)));
const page=f.slice((st.page-1)*st.size,st.page*st.size);const ot=el.querySelector("#ot");
const shardNav=!st.loadedAll&&st.shards>1?`<div class="pager"><button id="sprev">◀ Prev shard</button><span>Shard ${st.shard}/${st.shards}</span><button id="snext">Next shard ▶</button></div>`:"";
ot.innerHTML=table([["Keyword",r=>esc(r.primary_keyword)],["Geo",r=>esc(r.geo_name)+" <span class=mute>("+esc(r.geo_type)+")</span>"],["County",r=>esc(r.county)],["Service",r=>esc(r.service_id)],["Intent",r=>esc(r.intent)],["Pub Status",r=>esc(r.publication_status)],["Index",r=>`<span class="${r.index_status==="INDEXABLE"?"ok":"mute"}">${esc(r.index_status)}</span>`],["Landing",r=>esc(r.existing_landing_page||r.potential_url)],["GSC",r=>esc(r.gsc_impressions?r.gsc_impressions+" imp @"+r.gsc_position:"")],["Priority",r=>esc(r.priority_score)]],page)+pager(st,f.length)+shardNav;
bindPager(ot,st,f.length,render);
if(ot.querySelector("#sprev"))ot.querySelector("#sprev").onclick=()=>{if(st.shard>1){st.page=1;loadShard(st.shard-1)}};
if(ot.querySelector("#snext"))ot.querySelector("#snext").onclick=()=>{if(st.shard<st.shards){st.page=1;loadShard(st.shard+1)}};}
el.querySelector("#fs").onchange=e=>{st.state=e.target.value;st.page=1;loadShard(1)};
el.querySelector("#fgtype").onchange=e=>{st.geoType=e.target.value;st.page=1;render()};
el.querySelector("#fstatus").onchange=e=>{st.status=e.target.value;st.page=1;render()};
el.querySelector("#fidx").onchange=e=>{st.idx=e.target.value;st.page=1;render()};
el.querySelector("#fsvc").oninput=e=>{st.svc=e.target.value.trim().toLowerCase();st.page=1;render()};
el.querySelector("#fcounty").oninput=e=>{st.county=e.target.value.trim().toLowerCase();st.page=1;render()};
el.querySelector("#fq").oninput=e=>{st.q=e.target.value.trim().toLowerCase();st.page=1;render()};
el.querySelector("#loadAll").onclick=()=>{st.page=1;loadAllShards()};loadShard(1)};

V.SERP=async(el)=>{const s=await J("serp.json");const obs=s.observations;const st={page:1,size:50,city:"",surface:"",kw:"",comp:""};const cities=[...new Set(obs.map(o=>o.city))];const kws=[...new Set(obs.map(o=>o.keyword))];
const matrix=[];const byKey={};obs.forEach(o=>{const k=o.keyword+"|"+o.city;byKey[k]=byKey[k]||{keyword:o.keyword,city:o.city,zlp:"—",zorg:"—",topLp:"—",topOrg:"—"};
if(o.is_zoiris==="1"){if(o.surface==="local_pack"&&o.position)byKey[k].zlp="#"+o.position;if(o.surface==="organic")byKey[k].zorg=o.position?"#"+o.position:"not top 20";}
else{if(o.surface==="local_pack"&&o.position==="1")byKey[k].topLp=o.competitor;if(o.surface==="organic"&&(byKey[k].topOrg==="—"))byKey[k].topOrg="#"+o.position+" "+o.competitor;}});
Object.values(byKey).forEach(x=>matrix.push(x));
el.innerHTML=`<p class="mute">${esc(s.report.limitations||"")} · ${obs.length} observations across ${kws.length} keywords and ${cities.length} cities.</p>
<h3>Cross-market visibility matrix (Organic vs. Local Pack separated)</h3>${table([["City",r=>esc(r.city)],["Keyword",r=>esc(r.keyword)],["Zoiris Local Pack",r=>r.zlp.startsWith("#")?`<b class=ok>${esc(r.zlp)}</b>`:`<span class=mute>${esc(r.zlp)}</span>`],["Zoiris Organic",r=>r.zorg.startsWith("#")?`<b class=warn>${esc(r.zorg)}</b>`:`<span class=mute>${esc(r.zorg)}</span>`],["#1 Local Pack",r=>esc(r.topLp)],["Top Organic Observed",r=>esc(r.topOrg)]],matrix)}
<h3>All SERP observations</h3><div class="filters"><select id="sc"><option value="">All cities</option>${cities.map(c=>`<option>${esc(c)}</option>`).join("")}</select><select id="ss"><option value="">Organic + Local Pack</option><option value="organic">Organic</option><option value="local_pack">Local Pack</option></select><select id="sk"><option value="">All keywords</option>${kws.map(k=>`<option>${esc(k)}</option>`).join("")}</select><input id="sco" placeholder="competitor contains"/></div><div id="st"></div>
<h3>SERP alerts (${(s.report.alerts||[]).length})</h3>${table([["Type",a=>esc(a.type)],["Keyword",a=>esc(a.keyword)],["City",a=>esc(a.city)],["Detail",a=>esc(a.detail)]],s.report.alerts||[])}`;
function render(){const f=obs.filter(o=>(!st.city||o.city===st.city)&&(!st.surface||o.surface===st.surface)&&(!st.kw||o.keyword===st.kw)&&(!st.comp||o.competitor.toLowerCase().includes(st.comp)));const page=f.slice((st.page-1)*st.size,st.page*st.size);const t=el.querySelector("#st");
t.innerHTML=table([["Keyword",o=>esc(o.keyword)],["City",o=>esc(o.city)+", "+esc(o.state)],["Device",o=>esc(o.device)],["Surface",o=>esc(o.surface)],["Pos",o=>o.position?`<b class="${o.is_zoiris==="1"?"ok":""}">#${esc(o.position)}</b>`:'<span class="mute">not ranked</span>'],["Competitor",o=>(o.is_zoiris==="1"?"<b class=ok>":"")+esc(o.competitor)+(o.is_zoiris==="1"?"</b>":"")],["URL",o=>esc(o.ranking_url)],["Observed",o=>esc(o.observed_at)],["Provider / confidence",o=>esc(o.data_provider)+" · "+esc(o.confidence)]],page)+pager(st,f.length);bindPager(t,st,f.length,render)}
el.querySelector("#sc").onchange=e=>{st.city=e.target.value;st.page=1;render()};el.querySelector("#ss").onchange=e=>{st.surface=e.target.value;st.page=1;render()};el.querySelector("#sk").onchange=e=>{st.kw=e.target.value;st.page=1;render()};el.querySelector("#sco").oninput=e=>{st.comp=e.target.value.toLowerCase();st.page=1;render()};render()};

V.Competitors=async(el)=>{const c=await J("competitors.json");const st={q:"",type:""};
el.innerHTML=`<div class="filters"><select id="ct"><option value="">All competitor types</option>${[...new Set(c.map(x=>x.type))].map(t=>`<option>${esc(t)}</option>`).join("")}</select><input id="cq" placeholder="competitor or market"/></div><div id="ctbl"></div>`;
function render(){const f=c.filter(r=>(!st.type||r.type===st.type)&&(!st.q||(r.competitor+" "+r.markets+" "+r.domain).toLowerCase().includes(st.q)));
el.querySelector("#ctbl").innerHTML=table([["Competitor",r=>esc(r.competitor)+"<br><span class=mute>"+esc(r.domain)+"</span>"],["Markets",r=>esc(r.markets)],["Type",r=>esc(r.type)],["GBP",r=>esc(r.gbp_rating?r.gbp_rating+"★ / "+r.gbp_reviews:"")],["Words on landing",r=>esc(r.observed_word_count)],["JSON-LD",r=>esc(r.json_ld_on_landing)],["Source",r=>esc(r.source)+" "+esc(r.first_observed)]],f)}
el.querySelector("#ct").onchange=e=>{st.type=e.target.value;render()};el.querySelector("#cq").oninput=e=>{st.q=e.target.value.toLowerCase();render()};render()};

V["Search Console"]=async(el)=>{const g=await J("gsc.json");const st={atype:"",q:""};
el.innerHTML=`<p class="mute">Source: ${esc(g.source_export||"n/a")} · ${(g.limitations||[]).join(" | ")}</p>
<h3>Top non-branded queries (16-month export)</h3>${table([["Query",r=>esc(r.query)],["Clicks",r=>esc(r.clicks)],["Impressions",r=>esc(r.impressions)],["CTR",r=>esc(r.ctr)+"%"],["Avg Pos",r=>esc(r.position)],["Service",r=>esc(r.service)],["Location",r=>esc(r.location)]],g.top_non_branded_queries||[])}
<h3>GSC Opportunity & Risk Alerts</h3><div class="filters"><select id="at"><option value="">All alert types</option>${[...new Set((g.alerts||[]).map(a=>a.type))].map(t=>`<option>${esc(t)}</option>`).join("")}</select><input id="aq" placeholder="query contains"/></div><div id="atbl"></div>
<h3>Published pages with 0 impressions in export (${(g.published_without_impressions||[]).length})</h3><div class="tw" style="padding:10px;max-height:220px">${(g.published_without_impressions||[]).map(u=>`<code style="margin-right:10px">${esc(u)}</code>`).join("")}</div>`;
function render(){const f=(g.alerts||[]).filter(a=>(!st.atype||a.type===st.atype)&&(!st.q||(a.query||a.url||"").toLowerCase().includes(st.q)));
el.querySelector("#atbl").innerHTML=table([["Type",a=>esc(a.type)],["Query / URL",a=>esc(a.query||a.url||"")],["Impressions",a=>esc(a.impressions??"")],["Position",a=>esc(a.position??"")],["CTR",a=>a.ctr!==undefined?esc(a.ctr)+"%":""]],f.slice(0,150))}
el.querySelector("#at").onchange=e=>{st.atype=e.target.value;render()};el.querySelector("#aq").oninput=e=>{st.q=e.target.value.toLowerCase();render()};render()};

V.Quality=async(el)=>{const q=await J("quality.json");const st={page:1,size:50,f:"",kind:""};
el.innerHTML=`<div class="filters"><select id="qf"><option value="">All decisions</option><option>PUBLISH</option><option>NEEDS_REVIEW</option><option>DO_NOT_PUBLISH</option></select><select id="qk"><option value="">All page types</option>${[...new Set(q.map(x=>x.kind))].map(k=>`<option>${esc(k)}</option>`).join("")}</select></div><div id="qt"></div>`;
function render(){const f=q.filter(r=>(!st.f||r.gate===st.f)&&(!st.kind||r.kind===st.kind));const page=f.slice((st.page-1)*st.size,st.page*st.size);const qt=el.querySelector("#qt");
qt.innerHTML=table([["Score",r=>`<b class="${r.score>=85?"ok":r.score>=70?"warn":"bad"}">${r.score}</b>`],["URL",r=>esc(r.url)],["Kind",r=>esc(r.kind)],["Final",r=>esc(r.final)],["Unique",r=>esc(r.unique_ratio)],["Nearest sim.",r=>esc(r.nearest_similarity)+" <span class=mute>"+esc(r.nearest_url)+"</span>"],["Reasons",r=>esc((r.reasons||[]).join("; "))]],page)+pager(st,f.length);bindPager(qt,st,f.length,render)}
el.querySelector("#qf").onchange=e=>{st.f=e.target.value;st.page=1;render()};el.querySelector("#qk").onchange=e=>{st.kind=e.target.value;st.page=1;render()};render()};

V.Coverage=async(el)=>{const c=await J("coverage.json");el.innerHTML=table([["Market",r=>esc(r.name)],["Status",r=>`<b class="${r.status==="VERIFIED_ACTIVE"?"ok":"mute"}">${esc(r.status)}</b>`],["Type",r=>esc(r.geo_type||"")],["Evidence",r=>esc(r.coverage_evidence||(r.count?r.count+" research records":""))],["Limitations",r=>esc(r.geographic_limitations||"")],["Verified",r=>esc(r.last_verified||"")],["Owner sign-off",r=>esc(r.owner_signoff||"")]],c)};

V.Leads=async(el)=>{const s=await J("summary.json");el.innerHTML=`<div class="card"><div class="k">Lead attribution</div><div class="v warn">${s.leads.status}</div><p class="mute">${esc(s.leads.detail)}</p><p>Instrumented zero-PII events: <code>click_to_call</code> <code>click_to_text</code> <code>whatsapp_click</code> <code>email_click</code> <code>quote_request</code> <code>form_start</code> <code>form_submit</code></p></div>`};

const nav=document.getElementById("tabs");tabs.forEach(t=>{const b=$(`<button role="tab" aria-selected="false">${t}</button>`);b.onclick=()=>show(t);nav.appendChild(b)});
async function show(t){nav.querySelectorAll("button").forEach(b=>b.setAttribute("aria-selected",b.textContent===t));const el=document.getElementById("view");el.textContent="Loading…";try{await V[t](el)}catch(e){el.innerHTML=`<p class="bad">Could not load data (${esc(e.message)}). Access requires Cloudflare Access authentication.</p>`}}
show("Overview");
</script></body></html>
"""
