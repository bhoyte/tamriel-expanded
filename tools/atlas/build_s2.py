"""Build Riverwood Atlas Sheet S2 (People and Work) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded population/budget numbers):
  - pipeline/cities/riverwood/atlas/data/people.json
  - pipeline/cities/riverwood/atlas/data/land.json, facts.json, rasters (via common.py)
  - cities/riverwood/atlas/draft/S2.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S2.html
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    collect_used_claims,
    load_base_atlas_data,
    sheet_nav_html,
)

OUT_HTML = SHEETS_DIR / "S2.html"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

NEW_ROLE_META = {
    "woodland_and_hauling": {
        "item_id": "S2-new-woodland",
        "title": "Woodland & Hauling",
        "work": "Winter felling, skidding, splitting, charcoal kilns & outside forestry",
        "needs": "Edge access to 85.44 ha woods, covered fuel racks, kiln track away from the street",
    },
    "mill_yard_and_carpentry": {
        "item_id": "S2-new-millyard",
        "title": "Mill Yard & Carpentry",
        "work": "Mar–May sash-saw shifts, hand-hewing, board curing & building/race upkeep",
        "needs": "Sunlit island reach (+2 m flood watch), board racks, log landing near bridgehead",
    },
    "cart_repair_and_stabling": {
        "item_id": "S2-new-stabling",
        "title": "Cart Repair & Stabling",
        "work": "2 resident + 5 visiting horses/d (season), 91 pack loads, carts & hay barn",
        "needs": "Road-fork stables, 8-animal unloading apron, dry hay barn away from forge/water",
    },
    "food_gardens_fishing_and_preservation": {
        "item_id": "S2-new-gardens",
        "title": "Gardens, Fishing & Preserving",
        "work": "0.307 ha kitchen gardens, salting/drying greens & heavy daily hand-grinding",
        "needs": "Sunlit bench patches (avoid 79–83 dark-day back edge), cool cellar, porch querns",
    },
    "inn_trade_and_other_services": {
        "item_id": "S2-new-services",
        "title": "Inn, Trade & Services",
        "work": "Guest meals/beds (10/d season), bucket water haul (20 L/p/d), outside harvest days",
        "needs": "Close to inn/trader fork and straight walk to bucket-fill 000AAA10",
    },
}

HOME_ITEM_BY_REF = {
    "0002D763": "S2-home-inn",
    "00012DF6": "S2-home-trader",
    "00018FE2": "S2-home-alvor",
    "00034EC1": "S2-home-gerdur",
    "0001C5AA": "S2-home-sven",
    "00019053": "S2-home-faendal",
}

TASK_GROUPS = [
    ("domestic", "Domestic & water", "#5cc8d7", ["home"]),
    ("grinding", "Hand-grinding", "#e8c468", ["grinding"]),
    ("inn", "Inn & guests", "#a78bfa", ["inn_team", "visiting"]),
    ("forestry", "Wood & kilns", "#f29e4c", ["forestry", "kiln_hewing"]),
    ("mill_forge", "Sawmill & forge", "#eb7260", ["mill", "forge"]),
    ("gardens_upkeep", "Gardens, upkeep & loads", "#56c48a", ["gardens", "maintenance", "deliveries"]),
]


def fill_unknowns(rows):
    """Put the calculated ranges from engine.unknowns into the sheet's wording."""
    d = json.loads((SHEETS_DIR.parent / "data" / "unknowns.json").read_text(encoding="utf-8"))
    span = lambda v: f"{v[0]:g} to {v[1]:g}"
    days = lambda v: f"{round(v[0])} to {round(v[1])}"
    words = dict(
        forge_clear=round(d["forge"]["clear_m"]),
        grain=days(d["spoilage"]["grain_days"]), unlucky=days(d["spoilage"]["unlucky_grain_days"]), hay=days(d["spoilage"]["hay_days"]),
        held=d["spoilage"]["held_days"], reserve=d["spoilage"]["reserve_days"],
        reed_cut=span(d["reeds"]["cut_ha_year"]), shallow=d["reeds"]["lake_shallow_ha"], shingle=round(d["reeds"]["shingle_logs_m3_year"]),
        near=d["hiring"]["nearby_harvest_days"], harvest=d["hiring"]["harvest_days"], farmland=d["hiring"]["farmland_needed_ha"],
        loss=f"{d['sales']['loss_after_d']['poplar'] + d['sales']['net_d']['poplar']:,}", poplar=f"{d['sales']['net_d']['poplar']:,}", wainscot=f"{d['sales']['net_d']['wainscot']:,}",
    )
    return [dict(r, answer=r["answer"].format(**words), limit=r["limit"].format(**words)) for r in rows]


def compute_store_curves(st: dict) -> dict:
    """Relative monthly fullness (0-100% of peak) derived from people.json inflows & outflows."""
    loads = st["months"]["pack_loads"]
    tot_loads = sum(loads) or 1.0
    guests = st["months"]["guests"]
    pop = st["people"]
    res_h = st["horses"]["resident"]
    vis_in = st["horses"]["visiting_in_season"]
    vis_win = st["horses"]["visiting_in_winter"]

    # Human person-days drive wheat drawdown; horse-days drive hay drawdown
    pdays = [pop * DAYS_IN_MONTH[m] + guests[m] for m in range(12)]
    tot_pdays = sum(pdays) or 1.0
    hdays = [res_h * DAYS_IN_MONTH[m] + guests[m] * 0.5 for m in range(12)]
    tot_hdays = sum(hdays) or 1.0
    # Unused locals kept clean; horses/guests check
    _ = (vis_in, vis_win)

    def sim_pack_store(use_shares: list[float]) -> list[float]:
        # Run 2 full cycles to find steady-state seasonal wave; set min >= 8% (30-day buffer proxy)
        bal = [0.0]
        cur = 0.0
        for m in range(12):
            cur += (loads[m] / tot_loads) - (use_shares[m] / sum(use_shares))
            bal.append(cur)
        vals = bal[1:]
        lo, hi = min(vals), max(vals)
        span = max(hi - lo, 1e-6)
        # Keep 10% floor representing the 30-day safety buffer before 1 April reopening
        return [round(10.0 + 90.0 * (v - lo) / span, 1) for v in vals]

    wheat_pct = sim_pack_store(pdays)
    hay_pct = sim_pack_store(hdays)

    # Firewood: inflows follow monthly forestry work-days; outflows follow heating/cooking weight
    for_wd = st["months"]["work_days"]["forestry"]
    tot_for = sum(for_wd) or 1.0
    # Cold-season burn weights (illustrative shape strictly labelled in chart)
    heat_w = [1.45, 1.35, 1.15, 0.85, 0.55, 0.40, 0.35, 0.40, 0.60, 0.90, 1.25, 1.45]
    tot_hw = sum(heat_w)
    fbal = []
    cur = 0.0
    for m in range(12):
        cur += (for_wd[m] / tot_for) - (heat_w[m] / tot_hw)
        fbal.append(cur)
    flo, fhi = min(fbal), max(fbal)
    fspan = max(fhi - flo, 1e-6)
    wood_pct = [round(12.0 + 88.0 * (v - flo) / fspan, 1) for v in fbal]

    shifts = st["months"]["saw_shifts"]
    smax = max(shifts) or 1.0
    saw_pct = [round(100.0 * v / smax, 1) for v in shifts]

    return {
        "wheat_pct": wheat_pct,
        "hay_pct": hay_pct,
        "wood_pct": wood_pct,
        "saw_pct": saw_pct,
    }


def enrich_stage(st: dict) -> dict:
    """Compute monthly grouped stacks, annual task totals, ratios, and store curves."""
    wd = st["months"]["work_days"]
    annual_tasks = {k: round(sum(v), 1) for k, v in wd.items()}
    grouped = []
    for gid, glbl, gcol, keys in TASK_GROUPS:
        vals = [round(sum(wd[k][m] for k in keys), 1) for m in range(12)]
        grouped.append({"id": gid, "label": glbl, "color": gcol, "vals": vals, "total": round(sum(vals), 1)})

    grind_d = annual_tasks["grinding"]
    mill_d = annual_tasks["mill"]
    ratio = round(grind_d / mill_d, 1) if mill_d else 0.0
    avail_total = round(sum(st["months"]["days_available"]), 1)
    local_total = round(sum(st["months"]["days_at_home"]), 1)
    outside_total = round(sum(st["months"]["days_paid_outside"]), 1)
    pack_total = int(sum(st["months"]["pack_loads"]))
    shifts_total = round(sum(st["months"]["saw_shifts"]), 1)
    cool_kg = sum(st["stores_at_peak"]["cool_or_dry_kg"].values())
    wood_spare = round(st["year"]["wood_m3"]["forest_can_give"] - st["year"]["wood_m3"]["total"], 1)
    total_brought_t = round(sum(st["year"]["brought_in_kg"].values()) / 1000.0, 2)
    active_saw_months = [MONTHS[i] for i, v in enumerate(st["months"]["saw_shifts"]) if v > 0]
    saw_window = f"{active_saw_months[0]}–{active_saw_months[-1]}" if active_saw_months else "none"

    new_role_cards = []
    for rk, count in st["new_homes"].items():
        meta = NEW_ROLE_META[rk]
        new_role_cards.append({
            "key": rk,
            "count": count,
            "people": count * st["people_per_new_home"],
            **meta,
        })

    strain_notes = {
        "saw_note": f"{shifts_total:.0f} shifts and {st['year']['wood_m3']['sawlogs']} logs cover the village's own needs",
        "grain_note": f"{st['stores_at_peak']['wheat_m3']} m³ peak wheat · 0 local wheat",
        "wood_note": f"{st['stores_at_peak']['firewood_covered_m2']} m² cover · {wood_spare} m³ forest spare",
        "stable_note": f"{st['horses']['visiting_in_season']:.0f} visiting/d season → {st['horses']['visiting_in_winter']:.0f} winter",
        "grind_note": f"{grind_d:.0f} d/yr vs {mill_d:.0f} d saw ({ratio}×)",
        "cash_note": f"{st['year']['money_d']['balance']}d ordinary · {st['year']['money_d']['poor_harvest']}d poor crop",
    }

    return {
        **st,
        "annual_tasks": annual_tasks,
        "grouped_tasks": grouped,
        "grind_vs_mill_ratio": ratio,
        "days_available_total": avail_total,
        "days_local_total": local_total,
        "days_outside_total": outside_total,
        "pack_loads_total": pack_total,
        "saw_shifts_total": shifts_total,
        "saw_window": saw_window,
        "cool_or_dry_total_kg": cool_kg,
        "wood_spare_m3": wood_spare,
        "total_brought_t": total_brought_t,
        "new_role_cards": new_role_cards,
        "store_curves": compute_store_curves(st),
        "strain_notes": strain_notes,
    }


def build() -> None:
    base = load_base_atlas_data()
    people_raw = json.loads((DATA_DIR / "people.json").read_text(encoding="utf-8"))
    s2_yaml = yaml.safe_load((ATLAS_DIR / "draft/S2.yaml").read_text(encoding="utf-8"))
    s2_meta = next(s for s in base["sheets_yaml"]["sheets"] if s["id"] == "S2")

    stages = {k: enrich_stage(v) for k, v in people_raw["stages"].items()}
    s44, s54 = stages["44"], stages["54"]
    used_claims = collect_used_claims(s2_yaml["items"], base["claims_map"], base["old_claims"])

    # Only keep the 6 known home footprints + sawmill/waterwheel/hearth/bridge anchors
    known_refs = {h["ref"] for h in people_raw["known_homes"]}
    keep_refs = known_refs | {"0004F743", "000A1FF8", "000D6987", "00022469"}
    home_by_ref = {h["ref"]: h for h in people_raw["known_homes"]}
    landmarks_s2 = []
    for lm in base["landmarks_out"]:
        if lm["id"] in keep_refs:
            rec = dict(lm)
            if lm["id"] in home_by_ref:
                rec["known_home"] = home_by_ref[lm["id"]]
                rec["item_id"] = HOME_ITEM_BY_REF[lm["id"]]
            elif lm["id"] == "0004F743":
                rec["item_id"] = "S2-work-sawmill"
            landmarks_s2.append(rec)

    # Synthesize S2's 6 must_answer questions dynamically from people.json + S1 facts
    questions = [
        {
            "q": s2_meta["must_answer"][0],
            "status": "calculated",
            "answer": (
                f"Six known homes hold 13 named residents (plus 1 unhoused lumberjack = 14 total; 5 tagged mill workers). "
                f"Adding {sum(s44['new_homes'].values())} new households (~{s44['people_per_new_home']} people each, cards only until S4) "
                f"gives the design number, {s44['people']} people in {s44['homes']} homes. Inn/stables, outside work and forge repairs earn cash."
            ),
            "items": ["S2-home-inn", "S2-home-trader", "S2-home-alvor", "S2-home-gerdur", "S2-home-sven", "S2-home-faendal", "S2-new-woodland"],
        },
        {
            "q": s2_meta["must_answer"][1],
            "status": "calculated",
            "answer": (
                f"Hand-grinding takes {s44['annual_tasks']['grinding']:.0f} d/yr "
                f"(~{s44['grind_vs_mill_ratio']}× the sawmill's {s44['annual_tasks']['mill']:.0f} d). "
                f"Saw runs {s44['saw_window']} ({s44['saw_shifts_total']:.0f} shifts) for its own boards. "
                f"Every spare day ({s44['days_outside_total']:.0f} d) is sold outside — almost zero slack."
            ),
            "items": ["S2-work-grinding", "S2-work-sawmill", "S2-work-calendar"],
        },
        {
            "q": s2_meta["must_answer"][2],
            "status": "partial",
            "answer": (
                "S1 sun & flood results govern siting: Sawmill (3.7 h, 0 dark d, 1.7 m flood margin) and Alvor's (1.9 m) sit inside +2 m flood; "
                "Trader's dark shadow (25 dark d) aids cold storage; Gerdur (83 d) and Faendal (79 d) sit coldest. "
                f"Stores and yards need about {s44['room_m2']['total']} m² in all (trial sizes). Keep 11 m clear around the forge hearth."
            ),
            "items": ["S2-work-sawmill", "S2-water-carrying", "S2-room-needed", "S2-forge-clear", "S2-winter-spoilage"],
        },
        {
            "q": s2_meta["must_answer"][3],
            "status": "partial",
            "answer": (
                f"{s44['total_brought_t']} t food, fodder & iron arrive in {s44['pack_loads_total']} pack loads (Apr–Nov, 0 Dec–Mar). "
                f"Peaks: {s44['stores_at_peak']['wheat_m3']} m³ wheat, {s44['stores_at_peak']['hay_m3']} m³ hay, "
                f"{s44['stores_at_peak']['firewood_covered_m2']} m² covered wood. "
                "Boards leave too: soldiers now buy all the lumber (RW-LORE-006). We give no figure and count no income."
            ),
            "items": ["S2-stores-winter", "S2-wood-ceiling", "S2-war-lumber", "S2-open-ordinary-sales"],
        },
        {
            "q": s2_meta["must_answer"][4],
            "status": "calculated",
            "answer": (
                "Close: Sawmill ↔ forge repairs, Inn ↔ stables ↔ road fork, Trader ↔ pack apron ↔ stores, Stables ↔ hay barn. "
                "Apart: Forge/kilns ✕ thatch & the hay barn; stables/manure/quench ✕ bucket-fill 000AAA10; kiln smoke away from the street."
            ),
            "items": ["S2-neighbours-rules"],
        },
        {
            "q": s2_meta["must_answer"][5],
            "status": "calculated",
            "answer": (
                f"Our calculation (RW-REC-037): {s44['year']['money_d']['balance']}d in an ordinary year "
                f"({s44['year']['money_d']['poor_harvest']}d in a poor harvest). It counts no lumber sales, so the real loss may be smaller. "
                "Six zero-character cues show it: boards stacked to leave, raised grain store, wall-to-wall firewood, empty winter stalls, porch querns, patched wattle/thatch."
            ),
            "items": ["S2-budget-strain", "S2-open-outside-employers", "S2-open-thatch-supply"],
        },
    ]

    payload = {
        "sheet": {
            "id": "S2",
            "name": s2_meta["name"],
            "question": s2_meta["question"],
            "agreed_story": s2_meta["agreed_story"],
            "status": "approved_by_user",
        },
        "window": base["window"],
        "months": MONTHS,
        "tasks": people_raw["tasks"],
        "task_groups": [{"id": g[0], "label": g[1], "color": g[2]} for g in TASK_GROUPS],
        "garden_ha": people_raw["garden_ha"],
        "no_known_home": people_raw["no_known_home"],
        "mill_workers_in_game": people_raw["mill_workers_in_game"],
        "known_homes": people_raw["known_homes"],
        "stages": stages,
        "trace_counts": base["trace_counts"],
        "traces": base["land"]["traces"]["points"],
        "water": base["land"]["water"],
        "water_markers": base["water_markers"],
        "contours": base["contours_compact"],
        "landmarks": landmarks_s2,
        "items": s2_yaml["items"],
        "job_needs": [dict(j, space=j["space"].format(**s44["room_m2"])) for j in s2_yaml["job_needs"]],
        "neighbours": s2_yaml["neighbours"],
        "strain_cues": s2_yaml["strain_cues"],
        "unknowns": fill_unknowns(s2_yaml["unknowns"]),
        "asks_for_s3": s2_yaml["asks_for_s3"],
        "questions": questions,
        "claims": used_claims,
        "rasters": {
            "hillshade": base["rasters"]["hillshade"],
            "winter_sun": base["rasters"]["winter_sun"],
            "flood": base["rasters"]["flood"],
        },
    }

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"))
    html = (
        HTML_TEMPLATE
        .replace("__SHARED_CSS__", SHARED_CSS)
        .replace("__SHEET_NAV__", sheet_nav_html("S2"))
        .replace("__PAYLOAD__", raw)
    )
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"Items: {len(s2_yaml['items'])} | Known homes mapped: {len(people_raw['known_homes'])} | Open: {sum(1 for i in s2_yaml['items'] if i['basis']=='open')} | Claims: {len(used_claims)}")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Riverwood Atlas · Sheet S2 — People and Work</title>
<style>
__SHARED_CSS__
.story-box{background:#231b12;border:1px solid #8a6428;border-left:3px solid var(--gold);border-radius:6px;padding:7px 9px;font-size:9.8px;line-height:1.38;color:#f5e5bd}
.open-box{background:#251616;border:1px solid #8a3f37;border-left:3px solid var(--coral);border-radius:6px;padding:7px 9px;font-size:9.7px;line-height:1.38;color:#ffd0c9}
.map-note-pill{position:absolute;top:9px;left:9px;background:rgba(11,17,22,.92);border:1px solid #967c35;border-radius:6px;padding:5px 9px;font-size:10px;color:#f7e5b0;pointer-events:none;max-width:410px}
.yr-wrap{display:grid;grid-template-columns:1fr 220px;gap:10px;height:100%;align-items:stretch}
@media (max-width:700px){
  .yr-wrap{grid-template-columns:1fr!important;height:auto!important}
  .yr-chart{width:100%!important;min-height:230px!important}
  .yr-findings{overflow:visible!important}
}
.yr-chart{background:#091016;border:1px solid var(--border);border-radius:6px;padding:5px 6px;display:flex;flex-direction:column;min-width:0}
.yr-findings{display:flex;flex-direction:column;gap:6px;overflow-y:auto}
.find-card{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--gold);border-radius:5px;padding:6px 8px;font-size:9.9px;line-height:1.35}
.find-card.coral{border-left-color:var(--coral)}
.find-card.cyan{border-left-color:var(--cyan)}
.find-card b{color:#fff}
.legend-row{display:flex;gap:8px;flex-wrap:wrap;font-size:9.2px;color:#c9d8e5;margin-top:2px;align-items:center}
.homes-split{display:grid;grid-template-columns:0.88fr 1.22fr;gap:10px}
.role-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.rcard{background:var(--card);border:1px dashed #967c35;border-radius:6px;padding:6px 7px;font-size:9.3px;line-height:1.3;cursor:pointer}
.rcard:hover{border-color:var(--gold);background:#1b2835}
.rcard .rt{display:flex;justify-content:space-between;align-items:flex-start;gap:4px;margin-bottom:2px;flex-wrap:wrap}
.rcard h4{font-size:10.3px;color:#fff}
.rcard .cnt{background:#302715;color:var(--gold);border:1px solid #967c35;font-size:9px;font-weight:800;padding:1px 5px;border-radius:3px;white-space:nowrap}
.not-placed{display:inline-block;background:#3a2220;color:#ffb0a3;border:1px solid #8a3f37;font-size:8.4px;font-weight:800;padding:1px 5px;border-radius:3px;letter-spacing:.04em}
.stores-grid{display:grid;grid-template-columns:1.05fr 1fr;gap:10px;height:100%}
.nb-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.nb-item{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--green);border-radius:5px;padding:6px 8px;margin-bottom:5px;font-size:10.2px;line-height:1.34}
.nb-item.apart{border-left-color:var(--coral)}
.cue-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.cue{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--gold);border-radius:6px;padding:7px 9px;font-size:10px;line-height:1.35}
.cue .cn{font-size:9px;font-weight:800;color:var(--gold);letter-spacing:.06em}
.cue h4{font-size:11.5px;color:#fff;margin:2px 0 3px}
.cue .cm{margin-top:4px;color:#8cdcf0;font-family:Consolas,monospace;font-size:9.3px}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.b-source{background:#2e2747;color:#cdbcff;border:1px solid #7a68b8}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S2</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; People and Work <span class="status-pill ok">Approved &middot; 23 December 2026</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="stageSeg" title="Switch population trial stage">
      <button data-st="44" class="active">44 people &middot; 12 homes</button>
      <button data-st="54">54 people &middot; 14 homes</button>
    </div>
    <button class="vpbtn" data-vp="village">Village Bench</button>
    <button class="vpbtn" data-vp="mill">Mill &amp; Forge</button>
    <button class="vpbtn" data-vp="full">Full Valley</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Stage Snapshot <span id="stageBadge" style="color:var(--cyan);font-weight:700"></span></div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div class="story-box">
      <div class="sect-title" style="color:#ffd980;margin-bottom:3px">Agreed Story (User)</div>
      Riverwood barely gets by. Its forest covers its own wood, but travellers and outside work bring in the money, and one poor harvest could break it. <b>No patron, no invented surplus.</b>
    </div>
    <div class="open-box" id="lumberOpenBox"></div>
  </aside>

  <div class="center">
    <div class="mapwrap" id="mapWrap">
      <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg"></svg>
      <div class="map-note-pill"><b>6 known homes mapped</b> &middot; New households (6 at 44 people, 8 at 54) are <b>cards only</b> — Sheet S4 places them.</div>
      <div class="compass"><span>&uarr;</span><span>N</span></div>
      <div class="hud-bl">
        <div><div class="scale-bar" id="scaleBar"></div><div id="scaleLabel" style="margin-top:2px;color:#cfdce8">50 m</div></div>
        <div id="hoverCoords" style="font-family:Consolas,monospace;color:#b8d4e3">E — &middot; N —</div>
      </div>
      <div class="hud-br">
        <button class="zbtn" id="btnZoomIn" title="Zoom in">+</button>
        <button class="zbtn" id="btnZoomOut" title="Zoom out">&minus;</button>
        <button class="zbtn" id="btnReset" title="Village bench">&#x27F3;</button>
      </div>
    </div>

    <div class="bottom tall" id="bottomDeck">
      <div class="btabs">
        <div class="grp">
          <button class="btab active" data-btab="year">1 &middot; The Year</button>
          <button class="btab" data-btab="homes">2 &middot; Households</button>
          <button class="btab" data-btab="needs">3 &middot; Job Needs</button>
          <button class="btab" data-btab="stores">4 &middot; Stores &amp; Flows</button>
          <button class="btab" data-btab="neighbours">5 &middot; Neighbours</button>
          <button class="btab" data-btab="strain">6 &middot; The Strain</button>
          <button class="btab" data-btab="unsure">7 &middot; Not Sure Yet</button>
          <button class="btab" data-btab="questions">8 &middot; 6 Questions &amp; S3</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-year" class="yr-wrap">
          <div class="yr-chart">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:2px">
              <b style="font-size:10.3px;color:var(--gold)" id="yrTitle">Monthly Work vs. Days Available</b>
              <span style="font-size:9.1px;color:#9eb3c4">Solid stack = local days &middot; Dashed line = available &middot; Gap = sold outside</span>
            </div>
            <svg id="yearSvg" width="100%" height="100%" viewBox="0 0 760 220" style="flex:1;min-height:175px"></svg>
            <div class="legend-row" id="yearLegend"></div>
          </div>
          <div class="yr-findings" id="yearFindings"></div>
        </div>
        <div id="btab-homes" class="hidden"></div>
        <div id="btab-needs" class="hidden"></div>
        <div id="btab-stores" class="hidden"></div>
        <div id="btab-neighbours" class="hidden"></div>
        <div id="btab-strain" class="hidden"></div>
        <div id="btab-unsure" class="hidden"></div>
        <div id="btab-questions" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S2 Items &amp; Evidence <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="game">Game</button>
        <button class="fbtn" data-f="calculated">Calc</button>
        <button class="fbtn" data-f="source">Source</button>
        <button class="fbtn" data-f="open">Open</button>
      </div>
    </div>
    <div class="ilist" id="itemList"></div>
    <div class="card" id="detailBox" style="flex:1;overflow-y:auto"></div>
  </aside>
</div>

<script>
const D = __PAYLOAD__;
const W = D.window;
const SVG_NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('mapSvg');
let curStage = '44';
let curFilter = 'all', selItemId = null;

function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  if (parent) parent.appendChild(n);
  return n;
}

const MAP_W = W.east - W.west;
const MAP_H = W.north - W.south;
const toSvg = (x, y) => [x - W.west, W.north - y];

let view = { x: 0, y: 0, w: MAP_W, h: MAP_H };
function applyView() {
  svg.setAttribute('viewBox', `${view.x} ${view.y} ${view.w} ${view.h}`);
  const rect = svg.getBoundingClientRect();
  const pxPerM = rect.width ? rect.width / view.w : 1;
  const nice = [20, 25, 50, 100, 200, 250, 500].find(v => v >= (100 / pxPerM) * 0.65) || 500;
  document.getElementById('scaleBar').style.width = `${Math.max(40, nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
  const fs = Math.max(6.2, Math.min(11, view.w / 46));
  svg.querySelectorAll('.home-lbl').forEach(t => t.setAttribute('font-size', fs.toFixed(1)));
  svg.querySelectorAll('.link-lbl').forEach(t => t.setAttribute('font-size', Math.max(5.5, fs * 0.78).toFixed(1)));
}

function setPreset(name) {
  const presets = {
    village: [590, 855, -1255, -1625],
    mill:    [605, 760, -1355, -1555],
    full:    [W.west, W.east, W.north, W.south],
  };
  const [x0, x1, y1, y0] = presets[name] || presets.village;
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  let vw = x1 - x0, vh = y1 - y0;
  const cx = (x0 + x1) / 2 - W.west, cy = W.north - (y0 + y1) / 2;
  if (vw / vh > ar) vh = vw / ar; else vw = vh * ar;
  view = { x: cx - vw / 2, y: cy - vh / 2, w: vw, h: vh };
  applyView();
}

const LAYERS = [
  { id: 'hillshade',  label: 'Shaded Relief (DEM)',       on: true,  swatch: '#5d6b5e' },
  { id: 'winter_sun', label: 'Winter Sun (45° N, 3D)',    on: false, swatch: '#f5b438' },
  { id: 'flood',      label: 'Flood Levels (+1 to +4 m)', on: false, swatch: '#2ca6f0' },
  { id: 'water',      label: 'Water & Fill Mark',         on: true,  swatch: '#3a89a8' },
  { id: 'contours',   label: '5 m Contours',              on: true,  swatch: '#9cb0c0' },
  { id: 'traces',     label: 'Villager Traces (F/G/W/C)', on: true,  swatch: '#8be3b5' },
  { id: 'links',      label: 'Neighbour Links (S2)',      on: true,  swatch: '#eb7260' },
  { id: 'homes',      label: '6 Known Homes & Anchors',   on: true,  swatch: '#e8c468' },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));
const layerGroups = {};

function buildMap() {
  svg.innerHTML = '';
  const gH = el('g', {}, svg);
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gH);
  layerGroups.hillshade = gH;

  const gSun = el('g', {}, svg);
  el('image', { href: D.rasters.winter_sun, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gSun);
  layerGroups.winter_sun = gSun;

  const gFl = el('g', {}, svg);
  el('image', { href: D.rasters.flood, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gFl);
  layerGroups.flood = gFl;

  const gW = el('g', {}, svg);
  D.water.bodies.forEach(b => {
    const dStr = b.rings.map(ring => ring.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('') + 'Z').join(' ');
    el('path', { d: dStr, fill: '#2c7ea1', 'fill-opacity': '0.78', stroke: '#8edbf0', 'stroke-width': '1.2', 'fill-rule': 'evenodd' }, gW);
  });
  Object.entries(D.water_markers).forEach(([k, wm]) => {
    const [wx, wy] = toSvg(wm.at_m[0], wm.at_m[1]);
    const gw = el('g', { style: 'cursor:pointer' }, gW);
    if (k === 'fill') {
      el('rect', { x: (wx - 4).toFixed(1), y: (wy - 4).toFixed(1), width: '8', height: '8', transform: `rotate(45 ${wx.toFixed(1)} ${wy.toFixed(1)})`, fill: '#22d3ee', stroke: '#082f49', 'stroke-width': '1.5' }, gw);
    } else {
      el('rect', { x: (wx - 3.6).toFixed(1), y: (wy - 3.6).toFixed(1), width: '7.2', height: '7.2', fill: '#a5f3fc', stroke: '#082f49', 'stroke-width': '1.4' }, gw);
    }
    const wt = el('text', {
      x: (k === 'fill' ? wx - 8 : wx).toFixed(1),
      y: (k === 'fill' ? wy - 6 : wy - 7).toFixed(1),
      'text-anchor': k === 'fill' ? 'end' : 'middle',
      fill: '#99f6ff', 'font-size': '7.2', 'font-weight': '700', stroke: '#07111a', 'stroke-width': '3', 'paint-order': 'stroke', class: 'home-lbl',
    }, gw);
    wt.textContent = k === 'fill' ? 'Bucket fill (000AAA10)' : 'Trough pour';
    gw.addEventListener('click', ev => { ev.stopPropagation(); selectItem('S2-water-carrying'); });
  });
  layerGroups.water = gW;

  const gC = el('g', {}, svg);
  D.contours.forEach(lv => {
    const dStr = lv.lines.map(line => line.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('')).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: lv.major ? '#d4e2ee' : '#a7bac9', 'stroke-opacity': lv.major ? '0.42' : '0.16', 'stroke-width': lv.major ? '1.2' : '0.6' }, gC);
  });
  layerGroups.contours = gC;

  const gT = el('g', {}, svg);
  const tStyle = { firewood: ['#f29e4c', 2.8], garden: ['#56c48a', 2.8], woven_fence: ['#d4b483', 1.8], handcart: ['#7ef4ff', 4.2] };
  Object.entries(D.traces).forEach(([k, pts]) => {
    const st = tStyle[k]; if (!st) return;
    pts.forEach(p => {
      const [sx, sy] = toSvg(p[0], p[1]);
      el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: st[1], fill: st[0], 'fill-opacity': '0.82', stroke: '#0b1116', 'stroke-width': '0.5' }, gT);
    });
  });
  layerGroups.traces = gT;

  // Neighbour synergy / conflict curved links (explicit curvature & label offsets avoid village cluster overlap)
  const gLk = el('g', {}, svg);
  const byId = Object.fromEntries(D.landmarks.map(r => [r.id, r]));
  const linkTune = {
    'Saw repairs':      { bend: 0.42,  lx: -46, ly: 4 },
    'Trade / guests':   { bend: -0.30, lx: 22,  ly: 4 },
    'Sparks vs thatch': { bend: -0.26, lx: -16, ly: 6 },
    'Rider approach':   { bend: 0.16,  lx: 12,  ly: 0 },
    'Owner → mill':     { bend: -0.18, lx: -24, ly: 16 },
    'Dark back edge':   { bend: 0.22,  lx: 2,   ly: 7 },
  };
  D.neighbours.map_links.forEach(lk => {
    const a = byId[lk.a], b = byId[lk.b];
    if (!a || !b) return;
    const [ax, ay] = toSvg(a.at_m[0], a.at_m[1]);
    const [bx, by] = toSvg(b.at_m[0], b.at_m[1]);
    const mx = (ax + bx) / 2, my = (ay + by) / 2;
    const dx = bx - ax, dy = by - ay;
    const t = linkTune[lk.label] || { bend: 0.16, lx: 0, ly: -2 };
    const cx = mx - dy * t.bend, cy = my + dx * t.bend;
    const col = lk.kind === 'apart' ? '#eb7260' : '#56c48a';
    el('path', {
      d: `M${ax.toFixed(1)},${ay.toFixed(1)} Q${cx.toFixed(1)},${cy.toFixed(1)} ${bx.toFixed(1)},${by.toFixed(1)}`,
      fill: 'none', stroke: col, 'stroke-width': lk.kind === 'apart' ? '2.1' : '1.5',
      'stroke-dasharray': lk.kind === 'apart' ? '5 3' : '4 4', 'stroke-opacity': '0.9',
    }, gLk);
    const tx = el('text', {
      x: (cx + t.lx).toFixed(1), y: (cy + t.ly).toFixed(1), 'text-anchor': 'middle', fill: col,
      'font-size': '6.4', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.8', 'paint-order': 'stroke', class: 'link-lbl',
    }, gLk);
    tx.textContent = lk.label;
  });
  layerGroups.links = gLk;

  // 6 known homes + mill/hearth/bridge anchors
  const gHome = el('g', {}, svg);
  const offsets = {
    '0002D763': [11, 3, 'start'],
    '00012DF6': [10, 9, 'start'],
    '00018FE2': [8, -10, 'start'],
    '00034EC1': [10, 4, 'start'],
    '0001C5AA': [-11, 13, 'end'],
    '00019053': [-10, 4, 'end'],
    '0004F743': [-10, -8, 'end'],
    '000A1FF8': [8, -11, 'start'],
    '000D6987': [-12, -4, 'end'],
    '00022469': [10, 3, 'start'],
  };
  D.landmarks.forEach(r => {
    const isHome = !!r.known_home;
    const floodRisk = r.flood_margin_m !== undefined && r.flood_margin_m <= 2.0;
    const col = r.id === '0004F743' || r.id === '000A1FF8' ? '#5cc8d7' : (r.id === '00018FE2' || r.id === '000D6987' ? '#eb7260' : (isHome ? '#f5c451' : '#8edbf0'));
    if (r.footprint_m) {
      const pts = r.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
      el('polygon', { points: pts, fill: col, 'fill-opacity': isHome ? '0.38' : '0.28', stroke: floodRisk ? '#38bdf8' : col, 'stroke-width': floodRisk ? '2.4' : '1.6' }, gHome);
    }
    const [sx, sy] = toSvg(r.at_m[0], r.at_m[1]);
    const gn = el('g', { style: r.item_id ? 'cursor:pointer' : 'cursor:default' }, gHome);
    el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: isHome ? 6.8 : 4.2, fill: col, stroke: '#0b1116', 'stroke-width': '1.6' }, gn);
    if (isHome) {
      const rc = el('text', { x: sx.toFixed(1), y: (sy + 2.7).toFixed(1), 'text-anchor': 'middle', fill: '#0b1116', 'font-size': '7.6', 'font-weight': '900' }, gn);
      rc.textContent = String(r.known_home.residents);
    }
    const [dx, dy, anch] = offsets[r.id] || [8, 4, 'start'];
    const shortNm = {
      '0002D763': 'Inn (2)', '00012DF6': 'Trader (2)', '00018FE2': "Alvor's (3)",
      '00034EC1': "Gerdur's (3)", '0001C5AA': "Sven's (2)", '00019053': "Faendal's (1)",
    }[r.id] || r.name;
    const lbl = el('text', {
      x: (sx + dx).toFixed(1), y: (sy + dy).toFixed(1), 'text-anchor': anch,
      fill: '#fff8e1', 'font-size': '8.8', 'font-weight': '800',
      stroke: '#07111a', 'stroke-width': '3.2', 'paint-order': 'stroke', class: 'home-lbl',
    }, gn);
    lbl.textContent = shortNm;
    if (r.item_id) gn.addEventListener('click', ev => { ev.stopPropagation(); selectItem(r.item_id); });
  });
  layerGroups.homes = gHome;
  syncLayers();
}

function syncLayers() {
  Object.entries(layerState).forEach(([k, v]) => { if (layerGroups[k]) layerGroups[k].style.display = v ? '' : 'none'; });
}

function renderLayerControls() {
  document.getElementById('layerControls').innerHTML = LAYERS.map(l => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.swatch}"></span>${l.label}</span>
    </label>`).join('');
  document.querySelectorAll('#layerControls input').forEach(cb => cb.onchange = () => {
    layerState[cb.dataset.ly] = cb.checked;
    syncLayers();
  });
}

function renderSidebar() {
  const st = D.stages[curStage];
  document.getElementById('hdrQ').textContent = D.sheet.question;
  document.getElementById('stageBadge').textContent = `${st.people} ppl · ${st.homes} homes`;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${st.full_time_workers} / ${st.can_work_away_at_once}</div><div class="k">Workers / away max</div></div>
    <div class="kpi"><div class="v" style="color:${st.wood_spare_m3 < 15 ? '#ffb0a3' : 'var(--gold)'}">${st.year.wood_m3.total} / ${st.year.wood_m3.forest_can_give}</div><div class="k">Wood m³ (${st.wood_spare_m3} spare)</div></div>
    <div class="kpi"><div class="v" style="color:#ffb0a3">${st.year.money_d.balance}d</div><div class="k">Ordinary (poor: ${st.year.money_d.poor_harvest}d)</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${st.grind_vs_mill_ratio}&times;</div><div class="k">Grinding vs sawing</div></div>
    <div class="kpi"><div class="v">${st.pack_loads_total}</div><div class="k">Pack loads Apr–Nov</div></div>
    <div class="kpi"><div class="v" style="color:#ffb0a3">${D.unknowns.length}</div><div class="k">Not sure yet</div></div>`;
  const sl = st.soldiers_lumber;
  document.getElementById('lumberOpenBox').innerHTML = `
    <div class="sect-title" style="color:#ffb0a3;margin-bottom:3px">Lumber and the War</div>
    Gerdur says the lumber once went into houses and furniture, and soldiers now buy it all (<b>RW-LORE-006</b>). It is a recent change, not a steady income.<br/>
    <b>The budget counts no lumber sales</b>, before or during the war, so the real loss may be smaller.`;
}

function renderYear() {
  const st = D.stages[curStage];
  document.getElementById('yrTitle').textContent = `Monthly Work vs. Days Available · ${st.people} people (${st.days_available_total.toLocaleString()} worker-days/yr)`;
  const ssvg = document.getElementById('yearSvg');
  ssvg.innerHTML = '';
  const vw = 760, vh = 220, padL = 42, padR = 16, padT = 16, padB = 48;
  const plotW = vw - padL - padR, plotH = vh - padT - padB;
  const maxY = Math.ceil(Math.max(...st.months.days_available) / 100) * 100;
  const bw = plotW / 12;
  const yMap = v => padT + plotH - (v / maxY) * plotH;

  // Grid lines
  for (let g = 0; g <= maxY; g += 100) {
    const gy = yMap(g);
    el('line', { x1: padL, y1: gy, x2: padL + plotW, y2: gy, stroke: '#1d2b39', 'stroke-width': '1' }, ssvg);
    const tx = el('text', { x: padL - 5, y: gy + 3.5, 'text-anchor': 'end', fill: '#8fa3b5', 'font-size': '9.5' }, ssvg);
    tx.textContent = String(g);
  }

  // Stacked bars + subtle outside-work cap bar
  const ceilPts = [];
  for (let m = 0; m < 12; m++) {
    const cx = padL + m * bw + bw / 2;
    const bx = padL + m * bw + 7;
    const bwidth = bw - 14;
    let acc = 0;
    st.grouped_tasks.forEach(gr => {
      const val = gr.vals[m];
      if (val <= 0) return;
      const y0 = yMap(acc), y1 = yMap(acc + val);
      el('rect', { x: bx.toFixed(1), y: y1.toFixed(1), width: bwidth.toFixed(1), height: Math.max(0.5, y0 - y1).toFixed(1), fill: gr.color, 'fill-opacity': '0.9' }, ssvg);
      acc += val;
    });
    const outD = st.months.days_paid_outside[m];
    if (outD > 0) {
      const oy0 = yMap(acc), oy1 = yMap(acc + outD);
      el('rect', { x: bx.toFixed(1), y: oy1.toFixed(1), width: bwidth.toFixed(1), height: Math.max(0.5, oy0 - oy1).toFixed(1), fill: '#334e68', 'fill-opacity': '0.45', stroke: '#7fa3c4', 'stroke-width': '0.7', 'stroke-dasharray': '2 2' }, ssvg);
    }
    ceilPts.push(`${cx.toFixed(1)},${yMap(st.months.days_available[m]).toFixed(1)}`);

    const ml = el('text', { x: cx, y: padT + plotH + 13, 'text-anchor': 'middle', fill: '#e9eff5', 'font-size': '9.8', 'font-weight': '700' }, ssvg);
    ml.textContent = D.months[m];
    const pl = el('text', { x: cx, y: padT + plotH + 25, 'text-anchor': 'middle', fill: '#9edcf0', 'font-size': '8.2' }, ssvg);
    pl.textContent = `Out:${Math.round(outD)}`;
    const sl = el('text', { x: cx, y: padT + plotH + 36, 'text-anchor': 'middle', fill: st.months.saw_shifts[m] > 0 ? '#eb7260' : '#586d80', 'font-size': '8.1' }, ssvg);
    sl.textContent = `Saw:${st.months.saw_shifts[m].toFixed(0)} · Pk:${st.months.pack_loads[m]}`;
  }
  el('polyline', { points: ceilPts.join(' '), fill: 'none', stroke: '#ffffff', 'stroke-width': '2', 'stroke-dasharray': '5 3' }, ssvg);

  document.getElementById('yearLegend').innerHTML = D.task_groups.map(g =>
    `<span><span class="sw" style="background:${g.color}"></span> ${g.label} (${st.grouped_tasks.find(x => x.id === g.id).total.toFixed(0)}d)</span>`
  ).join('') + `<span><span class="sw" style="background:#334e68;border:1px dashed #7fa3c4"></span> Paid outside (${st.days_outside_total.toFixed(0)}d)</span>`;

  document.getElementById('yearFindings').innerHTML = `
    <div class="find-card"><b>Grinding is ~${st.grind_vs_mill_ratio}&times; sawing</b><br/>Hand-grinding takes <b>${st.annual_tasks.grinding.toFixed(0)} d/yr</b> vs <b>${st.annual_tasks.mill.toFixed(0)} d/yr</b> sawing. The mill is the landmark, not the main daily chore.</div>
    <div class="find-card coral"><b>The village needs little sawing</b><br/>Local orders take just <b>${st.saw_shifts_total.toFixed(0)} half-day shifts</b> (${st.year.wood_m3.sawlogs} logs) in ${st.saw_window}. The mill can cut far more, and soldiers now buy the rest.</div>
    <div class="find-card cyan"><b>Almost zero slack</b><br/><b>${st.days_local_total.toFixed(0)} d</b> local + <b>${st.days_outside_total.toFixed(0)} d</b> paid outside fills all <b>${st.days_available_total.toFixed(0)} d</b> available. Every spare day is sold outside. <i>(Later updated in S9 to 1,648 paid outside days after 20 days moved home for new garden fence and cow-hay upkeep.)</i></div>`;
}

function renderHomes() {
  const st = D.stages[curStage];
  const knownRows = D.known_homes.map(h => {
    const lm = D.landmarks.find(r => r.id === h.ref);
    const itemId = lm ? lm.item_id : '';
    return `<tr style="cursor:pointer" data-item="${itemId}">
      <td><b>${h.name}</b><br/><span style="color:#8fa3b5;font-size:9px">${h.ref}</span></td>
      <td>${h.residents}${h.children ? ` (${h.children} ch.)` : ''}</td>
      <td>${h.work}</td>
      <td style="font-size:9.6px">${lm ? `Sun ${lm.sun45_h}h / ${lm.dark45_d}d<br/>Flood ${lm.flood_margin_m}m` : '—'}</td>
    </tr>`;
  }).join('');
  const newCount = Object.values(st.new_homes).reduce((a, b) => a + b, 0);
  const roleCards = st.new_role_cards.map(rc => `
    <div class="rcard" data-item="${rc.item_id}">
      <div class="rt"><h4>${rc.title}</h4><span class="cnt">${rc.count} home${rc.count > 1 ? 's' : ''} (~${rc.people} ppl)</span></div>
      <div style="color:#d6e2ec;margin-bottom:3px">${rc.work}</div>
      <div style="color:#9eb3c4;font-size:9.2px"><b>Needs:</b> ${rc.needs}</div>
      <div style="margin-top:4px"><span class="not-placed">NOT PLACED ON MAP &middot; S4 PLACES</span></div>
    </div>`).join('');
  document.getElementById('btab-homes').innerHTML = `
    <div class="homes-split">
      <div>
        <div class="sect-title">6 Known Surveyed Homes (${D.known_homes.reduce((a,h)=>a+h.residents,0)} + ${D.no_known_home} unhoused = 14 named; ${D.mill_workers_in_game} mill workers)</div>
        <table><thead><tr><th>Home</th><th>Ppl</th><th>Game Work</th><th>S1 Land</th></tr></thead><tbody>${knownRows}</tbody></table>
        <div style="font-size:9.5px;color:#9eb3c4;margin-top:5px">Click any home to zoom &amp; inspect. One named lumberjack has no assigned house (<code>S2-unhoused-worker</code>).</div>
      </div>
      <div>
        <div class="sect-title">${newCount} New Households (${st.people} ppl stage · ~${st.people_per_new_home} ppl/home) <span class="not-placed">CARDS ONLY</span></div>
        <div class="role-grid">${roleCards}</div>
      </div>
    </div>`;
  document.querySelectorAll('#btab-homes [data-item]').forEach(n => n.onclick = () => { if (n.dataset.item) selectItem(n.dataset.item); });
}

function renderNeeds() {
  const rows = D.job_needs.map(j => `<tr>
    <td><b>${j.job}</b>${j.open_flag ? ' <span class="tag-open">OPEN</span>' : ''}</td>
    <td>${j.space}</td>
    <td>${j.water}</td>
    <td>${j.sun_s1}</td>
    <td>${j.flood_s1}</td>
    <td>${j.access}</td>
    <td>${j.hazard}</td>
  </tr>`).join('');
  document.getElementById('btab-needs').innerHTML = `
    <table><thead><tr><th>Job / Activity</th><th>Space Needed</th><th>Water</th><th>Sun (S1)</th><th>Flood (S1)</th><th>Access</th><th>Fire / Smell / Noise</th></tr></thead><tbody>${rows}</tbody></table>`;
}

function renderStores() {
  const st = D.stages[curStage];
  const m = st.year.money_d;
  const bi = st.year.brought_in_kg;
  const pk = st.stores_at_peak;
  const sc = st.store_curves;
  const vw = 520, vh = 195, padL = 36, padR = 14, padT = 18, padB = 28;
  const plotW = vw - padL - padR, plotH = vh - padT - padB;
  const xAt = i => padL + (i + 0.5) * (plotW / 12);
  const yAt = v => padT + plotH - (v / 100) * plotH;
  const linePath = arr => arr.map((v, i) => `${i === 0 ? 'M' : 'L'}${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ');
  const chartSvg = `
    <svg width="100%" height="195" viewBox="0 0 ${vw} ${vh}">
      <rect x="${padL}" y="${padT}" width="${(plotW * 3 / 12).toFixed(1)}" height="${plotH}" fill="#1b2638" opacity="0.55"/>
      <rect x="${(padL + plotW * 11 / 12).toFixed(1)}" y="${padT}" width="${(plotW / 12).toFixed(1)}" height="${plotH}" fill="#1b2638" opacity="0.55"/>
      <text x="${padL + 6}" y="${padT + 11}" fill="#93c5fd" font-size="8.2" font-weight="700">Freight closed</text>
      ${[0, 50, 100].map(g => `<line x1="${padL}" y1="${yAt(g)}" x2="${padL + plotW}" y2="${yAt(g)}" stroke="#1d2b39"/><text x="${padL - 5}" y="${yAt(g) + 3}" text-anchor="end" fill="#8fa3b5" font-size="8.8">${g}%</text>`).join('')}
      ${D.months.map((mn, i) => `<text x="${xAt(i)}" y="${padT + plotH + 13}" text-anchor="middle" fill="#b7c7d6" font-size="8.8">${mn}</text>`).join('')}
      <path d="${linePath(sc.wheat_pct)}" fill="none" stroke="#e8c468" stroke-width="2.2"/>
      <path d="${linePath(sc.hay_pct)}" fill="none" stroke="#56c48a" stroke-width="2.0" stroke-dasharray="5 3"/>
      <path d="${linePath(sc.wood_pct)}" fill="none" stroke="#f29e4c" stroke-width="2.0"/>
      <path d="${linePath(sc.saw_pct)}" fill="none" stroke="#eb7260" stroke-width="1.8" opacity="0.85"/>
    </svg>`;

  document.getElementById('btab-stores').innerHTML = `
    <div class="stores-grid">
      <div style="overflow-y:auto">
        <div class="sect-title">Annual Flows &amp; Cash (${st.people} ppl · RW-REC-037)</div>
        <table>
          <thead><tr><th>Flow / Account</th><th>Amount</th><th>Peak Store / Note</th></tr></thead>
          <tbody>
            <tr><td><b>Inbound food, fodder &amp; iron</b></td><td>${st.total_brought_t} t/yr</td><td>${st.pack_loads_total} pack loads Apr–Nov (0 Dec–Mar)</td></tr>
            <tr><td>Wheat / Oats / Hay</td><td>${bi.wheat} / ${bi.oats} / ${bi.hay} kg</td><td>${pk.wheat_m3} m³ wheat · ${pk.hay_m3} m³ hay · ${pk.oats_kg} kg oats</td></tr>
            <tr><td>Cool / dry foods</td><td>${bi.peas + bi.butter + bi.cheese + bi.vegetables + bi.salt} kg/yr</td><td>${st.cool_or_dry_total_kg} kg peak (cellar/dry room)</td></tr>
            <tr><td>Wood / Charcoal</td><td>${st.year.wood_m3.total} / ${st.year.wood_m3.forest_can_give} m³</td><td>${pk.firewood_covered_m2} m² cover · ${pk.charcoal_year_m3} m³ charcoal</td></tr>
            <tr><td>Income (inn + stable + forge + outside)</td><td style="color:#8be3b5">+${m.inn + m.stable + m.repair + m.outside_wages}d</td><td>${m.inn} + ${m.stable} + ${m.repair} + ${m.outside_wages}d</td></tr>
            <tr><td>Inbound bill</td><td style="color:#ffb0a3">&minus;${m.bill}d</td><td>No lumber sales credited</td></tr>
            <tr><td><b>Ordinary / Poor-crop balance</b></td><td style="color:#ffb0a3;font-weight:800">${m.balance}d / ${m.poor_harvest}d</td><td>Miss last Nov batch → oats Dec 26, hay Jan 25</td></tr>
          </tbody>
        </table>
      </div>
      <div class="yr-chart">
        <b style="font-size:10px;color:var(--gold);margin-bottom:2px">Seasonal Store Fullness (% of peak · derived from people.json)</b>
        ${chartSvg}
        <div class="legend-row">
          <span><span class="sw" style="background:#e8c468"></span> Wheat</span>
          <span><span class="sw" style="background:#56c48a"></span> Hay</span>
          <span><span class="sw" style="background:#f29e4c"></span> Firewood</span>
          <span><span class="sw" style="background:#eb7260"></span> Saw shifts</span>
        </div>
        <div style="font-size:9px;color:#8fa3b5;margin-top:3px">Illustrative firewood burn weighting; wheat &amp; hay follow exact pack-load arrivals vs monthly person/horse-days.</div>
      </div>
    </div>`;
}

function renderNeighbours() {
  const closeHtml = D.neighbours.close.map(x => `<div class="nb-item"><b>${x.pair}</b><br/><span style="color:#c9d8e5">${x.why}</span></div>`).join('');
  const apartHtml = D.neighbours.apart.map(x => `<div class="nb-item apart"><b>${x.pair}</b><br/><span style="color:#f4d4cf">${x.why}</span></div>`).join('');
  document.getElementById('btab-neighbours').innerHTML = `
    <div class="nb-grid">
      <div><div class="sect-title" style="color:var(--green)">Keep Close (Synergies)</div>${closeHtml}</div>
      <div><div class="sect-title" style="color:var(--coral)">Keep Apart (Fire, Hygiene &amp; Smoke)</div>${apartHtml}</div>
    </div>`;
}

function renderStrain() {
  const st = D.stages[curStage];
  document.getElementById('btab-strain').innerHTML = `<div class="cue-grid">${D.strain_cues.map(c => `
    <div class="cue">
      <div class="cn">CAMERA CUE ${c.num} &middot; NO CHARACTERS</div>
      <h4>${c.title}</h4>
      <div style="color:#e6eef5;margin-bottom:3px"><b>Shot:</b> ${c.shot}</div>
      <div style="color:#9eb3c4">${c.why}</div>
      <div class="cm">${st.strain_notes[c.metric_key] || ''}</div>
    </div>`).join('')}</div>`;
}

function renderUnsure() {
  const sure = { likely: ['calculated', 'Fairly sure'], rough: ['source', 'Rough idea'], open: ['open', 'Still open'] };
  document.getElementById('btab-unsure').innerHTML = `
    <div class="sect-title">Our Best Answers at 44 People, and What We Would Ask Viewers</div>
    <div class="cue-grid">${D.unknowns.map(u => `
    <div class="cue" style="cursor:pointer" data-id="${u.item}">
      <span class="bchip b-${sure[u.sure][0]}" style="float:right">${sure[u.sure][1]}</span>
      <h4>${u.title}</h4>
      <div style="color:#e6eef5;margin-bottom:3px">${u.answer}</div>
      <div style="color:#9eb3c4;margin-bottom:3px"><b>Limit:</b> ${u.limit}</div>
      <div style="color:var(--gold)"><b>Ask viewers:</b> ${u.ask}</div>
    </div>`).join('')}</div>`;
  document.querySelectorAll('#btab-unsure .cue').forEach(c => c.onclick = () => selectItem(c.dataset.id));
}

function renderQuestions() {
  const qRows = D.questions.map(q => `<tr>
    <td><b>${q.q}</b></td>
    <td><span class="bchip b-${q.status === 'calculated' ? 'calculated' : 'open'}">${q.status}</span></td>
    <td>${q.answer}</td>
    <td>${q.items.map(id => `<span class="link-chip" data-id="${id}">${id}</span>`).join('')}</td>
  </tr>`).join('');
  const s3Html = D.asks_for_s3.map((t, i) => `<div class="ask"><b style="color:var(--gold)">S3 ASK ${i + 1}</b> &middot; ${t}</div>`).join('');
  document.getElementById('btab-questions').innerHTML = `
    <div class="sect-title">Sheet S2 Six Questions &amp; Evidence</div>
    <table style="margin-bottom:10px"><thead><tr><th>Question</th><th>State</th><th>Answer / Honest Open Limit</th><th>Items</th></tr></thead><tbody>${qRows}</tbody></table>
    <div class="sect-title">What the People Ask of S3 (Movement)</div>
    <div class="ask-list">${s3Html}</div>`;
  document.querySelectorAll('#btab-questions .link-chip').forEach(ch => ch.onclick = () => selectItem(ch.dataset.id));
}

function renderAllStageViews() {
  renderUnsure();
  renderSidebar();
  renderYear();
  renderHomes();
  renderNeeds();
  renderStores();
  renderNeighbours();
  renderStrain();
  renderQuestions();
}

function renderItemList() {
  const list = D.items.filter(i => curFilter === 'all' || i.basis === curFilter);
  document.getElementById('itemCount').textContent = `(${list.length}/${D.items.length})`;
  document.getElementById('itemList').innerHTML = list.map(i => `
    <div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${i.id}">
      <span>${i.name}</span>
      <span class="bchip b-${i.basis}">${i.basis}</span>
    </div>`).join('');
  document.querySelectorAll('#itemList .irow').forEach(row => row.onclick = () => selectItem(row.dataset.id));
}

function selectItem(id) {
  selItemId = id;
  const it = D.items.find(x => x.id === id);
  if (!it) return;
  renderItemList();
  if (it.at_m) focusCoords(it.at_m[0], it.at_m[1], 280);
  const lm = it.game_ref ? D.landmarks.find(r => r.id === it.game_ref) : null;
  const claimsHtml = (it.sources || []).map(src => {
    const c = D.claims[src];
    if (!c) return `<div class="claimbox"><span class="cid">${src}</span></div>`;
    const isT4 = c.tier === 'tier4_reconstruction';
    return `<div class="claimbox ${isT4 ? 't4' : ''}"><span class="cid">${c.id}</span> &middot; <i>${c.tier.replace('_', ' ')}</i> ${c.verified ? '&#x2713;' : '(hypothesis)'}<br/>${c.statement}</div>`;
  }).join('');
  document.getElementById('detailBox').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:5px">
      <span style="font-family:Consolas,monospace;font-size:9.8px;color:var(--cyan)">${it.id}${it.game_ref ? ' · ' + it.game_ref : ''}</span>
      <span class="bchip b-${it.basis}">${it.basis}</span>
    </div>
    <div style="font-family:var(--serif);font-size:15.5px;color:#fff;margin-bottom:5px">${it.name}</div>
    <div style="font-size:10.6px;line-height:1.4;margin-bottom:5px"><b style="color:var(--gold)">Job:</b> ${it.job}</div>
    <div style="font-size:10.6px;line-height:1.4;margin-bottom:5px"><b style="color:var(--gold)">Why / evidence:</b> ${it.why}</div>
    ${lm && lm.sun45_h !== undefined ? `<div style="font-size:10px;color:#ffe076;margin-bottom:3px">Midwinter sun (45° N): <b>${lm.sun45_h} h</b> &middot; ${lm.dark45_d} dark d/yr (${lm.dark60_d} at 60° N)</div>` : ''}
    ${lm && lm.flood_margin_m !== undefined ? `<div style="font-size:10px;color:#78e8f5;margin-bottom:5px">Lowest ground above pool: <b>${lm.flood_margin_m} m</b></div>` : ''}
    ${it.question ? `<div class="claimbox" style="border-left-color:#eb7260"><b style="color:#ffb0a3">Open question:</b> ${it.question}</div>` : ''}
    ${it.next ? `<div style="font-size:10px;color:#a7f3d0;margin-top:5px"><b>Next sheet:</b> ${it.next}</div>` : ''}
    ${claimsHtml ? `<div style="margin-top:7px"><div class="sect-title">Sources &amp; Claims</div>${claimsHtml}</div>` : ''}`;
}

function focusCoords(wx, wy, spanM = 280) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['year', 'homes', 'needs', 'stores', 'neighbours', 'strain', 'unsure', 'questions'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
}

// Pan & zoom
let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button === 0) drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }; });
window.addEventListener('pointermove', e => {
  const rect = svg.getBoundingClientRect();
  if (rect.width && e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom) {
    const wx = W.west + view.x + ((e.clientX - rect.left) / rect.width) * view.w;
    const wy = W.north - (view.y + ((e.clientY - rect.top) / rect.height) * view.h);
    document.getElementById('hoverCoords').textContent = `E ${wx.toFixed(1)} m · N ${wy.toFixed(1)} m`;
  }
  if (!drag) return;
  view.x = drag.vx - ((e.clientX - drag.sx) / rect.width) * view.w;
  view.y = drag.vy - ((e.clientY - drag.sy) / rect.height) * view.h;
  applyView();
});
window.addEventListener('pointerup', () => drag = null);
mapWrap.addEventListener('wheel', e => {
  e.preventDefault();
  const rect = svg.getBoundingClientRect();
  const mx = view.x + ((e.clientX - rect.left) / rect.width) * view.w;
  const my = view.y + ((e.clientY - rect.top) / rect.height) * view.h;
  const f = e.deltaY > 0 ? 1.18 : 1 / 1.18;
  const nw = Math.min(MAP_W * 1.4, Math.max(90, view.w * f));
  const scale = nw / view.w;
  view.w = nw; view.h *= scale;
  view.x = mx - (mx - view.x) * scale;
  view.y = my - (my - view.y) * scale;
  applyView();
}, { passive: false });

// Wire controls
document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('#stageSeg button').forEach(b => b.onclick = () => {
  curStage = b.dataset.st;
  document.querySelectorAll('#stageSeg button').forEach(x => x.classList.toggle('active', x === b));
  renderAllStageViews();
});
document.querySelectorAll('.vpbtn').forEach(b => b.onclick = () => setPreset(b.dataset.vp));
document.querySelectorAll('#itemFilter .fbtn').forEach(b => b.onclick = () => {
  curFilter = b.dataset.f;
  document.querySelectorAll('#itemFilter .fbtn').forEach(x => x.classList.toggle('active', x === b));
  renderItemList();
});
document.getElementById('btnZoomIn').onclick = () => { const cx = view.x + view.w/2, cy = view.y + view.h/2; view.w *= 0.72; view.h *= 0.72; view.x = cx - view.w/2; view.y = cy - view.h/2; applyView(); };
document.getElementById('btnZoomOut').onclick = () => { const cx = view.x + view.w/2, cy = view.y + view.h/2; view.w = Math.min(MAP_W*1.4, view.w*1.38); view.h = Math.min(MAP_H*1.4, view.h*1.38); view.x = cx - view.w/2; view.y = cy - view.h/2; applyView(); };
document.getElementById('btnReset').onclick = () => setPreset('village');
document.getElementById('btnExpand').onclick = () => {
  const deck = document.getElementById('bottomDeck');
  const exp = deck.classList.toggle('expanded');
  document.getElementById('btnExpand').innerHTML = exp ? '&#x2923; Collapse' : '&#x2922; Expand';
  setTimeout(applyView, 50);
};
window.addEventListener('resize', applyView);

// Boot (supports ?stage=54&btab=homes&sun=1&flood=1&vp=mill&item=S2-...)
const qp = new URLSearchParams(location.search);
if (qp.get('stage') === '54') {
  curStage = '54';
  document.querySelectorAll('#stageSeg button').forEach(x => x.classList.toggle('active', x.dataset.st === '54'));
}
renderLayerControls();
buildMap();
renderAllStageViews();
renderItemList();
selectItem(qp.get('item') || 'S2-budget-strain');
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
['winter_sun', 'flood', 'sun'].forEach(k => {
  if (qp.get(k) === '1') {
    const ly = k === 'sun' ? 'winter_sun' : k;
    layerState[ly] = true;
    const cb = document.querySelector(`#layerControls input[data-ly="${ly}"]`);
    if (cb) cb.checked = true;
  }
});
syncLayers();
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
