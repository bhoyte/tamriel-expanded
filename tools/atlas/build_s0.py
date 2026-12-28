"""Build Riverwood Atlas page S0 (Why it exists) as one offline HTML page.

This page comes before every sheet. It reads data/founding.json, which engine/founding.py works out from
cities/riverwood/atlas/founding.yaml, so nothing on it is typed here except headings.
"""
from __future__ import annotations

import base64
import html
import json

from common import DATA_DIR, SHARED_CSS, SHEETS_DIR, sheet_nav_html

OUT_HTML = SHEETS_DIR / "S0.html"
PICTURE = DATA_DIR / "shots" / "S05_autumn.jpg"
h = lambda s: html.escape(str(s if s is not None else ""))

CSS = """
body{height:auto;min-height:100vh;overflow-y:auto;overflow-x:hidden}
.page{max-width:1120px;width:100%;margin:0 auto;padding:18px 16px 40px;display:flex;flex-direction:column;gap:30px}
.hero{position:relative;border-radius:12px;overflow:hidden;min-height:400px;display:flex;align-items:flex-end;background:#16222e center/cover no-repeat}
.hero:before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,17,22,.08) 25%,rgba(11,17,22,.93) 88%)}
.hero div{position:relative;padding:26px 28px;max-width:760px}
.hero h2{font-family:var(--serif);font-size:34px;line-height:1.18;color:#fff}
.hero p{margin-top:10px;font-size:15px;line-height:1.5;color:#d6e2ec}
section h2{font-family:var(--serif);font-size:22px;color:#fff;margin-bottom:4px}
section>p{font-size:14px;color:#a9bbca;line-height:1.5;margin-bottom:12px;max-width:760px}
.came{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}
.came article{grid-column:span 2;background:var(--card);border:1px solid var(--border);border-radius:8px;padding:14px 16px}
.came article:nth-child(-n+2){grid-column:span 3}
.came h3{font-family:var(--serif);font-size:18px;color:var(--gold);margin-bottom:5px}
.came p,.stay li,.row p{font-size:14px;line-height:1.5;color:#d6e2ec}
.stay{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:8px 28px}
.stay li{border-top:1px solid var(--border);padding-top:9px}
.row{display:grid;grid-template-columns:270px 82px 1fr;gap:6px 16px;padding:10px 0;border-top:1px solid var(--border);align-items:baseline}
.row b{font-size:14.5px;color:#fff;font-weight:600;line-height:1.4}
.mark{font-size:13.5px;font-weight:700;color:#8be3b5}
.mark.changed{color:var(--gold)}.mark.no{color:#ff9c8e}
.size{display:grid;grid-template-columns:270px 1fr;gap:4px 16px;padding:11px 0;border-top:1px solid var(--border)}
.size b{font-size:14.5px;color:#fff;font-weight:600;line-height:1.4}
.nums{font-size:14px;color:#a9bbca;font-variant-numeric:tabular-nums}
.nums strong{color:#fff;font-size:16px}
.size p{grid-column:2;font-size:14px;line-height:1.5;color:#d6e2ec}
@media(max-width:700px){
  .page{padding:10px 10px 30px;gap:26px}
  .hero{min-height:430px}.hero div{padding:18px 16px}.hero h2{font-size:27px}
  .came{grid-template-columns:1fr}.came article,.came article:nth-child(-n+2){grid-column:auto}
  .stay{grid-template-columns:1fr}
  .row{grid-template-columns:1fr auto}.row p{grid-column:1/-1}
  .size{grid-template-columns:1fr}.size p{grid-column:auto}
}
"""


def number(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:.1f}".removesuffix(".0") if abs(v) >= 1 else f"{v:.2f}"


def size(m):
    unit = "%" if m["unit"] == "%" else f" {m['unit']}"
    ours = f"<strong>{number(m['ours'])}{h(unit)}</strong> at our size"
    game = "The game has nothing to compare" if m["game"] is None else f"{'about ' if m['estimate'] else ''}{number(m['game'])}{h(unit)} in the game"
    change = ""
    if m["times_worse"]:
        t = m["times_worse"]
        change = " · better than the game" if t < 0.95 else f" · {number(t)} times worse" if t > 1.05 else " · the same"
    answer = f"<p>{h(m['answer'])}</p>" if m["answer"] else ""
    return f"<div class='size'><b>{h(m['what'])}</b><div class='nums'>{ours} · {game}{change}</div>{answer}</div>"


def build() -> None:
    d = json.loads((DATA_DIR / "founding.json").read_text(encoding="utf-8"))
    good = {r["id"]: r["ok"] for r in d["game"] + d["sizes"]}
    row = lambda name, mark, kind, text: f"<div class='row'><b>{h(name)}</b><span class='mark {kind}'>{h(mark)}</span><p>{h(text)}</p></div>"

    came = "".join(f"<article><h3>{h(r['what'])}</h3><p>{h(r['why'])}</p></article>" for r in d["came_for"])
    stay = "".join(f"<li>{h(x)}</li>" for x in d["keeps_them"])
    names = {r["id"]: r["line"] for r in d["game"]} | {r["id"]: r["what"] for r in d["sizes"]}
    never = "".join(
        row(r["what"], *(("Holds", "") if all(good[g] for g in r["guarded_by"]) else ("Broken", "no")), "Tested by: " + "; ".join(names[g][0].lower() + names[g][1:] for g in r["guarded_by"]) + ".")
        for r in d["never_break"]
    )
    game = "".join(
        row(r["line"], *(("Fails", "no") if not r["ok"] else ("Changed", "changed") if r["ours"] == "changed" else ("Works", "")), str(r["value"])[:1].upper() + str(r["value"])[1:].rstrip(".") + ".")
        for r in d["game"]
    )
    readings = "".join(
        row(f"{r['sheet']}", *(("Stay", "") if r["ok"] else ("Not read", "no") if not r["by"] else ("Leave", "no")), r["why"].rstrip(".") + ".")
        for r in d["reviews"]
    )
    unit = dict(width_m="m wide", depth_m="m deep", drawn_depth_m="m deep as drawn", speed_m_s="m a second", flow_m3s="m³ a second", basin_km2="km² of land", lake_km2="km² of lake", usual_ice_days="ice days in an ordinary winter", hard_winter_ice_days="in a hard one", height_m="m high", falls="falls", total_drop_m="m of drop", area_ha="ha", length_m="m long", floor_m="m of flat floor", wall_m="m of wall", arch_m="m widest arch", roadway_m="m roadway", usual_gap_m="m usual gap", wide_gap_m="m wide gap")
    value = lambda v: " to ".join(number(x) for x in v) if isinstance(v, list) else number(v)
    sizes = lambda r, of: ", ".join(f"{value(of[k])} {unit[k]}" for k in r["ours"])
    para = lambda t: f"<p>{h(t)}</p>" if t else ""

    def real_row(r):
        near = next((p for p in r["places"] if p["name"] == r["place"]), None)
        tag = (" <span class='mark changed'>Our own addition</span>" if r["invented"] else "") + ("" if r["ok"] else "<span class='mark no'>No real place</span>")
        match = f"<br/><strong>{h(near['name'])}:</strong> {h(sizes(r, near))}" if near else ""
        return f"<div class='size'><b>{h(r['what'])}{tag}</b><div class='nums'><strong>Ours:</strong> {h(sizes(r, r['ours']))}{match}</div>{para(' '.join(x for x in (r['invented'], r['differs']) if x))}</div>"

    real = "".join(real_row(r) for r in d["real"])
    works, changed = (sum(r["ok"] and r["ours"] == k for r in d["game"]) for k in ("works", "changed"))
    stays, read = sum(r["ok"] for r in d["reviews"]), sum(bool(r["by"]) for r in d["reviews"])
    image = base64.b64encode(PICTURE.read_bytes()).decode()

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Riverwood Atlas — Why it exists</title><style>{SHARED_CSS}{CSS}</style></head><body>
<header><div class="brand"><span class="sbadge">S0</span><div><h1>Why Riverwood exists</h1><div class="sub">This comes before every other sheet</div></div>{sheet_nav_html("S0")}</div></header>
<main class="page">
<div class="hero" style="background-image:url(data:image/jpeg;base64,{image})"><div><h2>{h(d['question'])}</h2>
<p>Every later sheet has to keep this answer true. If one breaks it, that sheet is wrong.</p></div></div>
<section><h2>What the first families saw</h2><p>The five things that made them unload the cart.</p><div class="came">{came}</div></section>
<section><h2>What makes them stay</h2><p>Good ground brings people once. These keep them through the second winter.</p><ul class="stay">{stay}</ul></section>
<section><h2>What must never break</h2><p>Without any one of these, a family has no reason to be here.</p>{never}</section>
<section><h2>If it works in the game, it works here</h2><p>{works} things you can see in the game work the same way. We changed {changed} on purpose, and say why.</p>{game}</section>
<section><h2>What our larger size does to it</h2><p>We made the land 2.75 times larger each way. People, horses and houses stay the same size, so some things get worse. Anything more than twice as bad needs an answer.</p>{''.join(size(m) for m in d['sizes'])}</section>
<section><h2>Real places this size</h2><p>Lore and the game decide what is here. Then one real place has to match every number we give it at once, within two times. {sum(r['ok'] for r in d['real'])} of {len(d['real'])} do.</p>{real}</section>
<section><h2>Would they have stayed?</h2><p>We read each sheet as a family deciding whether to unpack. {stays} of {len(d['reviews'])} say stay{'' if read == len(d['reviews']) else f', and {len(d["reviews"]) - read} are still to be read'}.</p>{readings}</section>
</main></body></html>"""
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.0f} KB) — {works} work, {changed} changed, {stays}/{len(d['reviews'])} stay")


if __name__ == "__main__":
    build()
