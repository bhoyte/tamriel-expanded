"""Build Riverwood Atlas Sheet S13 (The look — materials, colour, plants & seasons) as one offline HTML page.

Reads dynamically from:
  - cities/riverwood/atlas/draft/S13.yaml
  - tools/atlas/common.py (shared styles & nav)

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S13.html
"""
from __future__ import annotations

import json
import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    sheet_nav_html,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S13.html"


def build() -> None:
    s13 = yaml.safe_load((ATLAS_DIR / "draft/S13.yaml").read_text(encoding="utf-8"))
    payload = s13

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S13"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S13"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S13 — The Look (Materials, Colour &amp; Plants)</title>
<style>
__SHARED_CSS__
body{height:auto;min-height:100vh;overflow-y:auto}
main{max-width:1360px;margin:0 auto;padding:14px 16px 32px;display:flex;flex-direction:column;gap:16px}
.intro{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--gold);border-radius:7px;padding:10px 13px;font-size:11.2px;line-height:1.45;color:#d6e2ec}
.tier-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.tcard{background:var(--card);border:1px solid var(--border);border-radius:7px;padding:10px 12px}
.tcard h3{font-size:11.2px;color:var(--gold);margin-bottom:6px}
.tstrip{display:flex;height:28px;border-radius:4px;overflow:hidden;border:1px solid #2b4257;margin-bottom:6px}
.tstrip div{flex:1}
.surf-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:10px}
.scard{background:var(--card);border:1px solid var(--border);border-radius:7px;padding:10px 11px;display:flex;flex-direction:column;gap:6px}
.scard h4{font-size:11.6px;color:#fff;display:flex;justify-content:space-between;align-items:center;gap:6px}
.swatches{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}
.swbox{border-radius:5px;overflow:hidden;border:1px solid #2b4257;background:#0a0f14}
.swbox .clr{height:38px}
.swbox .lbl{font-size:8.4px;color:#cbd5e1;padding:3px 4px;text-align:center;line-height:1.2}
.swbox .hx{font-family:Consolas,monospace;font-size:8px;color:var(--muted)}
.smeta{font-size:9.6px;line-height:1.38;color:#d0dde9}
.smeta b{color:var(--cyan)}
.o-chip{display:inline-block;padding:1.5px 5.5px;border-radius:3px;font-size:8px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.o-game{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.o-real{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.o-ours{background:#2d243b;color:#d6b8ff;border:1px solid #7d5aa8}
.p-chip{display:inline-block;background:#16251f;border:1px solid #2d5c48;color:#9de2b8;font-size:8.4px;padding:1px 5px;border-radius:4px;margin:2px 3px 0 0}
.plant-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(265px,1fr));gap:9px}
.pcard{background:var(--card);border:1px solid var(--border);border-radius:7px;padding:9px 11px;display:flex;flex-direction:column;gap:4px;font-size:9.8px;line-height:1.38}
.phead{display:flex;align-items:center;gap:8px}
.pdot{width:22px;height:22px;border-radius:50%;border:1px solid rgba(255,255,255,.25);flex-shrink:0}
.seas-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.secard{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--cyan);border-radius:7px;padding:10px 11px;font-size:9.8px;line-height:1.4}
.secard h4{font-size:11px;color:var(--gold);margin-bottom:5px}
.secard.autumn{border-top-color:#d97706}
.secard.summer{border-top-color:#56c48a}
.secard.winter{border-top-color:#93c5fd}
.flt-bar{display:flex;gap:5px;flex-wrap:wrap;align-items:center}
@media (max-width:900px){
  header{padding:8px 10px;gap:8px}
  .brand{flex-wrap:wrap;width:100%}
  h1{white-space:normal;font-size:16px}
  .snav-wrap{flex-wrap:wrap}
  .tier-grid,.seas-grid{grid-template-columns:1fr}
  main{padding:10px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S13</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; The Look (Materials, Colour &amp; Plants) <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub">Surface swatches (new &rarr; weathered &rarr; wet &rarr; snow), plant pairings, value hierarchy &amp; 4-season lighting</div>
    </div>
  </div>
  <div class="flt-bar" id="surfFilter">
    <button class="fbtn active" data-f="all">All surfaces</button>
    <button class="fbtn" data-f="game">Game</button>
    <button class="fbtn" data-f="real practice">Real practice</button>
    <button class="fbtn" data-f="ours">Ours</button>
  </div>
</header>

<main>
  <div class="intro" id="introBox"></div>

  <section>
    <div class="sect-title">1 &middot; Value Hierarchy (2.5-Second Readability · Rule R6)</div>
    <div class="tier-grid" id="tierGrid"></div>
  </section>

  <section>
    <div class="sect-title">2 &middot; Surfaces &amp; Material Swatches (New &middot; Weathered &middot; Wet &middot; Under Snow)</div>
    <div class="surf-grid" id="surfGrid"></div>
  </section>

  <section>
    <div class="sect-title"><span>3 &middot; Plants, Mosses &amp; Lichens (<span id="plantCount"></span> Kinds · Where Each Grows &amp; What It Proves)</span></div>
    <div class="plant-grid" id="plantGrid"></div>
  </section>

  <section>
    <div class="sect-title">4 &middot; Four Seasons (Light, Water, Snow &amp; Signs of Life Without People)</div>
    <div class="seas-grid" id="seasGrid"></div>
  </section>
</main>

<script>
const D = __PAYLOAD__;
let curFilter = 'all';

function h(str) { return String(str ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
function originChip(o) {
  const cls = o === 'game' ? 'o-game' : (o === 'real practice' ? 'o-real' : 'o-ours');
  return `<span class="o-chip ${cls}">${h(o)}</span>`;
}
const plantById = Object.fromEntries(D.plants.map(p => [p.id, p]));

function render() {
  document.getElementById('introBox').textContent = D.note;

  document.getElementById('tierGrid').innerHTML = D.value_hierarchy.map(t => `
    <div class="tcard">
      <h3>${h(t.tier)}</h3>
      <div class="tstrip">${t.hex.map(c => `<div style="background:${c}" title="${c}"></div>`).join('')}</div>
      <div style="font-size:9.8px;line-height:1.38;color:#d6e2ec">${h(t.role)}</div>
    </div>`).join('');

  document.getElementById('plantCount').textContent = D.plants.length;
  const surfs = D.surfaces.filter(s => curFilter === 'all' || s.origin === curFilter);
  document.getElementById('surfGrid').innerHTML = surfs.map(s => {
    const pChips = (s.plants || []).map(pid => `<span class="p-chip">${h(plantById[pid]?.name || pid)}</span>`).join('');
    return `<div class="scard">
      <h4><span>${h(s.name)}</span>${originChip(s.origin)}</h4>
      <div style="font-size:9px;color:var(--muted)">${h(s.where)}</div>
      <div class="swatches">
        <div class="swbox"><div class="clr" style="background:${s.new_hex}"></div><div class="lbl">New<div class="hx">${s.new_hex}</div></div></div>
        <div class="swbox"><div class="clr" style="background:${s.weathered_hex}"></div><div class="lbl">Weathered<div class="hx">${s.weathered_hex}</div></div></div>
        <div class="swbox"><div class="clr" style="background:${s.wet_hex}"></div><div class="lbl">Wet<div class="hx">${s.wet_hex}</div></div></div>
        <div class="swbox"><div class="clr" style="background:${s.snow_hex}"></div><div class="lbl">Snow<div class="hx">${s.snow_hex}</div></div></div>
      </div>
      <div class="smeta"><b>Roughness:</b> ${h(s.roughness)}</div>
      <div class="smeta"><b>Wear:</b> ${h(s.wear)}</div>
      ${pChips ? `<div><b style="font-size:9px;color:var(--green)">Plants:</b> ${pChips}</div>` : ''}
    </div>`;
  }).join('');

  document.getElementById('plantGrid').innerHTML = D.plants.map(p => `
    <div class="pcard">
      <div class="phead">
        <span class="pdot" style="background:${p.colour_hex}"></span>
        <div style="flex:1"><b style="color:#fff;font-size:10.5px">${h(p.name)}</b><div style="font-size:8.6px;color:var(--muted)">${h(p.where)}</div></div>
        ${originChip(p.origin)}
      </div>
      <div><b style="color:var(--cyan)">Season:</b> ${h(p.season_shift)}</div>
      <div><b style="color:var(--gold)">Job:</b> ${h(p.visual_job)}</div>
    </div>`).join('');

  document.getElementById('seasGrid').innerHTML = D.seasons.map(se => {
    const cls = se.season.includes('autumn') ? 'autumn' : (se.season.includes('summer') ? 'summer' : (se.season.includes('winter') ? 'winter' : ''));
    return `<div class="secard ${cls}">
      <h4>${h(se.season)}</h4>
      <div style="margin-bottom:4px"><b style="color:var(--cyan)">Light:</b> ${h(se.light)}</div>
      <div style="margin-bottom:4px"><b style="color:var(--cyan)">Snow &amp; water:</b> ${h(se.snow_and_water)}</div>
      <div><b style="color:var(--gold)">Village cues (no people):</b> ${h(se.village_cues)}</div>
    </div>`;
  }).join('');
}

document.querySelectorAll('#surfFilter button').forEach(b => b.onclick = () => {
  curFilter = b.dataset.f;
  document.querySelectorAll('#surfFilter button').forEach(x => x.classList.toggle('active', x === b));
  render();
});

render();
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
