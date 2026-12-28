"""Build Riverwood Atlas Sheet S16 (Does it all fit?) as one offline HTML page.

Reads dynamically at build time from:
  - pipeline/cities/riverwood/atlas/data/fit.json

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S16.html
"""
from __future__ import annotations

import json
import re

import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    sheet_nav_html,
)

OUT_HTML = SHEETS_DIR / "S16.html"


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "review", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "village data", s, flags=re.I)
    s = re.sub(r"\bBlender\b|\bUnreal\b", "3D", s, flags=re.I)
    return s


def _clean_obj(obj):
    if isinstance(obj, str):
        return _clean_prose(obj)
    if isinstance(obj, list):
        return [_clean_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): _clean_obj(v) for k, v in obj.items()}
    return obj


def build() -> None:
    fit = json.loads((DATA_DIR / "fit.json").read_text(encoding="utf-8"))
    sheets_meta = yaml.safe_load((ATLAS_DIR / "sheets.yaml").read_text(encoding="utf-8")).get("sheets", [])
    s16_status = next((x.get("status", "drafted") for x in sheets_meta if x.get("id") == "S16"), "drafted")
    payload = _clean_obj(fit)
    payload["sheet"] = {
        "id": "S16",
        "title": "Does it all fit?",
        "status": s16_status,
        "question": "Do all fifteen sheets agree on people, places, food, wood and words — and is anything left that would stop a builder?",
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S16"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    size_kb = OUT_HTML.stat().st_size / 1024
    print(f"Wrote {OUT_HTML} ({size_kb:.1f} KB) — {fit['passed']}/{fit['passed']+len(fit['failed'])} agree, fits={fit['fits']}")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Riverwood Atlas — S16: Does it all fit?</title>
<style>
__SHARED_CSS__
body{height:auto;min-height:100vh;overflow-y:auto;overflow-x:hidden}
.page{max-width:1280px;width:100%;margin:0 auto;padding:16px;display:flex;flex-direction:column;gap:16px}

.verdict{border-radius:10px;padding:16px 18px;display:flex;flex-direction:column;gap:12px;border:1px solid var(--border)}
.verdict.no{background:linear-gradient(135deg,#2a1816 0%,#161c22 65%);border-left:5px solid var(--coral)}
.verdict.yes{background:linear-gradient(135deg,#122920 0%,#131c22 65%);border-left:5px solid var(--green)}
.v-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.v-kicker{font-size:11px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--gold)}
.v-big{font-family:var(--serif);font-size:28px;font-weight:700;color:#fff;line-height:1.18;margin-top:2px}
.v-big .ans-no{color:#ff9c8e}
.v-big .ans-yes{color:#8be3b5}
.v-note{font-size:12px;color:#b8c8d8;line-height:1.4}
.vkpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.vkpi{background:rgba(11,17,22,.72);border:1px solid #243546;border-radius:7px;padding:10px 12px}
.vkpi .v{font-size:22px;font-weight:800;color:var(--gold);line-height:1.1}
.vkpi .k{font-size:11px;color:var(--muted);margin-top:3px}

.section{background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column;gap:10px}
.sec-head{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.sec-head h2{font-family:var(--serif);font-size:19px;color:#fff;font-weight:700}
.sec-sub{font-size:11.5px;color:var(--muted)}

.fail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:10px}
.chk-card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:11px 13px;display:flex;flex-direction:column;gap:7px}
.chk-card.fail{background:#231716;border-color:#7d3e35;border-left:4px solid var(--coral)}
.chk-card.pass{border-left:4px solid var(--green)}
.chk-top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.chk-q{font-size:13.5px;font-weight:700;color:#fff;line-height:1.32}
.badge{font-size:10px;font-weight:800;padding:2px 7px;border-radius:99px;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap;flex-shrink:0}
.b-pass{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.b-fail{background:#47201c;color:#ffb0a3;border:1px solid #c95849}
.b-grp{background:#172430;color:#9cc3e0;border:1px solid #2b4459}
.kv-wrap{display:flex;flex-wrap:wrap;gap:6px}
.kv-pill{background:#0b1218;border:1px solid #223344;border-radius:5px;padding:3px 7px;font-size:11px;color:#dbe6f0;line-height:1.3}
.kv-pill b{color:var(--gold);font-weight:700}
.chk-card.fail .kv-pill{background:#181010;border-color:#5b302b}
.chk-note{font-size:11px;color:var(--muted);font-style:italic}

.bar-wrap{display:flex;flex-direction:column;gap:10px}
.stacked-bar{display:flex;width:100%;height:42px;border-radius:8px;overflow:hidden;border:1px solid #2d4256;background:#091016}
.bar-seg{display:flex;align-items:center;justify-content:center;font-size:11.5px;font-weight:800;color:#0b1116;overflow:hidden;white-space:nowrap;padding:0 4px}
.bar-axis{display:flex;justify-content:space-between;font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}
.bar-legend{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}
.leg-item{background:#0d161e;border:1px solid #213242;border-radius:6px;padding:8px 10px;display:flex;align-items:center;gap:9px}
.leg-sw{width:14px;height:14px;border-radius:3px;flex-shrink:0}
.leg-tx{display:flex;flex-direction:column;gap:1px}
.leg-tx strong{font-size:12.5px;color:#fff}
.leg-tx span{font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}

.g-note{font-size:14px;line-height:1.5;color:#c6d4e0;max-width:820px}
.g-key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:#c6d4e0}
.g-key i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.grow{display:grid;grid-template-columns:300px 1fr 70px;gap:14px;align-items:center;padding:7px 0;border-top:1px solid #203142}
.g-who strong{display:block;font-size:14px;color:#fff}.g-who span{font-size:13px;color:var(--muted)}
.g-bar{display:flex;gap:2px;height:22px}.g-bar i{display:block;height:100%}.g-bar i:first-child{border-radius:4px 0 0 4px}.g-bar i:last-child{border-radius:0 4px 4px 0}
.g-num{font-size:13px;color:#c6d4e0;text-align:right;font-variant-numeric:tabular-nums}

.grp-block{display:flex;flex-direction:column;gap:8px}
.grp-title{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #203142;padding-bottom:4px;font-size:12.5px;font-weight:800;color:var(--gold);letter-spacing:.04em;text-transform:uppercase}
.chk-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:9px}

.open-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:9px}
.open-card{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--amber);border-radius:7px;padding:10px 12px;display:flex;flex-direction:column;gap:5px}
.open-card h3{font-size:13px;font-weight:700;color:#fff;line-height:1.3}
.open-card .build{font-size:11.5px;color:#cde0f0;line-height:1.38}
.open-card .build b{color:var(--cyan)}
.ans-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:9px}
.ans-card{background:#11201a;border:1px solid #2b5a46;border-left:3px solid var(--green);border-radius:7px;padding:10px 12px;display:flex;flex-direction:column;gap:5px}
.ans-card h3{font-size:13px;font-weight:700;color:#fff;line-height:1.3}
.ans-card .ans-tx{font-size:11.5px;color:#d6eee2;line-height:1.38}

.flt-bar{display:flex;gap:6px;flex-wrap:wrap}

@media (max-width: 700px){
  .page{padding:10px;gap:12px}
  .vkpis{grid-template-columns:1fr 1fr!important}
  .fail-grid,.chk-grid,.open-grid,.bar-legend{grid-template-columns:1fr!important}
  .grow{grid-template-columns:1fr 62px;gap:5px 10px}.g-who{grid-column:1/-1}
  .v-big{font-size:24px!important}
  .chk-q,.open-card h3,.leg-tx strong{font-size:16px!important}
  .ans-tx,.kv-pill,.v-note,.sec-sub,.chk-note,.open-card .build,.leg-tx span,.bar-axis{font-size:14px!important}
  .badge{font-size:13px!important;padding:4px 9px!important}
  .chk-top{flex-wrap:wrap!important}
  .stacked-bar{height:48px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="sbadge">S16</span>
    __SHEET_NAV__
    <div>
      <h1>Does it all fit? <span class="status-pill" id="hdrPill">check</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
</header>

<main class="page">
  <section class="verdict" id="verdictBox"></section>
  <section class="section" id="failSection"></section>
  <section class="section" id="woodSection"></section>
  <section class="section" id="groupsSection"></section>
  <section class="section" id="answeredSection"></section>
  <section class="section" id="openSection"></section>
</main>

<script>
const D = __PAYLOAD__;
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let filterMode = 'all';
const years = n => { const w = Math.floor(n), f = {0.25:'\u00bc',0.5:'\u00bd',0.75:'\u00be'}[n - w] || ''; return `${w || !f ? w : ''}${f}`; };


function fmtVal(v){
  if (Array.isArray(v)) return v.length ? v.join(', ') : 'none';
  if (v === null || v === undefined || v === '') return '—';
  if (typeof v === 'number') return Number.isInteger(v) ? v.toLocaleString('en-US') : v.toLocaleString('en-US', {maximumFractionDigits: 2});
  return String(v);
}

function renderCard(c, showGroup){
  const cls = c.ok ? 'pass' : 'fail';
  const kvs = Object.entries(c.values || {}).map(([k, v]) => `<span class="kv-pill"><b>${h(k)}:</b> ${h(fmtVal(v))}</span>`).join('');
  return `<div class="chk-card ${cls}">
    <div class="chk-top">
      <div class="chk-q">${h(c.question)}</div>
      <span class="badge ${c.ok ? 'b-pass' : 'b-fail'}">${c.ok ? 'Agree' : 'Mismatch'}</span>
    </div>
    <div class="kv-wrap">${showGroup ? `<span class="badge b-grp">${h(c.group)}</span>` : ''}${kvs}</div>
    ${c.note ? `<div class="chk-note">${h(c.note)}</div>` : ''}
  </div>`;
}

function renderVerdict(){
  const total = D.checks.length;
  const fails = D.checks.filter(c => !c.ok).length;
  const yes = !!D.fits;
  const vb = document.getElementById('verdictBox');
  vb.className = 'verdict ' + (yes ? 'yes' : 'no');
  const pill = document.getElementById('hdrPill');
  pill.textContent = D.sheet.status || (yes ? 'fits' : 'not yet');
  pill.className = 'status-pill' + (yes ? ' ok' : '');
  document.getElementById('hdrQ').textContent = D.sheet.question;

  vb.innerHTML = `
    <div class="v-top">
      <div>
        <div class="v-kicker">Cross-sheet answer</div>
        <div class="v-big">${yes
          ? `<span class="ans-yes">Yes</span> — all ${total} checks agree.`
          : `<span class="ans-no">Not yet</span> — ${D.passed} of ${total} checks agree.`}</div>
      </div>
      <span class="badge ${yes ? 'b-pass' : 'b-fail'}">${D.stops_a_builder} stop a builder</span>
    </div>
    <div class="vkpis">
      <div class="vkpi"><div class="v" style="color:var(--green)">${D.passed} / ${total}</div><div class="k">Checks agree</div></div>
      <div class="vkpi"><div class="v" style="color:${fails ? 'var(--coral)' : 'var(--green)'}">${fails}</div><div class="k">Disagreement${fails === 1 ? '' : 's'}</div></div>
      <div class="vkpi"><div class="v" style="color:var(--gold)">${(D.challenge || []).length}</div><div class="k">Argue with us</div></div>
      <div class="vkpi"><div class="v" style="color:var(--cyan)">${years(D.first_build?.years ?? 0)} years</div><div class="k">To build all six homes</div></div>
    </div>
    <div class="v-note">${h(D.note)}</div>`;
}

function renderFailures(){
  const sec = document.getElementById('failSection');
  const failed = D.checks.filter(c => !c.ok);
  if (!failed.length) {
    sec.innerHTML = `<div class="sec-head"><h2>Disagreements</h2><span class="badge b-pass">None</span></div>
      <div class="ok-box">Every cross-sheet check agrees.</div>`;
    return;
  }
  sec.innerHTML = `<div class="sec-head">
      <h2>Disagreements to fix (${failed.length})</h2>
      <span class="sec-sub">Shown first so nothing hides behind the passing checks</span>
    </div>
    <div class="fail-grid">${failed.map(c => renderCard(c, true)).join('')}</div>`;
}

function renderWood(){
  const g = D.growth, fb = D.first_build || {};
  if (!g || !g.settled) { document.getElementById('woodSection').innerHTML = '<div class="sec-head"><h2>The village can&rsquo;t grow yet</h2></div>'; return; }
  const uses = [['near_sold_m3','Sold as boards','#e8c468'],['built_m3','New homes and stores','#5cc8d7'],['upkeep_m3','Repairs','#e29a4b'],['left_m3','Left over','#33485a'],['sled_m3','Brought by sled in winter and sold','#c9d6df']];
  const most = Math.max(...[...g.steps, g.settled].map(s => s.spare_m3 + s.sled_m3));
  const why = {hands:'too few hands', wood:'too few trees', saw:'too little saw time', good_logs:'too few trees good enough to saw'};
  const rows = [...g.steps, {...g.settled, home:null, people_before:g.settled.people}].map(s => `<div class="grow">
      <div class="g-who"><strong>${s.people_before} people</strong><span>${s.home ? `${h(s.home)} takes ${years(s.years)} year${s.years > 1 ? 's' : ''}` : 'Fully grown'}${s.held_back_by && s.held_back_by.length === 1 ? ` &middot; ${why[s.held_back_by[0]]} to go faster` : ''}</span></div>
      <div class="g-bar" style="width:${((s.spare_m3 + s.sled_m3) / most * 100).toFixed(1)}%">${uses.map(([k,n,c]) => s[k] > 0 ? `<i style="width:${(s[k] / (s.spare_m3 + s.sled_m3) * 100).toFixed(1)}%;background:${c}" title="${n}: ${s[k]} m³"></i>` : '').join('')}</div>
      <div class="g-num">${fmtVal(s.spare_m3 + s.sled_m3)} m³</div></div>`).join('');
  document.getElementById('woodSection').innerHTML = `
    <div class="sec-head"><h2>All six homes stand after ${years(g.years)} years</h2><span class="sec-sub">Spare wood in one year, at each size</span></div>
    <div class="g-note">A small village burns less wood, so it has trees both to sell and to build with. No tree is counted twice. The new homes&rsquo; own planks go through the saw as well, on a second shift when the first is full. It sells ${fmtVal(Math.min(g.settled.boards, ...g.steps.map(s => s.boards)))} to ${fmtVal(Math.max(...g.steps.map(s => s.boards)))} boards a year at ${g.board_price_d}d each to pay for grain, with only three guests a night at the Inn. When the near woods can&rsquo;t give enough good logs, up to ${fmtVal(Math.max(...g.steps.map(s => s.sled_logs)))} a year come down on the snow from further off.</div>
    <div class="g-key">${uses.map(([,n,c]) => `<span><i style="background:${c}"></i>${n}</span>`).join('')}</div>
    <div>${rows}</div>
    <div class="g-note">Everything new takes ${fmtVal(g.all_m3)} m³ of logs. ${fb.without ? `Not counted: ${h(fb.without.charAt(0).toLowerCase() + fb.without.slice(1))}.` : ''}</div>`;
}

function renderGroups(){
  const sec = document.getElementById('groupsSection');
  const total = D.checks.length;
  const failCount = D.checks.filter(c => !c.ok).length;
  const passCount = total - failCount;

  const shown = D.checks.filter(c => filterMode === 'all' ? true : (filterMode === 'fail' ? !c.ok : c.ok));
  const order = [];
  const byGrp = {};
  shown.forEach(c => {
    if (!byGrp[c.group]) { byGrp[c.group] = []; order.push(c.group); }
    byGrp[c.group].push(c);
  });

  const blocks = order.map(g => {
    const items = byGrp[g];
    const okN = items.filter(x => x.ok).length;
    return `<div class="grp-block">
      <div class="grp-title"><span>${h(g)}</span><span>${okN}/${items.length} agree</span></div>
      <div class="chk-grid">${items.map(c => renderCard(c, false)).join('')}</div>
    </div>`;
  }).join('');

  sec.innerHTML = `<div class="sec-head">
      <h2>All checks by group</h2>
      <div class="flt-bar">
        <button class="fbtn ${filterMode==='all'?'active':''}" data-f="all">All (${total})</button>
        <button class="fbtn ${filterMode==='fail'?'active':''}" data-f="fail">Mismatches (${failCount})</button>
        <button class="fbtn ${filterMode==='pass'?'active':''}" data-f="pass">Agree (${passCount})</button>
      </div>
    </div>
    ${blocks || '<div class="ok-box">No checks match this filter.</div>'}`;

  sec.querySelectorAll('.fbtn').forEach(b => b.onclick = () => { filterMode = b.dataset.f; renderGroups(); });
}

function renderAnswered(){
  const items = D.answered || [];
  document.getElementById('answeredSection').innerHTML = `
    <div class="sec-head">
      <h2>What we worked out (${items.length})</h2>
      <span class="sec-sub">Calls settled by ground data, cited sources and village logic</span>
    </div>
    <div class="ans-grid">
      ${items.map(o => `<div class="ans-card">
        <div class="chk-top">
          <h3>${h(o.what)}</h3>
          <span class="badge b-pass">Answered</span>
        </div>
        <div class="ans-tx">${h(o.answer)}</div>
        ${(o.sources||[]).length ? `<div class="kv-wrap">${o.sources.map(s=>`<span class="kv-pill">${h(s)}</span>`).join('')}</div>` : ''}
      </div>`).join('')}
    </div>`;
}

function renderChallenge(){
  const items = D.challenge || [];
  document.getElementById('openSection').innerHTML = `
    <div class="sec-head">
      <h2>Argue with us (${items.length})</h2>
      <span class="sec-sub">Our boldest calls — tell us where you&rsquo;d do it differently</span>
    </div>
    <div class="open-grid">
      ${items.map(o => `<div class="open-card">
        <div class="chk-top">
          <h3>${h(o.ask)}</h3>
          <span class="badge b-pass">Our call</span>
        </div>
        <div class="build"><b>Our call:</b> ${h(o.ours)}</div>
      </div>`).join('')}
    </div>`;
}

renderVerdict();
renderFailures();
renderWood();
renderGroups();
renderAnswered();
renderChallenge();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
