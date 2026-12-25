"""Site-specific sections, arch schedules, and an auditable reconciliation with WR/2."""

from survey import read, save, OUT
from terrain import sample
import numpy as np, math, collections, csv
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def section(b, s):
    # Along and across the actual pad, samples from the unaltered raster.
    x, y = b["xy"]
    a = math.radians(b["yaw"])

    def line(angle, L):
        t = np.linspace(-L / 2, L / 2, 29) / s
        return np.around(
            sample(x + t * math.cos(angle), y + t * math.sin(angle)) * s - b["z"], 2
        ).tolist()

    return [line(a, b["w"]), line(a + math.pi / 2, b["d"])]


def spans(D):
    # Measure the profile along the deck and its two edges. Group by street link.
    s = D["scale"]
    out = []
    for i, (name, k, w, p, q) in enumerate(D["streets"]):
        length = math.dist(p[:2], q[:2]) * s
        angle = math.atan2(q[1] - p[1], q[0] - p[0])
        t = np.linspace(0, 1, 1 + math.ceil(length / 1.5))
        x, y, h = np.array(p)[:, None] + (np.array(q) - p)[:, None] * t
        land = np.array(
            [
                sample(x - lat * math.sin(angle) / s, y + lat * math.cos(angle) / s)
                for lat in [-w / 2, 0, w / 2]
            ]
        )
        delta = (h - land) * s
        raised = delta.max(axis=0) > 3.1
        if name == "High bridge":
            raised[:] = True
        # Group neighbouring bays in a run. One shoulder interval at each end.
        bounds = np.flatnonzero(np.diff(np.r_[False, raised, False])).reshape(-1, 2)
        for lo, hi in bounds:
            l, r = max(0, lo - 1), min(len(t) - 1, hi)
            if r <= l:
                continue
            a, b = t[l], t[r]
            run = (b - a) * length
            if run < 1:
                continue
            peak = max(0, float(delta[:, l : r + 1].max()))
            bays = max(1, round(run / (10 if peak > 7 else 6)))
            out.append(
                dict(
                    edge=i,
                    start=a,
                    end=b,
                    length=round(run, 2),
                    width=w,
                    bays=bays,
                    depth=round(peak, 2),
                    kind="arcade" if peak > 5 else "causeway",
                )
            )
    return out


def reconcile(D):
    old = read(OUT.parent / "whiterun-city/city.json")
    P = D["buildings"]
    s = D["scale"]
    lookup = {b["id"]: b for b in P}
    flags = [b for b in old["buildings"] if abs(b["delta"]) > 12]
    assert len(flags) == 205
    oldhomes = [b for b in old["buildings"] for _ in range(b["homes"])]
    newhomes = [b for b in P for _ in range(b["homes"])]
    # Match units once across the entire city. Preserve named family homes.
    costs = cdist([b["xy"] for b in oldhomes], [b["xy"] for b in newhomes])
    for i, b in enumerate(oldhomes):
        if b["ref"]:
            costs[i] += [0 if b["id"] == t["id"] else 10000 for t in newhomes]
    flows = collections.defaultdict(collections.Counter)
    for i, j in zip(*linear_sum_assignment(costs)):
        flows[oldhomes[i]["id"]][newhomes[j]["id"]] += 1
    audit = []
    for b in flags:
        shares = flows[b["id"]]
        if b["ref"]:
            after = lookup[b["id"]]
            reason = "Re-seat landmark"
        elif shares:
            after = lookup[shares.most_common(1)[0][0]]
            reason = "Rehouse"
        else:
            pool = [t for t in P if t["use"] == b["use"]]
            if pool:
                after = min(pool, key=lambda t: math.dist(t["xy"], b["xy"]))
                reason = "Reassign service"
            else:
                raise ValueError(b["title"])
        audit.append(
            dict(
                id=b["id"],
                title=b["title"],
                ward=b["ward"],
                xy=b["xy"],
                delta=b["delta"],
                oldZ=b["z"] / old["scale"],
                homes=b["homes"],
                to=after["id"],
                action=reason,
                allocations=dict(shares),
                shift=round(s * math.dist(b["xy"], after["xy"]), 1),
                afterDelta=after["delta"],
            )
        )
    D["review"] = sorted(audit, key=lambda r: -abs(r["delta"]))
    assert sum(r["homes"] for r in audit) == 460
    save("allocation.json", dict(flows))
    with (OUT / "205-sites.csv").open("w", encoding="utf-8-sig", newline="") as f:
        rows = csv.DictWriter(f, fieldnames=list(audit[0]))
        rows.writeheader()
        for b in D["review"]:
            rows.writerow(b)


def schedule(D):
    for b in D["buildings"]:
        b["section"] = section(b, D["scale"])
    D["viaducts"] = spans(D)
    reconcile(D)
    print("Review:", collections.Counter(b["action"] for b in D["review"]))
    print("Supports:", collections.Counter(t["kind"] for t in D["viaducts"]))
