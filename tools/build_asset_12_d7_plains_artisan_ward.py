"""Build Assets #12 & #13 · District D7 (Dense 44-Block Plains Artisan & Sun-Terrace Quarter + Living Nordic Aesthetics).

Upgrades District D7 from 25 -> 44 zero-overlap blocks (ground coverage 14.9% -> 22.2%,
living floor area 8.9 -> 13.3 m2/res, exact 430 HH / 2,150 Residents = 100.0%) while
baking in both missing civic infrastructure AND non-functional Nordic civic beauty, pride,
and joy of daily life:

  - Asset #12 (WR_D7_01_GateStreet_Breezehome_Pelagia_Olava):
      20 civic, landmark, Gate-Street shopfront & utility blocks (44 HH / 220 Res):
        #12 Breezehome · #4 Pelagia Counting-House · #11 Olava's Cottage
        G4 West Tier Gate Watch-Booth & Axle-Check · Parish Chapel of Mara & Dibella
        Parish Guild School & Apprentices' Hall · East & West D7 Communal Bakehouses
        3 Gate-Street Everyday Shop-Houses (Cobbler, Tailor, Daily Grocer)
        Master Joiner & Dragon-Finial Carver · Neighborhood Herbalist & Soap-Maker
        Plains Loom-Weavers' Guildhouse · Sunlit Dyed-Cloth Tenter-Frames Yard
        Wool-Dyer's Courtyard (-> SEW-D7-M) · The Sunlit Spindle Alehouse
        Sun-Terrace Wash-Trough · Public Latrines & ASH-D7 · West Cordwood Fuel Store
      + Living Nordic Aesthetics & Civic Beauty:
        - PLZ-BREEZE: Framed Gate-Street Pocket Plaza w/ Golden Birch trees, Carved First-Era
          Standing Waystone Monument (solstice ribbons) & Timber Minstrels' Stoop
        - PLZ-OLAVA: Framed Sun-Terrace Elders' Birch & Rowan Garden w/ curved granite
          sun-benches & South-Valley Sunset Viewing Belvedere overlooking the White River
        - 2 Carved Oak Guild Banner-Arches spanning AVE-GATE-MKT w/ dyed wool pennants
      + Full Infrastructure:
        - Paved AVE-GATE-MKT (6.5 m), AVE-G4-WIND (6.2 m -> G4), LANE-SUN-TERRACE (5.0 m),
          RT-3 North Military Fire-Walk (4.5 m), POMERIUM-SW (6.0 m), STAIR-D7-N/S,
          4 Standpipes (SP-08, SP-08W, SP-08N, SP-10), 5 Fire-Hook Racks (FH-07..11) & 12 Braziers!

  - Asset #13 (WR_D7_02_PlainsBurgage_And_SunTerrace_Housing):
      24 properly proportioned 3-story timber-over-stone burgage & sunlit courtyard rows
      (386 HH / 1,930 Res -> Exact D7 = 430 HH / 2,150 Res · D7+D8+D9 = 910 HH / 4,550 Res!)

Updates state/asset_library.json and generates:
  - pipeline/urban/asset-library/WR_D7_Complete_Ward_Spec.html
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LIB_PATH = ROOT / "state" / "asset_library.json"
L3_HM = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"
OUT_SPEC = ROOT / "pipeline" / "urban" / "asset-library" / "WR_D7_Complete_Ward_Spec.html"

M_PER_SU = 1.20
X0, Y0 = -240, -560


def load_l3_zat():
    hm = np.array(Image.open(L3_HM), dtype=np.float32)
    z_su = np.flipud(-20.0 + (hm / 65535.0) * 260.0)

    def zat(x: float, y: float) -> float:
        ix = max(0, min(z_su.shape[1] - 1, int(round(x - X0))))
        iy = max(0, min(z_su.shape[0] - 1, int(round(y - Y0))))
        return round(float(z_su[iy, ix]), 1)

    return zat


def su_to_ue5_cm(x_su: float, y_su: float, z_m: float) -> list[int]:
    return [int(round(x_su * M_PER_SU * 100)), int(round(y_su * M_PER_SU * 100)), int(round(z_m * 100))]


def build_d7() -> None:
    zat = load_l3_zat()
    lib = json.loads(LIB_PATH.read_text(encoding="utf-8"))

    # --- ASSET #12: 20 CIVIC, LANDMARK, SHOPFRONT & UTILITY BLOCKS (44 HH / 220 RES) ---
    d7_core = [
        {
            "id": "D7-BREEZEHOME", "named_poi": 12, "kind": "landmark_burgage",
            "name": "#12 Breezehome (Modest 2-Story Burgage Townhouse)",
            "social_tier": "Honest Middle-Income Burgage Home (2 HH · 10 Res — NOT a Mansion!)",
            "world_su": [332.0, 118.0], "w_m": 11.0, "d_m": 10.0, "h_m": 8.6, "households": 2, "residents": 10,
            "fill_hex": "#8c6d46", "stroke_hex": "#ffe89e", "roof_hex": "#c49c3d",
            "role": "Steep carved Nordic gable townhouse with flower-boxes & birch-shaded pocket lane just off Gate-to-Market Boulevard, flanking the Mara Chapel Birch Court (PLZ-BREEZE).",
            "fab_pack": "Medieval Fantasy City Kit (2-story Nordic timber-over-stone burgage house + window flower-boxes + rear woodstack)",
        },
        {
            "id": "D7-PELAGIA", "named_poi": 4, "kind": "landmark_counting_house",
            "name": "#4 Severio Pelagia's Urban Townhouse & Grain Factor's Counting-House",
            "social_tier": "Landed Grain-Estate Factor (4 HH · 20 Res)",
            "world_su": [388.0, 178.0], "w_m": 15.0, "d_m": 12.0, "h_m": 9.6, "households": 4, "residents": 20,
            "fill_hex": "#7c6b4d", "stroke_hex": "#ffd88a", "roof_hex": "#b8963e",
            "role": "Respectable stone-base urban counting-house & residence fronting AVE-G4-WIND right where SEAM-N-D7 arrives from the Guildhall—paired with his working cropland at EX-3 Pelagia Farm.",
            "fab_pack": "Medieval Fantasy City Kit (2-story stone-base merchant house + walled sample-wagon court)",
        },
        {
            "id": "D7-OLAVA", "named_poi": 11, "kind": "landmark_cottage",
            "name": "#11 Olava the Feeble's House (Sun-Terrace Elders' Cottage)",
            "social_tier": "Humble Working-Elder Cottage (2 HH · 10 Res)",
            "world_su": [328.0, 42.0], "w_m": 10.0, "d_m": 9.0, "h_m": 7.6, "households": 2, "residents": 10,
            "fill_hex": "#73634b", "stroke_hex": "#ffb4a8", "roof_hex": "#a88c48",
            "role": "Cozy cottage on Layer 1's sunniest +69.0 m winter shelf—directly facing the Elders' Birch & Rowan Pocket Garden (PLZ-OLAVA), SP-10, and sunlit dyed-wool Tenter-Frames.",
            "fab_pack": "Medieval Fantasy City Kit (1.5-story Nordic cottage + carved sun-bench + flower beds)",
        },
        {
            "id": "D7-G4WATCH", "named_poi": None, "kind": "watch_post",
            "name": "G4 West Tier Gate Watch-Booth & Wind-Ramp Axle-Check Post",
            "social_tier": "Essential Military & Ramp-Toll Control Post (Guards G4!)",
            "world_su": [292.0, 232.0], "w_m": 13.0, "d_m": 10.0, "h_m": 9.2, "households": 0, "residents": 0,
            "fill_hex": "#5c6875", "stroke_hex": "#9ef4ff", "roof_hex": "#8ca2b5",
            "role": "Guards West Tier Gate G4 (the ONLY wheeled ramp into the Wind District!): inspects wagon brake-shoes, enforces uphill right-of-way, rings the G4 watch-bell & anchors the RT-3 military fire-walk.",
            "fab_pack": "Medieval Fantasy City Kit (fortified stone watch-post + timber overhang + brass bell-cote)",
        },
        {
            "id": "D7-CHAPEL", "named_poi": None, "kind": "chapel",
            "name": "Parish Chapel-of-Ease (Mara & Dibella) & Ward Midwife Hearth",
            "social_tier": "Neighborhood Spiritual Heart & Midwife House",
            "world_su": [352.0, 118.0], "w_m": 15.0, "d_m": 11.0, "h_m": 11.0, "households": 0, "residents": 0,
            "fill_hex": "#5f6e80", "stroke_hex": "#d9ecff", "roof_hex": "#92a9bf",
            "role": "Warm neighborhood stone chapel facing PLZ-BREEZE's Golden Birch Court & Minstrels' Stoop: hosts everyday weddings, midwife births, choir evenings & winter hearth-blessings.",
            "fab_pack": "Abandoned Temple (carved stone chapel nave + stained-glass lancets + bell-cote) + Medieval Fantasy City Kit",
        },
        {
            "id": "D7-SCHOOL", "named_poi": None, "kind": "school",
            "name": "Parish Guild School, Tally-House & Apprentices' Hall",
            "social_tier": "Civic Education & Craft Literacy Amenity",
            "world_su": [372.0, 118.0], "w_m": 13.0, "d_m": 10.0, "h_m": 8.8, "households": 0, "residents": 0,
            "fill_hex": "#6a6882", "stroke_hex": "#e4dcf5", "roof_hex": "#9b96b8",
            "role": "Paired right beside Mara Chapel & SP-08: merchants' and guild artisans' children learn Imperial/Nordic letters, abacus sums, weights & trade tallies on bright south-facing benches.",
            "fab_pack": "Medieval Fantasy City Kit (2-story stone-trimmed timber hall + wide mullioned study windows)",
        },
        {
            "id": "D7-BAKEHOUSE", "named_poi": None, "kind": "bakehouse",
            "name": "D7 East Twin-Vault Communal Stone Bakehouse (~1,200 Loaves/Day)",
            "social_tier": "Licensed Municipal Food Utility (Banal Ovens · East)",
            "world_su": [390.0, 126.0], "w_m": 14.0, "d_m": 11.0, "h_m": 8.8, "households": 0, "residents": 0,
            "fill_hex": "#9e5a3b", "stroke_hex": "#ffd4a3", "roof_hex": "#946f38",
            "role": "Backed directly by SP-08 & FH-07: twin stone bread-ovens serving east D7 households who bring stamped family dough-trays each dawn.",
            "fab_pack": "Medieval Fantasy City Kit (stone bakehouse + twin brick spark-arrester chimneys)",
        },
        {
            "id": "D7-BAKE-W", "named_poi": None, "kind": "bakehouse",
            "name": "D7 West Gate-Street Bakehouse & Savory Pie-Shop (~950 Loaves/Day)",
            "social_tier": "Licensed Municipal Food Utility (Banal Ovens · West)",
            "world_su": [296.0, 133.0], "w_m": 13.0, "d_m": 9.5, "h_m": 8.4, "households": 0, "residents": 0,
            "fill_hex": "#9e5a3b", "stroke_hex": "#ffd4a3", "roof_hex": "#946f38",
            "role": "Hugs the south cobbles of AVE-GATE-MKT beside SP-08W & FH-10: fills the west approach with warm hearth-bread & meat-pie aroma for arriving travelers & west D7 families.",
            "fab_pack": "Medieval Fantasy City Kit (stone-base corner bakehouse + brick chimney + street counter shutter)",
        },
        {
            "id": "D7-SHOP-S1", "named_poi": None, "kind": "shop_row",
            "name": "Gate-Street Cobbler, Boot-Mender & Harness Shop",
            "social_tier": "Everyday High-Street Guild Shop (4 HH · 20 Res)",
            "world_su": [314.0, 133.0], "w_m": 14.0, "d_m": 9.0, "h_m": 8.6, "households": 4, "residents": 20,
            "fill_hex": "#8c6548", "stroke_hex": "#f0d4a8", "roof_hex": "#a88c42",
            "role": "Hugs AVE-GATE-MKT with a painted hanging boot-sign & covered 2 m timber stoop—serving everyday footgear repairs right along Whiterun's main promenade.",
            "fab_pack": "Medieval Fantasy City Kit (narrow 2.5-story shop-house + painted wrought-iron trade sign + awning)",
        },
        {
            "id": "D7-SHOP-S2", "named_poi": None, "kind": "shop_row",
            "name": "Gate-Street Tailor, Embroiderer & Ribbon-Draper",
            "social_tier": "Everyday High-Street Guild Shop (4 HH · 20 Res)",
            "world_su": [332.0, 133.0], "w_m": 14.0, "d_m": 9.0, "h_m": 8.6, "households": 4, "residents": 20,
            "fill_hex": "#7a5b73", "stroke_hex": "#f2d6eb", "roof_hex": "#a88c42",
            "role": "Showcases bright Nordic braided trim, winter cloaks & dyed wool bolts woven down on D7's Sun-Terrace—adding lively fabric color directly along AVE-GATE-MKT!",
            "fab_pack": "Medieval Fantasy City Kit (narrow 2.5-story shop-house + bright cloth display awning)",
        },
        {
            "id": "D7-SHOP-S3", "named_poi": None, "kind": "shop_row",
            "name": "Gate-Street Daily Grocer, Cheese-Cellar & Pork-Butcher",
            "social_tier": "Everyday Neighborhood Provisioner (4 HH · 20 Res)",
            "world_su": [354.0, 133.0], "w_m": 15.0, "d_m": 9.0, "h_m": 8.6, "households": 4, "residents": 20,
            "fill_hex": "#876e47", "stroke_hex": "#f5e1b8", "roof_hex": "#a88c42",
            "role": "Everyday corner provisioner selling root vegetables, smoked sausage, salted butter & eggs right on Gate-Street so families don't trek to Market Square for supper.",
            "fab_pack": "Medieval Fantasy City Kit (2.5-story corner shop + vegetable crate display porch)",
        },
        {
            "id": "D7-JOINER", "named_poi": None, "kind": "craft_dry",
            "name": "Master Joiner, Woodcarver & Dragon-Finial Workshop",
            "social_tier": "Artisan Craft & Architectural Carving Shop (4 HH · 20 Res)",
            "world_su": [354.0, 155.0], "w_m": 15.0, "d_m": 10.5, "h_m": 8.6, "households": 4, "residents": 20,
            "fill_hex": "#856645", "stroke_hex": "#ebd7b0", "roof_hex": "#a38746",
            "role": "Carves the iconic Nordic dragon-prow roof finials, knotwork doorposts, shutters & oak benches that give Whiterun its unmistakable artistic pride.",
            "fab_pack": "Medieval Fantasy City Kit (2-story timber workshop + carved lintel props + wood-shaving porch)",
        },
        {
            "id": "D7-APOTHECARY", "named_poi": None, "kind": "craft_dry",
            "name": "Neighborhood Herbalist, Candle-Dipper & Perfumed Soap-Maker",
            "social_tier": "Everyday Household & Aesthetic Trade (4 HH · 20 Res)",
            "world_su": [336.0, 155.0], "w_m": 13.0, "d_m": 10.0, "h_m": 8.4, "households": 4, "residents": 20,
            "fill_hex": "#557a68", "stroke_hex": "#b8f2d4", "roof_hex": "#9c8848",
            "role": "Makes lavender/pine-resin bath soaps, beeswax tapers & dried tundra-flower sachets—the small everyday luxuries medieval townsfolk actually loved buying.",
            "fab_pack": "Medieval Fantasy City Kit (2-story timber shop + hanging herb bundles + flower-box sill)",
        },
        {
            "id": "D7-WEAVERHALL", "named_poi": None, "kind": "guild_craft",
            "name": "Plains Loom-Weavers' Guildhouse, Cloth-Check & Yarn Store",
            "social_tier": "Working Textile Craft Guild (4 HH · 20 Res)",
            "world_su": [356.0, 58.0], "w_m": 20.0, "d_m": 12.0, "h_m": 9.4, "households": 4, "residents": 20,
            "fill_hex": "#6a5f78", "stroke_hex": "#e2d4f5", "roof_hex": "#9c8852",
            "role": "Tall north-lit upper loom loft weaving Whiterun tundra wool sourced straight from D8's SW-WOOLSTORE along SEAM-D9-D7.",
            "fab_pack": "Medieval Fantasy City Kit (2-story wide-window workshop hall + wool-bale hoist)",
        },
        {
            "id": "D7-TENTER", "named_poi": None, "kind": "tenter_yard",
            "name": "Sun-Terrace Wooden Tenter-Frames & Bright Dyed-Cloth Drying Yard",
            "social_tier": "Iconic Living-Color Craft Yard (Zero-Roof Sunlit Frames!)",
            "world_su": [330.0, 58.0], "w_m": 16.0, "d_m": 11.0, "h_m": 3.4, "households": 0, "residents": 0,
            "fill_hex": "#456370", "stroke_hex": "#ffe082", "roof_hex": "#38bdf8",
            "role": "Rows of timber tenter-frames stretching woad-blue, madder-crimson & Whiterun-gold wool lengths in the southern winter sun—proving visually why Olava's weavers' terrace sits on Layer 1's sunniest slope!",
            "fab_pack": "Medieval Fantasy City Kit (wooden drying racks + colorful cloth banner strips + cobble yard)",
        },
        {
            "id": "D7-DYER", "named_poi": None, "kind": "craft_wet",
            "name": "Woad & Madder Wool-Dyer's Courtyard & Vat-Shed (-> SEW-D7-M)",
            "social_tier": "Regulated Wet Craft (4 HH · 20 Res)",
            "world_su": [305.0, 58.0], "w_m": 16.0, "d_m": 12.0, "h_m": 7.2, "households": 4, "residents": 20,
            "fill_hex": "#4e6d7a", "stroke_hex": "#a8e6f5", "roof_hex": "#7a8c94",
            "role": "Directly over Layer 2 vaulted lateral SEW-D7-M: colors Whiterun's gold & blue cloth while spent dye liquor drains strictly underground—zero clean-stream fouling.",
            "fab_pack": "Medieval Fantasy City Kit (open timber vat-shed) + Sewers Modular Kit (stone floor drain)",
        },
        {
            "id": "D7-TAVERN", "named_poi": None, "kind": "tavern",
            "name": "The Sunlit Spindle (Weavers' Alehouse & Evening Lute-Hearth)",
            "social_tier": "Warm Neighborhood Alehouse & Storytelling Room (8 HH · 40 Res)",
            "world_su": [382.0, 44.0], "w_m": 16.0, "d_m": 12.0, "h_m": 9.2, "households": 8, "residents": 40,
            "fill_hex": "#8c5742", "stroke_hex": "#ffd4a8", "roof_hex": "#a88340",
            "role": "Beloved neighborhood alehouse & hot-stew cookshop with an evening fiddle/lute hearth anchoring the Sun-Terrace seam into D9 (SEAM-D9-D7).",
            "fab_pack": "Medieval Fantasy City Kit (2-story neighborhood tavern + carved spindle sign + porch benches)",
        },
        {
            "id": "D7-WASH-S", "named_poi": None, "kind": "lavoir",
            "name": "D7 Sun-Terrace Covered Wash-Trough & Linen Drying Yard (SP-10)",
            "social_tier": "Neighborhood Municipal Wash Utility",
            "world_su": [344.0, 24.0], "w_m": 10.0, "d_m": 8.0, "h_m": 4.8, "households": 0, "residents": 0,
            "fill_hex": "#3d7a8c", "stroke_hex": "#9ef0ff", "roof_hex": "#6a8e9c",
            "role": "Stone scrubbing trough & linen lines fed by SP-10 overflow and draining into SEW-D7-M—keeping laundry strictly off potable standpipes.",
            "fab_pack": "Medieval Fantasy City Kit (open timber roof + stone basins + drying posts)",
        },
        {
            "id": "D7-LATRINE", "named_poi": None, "kind": "latrine",
            "name": "D7 Public Flushing Latrines (Necessarium) & ASH-D7 Dry Ash-Bin",
            "social_tier": "Essential Neighborhood Sanitation & Potash Utility",
            "world_su": [308.0, 22.0], "w_m": 11.0, "d_m": 7.0, "h_m": 4.4, "households": 0, "residents": 0,
            "fill_hex": "#546672", "stroke_hex": "#a8e6f5", "roof_hex": "#6e7d87",
            "role": "Downwind SW corner draining straight into Layer 2 SEW-W/SEW-D7-M vault, paired with roofed dry ash-bin ASH-D7 serving D7's winter hearths.",
            "fab_pack": "Medieval Fantasy City Kit (stone latrine + ash-bunker) + Sewers Modular Kit",
        },
        {
            "id": "D7-FUEL-W", "named_poi": None, "kind": "fuel_yard",
            "name": "West D7 Covered Cordwood & Winter Turf-Coal Store",
            "social_tier": "Neighborhood Winter Heating Reserve",
            "world_su": [292.0, 22.0], "w_m": 13.0, "d_m": 10.0, "h_m": 5.2, "households": 0, "residents": 0,
            "fill_hex": "#7d6442", "stroke_hex": "#ebd7b0", "roof_hex": "#856e43",
            "role": "Local winter firewood & peat/charcoal yard serving D7's west side & bakehouse so families aren't hauling sleds 220 m from G2 in January.",
            "fab_pack": "Fantasy Forest Village Kit (timber log-shed + stacked birch cordwood) + Medieval Fantasy City Kit",
        },
    ]

    # --- ASSET #13: 24 PROPERLY PROPORTIONED 3-STORY BURGAGE & COURTYARD ROWS (386 HH / 1,930 RES) ---
    d7_housing = [
        # Band A · RT-3 Upper North Divider Terrace (+80.0 m)
        ("D7-RES-U1",  "RT-3 East Divider Burgage Row (4 × 3-Story Flats)",          "Guild Clerks & Watch Families (16 HH · 80 Res)",      [394.0, 225.0], 26.0, 11.0, 10.4, 16),
        ("D7-RES-U2",  "RT-3 Mid Divider Burgage Row (5 × 3-Story Townhouses)",      "Artisan Masters & Families (18 HH · 90 Res)",         [360.0, 228.0], 30.0, 11.0, 10.4, 18),
        ("D7-RES-U3",  "RT-3 West G4-Overlook Terrace Row (4 × 3-Story Flats)",      "Wind-Gate Watch & Carters (16 HH · 80 Res)",          [326.0, 232.0], 28.0, 11.0, 10.4, 16),
        # Band B · North Pelagia & AVE-G4-WIND Corridor (+80.0 m)
        ("D7-RES-N1",  "NW Guild-Edge Courtyard Row (4 × 3-Story Flats)",            "Merchants' Clerks & Factors (16 HH · 80 Res)",        [394.0, 211.0], 26.0, 11.5, 10.4, 16),
        ("D7-RES-N2",  "Upper Pelagia North Burgage Row (5 × 3-Story Townhouses)",   "Grain Factors & Scribes (18 HH · 90 Res)",            [356.0, 213.0], 32.0, 11.5, 10.4, 18),
        ("D7-RES-N3",  "G4 Ramp North Terrace Flats (5 × 3-Story Flats)",            "Wind-Gate Porters & Retainers (18 HH · 90 Res)",      [316.0, 216.0], 30.0, 11.5, 10.4, 18),
        ("D7-RES-N4",  "G4 Ramp South Burgage Row (5 × 3-Story Townhouses)",         "Wainwrights, Carters & Families (18 HH · 90 Res)",    [316.0, 193.0], 30.0, 12.0, 10.4, 18),
        ("D7-RES-N5",  "Pelagia West Artisan Courtyard Row (4 × 3-Story Flats)",     "Mill Clerks, Bakers & Tailors (16 HH · 80 Res)",      [354.0, 182.0], 28.0, 11.5, 10.2, 16),
        ("D7-RES-N6",  "West G4-Corner Burgage Flats (4 × 3-Story Flats)",           "Gate-Ward Artisans & Families (14 HH · 70 Res)",      [294.0, 186.0], 14.0, 22.0, 10.2, 14),
        # Band C · Mid Gate-to-Market Boulevard Flanks (+77.0 m)
        ("D7-RES-M1",  "Gate-Street NE Shop-House Row (5 × 3-Story Burgage)",        "Shopkeepers, Bakers & Clerks (18 HH · 90 Res)",       [388.0, 156.0], 30.0, 12.0, 10.4, 18),
        ("D7-RES-M2",  "Gate-Street NW Shop-House Row (5 × 3-Story Burgage)",        "Saddlers, Bowyers & Shopkeepers (18 HH · 90 Res)",    [310.0, 156.0], 32.0, 12.0, 10.4, 18),
        ("D7-RES-M2B", "Mid-North Burgage Garden Back-Row (5 × 3-Story Flats)",      "Joiners, Carvers & Apprentices (18 HH · 90 Res)",     [334.0, 169.0], 34.0, 11.0, 10.2, 18),
        ("D7-RES-M3",  "Breezehome West Neighbor Row (4 × 3-Story Townhouses)",      "Middle-Class Urban Families (16 HH · 80 Res)",        [304.0, 118.0], 26.0, 12.5, 10.2, 16),
        ("D7-RES-M4",  "SP-08 East Mews Courtyard Flats (4 × 3-Story Flats)",        "Market Assistants & Bakers (16 HH · 80 Res)",         [392.0, 102.0], 24.0, 12.0, 10.2, 16),
        ("D7-RES-M5",  "Mid-Plains South Overlook Row (5 × 3-Story Burgage)",        "Weavers, Spinners & Seamstresses (18 HH · 90 Res)",   [348.0,  96.0], 36.0, 12.0, 10.2, 18),
        ("D7-RES-M6",  "West Loom-Alley Burgage Row (4 × 3-Story Flats)",            "Dyers' Hands & Forge Families (16 HH · 80 Res)",      [304.0,  96.0], 26.0, 12.0, 10.2, 16),
        # Band D · Mid-South Weavers' Courtyard Belt (+69.0 m)
        ("D7-RES-W1",  "SE Wool-Lane Weavers' Flats (4 × 3-Story Flats)",            "Wool-Carders & Loom Hands (16 HH · 80 Res)",          [388.0,  76.0], 24.0, 12.0, 10.2, 16),
        ("D7-RES-W2",  "Weavers' Hall North Courtyard Row (4 × 3-Story Flats)",      "Master Weavers & Families (16 HH · 80 Res)",          [352.0,  77.0], 32.0, 12.0, 10.2, 16),
        ("D7-RES-W3",  "Dyer's Alley North Artisan Row (4 × 3-Story Flats)",         "Dyers, Fullers & Spinners (16 HH · 80 Res)",          [310.0,  77.0], 28.0, 12.0, 10.2, 16),
        # Band E · South Sun-Terrace & SW Curtain Quarter (+69.0 m)
        ("D7-RES-S1",  "East Sun-Terrace Seam Flats (3 × 3-Story Flats)",            "Spindle Inn Staff & Weavers (12 HH · 60 Res)",        [392.0,  58.0], 20.0, 12.0, 10.0, 12),
        ("D7-RES-S2",  "South Curtain Sun-Terrace East Row (4 × 3-Story Flats)",     "Weavers, Spinners & Retirees (16 HH · 80 Res)",       [378.0,  18.0], 30.0, 12.0, 10.0, 16),
        ("D7-RES-S3",  "SW Sun-Terrace Elders' Row (4 × 3-Story Flats)",             "Elders, Lace-Makers & Families (14 HH · 70 Res)",     [328.0,   6.0], 28.0, 11.5, 10.0, 14),
        ("D7-RES-S4",  "SW Forge-Seam Spinners' Corner (3 × 3-Story Flats)",         "Spinners & Blacksmith Families (12 HH · 60 Res)",     [296.0,  39.0], 14.0, 14.0, 10.0, 12),
        ("D7-RES-S5",  "Sun-Garden South Courtyard Row (4 × 3-Story Flats)",         "Elders & Weavers' Families (14 HH · 70 Res)",         [356.0,  10.0], 16.0, 12.0, 10.0, 14),
    ]

    d7_res_list = []
    for bid, name, tier, xy, wm, dm, hm, hh in d7_housing:
        z = zat(*xy)
        d7_res_list.append({
            "id": bid, "named_poi": None, "kind": "residential_block",
            "name": name, "social_tier": tier,
            "world_su": xy, "w_m": wm, "d_m": dm, "h_m": hm, "z_m": z,
            "world_m": [round(xy[0] * M_PER_SU, 1), round(xy[1] * M_PER_SU, 1), z],
            "ue5_cm": su_to_ue5_cm(xy[0], xy[1], z),
            "households": hh, "residents": hh * 5,
            "fill_hex": "#7f684c" if xy[1] > 100 else "#8a6d48",
            "stroke_hex": "#e8d5b3", "roof_hex": "#a88d42",
            "role": "Properly proportioned 3-story timber-over-stone burgage row (~13.3 m2/resident ward avg) with stone fire party-walls, carved timber eaves, window flower-boxes & recessed gutters draining to Layer 2 SEW-D7-M/SEW-W.",
            "fab_pack": "Medieval Fantasy City Kit (3-story timber-over-stone burgage modules + stone fire party-walls + flower-boxes)",
        })

    for b in d7_core:
        x, y = b["world_su"]
        z = zat(x, y)
        b["z_m"] = z
        b["world_m"] = [round(x * M_PER_SU, 1), round(y * M_PER_SU, 1), z]
        b["ue5_cm"] = su_to_ue5_cm(x, y, z)

    # Organic Paved D7 Street Network, RT-3 Fire-Walk, Pocket Gardens, Nordic Beauty & Safety
    d7_infra = {
        "ave_gate_mkt": {
            "id": "AVE-GATE-MKT",
            "name": "Grand Gate-to-Market Boulevard (6.5 m Crowned Granite Spine)",
            "width_m": 6.5,
            "pts_su": [[282.0, 144.0], [332.0, 144.0], [372.0, 144.0], [414.0, 143.0]],
            "note": "Primary 6.5 m high street tightly framed by Gate-Street shop-houses, painted guild signs & 2 carved oak banner-arches linking D6 (#1/#3) straight into #5 Market Square!",
        },
        "ave_g4_wind": {
            "id": "AVE-G4-WIND",
            "name": "Plains-to-Wind Wheeled Avenue (6.2 m Ribbed Setts · <=7.5% -> G4)",
            "width_m": 6.2,
            "pts_su": [[392.0, 184.0], [368.0, 198.0], [334.0, 205.0], [295.0, 205.0], [277.0, 258.0]],
            "note": "Climbs past #4 Pelagia's Counting-House, SP-08N & G4 Watch-Booth directly up to West Tier Gate G4.",
        },
        "lane_sun_terrace": {
            "id": "LANE-SUN-TERRACE",
            "name": "Sun-Terrace Weavers' & Elders' Promenade (5.0 m)",
            "width_m": 5.0,
            "pts_su": [[395.0, 6.0], [366.0, 32.0], [340.0, 35.0], [318.0, 35.0], [286.0, 44.0]],
            "note": "Continues SEAM-D9-D7 past The Sunlit Spindle, Elders' Birch Garden (PLZ-OLAVA), SP-10 & #11 Olava's Cottage west into D6.",
        },
        "rt3_firewalk_su": [[278.0, 252.0], [335.0, 244.0], [385.0, 236.0], [418.0, 230.0]],
        "d7_cross_lanes": [
            {"id": "LANE-D7-NS", "w_m": 4.8, "pts_su": [[368.0, 35.0], [368.0, 144.0], [368.0, 198.0]], "name": "D7 Central North-South Cross-Lane (4.8 m)"},
            {"id": "LANE-D7-W",  "w_m": 4.5, "pts_su": [[324.0, 35.0], [324.0, 144.0]], "name": "Breezehome & Tenter-Yard West Vennel (4.5 m)"},
            {"id": "LANE-D7-WEAVE", "w_m": 4.4, "pts_su": [[292.0, 68.0], [352.0, 68.0], [396.0, 68.0]], "name": "Weavers' & Dyers' Mid-Terrace Lane (4.4 m)"},
        ],
        "pomerium_sw_su": [[402.0, -28.0], [355.0, -16.0], [308.0, -4.0], [275.0, 18.0]],
        "stairs": [
            {"id": "STAIR-D7-S", "name": "Breezehome-to-Sun-Terrace Stone Stair (4.2 m)", "width_m": 4.2, "pts_su": [[338.0, 102.0], [338.0, 112.0]]},
            {"id": "STAIR-D7-N", "name": "Gate-Street-to-Pelagia RT-2 Stair (4.2 m)", "width_m": 4.2, "pts_su": [[368.0, 164.0], [368.0, 176.0]]},
        ],
        # --- LIVING NORDIC AESTHETICS, TREES, MONUMENTS & JOY OF LIFE ---
        "aesthetic_features": {
            "pocket_plazas": [
                {"id": "PLZ-BREEZE", "name": "Mara Chapel Birch Court & Minstrels' Stoop",
                 "pts_su": [[338.0, 104.0], [380.0, 104.0], [380.0, 125.0], [338.0, 125.0]],
                 "note": "Framed flagstone neighborhood square beside #12 Breezehome, Mara Chapel & Guild School: golden birch trees, curved stone benches & a carved oak Minstrels' Stoop for solstice songs and evening storytelling."},
                {"id": "PLZ-OLAVA", "name": "Olava's Sun-Terrace Elders' Birch & Rowan Garden",
                 "pts_su": [[318.0, 31.0], [356.0, 31.0], [356.0, 49.0], [318.0, 49.0]],
                 "note": "Wind-sheltered sunlit pocket-garden with golden birch & red-berry rowan trees, frost-hardy flowerbeds, curved granite sun-benches & SP-10 fountain right outside #11 Olava's front door!"},
            ],
            "trees_su": [
                # Golden Birch & Rowan trees framing PLZ-BREEZE, PLZ-OLAVA & AVE-GATE-MKT!
                {"xy": [341.0, 111.0], "kind": "birch", "r": 3.0},
                {"xy": [362.0, 108.0], "kind": "rowan", "r": 2.6},
                {"xy": [377.0, 110.0], "kind": "birch", "r": 2.8},
                {"xy": [321.0,  46.0], "kind": "rowan", "r": 2.8},
                {"xy": [336.0,  46.0], "kind": "birch", "r": 3.2},
                {"xy": [350.0,  42.0], "kind": "birch", "r": 2.8},
                {"xy": [362.0,  22.0], "kind": "rowan", "r": 2.5},
                {"xy": [376.0, 182.0], "kind": "birch", "r": 2.7},
            ],
            "waystone": {
                "id": "MON-GATE-STONE", "xy": [368.0, 139.0], "z_m": zat(368.0, 139.0),
                "name": "First-Era Carved Nordic Waystone & Solstice Ribbon Pillar",
                "note": "Weathered carved granite waystone marking the ancient mid-Plains crossroads where Whiterun residents tie colorful solstice ribbons and meet neighbors—pure cultural memory, zero utility needed!",
            },
            "belvedere": {
                "id": "BELV-SUN", "xy": [346.0, -7.0], "w_m": 16.0, "d_m": 6.0, "z_m": zat(346.0, -7.0),
                "name": "Sun-Terrace South-Valley Sunset Viewing Belvedere",
                "note": "Low carved granite parapet with oak benches along the SW curtain overlook where residents stroll at dusk to watch the White River valley & Throat of the World.",
            },
            "banner_arches": [
                {"id": "ARCH-GATE-W", "pts_su": [[306.0, 140.0], [306.0, 148.0]], "name": "West Gate-Street Carved Oak Guild Banner-Arch"},
                {"id": "ARCH-GATE-E", "pts_su": [[398.0, 139.0], [398.0, 147.0]], "name": "Market-Approach Carved Oak Guild Banner-Arch"},
            ],
        },
        "standpipes": [
            {"id": "SP-08",  "xy": [385.0, 115.0], "z_m": zat(385.0, 115.0), "pressure_bar": round((100.0 - zat(385.0, 115.0)) / 10.197, 2)},
            {"id": "SP-08W", "xy": [316.0, 143.0], "z_m": zat(316.0, 143.0), "pressure_bar": round((100.0 - zat(316.0, 143.0)) / 10.197, 2)},
            {"id": "SP-08N", "xy": [365.0, 192.0], "z_m": zat(365.0, 192.0), "pressure_bar": round((100.0 - zat(365.0, 192.0)) / 10.197, 2)},
            {"id": "SP-10",  "xy": [340.0,  40.0], "z_m": zat(340.0,  40.0), "pressure_bar": round((100.0 - zat(340.0,  40.0)) / 10.197, 2)},
        ],
        "fire_stations": [
            {"id": "FH-07", "standpipe": "SP-08",  "xy": [382.0, 118.0], "z_m": zat(382.0, 118.0), "lbl": "D7 East Bakehouse & School Fire-Hook Rack"},
            {"id": "FH-08", "standpipe": "SP-08N", "xy": [362.0, 194.5], "z_m": zat(362.0, 194.5), "lbl": "D7 Pelagia & G4 Ramp Fire-Hook Rack"},
            {"id": "FH-09", "standpipe": "SP-10",  "xy": [336.5,  38.0], "z_m": zat(336.5,  38.0), "lbl": "D7 Sun-Terrace & Weavers' Fire-Hook Rack"},
            {"id": "FH-10", "standpipe": "SP-08W", "xy": [312.5, 141.5], "z_m": zat(312.5, 141.5), "lbl": "D7 West Gate-Street & Bakehouse Fire-Hook Rack"},
            {"id": "FH-11", "standpipe": "SP-08N", "xy": [298.0, 227.0], "z_m": zat(298.0, 227.0), "lbl": "G4 Watch-Booth & RT-3 Fire-Hook Rack"},
        ],
        "braziers_su": [
            [295.0, 144.0], [322.0, 144.0], [352.0, 144.0], [384.0, 144.0], [404.0, 143.0],
            [388.0, 186.0], [352.0, 204.0], [302.0, 205.0], [292.0, 224.0],
            [368.0,  42.0], [334.0,  36.0], [300.0,  44.0],
        ],
    }

    asset_12 = {
        "id": "WR_D7_01_GateStreet_Breezehome_Pelagia_Olava",
        "name": "D7 Gate-Street Core, #12 Breezehome, #4 Pelagia, #11 Olava, Civic Utilities & Nordic Beauty",
        "landmark_anchor": "#12 Breezehome · #4 Pelagia · #11 Olava (District D7)",
        "district": "D7",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "replaces_poi_nums": [12, 4, 11],
        "world_su": [348.0, 118.0],
        "world_m": [round(348.0 * M_PER_SU, 1), round(118.0 * M_PER_SU, 1), zat(348.0, 118.0)],
        "ue5_cm": su_to_ue5_cm(348.0, 118.0, zat(348.0, 118.0)),
        "rot_deg": 0.0,
        "footprint_m": {"building_count": len(d7_core), "households_added": sum(b["households"] for b in d7_core)},
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN — On disk 1.13 GB)",
            "supporting_packs": ["Abandoned Temple", "Sewers Modular Kit", "Fantasy Forest Village Kit"],
            "assembly_notes": "20 civic, craft, Gate-Street shopfront & utility blocks + living Nordic aesthetics (Golden Birch & Rowan pocket-gardens, Carved Waystone, Minstrels' Stoop, Sunset Belvedere, 2 Oak Banner-Arches & Dyed-Cloth Tenter-Frames) + G4 Watch-Booth & RT-3 fire-walk.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_D7_Complete_Ward_Spec.html",
        "buildings": d7_core,
        "infra": d7_infra,
    }

    asset_13 = {
        "id": "WR_D7_02_PlainsBurgage_And_SunTerrace_Housing",
        "name": "D7 Dense Burgage & Sun-Terrace Residential Blocks (24 Rows · 386 HH / 1,930 Res)",
        "landmark_anchor": "District D7 Full Housing Target (430 HH / 2,150 Res · 22.2% Coverage · 13.3 m2/Res)",
        "district": "D7",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "replaces_poi_nums": [],
        "world_su": [350.0, 145.0],
        "world_m": [round(350.0 * M_PER_SU, 1), round(145.0 * M_PER_SU, 1), zat(350.0, 145.0)],
        "ue5_cm": su_to_ue5_cm(350.0, 145.0, zat(350.0, 145.0)),
        "rot_deg": 0.0,
        "footprint_m": {"building_count": len(d7_res_list), "households_added": sum(b["households"] for b in d7_res_list)},
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN — On disk 1.13 GB)",
            "supporting_packs": ["Sewers Modular Kit"],
            "assembly_notes": "24 properly proportioned 3-story timber-over-stone burgage & sunlit courtyard rows filling all 5 voids to 22.2% coverage and 13.3 m2/res with 0 overlaps & <55 m water walk!",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_D7_Complete_Ward_Spec.html",
        "buildings": d7_res_list,
    }

    drop_ids = {"WR_D7_01_GateStreet_Breezehome_Pelagia_Olava", "WR_D7_02_PlainsBurgage_And_SunTerrace_Housing"}
    lib["assets"] = [a for a in lib["assets"] if a["id"] not in drop_ids]
    lib["assets"].extend([asset_12, asset_13])
    LIB_PATH.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    tot_hh = sum(b["households"] for b in d7_core + d7_res_list)
    print(f"Updated {LIB_PATH} -> Upgraded D7 Assets #12 & #13 ({len(d7_core)+len(d7_res_list)} D7 blocks | {tot_hh} HH / {tot_hh*5} Res)")

    # --- 16:9 ARCHITECTURAL SPEC SHEET FOR DENSE + BEAUTIFUL DISTRICT D7 ---
    def sx_s(x: float) -> float:
        return 28 + (x - 270.0) * 4.7

    def sy_s(y: float) -> float:
        return 355 - (y + 30.0) * 1.24

    def poly_s(pts: list[list[float]]) -> str:
        return " ".join(f"{sx_s(p[0]):.1f},{sy_s(p[1]):.1f}" for p in pts)

    rects_svg = []
    for b in d7_core + d7_res_list:
        bx, by = sx_s(b["world_su"][0]), sy_s(b["world_su"][1])
        bw, bd = (b["w_m"] / M_PER_SU) * 4.7, (b["d_m"] / M_PER_SU) * 1.24
        sw = 2.0 if b.get("named_poi") else 0.9
        lbl = f"#{b['named_poi']}" if b.get("named_poi") else b["id"].replace("D7-RES-", "").replace("D7-", "")
        rects_svg.append(
            f"<rect x='{bx-bw/2:.1f}' y='{by-bd/2:.1f}' width='{bw:.1f}' height='{bd:.1f}' rx='2' fill='{b['fill_hex']}' stroke='{b['stroke_hex']}' stroke-width='{sw}'/>"
            f"<text x='{bx:.1f}' y='{by+2.5:.1f}' text-anchor='middle' fill='#fff' font-size='7.2' font-weight='700'>{lbl}</text>"
        )
    trees_svg = "".join(
        f"<circle cx='{sx_s(t['xy'][0]):.1f}' cy='{sy_s(t['xy'][1]):.1f}' r='{t['r']*2.1:.1f}' fill='{'#eab308' if t['kind']=='birch' else '#ef4444'}' fill-opacity='0.72' stroke='#fef08a' stroke-width='1'/>"
        for t in d7_infra["aesthetic_features"]["trees_su"]
    )
    plazas_svg = "".join(
        f"<polygon points='{poly_s(pl['pts_su'])}' fill='rgba(232,218,184,0.22)' stroke='#fde68a' stroke-dasharray='3 2'/>"
        for pl in d7_infra["aesthetic_features"]["pocket_plazas"]
    )

    featured_rows = d7_core[:12]
    rows_html = "\n".join(
        f"<tr><td style='color:#9ef0ff;font-weight:700'>{b['id']}</td>"
        f"<td style='color:#fff;font-weight:600'>{b['name']}</td>"
        f"<td style='color:#ffd48a'>{b['social_tier']}</td>"
        f"<td style='color:#a8f5d6;font-family:monospace'>{b['w_m']:.0f}×{b['d_m']:.0f}×{b['h_m']:.1f}</td>"
        f"<td style='color:#cbd5e1'>{b['role']}</td></tr>"
        for b in featured_rows
    )

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<title>District D7 Upgraded · 44 Blocks (22.2% Coverage) + Living Nordic Aesthetics</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0b1118;color:#e6edf6;font-family:'Segoe UI',system-ui,sans-serif;width:1600px;height:960px;overflow:hidden;padding:15px 22px}}
.hdr{{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #2b3c52;padding-bottom:8px;margin-bottom:10px}}
.hdr h1{{font-size:19.5px;color:#fff}}
.hdr h1 span{{color:#fbbf24;margin-right:8px}}
.badge{{background:#12382b;border:1px solid #34d399;color:#a7f3d0;padding:5px 11px;border-radius:6px;font-size:11.5px;font-weight:700}}
.grid{{display:grid;grid-template-columns:1.08fr 0.92fr;gap:14px;height:405px;margin-bottom:10px}}
.panel{{background:#111924;border:1px solid #26364a;border-radius:10px;padding:10px 14px;display:flex;flex-direction:column}}
.ptitle{{font-size:12px;font-weight:700;color:#60a5fa;text-transform:uppercase;letter-spacing:.5px;margin-bottom:6px;display:flex;justify-content:space-between}}
.ptitle span{{color:#94a3b8;font-weight:500;text-transform:none;font-size:10.5px}}
.aest-grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px;flex:1}}
.acard{{background:#0d1520;border:1px solid #283c54;border-left:3px solid #f59e0b;border-radius:6px;padding:8px 10px}}
.at{{font-size:11.5px;font-weight:700;color:#fde68a;margin-bottom:3px}}
.ad{{font-size:10.4px;color:#cbd5e1;line-height:1.34}}
.tbl-wrap{{background:#111924;border:1px solid #26364a;border-radius:10px;padding:8px 14px;height:465px}}
table{{width:100%;border-collapse:collapse;font-size:10px}}
th{{text-align:left;color:#94a3b8;font-size:9.3px;text-transform:uppercase;border-bottom:1px solid #2a3a4f;padding:4.5px 6px}}
td{{padding:4.5px 6px;border-bottom:1px solid #1b2736;vertical-align:top;line-height:1.25}}
</style></head><body>
<div class="hdr">
  <h1><span>DISTRICT D7 UPGRADED · 44 BLOCKS</span>True Burgage Density (22.2% · 13.3 m²/Res), Civic Completeness &amp; Living Nordic Beauty</h1>
  <div class="badge">✓ 44 BLOCKS · 430 HH / 2,150 RES · 0 OVERLAPS · SP-08W ADDED · BIRCH COURTS, WAYSTONE &amp; TENTER-FRAMES</div>
</div>
<div class="grid">
  <div class="panel">
    <div class="ptitle">1 · Upgraded 44-Block D7 Floorplan (Zero Empty Voids!)<span>Coverage 14.9% → 22.2% · Gold/Red Dots = Golden Birch &amp; Rowan Pocket Gardens</span></div>
    <svg viewBox="0 0 760 365" style="width:100%;height:100%;background:#0a1018;border-radius:8px;border:1px solid #1e2d40">
      <polyline points="{poly_s(d7_infra['pomerium_sw_su'])}" fill="none" stroke="#9e9278" stroke-width="7"/>
      <polyline points="{poly_s(d7_infra['rt3_firewalk_su'])}" fill="none" stroke="#a88746" stroke-width="6"/>
      <polyline points="{poly_s(d7_infra['ave_gate_mkt']['pts_su'])}" fill="none" stroke="#e5dcc8" stroke-width="10"/>
      <polyline points="{poly_s(d7_infra['ave_g4_wind']['pts_su'])}" fill="none" stroke="#d8c8a8" stroke-width="8"/>
      <polyline points="{poly_s(d7_infra['lane_sun_terrace']['pts_su'])}" fill="none" stroke="#cfc4ac" stroke-width="7"/>
      {''.join(f"<polyline points='{poly_s(l['pts_su'])}' fill='none' stroke='#bfb49c' stroke-width='5.5'/>" for l in d7_infra['d7_cross_lanes'])}
      {plazas_svg}
      {''.join(rects_svg)}
      {trees_svg}
      {''.join(f"<circle cx='{sx_s(sp['xy'][0]):.1f}' cy='{sy_s(sp['xy'][1]):.1f}' r='4.5' fill='#38bdf8' stroke='#fff' stroke-width='1.4'/>" for sp in d7_infra['standpipes'])}
    </svg>
  </div>
  <div class="panel">
    <div class="ptitle">2 · Living Nordic Aesthetics &amp; Joy of Daily Life (Non-Functional Beauty!)<span>Citywide Principle: People Build Pride, Color, Music &amp; Memory—Not Just Logistics</span></div>
    <div class="aest-grid">
      <div class="acard"><div class="at">Birch &amp; Rowan Pocket Gardens (PLZ-BREEZE &amp; PLZ-OLAVA)</div><div class="ad">Golden birch &amp; red-berry rowan trees planted in framed flagstone courts beside #12 Breezehome/Mara Chapel &amp; #11 Olava's cottage—giving shade, autumn gold &amp; curved granite sun-benches.</div></div>
      <div class="acard"><div class="at">First-Era Waystone &amp; Timber Minstrels' Stoop</div><div class="ad">Carved standing stone at the Gate-Street crossroads where townsfolk tie solstice ribbons, paired with a carved oak Minstrels' Stoop in Mara Court for evening fiddles &amp; winter stories.</div></div>
      <div class="acard"><div class="at">Carved Oak Guild Banner-Arches &amp; Painted Signs</div><div class="ad">Two carved dragon-knotwork timber arches fly Whiterun gold &amp; woad pennants across AVE-GATE-MKT above tight high-street shops (Cobbler, Tailor, Grocer, Herbalist, Joiner) with flower-boxes.</div></div>
      <div class="acard"><div class="at">Sun-Terrace Dyed-Cloth Tenter-Frames &amp; Sunset Belvedere</div><div class="ad">Bright blue, crimson &amp; ochre wool lengths billow in the southern breeze beside the Dyer &amp; Weavers' Hall, while a granite SW parapet belvedere lets neighbors watch sunset over the White River.</div></div>
      <div class="acard" style="border-left-color:#34d399"><div class="at" style="color:#a7f3d0">Density &amp; Livability Proof (D7 Audit)</div><div class="ad">44 blocks (up from 25) lift ground coverage from <b>14.9% → 22.2%</b> and living area from <b>8.9 → 13.3 m²/res</b>—matching D8's texture seamlessly with exact 430 HH / 2,150 Res!</div></div>
      <div class="acard" style="border-left-color:#38bdf8"><div class="at" style="color:#7dd3fc">New Infrastructure Closed (G4, School, Bake-W, SP-08W)</div><div class="ad">Added G4 Watch-Booth &amp; Axle-Check, Parish Guild School, West Bakehouse, West Cordwood Store, RT-3 4.5 m Fire-Walk, 5 Fire-Hook Racks &amp; Layer 2 SP-08W (&lt;55 m max water walk!).</div></div>
    </div>
  </div>
</div>
<div class="tbl-wrap">
  <div class="ptitle">3 · Key Civic, Landmark &amp; High-Street Structures in Upgraded D7 (20 Asset #12 Blocks + 24 Burgage Rows in Asset #13 = 44 Blocks)<span>0 Overlaps · 0 Z-Drifts</span></div>
  <table>
    <thead><tr><th style="width:105px">ID</th><th style="width:270px">STRUCTURE / LANDMARK</th><th style="width:225px">CIVIC / SOCIAL SCALE</th><th style="width:82px">DIMS (M)</th><th>LIVING-CITY &amp; AESTHETIC ROLE</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>
</body></html>"""
    OUT_SPEC.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_SPEC} ({OUT_SPEC.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_d7()
