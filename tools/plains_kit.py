"""First-pass exterior assemblies. Local metres, centre-base origin, frontage at -Y."""


def recipe(a):
    w, d, h = a["dims_m"]
    shape = a["shape"]
    source = {
        p.split("/")[-1].lower(): p for p in a["fab_primary"] + a["fab_secondary"]
    }
    parts = []

    def part(name, x, y, z, width, depth, height, yaw=0, finish=None):
        path = source[name.lower()] if not name.startswith(("TRIM_", "/")) else name
        parts.append(
            dict(
                asset=path,
                center=[x, y, z],
                dims=[width, depth, height],
                yaw=yaw,
                finish=finish,
            )
        )

    def post(x, y, height):
        part(
            "/Engine/BasicShapes/Cube", x, y, 0, 0.24, 0.24, height, finish="SilverOak"
        )

    if shape == "well":
        part("TRIM_WR_ConduitWellCurb", 0, 0, 0, w, d, h)
        part("SM_water_plane", 0, 0, 1.03, 1.8, 1.8, 0.01, finish="Woad")
        part("SM_pipe_01", 0, 0.19, 0.38, 0.22, 0.22, 0.7)
        return parts
    if shape == "stall":
        part("SM_market_tent", 0, 0, 0, w, d, h)
        part(
            "/Engine/BasicShapes/Cube", 0, -0.49, 0, 2.6, 0.78, 0.88, finish="SilverOak"
        )
        part("SM_crate_01", -0.87, -0.49, 0.88, 0.57, 0.55, 0.39)
        part("SM_bag", 0.68, -0.49, 0.88, 0.47, 0.45, 0.52)
        return parts
    if shape == "gatehouse":
        for s in (-1, 1):
            part("SM_tower_01", 0, s * 5.32, 0, 8.8, 5.28, 12.3)
            part("SM_flag_01", -4.45, s * 5.32, 5, 0.65, 1.3, 3)
            part("SM_brasero_01", -4.62, s * 3.42, 0, 0.74, 0.74, 1.4)
            part("SM_ruin_01", 4.44, s * 6, 0, 0.96, 2.5, 1.9)
            part("SM_Rock_A", 4.45, s * 4.29, 0, 1, 1.1, 0.77)
        part("SM_entrance_High_wall_01", 0, 0, 0, 5.7, 7.2, 10.5, 90)
        part(
            "SM_entrance_metal_gate",
            -0.6,
            0,
            5.5,
            0.2,
            4.8,
            3.2,
            90,
            finish="ForgedIron",
        )
    elif shape in ("stable", "hall_open", "lavoir", "vault_shed"):
        roof = next(n for n in source if n.startswith("sm_roof"))
        e = h * 0.54
        part(roof, 0, 0, e, w, d, h - e, 90)
        for s in (-1, 1):
            for i in range(5):
                post((i - 2) * w * 0.215, s * d * 0.42, e + 0.6)
        if shape == "stable":
            for i in range(6):
                part(
                    "SM_fence_01",
                    (i - 2.5) * w * 0.16,
                    d * 0.13,
                    0,
                    0.15,
                    d * 0.53,
                    1.35,
                    90,
                )
            part("SM_wood_beam", 0, d * 0.41, e - 0.17, w * 0.89, 0.2, 0.27)
        if shape == "hall_open":
            for i in range(8):
                for s in (-1, 1):
                    part(
                        "SM_market_table_02",
                        (i - 3.5) * w * 0.11,
                        s * d * 0.28,
                        0,
                        2.4,
                        1,
                        0.91,
                    )
        if shape == "lavoir":
            part("SM_pipe_01", 0, 1.85, 0, 0.32, 0.48, 1.44)
        if shape == "vault_shed":
            part("SM_arch_end", 0, 0.1, 0, w * 0.83, d * 0.76, e + 0.3)
            part("SM_crate_group_01", w * 0.22, -d * 0.42, 0, 2.25, 1.1, 1.36)
    elif shape == "tenter":
        for s in (-1, 1):
            for j in range(3):
                x = (j - 1) * 4.95
                for i in (-1, 1):
                    post(x + i * 2.25, s * 3.5, h)
                part("SM_fabric_02", x, s * 3.5, 0.51, 4.48, 0.24, h - 0.6)
    else:
        houses = [n for n in source if n.startswith(("sm_house_0", "sm_long_house"))]
        n = {
            "res_mid": 2,
            "res_long": 3,
            "res_ns": 2,
            "res_cellar": 2,
            "res_manor": 2,
        }.get(shape, 1)
        setback = {
            "hero_forge": 3.8,
            "forge": 3.6,
            "waterwheel": 2.7,
            "chapel": 2.3,
            "hero_arcade": 1.6,
            "barracks": 1.6,
            "hero_inn": 2.1,
        }.get(shape, 1.5)
        height = h - (1.25 if "TRIM_WR_DragonProwFinial" in a["custom_trims"] else 0.25)
        for j in range(n):
            f = (j + 0.5) / n - 0.5
            ns = shape == "res_ns"
            x, y = (
                (0, setback * 0.5 + f * (d - setback)) if ns else (f * w, setback * 0.5)
            )
            part(
                houses[j % len(houses)],
                x,
                y,
                0,
                w if ns else w / n,
                (d - setback) / n if ns else d - setback,
                height,
                90 if not ns else 0,
            )
            if "sm_chimney" in source:
                part(
                    "sm_chimney",
                    x + 0.17 * w / n,
                    y + 0.7,
                    height * 0.54,
                    0.8,
                    0.86,
                    h - height * 0.54,
                )
        if shape == "chapel":
            part("SM_arch", 0, -d / 2 + 1.18, 0, 3.2, 2.15, 4.5)
            for s in (-1, 1):
                part("SM_pillar_01", s * 2.4, -d / 2 + 1.21, 0, 0.62, 0.62, 4)
        if shape in ("forge", "hero_forge"):
            hero = shape == "hero_forge"
            part(
                "SM_forge_02" if hero else "Sm_forge",
                w * 0.26,
                -d / 2 + 1.76,
                0,
                3.8,
                3.4,
                3.55,
            )
            part(
                "SM_anvil_02" if hero else "Sm_anvil_01",
                0.75,
                -d / 2 + 0.9,
                0,
                1.06,
                0.5,
                0.84,
            )
            part("SM_bellows", 1.3, -d / 2 + 2.48, 0, 1.25, 0.88, 0.81)
        if shape == "warehouse":
            part("SM_millstone_01", -3, -d / 2 + 0.78, 0, 1.24, 1.24, 0.38)
        for name in (
            "sm_table_group_01",
            "sm_bench",
            "sm_lantern",
            "sm_barrel_group_01",
            "sm_small_wood",
            "sm_flower_clump_01",
            "sm_crate_02",
            "sm_weapon_holder",
        ):
            if name in source:
                part(name, w * 0.28, -d / 2 + 0.68, 0, 1.7, 1.08, 1.15)
                break
    for trim in a["custom_trims"]:
        if trim.endswith("DragonProwFinial"):
            for s in (-1, 1):
                x, y = (
                    (0, s * 5.32)
                    if shape == "gatehouse"
                    else (s * (w / 2 - 0.89), 0.74)
                )
                part(trim, x, y, h - 1.8, 1.6, 0.4, 1.8, 0 if s > 0 else 180)
        elif trim.endswith("SignBracket_Kit"):
            variant = {
                "hero_shop": "Stag",
                "hero_forge": "Anvil",
                "forge": "Anvil",
                "shop_1bay": "Boot",
                "hero_arcade": "Shears",
            }.get(shape, "Kit")
            part(
                trim[:-3] + variant, -w * 0.23, -d / 2 + 0.79, 2.45, 0.2, 1.4, 1.2, -90
            )
        elif trim.endswith("4DormerCap"):
            part(trim, 0, -d * 0.28, h * 0.5, 10, 2.8, 2.6)
        elif trim.endswith("OvershotWheel"):
            x, y = -w * 0.24, -d / 2 + 1.04
            part(trim, x, y, 0.08, 4.5, 1.2, 4.5)
            # Fixed sluice independent of the axle.
            for i in (-1, 1):
                post(x + i * 1.8, y + 0.72, 4.94)
                part(
                    "/Engine/BasicShapes/Cube",
                    x,
                    y + i * 0.34,
                    4.78,
                    4.3,
                    0.08,
                    0.32,
                    finish="SilverOak",
                )
            part(
                "/Engine/BasicShapes/Cube",
                x,
                y,
                4.7,
                4.3,
                0.76,
                0.08,
                finish="SilverOak",
            )
        elif trim.endswith("LavoirBasin"):
            part(trim, 0, 0, 0, 7.5, 3.2, 1.1)
        # WS-01 is separate infrastructure, never a prop at the D7 drying yard.
    return parts
