"""Build or verify the M1 proposal without modifying the historical layer exports."""

import argparse
import io
import base64
from PIL import Image
from plan_geometry import z
import json
import math
from pathlib import Path
import numpy as np
import networkx as nx
from plan_geometry import (
    STATE,
    OUT,
    S,
    require,
    anchors,
    ward,
    plan,
    sites,
    length,
    collisions,
)
from plan_streets import streets, authored
from plan_sites import walks, pads, taps
from plan_water import seasons, cut_zones, supply, drainage


def design():
    roads = streets()
    foundations = pads()
    routes = walks(roads, foundations)
    zones = list(cut_zones(roads, foundations))
    clean = supply(zones)
    drains = drainage(zones, clean)
    yards = {
        i["id"]: dict(
            xy=plan["yards_su"].get(i["id"], i["xy"]),
            r_m=plan["yard_radii_m"].get(i["id"], i["r_m"]),
        )
        for i in ward["turning_yards"]
    }
    return dict(
        revision=plan["revision"],
        scenario=plan["scenario"],
        question=plan["question"],
        streets=roads,
        pads=foundations,
        walks=routes,
        water=clean,
        sewers=drains,
        flows=seasons(),
        yards=yards,
        anchors=[
            dict(number=t["num"], xy=t["xy"], tier=t["tier"], shift_m=t["shift_m"])
            for t in anchors["landmarks_26"]
        ],
        districts={i["id"]: i["pts"] for i in anchors["districts"]},
        previous={
            **{k: pts for k, (_, pts) in authored().items()},
            **{
                t["id"]: t["pts"]
                for t in anchors["emergent_streets"]
                if t["id"] in plan["approaches"]
            },
        },
    )


def verify(d):
    # Re-evaluate exported geometry independently of routing and optimisation.
    r = d["streets"]
    nodes = r["nodes"]
    graph = nx.Graph()
    graph.add_nodes_from(range(len(nodes)))
    require(len(d["anchors"]) == 26 and len(d["districts"]) == 12, "Identity register")
    for t in d["anchors"]:
        if t["tier"] == "A":
            require(
                t["shift_m"] <= plan["anchor_exceptions_m"].get(str(t["number"]), 0),
                "Unreviewed landmark shift",
            )
    require(
        set(r["routes"])
        == set(authored()) | set(plan["links"]) | set(plan["approaches"]),
        "Missing alignment",
    )
    for edge in r["edges"]:
        a, b = edge["a"], edge["b"]
        x, y = nodes[a], nodes[b]
        limit = min(plan["grades_pct"][r["routes"][k]["mode"]] for k in edge["routes"])
        dist = length(x[:2], y[:2])
        require(
            dist > 0 and abs(x[2] - y[2]) * 100 <= limit * dist + 1e-5, "Deck grade"
        )
        require(
            not len(collisions(x[:2], y[:2], edge["width_m"] / 2)),
            "Carriageway blocked",
        )
        require(not graph.has_edge(a, b), "Duplicate length")
        graph.add_edge(a, b, **edge)
    require(nx.is_connected(graph), "Isolated network")
    for k, route in r["routes"].items():
        for a, b in nx.utils.pairwise(route["nodes"]):
            require(k in graph[a][b]["routes"], "Missing route edge")
    require(min(r["body_clearance_m"].values()) > 0, "Cart body conflict")
    for trip in r["trips"].values():
        for a, b in nx.utils.pairwise(trip):
            edge = graph[a][b]
            require(
                edge["width_m"] >= plan["scenario"]["vehicle_width_m"]
                and any(r["routes"][k]["mode"] != "foot" for k in edge["routes"]),
                "Cart access",
            )
    for y in d["yards"].values():
        require(
            not len(collisions(y["xy"], y["xy"], y["r_m"])), "Blocked receiving yard"
        )
    require(d["pads"].keys() == sites.keys(), "Site schedule incomplete")
    for k, p in d["pads"].items():
        if p["high"] - p["low"] > 0.5:
            a, b = p["bounds"]
            area = sum((X - x) * (Y - y) for x, y, X, Y, _, _ in p["cells"])
            require(
                abs(area - (b[0] - a[0]) * (b[1] - a[1])) < 1e-6
                and all(c[4] < p["floor"] for c in p["cells"]),
                "Missing support " + k,
            )
    require(
        d["walks"].keys() == {k for k, v in sites.items() if v["residents"]},
        "Missing residential access",
    )
    outlets = taps()
    for k, w in d["walks"].items():
        points = np.array(w["points"])
        require(
            tuple(points[-1, :2]) == outlets[w["tap"]]
            and points[0, 2] == d["pads"][k]["floor"],
            "Door or tap mismatch " + k,
        )
        delta = np.diff(points, axis=0) * [S, S, 1]
        total = np.sum(np.linalg.norm(delta, axis=1))
        require(
            total <= plan["door_limit_m"] and abs(total - w["walk_m"]) < 1e-5,
            "Walking distance " + k,
        )
        require(
            np.all(
                np.abs(delta[:, 2])
                <= np.linalg.norm(delta[:, :2], axis=1) * 0.55 + 1e-7
            ),
            "Stair grade " + k,
        )
        for a, b in zip(points, points[1:]):
            require(not len(collisions(a, b, -0.001)), "Walk through building " + k)
    transfers = d["water"]["transfers"]
    require(len(transfers) == 3, "Missing tank transfer")
    for line in transfers.values():
        for i, key in [(0, "source"), (-1, "destination")]:
            tank = d["water"]["tanks"][line[key]]
            require(
                line["points"][i][:3] == [*tank["xy"], tank["head"]],
                "Broken head tank connection",
            )
        require(
            np.all(np.diff(np.array(line["points"])[:, 2]) < 0), "Uphill tank transfer"
        )
    mains = d["water"]["mains"]
    require(mains.keys() == outlets.keys(), "Missing pressure line")
    for k, m in mains.items():
        p = np.array(m["points"])
        tank = d["water"]["tanks"][m["parent"]]
        require(
            list(p[0, :2]) == tank["xy"] and tuple(p[-1, :2]) == outlets[k],
            "Disconnected pressure line",
        )
        head = tank["head"] - p[:, 2]
        require(
            head.min() >= plan["minimum_head_m"] - 1e-7
            and head.max() * 0.0981 <= plan["max_static_bar"]
            and min(p[:, 4] - p[:, 2]) >= plan["pipe_burial_m"] - 1e-7,
            "Supply profile " + k,
        )
    sewer = nx.DiGraph()
    require(len(d["sewers"]) == 11, "Missing collector")
    for k, t in d["sewers"].items():
        p = np.array(t["profile"])
        require(
            min(p[:, 4] - p[:, 2]) - t["crown_m"] >= plan["min_cover_m"] - 1e-7,
            "Crown cover " + k,
        )
        delta = np.diff(p[:, :3], axis=0)
        dist = np.linalg.norm(delta[:, :2], axis=1) * S
        drop = -delta[:, 2]
        require(
            np.all(drop >= dist * plan["min_fall_pct"] / 100 - 1e-7)
            and np.all(
                (dist == 0) | (drop <= dist * plan["max_fall_pct"] / 100 + 1e-7)
            ),
            "Drain fall " + k,
        )
        nx.add_path(sewer, [tuple(np.round(row[:3], 7)) for row in p])
    require(
        nx.is_directed_acyclic_graph(sewer)
        and [p for p in sewer if sewer.out_degree(p) == 0]
        == [(1055, -110, plan["outfall_m"])],
        "Drain disconnected",
    )
    for f in d["flows"].values():
        require(
            math.isclose(
                f["source"],
                sum(f[k] for k in ("central", "west", "consumed", "residual")),
            )
            and f["residual"] >= 0
            and f["west"] >= f["moat_from_west"],
            "Water budget",
        )


def summary(d):
    roads = d["streets"]
    mains = d["water"]["mains"].values()
    pads = d["pads"].values()
    drains = d["sewers"].values()
    assigned = sum(p["residents"] for p in pads)
    target = sum(
        i["pop_target"]
        for i in anchors["districts"]
        if i["id"] in ["D6", "D7", "D8", "D9"]
    )
    return dict(
        revision=d["revision"],
        status="geometry proposal",
        scenario=d["scenario"],
        streets=dict(
            routes=len(roads["routes"]),
            unique_m=roads["length_m"],
            nodes=len(roads["nodes"]),
            edges=len(roads["edges"]),
            components=1,
            body_clearance_m=roads["body_clearance_m"],
            baseline_conflicts=len(roads["prior_conflicts"]),
            building_conflicts=0,
            approaches={
                k: {f: r[f] for f in ("length_m", "rise_m", "max_pct")}
                for k, r in roads["routes"].items()
                if r["mode"] != "foot"
            },
        ),
        sites=dict(
            scheduled=len(d["pads"]),
            graded=sum(bool(p["cells"]) for p in pads),
            undercrofts=sum(p["kind"] == "split undercroft" for p in pads),
            assigned=assigned,
            unassigned=target - assigned,
            doors=len(d["walks"]),
            max_walk_m=max(v["walk_m"] for v in d["walks"].values()),
            stair_routes=sum(v["stairs"] for v in d["walks"].values()),
        ),
        water=dict(
            standpipes=len(mains),
            max_static_bar=max(m["max_bar"] for m in mains),
            drains=len(drains),
            min_crown_cover_m=min(
                min(p[4] - p[2] - t["crown_m"] for p in t["profile"]) for t in drains
            ),
            drop_shafts=sum(len(t["shafts"]) for t in drains),
            max_shaft_m=max(a - b for t in drains for _, _, a, b in t["shafts"]),
            seasons_lps=d["flows"],
        ),
        open_reviews=[
            "B3 ravine span and abutments",
            "Turning envelopes, traffic, ramp retaining and cut volumes",
            "Undercrofts and stepped access",
            "Dynamic pressure, vented transfers and outfall tailwater",
            "Occupancy, two tier A offsets and camera approval",
        ],
    )


def ue_export(d):
    def cm(p):
        return [round(v * k, 3) for v, k in zip(p, [120, 120, 100])]

    r = d["streets"]
    return dict(
        revision=d["revision"],
        units="cm",
        interpolation="linear",
        road_splines=[
            dict(
                id=k,
                width_cm=t["width_m"] * 100,
                points=[cm(r["nodes"][i]) for i in t["nodes"]],
            )
            for k, t in r["routes"].items()
        ],
        drains={k: [cm(p) for p in v["profile"]] for k, v in d["sewers"].items()},
        mains={k: [cm(p) for p in v["points"]] for k, v in d["water"]["mains"].items()},
        transfers={
            k: [cm(p) for p in v["points"]] for k, v in d["water"]["transfers"].items()
        },
        floors={
            k: dict(
                type=p["kind"],
                level_cm=100 * p["floor"],
                supports=[
                    [cm([x, y, b]), cm([X, Y, p["floor"]])]
                    for x, y, X, Y, b, _ in p["cells"]
                ],
            )
            for k, p in d["pads"].items()
        },
        easements={k: [cm(p) for p in w["points"]] for k, w in d["walks"].items()},
    )


def compact(obj):
    if isinstance(obj, dict):
        return {k: compact(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [compact(v) for v in obj]
    if isinstance(obj, float):
        return round(float(obj), 8)
    return obj


def encode(obj, pretty=False):
    return (
        json.dumps(
            compact(obj),
            indent=2 if pretty else None,
            separators=None if pretty else (",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )


def relief():
    """Embed a subdued north-up relief plate so the review also works offline."""
    dy, dx = np.gradient(z / S)
    light = np.clip((dx + dy + 1) / np.sqrt(1 + dx * dx + dy * dy), -0.4, 1.6)
    shade = 0.82 + 0.22 * light - 0.12 * ((z % 10) < 0.45)
    rgb = np.stack(
        [
            np.interp(z, [-20, 10, 55, 85, 160], channel)
            for channel in (
                [18, 33, 60, 78, 115],
                [37, 53, 72, 80, 103],
                [43, 53, 65, 68, 86],
            )
        ],
        axis=-1,
    )
    buf = io.BytesIO()
    Image.fromarray(np.uint8(rgb * shade[:, :, None])).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def publish(check):
    data = design()
    verify(data)
    status = summary(data)
    if check:
        register = json.loads((STATE / "urban_plan.json").read_text(encoding="utf8"))[
            "masterplan_2d"
        ]
        require(
            register["version"] == status["revision"]
            and register["layer_4_total_network_km"]
            == round(status["streets"]["unique_m"] / 1000, 3)
            and register["layer_4_target_residents"]
            == status["sites"]["assigned"] + status["sites"]["unassigned"],
            "Update the masterplan_2d summary for this revision",
        )
    payload = encode(data)
    html = (
        Path(__file__).with_name("engineering.html.in").read_text(encoding="utf-8-sig")
    )
    html = (
        html.replace("__RELIEF__", relief())
        .replace("__DATA__", payload)
        .replace("__STATUS__", encode(status))
    )
    files = {
        OUT / "plan.json": payload,
        OUT / "UE5_Engineering_cm.json": encode(ue_export(data)),
        OUT.parent / "Whiterun-Engineering.html": html,
        STATE / "engineering_status.json": encode(status, True),
    }
    for path, text in files.items():
        if check:
            require(
                path.exists() and path.read_text(encoding="utf8") == text,
                "Missing or stale " + str(path),
            )
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(text.encode("utf8"))
    print(
        "Verified" if check else "Published",
        status["revision"],
        status["streets"]["routes"],
        "routes,",
        status["sites"]["doors"],
        "doors,",
        status["water"]["drains"],
        "drains,",
        status["water"]["standpipes"],
        "standpipes",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Recompute and fail on any stale or missing output",
    )
    publish(parser.parse_args().check)
