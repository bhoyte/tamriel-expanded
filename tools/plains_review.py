"""Offline studio plates and terrain exception list. No external links or game data."""

from html import escape
import cv2
import numpy as np
from plains_placements import OUT, read

names = [
    "Dragon prow",
    "Four dormers",
    "Conduit well",
    "Water stair",
    "Overshot wheel",
    "Washhouse basin",
    "Golden horse",
    "Huntsman",
    "Smith",
    "Cordwainer",
    "Tailor",
]
trims = read(OUT / "trims/checks.json")
rows = read(OUT / "placements.json")["rows"]
flags = sorted(
    (i for i in rows.values() if i["corner_range_cm"] > 50),
    key=lambda i: -i["corner_range_cm"],
)
parts = []
for n, (name, mesh) in enumerate(zip(names, trims, strict=True), 1):
    path = "trims/" + mesh["id"]
    dim = " × ".join(f"{d:g}" for d in mesh["dimensions_m"])
    parts.append(f"""<article><a href="{path}.png"><img alt="{name}" width="900" height="640" src="{path}.png"></a>
    <div><small>{n:02} / {"SIGN VARIANT" if n > 7 else "TRIM"}</small><h2>{name}</h2>
    <p>{dim} m &nbsp; · &nbsp; {mesh["triangles"]:,} triangles</p>
    <footer>{mesh["pivot"]} <a href="{path}.fbx" download>FBX ↓</a></footer></div></article>""")
z = np.load(OUT / "ground.npy")
contours = []
for height in range(10, 130, 2):
    curves, _ = cv2.findContours(
        (z >= height).astype("uint8"), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
    )
    for curve in curves:
        if cv2.arcLength(curve, True) < 15:
            continue
        points = " ".join(
            f"{x},{y}" for x, y in cv2.approxPolyDP(curve, 0.86, True).reshape(-1, 2)
        )
        contours.append(
            f'<polygon points="{points}" stroke-width="{0.68 if height % 10 == 0 else 0.27}"/>'
        )
sites = []
for i in rows.values():
    x, y, _ = i["ue5_cm"]
    w, d, _ = i["dims_m"]
    fill = "#eea759" if i in flags else "#8babb0"
    label = escape(
        f"{i['district']}  ·  {i['id']}  /  {i['name']}  /  {i['corner_range_cm'] / 100:.2f} m corner range"
    )
    sites.append(f"""<rect id="site-{i["id"]}" tabindex="0" role="button" aria-label="{label}" fill="{fill}"
        transform="translate({x / 120 - 140:.3f} {300 - y / 120:.3f}) rotate({-i["yaw"]})"
        x="{-w / 2.4:.3f}" y="{-d / 2.4:.3f}" width="{w / 1.2:.3f}" height="{d / 1.2:.3f}"><title>{label}</title></rect>""")
table = []
for i in flags:
    table.append(f"""<tr><td>{i["district"]}</td><td><a href="#site-{i["id"]}">{escape(i["id"])}</a></td><td>{escape(i["name"])}</td>
      <td>{i["ue5_cm"][2] / 100:.2f}</td><td>{i["ground_cm"] / 100:.2f}</td>
      <td>{i["delta_cm"] / 100:+.2f}</td><td>{i["corner_range_cm"] / 100:.2f}</td></tr>""")
html = (
    """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plains District · Whiterun</title>
<style>
*{box-sizing:border-box}body{background:#151b1e;color:#f4ede0;max-width:1520px;margin:auto;padding:4vw;font:16px/1.5 system-ui}
header,footer,nav{display:flex;align-items:center;gap:1.6em;flex-wrap:wrap}header,footer{justify-content:space-between}
header{border-bottom:1px solid #56615d;padding-bottom:1.5em}a{color:#edc287;text-underline-offset:5px}
small,header{font:600 12px system-ui;letter-spacing:.14em;color:#dbb67d}
h1,h2,h3{font:normal clamp(3rem,6vw,6.8rem)/1.05 Georgia,serif;margin:.65em 0 .2em;letter-spacing:-.035em}
h2{font-size:2rem;margin:.2em 0}h3{font-size:3rem;margin-top:1.3em}
p{color:#bac6c7;max-width:75ch;margin:0 0 1.5em}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(335px,100%),1fr));gap:1em}
article{background:#212b30}article div{padding:1.3em}img{display:block;width:100%;height:auto}
footer{border-top:1px solid #445056;padding-top:.9em;color:#b6c1be;font-size:14px}
table{border-collapse:collapse;width:100%;font:14px system-ui;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:.7em;border-bottom:1px solid #435359}td:nth-child(-n+3),th:nth-child(-n+3){text-align:left}
th,td:last-child{color:#edc287}tr:hover{background:#26343a}td:nth-child(2){white-space:nowrap}
svg{display:block;background:#1d282c;max-height:67vh;width:100%;border:1px solid #415050}
rect{cursor:pointer;stroke:#182328;stroke-width:.55}rect.active,rect:focus,rect:hover{fill:#fff6db;stroke:#fff;outline:none}
output{display:block;padding:1em 0;color:#edc287;min-height:5em}
</style>
<header>WHITERUN &nbsp; / &nbsp; PLAINS DISTRICT<nav><a href="trims/Plains_Trims.blend">Blender source</a>
<a href="#ground">Foundation review</a></nav></header>
<h1>Oak, iron &amp; stone</h1>
<p>Seven pieces for the market and the western climb, plus four alternate trade signs. Select a studio view for the full plate. Dimensions follow X, Y and Z in metres. The wheel turns around its axle. Surface colours are provisional.</p>
<section>"""
    + "".join(parts)
    + f"""</section>
<h3 id="ground">Where the ground falls away</h3>
<p>{len(flags)} of {len(rows)} sites span more than half a metre between footprint corners. The table compares the planned Layer 4 base with the centre of the graded Layer 3 mesh. The last column shows the elevation range across the four corners. All values are in metres.</p>
<p>Amber marks the sites to check. Select a footprint or a site ID below to find it on the map.</p>
<svg viewBox="0 0 520 400" aria-label="North-up site plan">
<g stroke="#4c6061" fill="none">{"".join(contours)}</g>{"".join(sites)}
<g fill="#f0dbc0" font-size="8"><text x="14" y="21">N ↑</text><text x="14" y="380">100 m</text>
<path d="M14 387h83.333" stroke="#f0dbc0" stroke-width="2"/></g></svg>
<output aria-live="polite"></output>
<script>
function selectSite(el) {{
    if (!el || el.tagName!=='rect') return
    document.querySelector('rect.active')?.classList.remove('active')
    el.classList.add('active')
    document.querySelector('output').textContent=el.getAttribute('aria-label')
}}
for(const el of document.querySelectorAll('rect')) {{
    el.onclick=el.onfocus=()=>selectSite(el)
    el.onkeydown=e=>{{if(e.key==='Enter'||e.key===' ') {{e.preventDefault();selectSite(el)}}}}
}}
for(const a of document.querySelectorAll('tbody a')) a.onclick=e=>{{
    e.preventDefault()
    document.getElementById(a.hash.slice(1)).focus({{preventScroll:true}})
    document.querySelector('svg').scrollIntoView({{block:'center'}})
}}
selectSite(document.getElementById("site-{(flags or list(rows.values()))[0]["id"]}"))
</script>
<p><a href="placements.json">All site readings</a> &nbsp; · &nbsp; <a href="trims/checks.json">Mesh checks</a></p>
<div style="overflow:auto"><table><thead><tr><th>Ward</th><th>ID</th><th>Site</th><th>Plan</th><th>Ground</th><th>Change</th><th>Range</th>
</tr></thead><tbody>{"".join(table)}</tbody></table></div></html>"""
)
(OUT / "Plains.html").write_text(html, encoding="utf8")

# Run one of these small local scripts from the Unreal Python menu with PlainsReview open.
presets = OUT / "seasons"
presets.mkdir(exist_ok=True)
for season in ("spring", "summer", "autumn", "winter"):
    (presets / (season.title() + ".py")).write_text(
        "from pathlib import Path\nimport runpy\n"
        "tool = Path(__file__).resolve().parents[4] / 'tools/plains_season.py'\n"
        f"runpy.run_path(str(tool))['set_season']('{season}')\n",
        encoding="utf8",
    )
