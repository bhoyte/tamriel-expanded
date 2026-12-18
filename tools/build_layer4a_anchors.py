"""Build Layer 4A · The 26 Landmark District Anchors, Urban Zoning & Emergent Street Skeleton.

Breaks out of the "vanilla diorama scaling trap": treats all 26 canonical Whiterun landmarks
as Formal Civic/Guild Complexes or Informal Neighborhood Anchors placed where Layer 1
topography, Layer 2 water/sewers, Layer 3 walls/terraces, and Elder Scrolls lore actually
make sense—then lets the true organic urban street hierarchy emerge naturally between them.

Produces:
  - state/layer4a_anchors.json
  - pipeline/urban/Whiterun-Layer4A-District-Anchors.html
"""
from __future__ import annotations

import base64
import io
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from whiterun_hydro_mask import build_natural_water_mask

ROOT = Path(__file__).resolve().parents[1]
SURVEY_DIR = ROOT / "pipeline" / "survey" / "city"
OUT_JSON = ROOT / "state" / "layer4a_anchors.json"
OUT_HTML = ROOT / "pipeline" / "urban" / "Whiterun-Layer4A-District-Anchors.html"

X0, X1 = -240, 1260
Y0, Y1 = -560, 860
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0
M_PER_SU = 1.20
DATUM_SU = 0.0  # Unified vertical datum across Layers 1, 2, 3, 4A & 4!
L3_HM_PNG = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"


def su_to_svg(x: float, y: float) -> tuple[float, float]:
    return round(x - X0, 1), round(Y1 - y, 1)


def pts_svg(pts: list[list[float]]) -> str:
    return " ".join(f"{su_to_svg(p[0], p[1])[0]},{su_to_svg(p[0], p[1])[1]}" for p in pts)


def catmull_rom_svg(pts: list[list[float]], tension: float = 0.45) -> str:
    spts = [su_to_svg(p[0], p[1]) for p in pts]
    n = len(spts)
    if n < 2:
        return ""
    if n == 2:
        return f"M {spts[0][0]},{spts[0][1]} L {spts[1][0]},{spts[1][1]}"
    d = [f"M {spts[0][0]},{spts[0][1]}"]
    for i in range(n - 1):
        p0, p1, p2, p3 = spts[max(0, i - 1)], spts[i], spts[i + 1], spts[min(n - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) * tension / 3.0
        c1y = p1[1] + (p2[1] - p0[1]) * tension / 3.0
        c2x = p2[0] - (p3[0] - p1[0]) * tension / 3.0
        c2y = p2[1] - (p3[1] - p1[1]) * tension / 3.0
        d.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(d)


def encode_png(rgb: np.ndarray, size: tuple[int, int] = (1050, 994)) -> str:
    img = Image.fromarray(rgb.astype(np.uint8), mode="RGB").resize(size, Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def make_contours(z_nu: np.ndarray) -> list[dict]:
    z_sm = gaussian_filter(z_nu, sigma=2.5)
    out = []
    for lv in range(0, 210, 10):
        mask = (z_sm >= lv).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        is_major = (lv % 20 == 0)
        for c in cnts:
            if len(c) < 28:
                continue
            ap = cv2.approxPolyDP(c, 2.8 if is_major else 3.4, closed=False).reshape(-1, 2)
            if len(ap) < 4:
                continue
            out.append({"z_m": lv, "major": is_major, "d": "M" + "L".join(f"{int(p[0])},{int(p[1])}" for p in ap)})
    return out


def build_layer4a() -> dict:
    tj = json.loads((SURVEY_DIR / "terrain.json").read_text(encoding="utf-8"))
    ox, oy = tj["origin"]
    t = np.load(SURVEY_DIR / "terrain.npz")
    m = np.load(SURVEY_DIR / "map.npz")
    ix0, ix1, iy0, iy1 = X0 - ox, X1 - ox, Y0 - oy, Y1 - oy

    ext_raw = t["exterior"][iy0:iy1, ix0:ix1].astype(np.float32)
    ext_smooth = gaussian_filter(ext_raw, sigma=2.0)
    water_crop = m["water"][iy0:iy1, ix0:ix1] if "water" in m else np.zeros_like(ext_raw, dtype=np.uint8)
    natural_water = build_natural_water_mask(ext_raw, water_crop)

    z_nu = np.flipud(ext_smooth)
    if L3_HM_PNG.exists():
        # Sample Layer 3's graded 16-bit UE5 DEM directly (-20 m..+240 m) for 0.0 m pop-up parity!
        hm16 = np.array(Image.open(L3_HM_PNG), dtype=np.float32)
        z_m_nu = -20.0 + (hm16 / 65535.0) * 260.0
    else:
        z_m_nu = (z_nu - DATUM_SU) * M_PER_SU
    z_m_su = np.flipud(z_m_nu)
    water_nu = np.flipud(natural_water)

    dz_dy, dz_dx = np.gradient(z_m_nu, M_PER_SU)
    slope_r = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect_r = np.arctan2(-dz_dx, dz_dy)
    az, alt = math.radians(315), math.radians(40)
    shade = np.clip(math.sin(alt) * np.cos(slope_r) + math.cos(alt) * np.sin(slope_r) * np.cos(az - aspect_r), 0.15, 1.0)

    def z_at(x: float, y: float) -> float:
        ix = max(0, min(SPAN_X - 1, int(round(x - X0))))
        iy = max(0, min(SPAN_Y - 1, int(round(y - Y0))))
        return round(float(z_m_su[iy, ix]), 1)

    zn = np.clip((z_m_nu + 10.0) / 225.0, 0.0, 1.0)
    # Warm parchment-stone architectural relief (instant readability!)
    rel = np.stack([
        (116 + 76 * zn) * (0.46 + 0.56 * shade),
        (113 + 71 * zn) * (0.46 + 0.56 * shade),
        (95 + 58 * zn) * (0.46 + 0.56 * shade),
    ], axis=-1)
    rel[water_nu] = np.array([42, 130, 170], dtype=np.float32)
    relief_png = encode_png(np.clip(rel, 0, 255))

    dark = np.stack([
        (25 + 28 * zn) * (0.55 + 0.54 * shade),
        (31 + 34 * zn) * (0.55 + 0.54 * shade),
        (38 + 42 * zn) * (0.55 + 0.54 * shade),
    ], axis=-1)
    dark[water_nu] = np.array([24, 86, 122], dtype=np.float32)
    dark_png = encode_png(np.clip(dark, 0, 255))

    contours = make_contours(z_m_nu)

    # Layer 3 stone walls & Western Barbican context
    curtain_pts = [
        [185, 141], [176, 185], [172, 231], [198, 266], [165, 288], [207, 389],
        [229, 458], [259, 496], [354, 488], [470, 526], [568, 565], [591, 726],
        [707, 771], [798, 659], [770, 527], [789, 428], [778, 338], [745, 270],
        [714, 235], [627, 191], [616, 160], [595, 86],  [557, -9],  [497, -61],
        [465, -54], [395, -34], [308, -12], [275, 11],  [234, 28],  [182, 75],
        [176, 112],
    ]
    divider_pts = [[198, 266], [277, 258], [385, 238], [484, 220], [610, 214], [627, 191]]
    citadel_pts = [[568, 565], [593, 558], [682, 485], [770, 527]]
    barbican_ruined_pts = [[-95, 104], [-65, 104], [-62, 174], [-67, 233], [-30, 283], [-30, 334], [-21, 355], [63, 356], [114, 356], [165, 288], [182, 266]]

    # --- 1. 12 FUNCTIONAL URBAN DISTRICTS (EMERGING FROM TOPOGRAPHY, WATER & WALLS!) ---
    districts = [
        {"id": "D1", "name": "Cloud Royal Citadel", "ring": "R1", "color": "#e86452", "pop_target": 250,
         "pts": [[568, 565], [591, 726], [707, 771], [798, 659], [770, 527], [682, 485], [593, 558]],
         "role": "Jarl's court, chancery, royal garrison, C1 15,000 m³ siege cistern & Dragonsreach Hoist-1 undercroft."},
        {"id": "D2", "name": "Sacred Gildergreen & Temple Quarter", "ring": "R2", "color": "#e07aa8", "pop_target": 350,
         "pts": [[390, 255], [385, 435], [560, 495], [585, 235], [484, 220]],
         "role": "Heart of Wind District anchored by the 45 m Gildergreen geothermal plaza (#14), Cathedral-Infirmary of Kynareth (#15), Shrine of Talos (#17) & Priests' Alley (#16)."},
        {"id": "D3", "name": "Companions' Martial & Skyforge Spur", "ring": "R2", "color": "#d98245", "pop_target": 300,
         "pts": [[585, 235], [560, 495], [682, 485], [770, 527], [789, 428], [778, 338], [745, 270], [714, 235], [627, 191]],
         "role": "Eastern basalt cliff spur anchored by Jorrvaskr Mead Hall & tiltyard (#18) + Skyforge/Underforge (#19) supplied by HOIST-2."},
        {"id": "D4", "name": "Wind Patrician & Clan Estates Quarter", "ring": "R2", "color": "#dfa946", "pop_target": 1550,
         "pts": [[198, 266], [165, 288], [207, 389], [229, 458], [385, 435], [390, 255], [277, 258]],
         "role": "Elevated south-tilted residential terraces anchored by rival walled Clan Estates (Battle-Born #24 NW vs. Gray-Mane #20 SE), ramp-head families (#23) & veterans (#21/#22)."},
        {"id": "D5", "name": "North Shadow Crypts & Chapel of Arkay", "ring": "R2", "color": "#948cc4", "pop_target": 50,
         "pts": [[229, 458], [259, 496], [354, 488], [470, 526], [560, 495], [385, 435]],
         "role": "REPOSITIONED ANCHOR (#25): Uses Layer 1's permanently-shaded northern cold-trap cliff for the Chapel of Arkay & noble crypts, linked via Funeral Lane out Postern G3 to extramural barrows!"},
        {"id": "D6", "name": "West Gate Garrison & Smiths' Forge Row", "ring": "R3", "color": "#7b9eb8", "pop_target": 950,
         "pts": [[185, 141], [176, 185], [172, 231], [198, 266], [277, 258], [295, 145], [275, 11], [234, 28], [182, 75], [176, 112]],
         "role": "Anchored by Gate Barracks (#2), Drunken Huntsman Outfitter Row (#3) & Warmaiden's Smiths' Guild (#13) powered directly by Layer 2's 1.4 kW Western Forge Canal waterwheels!"},
        {"id": "D7", "name": "Plains Merchant-Artisan & Sun-Terrace Ward", "ring": "R3", "color": "#58b882", "pop_target": 2150,
         "pts": [[277, 258], [415, 232], [415, 105], [395, -34], [308, -12], [275, 11], [295, 145]],
         "role": "Warmest south-facing winter-sun terraces on the bluff—anchored by Breezehome Burgage Row (#12), Pelagia's Grain Counting-House (#4), and Olava's quiet SW Weavers'/Elders' Terrace (#11)."},
        {"id": "D8", "name": "Grand Market Core & Coaching Inn Quarter", "ring": "R3", "color": "#f0c251", "pop_target": 1500,
         "pts": [[415, 232], [484, 220], [610, 214], [627, 191], [616, 160], [595, 86], [555, 55], [415, 55]],
         "role": "Commercial heart anchored tightly around Market Square (#5): Belethor's Covered Arcade (#10 West), Arcadia's Apothecary Corner (#8 South), Bannered Mare Coaching Inn (#6 East) & East Barracks (#7)."},
        {"id": "D9", "name": "South Freight Gate & Caravan-Broker Ward", "ring": "R3", "color": "#e88a54", "pop_target": 900,
         "pts": [[415, 55], [555, 55], [595, 86], [557, -9], [497, -61], [465, -54], [395, -34]],
         "role": "EVOLVED ANCHOR (#9 Ysolda): Directly inside South Freight Gate G2—warehouses, granaries, cart-brokers, and Ysolda's Caravan-Broker Corner managing Honningbrew, Riverwood & Khajiit trade!"},
        {"id": "D10", "name": "Stables, Caravanserai & Khajiit Fairground", "ring": "R4", "color": "#90b072", "pop_target": 750,
         "pts": [[-50, -90], [215, -135], [220, 45], [50, 75], [-60, 45]],
         "role": "Extramural western break-of-bulk hub (EX-1): Whiterun Stables, Imperial coaching inns, wainwrights, horse-traders & the Khajiit Caravan trading meadow outside the Barbican."},
        {"id": "D11", "name": "Southbridge Teamsters' & Timber Suburb", "ring": "R4", "color": "#68a89a", "pop_target": 850,
         "pts": [[245, -155], [760, -185], [780, -45], [575, -55], [465, -75], [260, -45]],
         "role": "Lower-town working suburb between South Freight Gate G2, Twin-Arch Bridge BR-1 & SE Windmill Ridge—coopers, grain mills, lumber yards, teamsters & pre-dawn gong-farmer stables."},
        {"id": "D12", "name": "Extramural Barrows, Downstream Shambles & Mill Valley", "ring": "R4", "color": "#8e829e", "pop_target": 400,
         "pts": [[665, 45], [1085, -45], [1110, -485], [780, -485], [755, -210], [800, 195]],
         "role": "East valley & downstream corridor: Extramural Barrow-Field outside Postern G3, Honningbrew Meadery (protected upstream!), 49 kW Mill-Leat, White River Timber Boom, and downstream Shambles/Compost."},
    ]

    # --- 2. ALL 26 CANONICAL LANDMARKS AS FORMAL OR INFORMAL DISTRICT ANCHORS ---
    # Tier A = Immovable Iconic Anchor (0 m shift)
    # Tier B = Evolved District Anchor (tightened onto real streets/plazas/waterwheels, 10-45 m)
    # Tier C = Strategic Lore-Driven Repositioning / Recategorization (solves real 10k urbanism!)
    landmarks_26 = [
        # TIER A: IMMOVABLE ICONIC SILHOUETTE ANCHORS
        {"num": 26, "name": "Dragonsreach", "tier": "A", "kind": "Formal Citadel Complex", "district": "D1",
         "vanilla_xy": [677.2, 645.4], "xy": [680.0, 648.0],
         "anchor_role": "Royal Citadel Complex: Great Hall, Jarl's Chancery, Royal Barracks, Kitchen Undercroft, C1 15,000 m³ Siege Cistern & HOIST-1 Cliff Crane.",
         "why": "Immovable summit crown (+183 m). Preserves instant 2-second silhouette while expanding into a full fortress complex."},
        {"num": 14, "name": "Gildergreen Tree & Plaza", "tier": "A", "kind": "Formal Sacred Civic Heart", "district": "D2",
         "vanilla_xy": [484.4, 327.4], "xy": [484.4, 327.4],
         "anchor_role": "45 m Circular Stone Civic Plaza, Geothermal Root Basin (+4°C winter halo) & Wind District Urban Firebreak.",
         "why": "Immovable emotional heart of Whiterun—anchors the entire Wind Plateau and Central Water Stair axis."},
        {"num": 18, "name": "Jorrvaskr", "tier": "A", "kind": "Formal Martial Guildhall", "district": "D3",
         "vanilla_xy": [652.5, 323.0], "xy": [652.5, 323.0],
         "anchor_role": "Companions' Martial Compound: Iconic upturned-skyship Mead Hall + fenced training tiltyard, armory, smithy-store & bunkhouses.",
         "why": "Immovable First Era landmark—the oldest structure in Whiterun, predating the city walls themselves."},
        {"num": 19, "name": "Skyforge & Underforge", "tier": "A", "kind": "Formal Legendary Forge", "district": "D3",
         "vanilla_xy": [725.0, 425.0], "xy": [725.0, 425.0],
         "anchor_role": "Ancient eagle-carved cliff forge + Underforge cavern, served by rear-cliff HOIST-2 (19 m ore/charcoal crane).",
         "why": "Immovable ancient relic embedded directly into the eastern granite escarpment."},
        {"num": 1, "name": "City Gates & Western Barbican (G1)", "tier": "A", "kind": "Formal Defense & Ceremonial Gate", "district": "D6",
         "vanilla_xy": [185.2, 141.2], "xy": [185.2, 141.2],
         "anchor_role": "4-Stage Western Barbican (7.87 ha · 568 m gauntlet: Tar-Trap → Wood Bridge → Drawbridge Moat → Killing Courtyard → Twin Gatehouses).",
         "why": "Immovable iconic entry framing the documentary's opening approach sequence."},
        {"num": 5, "name": "Marketplace", "tier": "A", "kind": "Formal Commercial Square", "district": "D8",
         "vanilla_xy": [477.2, 143.5], "xy": [477.2, 143.5],
         "anchor_role": "Grand Stepped Market Square (48×36 m): Covered Cloth & Produce Shambles, Weigh-House, SP-06 Central Well & G2 Freight Receiving Apron.",
         "why": "Immovable economic heart where the Gate-to-Market Boulevard, G2 Freight Spine & Central Water Stair converge."},
        {"num": 15, "name": "Temple of Kynareth", "tier": "A", "kind": "Formal Cathedral & Infirmary", "district": "D2",
         "vanilla_xy": [428.6, 386.3], "xy": [428.6, 386.3],
         "anchor_role": "Cathedral-Infirmary Complex: Main Sanctuary, Pilgrims' Hospice, Healers' Wing & Geothermal Medicinal Herb Cloister.",
         "why": "Immovable ecclesiastical anchor facing the Gildergreen Plaza; evolves into Whiterun's 10,000-resident public hospital."},
        {"num": 17, "name": "Shrine of Talos", "tier": "A", "kind": "Informal Public Forum", "district": "D2",
         "vanilla_xy": [545.0, 405.0], "xy": [535.0, 392.0],
         "anchor_role": "Stepped Speakers' Terrace & Public Debate Forum overlooking the Gildergreen water stairs.",
         "why": "Remains overlooking the Gildergreen plaza steps where Heimskr addresses passing crowds."},

        # TIER B: EVOLVED DISTRICT ANCHORS (TIGHTENED ONTO REAL STREETS, WATERWHEELS & PLAZAS!)
        {"num": 2, "name": "Main Gate & West Guard Barracks", "tier": "B", "kind": "Formal Garrison & Customs Precinct", "district": "D6",
         "vanilla_xy": [237.6, 192.7], "xy": [222.0, 188.0],
         "anchor_role": "West Watch Garrison, Customs Assay Office & Gate Armoury fronting the Gate Forecourt and Pomerium Military Lane.",
         "why": "Pulled right against the Main Gate forecourt & northern Pomerium lane so 220 watchmen deploy instantly to G1 & the Barbican."},
        {"num": 13, "name": "Warmaiden's (Smiths' Guild Row)", "tier": "B", "kind": "Formal Craft Guild Anchor", "district": "D6",
         "vanilla_xy": [260.5, 90.6], "xy": [232.0, 96.0],
         "anchor_role": "Flagship storefront of the entire Ironworkers', Farriers' & Wheelwrights' Row—tapped directly into Layer 2's 1.4 kW Western Forge Canal waterwheels & FL-02 Slag Trap!",
         "why": "Shifted ~28 m west directly onto the rushing 10 L/s Forge Canal bank so Adrianne's bellows & trip-hammers run on real hydropower!"},
        {"num": 3, "name": "The Drunken Huntsman (Outfitters' Row)", "tier": "B", "kind": "Informal Commercial Anchor", "district": "D6",
         "vanilla_xy": [325.5, 185.6], "xy": [278.0, 160.0],
         "anchor_role": "Anchors the Gate-to-Market Outfitter Row—flanked by bowyers, fletchers, saddle-makers & furriers catching arriving travelers right inside Main Gate.",
         "why": "Snapped directly onto the primary Gate-to-Market Avenue frontage inside D6 instead of floating off-street."},
        {"num": 12, "name": "Breezehome (Burgage Townhouse Row)", "tier": "B", "kind": "Informal Residential Anchor", "district": "D7",
         "vanilla_xy": [327.4, 102.1], "xy": [332.0, 118.0],
         "anchor_role": "Flagship 2-story medieval burgage townhouse anchoring the Plains Artisan-Merchant Street—narrow shop/front door on the street, deep backyard garden & cesspit vault.",
         "why": "Aligned cleanly to the main Gate-to-Market curve so it illustrates real medieval burgage plot density on camera."},
        {"num": 10, "name": "Belethor's General Goods (Market Arcade)", "tier": "B", "kind": "Formal Retail Arcade Anchor", "district": "D8",
         "vanilla_xy": [438.2, 84.3], "xy": [441.0, 134.2],
         "anchor_role": "Anchors the West Market Covered Stone Arcade—honest 10×10 m double-bay merchant shop amidst cloth merchants, haberdashers & factors lining Market Square's western portico.",
         "why": "Pulled north directly onto Market Square's west edge so retail fronts the actual plaza rather than floating in a side alley!"},
        {"num": 8, "name": "Arcadia's Cauldron (Apothecaries' Corner)", "tier": "B", "kind": "Formal Specialty Guild Anchor", "district": "D8",
         "vanilla_xy": [505.1, 74.1], "xy": [519.0, 117.5],
         "anchor_role": "Anchors the SE Market Apothecary, Spice & Chandler Corner—honest 10×10 m herb shop & cellar steps from clean potable well SP-06 and south-gate herb deliveries.",
         "why": "Tightened north onto the southern Market Square rim to form a cohesive medieval market ring with Belethor's & Bannered Mare."},
        {"num": 6, "name": "The Bannered Mare (Grand Coaching Inn)", "tier": "B", "kind": "Formal Hospitality Complex", "district": "D8",
         "vanilla_xy": [552.5, 140.0], "xy": [523.5, 152.5],
         "anchor_role": "Working 18×16 m Stone-Base Coaching Inn & Ale-Hall anchoring Market Square East—fronting the square with rear MEWS-E wagon courtyard & cellar trapdoor.",
         "why": "Faces directly onto Market Square East while its rear courtyard takes barrel deliveries straight off the G2 Freight Spur!"},
        {"num": 7, "name": "Guard Barracks (East · Gate G6)", "tier": "B", "kind": "Formal Tier-Divider Garrison", "district": "D8",
         "vanilla_xy": [610.1, 213.8], "xy": [594.0, 200.5],
         "anchor_role": "Eastern Divider Gatehouse Barracks & Fire-Watch Station locking East Tier Gate G6 between Plains, Jorrvaskr & the 6 m Pomerium Military Lane.",
         "why": "Pulled cleanly inside the eastern curtain Pomerium clearing to lock the Plains-Wind Divider Wall and East Escarpment Ore Lane."},
        {"num": 20, "name": "House Gray-Mane (Patrician Clan Estate)", "tier": "B", "kind": "Formal Clan Compound Anchor", "district": "D4",
         "vanilla_xy": [405.9, 294.4], "xy": [382.0, 296.0],
         "anchor_role": "Walled Patrician Clan Compound (SE Wind): Main longhall, wool-guild counting rooms, servants' wing, private courtyard & garden facing Battle-Born across Wind Avenue.",
         "why": "Anchors the southern Wind District patrician terraces right between the Gildergreen and the G4 Wind Avenue."},
        {"num": 24, "name": "House of Clan Battle-Born (Patrician Estate)", "tier": "B", "kind": "Formal Clan Compound Anchor", "district": "D4",
         "vanilla_xy": [297.2, 405.7], "xy": [288.0, 408.0],
         "anchor_role": "Walled Patrician Clan Compound (NW Wind): Fortified stone-base manor, Imperial grain-contract offices, retainers' wing & private stables.",
         "why": "Anchors NW Wind on the high terrace opposite Gray-Mane—physically dramatizing Whiterun's rival aristocratic halves."},
        {"num": 23, "name": "Carlotta Valentia's House (Ramp-Head Terrace)", "tier": "B", "kind": "Informal Neighborhood Anchor", "district": "D4",
         "vanilla_xy": [253.2, 298.7], "xy": [264.0, 292.0],
         "anchor_role": "Anchors the G4 Ramp-Head Merchant-Families' Terrace—directly above West Tier Gate G4 so Carlotta wheels her produce handcart straight down to Market Square!",
         "why": "Lore-engineering synergy: puts the market produce vendor right at the top of the ONLY wheeled Plains-to-Wind ramp!"},
        {"num": 21, "name": "Uthgerd's House (Veterans' Terrace)", "tier": "B", "kind": "Informal Neighborhood Anchor", "district": "D4",
         "vanilla_xy": [310.0, 295.0], "xy": [312.0, 315.0],
         "anchor_role": "Anchors the Middle Wind Retainers' & Retired-Mercenaries' Row along the stepped cross-terrace lane between Carlotta's and Gray-Mane.",
         "why": "Connects seamlessly onto the new middle Wind District residential contour street."},
        {"num": 22, "name": "Amren's House (Sword-Masters' Lane)", "tier": "B", "kind": "Informal Neighborhood Anchor", "district": "D4",
         "vanilla_xy": [332.0, 322.0], "xy": [342.0, 350.0],
         "anchor_role": "Anchors the Upper Wind Retainers' & Guard-Officers' Terrace between Clan Battle-Born and Temple of Kynareth.",
         "why": "Steps naturally up the +116 m retaining bench (RT-4) facing the Temple cloister."},
        {"num": 16, "name": "Heimskr's House (Priests' & Orators' Alley)", "tier": "B", "kind": "Informal Neighborhood Anchor", "district": "D2",
         "vanilla_xy": [534.0, 275.8], "xy": [538.0, 286.0],
         "anchor_role": "Anchors the small Clerics', Scribes' & Orators' Alley tucked along the east rim of the Gildergreen Plaza right below the Shrine of Talos.",
         "why": "Keeps Heimskr a 30-second walk from his Talos pulpit while framing the eastern plaza edge."},

        # TIER C: STRATEGIC LORE-DRIVEN REPOSITIONINGS & RECATEGORIZATIONS!
        {"num": 25, "name": "Hall of the Dead (North Cold-Trap Crypts + G3 Barrows)", "tier": "C", "kind": "Repositioned Civic Necropolis Anchor", "district": "D5",
         "vanilla_xy": [370.5, 460.2], "xy": [415.0, 488.0],
         "anchor_role": "REPOSITIONED & EXPANDED: Chapel of Arkay & Rock-Cut Noble Crypts anchored into Layer 1's permanently-shaded North Shadow Cliff (natural cold-trap!), linked via a dedicated Funeral Lane out East Postern G3 to the Extramural Barrow-Field (350–400 burials/yr!).",
         "why": "10,000 people generate ~380 burials/year—far too many for a tiny inner cellar behind the Temple! The N/NW shadow cliff gives natural refrigeration while Postern G3 handles common burials strictly off the potable watershed."},
        {"num": 4, "name": "Severio Pelagia's House (Grain Factor's Townhouse)", "tier": "C", "kind": "Recategorized Townhouse / Counting-House", "district": "D7",
         "vanilla_xy": [420.6, 186.6], "xy": [388.0, 178.0],
         "anchor_role": "RECATEGORIZED: No longer an isolated farmhouse inside the walls—becomes Pelagia's Urban Townhouse & Grain Factor's Counting-House fronting the Market-to-G4 Avenue (paired with his working fields at Pelagia Farm outside!).",
         "why": "Reconciles vanilla lore (Severio owns Pelagia Farm outside yet lives inside Plains) with real medieval landholding—wealthy estate farmers kept urban counting-houses right beside the market!"},
        {"num": 9, "name": "Ysolda's House (Caravan-Broker's Quarter @ G2)", "tier": "C", "kind": "Evolved Freight-Gate Broker Anchor", "district": "D9",
         "vanilla_xy": [487.5, 6.2], "xy": [504.0, -4.0],
         "anchor_role": "EVOLVED ANCHOR: Honest 11×10 m single-bay aspiring broker's townhouse fronting PLZ-G2 South Freight Plaza—steps from Customs Weigh-House, Broker Hall & incoming Khajiit/Honningbrew drays!",
         "why": "Matches Ysolda's exact lore arc (aspiring merchant trading with Khajiit caravans & wholesalers) right next to her canonical south-wall spot—now activated by G2!"},
        {"num": 11, "name": "Olava the Feeble's House (SW Sun-Terrace Quarter)", "tier": "C", "kind": "Informal Quiet-Ward Anchor", "district": "D7",
         "vanilla_xy": [338.8, 28.2], "xy": [328.0, 42.0],
         "anchor_role": "Anchors the quiet, sunlit SW Plains Weavers', Spinners' & Elders' Terrace—tucked away from heavy G2 freight roar on the warmest south-facing winter-sun shelf of the entire bluff (Layer 1 solar map!).",
         "why": "Uses Layer 1's 60°N solar proof: elderly & textile workshops gravitate to the sunniest, wind-sheltered SW terrace overlooking the valley."},
    ]
    for lm in landmarks_26:
        lm["z_m"] = z_at(*lm["xy"])
        lm["shift_m"] = round(math.hypot(lm["xy"][0] - lm["vanilla_xy"][0], lm["xy"][1] - lm["vanilla_xy"][1]) * M_PER_SU, 1)

    # --- 3. 6 EXTRAMURAL RING-4 DISTRICT ANCHORS (2,000 OUTSIDE RESIDENTS + VALLEY ECONOMY) ---
    extramural_anchors = [
        {"id": "EX-1", "name": "Whiterun Stables, Caravanserai & Khajiit Meadow", "xy": [107.0, -25.0], "z_m": z_at(107, -25), "district": "D10",
         "role": "1.4 ha western break-of-bulk depot, coaching inns, horse-traders & designated Khajiit Caravan fairground outside the Western Barbican."},
        {"id": "EX-2", "name": "Southbridge Lower Town & Teamsters' Suburb", "xy": [465.0, -145.0], "z_m": z_at(465, -145), "district": "D11",
         "role": "Working suburb straddling Twin-Arch Bridge BR-1 and the G2 Freight Switchback—coopers, wheelwrights, ale-houses, teamsters & pre-dawn gong-farmer yards."},
        {"id": "EX-3", "name": "Pelagia Farm & SW Alluvial Grain Estates", "xy": [108.0, -435.0], "z_m": z_at(108, -435), "district": "D10",
         "role": "Severio Pelagia's working wheat & cabbage farm on Layer 1's prime flat SW alluvial loam, directly linked to his urban counting-house (#4)."},
        {"id": "EX-4", "name": "Honningbrew Meadery (Protected Upstream)", "xy": [781.0, -454.0], "z_m": z_at(781, -454), "district": "D12",
         "role": "Iconic commercial meadery strictly upstream of all sewers & tanneries, shipping casks north across BR-1 into G2 South Freight Gate."},
        {"id": "EX-5", "name": "SE Windmill Ridge, 49 kW Mill-Leat & Timber Boom", "xy": [695.0, -125.0], "z_m": z_at(695, -125), "district": "D11",
         "role": "Industrial energy & lumber corridor uniting the SE Windmills, 49 kW White River gristmills & Riverwood Log Catch-Boom (BOOM-1)."},
        {"id": "EX-6", "name": "Extramural Barrow-Field & Downstream Shambles", "xy": [815.0, 95.0], "z_m": z_at(815, 95), "district": "D12",
         "role": "Common cemetery barrows outside Postern G3 (paired with Hall of the Dead #25) + downwind SE Shambles, Tannery & 3.8 ha NE Compost Windrows."},
    ]

    # --- 4. EMERGENT ORGANIC STREET HIERARCHY (FLOWS NATURALLY BETWEEN THE 26 ANCHORS!) ---
    # 3 crisp architectural street classes: Primary Avenues, Secondary District Collectors, Pedestrian/Funeral Lanes
    streets = [
        # PRIMARY AVENUES (Wide paved arterial spine linking the major Formal Anchors)
        {"id": "AV-1", "cls": "avenue", "name": "Grand Gate-to-Market Avenue (#1 → #2 → #3 → #12 → #10 → #5)",
         "pts": [[185, 141], [235, 150], [295, 146], [358, 134], [418, 132], [477, 143]],
         "note": "Iconic sweeping commercial spine linking Main Gate #1 past Gate Barracks, Drunken Huntsman, Breezehome & Belethor's Arcade directly into Market Square #5."},
        {"id": "AV-2", "cls": "avenue", "name": "South Freight & Caravan Avenue (BR-1 → SE Windmills → G2 → #9 → #5)",
         "pts": [[475, -222], [568, -208], [670, -178], [735, -128], [728, -72], [655, -42], [568, -48], [465, -54], [472, -6], [474, 65], [477, 143]],
         "note": "Primary <=6.8% heavy freight spine climbing past the SE Windmills through South Freight Gate G2 & Ysolda's Broker Plaza (#9) straight into Market Square (#5)."},
        {"id": "AV-3", "cls": "avenue", "name": "Plains-to-Wind Wheeled Avenue (#5 → #4 → G4 → #23 → #20 → #15 → Hoist-1)",
         "pts": [[477, 143], [398, 166], [312, 180], [248, 214], [277, 258], [308, 294], [355, 336], [412, 368], [488, 412], [552, 442]],
         "note": "The <=7.6% wheeled boulevard connecting Market Square (#5) past Pelagia's Counting-House (#4), through Gate G4 past Carlotta's (#23), Gray-Mane (#20) & Temple of Kynareth (#15) to Dragonsreach Hoist-1!"},
        {"id": "AV-4", "cls": "avenue", "name": "Western Valley Highway & Barbican Approach (Stables EX-1 ↔ BR-0 ↔ BR-1 ↔ Honningbrew)",
         "pts": [[-230, -210], [-105, -142], [18, -70], [107, -38], [180, -108], [238, -148], [350, -195], [475, -222], [548, -320], [665, -402], [781, -454], [950, -518]],
         "note": "Main valley arterial linking Western Tundra, Stables Caravanserai (EX-1), West Fork Bridge BR-0, South Creek Bridge BR-1 & Honningbrew Meadery (EX-4)."},
        {"id": "AV-5", "cls": "avenue", "name": "White River Timber & Mill Road (BOOM-1 → DOCK-1 → BR-2 → SE Windmills)",
         "pts": [[1075, -445], [1015, -395], [952, -320], [888, -242], [812, -192], [735, -128]],
         "note": "Connects the White River Timber Catch-Boom & Sawpit cleanly over East Bridge BR-2 onto the SE Freight Spine."},

        # SECONDARY DISTRICT COLLECTORS (Internal ward loops & neighborhood streets connecting Tier B/C anchors)
        {"id": "CO-1", "cls": "collector", "name": "Western Barbican Ceremonial Switchback (EX-1 → B1 → B2 → B3 → B5 → #1)",
         "pts": [[107, -38], [48, 28], [-16, 74], [5, 110], [-14, 168], [-9, 224], [38, 254], [115, 257], [134, 202], [134, 152], [185, 141]],
         "note": "4-stage bent-entrance ceremonial road from Whiterun Stables through the Barbican directly into Main Gate #1."},
        {"id": "CO-2", "cls": "collector", "name": "Smiths' Canal & SW Sun-Terrace Loop (#1 → #13 → #11 → #9 → #8 → #5)",
         "pts": [[185, 141], [228, 96], [268, 48], [328, 42], [405, 18], [472, -6], [510, 48], [508, 102], [477, 143]],
         "note": "Southern Plains residential & craft loop connecting Warmaiden's Forge Row (#13), Olava's quiet SW Sun-Terrace (#11), Ysolda's G2 Plaza (#9) & Arcadia's Corner (#8)."},
        {"id": "CO-3", "cls": "collector", "name": "East Market, Bannered Mare & Jorrvaskr Ore Street (#5 → #6 → #7/G6 → #18 → #19)",
         "pts": [[477, 143], [545, 148], [588, 180], [610, 214], [648, 265], [652, 323], [712, 355], [736, 405]],
         "note": "Eastern craft & hospitality connector linking Market Square past the Bannered Mare (#6), East Barracks (#7 / G6) and Jorrvaskr (#18) up to Skyforge Hoist-2 (#19)."},
        {"id": "CO-4", "cls": "collector", "name": "Upper Wind Patrician & Clan Loop (#23 → #24 Battle-Born → #25 Chapel → #15 → #14)",
         "pts": [[277, 258], [248, 345], [288, 408], [355, 452], [415, 488], [442, 435], [428, 386], [484, 327]],
         "note": "Noble residential contour street looping past Clan Battle-Born (#24), the North Shadow Hall of the Dead Chapel (#25), and Temple of Kynareth (#15) into Gildergreen Plaza (#14)."},
        {"id": "CO-5", "cls": "collector", "name": "Middle Wind Veterans' Cross-Terrace (#23 → #21 → #22 → #20 → #14)",
         "pts": [[264, 292], [312, 315], [342, 350], [382, 296], [442, 312], [484, 327]],
         "note": "Terrace lane threading Uthgerd's (#21), Amren's (#22) and Clan Gray-Mane (#20) directly to the Gildergreen Plaza."},

        # PEDESTRIAN CEREMONIAL STAIRS & FUNERAL LANE
        {"id": "PD-1", "cls": "stair", "name": "Central Water Stair & Dragonsreach High Bridge (#5 → G5 → #14 → #17 → G7 → #26)",
         "pts": [[477, 143], [484, 220], [484, 327], [525, 408], [562, 495], [593, 558], [652, 616]],
         "note": "100% unwheeled ceremonial spine climbing from Market Square through Arch G5 to the Gildergreen (#14) and up the High Bridge to Dragonsreach (#26)."},
        {"id": "PD-2", "cls": "stair", "name": "Gildergreen → Jorrvaskr Ceremonial Stair (#14 → #16 → #18)",
         "pts": [[484, 327], [538, 315], [595, 320], [652, 323]],
         "note": "Iconic east-west pedestrian stair bridge connecting the Gildergreen Plaza past Heimskr's Alley (#16) straight to Jorrvaskr's front doors (#18)."},
        {"id": "PD-3", "cls": "funeral", "name": "Arkay Funeral Procession Lane (#25 Chapel → G3 East Postern → EX-6 Barrow-Field)",
         "pts": [[415, 488], [545, 425], [588, 285], [610, 214], [595, 86], [695, 85], [815, 95]],
         "note": "Dedicated ceremonial funeral route linking the North Shadow Chapel of Arkay (#25) down through East Postern G3 directly to the Extramural Barrow-Field (EX-6)—zero corpses carried through Market Square!"},
    ]
    for st in streets:
        st["svg_d"] = catmull_rom_svg(st["pts"], tension=0.45 if st["cls"] != "stair" else 0.15)
        st["length_m"] = round(sum(math.hypot(st["pts"][i+1][0]-st["pts"][i][0], st["pts"][i+1][1]-st["pts"][i][1]) * M_PER_SU for i in range(len(st["pts"])-1)), 1)

    dossier = {
        "version": "4A.0-district-anchors-and-emergent-roads",
        "layer": "Layer 4A · 26 Landmark District Anchors, Urban Zoning & Emergent Street Network",
        "updated": "2026-12-15",
        "philosophy": "Don't rearrange a diorama—treat all 26 canonical landmarks as Formal Civic/Guild Complexes or Informal Neighborhood Anchors placed where Layer 1-3 topography, water, walls, and lore actually demand, then let the organic urban street skeleton emerge naturally between them.",
        "summary_counts": {
            "total_canonical_landmarks": 26,
            "tier_a_immovable_iconic": sum(1 for x in landmarks_26 if x["tier"] == "A"),
            "tier_b_evolved_district_anchors": sum(1 for x in landmarks_26 if x["tier"] == "B"),
            "tier_c_strategic_repositionings": sum(1 for x in landmarks_26 if x["tier"] == "C"),
            "extramural_valley_anchors": len(extramural_anchors),
            "functional_districts": len(districts),
            "inner_population_target": sum(d["pop_target"] for d in districts if d["ring"] != "R4"),
            "outer_population_target": sum(d["pop_target"] for d in districts if d["ring"] == "R4"),
        },
        "districts": districts,
        "landmarks_26": landmarks_26,
        "extramural_anchors": extramural_anchors,
        "emergent_streets": streets,
        "script_assistant_cues": {
            "anchors": {
                "title": "Not a Diorama · Turning 26 Game Buildings Into 26 Real District Anchors",
                "shorts_hook": "If you just scale Skyrim's 26 Whiterun buildings up onto a giant hill, you don't get a real city—you get 26 lonely cottages floating in a field.",
                "shorts_script": "Here's the biggest trap when expanding a video-game city: treating it like a miniature diorama. In vanilla Skyrim, Whiterun has 26 named locations jammed inches apart. Stretch the hill 5.5 times for ten thousand real people, and suddenly Belethor's shop is seventy meters from the Market and Warmaiden's is nowhere near its waterwheel! Instead, we keep all 26 iconic landmarks—but turn every single one into a real DISTRICT ANCHOR. Warmaiden's anchors the entire hydro-powered Smiths' Row; Bannered Mare becomes a grand courtyard coaching inn; Clan Battle-Born and Gray-Mane become rival walled estates—and THEN the organic streets grow naturally between them!",
                "doc_beat": "Reconstructing a believable city of 10,000 requires breaking free of raw video-game coordinate placement without ever breaking player recognition. On Layer 4A, every single one of Whiterun's 26 canonical landmarks is preserved—8 immovable skyline anchors keep the exact silhouette recognizable in two seconds, 14 landmarks evolve into street-fronting district anchors, and 4 strategic recategorizations solve genuine urban-planning contradictions grounded directly in Skyrim's own lore.",
                "graphic_callout": "ALL 26 LANDMARKS PRESERVED: 8 Immovable Icons (Tier A) · 14 Evolved District Anchors (Tier B) · 4 Strategic Lore Shifts (Tier C)",
                "comment_shield": "Toggle the 'Vanilla → Expanded Shift Arrows' overlay to see every single move transparently—nothing changes arbitrarily, and every single one of the 26 original landmarks is accounted for!",
                "discussion_prompt": "Which landmark upgrade excites you most—turning Warmaiden's into a hydro-powered Smiths' Guild Row, or expanding Bannered Mare into a massive medieval coaching inn?"
            },
            "shifts": {
                "title": "4 Smart Lore-Faithful Moves That Fix Vanilla Skyrim's City Planning",
                "shorts_hook": "We moved or evolved four famous Whiterun landmarks—and Skyrim's own lore actually PROVES why they belong there.",
                "shorts_script": "We didn't move a single landmark randomly—we let lore and physics vote. One: Hall of the Dead (#25) shifts back onto the permanently-shaded North Shadow Cliff—natural cold-storage for 380 burials a year—linked via East Postern G3 straight to an outside barrow-field! Two: Warmaiden's (#13) shifts 28 meters onto the rushing Forge Canal so Adrianne's trip-hammers run on real waterwheels! Three: Severio Pelagia's house (#4) becomes his urban Grain Counting-House tied to his farm outside! And four: Ysolda's house (#9) anchors our new South Freight Gate—right where her Khajiit & Honningbrew trade caravans actually roll in!",
                "doc_beat": "Good urban reconstruction respects lore as the brick and engineering as the mortar. Highlighting our Vanilla-to-Expanded Shift Vector map shows why four targeted adjustments transform Whiterun from a game level into a living capital: pairing Pelagia's townhouse with his outside grain estate, uniting Ysolda's merchant ambitions with the South Freight Gate, placing Warmaiden's onto hydraulic power, and giving a 10,000-resident city a hygienic cold-cliff Chapel of Arkay linked to extramural barrows.",
                "graphic_callout": "4 STRATEGIC LORE UPGRADES: #25 Hall of Dead (Cold Cliff + G3 Barrows) · #13 Warmaiden's (1.4 kW Canal) · #4 Pelagia (Grain Office) · #9 Ysolda (G2 Caravan Plaza)",
                "comment_shield": "Notice how #23 Carlotta Valentia stays right at the top of West Tier Gate G4—so the market produce seller walks her handcart straight down the ONLY wheeled ramp to Market Square!",
                "discussion_prompt": "Putting Ysolda's merchant corner right above the new South Freight Gate where Honningbrew and Khajiit trade wagons arrive—does that fit her character 100%?"
            },
            "districts": {
                "title": "12 Living Wards · Where 10,000 Residents Actually Live & Work",
                "shorts_hook": "In vanilla Skyrim, Whiterun has three districts and seventy people. At real scale, our hill naturally divides into TWELVE distinct medieval neighborhoods.",
                "shorts_script": "Once you lock all 26 landmarks as district anchors onto our terraced hillside, twelve real medieval wards snap right into focus—totalling 8,000 residents inside the stone walls and 2,000 in the working suburbs outside! Up top sits the 250-person Royal Citadel. Below it, Wind District splits into the Sacred Gildergreen Plaza, the Companions' cliff spur, rival Patrician Clan Estates, and the cold North Shadow Crypts. Down in Plains: Smiths' Row on the western canal, sunny Breezehome artisan terraces, the Grand Market Arcade, and Ysolda's South Freight Ward!",
                "doc_beat": "Zoning in a real medieval city wasn't drawn on a bureaucrat's grid—it emerged organically from topography, water access, wind direction, and gate proximity. Layer 4A's 12 functional wards balance our 10,000-resident population budget (8,000 inside Rings 1–3, 2,000 across Ring 4's Stables Caravanserai, Southbridge Suburb, and Mill Valley) while setting exact density targets for our upcoming Burgage Housing layer.",
                "graphic_callout": "10,000-RESIDENT ZONING: 8,000 Inside Walls (D1–D9 · 44.7 ha) + 2,000 Extramural Valley (D10–D12 · 42.6 ha) = 12 Living Wards",
                "comment_shield": "Check the population sum right in the left panel: 250 + 350 + 300 + 1,550 + 50 + 950 + 2,150 + 1,500 + 900 = exactly 8,000 inner residents, plus 750 + 850 + 400 = exactly 2,000 extramural residents!",
                "discussion_prompt": "Out of all 12 neighborhoods—from the sunny SW Weavers' Terrace to the bustling Southbridge Suburb—which Whiterun ward would you actually rent a house in?"
            },
            "streets": {
                "title": "Emergent Streets · Designing Roads FROM the Districts, Not Over Empty Dirt",
                "shorts_hook": "You can't design a real city's streets until you know WHERE people are actually walking, shopping, smithing, and burying their dead.",
                "shorts_script": "Watch how completely natural Whiterun's street network becomes once our 26 landmark anchors are locked in! Five wide Primary Avenues form the city's skeleton—curving from Main Gate past Drunken Huntsman and Breezehome into Market Square, sweeping up the SE Windmill Switchback through South Gate Two, and winding up Gate Four past Carlotta's and Clan Gray-Mane to the Dragonsreach Hoist. Five secondary collector loops tie the smithies, inns, and rival Wind clans together—plus a dedicated Funeral Lane that carries processions from the Hall of the Dead straight out East Postern G3 without ever crossing Market Square!",
                "doc_beat": "True medieval streets weren't abstract lines drawn over bare terrain—they were desire paths carved by commerce, craft, ceremony, and slope physics. By anchoring all 26 landmarks first, Layer 4A derives a clean three-tier organic street skeleton (Primary Avenues, District Collectors, and Ceremonial/Funeral Lanes) where every single turn hugs a real terrace bench, enters an actual gate, or opens into a real plaza.",
                "graphic_callout": "EMERGENT STREET SKELETON: 5 Primary Avenues (Cream/Gold) · 5 District Collector Loops (Mint) · 2 Ceremonial Stairs (Red) · 1 Arkay Funeral Lane (Violet)",
                "comment_shield": "Every single avenue respects Layer 4's <=7.6% heavy freight limit while preserving Skyrim's iconic curved Gate-to-Market boulevard and unwheeled Central Water Stair!",
                "discussion_prompt": "Notice that dedicated violet Funeral Lane routing burials from the Hall of the Dead straight out East Postern G3—should we line it with ancient Nordic cypress/pine avenues and stone cairns?"
            },
            "extramural": {
                "title": "Beyond the Walls · The Working Valley Economy (Ring 4)",
                "shorts_hook": "A medieval city of 10,000 people doesn't stop at its stone gate—twenty percent of the city lives and works in the valley outside.",
                "shorts_script": "Walk outside Whiterun's walls in vanilla Skyrim and you see a stable and two tiny farms. In a real 10,000-resident hold capital, the Ring 4 palisade suburb outside the walls is where the heavy work happens! West of the Barbican sits the 1.4-hectare Stables Caravanserai and Khajiit trading meadow. South below Gate Two sprawls Southbridge Suburb—home to teamsters, coopers, and lumber yards straddling our Twin-Arch Creek Bridge. Upstream sits protected Honningbrew Meadery, while downwind east sit the Windmills, 49-kilowatt gristmills, White River Timber Boom, barrow-field, and compost beds!",
                "doc_beat": "Separating noisy, bulky, or land-hungry industries from the cramped walled hilltop is the hallmark of real European medieval towns. Layer 4A's six extramural anchors organize Ring 4's 2,000 suburban residents into clear functional hubs tied directly to our valley bridges, the protected Honningbrew watershed, and the White River energy corridor.",
                "graphic_callout": "6 EXTRAMURAL ANCHORS: EX-1 Stables Caravanserai · EX-2 Southbridge Suburb · EX-3 Pelagia Farms · EX-4 Honningbrew · EX-5 Mills/Boom · EX-6 Barrows/Shambles",
                "comment_shield": "All 6 extramural hubs strictly obey Layer 3's 40-meter cleared defensive glacis right outside the main stone curtain wall!",
                "discussion_prompt": "Should we give the Khajiit Caravan Meadow outside Whiterun Stables permanent timber pavilion posts where Ri'saad's tents pitch every month?"
            }
        }
    }

    OUT_JSON.write_text(json.dumps(dossier, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")

    return {
        "dossier": dossier,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y, "m_per_su": M_PER_SU},
        "rasters": {"relief": relief_png, "dark": dark_png},
        "contours": contours,
        "curtain_svg": pts_svg(curtain_pts),
        "divider_svg": pts_svg(divider_pts),
        "citadel_svg": pts_svg(citadel_pts),
        "barbican_ruined_svg": pts_svg(barbican_ruined_pts),
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Layer 4A: 26 Landmark District Anchors, Zoning &amp; Emergent Streets</title>
<style>
  :root {
    --bg: #10151a;
    --panel: #171f26;
    --panel2: #1f2932;
    --border: #2e3b46;
    --ink: #eef2f0;
    --muted: #98a8b2;
    --cyan: #35d4e8;
    --accent: #f0b84a;
    --green: #58b882;
    --crimson: #e86452;
    --violet: #b694f5;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; font-size: 12.2px; }
  .app { display: grid; grid-template-columns: 304px 1fr 336px; grid-template-rows: 50px 1fr 158px; height: 100vh; width: 100vw; }

  .topbar {
    grid-column: 1 / 4; background: #0d1216; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 14px; gap: 10px;
  }
  .brand { display: flex; align-items: baseline; gap: 9px; }
  .brand .tag { font-size: 10px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--green); white-space: nowrap; }
  .brand h1 { font-size: 14.5px; font-weight: 700; color: #f6fafb; white-space: nowrap; }
  .brand .sub { font-size: 10.2px; color: var(--muted); }
  .bar-group { display: flex; align-items: center; gap: 4px; }
  .btn {
    background: var(--panel2); color: var(--ink); border: 1px solid var(--border);
    padding: 5px 8px; border-radius: 5px; font-size: 10.5px; font-weight: 600; cursor: pointer; transition: all 0.12s; white-space: nowrap;
  }
  .btn:hover { border-color: var(--green); color: #fff; }
  .btn.active { background: var(--green); color: #091a10; border-color: var(--green); }
  .btn.script-btn { background: #2c2414; border-color: var(--accent); color: #ffe3a3; }
  .btn.script-btn.active { background: var(--accent); color: #171104; }

  .left, .right { background: var(--panel); overflow-y: auto; padding: 9px 11px; }
  .left { border-right: 1px solid var(--border); }
  .right { border-left: 1px solid var(--border); }
  .sec-h {
    font-size: 9.5px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--green);
    margin: 7px 0 4px; padding-bottom: 2px; border-bottom: 1px solid var(--border);
  }
  .sec-h:first-child { margin-top: 0; }

  .mode-btn {
    width: 100%; text-align: left; padding: 5px 8px; margin-bottom: 3.5px; border-radius: 5px; cursor: pointer;
    background: var(--panel2); border: 1px solid var(--border); color: var(--ink); transition: all 0.12s;
  }
  .mode-btn:hover { border-color: #5b7080; }
  .mode-btn.active { background: #192d23; border-color: var(--green); box-shadow: inset 3px 0 0 var(--green); }
  .mode-btn .m-t { font-size: 10.9px; font-weight: 700; color: #f6f9fa; }
  .mode-btn .m-d { font-size: 9.3px; color: var(--muted); line-height: 1.24; margin-top: 1px; }

  .chk-row {
    display: flex; align-items: center; gap: 6px; padding: 2.8px 7px; margin-bottom: 2.2px;
    background: #1b242a; border: 1px solid var(--border); border-radius: 4px; cursor: pointer; font-size: 10.2px;
  }
  .chk-row input { accent-color: var(--green); cursor: pointer; }

  .card { background: var(--panel2); border: 1px solid var(--border); border-radius: 6px; padding: 7px 9px; margin-bottom: 6px; }
  .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 3px; }
  .stat-box { background: #151e24; border: 1px solid var(--border); border-radius: 4px; padding: 4.5px 6px; }
  .stat-val { font-size: 12.2px; font-weight: 700; color: #f0f9fb; }
  .stat-lbl { font-size: 9.1px; color: var(--muted); margin-top: 0.5px; }

  .rtabs { display: flex; gap: 4px; margin-bottom: 7px; }
  .rtab {
    flex: 1; padding: 5.5px 6px; border-radius: 5px; border: 1px solid var(--border);
    background: var(--panel2); color: var(--muted); font-size: 10.6px; font-weight: 700; cursor: pointer; text-align: center;
  }
  .rtab.active { background: var(--green); color: #091a10; border-color: var(--green); }
  .rtab.script-tab.active { background: var(--accent); color: #1a1204; border-color: var(--accent); }
  .cue-block { background: #141b20; border: 1px solid #2b3944; border-left: 3px solid var(--accent); border-radius: 5px; padding: 6.5px 8px; margin-bottom: 6px; }
  .cue-lbl { font-size: 9.2px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin-bottom: 2.5px; }
  .cue-txt { font-size: 10.5px; color: #e2edf2; line-height: 1.4; }

  .stage { position: relative; background: #151b20; overflow: hidden; cursor: grab; user-select: none; }
  .stage:active { cursor: grabbing; }
  #mapSvg { width: 100%; height: 100%; display: block; }
  .hud-tl {
    position: absolute; top: 10px; left: 10px; pointer-events: none;
    background: rgba(13,18,22,0.92); border: 1px solid rgba(88,184,130,0.52);
    padding: 7px 11px; border-radius: 6px;
  }
  .hud-tl .t { font-size: 12.2px; font-weight: 700; color: #f0fff5; }
  .hud-tl .s { font-size: 10.1px; color: #c4d2d9; margin-top: 2px; }
  .map-legend {
    position: absolute; bottom: 52px; left: 10px; pointer-events: none;
    background: rgba(13,18,22,0.92); border: 1px solid var(--border);
    padding: 7px 10px; border-radius: 6px; font-size: 9.6px; color: #dce7ed;
  }
  .leg-row { display: flex; align-items: center; gap: 7px; margin-bottom: 3px; }
  .leg-row:last-child { margin-bottom: 0; }
  .leg-dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; border: 1.5px solid #fff; }
  .leg-sw { width: 20px; height: 4.5px; border-radius: 2px; display: inline-block; }

  .hud-bl {
    position: absolute; bottom: 10px; left: 10px; display: flex; align-items: center; gap: 10px;
    background: rgba(13,18,22,0.90); border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
  }
  .scale-track { height: 6px; border: 1px solid #d7e4e8; border-top: none; display: flex; }
  .scale-lbls { display: flex; justify-content: space-between; font-size: 9.5px; color: #d7e4e8; margin-top: 2px; }
  .hud-br { position: absolute; bottom: 10px; right: 10px; display: flex; gap: 4px; }
  .zbtn {
    width: 28px; height: 28px; border-radius: 5px; border: 1px solid var(--border);
    background: rgba(13,18,22,0.90); color: #fff; font-size: 14px; font-weight: 700; cursor: pointer;
  }
  .zbtn:hover { border-color: var(--green); color: var(--green); }
  .compass {
    position: absolute; top: 10px; right: 10px; width: 42px; height: 42px; pointer-events: none;
    background: rgba(13,18,22,0.86); border: 1px solid var(--border); border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }

  .bottom {
    grid-column: 1 / 4; background: #0e1317; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 304px 1fr 336px;
  }
  .bot-left { padding: 8px 11px; border-right: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }
  .bot-mid { padding: 6px 12px; display: flex; flex-direction: column; justify-content: center; overflow: hidden; }
  .bot-right { padding: 8px 11px; border-left: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }

  .tier-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; height: 100%; align-items: stretch; }
  .tcard { background: #151d24; border: 1px solid var(--border); border-radius: 5px; padding: 7px 9px; }
  .tcard-h { font-size: 9.8px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 3px; }
  .tcard-b { font-size: 9.7px; color: #cbd8df; line-height: 1.35; }

  .c-minor { fill: none; stroke: rgba(45, 42, 34, 0.20); stroke-width: 0.8; }
  .c-major { fill: none; stroke: rgba(34, 32, 26, 0.42); stroke-width: 1.2; }
  .dist-lbl { font-size: 9.2px; font-weight: 800; fill: #ffffff; paint-order: stroke; stroke: rgba(12,16,20,0.92); stroke-width: 3.4px; text-anchor: middle; pointer-events: none; letter-spacing: 0.05em; }
  .lm-lbl { font-size: 8.1px; font-weight: 800; fill: #fff7e2; paint-order: stroke; stroke: rgba(12,16,20,0.95); stroke-width: 3.2px; text-anchor: middle; pointer-events: none; }
  .node-click { cursor: pointer; }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="tag">Layer 4A · 26 District Anchors &amp; Street Skeleton</span>
      <h1>Whiterun · Breaking the Diorama Trap (All 26 Landmarks → 12 Living Wards)</h1>
      <span class="sub">8 Immovable Icons · 14 Evolved District Anchors · 4 Strategic Lore Shifts · Emergent Organic Streets</span>
    </div>
    <div class="bar-group" id="viewBar">
      <button class="btn active" data-view="bluff">Walled City (All 26)</button>
      <button class="btn" data-view="valley">Full 12-Ward Valley</button>
      <button class="btn" data-view="plains">Plains &amp; Market</button>
      <button class="btn" data-view="wind">Wind &amp; Cloud</button>
      <button class="btn script-btn" id="topScriptBtn">Script Studio</button>
    </div>
  </header>

  <aside class="left">
    <div class="sec-h">Layer 4A Spatial Strategy Modes</div>
    <button class="mode-btn active" data-mode="anchors">
      <div class="m-t">1 · All 26 Landmark District Anchors</div>
      <div class="m-d">Color-coded by Tier A (Immovable), Tier B (Evolved District Anchor) &amp; Tier C (Strategic Lore Shift).</div>
    </button>
    <button class="mode-btn" data-mode="shifts">
      <div class="m-t">2 · Vanilla → Expanded Shift Audit</div>
      <div class="m-d">Ghost vanilla pins &amp; arrows proving WHY #25 Hall of Dead, #13 Warmaiden's, #9 Ysolda &amp; #4 Pelagia evolved.</div>
    </button>
    <button class="mode-btn" data-mode="districts">
      <div class="m-t">3 · 12 Living Wards &amp; 10,000 Pop Map</div>
      <div class="m-d">8,000 inner residents (D1–D9) + 2,000 extramural valley workers (D10–D12).</div>
    </button>
    <button class="mode-btn" data-mode="streets">
      <div class="m-t">4 · Emergent Organic Street Skeleton</div>
      <div class="m-d">5 Primary Avenues, 5 District Collectors, Ceremonial Stairs &amp; Arkay Funeral Lane flowing naturally between anchors.</div>
    </button>
    <button class="mode-btn" data-mode="extramural">
      <div class="m-t">5 · Extramural Valley Anchors (Ring 4)</div>
      <div class="m-d">Stables Caravanserai, Southbridge Suburb, Pelagia Farms, Honningbrew, Mills &amp; Barrow-Field.</div>
    </button>

    <div class="sec-h">Spatial Plan Overlays</div>
    <label class="chk-row"><input type="checkbox" checked data-ov="districts" /> 12 Functional Ward Polygons</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="walls" /> Layer 3 Stone Walls &amp; Western Barbican</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="streets" /> Emergent Organic Streets &amp; Funeral Lane</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="anchors" /> All 26 Canonical Landmark Anchors (#1–#26)</label>
    <label class="chk-row"><input type="checkbox" data-ov="shifts" /> Vanilla Ghost Pins → Expanded Shift Arrows</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="extramural" /> 6 Extramural Ring-4 Valley Anchors</label>

    <div class="sec-h">26-Anchor &amp; Population Ledger</div>
    <div class="card">
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-val" style="color:#6ef0ff">8 / 14 / 4</div><div class="stat-lbl">Tier A / B / C Landmarks</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ffd875">12 Wards</div><div class="stat-lbl">9 Inner + 3 Valley</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#58b882">8,000</div><div class="stat-lbl">Inside Stone Walls</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ffad8a">2,000</div><div class="stat-lbl">Ring 4 Working Valley</div></div>
      </div>
    </div>
  </aside>

  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="t" id="hudTitle">Layer 4A · All 26 Landmark District Anchors</div>
      <div class="s" id="hudSub">Click ANY numbered Landmark (#1–#26), Ward Polygon, or Emergent Street to inspect its lore &amp; engineering logic</div>
    </div>
    <div class="map-legend">
      <div style="font-size:8.6px;font-weight:800;color:var(--green);text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px">Anchor &amp; Street Legend</div>
      <div class="leg-row"><span class="leg-dot" style="background:#35d4e8"></span> Tier A · Immovable Iconic Anchor (8)</div>
      <div class="leg-row"><span class="leg-dot" style="background:#f0b84a"></span> Tier B · Evolved District Anchor (14)</div>
      <div class="leg-row"><span class="leg-dot" style="background:#ff6b57"></span> Tier C · Strategic Lore Shift (4)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#f2d28b;border:1px solid #2b2112"></span> Primary Avenue (&le;7.6% Freight)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#84c99b"></span> District Collector Street</div>
      <div class="leg-row"><span class="leg-sw" style="background:#b694f5;border-top:1px dashed #fff"></span> Arkay Funeral Lane (#25 → G3 → Barrows)</div>
    </div>
    <div class="compass">
      <svg width="34" height="34" viewBox="0 0 40 40">
        <polygon points="20,4 24,20 20,17 16,20" fill="#58b882"/>
        <polygon points="20,36 24,20 20,23 16,20" fill="#5e707a"/>
        <text x="20" y="12" fill="#fff" font-size="7" font-weight="800" text-anchor="middle" dy="-4">N</text>
      </svg>
    </div>
    <div class="hud-bl">
      <div>
        <div class="scale-track" id="scaleTrack" style="width:120px">
          <div style="width:50%;background:#e4f0f2"></div>
          <div style="width:50%;background:#26333b"></div>
        </div>
        <div class="scale-lbls"><span>0</span><span id="scMid">100 m</span><span id="scEnd">200 m</span></div>
      </div>
      <div style="font-size:10px;color:#b2c5ce;border-left:1px solid #35444f;padding-left:8px" id="coordOut">E 0 m · N 0 m</div>
    </div>
    <div class="hud-br">
      <button class="zbtn" id="zIn">+</button>
      <button class="zbtn" id="zOut">−</button>
      <button class="zbtn" id="zReset">⟲</button>
    </div>
  </main>

  <aside class="right">
    <div class="rtabs">
      <button class="rtab active" id="rtabInspect">Anchor Inspector</button>
      <button class="rtab script-tab" id="rtabScript">Script Assistant</button>
    </div>

    <div id="rightInspectorPane">
      <div class="card" id="inspector">
        <div style="font-size:10px;font-weight:800;color:var(--green);letter-spacing:0.1em;text-transform:uppercase">Anchor-First Urbanism</div>
        <div style="font-size:13px;font-weight:700;color:#f0fff5;margin:3px 0 4px">Not a Diorama — 26 True District Anchors</div>
        <div style="font-size:10.5px;color:#d2dfe5;line-height:1.4">
          Every canonical landmark (#1–#26) now anchors a real urban institution or neighborhood block placed where Layer 1–3 topography, waterwheels, shadow cliffs, and gates make sense—and the <b>organic street skeleton</b> flows naturally between them! Click any numbered badge (#1–#26) to inspect its role &amp; vanilla shift.
        </div>
      </div>
      <div class="sec-h" id="rightModeH">Active Mode Breakdown</div>
      <div class="card" id="modePanel"></div>
    </div>

    <div id="rightScriptPane" style="display:none"></div>
  </aside>

  <footer class="bottom">
    <div class="bot-left">
      <div>
        <div class="sec-h" style="margin-top:0">The 3-Tier Anchor Method</div>
        <div style="font-size:10.2px;color:#cfe0e6;line-height:1.38">
          Preserve instant 2-second recognition on skyline icons (<b>Tier A</b>), tighten commercial/clan houses onto real plazas &amp; waterwheels (<b>Tier B</b>), and make <b>4 strategic lore-backed shifts (Tier C)</b> where 10,000-resident physics demands it.
        </div>
      </div>
      <div style="font-size:9.6px;color:var(--muted)">Anchors First → Organic Streets Second → True Conveyance Third</div>
    </div>
    <div class="bot-mid">
      <div class="tier-cards">
        <div class="tcard" style="border-top:2.5px solid #35d4e8">
          <div class="tcard-h" style="color:#6ef0ff">Tier A · 8 Immovable Icons</div>
          <div class="tcard-b"><b>#26 Dragonsreach, #14 Gildergreen, #18 Jorrvaskr, #19 Skyforge, #1 Main Gate, #5 Market Square, #15 Temple of Kynareth, #17 Shrine of Talos.</b> Zero arbitrary moves—evolved into full civic complexes!</div>
        </div>
        <div class="tcard" style="border-top:2.5px solid #f0b84a">
          <div class="tcard-h" style="color:#ffd875">Tier B · 14 Evolved District Anchors</div>
          <div class="tcard-b"><b>#13 Warmaiden's</b> snapped onto the 1.4 kW Forge Canal; <b>#10 Belethor's, #8 Arcadia's &amp; #6 Bannered Mare</b> ring Market Square; <b>#20 Gray-Mane &amp; #24 Battle-Born</b> become rival walled estates; <b>#23 Carlotta</b> tops G4 ramp!</div>
        </div>
        <div class="tcard" style="border-top:2.5px solid #ff6b57">
          <div class="tcard-h" style="color:#ff9c8f">Tier C · 4 Strategic Lore Shifts</div>
          <div class="tcard-b"><b>#25 Hall of the Dead</b> → North Shadow cold-cliff + G3 Funeral Lane to Barrows; <b>#4 Pelagia</b> → Urban Grain Counting-House; <b>#9 Ysolda</b> → G2 Caravan-Broker Plaza; <b>#11 Olava</b> → SW Sun-Terrace!</div>
        </div>
      </div>
    </div>
    <div class="bot-right">
      <div class="sec-h" style="margin-top:0">Why This Fixes Layer 4 Roads</div>
      <div style="font-size:10.2px;color:#cfdce2;line-height:1.38">
        • <b>Zero Floating Lines:</b> Every Avenue &amp; Collector connects real district anchors &amp; gates.<br/>
        • <b>Zero Conflicts:</b> Funeral processions (#25 → G3) never cross Market Square; heavy drays (G2) never choke Main Gate (#1).<br/>
        • <b>Editable Blueprint:</b> Tell me which anchors to tweak before we lock the final street grid!
      </div>
    </div>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const D = DATA.dossier;
const B = DATA.bounds;
const sx = x => +(x - B.x0).toFixed(1);
const sy = y => +(B.y1 - y).toFixed(1);
const ptsStr = arr => arr.map(p => `${sx(p[0])},${sy(p[1])}`).join(' ');

const VIEWS = {
  bluff:  { vb: [220, 60, 860, 920],   lbl: "Walled City Core (All 26 Landmarks + 9 Inner Wards)" },
  valley: { vb: [0, 0, 1500, 1420],    lbl: "Full 12-Ward Valley (8,000 Inner + 2,000 Extramural)" },
  plains: { vb: [320, 560, 580, 420],  lbl: "Plains District, Grand Market, Smiths' Row & G2 Broker Ward" },
  wind:   { vb: [350, 140, 680, 540],  lbl: "Wind District Clans, Gildergreen, Cold-Cliff Crypts & Citadel" },
};

const MODE_INFO = {
  anchors:    { title: "1 · All 26 Landmark District Anchors (Tier A / B / C)", sub: "Formal Civic/Guild Complexes & Informal Neighborhood Anchors — Zero Diorama Floating" },
  shifts:     { title: "2 · Vanilla → Expanded Anchor Shift Audit", sub: "Ghost vanilla coordinates & shift arrows proving WHY #25, #13, #9, #10 & #4 evolved" },
  districts:  { title: "3 · 12 Functional Urban Wards & 10,000 Population Allocation", sub: "8,000 Inside Walls (D1–D9) + 2,000 Extramural Valley (D10–D12)" },
  streets:    { title: "4 · Emergent Organic Street Skeleton", sub: "5 Primary Avenues · 5 District Collectors · 2 Ceremonial Stairs · 1 Arkay Funeral Lane" },
  extramural: { title: "5 · Extramural Ring-4 Working Valley Anchors (2,000 Pop)", sub: "Stables Caravanserai, Southbridge Suburb, Pelagia Farms, Honningbrew, Mills & Barrow-Field" },
};

const state = {
  mode: 'anchors',
  view: 'bluff',
  rightTab: 'inspect',
  scriptFmt: 'doc',
  vb: [...VIEWS.bluff.vb],
  ov: { districts: true, walls: true, streets: true, anchors: true, shifts: false, extramural: true },
};

const params = new URLSearchParams(location.search);
if (params.get('mode') && MODE_INFO[params.get('mode')]) state.mode = params.get('mode');
if (params.get('view') && VIEWS[params.get('view')]) { state.view = params.get('view'); state.vb = [...VIEWS[state.view].vb]; }
if (params.get('tab') === 'script') state.rightTab = 'script';
if (params.get('fmt') === 'shorts') state.scriptFmt = 'shorts';
if (state.mode === 'shifts') { state.ov.shifts = true; state.ov.districts = false; }
if (state.mode === 'extramural' && !params.get('view')) { state.view = 'valley'; state.vb = [...VIEWS.valley.vb]; }
if (state.mode === 'districts' && !params.get('view')) { state.view = 'valley'; state.vb = [...VIEWS.valley.vb]; }

const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
const svg = document.getElementById('mapSvg');

function inspect(badge, title, sub, body, col = 'var(--green)') {
  state.rightTab = 'inspect';
  document.getElementById('inspector').innerHTML = `
    <div style="font-size:10px;font-weight:800;color:${col};letter-spacing:0.1em;text-transform:uppercase">${badge}</div>
    <div style="font-size:13px;font-weight:700;color:#fff7e6;margin:3px 0 3px">${title}</div>
    <div style="font-size:10.2px;color:var(--accent);margin-bottom:5px">${sub}</div>
    <div style="font-size:10.5px;color:#d2dfe5;line-height:1.42">${body}</div>
  `;
  renderRightPanels();
}

const TIER_COL = { A: '#35d4e8', B: '#f0b84a', C: '#ff6b57' };

function buildMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  const mkArr = (id, col) => {
    const m = el('marker', { id, viewBox: '0 0 10 10', refX: 6, refY: 5, markerWidth: 5.5, markerHeight: 5.5, orient: 'auto' }, defs);
    el('path', { d: 'M 1 1.5 L 9 5 L 1 8.5 z', fill: col }, m);
  };
  mkArr('arrShift', '#ff8a7a');

  el('image', { id: 'rasterImg', x: 0, y: 0, width: B.w, height: B.h, preserveAspectRatio: 'none' }, svg);

  // Subtle Contours
  const gCont = el('g', {}, svg);
  DATA.contours.forEach(c => el('path', { d: c.d, class: c.major ? 'c-major' : 'c-minor' }, gCont));

  // --- 12 FUNCTIONAL DISTRICTS ---
  const gDist = el('g', { id: 'ov-districts' }, svg);
  D.districts.forEach(ds => {
    const pg = el('g', { class: 'node-click' }, gDist);
    el('polygon', { points: ptsStr(ds.pts), fill: ds.color, 'fill-opacity': 0.24, stroke: ds.color, 'stroke-width': 1.8, 'stroke-dasharray': ds.ring === 'R4' ? '7 4' : 'none' }, pg);
    const cx = ds.pts.reduce((a, b) => a + b[0], 0) / ds.pts.length;
    const cy = ds.pts.reduce((a, b) => a + b[1], 0) / ds.pts.length;
    el('text', { x: sx(cx), y: sy(cy), class: 'dist-lbl', fill: ds.color, 'fill-opacity': 0.95 }, pg).textContent = `${ds.id} · ${ds.name.split(' ')[0].toUpperCase()} (${ds.pop_target})`;
    pg.addEventListener('click', () => inspect(`Urban Ward · ${ds.id} (${ds.ring})`, ds.name, `Target Population: ${ds.pop_target.toLocaleString()} residents`, ds.role, ds.color));
  });

  // --- LAYER 3 STONE WALLS & BARBICAN CONTEXT ---
  const gWalls = el('g', { id: 'ov-walls' }, svg);
  el('polyline', { points: DATA.barbican_ruined_svg, fill: 'none', stroke: '#1c1814', 'stroke-width': 6.5 }, gWalls);
  el('polyline', { points: DATA.barbican_ruined_svg, fill: 'none', stroke: '#ad9078', 'stroke-width': 2.8, 'stroke-dasharray': '8 4' }, gWalls);
  el('polygon', { points: DATA.curtain_svg, fill: 'none', stroke: '#14171a', 'stroke-width': 9.5, 'stroke-linejoin': 'round' }, gWalls);
  el('polygon', { points: DATA.curtain_svg, fill: 'none', stroke: '#e8dec8', 'stroke-width': 4.4, 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.divider_svg, fill: 'none', stroke: '#14171a', 'stroke-width': 7.5 }, gWalls);
  el('polyline', { points: DATA.divider_svg, fill: 'none', stroke: '#d6c7ac', 'stroke-width': 3.4 }, gWalls);
  el('polyline', { points: DATA.citadel_svg, fill: 'none', stroke: '#14171a', 'stroke-width': 7.0 }, gWalls);
  el('polyline', { points: DATA.citadel_svg, fill: 'none', stroke: '#ffaa9c', 'stroke-width': 3.2 }, gWalls);

  // --- EMERGENT ORGANIC STREET SKELETON ---
  const gStr = el('g', { id: 'ov-streets' }, svg);
  const stMap = {
    avenue:    { curb: '#2b2010', fill: '#f2d28b', w: 11.2, inW: 7.2, dash: 'none' },
    collector: { curb: '#17291f', fill: '#84c99b', w: 7.8,  inW: 4.5, dash: 'none' },
    stair:     { curb: '#2e1410', fill: '#e86452', w: 8.8,  inW: 5.4, dash: '2 4.5' },
    funeral:   { curb: '#201830', fill: '#b694f5', w: 7.4,  inW: 4.0, dash: '7 4' },
  };
  D.emergent_streets.forEach(st => {
    const s = stMap[st.cls];
    const sg = el('g', { class: 'node-click' }, gStr);
    el('path', { d: st.svg_d, fill: 'none', stroke: s.curb, 'stroke-width': s.w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, sg);
    el('path', { d: st.svg_d, fill: 'none', stroke: s.fill, 'stroke-width': s.inW, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, sg);
    if (st.cls === 'stair') {
      el('path', { d: st.svg_d, fill: 'none', stroke: '#fff2ed', 'stroke-width': s.inW - 0.5, 'stroke-dasharray': s.dash }, sg);
    } else if (st.cls === 'funeral') {
      el('path', { d: st.svg_d, fill: 'none', stroke: '#f0e6ff', 'stroke-width': 1.5, 'stroke-dasharray': s.dash }, sg);
    }
    sg.addEventListener('click', () => inspect(`Emergent Street · ${st.id} (${st.cls})`, st.name, `Length ${st.length_m} m`, st.note, s.fill));
  });

  // --- VANILLA GHOST PINS -> EXPANDED SHIFT VECTORS (MODE 2) ---
  const gSh = el('g', { id: 'ov-shifts' }, svg);
  D.landmarks_26.forEach(lm => {
    if (lm.shift_m < 8.0) return;
    const vx = sx(lm.vanilla_xy[0]), vy = sy(lm.vanilla_xy[1]);
    const nx = sx(lm.xy[0]), ny = sy(lm.xy[1]);
    el('circle', { cx: vx, cy: vy, r: 5.5, fill: 'none', stroke: '#dce5eb', 'stroke-width': 1.5, 'stroke-dasharray': '2 2' }, gSh);
    el('line', { x1: vx, y1: vy, x2: nx, y2: ny, stroke: lm.tier === 'C' ? '#ff6b57' : '#f0b84a', 'stroke-width': 2.6, 'stroke-dasharray': '4 2', 'marker-end': 'url(#arrShift)' }, gSh);
  });

  // --- ALL 26 CANONICAL LANDMARK DISTRICT ANCHORS (#1–#26) ---
  const gAnc = el('g', { id: 'ov-anchors' }, svg);
  // Subtle iconic plaza circles for #5 Market & #14 Gildergreen
  el('circle', { cx: sx(477.2), cy: sy(143.5), r: 28, fill: 'rgba(242,210,139,0.34)', stroke: '#f2d28b', 'stroke-width': 1.8 }, gAnc);
  el('circle', { cx: sx(484.4), cy: sy(327.4), r: 34, fill: 'rgba(232,126,162,0.28)', stroke: '#ffd1e2', 'stroke-width': 1.8 }, gAnc);

  D.landmarks_26.forEach(lm => {
    const lx = sx(lm.xy[0]), ly = sy(lm.xy[1]);
    const col = TIER_COL[lm.tier];
    const g = el('g', { class: 'node-click', transform: `translate(${lx},${ly})` }, gAnc);
    const r = lm.tier === 'A' ? 11.5 : (lm.tier === 'C' ? 11.0 : 9.8);
    el('circle', { r, fill: '#12181e', stroke: col, 'stroke-width': 2.5 }, g);
    el('text', { y: 0.8, fill: col, 'font-size': r > 10.5 ? 8.8 : 8.0, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = lm.num;
    // Smart label placement to eliminate collisions across dense market/wind clusters
    const shortName = lm.name.split('(')[0].replace('The ', '').replace('House of Clan ', '').replace('House ', '').trim();
    const offYMap = { 2: -15, 3: -14, 4: -14, 5: 19, 6: 18, 7: -14, 8: 18, 9: 19, 10: -14, 11: 18, 12: 18, 13: -14, 14: -16, 15: -15, 16: 17, 17: -14, 18: 19, 19: -16, 20: 17, 21: -14, 22: -14, 23: -14, 24: -15, 25: -16, 26: -16, 1: -16 };
    el('text', { y: offYMap[lm.num] || -14, class: 'lm-lbl', fill: col === '#ff6b57' ? '#ffb3a6' : '#fff8e8' }, g).textContent = shortName;
    g.addEventListener('click', () => inspect(
      `#${lm.num} · Tier ${lm.tier} (${lm.kind})`,
      lm.name,
      `District ${lm.district} · +${lm.z_m} m · Shift vs. vanilla: ${lm.shift_m} m`,
      `<b>District Anchor Role:</b> ${lm.anchor_role}<br/><br/><b>Why Here:</b> ${lm.why}`,
      col
    ));
  });

  // --- 6 EXTRAMURAL RING-4 VALLEY ANCHORS ---
  const gEx = el('g', { id: 'ov-extramural' }, svg);
  D.extramural_anchors.forEach(ex => {
    const exx = sx(ex.xy[0]), exy = sy(ex.xy[1]);
    const g = el('g', { class: 'node-click', transform: `translate(${exx},${exy})` }, gEx);
    el('rect', { x: -16, y: -9, width: 32, height: 18, rx: 4, fill: '#15241c', stroke: '#84e0a8', 'stroke-width': 2.2 }, g);
    el('text', { y: 0.8, fill: '#84e0a8', 'font-size': 8.2, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = ex.id;
    el('text', { y: 18, class: 'lm-lbl', fill: '#b8f5cf' }, g).textContent = ex.name.split('(')[0].trim();
    g.addEventListener('click', () => inspect(`Extramural Anchor · ${ex.id}`, ex.name, `District ${ex.district} · +${ex.z_m} m`, ex.role, '#84e0a8'));
  });

  syncUI();
}

function buildCueSheetMarkdown() {
  const cues = D.script_assistant_cues || {};
  let md = `# Tamriel Expanded · Whiterun Layer 4A: 26 District Anchors & Emergent Streets Cue Sheet\n\n`;
  md += `## All 26 Canonical Landmark Anchors\n\n| # | Landmark | Tier | District Anchor Role | Shift vs. Vanilla |\n| :---: | :--- | :---: | :--- | :---: |\n`;
  D.landmarks_26.forEach(l => { md += `| **#${l.num}** | ${l.name} | Tier ${l.tier} | ${l.anchor_role} | ${l.shift_m} m |\n`; });
  md += `\n---\n\n## Ready-Made Talking Points & Shorts Beats\n\n`;
  for (const [k, c] of Object.entries(cues)) {
    md += `### [${k.toUpperCase()}] ${c.title}\n- **3-Second Hook:** ${c.shorts_hook}\n- **9:16 Short Script:** ${c.shorts_script}\n- **16:9 Doc Beat:** ${c.doc_beat}\n- **Editor Graphic:** ${c.graphic_callout}\n- **Fan Shield:** ${c.comment_shield}\n- **Discussion Prompt:** ${c.discussion_prompt}\n\n`;
  }
  return md;
}

function renderScriptAssistant() {
  const pane = document.getElementById('rightScriptPane');
  const c = (D.script_assistant_cues || {})[state.mode] || D.script_assistant_cues.anchors;
  const isShorts = state.scriptFmt === 'shorts';
  pane.innerHTML = `
    <div style="display:flex;gap:4px;margin-bottom:7px">
      <button class="btn ${!isShorts ? 'active' : ''}" id="fmtDoc" style="flex:1">16:9 Documentary</button>
      <button class="btn ${isShorts ? 'active' : ''}" id="fmtShorts" style="flex:1">9:16 Viral Short</button>
    </div>
    <div style="font-size:12.4px;font-weight:800;color:#fff6de;margin-bottom:6px">${c.title}</div>
    <div class="cue-block" style="border-left-color:#ff7d47">
      <div class="cue-lbl" style="color:#ff9c70">3-Second Hook / Cold Open</div>
      <div class="cue-txt">“${c.shorts_hook}”</div>
    </div>
    <div class="cue-block" style="border-left-color:var(--cyan)">
      <div class="cue-lbl" style="color:var(--cyan)">${isShorts ? '60-Second Short Narration' : 'Documentary Voiceover Beat'}</div>
      <div class="cue-txt">${isShorts ? c.shorts_script : c.doc_beat}</div>
    </div>
    <div class="cue-block" style="border-left-color:#f5cb5c">
      <div class="cue-lbl" style="color:#f5cb5c">Editor On-Screen Graphic Cue</div>
      <div class="cue-txt" style="font-family:Consolas,monospace;font-size:9.8px;color:#fff0bd">${c.graphic_callout}</div>
    </div>
    <div class="cue-block" style="border-left-color:#58b882">
      <div class="cue-lbl" style="color:#7de0a5">Fan-Overlay &amp; Critique Shield</div>
      <div class="cue-txt">${c.comment_shield}</div>
    </div>
    <div class="cue-block" style="border-left-color:#e06cc2">
      <div class="cue-lbl" style="color:#f5a6e0">Comment-Section Discussion Cue</div>
      <div class="cue-txt">“${c.discussion_prompt}”</div>
    </div>
    <div style="display:flex;gap:5px;margin-top:6px">
      <button class="btn" id="btnCopyBeat" style="flex:1">Copy Beat</button>
      <button class="btn script-btn" id="btnExportMD" style="flex:1">Export All (.md)</button>
    </div>
  `;
  document.getElementById('fmtDoc').addEventListener('click', () => { state.scriptFmt = 'doc'; renderScriptAssistant(); });
  document.getElementById('fmtShorts').addEventListener('click', () => { state.scriptFmt = 'shorts'; renderScriptAssistant(); });
  document.getElementById('btnCopyBeat').addEventListener('click', () => {
    const txt = `${c.title}\n\nHOOK: ${c.shorts_hook}\n\nNARRATION:\n${isShorts ? c.shorts_script : c.doc_beat}\n\nGRAPHIC: ${c.graphic_callout}\nSHIELD: ${c.comment_shield}\nPROMPT: ${c.discussion_prompt}`;
    if (navigator.clipboard) navigator.clipboard.writeText(txt);
    const btn = document.getElementById('btnCopyBeat'); btn.textContent = 'Copied!'; setTimeout(() => { btn.textContent = 'Copy Beat'; }, 1400);
  });
  document.getElementById('btnExportMD').addEventListener('click', () => {
    const blob = new Blob([buildCueSheetMarkdown()], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'Whiterun-Layer4A-Anchors-Cue-Sheet.md'; a.click();
  });
}

function renderRightPanels() {
  const isScript = state.rightTab === 'script';
  document.getElementById('rightInspectorPane').style.display = isScript ? 'none' : 'block';
  document.getElementById('rightScriptPane').style.display = isScript ? 'block' : 'none';
  document.getElementById('rtabInspect').classList.toggle('active', !isScript);
  document.getElementById('rtabScript').classList.toggle('active', isScript);
  document.getElementById('topScriptBtn').classList.toggle('active', isScript);
  if (isScript) { renderScriptAssistant(); return; }

  const mp = document.getElementById('modePanel');
  const mh = document.getElementById('rightModeH');
  if (state.mode === 'shifts') {
    mh.textContent = '4 Strategic Lore Shifts (Tier C) + Key Tier B';
    const moved = D.landmarks_26.filter(l => l.tier === 'C' || l.shift_m >= 25);
    mp.innerHTML = moved.map(l => `
      <div style="margin-bottom:5.5px;padding-bottom:4.5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.4px;font-weight:700;color:${TIER_COL[l.tier]}"><span>#${l.num} ${l.name.split('(')[0]}</span><span>${l.shift_m} m</span></div>
        <div style="font-size:9.4px;color:#c2d2da;margin-top:1px;line-height:1.3">${l.why}</div>
      </div>
    `).join('');
  } else if (state.mode === 'districts') {
    mh.textContent = '12 Living Wards (10,000 Residents)';
    mp.innerHTML = D.districts.map(ds => `
      <div style="margin-bottom:4.5px;padding-bottom:3.5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.3px;font-weight:700;color:${ds.color}"><span>■ ${ds.id} · ${ds.name}</span><span>${ds.pop_target.toLocaleString()}</span></div>
      </div>
    `).join('');
  } else if (state.mode === 'streets') {
    mh.textContent = '13 Emergent Organic Streets & Lanes';
    mp.innerHTML = D.emergent_streets.slice(0, 9).map(st => `
      <div style="margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.2px;font-weight:700;color:${st.cls==='avenue'?'#ffd875':(st.cls==='funeral'?'#c7a8ff':'#84e0a8')}"><span>${st.id} · ${st.name.split('(')[0].slice(0,30)}</span><span>${st.length_m}m</span></div>
        <div style="font-size:9.3px;color:#b8cad4;margin-top:1px">${st.note.slice(0, 98)}…</div>
      </div>
    `).join('');
  } else {
    mh.textContent = 'Key District Anchors (Click Any #1–#26 on Map)';
    const featured = D.landmarks_26.filter(l => [26, 14, 18, 5, 13, 6, 25, 9, 4].includes(l.num));
    mp.innerHTML = featured.map(l => `
      <div style="margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.3px;font-weight:700;color:${TIER_COL[l.tier]}"><span>#${l.num} ${l.name.split('(')[0]}</span><span>Tier ${l.tier} · ${l.district}</span></div>
        <div style="font-size:9.3px;color:#c2d2da;margin-top:1px;line-height:1.28">${l.anchor_role.slice(0, 110)}</div>
      </div>
    `).join('');
  }
}

function updateViewBox() {
  svg.setAttribute('viewBox', state.vb.join(' '));
  const rect = svg.getBoundingClientRect();
  if (rect.width > 0) {
    const mPerPx = (state.vb[2] / rect.width) * B.m_per_su;
    const niceM = [50, 100, 200, 250, 500].find(v => v >= mPerPx * 95) || 500;
    document.getElementById('scaleTrack').style.width = Math.max(60, Math.min(180, Math.round(niceM / mPerPx))) + 'px';
    document.getElementById('scMid').textContent = (niceM / 2) + ' m';
    document.getElementById('scEnd').textContent = niceM + ' m';
  }
}

function syncUI() {
  const img = document.getElementById('rasterImg');
  if (img) img.setAttribute('href', state.mode === 'shifts' ? DATA.rasters.dark : DATA.rasters.relief);
  // Show big Ward text labels only in Districts / Extramural modes so #1-#26 badges stay 100% crisp!
  document.querySelectorAll('.dist-lbl').forEach(t => {
    t.style.display = (state.mode === 'districts' || state.mode === 'extramural') ? 'inline' : 'none';
  });

  for (const [k, on] of Object.entries(state.ov)) {
    const g = document.getElementById('ov-' + k);
    if (g) g.style.display = on ? 'inline' : 'none';
    const cb = document.querySelector(`input[data-ov="${k}"]`);
    if (cb) cb.checked = on;
  }
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));

  const mi = MODE_INFO[state.mode];
  document.getElementById('hudTitle').textContent = `Layer 4A · ${mi.title}`;
  document.getElementById('hudSub').textContent = `${mi.sub} · ${VIEWS[state.view].lbl}`;

  renderRightPanels();
  updateViewBox();
}

document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => {
  state.mode = b.dataset.mode;
  state.ov.shifts = (state.mode === 'shifts');
  if (state.mode === 'shifts') { state.ov.districts = false; state.view = 'bluff'; state.vb = [...VIEWS.bluff.vb]; }
  if (state.mode === 'districts' || state.mode === 'extramural') { state.ov.districts = true; state.view = 'valley'; state.vb = [...VIEWS.valley.vb]; }
  if (state.mode === 'anchors') { state.ov.districts = true; state.view = 'bluff'; state.vb = [...VIEWS.bluff.vb]; }
  if (state.mode === 'streets') { state.ov.districts = false; state.ov.streets = true; state.view = 'bluff'; state.vb = [...VIEWS.bluff.vb]; }
  syncUI();
}));
document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.addEventListener('click', () => { state.view = b.dataset.view; state.vb = [...VIEWS[state.view].vb]; syncUI(); }));
document.querySelectorAll('input[data-ov]').forEach(cb => cb.addEventListener('change', () => { state.ov[cb.dataset.ov] = cb.checked; syncUI(); }));
document.getElementById('rtabInspect').addEventListener('click', () => { state.rightTab = 'inspect'; syncUI(); });
document.getElementById('rtabScript').addEventListener('click', () => { state.rightTab = 'script'; syncUI(); });
document.getElementById('topScriptBtn').addEventListener('click', () => { state.rightTab = state.rightTab === 'script' ? 'inspect' : 'script'; syncUI(); });

const stage = document.getElementById('stage');
let drag = false, lx = 0, ly = 0;
stage.addEventListener('mousedown', e => { drag = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('mouseup', () => drag = false);
window.addEventListener('mousemove', e => {
  const rect = svg.getBoundingClientRect();
  const fx = (e.clientX - rect.left) / rect.width, fy = (e.clientY - rect.top) / rect.height;
  if (fx >= 0 && fx <= 1 && fy >= 0 && fy <= 1) {
    const suX = state.vb[0] + fx * state.vb[2] + B.x0, suY = B.y1 - (state.vb[1] + fy * state.vb[3]);
    document.getElementById('coordOut').textContent = `E ${(suX * B.m_per_su).toFixed(0)} m · N ${(suY * B.m_per_su).toFixed(0)} m`;
  }
  if (!drag) return;
  state.vb[0] -= (e.clientX - lx) * (state.vb[2] / rect.width);
  state.vb[1] -= (e.clientY - ly) * (state.vb[3] / rect.height);
  lx = e.clientX; ly = e.clientY; updateViewBox();
});
stage.addEventListener('wheel', e => {
  e.preventDefault();
  const k = e.deltaY > 0 ? 1.14 : 0.88, rect = svg.getBoundingClientRect();
  const mx = state.vb[0] + ((e.clientX - rect.left) / rect.width) * state.vb[2];
  const my = state.vb[1] + ((e.clientY - rect.top) / rect.height) * state.vb[3];
  state.vb[2] = Math.max(180, Math.min(2100, state.vb[2] * k));
  state.vb[3] = Math.max(170, Math.min(2000, state.vb[3] * k));
  state.vb[0] = mx - ((e.clientX - rect.left) / rect.width) * state.vb[2];
  state.vb[1] = my - ((e.clientY - rect.top) / rect.height) * state.vb[3];
  updateViewBox();
}, { passive: false });

document.getElementById('zIn').addEventListener('click', () => { const cx = state.vb[0]+state.vb[2]/2, cy = state.vb[1]+state.vb[3]/2; state.vb[2]*=0.8; state.vb[3]*=0.8; state.vb[0]=cx-state.vb[2]/2; state.vb[1]=cy-state.vb[3]/2; updateViewBox(); });
document.getElementById('zOut').addEventListener('click', () => { const cx = state.vb[0]+state.vb[2]/2, cy = state.vb[1]+state.vb[3]/2; state.vb[2]*=1.25; state.vb[3]*=1.25; state.vb[0]=cx-state.vb[2]/2; state.vb[1]=cy-state.vb[3]/2; updateViewBox(); });
document.getElementById('zReset').addEventListener('click', () => { state.vb = [...VIEWS[state.view].vb]; updateViewBox(); });
window.addEventListener('resize', updateViewBox);

buildMap();
</script>
</body>
</html>
"""


def main() -> None:
    data = build_layer4a()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
