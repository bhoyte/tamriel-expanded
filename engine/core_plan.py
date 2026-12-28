"""Before and after: the village core at one stretch, and drawn in to the spacing of real villages.

python -m engine.core_plan riverwood

Reads S4 and atlas/next.yaml. Writes atlas/data/core_plan.json and atlas/before_after.html (local only). A plan to judge, not the finished layout.
"""

import json
import sys

import numpy as np
from scipy import ndimage

from engine.founding import between
from engine.ground import Grid
from engine.schema import load_yaml


def drawn_in(points, anchor, share):
    return anchor + (np.asarray(points, float) - anchor) * share


def moved(footprint, anchor, share):
    """The building keeps its size and turn. Only its place moves."""
    p = np.asarray(footprint, float)
    return p + drawn_in(p.mean(0), anchor, share) - p.mean(0)


def box(at, size, turn):
    x, y = np.array(size) / 2
    c, s = np.cos(turn), np.sin(turn)
    return np.array([[-x, -y], [x, -y], [x, y], [-x, y]]) @ np.array([[c, s], [-s, c]]) + at


def off_line(shape, line):
    """Clear ground between a street's middle and a wall. Nothing if the street runs through."""
    return min(between(shape, [a, b, b]) for a, b in zip(line, line[1:]))


def bend(line, walls, clear, door):
    """The street with its kinks pulled out and pushed clear of every wall. It ends at the Inn's door."""
    far = np.concatenate([[0], np.hypot(*np.diff(line, axis=0).T).cumsum()])
    at = np.arange(0, far[-1], 2.0)
    q = np.column_stack([np.interp(at, far, line[:, i]) for i in (0, 1)])
    for _ in range(400):
        q[1:-1] += 0.3 * ((q[:-2] + q[2:]) / 2 - q[1:-1])
        for i, p in enumerate(q):
            for w in walls:
                edge = [a + (b - a) * np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1) for a, b in zip(w, np.roll(w, -1, axis=0))]
                near = min(edge, key=lambda e: np.hypot(*(p - e)))
                gap = np.hypot(*(p - near))
                if gap < clear:
                    away = p - w.mean(0)
                    q[i] = p + away / (np.hypot(*away) or 1) * (clear - gap)
    keep = np.array([min(np.hypot(*(p - e)) for e in door) > 0 for p in q])
    return q[keep]


def nearest(shapes):
    return {n: min(between(p, q) for m, q in shapes.items() if m != n) for n, p in shapes.items()}


def run(city, share=None):
    g = Grid(city)
    src, data = g.land.drafts, g.land.data
    c = load_yaml(src / "next.yaml")
    k, n_new = c["core"], c["people"]["homes"] - 6
    k = k | dict(share=share or k["share"])
    old, rest = {}, {}
    for b in load_yaml(src / "draft/S4.yaml")["buildings"]:
        if b["kind"] != "yard" and not b["id"].startswith("NH-"):
            (old if b.get("known") else rest)[b["id"]] = np.array(b["footprint_m"], float)
    before = old | {b["id"]: np.array(b["footprint_m"], float) for b in load_yaml(src / "draft/S4.yaml")["buildings"] if b["id"].startswith("NH-")}
    street = next(np.array(w["path_m"], float) for w in load_yaml(src / "draft/S3.yaml")["keep_clear"] if w["id"] == "KC-1")
    anchor, mill = old["Alvor's house and forge"].mean(0), "Sawmill"
    put = lambda p: moved(p, anchor, k["share"])
    now = {n: p if n == mill else put(p) for n, p in old.items()}
    inn = now["Sleeping Giant Inn"]
    way = bend(drawn_in(street, anchor, k["share"]), [p for n, p in now.items() if n != mill], k["street_clear_m"] + 0.3, inn)
    fine = np.concatenate([a + (b - a) * np.linspace(0, 1, 40)[:, None] for a, b in zip(way, way[1:])])
    grid = np.array([(x, y) for x in np.arange(anchor[0] - 60, anchor[0] + 130, 2.0) for y in np.arange(anchor[1] - 130, anchor[1] + 60, 2.0)])
    shore = ndimage.distance_transform_edt(~g.wet) * g.step
    dry = [q for q in grid if g.z[g.at(q)] >= k["floor_at_least_m"] and g.slope[g.at(q)] <= k["steepest_pct"] and shore[g.at(q)] >= k["from_water_m"]]
    middle = now["Riverwood Trader"].mean(0)
    new = {}
    for i in range(n_new):
        best = None
        for q in dry:
            d = np.hypot(*(fine - q).T)
            j = int(d.argmin())
            if not k["from_street_m"][0] <= d[j] <= k["from_street_m"][1]:
                continue
            a, b = fine[max(j - 3, 0)], fine[min(j + 3, len(fine) - 1)]
            shape = box(q, k["home_m"], np.arctan2(*(b - a)[::-1]))
            gaps = {n: between(shape, p) for n, p in (now | new).items()}
            if min(gaps.values()) < k["wall_gap_m"] or gaps["Sleeping Giant Inn"] < k["from_inn_m"]:
                continue
            if off_line(shape, way) < k["street_clear_m"]:
                continue
            score = np.hypot(*(q - middle))  # Fill the gaps around the shop first
            if best is None or score < best[0]:
                best = (score, shape)
        if best is None:
            break
        new[f"New home {i + 1}"] = best[1]
    after = now | new
    blocked = {n: round(v, 1) for n, p in after.items() if n != mill and (v := off_line(p, way)) < k["street_clear_m"]}
    homes = lambda s: {n: p for n, p in s.items() if n != mill}
    say = lambda s: dict(homes=len(homes(s)), nearest_m={n: round(v, 1) for n, v in nearest(homes(s)).items()}, usual_gap_m=round(float(np.median(list(nearest(homes(s)).values()))), 1),
                         across_m=[round(float(v)) for v in np.ptp(np.concatenate(list(homes(s).values())), axis=0)])
    result = dict(before=say(before), old_six=say(old), after=say(after), placed=len(new), wanted=n_new, too_near_the_street_m=blocked, low_ground=[n for n, p in after.items() if n != mill and g.z[g.at(p.mean(0))] < k["floor_at_least_m"]],
                  shapes={n: p.round(1).tolist() for n, p in after.items()}, street_m=way.round(1).tolist())
    (data / "core_plan.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

    x0, x1, y0, y1 = 560, 860, -1640, -1380
    narrow = ndimage.distance_transform_edt(g.wet) * g.step > k["bank_in_m"]
    pts = lambda p: " ".join(f"{x - x0:.1f},{y1 - y:.1f}" for x, y in p)

    def water(mask):
        inside = mask & (g.xy[..., 0] > x0) & (g.xy[..., 0] < x1) & (g.xy[..., 1] > y0) & (g.xy[..., 1] < y1)
        return "".join(f"<rect x='{x - x0 - g.step / 2:.1f}' y='{y1 - y - g.step / 2:.1f}' width='{g.step * 1.1:.2f}' height='{g.step * 1.1:.2f}'/>" for x, y in g.xy[inside])

    def plan(title, sub, shapes, line, mask):
        body = f"<g fill='#2f6f93'>{water(mask)}</g><polyline points='{pts(line)}' fill='none' stroke='#b89467' stroke-width='5' stroke-linejoin='round'/>"
        names = ''
        for n, p in shapes.items():
            fresh = n.startswith(("NH-", "New"))
            body += f"<polygon points='{pts(p)}' fill='{'#5cc8d7' if fresh else '#e8c468'}' stroke='#0c1116'/>"
            if not fresh:
                x, y = p.mean(0)
                names += f"<text x='{x - x0:.0f}' y='{y1 - y + p[:, 1].max() - y + 8:.0f}'>{n.split(chr(39))[0].replace('Sleeping Giant ', '').replace('Riverwood ', '')}</text>"
        bar = f"<path d='M12 {y1 - y0 - 12}h50' stroke='#fff' stroke-width='2'/><text x='37' y='{y1 - y0 - 17}'>50 m</text>"
        return f"<section><h2>{title}</h2><p>{sub}</p><svg viewBox='0 0 {x1 - x0} {y1 - y0}' role='img' aria-label='{title}'>{body}{names}{bar}</svg></section>"

    b, a = result["before"], result["after"]
    page = f"""<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Riverwood, before and after</title>
<style>body{{margin:0;padding:20px;background:#0c1116;color:#dfe8ef;font:16px/1.5 system-ui}}main{{max-width:1500px;margin:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:20px}}h1{{max-width:1500px;margin:0 auto 14px;font-size:26px}}h2{{margin:0;font-size:20px}}p{{margin:4px 0 10px;color:#b4c4d1}}svg{{width:100%;background:#26331f;border-radius:8px}}text{{font:700 7px system-ui;fill:#fff;text-anchor:middle;paint-order:stroke;stroke:#0c1116;stroke-width:2px}}</style>
<h1>Riverwood, before and after</h1><main>{plan('Before', f"44 people in 12 homes. A home's nearest neighbour usually stands {b['usual_gap_m']:.0f} m away.", before, street, g.wet)}{plan('After', f"About {c['people']['residents']} people in {a['homes']} homes, a working number: {c['people']['range'][0]} to {c['people']['range'][1]} could work. The usual gap is {a['usual_gap_m']:.0f} m, and the river is narrower.", after, way, narrow)}</main>
<p style='max-width:1500px;margin:16px auto'>Gold is a building from the game. Blue is a new home. Stores, yards and gardens still have to be placed, and the ground has to be reshaped to match.</p></html>"""
    (g.land.out / "before_after.html").write_text(page, encoding="utf-8")
    return result


if __name__ == "__main__":
    got = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print(json.dumps({k: v for k, v in got.items() if k not in ("shapes", "street_m")}, indent=1))
