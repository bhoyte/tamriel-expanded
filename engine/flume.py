"""The wooden channel that feeds Riverwood's mill wheel.

python -m engine.flume riverwood

Reads atlas/flume.yaml with S3's paths, S4's shapes and S6's ground. Writes atlas/data/flume.json (local only):
the line, its height above ground, frames, digging, wood and what it crosses. Exits 1 if it finds a problem.
"""

import json
import sys

import numpy as np

from engine.ground import Grid
from engine.schema import load_yaml


def flow_l_s(wide, deep, fall, rough):
    """What an open wooden channel carries at an even slope, by Manning's rule."""
    return 1000 * wide * deep * (wide * deep / (wide + 2 * deep)) ** (2 / 3) * np.sqrt(fall) / rough


def wood(c, length, highs):
    """Boards for the channel and round poles for its frames, in cubic metres of finished wood."""
    boards = length * c["board_m"] * (c["inside_m"][0] + 2 * c["side_m"])
    pole = np.pi * c["leg_m"] ** 2 / 4
    poles = 0.0
    for h in highs:
        if h <= 0.3:  # Lies on sleepers
            poles += pole * 1.2
            continue
        foot = 1.0 + 2 * c["splay"] * h
        poles += pole * (2 * h * np.hypot(1, c["splay"]) + 1.2 + foot)
        poles += pole / 2 * 2 * np.hypot(h, foot) * max(1, round(h / 3))  # Braces of half the thickness
    return boards, poles


def side_stress(c):
    """Bending stress in the channel's two sides when full, in N/mm2. Softwood carries several times this."""
    water, boards = c["inside_m"][0] * c["side_m"] * 1000, c["board_m"] * (c["inside_m"][0] + 2 * c["side_m"]) * 600
    moment = (water + boards) * 9.81 * c["frame_every_m"] ** 2 / 8
    return moment / (2 * c["board_m"] * c["side_m"] ** 2 / 6) / 1e6


def run(city):
    g = Grid(city)
    data, src = g.land.data, g.land.drafts
    c = load_yaml(src / "flume.yaml")
    read = lambda n: json.loads((data / n).read_text(encoding="utf-8"))
    spot = {b["id"]: b for b in read("rooms.json")["buildings"]}["Sawmill"]
    hang = load_yaml(src / "views.yaml")["wheel"]
    mid, right, out = (np.array(spot[k]) for k in ("middle_m", "right", "out"))
    size = np.array(spot["size_m"])
    wheel = mid + right * (hang["middle_m"][0] - size[0] / 2) + out * (size[1] / 2 - hang["middle_m"][1])
    line = np.vstack([c["line_m"], wheel - out * 6, wheel])
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    along = np.append(np.arange(0, far[-1], 1.0), far[-1])
    q = np.column_stack([np.interp(along, far, line[:, k]) for k in (0, 1)])
    ground = g.land.height(q[:, 0], q[:, 1])
    here = (q[:, 0] > g.x[0]) & (q[:, 0] < g.x[-1]) & (q[:, 1] < g.y[0]) & (q[:, 1] > g.y[-1])
    at = lambda p: (int(round((g.north - p[1]) / g.step)), int(round((p[0] - g.west) / g.step)))
    ground[here] = [g.z[at(p)] for p in q[here]]
    wet = np.array([g.land.wet[g.land.near(*p)] for p in q])
    rock = np.array([g.land.rock[g.land.near(*p)] for p in q])
    top, end = c["pool_m"] - c["intake_loss_m"] - c["inside_m"][1], c["wheel_top_m"] + c["pour_m"]
    fall = (top - end) / far[-1]
    bed = top - fall * along
    above = bed - ground
    problems = []

    carries = flow_l_s(*c["inside_m"], fall, c["roughness"])
    if carries < c["needs_l_s"]:
        problems.append(f"Carries {carries:.0f} l/s, needs {c['needs_l_s']}")
    crossings = []
    for w in read("infill.json")["ways"]:
        p = np.array(w["line_m"], float)
        if len(p) < 2:
            continue
        gap = np.hypot(*(q[:, None] - p[None, :, :2]).transpose(2, 0, 1))
        k, m = np.unravel_index(gap.argmin(), gap.shape)
        if gap[k, m] < 1.5:
            room = float(bed[k] - 0.2 - p[m, 2])
            crossings.append(dict(way=w["id"], kind=w["kind"], at_m=q[k].round(1).tolist(), room_m=round(room, 1)))
            if room < c["headroom_m"]:
                problems.append(f"{w['id']} has {room:.1f} m under the channel")
    for r in load_yaml(src / "draft/S4.yaml")["buildings"]:
        near = g.inside(r["footprint_m"])
        if any(near[at(p)] for p in q[here]):
            problems.append(f"Crosses {r['id']}")

    frames = np.arange(0, far[-1], c["frame_every_m"])
    highs = np.interp(frames, along, above)
    crib, foot = c["crib"], np.interp(frames, along, ground)
    in_river = foot < crib["flood_m"]
    deep = (crib["flood_m"] + crib["above_flood_m"] - foot[in_river]).clip(0)
    across = np.array(crib["size_m"])
    stone = float((across.prod() * deep).sum() * 0.65)  # A third is gaps
    crib_logs = float((2 * across.sum() * deep / 0.25).sum() / 2 * np.pi * 0.2**2 / 4)  # 20 cm logs, every other course
    boards, round_wood = wood(c, far[-1], highs)
    stress = side_stress(c)
    if stress > 5:
        problems.append(f"The sides bend too much: {stress:.1f} N/mm2")
    dig = np.where(~wet, np.clip(0.1 - above, 0, None) * 1.0, 0).sum()  # A slot 1 m wide where the ground stands higher
    result = dict(
        line_m=[[*p, round(float(b), 2), round(float(h), 1)] for p, b, h in zip(q.round(1).tolist(), bed, above)][::4] + [[*q[-1].round(1).tolist(), round(float(bed[-1]), 2), round(float(above[-1]), 1)]],
        length_m=round(float(far[-1])), fall_pct=round(100 * fall, 2), carries_l_s=round(float(carries)), needs_l_s=c["needs_l_s"],
        highest_m=round(float(above.max()), 1), over_5m_high_m=int((above > 5).sum()), over_water_m=int(wet.sum()), over_rock_m=int(rock.sum()), dug_m=int(((above < 0) & ~wet).sum()), dig_m3=round(float(dig)), cribs=int(in_river.sum()), crib_stone_m3=round(stone), crib_logs_m3=round(crib_logs, 1),
        frames=len(frames), side_stress_n_mm2=round(stress, 1), boards_m3=round(boards, 1), round_wood_m3=round(round_wood, 1), logs_m3=round(boards / c["sawn_share_from_log"] + round_wood, 1),
        crossings=crossings, wheel_m=wheel.round(1).tolist(), months=c["months"], problems=problems,
    )
    (data / "flume.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    got = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print({k: v for k, v in got.items() if k != "line_m"})
    print([p for p in got["line_m"] if p[0] > 540][::2])
    sys.exit(bool(got["problems"]))
