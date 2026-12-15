"""Build an offline concept viewer and vector planning sheet from local records."""
import base64
from decimal import Decimal
from html import escape
import json
from pathlib import Path

from climb import profile
from check_study import ROOT, check, load

DEST = ROOT/"pipeline"/"whiterun"


def district_model(city, population):
    plan = city["proposed_plan"]
    sqm = Decimal(str(plan["design_m_per_step"]))**2
    result = []
    for zone in plan["zones"]:
        p = zone["polygon"]
        area = abs(sum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1]))) * sqm/2
        w,d = zone["plot_m"]
        plots = int(area * zone["plot_share_pct"] / (100*w*d)) if w*d else 0
        capacity = int(plots * Decimal(str(zone["households_per_plot"])))
        if capacity < zone["allocated_households"]:
            raise ValueError(zone["name"]+" exceeds capacity")
        result.append(dict(zone,hectares=float(area/10000),plots=plots,capacity=capacity))
    occupancy = population["design_case"]["residents_per_household"]
    if sum(z["allocated_households"] for z in result)*occupancy != population["population"]["residents"]:
        raise ValueError("Population allocation does not balance")
    return result


def make_map(city, zones):
    plan = city["proposed_plan"]
    x0,y0 = plan["origin_game_xy"]
    step = plan["game_units_per_step"]
    points = {a["id"]:((a["xyz"][0]-x0)/step,(y0-a["xyz"][1])/step) for a in city["anchors"]}
    scale = 100/plan["design_m_per_step"]
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-125 -68 1200 1250" role="img" aria-label="Proposed district areas with measured landmarks">
    <defs>
    <pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse">
    <path d="M50 0H0V50" stroke="#b9af94" opacity=".38" fill="none"/></pattern>
    <pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(31)">
    <path d="M1 0V10" stroke="#fff" stroke-opacity=".38" stroke-width="2"/></pattern>
    <style>
    text{font-family:'Segoe UI',sans-serif;fill:#193638;font-size:21px}
    .place{paint-order:stroke;stroke:#f8f5e9;stroke-width:6;stroke-linejoin:round;font-weight:600}
    .zone{font: bold 22px 'Segoe UI',sans-serif;letter-spacing:2px;text-anchor:middle}
    .small{font-size:18px;letter-spacing:1px}
    .wall{fill:none;stroke:#263f40;stroke-linejoin:round;stroke-width:8}
    </style></defs>
    <rect x="-125" y="-68" width="1200" height="1250" fill="#f5f1e5"/>
    <rect x="-125" y="-68" width="1200" height="1250" fill="url(#grid)"/>
    <text x="-79" y="0" font-weight="bold" letter-spacing="3">WHITERUN</text>
    <text x="-79" y="35" class="small">PROPOSED LAND USE</text>
    <path d="M984 95V0l-15 36 15-11 15 11-15-36" stroke="#193638" fill="#193638" stroke-width="3"/>
    <text x="984" y="-12" text-anchor="middle">N</text>''']
    labels = [(655,184),(575,332),(382,637),(829,540),(151,850)]
    names = []
    for i,z in enumerate(zones):
        poly = " ".join(f"{x},{y}" for x,y in z["polygon"])
        svg.append(f'<g class="{"core" if z["inside_walls"] else "outskirts"}"><title>{escape(z["name"])} · {z["hectares"]:.1f} ha</title>')
        svg.append(f'<polygon points="{poly}" fill="{z["colour"]}" fill-opacity=".46" stroke="{z["colour"]}" stroke-width="3"/>')
        if not z["inside_walls"]:
            svg.append(f'<polygon points="{poly}" fill="url(#hatch)"/>')
        x,y = labels[i]
        svg.append('</g>')
        group = "core" if z["inside_walls"] else "outskirts"
        title = z["name"].upper()
        if i in (0,4):
            title = title.replace(' ',f'<tspan x="{x}" dy="25">')
            title += '</tspan>'
            y -= 20
        names.append(f'<g class="{group}"><text class="zone" x="{x}" y="{y}">{title}</text>'
                     f'<text x="{x}" y="{y+(53 if i in (0,4) else 28)}" text-anchor="middle">{z["hectares"]:.1f} ha</text></g>')
    svg.append('''<path class="wall" d="M176 578L180 425 208 284 365 195 445 65 594 12 739 41 777 125 711 213 751 325 677 454 641 545 541 622 422 749 250 690Z"/>
    <path d="M107 1082 L70 905 Q75 862 69 814 Q68 764 61 747 L31 703 13 643 -3 549 -8 496 Q-5 411 51 413 Q103 398 105 467 L106 524 Q102 570 133 570 L166 571 215 571 333 581 434 570 440 402 441 318 539 192 616 113"
     fill="none" stroke="#fff9e9" stroke-width="14" stroke-linejoin="round"/>
    <path d="M107 1082 L70 905 Q75 862 69 814 Q68 764 61 747 L31 703 13 643 -3 549 -8 496 Q-5 411 51 413 Q103 398 105 467 L106 524 Q102 570 133 570 L166 571 215 571 333 581 434 570 440 402 441 318 539 192 616 113"
     fill="none" stroke="#923f21" stroke-width="6" stroke-dasharray="14 8" stroke-linejoin="round"/>
    <path d="M70 883L213 960 378 972 609 935 863 811 1064 563" stroke="#40718b" stroke-width="5" fill="none" stroke-dasharray="5 9"/>
    <text x="407" y="996" class="small">PROPOSED OUTER ROAD</text>
    <g fill="#fdf8ea" stroke="#81391e" stroke-width="3"><rect x="165" y="739" width="35" height="50"/><rect x="174" y="750" width="17" height="28" fill="#b67345" stroke="none"/></g>
    <text x="215" y="774" class="place">Freight yard?</text>''')
    svg.extend(names)
    for key,name,dx,dy in [
            ("stable","Stables",18,-7),("bridge","Drawbridge",18,-9),("gate","Main gate",22,-50),
            ("wood_bridge","Timber bridge",-4,42),
            ("market","Market",18,6),("tree","Gildergreen",18,6),("temple","Temple",-18,0),
            ("hall","Dragonsreach",-20,6),("farm","Pelagia Farm",18,7)]:
        x,y = points[key]
        align = "middle" if key=="wood_bridge" else ("end" if dx<0 else "start")
        svg.append(f'<circle cx="{x}" cy="{y}" r="10" fill="#183437" stroke="#fff9e9" stroke-width="4"/><text class="place" x="{x+dx}" y="{y+dy}" text-anchor="{align}">{name}</text>')
    svg.append(f'''<path d="M832 1095v12h{scale:.3f}v-12" stroke="#193638" stroke-width="4" fill="none"/>
    <text x="832" y="1084" class="small">100 m · design</text>
    <text x="-83" y="1151" class="small">Dots mark game records. Boundaries, routes and scale are proposals.</text></svg>''')
    return "".join(svg)


def survey_panel(shots,plan):
    base=(ROOT/shots['scene']).parent
    stats=json.loads((ROOT/shots['survey']).read_text())
    fitted=json.loads((ROOT/shots['layout']).read_text())['totals']
    allocations=plan['fitted_case']['households_by_district']
    def photo(name):
        return 'data:image/png;base64,'+base64.b64encode((base/(name+'.png')).read_bytes()).decode()
    views=[
        ('Crossing', '14 Crossing', 'The stone passage and bridge now share the same road alignment. Move the slider to see where the water passes under the planks.'),
        ('Channel', '12 Channel', 'The deck and chains are hidden in this view. The water runs between stone abutments and through a barred arch. The location of the second arch is inferred.'),
        ('Waterline', '13 Waterline', 'Under the lowered bridge, looking west. The rocks break up the current. Flow direction and water level are design assumptions.'),
        ('Drawbridge', '09 Drawbridge', 'Looking across the lowered deck. The bridge spans a channel across the road. The stone arch below and the passage above carry different routes.'),
        ('Inbound', '11 Inbound', 'Approaching from the northern turn. The passage now lines up with the planks beyond.'),
        ('West elevation', '10 West elevation', 'The two gabled shelters sit close to the doors. The central cart ramp has a flight of steps on either side.'),
        ('Gate · Model', '03 Gate', 'The main gate faces west. Four openings sit above a shallow arch. The stone parapet rises to the right. Its two roofed shelters stand apart.'),
        ('Doors', '06 Threshold', 'The gate close-up informed the carved posts, iron straps and pair of ring pulls. The opening width and approach grade still need calibration.'),
        ('Southwest', '01 Approach', 'The main gate stands to the right of the drawbridge. Look for the stables below and the clustered roofs of Dragonsreach at the summit.'),
        ('Switchback', '04 Climb', 'Follow the timber bridge at the bottom, the turn on the left, then the raised drawbridge and the main gate at the top.'),
        ('Stable road', '05 Stable road', 'The road-level camera loses the summit behind nearby roofs. Use the raised view to introduce the skyline.'),
        ('Dragonsreach', '07 Dragonsreach', 'The central tower rises through overlapping steep gables. The roof cluster, terrace and stair are a first silhouette study.'),
        ('Market', '08 Market', 'Look west past the well and striped cloth toward the gate. Shop fronts, paving levels and the watercourse remain unresolved.'),
        ('Districts', '02 Terrace', 'The 1,247 house plots test the district envelopes. The gaps are reserved land and slopes. Continuous street access remains to be checked.')]
    if sorted(name for _,name,_ in views) != sorted(shots['native_views']):
        raise ValueError('Review gallery and shot list disagree')
    pictures=[photo(name) for _,name,_ in views]
    captions=[(('Blender · '+label),cap) for i,(label,_,cap) in enumerate(views)]
    controls=''.join(f'<button data-still="{i}" aria-pressed="{str(i==0).lower()}">{label}</button>'
                     for i,(label,_,_) in enumerate(views))
    panels=''.join(f'<figure id="still{i}" {"" if i==0 else "hidden"}><img style="width:100%;display:block" src="{src}" alt="{cap}"><figcaption class="caption"><b>{title}</b><span>{cap}</span></figcaption></figure>'
                   for i,((title,cap),src) in enumerate(zip(captions,pictures)))
    rows=''
    for f,s in zip(fitted,stats['slope_screen'][1:]):
        assert f["name"]==s["district"]
        rows+=f'<tr><td>{f["name"]}</td><td>{s["below15"]}%</td><td>{f["plots"]}</td><td>{f["target"]}</td><td>{allocations[f["name"]]}</td></tr>'
    return f'''<div class="actions" style="margin:0 0 18px">{controls}</div>{panels}
    <div id="compareDeck" style="margin:-15px 0 32px">
    <label for="deckSplit"><b>Look under the bridge</b> &nbsp; Slide right to remove the deck and chains.</label>
    <input style="width:100%" type="range" id="deckSplit" min="0" max="100" value="0">
    </div>
    <script>
    const deckSplit=document.getElementById('deckSplit'), crossingView=document.querySelector('#still0 img');
    const deckFrame=document.createElement('div');
    deckFrame.style.position='relative';
    crossingView.before(deckFrame);
    const cutawayView=document.querySelector('#still1 img').cloneNode();
    cutawayView.alt='';
    cutawayView.style.cssText='display:block;position:absolute;inset:0;width:100%;height:100%;clip-path:inset(0 100% 0 0)';
    const edge=document.createElement('div');
    edge.style.cssText='position:absolute;top:0;bottom:0;width:2px;background:#fff8e7;pointer-events:none;display:none';
    deckFrame.append(crossingView,cutawayView,edge);
    deckSplit.oninput=()=>{{
      cutawayView.style.clipPath='inset(0 '+(100-deckSplit.value)+'% 0 0)';
      edge.style.left=deckSplit.value+'%';
      edge.style.display=deckSplit.value>0&&deckSplit.value<100?'block':'none';
      deckSplit.setAttribute('aria-valuetext',deckSplit.value+'% of the channel view revealed');
    }};
    document.querySelectorAll('[data-still]').forEach(b=>b.onclick=()=>{{
    document.getElementById('compareDeck').hidden=b.dataset.still!=='0';
    deckSplit.value=0;
    deckSplit.oninput();
    document.querySelectorAll('[data-still]').forEach(t=>{{
    t.setAttribute('aria-pressed',t===b);
    document.getElementById('still'+t.dataset.still).hidden=t!==b;
    }})}})</script>
    <section><div class="eyebrow">Survey revision &nbsp; / &nbsp; Two crossings</div>
    <h2>What the climb changes</h2>
    <div class="grid"><div>
    <p>The road passes west of the stables, crosses a timber bridge, doubles back over the drawbridge and turns east to enter Whiterun. In this model the journey from the stable turn to the gate covers <b>{stats["approach_m"]} m</b> on plan and gains <b>{stats["rise_m"]} m</b>. The smaller crossing and long northern bend were missing from the early concept.</p>
    <p class="note">Distances describe a proposed alignment through game road records. The design stretches the landscape differently across and up, using 0.055 m per game unit horizontally and 0.032 m vertically. The bridge decks and road grades are designed.</p>
    </div><div><table><thead><tr><th>District</th><th>≤15%¹</th><th>Plots</th><th>First²</th><th>Revised²</th></tr></thead>
    <tbody>{rows}</tbody><tfoot><tr><td>Total</td><td></td><td>1,247</td><td>2,000</td><td>2,000</td></tr></tfoot></table>
    <p class="note">¹ Share of sampled exterior ground at or below a 15% slope before grading. ² Households, assuming five residents each.</p></div></div>
    <p style="margin-top:22px">The first plot layout fits 387 two-household plots in Plains. Moving 26 households to the lower town would require 200 of its 436 plots to accommodate two households. That brings the proposed population outside the wall to <b>3,630</b>. Floor area, access and earthworks still need verification.</p>
    {profile((ROOT/shots['survey']).parent,stats)}
    <details><summary>How the plot test works</summary><p>Rows follow local district orientations. Each pair of rows leaves a six-metre lane. The test reserves space near the main roads, market, temple, tree, stable and works yard. It excludes plots with an average grade above 25% or relief of 6 m or more, sampled at 15 points. The search tries different alignments and stops adding plots at the original target. A more efficient street plan may fit more.</p></details>
    </section>'''


def main():
    check()
    city,plan,shots = map(load,("city_manifest","urban_plan","shot_list"))
    zones = district_model(city,plan)
    svg = make_map(city,zones)
    (DEST/"Plan.svg").write_text(svg,encoding="utf-8")
    sheet = Path(__file__).with_name("whiterun.html").read_text(encoding="utf-8")
    sheet = sheet.replace("@survey@",survey_panel(shots,plan))
    for field in ["output","comparison"]:
        source = ROOT/shots["shots"][0][field]
        sheet = sheet.replace("@"+field+"@",base64.b64encode(source.read_bytes()).decode())
    sheet = sheet.replace("@map@",svg).replace("@zones@",json.dumps(zones)).replace("@plan@",json.dumps(plan))
    (ROOT/shots["viewer"]).write_text(sheet,encoding="utf-8")
    print("Land area",sum(z["hectares"] for z in zones),"ha")
    print("Households",[(z["name"],z["capacity"]) for z in zones])


if __name__ == "__main__":
    main()
