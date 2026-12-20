"""Proposed gravity drains and static supply profiles on the common engineering datum."""

import math
import re
import numpy as np
import networkx as nx
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, diags, eye, hstack, vstack
from plan_geometry import plan, water, require, sample, chain, stations, S, length
from plan_sites import taps


def cut_zones(street, pads):
    # A bounding box over each short road edge reserves its lowest proposed level.
    for e in street["edges"]:
        a, b = [np.array(street["nodes"][e[k]][:3]) for k in ("a", "b")]
        r = e["width_m"] / 2 / S
        yield np.minimum(a, b)[:2] - r, np.maximum(a, b)[:2] + r, min(a[2], b[2])
    for pad in pads.values():
        if pad["cells"]:
            for x, y, X, Y, base, _ in pad["cells"]:
                yield [x, y], [X, Y], base
        else:
            yield *pad["bounds"], min(pad["low"], pad["floor"]) - 0.3


def envelope(points, zones):
    # Conservative along every interval, including cuts that fall between survey vertices.
    low, high = np.minimum(points[1:], points[:-1]), np.maximum(points[1:], points[:-1])
    ground = sample(*points.T)
    cap = ground.copy()
    left, bottom = low.min(axis=0)
    right, top = high.max(axis=0)
    for (x, y), (X, Y), base in zones:
        if x > right or y > top or X < left or Y < bottom:
            continue
        i = np.where(
            (low[:, 0] <= X) & (low[:, 1] <= Y) & (high[:, 0] >= x) & (high[:, 1] >= y)
        )[0]
        for j in (i, i + 1):
            cap[j] = np.minimum(cap[j], base)
    return ground, cap


def open_transfer(pts, source, destination):
    """Fit a descending vented flume to the hill between two fixed free surfaces."""
    n = len(pts)
    ground = sample(*pts.T)
    step = np.diff(chain(pts))
    diff = diags([1.0, -1.0], [0, 1], shape=(n - 1, n))
    slopes = hstack([vstack([diff, -diff]), csr_matrix((2 * (n - 1), n))])
    # Minimise integrated departure from ground. Weight short terrain intervals
    # by length so a cluster of triangle crossings cannot dominate the alignment.
    weights = np.r_[0, step] + np.r_[step, 0]
    constraints = vstack(
        [slopes, hstack([eye(n), -eye(n)]), hstack([-eye(n), -eye(n)])]
    )
    sol = linprog(
        np.r_[np.zeros(n), weights],
        A_ub=constraints,
        b_ub=np.r_[step * 0.60, -step * 0.005, ground, -ground],
        bounds=[(source, source)]
        + [(None, None)] * (n - 2)
        + [(destination, destination)]
        + [(0, None)] * n,
        method="highs",
    )
    require(sol.success, "No gravity transfer between tanks")
    return np.column_stack([pts, sol.x[:n], ground]).tolist()


def supply(zones):
    tanks = {
        i["id"]: dict(
            xy=i["xy"], head=i["head_z_m"], offset_m=i["head_z_m"] - sample(*i["xy"])
        )
        for i in water["castella"]
    }
    for name, params in plan["tanks"].items():
        tanks[name] = dict(**params, offset_m=params["head"] - sample(*params["xy"]))
    mains = {}
    transfers = {}
    for run in water["potable_runs"]:
        start, end = run["from"], run["to"]
        tank = tanks[start]
        head = tank["head"]
        if end in tanks:
            drop = head - tanks[end]["head"]
            require(drop > 0, "Invalid transfer")
            pts = stations([tank["xy"], *run["pts"][1:-1], tanks[end]["xy"]])
            transfers[run["id"]] = dict(
                source=start,
                destination=end,
                drop_m=drop,
                points=open_transfer(pts, head, tanks[end]["head"]),
            )
            continue
        pts = stations([tank["xy"], *plan["pipe_via_su"].get(end, []), taps()[end]])
        ground, cap = envelope(pts, zones)
        z = np.minimum(cap - plan["pipe_burial_m"], head - plan["minimum_head_m"])
        # A vented service riser returns from the buried line to the outlet.
        bars = (head - z) * 0.0981
        outlet = (head - ground[-1]) * 0.0981
        require(
            outlet > 0 and bars.max() <= plan["max_static_bar"],
            f"{end} {bars.max():.3f} bar",
        )
        mains[end] = dict(
            parent=start,
            points=np.column_stack([pts, z, ground, cap]).tolist(),
            outlet_bar=outlet,
            max_bar=bars.max(),
            min_bar=bars.min(),
            deepest_m=max(ground - z),
        )
    return dict(tanks=tanks, transfers=transfers, mains=mains)


def drainage(zones, supply):
    # Keep the vault extrados below any pressure-main interval it can encounter.
    vaults = []
    for main in supply["mains"].values():
        p = np.array(main["points"])
        for a, b in zip(p, p[1:]):
            vaults.append(
                (
                    np.minimum(a, b)[:2] - 1,
                    np.maximum(a, b)[:2] + 1,
                    min(a[2], b[2]) + 0.5,
                )
            )
    graph = nx.DiGraph()
    caps = {}
    drains = {}
    for t in water["subsurface_sewer_system"]["trunks"]:
        name = t["id"]
        crown = (
            float(re.search(r"× ([0-9.]+) m", t["cross_section"])[1])
            + plan["vault_shell_m"]
        )
        path = plan["sewers_su"].get(name, t["pts"])
        segments = []
        for a, b in zip(path, path[1:]):
            n = math.ceil(length(a, b) / 12)
            nodes = list(map(tuple, np.linspace(a, b, n + 1)))
            segments.extend(zip(nodes, nodes[1:]))
        pts = stations([segments[0][0]] + [b for _, b in segments])
        ground, ceiling = envelope(pts, zones + vaults)
        off = 0
        drains[name] = dict(crown_m=crown, segments=segments, profile=[], shafts=[])
        for a, b in segments:
            last = off + 1
            while np.linalg.norm(pts[last] - b) > 1e-7:
                last += 1
            part = slice(off, last + 1)
            cap = min(ceiling[part]) - plan["min_cover_m"] - crown
            for p in (a, b):
                caps[p] = min(caps.get(p, math.inf), cap)
            require(not graph.has_edge(a, b), "Duplicated drain")
            graph.add_edge(
                a,
                b,
                length=length(a, b),
                survey=(pts[part], ground[part], ceiling[part]),
            )
            off = last
    require(nx.is_directed_acyclic_graph(graph), "Drain loop")
    sinks = [p for p in graph if not graph.out_degree(p)]
    require(sinks == [(1055, -110)], "Disconnected drains")
    # Highest allowable invert at each shared chamber, downstream only.
    levels = caps.copy()
    for p in nx.topological_sort(graph):
        for q in graph[p]:
            levels[q] = min(
                levels[q], levels[p] - length(p, q) * plan["min_fall_pct"] / 100
            )
    require(levels[sinks[0]] >= plan["outfall_m"], "Gravity outlet impossible")
    levels[sinks[0]] = plan["outfall_m"]
    # Grade out minor steps. Preserve a drop structure where a cliff requires one.
    for p in reversed(list(nx.topological_sort(graph))):
        for q in graph[p]:
            ramp = levels[q] + length(p, q) * plan["max_fall_pct"] / 100
            if levels[p] - ramp < 2.5:
                levels[p] = min(levels[p], ramp)
    for name, drain in drains.items():
        for a, b in drain.pop("segments"):
            pts, ground, cap = graph[a][b]["survey"]
            d = chain(pts)
            slope = min((levels[a] - levels[b]) / d[-1], plan["max_fall_pct"] / 100)
            invert = levels[a] - d * slope
            cover = cap - invert - drain["crown_m"]
            require(
                min(cover) >= plan["min_cover_m"] - 1e-7
                and slope >= plan["min_fall_pct"] / 100 - 1e-8,
                "Drain geometry " + name,
            )
            rows = np.column_stack([pts, invert, ground, cap]).tolist()
            drain["profile"].extend(rows[1:] if drain["profile"] else rows)
            if invert[-1] - levels[b] > 1e-7:
                drain["shafts"].append([*b, invert[-1], levels[b]])
                drain["profile"].append([*b, levels[b], ground[-1], cap[-1]])
    return drains


def seasons():
    demand = water["water_mass_balance_daily"]["total_consumptive_l_per_day"] / 86400
    civic, west, moat = [c["flow_lps"] for c in water["open_cascades"]]
    rows = {}
    for k, s in water["seasonal_hydrology"].items():
        q = s["artesian_lps"]
        release = min(civic, q - demand - west)
        require(release >= 0 and west >= moat, "Seasonal deficit")
        rows[k] = dict(
            source=q,
            consumed=demand,
            central=release,
            west=west,
            moat_from_west=moat,
            residual=q - demand - release - west,
        )
    return rows
