"""Write the numbers on sheets S1 to S7 from the data, so the words can't fall behind the drawing.

python -m engine.cards riverwood

Run it after the engines. It rewrites the cards that quote numbers in atlas/draft/S1.yaml to S7.yaml and leaves the rest.
The reasons are ours and live here, next to the numbers they lean on.
"""

from __future__ import annotations

import json
import math
import re
import sys

import numpy as np

from engine import atlas
from engine.founding import spacing
from engine.schema import load_yaml

DATA = "pipeline/cities/riverwood/atlas/data/"
SIDES = ["north", "north-northeast", "northeast", "east-northeast", "east", "east-southeast", "southeast", "south-southeast", "south", "south-southwest", "southwest", "west-southwest", "west", "west-northwest", "northwest", "north-northwest"]
QUIET = 8  # Fewer passes a day than this needs no kept-clear strip


def count(n, one, many=None):
    return f"{n:,} {one if n == 1 else many or one + 's'}"


def mid(shape):
    p = np.array(shape, float)
    p = p[:-1] if len(p) > 2 and np.allclose(p[0], p[-1]) else p
    return np.round(p.mean(0), 2).tolist()


def side(foot, door):
    """The way a door looks out, as a word."""
    from engine.plots import door_side_deg

    return SIDES[round(door_side_deg(foot, door) / 22.5) % 16]


SVEN, FAENDAL, GERDUR, ALVOR = "Sven's house", "Faendal's house", "Gerdur's house", "Alvor's house and forge"


def narrow(m):
    """Ground under a metre wide is one person at a time. The survey can't say more."""
    return f"The narrowest place is {m:.1f} m." if m >= 1 else "At the narrowest place people pass one at a time."


class Facts:
    """Everything the cards quote, read once."""

    def __init__(self, city):
        self.out, self.src = atlas.paths(city)
        for n in ("movement", "infill", "land", "grading", "ground", "mill", "rooms", "street", "services", "helgen", "people", "bounds", "growth", "firegap", "facts"):
            setattr(self, n, json.loads((self.out / "data" / f"{n}.json").read_text(encoding="utf-8")))
        self.goods, self.build = load_yaml(self.src / "goods.yaml"), load_yaml(self.src / "buildings.yaml")["buildings"]
        self.stage = self.people["stages"][self.people["now"]]
        self.marks = {m["id"]: m for m in self.land["landmarks"]}
        self.draft = lambda n: load_yaml(self.src / f"draft/S{n}.yaml")
        self.plan = {b["id"]: b for b in self.draft(4)["buildings"]}
        self.new = [n for n in self.plan if n.startswith("NH-")]
        self.homes = len(self.stage_homes())
        self.trip = self.infill["water_trip_min"]
        from engine.ground import Grid

        self.g = Grid(city)

    def stage_homes(self):
        return [b["id"] for b in self.rooms["buildings"] if b["people"]]

    def dry(self, foot):
        """The lowest whole metre of river rise that wets this shape, or nothing if it stays dry."""
        g, f = self.g, np.array(foot, float)
        if len(f) > 4:
            f = f[:4]
        u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9))
        p = f[0] + (f[1] - f[0]) * u.reshape(-1, 1) + (f[3] - f[0]) * v.reshape(-1, 1)
        rise = [float(g.flood[g.at(q)]) for q in p]
        low = [r for r in rise if 0 < r <= 4]
        return math.ceil(min(low)) if low else None

    def dry_words(self, foot):
        n = self.dry(foot)
        return "dry past +4 m" if n is None else f"floods at +{n} m" if n == 1 else f"dry to +{n - 1} m (floods at +{n} m)"

    def moved(self, card, foot_or_at):
        """Put a card where its building stands now, and say how far that is from the game's spot."""
        at = mid(foot_or_at) if np.ndim(foot_or_at) == 2 else foot_or_at
        card["at_m"] = at
        ref = self.marks.get(card.get("game_ref"))
        card.pop("moved_m", None)
        if ref and (off := math.dist(at, ref["at_m"])) > 1:
            card["moved_m"] = round(off + 0.05, 1)
        return card


def save(F, n, d):
    import yaml

    class Tidy(yaml.SafeDumper):
        def ignore_aliases(self, data):
            return True

    def rows(dumper, data):
        flat = data and all(isinstance(x, (int, float)) or (isinstance(x, list) and x and all(isinstance(y, (int, float)) for y in x)) for x in data)
        return dumper.represent_sequence("tag:yaml.org,2002:seq", data, flow_style=bool(flat))

    Tidy.add_representer(list, rows)
    file = F.src / f"draft/S{n}.yaml"
    head = "".join(re.findall(r"\A(?:#.*\n)+", file.read_text(encoding="utf-8")))
    file.write_text(head + yaml.dump(d, Dumper=Tidy, sort_keys=False, allow_unicode=True, width=200), encoding="utf-8", newline="\n")


# ---- S3
USES = {"P1": "Pack animals and water carriers cross here, beside the Trader.", "P5": "Guests, pack animals and people leaving for work all pass the Inn.", "P8": "One lane on the bridge. Carts and pack strings wait for each other.", "P9": "Horses led to the river meet people with buckets.",
        "T2": "Rock on one side and the steep bank on the other. Everything from the south squeezes through.", "T5": "Every full bucket in the village comes up this short, steep piece. S6 cuts it wider.", "T8": "Horses were led down here before the ramp. KC-7 now goes round it, so nothing has to stay clear.", "T3": "The way in from the bridge. Wide enough for a cart."}
ROUTE_WHY = {"water for homes": "Nobody has a well. This is the walk for every drink and every pot.", "water for horses": "The game's own chore: a bucket to fill at the river and a trough to pour it into.", "pack animals": "This brings in the grain.", "guests and horses": "Guests pay for part of the grain.",
             "logs, if carried": "A test only. Two people can't carry a log this heavy, so logs float instead.", "boards": "Boards are what the village sells.", "mill workers": "The walk to work.", "charcoal and iron": "The forge can't work without either.", "firewood and hay": "Winter stores come in this way.",
             "outside workers": "People who hire out for wages go this way.", "horses led to water": "Visitors' horses drink at the river, so nobody hauls their water."}


def s3(F):
    d, m = F.draft(3), F.movement
    keep = {i["id"]: i for i in d["items"] if not str(i.get("shows") or "").startswith(("P", "T", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9")) and not i["id"].startswith("S3-bldg")}
    src, cards = [DATA + "movement.json"], []
    busy = {b: v for b, v in m["buildings"].items()}
    old = {i["shows"]: i for i in d["items"] if i["id"].startswith("S3-bldg")}
    job = {"Sleeping Giant Inn": "Where the roads meet and travellers stop", "Riverwood Trader": "Where pack loads are weighed and stored", "Alvor's house and forge": "Where axes, saw blades and horseshoes get mended", "Gerdur's house": "The mill owner's home", "Sven's house": "The first home inside the south gate",
           "Faendal's house": "The home nearest the trees", "Sawmill": "Where logs become boards", "Stone bridge": "The way north, and the only way for grain"}
    for name, b in busy.items():
        c = {"id": old[name]["id"], "shows": name, "name": name, "job": job[name]}
        floods = f"The ground here floods at +{b['ground_floods_at_m']} m." if b.get("ground_floods_at_m") else "The ground here stays dry past +4 m."
        trip = f" A trip for water takes {F.trip[name]} minutes." if name in F.trip else ""
        c["why"] = f"{count(b['passes_a_day'], 'pass', 'passes')} a day on {count(len(b['comes_here']) + len(b['walks_past']), 'route')}, {len(b['comes_here'])} of them stopping here. {floods}{trip}"
        c |= {"basis": "calculated"} | ({"game_ref": old[name]["game_ref"]} if old[name].get("game_ref") else {})
        F.moved(c, F.plan[name]["footprint_m"] if name in F.plan else old[name]["at_m"])
        cards.append(c | {"sources": ["RW-GAME-018", *src]})
    for p in m["pinch_points"]:
        kinds = ", ".join(p["kinds"])
        cards.append({"id": f"S3-{p['id']}", "shows": p["id"], "name": f"{p['id']} · near {p['near']} ({p['near_m']} m)", "job": f"A meeting place: {count(p['passes_a_day'], 'pass', 'passes')} a day",
                      "why": f"{USES.get(p['id'], 'Several daily routes share this ground.')} Who comes: {kinds}. The way is {p['clear_width_m']:.1f} m wide here.", "basis": "calculated", "at_m": p["at_m"], "sources": src})
    for t in m["tight_spots"]:
        wide = t["clear_width_m"]
        cards.append({"id": f"S3-{t['id']}", "shows": t["id"], "name": f"{t['id']} · {f'{wide:.1f} m wide' if wide >= 1 else 'one person wide'}, near {t['near']} ({t['near_m']} m)", "job": f"A narrow place: {count(t['passes_a_day'], 'pass', 'passes')} a day",
                      "why": f"{USES.get(t['id'], 'People step aside for each other here.' if t['passes_a_day'] < QUIET else 'Keep it free of fences and stacks.')} Who comes: {', '.join(t['kinds'])}. Widths are good to about 1.3 m.", "basis": "calculated", "at_m": t["at_m"], "sources": src})
    for r in m["routes"]:
        line, n = r["line_m"], r["narrowest"]
        flood = f"It goes under at +{r['floods_at_m']} m." if r.get("floods_at_m") else "It stays dry past +4 m."
        cards.append({"id": f"S3-{r['id']}", "shows": r["id"], "name": f"{r['id']} · {r['start']} → {r['end']}", "job": f"{r['kind'].capitalize()}, {count(round(r['passes_a_day']), 'pass', 'passes')} a day",
                      "why": f"{ROUTE_WHY.get(r['kind'], '')} {r['length_m']} m long with {r['climb_m']} m of climbing, {r['steepest_pct']}% at the steepest. {narrow(n['clear_width_m'])} {flood}".strip(), "basis": "calculated",
                      "at_m": [round(v, 1) for v in line[len(line) // 2][:2]], "sources": src})
    ends = [r["narrowest"] for r in m["routes"]]
    spots = {s["id"]: s for s in m["pinch_points"] + m["tight_spots"]}
    way7 = next(w for w in F.grading["ways"] if w["id"] == "KC-7")
    r19 = next(r for r in m["routes"] if r["kind"] == "horses led to water")
    text = {
        "KC-1": ("Village street", "R10", ["P6", "P5", "P1"], "The street, from the south gate past the forge and the Trader to the Inn. It keeps 8 m clear, room for two carts to pass."),
        "KC-2": ("Bridge road", "R8", ["T3"], "The road from the bridge to the Trader. Every sack of grain comes this way."),
        "KC-3": ("Water path", "R7", ["T5", "P9"], "From the bucket spot over the walkway to the trough. Nothing dirty may stand beside it."),
        "KC-4": ("Board walk", "R12", [], "Boards leave the mill over the south walkway and go to the Trader."),
        "KC-5": ("South road", "R10", ["T2", "T6", "P2", "P3", "P4"], "The road from Helgen, before it reaches the gate."),
        "KC-6": ("Faendal's path", "R15", ["P6"], "A footpath to the mill for the upper homes."),
        "KC-7": ("Horse way", "R19", [], f"From the Inn round the gentle side of the bank and down the new ramp, {way7['length_m']} m and {way7['steepest_pct']:.0f}% at the steepest. {r19['id']} is today's shorter, steeper way. Nothing may be stacked beside a nervous horse."),
    }
    have = {k["id"]: k for k in d["keep_clear"]}
    ramp = F.grading["horse_ramp"]  # Out of the Inn, round the gentle side of the bank, then down the cobbled ramp
    start = next(r for r in m["routes"] if r["kind"] == "horses led to water")["line_m"][0]
    have["KC-7"] = {"id": "KC-7", "path_m": [[float(v) for v in p[:2]] for p in (start, *load_yaml(F.src / "plots.yaml")["horses"]["way_round_m"], ramp["top_m"], ramp["foot_m"])]}
    d["left_behind"] = {"T8": "KC-7"}  # Tight spots on a way we replace, and what replaces it
    d["keep_clear"], strips = [], []
    for k, (name, route, near, why) in text.items():
        near = [n for n in near if n in spots]
        wide = f"{2 * load_yaml(F.src / 'plots.yaml')['strip_half_m'][k]:g} m clear"
        path = [[float(a), float(b)] for a, b in (p[:2] for p in have[k]["path_m"])]
        protects = ", ".join(f"{n} ({spots[n]['passes_a_day']} a day)" for n in near) or f"{route}, {round(next(r['passes_a_day'] for r in m['routes'] if r['id'] == route))} a day"
        d["keep_clear"].append({"id": k, "name": name, "source_route": route, "width_rule": wide, "protects": protects, "why": why, "path_m": path})
        strips.append({"id": f"S3-{k}", "shows": k, "name": f"{k} · {name}", "job": f"Kept free: {wide}", "why": f"{why} It protects {protects}.", "basis": "design", "at_m": path[len(path) // 2], "sources": src})

    w, logs, year = m["water"], m["logs"], F.stage["months"]
    trips, now = list(F.trip.values()), F.people["now"]
    guest = {r["kind"]: r for r in m["routes"]}
    flood = m["flood"]
    say = {
        "S3-water-marker": ("The game's own spot for filling a bucket", f"The island splits the river. The forge, the wheel and every drain are on the village arm, and this spot is on the other. A round trip takes {min(trips)} to {max(trips)} minutes. It goes under at +1 m."),
        "S3-water-near-bank": ("The nearest bank, for washing and for horses", "It's closer than the bucket spot, but it lies below the forge and the mill. So people wash here and water horses, and drink from the other arm."),
        "S3-water-upstream": ("Where people drink when the bucket spot is under water", "Above every drain, beside the south road. S8 shows how it moves with the water's edge in a flood."),
        "S3-water-horses": ("The village's two horses drink at the trough. Visitors' horses go to the river", f"A horse drinks about 60 L a day, so two of them need six buckets. Seven would need 21, so guests' horses walk to the river instead. It is {guest['horses led to water']['length_m']} m straight down the bank today, or {way7['length_m']} m by the ramp we would build. In the coldest weeks they all use the trough."),
        "S3-open-flood-water": ("People draw higher up the bank when the river rises", "The walkway goes under first. Then everyone walks upstream along the bank, above every drain, lets the water settle in a cask and boils it."),
        "S3-log-float": (f"Logs of {logs['each_kg'][0]} to {logs['each_kg'][1]} kg reach the mill without crossing a 2 m walkway", f"The village saws {logs['a_year'][now]} logs a year for itself. Two people can't carry one, so they roll them into the high spring water and pole them across. Garland Mill in New Hampshire worked its logs much the same way."),
        "S3-open-woods-bridge": (keep["S3-open-woods-bridge"]["job"], keep["S3-open-woods-bridge"]["why"]),
        "S3-grades-unbuilt": ("The cart road to Helgen, which is ours", f"It winds {F.helgen['length_m']:,} m round every cliff, past the Guardian Stones, and never climbs more than {F.helgen['steepest_pct']:.0f}%. Two horses pull about {F.helgen['uphill_kg']['2']:.0f} kg up it and four pull {F.helgen['uphill_kg']['4']:.0f}, so the village hires out its own pair for the climb. It closes to carts from December to February. The game's steep line stays as a footpath."),
        "S3-flood-sequence": ("Which ways go under first", " ".join(f"At {k}, {count(len(v), 'route')} {'is' if len(v) == 1 else 'are'} cut." for k, v in flood.items() if isinstance(v, list)) + f" The worst flood we plan for stands {F.mill['storm']['below_m']} m up below the weirs and {F.mill['storm']['above_m']} m above them."),
        "S3-winter-quiet": ("The three quiet months", f"From December to February no pack loads come and the saw stands still. It starts again in March with {round(year['saw_shifts'][2])} half-day shifts. {round(year['days_paid_outside'][0])} days of paid work away fill January."),
        "S3-open-winter-ice": (keep["S3-open-winter-ice"]["job"], keep["S3-open-winter-ice"]["why"]),
        "S3-mill-walkways": (keep["S3-mill-walkways"]["job"], keep["S3-mill-walkways"]["why"]),
        "S3-rough-study-roads": ("An old trial, kept for comparison", "Before the Helgen road we tried a 7.5% cart road along another line. This dashed line shows it. Nothing is built on it."),
    }
    rest = []
    for key, (work, why) in say.items():
        c = {k: v for k, v in keep[key].items() if k != "next"} | {"job": work, "why": why}
        if key == "S3-flood-sequence":
            c["sources"] = ["RW-REC-068", *src]
        if c.get("game_ref"):
            F.moved(c, c["at_m"])
        rest.append(c)
    next(c for c in rest if c["id"] == "S3-winter-quiet")["at_m"] = mid(F.plan["Sleeping Giant Inn"]["footprint_m"])
    d["items"] = cards + strips + rest
    t2 = next((t for t in m["tight_spots"] if t["id"] == "T2"), None)
    j = {s["step"]: s for s in d["log_journey"]}
    j[1]["detail"] = "{logs_yr} sawlogs a year come in from the {woods_ha} ha of near woods, by the south road or over the bridge."
    j[2]["detail"] = "Green logs wait on the bank above the wheel, well away from the washing and the horses."
    j[4]["detail"] = "The village's own boards need {saw_shifts} half-day shifts, about {a_shift} logs each, in March and April."
    j[4]["metric"] = "{saw_shifts} shifts, " + f"{round(year['saw_shifts'][2])} in March"
    j[6]["detail"] = "Boards leave over the 2 m south walkway, {board_deck} m of it on the deck."
    j[7]["detail"] = "{board_len} m to the Trader, {board_climb} m of climbing, {board_pct}% at the steepest and {board_narrow} m at the narrowest."
    d["limits"][1:] = ["Village-side woods are cut first, never the kept wood. Timber from the far bank floats.", "The river stays open all winter, so nobody walks across on ice. In dry weeks a grown person can wade it."]
    for u in d["unknowns"]:
        if u["item"] == "S3-open-flood-water":
            u["answer"] = "From the bank further upstream, above every drain. They let it settle in a cask and boil it."
        if u["item"] == "S3-water-horses":
            u["answer"] = "Both. The village's {horses_own} horses drink at the trough ({horse_trips} buckets a day, {horse_l} L). Up to {horses_led} visiting horses walk to the river, so nobody hauls 21 buckets."
        if u["item"] == "S3-grades-unbuilt":
            u["answer"] = f"By a cart road of {F.helgen['length_m']:,} m that never climbs more than {F.helgen['steepest_pct']:.0f}%, with ten passing places (RW-REC-061). Two horses pull about {F.helgen['uphill_kg']['2']:.0f} kg up it, four pull {F.helgen['uphill_kg']['4']:.0f}. The steep game line stays as a short cut on foot."
    d["asks_for_s4"] = [
        f"Keep all {len(text)} strips free. New homes stand close to the street but never on it.",
        "Give a string of four pack animals room to stand beside the Trader.",
        "Roll logs in well upstream of the washing bank and the bucket spot.",
        "Leave a way open to every door.",
        "Keep floors, grain and hay above the worst flood.",
        "Put new homes near the walkway, because every bucket is carried.",
    ]
    save(F, 3, d)
    return d


# ---- S4
WORK = {"NH-1": ("Mill-Yard & Carpentry", "Saws in spring, hews and mends the rest of the year"), "NH-2": ("Inn, Trade & Stabling", "Looks after the Inn's beds, linen and guests' horses"),
        "NH-3": ("Gardens & Preserving", "Grows, salts and dries food for the village"), "NH-4": ("Woodland & Hauling", "Fells in winter, hauls logs and firewood, brings in the last loads")}
WHY4 = {
    "Sleeping Giant Inn": ("Where travellers stop, and where the village sits down together", "It stands at the meeting of the two roads, as in the game, and closes the end of the street. It is the biggest fire in the village, so nobody else builds within 11 m."),
    "Riverwood Trader": ("The shop, in the middle of the street", "Both its doors face the street and it has no back door, as in the game. So pack animals unload on the gravel yard beside it, and goods are carried across."),
    "Alvor's house and forge": ("The smithy. The village is built round it", "This is the one building that stays exactly where the enlarged map puts it. The rest of the village moved in towards it. Thatch above an open hearth would burn, so the roof is wood shingles with plaster over the fire."),
    "Gerdur's house": ("The mill owner's home, on the upper side of the bench", "It keeps its place behind the others, higher and larger. She can see the street and the way to her mill."),
    "Sven's house": ("The first home inside the south gate", "The common small house, and the pattern for the new ones."),
    "Faendal's house": ("The smallest home, at the edge of the trees", "He hunts and works at the mill, so he lives where the bench meets the forest."),
    "Sawmill": ("The reason the village is here", "It keeps its rock on the island, with the wheel in the mill arm. Two low weirs give the wheel its half metre of fall."),
    "NH-1": ("A home on the lane behind Sven's", "The sawyer's family wants a short walk to the south walkway and the mill."),
    "NH-2": ("A home between the Trader and the Inn", "This family makes the beds and minds the horses, so they live next to both. Their house closes the gap in the street."),
    "NH-3": ("A home on the sunny side, by the gardens", "The gardeners live next to the beds they guard."),
    "NH-4": ("The home by the south gate", "The woodcutters leave early and come back with loads, so they live where the forest road comes in."),
    "ST-granary": ("The main grain store, up on stone piers", "Mice can't climb the piers and air keeps the floor dry. It stands behind the Trader, who keeps the key."),
    "ST-cellar": ("A cool cellar, half dug into the bank", "Butter, cheese and salted food keep longer at an even cold."),
    "ST-grain-reserve": ("The second grain store", "If one store burns or rots, the other carries the village. That's the whole reason it stands apart."),
    "WK-stables": ("Stalls for seven horses", "Two belong to the village and five to guests, so it stands beside the Inn. S6 gives it dry level ground."),
    "ST-hay-barn": ("The hay barn, close to the stables", "Hay burns fastest of all. It stands far from the forge, and the wall it turns to NH-3 is covered in clay."),
    "ST-boards": ("Boards drying on the island", "The sunniest spot in the village, beside the saw, and nobody has to carry wet boards."),
    "ST-charcoal": ("The forge's charcoal, kept away from the forge", "Charcoal has to stay dry and out of reach of sparks, so it is carried over as it's needed."),
    "WK-privies": ("Three stalls for the Inn and the upper homes", "Off the path to the water and well back from the river."),
    "WK-privies-south": ("Three stalls for the lower homes", "One block would mean a long walk in the dark for half the village."),
    "YD-pack-apron": ("Gravel standing for pack animals", "A string of four needs somewhere to stand while it's unloaded, off the street and next to the Trader."),
    "YD-log-bank": ("Where logs wait for high water", "Upstream of the wheel, so they float down to the mill."),
    "YD-horse-bank": ("A cobbled ramp to the river", "Horses drink here and people wash clothes here, below the place where drinking water is drawn."),
    "YD-firewood": ("The shared wood yard", "Each home has its own rack. The rest seasons here, in the middle, where everyone can reach it."),
    "YD-gardens": ("The kitchen garden by NH-3", "Potatoes, cabbages and leeks, as in the game. S14 adds four more plots."),
    "YD-gardens-back": ("The larger garden on the south bench", "The biggest piece of gentle ground that isn't a path or a yard."),
    "YD-manure": ("The dung heap", "Behind its own kerb, close to the stables and gardens and far from the river."),
}


def s4(F):
    d = F.draft(4)
    old, sun = {i["id"]: i for i in d["items"]}, F.infill["sun"]
    racks = [n for n in F.plan if n.startswith("FW-")]
    size = {b["id"]: b for b in F.rooms["buildings"]}
    pairs = {}
    for p in F.firegap["pairs"]:
        pairs.setdefault(p["next_to_it"], []).append((p["walls_apart_m"], p["burning"]))
    src = [DATA + "infill.json"]
    for b in d["buildings"]:
        n, foot = b["id"], b["footprint_m"]
        b.pop("site_id", None)
        kind = b["kind"]
        near = min(pairs.get(n, []), default=None)
        if n in racks:
            home = b.get("home_id") or next(h for h in F.plan if h.replace("-", "") == n[3:] or h.startswith(n[3:]) or n[3:] in h)
            b |= {"role": f"The wood rack for {home}", "users": home, "facing": f"{side(foot, b['door_m']).capitalize()}, open towards {home}", "keeps_clear": f"{home}'s door and the path to it", "dont_know": "How often it is refilled in a hard winter"}
            continue
        job, why = WHY4[n]
        if n in WORK:
            b["label"] = f"{n} · {WORK[n][0]}"
            b["users"] = f"Five people. {WORK[n][1]}"
            b["materials"] = re.sub(r"\(\d\.\d m fall\)", f"({np.ptp([F.g.z[F.g.at(p)] for p in foot]):.1f} m fall)", b["materials"])
        b["role"] = job
        if kind != "yard" and b.get("door_m"):
            b["facing"] = f"{side(foot, b['door_m']).capitalize()}, {'towards the river' if n in ('Sawmill', 'ST-boards') else 'with a free path to the door'}"
        else:
            b["facing"] = "Open ground"
        b["keeps_clear"] = f"{near[0]} m from {near[1]}, its nearest neighbour" if near else "All seven kept-clear strips"
        b["dont_know"] = {"home": "How the family would change it after a few winters", "store": "How full it stands in a bad year"}.get(kind, "How it wears after a few wet years")
    users = {"ST-charcoal": "Alvor, and the charcoal burners who fill it", "WK-privies": "The Inn, Gerdur's, NH-2 and NH-3", "WK-privies-south": "The Trader, Alvor's, Sven's, Faendal's, NH-1 and NH-4", "YD-log-bank": "NH-4's haulers and the mill workers", "YD-firewood": f"All {F.homes} homes", "YD-gardens-back": "Gerdur's, Faendal's and NH-3",
             "WK-stables": "NH-2, for the Inn's guests", "ST-hay-barn": "NH-2, who feed the horses", "YD-horse-bank": "NH-2 with guests' horses, and anyone washing", "YD-manure": "NH-2 and NH-3", "YD-gardens": "NH-3 and the Inn"}
    for b in d["buildings"]:
        if b["id"] in users:
            b["users"] = users[b["id"]]
    cards = []
    for b in d["buildings"]:
        n, foot = b["id"], b["footprint_m"]
        key = next(i["id"] for i in d["items"] if i.get("shows") == n)
        base = {k: v for k, v in old[key].items() if k in ("id", "shows", "basis", "game_ref")}
        if n in racks:
            job, why = b["role"], "An armful of wood should never be more than a few steps from the fire. It holds about a sixth of a hard winter's need at a time." if False else "An armful of wood should never be more than a few steps from the fire."
        else:
            job, why = WHY4[n]
        facts = [f"{b['size_m'][0]:g} × {b['size_m'][1]:g} m", F.dry_words(foot)]
        if n in sun and n in F.trip:
            facts.append(f"no direct sun for {sun[n]['with_buildings']['days_without_sun']} days in midwinter")
        if n in F.trip:
            facts.append(f"{F.trip[n]} minutes for a trip to the water")
        c = base | {"name": b["label"], "job": job, "why": f"{why} {facts[0]}, {', '.join(facts[1:])}."}
        F.moved(c, foot)
        if c.get("moved_m"):
            c["why"] += f" It stands {c['moved_m']:.0f} m from where our enlarged map had put it."
        cards.append(c | {"sources": [*[s for s in old[key].get("sources") or [] if "plots.json" not in s and "people.json" not in s and s not in src], *src]})
    lights = {p["next_to_it"]: p["walls_that_would_light"] for p in F.firegap["pairs"] if p["walls_that_would_light"]}
    gaps = spacing(F.src, {b["id"] for b in F.rooms["buildings"] if b["people"]})
    g, t = F.ground["totals"], next(x for x in F.movement["tight_spots"] if x["id"] == "T5")
    roofs = F.goods["upkeep"]["areas"]["new_shingle_m2"]
    say = {
        "S4-gap-choice": ("Why the village is pulled together", f"We make the land 2.75 times bigger, because the game's is too small to live on. Doing the same to the gaps left the old homes 35 to 52 m apart, and no village in a cold valley is built like that. So the forge stays put and everything else moves in towards it. Homes now stand about {gaps[len(gaps) // 2]:.0f} m from their nearest neighbour. Stechelberg, a hamlet in a valley like this, usually leaves 7.", ["RW-REC-067", "RW-HIST-118", "RW-GAME-018"], "design"),
        "S4-t5-water-cut": ("The steep piece every bucket comes up", f"{t['passes_a_day']} passes a day on ground {t['clear_width_m']:.1f} m wide. S6 cuts it to a gentler, wider path, so two people with full buckets can pass.", src, "design"),
        "S4-changes-from-game": ("Everything here that the game doesn't have", f"{len(F.new)} new homes, two grain stores, a cellar, stables, a hay barn, a charcoal store, two privy blocks, wood racks, more garden and a horse ramp. The gaps between the old homes are smaller than our map's, and Alvor's thatch is now shingles.", ["RW-GAME-017", "RW-GAME-021", "RW-REC-041", "RW-REC-067"], "design"),
        "S4-open-rockfall": (old["S4-open-rockfall"]["job"], old["S4-open-rockfall"]["why"], old["S4-open-rockfall"]["sources"], "design"),
        "S4-open-plot-evidence": ("Which walls get clay", f"Closer homes are warmer and burn more easily. We worked out the heat between every pair of buildings. {len(lights)} of them need clay and limewash on a wall or two: {', '.join(lights)}. With that, heat alone lights nothing. Sparks and wind can still carry a fire.", ["RW-REC-050", "RW-HIST-100", DATA + "firegap.json"], "calculated"),
        "S4-roof-material": ("Shingles on the new homes, thatch on the old", f"The village owns a sawmill and grows no straw, so new roofs are split pine. The old homes keep the game's thatch, and you can tell the two ages apart from across the river. The new roofs cover about {roofs:.0f} m².", ["RW-REC-045", "RW-GAME-017", "RW-GAME-020", "RW-HIST-077"], "design"),
        "S4-open-post-infill-walks": ("Gardens and wind", f"S14 finds room for {g['new_garden_m2']:,} m² of new beds, and the village needs {g['needed_m2']:,}. At night cold air slides down the gorge towards the bridge. On warm afternoons it blows back up (RW-REC-056).", ["RW-REC-056", DATA + "ground.json"], "design"),
    }
    names = {"S4-gap-choice": "Why the homes stand closer than our map says", "S4-t5-water-cut": "The narrow piece of the water path", "S4-open-plot-evidence": "Which walls get clay", "S4-roof-material": "New roofs in split pine", "S4-open-post-infill-walks": "Gardens and valley wind"}
    for key, (job, why, sources, basis) in say.items():
        cards.append({"id": key, "name": names.get(key, old[key]["name"]), "job": job, "why": why, "basis": basis, "at_m": t["at_m"] if key == "S4-t5-water-cut" else old[key]["at_m"], "sources": sources})
    d["items"] = cards

    area = lambda n: math.prod(F.plan[n]["size_m"])
    rack = sum(area(n) for n in racks) + area("YD-firewood")
    need = {r["target_id"]: r for r in d["storage_ledger"]}
    logs = F.movement["logs"]["a_year"][F.people["now"]]
    ledger = [
        ("Firewood", f"{F.goods['wood']['fire_stacked_m3']:.0f} m³ stacked a year", f"The wood yard and {len(racks)} home racks, {rack:.0f} m² in all", "YD-firewood"),
        ("Sawlogs", f"{logs} logs a year", f"The log bank, {area('YD-log-bank'):.0f} m²", "YD-log-bank"),
        ("Drying boards", need["ST-boards"]["need"], f"The board shed on the island, {area('ST-boards'):.0f} m²", "ST-boards"),
        ("Hay", need["ST-hay-barn"]["need"], f"The hay barn, {area('ST-hay-barn'):.0f} m²", "ST-hay-barn"),
        ("Wheat", need["ST-granary"]["need"], f"The granary, {area('ST-granary'):.0f} m², and a second store of {area('ST-grain-reserve'):.0f} m²", "ST-granary"),
        ("Cool food and oats", need["ST-cellar"]["need"], f"The cellar, {area('ST-cellar'):.0f} m²", "ST-cellar"),
        ("Charcoal", need["ST-charcoal"]["need"], f"The charcoal store, {area('ST-charcoal'):.0f} m²", "ST-charcoal"),
        ("Horses", "7 stalls", f"The stables, {area('WK-stables'):.0f} m²", "WK-stables"),
        ("Pack animals unloading", need["YD-pack-apron"]["need"], f"The gravel yard by the Trader, {area('YD-pack-apron'):.0f} m²", "YD-pack-apron"),
        ("Horses drinking, people washing", "A way down to the river", "The cobbled ramp", "YD-horse-bank"),
        ("Gardens", f"{g['needed_m2']:,} m² of new beds", f"Two gardens here and four more on S14, {g['new_garden_m2']:,} m²", "YD-gardens"),
        ("Dung", "A heap away from the river", f"The kerbed heap, {area('YD-manure'):.0f} m²", "YD-manure"),
        ("Privies", "Six stalls", "Two blocks of three", "WK-privies"),
    ]
    d["storage_ledger"] = [dict(what=w, need=n, placed=p, target_id=k, flood=F.dry_words(F.plan[k]["footprint_m"])) for w, n, p, k in ledger]
    d["changes_from_game"] = [
        dict(what="Gaps between homes", game="4 to 7 m at the game's own size", s4=f"About {gaps[len(gaps) // 2]:.0f} m, wall to wall", why="Stretched with the land they were 35 to 52 m. Real hamlets don't do that (RW-REC-067)."),
        dict(what="Alvor's roof", game="Thatch right above an open hearth", s4="Wood shingles, with plaster over the hearth", why="It would burn down (RW-REC-041)."),
        dict(what="Homes", game="6 homes and 14 named people", s4=f"{F.homes} homes and {F.stage['people']} people", why="The forest, the food and the work support 24 to 34 people in a normal year. We draw 34 (RW-REC-071)."),
        dict(what="Watering horses", game="Buckets carried to a trough", s4="The same, for the village's own two. Guests' horses walk to the river", why="Seven horses would need 21 buckets a day."),
        dict(what="Food stores", game="One shop counter", s4="Two grain stores and a cool cellar", why="One fire or one damp winter can't take everything."),
        dict(what="Stables, hay, charcoal, dung and privies", game="None shown", s4="One of each, and two privy blocks", why="Horses and people need all of them."),
        dict(what="Bringing logs to the mill", game="Logs lie at the mill, with no way shown for them to arrive", s4="A bank where they roll into the river", why="A green log is too heavy to carry over a 2 m walkway (RW-REC-043)."),
        dict(what="New roofs", game="Thatch on five homes, shingles on the mill", s4="Split pine shingles on the new homes", why="The village has a sawmill and grows no straw (RW-REC-045)."),
    ]
    d["limits"] = ["Heights in the game are 1.33 m apart on our map, so slopes and stone bases are good to about that.", "Clay stops heat. Wind and sparks are left out.", f"S14 places {g['new_garden_m2']:,} m² of new beds where {g['needed_m2']:,} are needed."]
    d["unknowns"] = [
        dict(title="How close should neighbours live?", item="S4-gap-choice", sure="likely", answer=f"About {gaps[len(gaps) // 2]:.0f} m apart. Close enough to feel like one village, and far enough that one burning house doesn't light the next by heat alone.", ask="Thatch, wood and one bucket each. How close would you build to your neighbour?"),
        dict(title="Would you live under this cliff?", item="S4-open-rockfall", sure="likely", answer="They do, and they never cut the pines above them. Small stones come most springs, and a block the size of a barrel about once in a generation (RW-REC-055).", ask="Would you live under this cliff?"),
        dict(title="Should any home stand on the sunny island?", item="S4-ST-boards", sure="likely", answer="No. The walkways go under in a flood, and the island is where drinking water comes from. Only the mill and the board shed stand there.", ask="The island gets all the sun. Would you risk a cottage there?"),
        dict(title="Hay barn next to a home?", item="S4-ST-hay-barn", sure="likely", answer=f"Yes, with clay on both walls. The gardeners feed the cow and the horses stand next door.", ask="Would you sleep beside the hay barn, or walk further to it every winter morning?"),
    ]
    best = d["options"]["B"]
    b = {"name": "The village, pulled together", "verdict": "chosen", "summary": f"{F.homes} homes on one bent street from the south gate to the Inn. The forge stays where the map puts it and the rest moves in.",
         "pros": [f"Homes stand about {gaps[len(gaps) // 2]:.0f} m apart, like a real hamlet", "Every door, path and store can be reached", f"The longest trip for water is {max(F.trip.values())} minutes, a minute shorter than before", f"Every floor stays dry in a flood of {F.mill['storm']['flow_m3s']} m³ a second"],
         "cons": [f"{len(lights)} buildings need clay on a wall", f"The darkest home gets no sun for {max(sun[n]['with_buildings']['days_without_sun'] for n in F.trip if n in sun)} days in midwinter", "Every home but two walks more than five minutes for water"], "buildings": d["buildings"]}
    d["options"] = {"B": b}
    d["asks_for_s5"] = ["What needs a fence, and what doesn't?", "Leave every path at least a metre wide where it meets a fence.", "Keep people able to run with buckets between all the homes.", "Don't spend wood that S9 needs for repairs."]
    save(F, 4, d)
    return d


# ---- S5
def s5(F):
    d, b = F.draft(5), F.bounds
    old = {i["id"]: i for i in d["items"]}
    lines = {r["id"]: r for r in d["boundaries"]}
    spare = b["spare_wood_m3_year"]
    for r in lines.values():
        r["share_spare_pct"] = round(100 * r["timber_m3"] / spare, 1)
    for k, v in {"BR-north-cart": "Whoever at the Inn expects a cart. Shut at dusk", "BR-south-cart": "NH-4, by the gate. Shut at dusk, and from December to February", "GT-east": "Always open. Woodcutters and Gerdur's household pass here", "FN-garden-ne": "NH-3 and the Inn's cook. Whoever passes shuts the gate", "FN-garden-back": "Gerdur's, Faendal's and NH-3. Whoever passes shuts the gate",
                 "FN-stable-corral": "NH-2, whenever horses stand inside", "FN-manure-screen": "NH-2 and NH-3, with barrows"}.items():
        lines[k]["who_opens"] = v
    sees = {r["name"]: r for r in b["south_road_seen_from"]}
    road, deck = sees["South gate, on the road"], sees["South gate, on a deck"]
    helgen = F.helgen["length_m"]
    size = lambda k: f"{lines[k]['net_built_m']:.0f} m of it, {lines[k]['timber_m3']} m³ of wood."
    area = lambda n: math.prod(F.plan[n]["size_m"])
    t5 = next(x for x in F.movement["tight_spots"] if x["id"] == "T5")
    say = {
        "GT-north": ("An open timber frame over the bridge road", "The game has three heavy roofed gates that you can walk round. At our size they'd eat years of wood. A plain frame still says you have arrived."),
        "BR-north-cart": ("One rail that stops a cart", "This is the only gap on the bridge side a loaded cart can use. One pivoting rail closes it. Hinged bars across roads are old (RW-HIST-084). Who minds it is our choice."),
        "BR-south-cart": ("The same rail for the Helgen road", f"The {helgen:,} m cart road comes in here from spring to autumn. The rail closes it at dusk, and all winter."),
        "GT-south": ("An open timber frame where the Helgen road meets the street", f"A lookout deck on top would hardly help: {deck['sees_pct']}% of the south road can be seen from up there and {road['sees_pct']}% from the ground."),
        "GT-east": ("An open timber frame at the edge of the forest", "The third gate people remember. The hillside beside it is open, so a wall here would stop nobody."),
        "FN-garden-ne": ("Keeps the cow out of the cabbages", f"Woven rods, 1.2 m high, like Sweden's rule of 1734 for field fences (RW-HIST-082). {size('FN-garden-ne')}"),
        "FN-garden-back": ("Keeps animals out of the big garden", f"The game already has 79 pieces of woven fence and no yard walls, so we use the same kind. {size('FN-garden-back')}"),
        "FN-cow-paddock": ("A night pen for the cow and the hens", f"The game shows one cow and three chickens and no pen for them. By day the cow grazes the meadow. {size('FN-cow-paddock')}"),
        "FN-stable-corral": ("Holds the horses while the stalls are mucked out", f"Beside the stables and clear of every path. {size('FN-stable-corral')}"),
        "FN-horse-bank": ("A rail on the steep side of the horse ramp", "Shod horses slip on wet stone. The water side stays open so they can drink."),
        "FN-privy-east": ("A woven screen in front of the doors", "You step in from the side, so nobody on the path looks straight in."),
        "FN-privy-south": ("The same screen for the lower block", "It faces the houses. The way in stays clear."),
        "FN-manure-screen": ("Keeps animals off the dung heap", "Barrows come in one side and leave by the other, so two people never have to back out past each other."),
        "FN-t5-cut-rail": ("A handrail for people carrying water", f"{t5['passes_a_day']} passes a day use this steep piece. The rail is low, so the river stays in view."),
        "FN-forge-firebreak": ("A low stone edge round the forge", "Woven rods here would be kindling. Stone marks how far sparks fly, and nobody stacks wood inside it. A water cask and a sand bucket stand on it."),
    }
    names = {"FN-manure-screen": "Dung heap screen", "FN-cow-paddock": "Night pen for the cow and hens", "FN-forge-firebreak": "Forge stone edge", "FN-t5-cut-rail": "Water path rail", "GT-south": "South gate frame"}
    cards = []
    for k, (job, why) in say.items():
        c = {**{x: y for x, y in old[f"S5-{k}"].items() if x != "next"}, "name": names.get(k, old[f"S5-{k}"]["name"]), "job": job, "why": why}
        gate = lines[k]["openings"][0]["at_m"] if k[:2] in ("GT", "BR") else mid(lines[k]["line_m"])
        lines[k] |= {"label": c["name"], "role": job}
        cards.append(F.moved(c, gate))
    fences = round(sum(r["timber_m3"] for r in lines.values() if r["kind"] != "gate"), 1)
    gates = round(sum(r["timber_m3"] for r in lines.values() if r["kind"] == "gate"), 1)
    total = round(fences + gates, 1)
    row = lambda who, river: next(r for r in b["shut"] if r["who"] == who and r["river"] == river)
    whos = {r["who"] for r in b["shut"]}
    climb = next(w for w in ("climb", "climber") if w in whos)
    scr = next(w for w in whos if w.startswith("scramb"))
    lo, hi = row(scr, "open"), row(climb, "open")
    wet = next(r for r in {x["river"] for x in b["shut"]} if r != "open")
    lo2, hi2 = row(scr, wet), row(climb, wet)
    span = lambda a, c, f: f"{f(a)} to {f(c)}"
    log = lambda r: r["timber_m3"]["log_wall"]
    years = lambda m3: round(m3 / spare, 1)
    lit = {p["next_to_it"] for p in F.firegap["pairs"] if p["walls_that_would_light"]}
    old_wood, old_len = sum(r["timber_m3"] for r in b["old_lines"]), sum(r["length_m"] for r in b["old_lines"])
    rest = {
        "S5-option-choice": ("Why there is no wall", f"Our fences, rails and three gate frames take {total} m³ of wood, {100 * total / spare:.0f}% of what the village can spare in a year. A log wall that stops a climber needs {hi['wall_m']} m and {log(hi)} m³. That is every spare log for {years(log(hi)):.1f} years. When the river can be waded it needs {hi2['wall_m']} m and {log(hi2)}. And the river, the cliffs and the trees already do most of the work."),
        "S5-trouble-and-fire": ("What people can see coming, and what burns", f"From the south gate you see {road['sees_pct']}% of the south road, out to {road['farthest_m']} m. Outside the Inn it's {sees['Sleeping Giant Inn, outside']['sees_pct']}%, out to {sees['Sleeping Giant Inn, outside']['farthest_m']} m. Fire is the likelier trouble. {len(lit)} buildings wear clay on the walls that face a neighbour, the forge has shingles and a stone edge, and the grain is split between two stores."),
        "S5-changes-from-game": ("Everything here that the game doesn't have", f"Three plain frames replace the long roofed gates. We add two cart rails, fences round the gardens and animals, screens at the privies and the dung heap, two hand rails and the stone edge at the forge: {total} m³ of wood in all."),
        "S5-open-winter-ice": ("The river slows people down. It isn't a wall", "At normal water it's a little over knee deep and quick. In a dry spell a grown person can wade it. In spring nobody tries. It never freezes over, so nobody walks across on ice."),
        "S5-open-village-edges": ("Low woven fences, a meadow by day and clay on the walls", f"Fences keep animals out of food. They stop no one else. The cow grazes the open meadow, and {len(lit)} buildings have clay where a neighbour's fire could reach them."),
        "S5-open-dragon-and-war": (old["S5-open-dragon-and-war"]["job"], "Alvor and Gerdur both say Riverwood is defenceless, and no timber wall stops a dragon. The war shows as one cold campfire outside the south gate."),
        "S5-open-rockfall": (old["S5-open-rockfall"]["job"], old["S5-open-rockfall"]["why"]),
        "S5-open-trees-snow-climb": (old["S5-open-trees-snow-climb"]["job"], "Pines, boulders and loose rock close the steep sides better than any fence. In winter 25 cm of snow makes them slower still (RW-REC-054)."),
    }
    src = {"S5-option-choice": ["RW-GAME-016", "RW-LORE-007", DATA + "bounds.json"], "S5-open-winter-ice": ["RW-REC-054", "RW-REC-064", "RW-HIST-109"], "S5-changes-from-game": ["RW-GAME-016", "RW-GAME-024", "RW-LORE-007"]}
    for k, (job, why) in rest.items():
        cards.append({**{x: y for x, y in old[k].items() if x != "next"}, "job": job, "why": why, "sources": src.get(k, old[k]["sources"])})
        if k == "S5-option-choice":
            cards[-1]["name"] = "No wall, plain gates, low fences"
        if k == "S5-open-village-edges":
            cards[-1]["name"] = "Fences, meadow and clay walls"
    for c in cards:
        if "?" in c.get("question", ""):
            c["question"] = c["question"].split("?")[0] + "?"
    d["items"] = cards
    g = d["gate_comparison"]
    walk = g["walkways"]["total_m3"]
    g["frames"] |= {"name": "Plain timber frames, chosen", "total_m3": gates, "option_a_total_m3": total, "spare_pct": round(100 * gates / spare), "deck": "None", "pros": "Cheap, and honest: it never pretends to be a defence.", "cons": "Lighter than the game's heavy roofed gates."}
    g["walkways"] |= {"name": "Short roofed walkways, turned down", "option_a_total_m3": round(walk + fences, 1), "spare_pct": round(100 * walk / spare), "deck": f"A lookout, which sees {deck['sees_pct'] - road['sees_pct']}% more of the south road", "pros": "Closer to the game's outline.", "cons": f"{walk - gates:.0f} m³ more wood, and you can still walk round them."}
    o = d["options"]
    o["A"] = {"name": "Plain frames and low fences", "verdict": "recommended", "summary": f"Three open gate frames, two cart rails, fences for gardens and animals, screens, hand rails and a stone edge at the forge. {total} m³ of wood.",
              "metrics": {"length_m": round(sum(r["length_m"] for r in lines.values()), 1), "timber_m3": total, "fences_bar_m3": fences, "gates_m3": gates, "years_spare_wood": years(total), "closes_valley": "No. It stops carts and animals"},
              "pros": [f"{100 * total / spare:.0f}% of one year's spare wood", "Clear of every path, door and garden", "The street keeps its view of the river side"], "cons": ["It stops nobody on foot", "The gates are lighter than the game's"]}
    shut = b["walk_if_all_shut_m"]
    now = b["walk_today_m"]
    o["B"] = {"name": "The game's three gate walls, at our size", "verdict": "comparison", "summary": f"The game's three roofed walls, {old_len:.0f} m in all. You can still walk round every one.",
              "metrics": {"length_m": round(old_len, 1), "timber_m3": round(old_wood), "years_spare_wood": years(old_wood), "closes_valley": f"No. Walking round adds {shut['south'] - now['south']} m in the south and {shut['north'] - now['north']} m in the north"},
              "pros": ["The same outline as the game"], "cons": [f"{old_wood:.0f} m³ of wood, {years(old_wood):.1f} years of all the village can spare", "They cross homes and wood racks on S4"]}
    o["C"] = {"name": "A wall that really closes the valley", "verdict": "comparison", "summary": f"It fills every gap between the cliffs, the rocks and the river: {span(lo, hi, lambda r: r['wall_m'])} m when the river is high, {span(lo2, hi2, lambda r: r['wall_m'])} m when it can be waded.",
              "metrics": {"length_m": f"{span(lo, hi, lambda r: r['wall_m'])} m at high water, {span(lo2, hi2, lambda r: r['wall_m'])} m when waded", "timber_m3": f"{span(lo, hi, log)} m³ of logs, or {span(lo2, hi2, log)} when waded", "years_spare_wood": f"{years(log(lo))} to {years(log(hi2))}", "closes_valley": "Yes, until someone brings a ladder or a dragon"},
              "pros": ["The only one that stops a person on foot"], "cons": ["Somebody has to stand on it, and everyone here already has a job", "It rots, and has to be built again within a generation"]}
    g710 = area("YD-gardens") + area("YD-gardens-back")
    d["protections"] = [
        dict(asset="Kitchen gardens", threat="The cow, horses and dogs", measure="Woven fences 1.2 m high, with gates", item_id="S5-FN-garden-ne", left_open="Deer can still jump in"),
        dict(asset="One cow and three hens", threat="Wandering off, wolves at night", measure="A night pen", item_id="S5-FN-cow-paddock", left_open="They graze in the open by day"),
        dict(asset="Seven horses", threat="Bolting, or slipping at the water", measure="A holding pen and a rail on the ramp", item_id="S5-FN-stable-corral", left_open="Icy cobbles. In hard frost they use the trough"),
        dict(asset="Thatch and hay", threat="Sparks and a neighbour's fire", measure=f"A stone edge at the forge and clay on {len(lit)} buildings", item_id="S5-FN-forge-firebreak", left_open="A strong wind can still carry sparks"),
        dict(asset="Grain and cool food", threat="Rats, skeevers, damp and one bad fire", measure="Stone piers, two grain stores and a cellar", item_id="S5-trouble-and-fire", left_open="Locks, and who holds the key"),
        dict(asset="The bucket spot", threat="Dung, waste and floating logs", measure="Every drain is on the other arm. The dung heap has a kerb", item_id="S5-FN-manure-screen", left_open="What comes down in a flood"),
        dict(asset="The bridge", threat="Carts too heavy for it", measure="The north rail", item_id="S5-BR-north-cart", left_open="People on foot, day and night"),
        dict(asset="Firewood", threat="Sparks, damp and light fingers", measure=f"A rack at each of the {F.homes} homes and a shared yard", item_id="S5-trouble-and-fire", left_open="The wind blows down the valley at night and up it on warm afternoons"),
    ]
    note = {"South gate, on the road": "What a person in the gateway sees.", "South gate, on a deck": "A deck adds very little.", "Sleeping Giant Inn, outside": "The best view from ordinary ground.", "North gate, on the road": "Over the lower ground.", "North gate, on a deck": "A little more, for a lot of wood."}
    keep = [r for r in d["watch_and_fire"]["watch_posts"] if r["where"] not in sees]
    d["watch_and_fire"]["watch_posts"] = [dict(where=k, sees_pct=v["sees_pct"], farthest_m=v["farthest_m"], note=note.get(k, "")) for k, v in sees.items()] + keep
    d["watch_and_fire"]["fire_measures"] = ["Shingles on Alvor's, the sawmill and every new home. The five old homes keep the game's thatch.", f"Clay and limewash on {len(lit)} buildings, on the walls that face a neighbour.", "A stone edge, a water cask and a sand bucket at the forge.", "Hay and charcoal stand far from the hearth, and the grain is split between two stores.", "Every path to the river is free for people running with buckets."]
    d["changes_from_game"] = [
        dict(what="Three gates", game="Long roofed walls with no doors", s5=f"Plain open frames, {gates} m³", why="You can walk round the game's gates too. Ours save the wood."),
        dict(what="South gate", game="Beside the logs at the mill", s5="Where the Helgen road meets the street", why="It clears the log yard, and arriving people see the street."),
        dict(what="Carts", game="Nothing stops them", s5="A pivoting rail at each end of the village", why="Both cart roads have one narrow place."),
        dict(what="Gardens and animals", game="79 scattered pieces of fence, loose animals", s5="Whole fences round the gardens, a night pen and a horse pen", why="Food is scarce and horses get into it."),
        dict(what="Screens, rails and the forge's stone edge", game="None", s5="Added", why="Privacy, wet stone and sparks."),
        dict(what="A wall", game="None", s5="Still none", why=f"One that works costs about {years(log(hi)):.1f} years of spare wood, and guards."),
    ]
    d["limits"] = ["Wall lengths read about 5% short, because heights are 1.33 m apart on our map.", f"Spare wood is {spare} m³ a year before repairs.", "Trees, snow and people cutting through a fence aren't counted."]
    d["unknowns"] = [
        dict(title="Would you build a wall?", item="S5-option-choice", sure="likely", answer=f"They don't. A real one costs {log(hi)} m³ of wood, everything they can spare for over three years, and needs people to stand on it.", ask="A dragon is loose and Riverwood has no wall. Would you spend three years of wood on one?"),
        dict(title="Can't people just wade the river?", item="S5-open-winter-ice", sure="likely", answer="In a dry spell, yes. In spring, no. It stops carts all year.", ask="No wall, and a river you can sometimes wade. Brave or foolish?"),
        dict(title="Where does the cow graze?", item="S5-FN-cow-paddock", sure="likely", answer="On the meadow by day and in a pen at night.", ask="One cow and wolves in the hills. Would you leave her out?"),
        dict(title="How do you show a war with nobody in the picture?", item="S5-open-dragon-and-war", sure="likely", answer="One cold campfire outside the south gate.", ask="Would one cold campfire be enough to make you nervous?"),
        dict(title="How thick should the trees stand?", item="S5-open-trees-snow-climb", sure="likely", answer="Thick on the steep sides, so you can see at once why there's no wall there.", ask="Would you clear the trees to see who's coming, or keep them to hide in?"),
    ]
    d["ready_for_unreal"] = [f"{len(lines)} lines are drawn, {total} m³ of wood in all.", "Every opening matches a path on S3.", "Nothing crosses a building, a garden or a kept-clear strip."]
    d["boundaries"] = list(lines.values())
    save(F, 5, d)
    return d


# ---- S6
def s6(F):
    d, g = F.draft(6), F.grading
    old = {i["id"]: i for i in d["items"]}
    levels = {r["id"]: r for r in g["levels"]}
    skip = ("corners_m", "rain_at_m", "game_step_m")
    d["levels"] = [{k: v for k, v in r.items() if k not in skip} for r in g["levels"]]
    why = {
        "Sleeping Giant Inn": "The biggest floor in the village on sloping ground, so it needs a deep base.", "Riverwood Trader": "A low step, because everything sold here is carried in and out.", "Alvor's house and forge": "The bank drops away behind the forge, so the river side stands high.", "Gerdur's house": "The bench is almost level here.",
        "Sven's house": "Easy ground beside the street.", "Faendal's house": "Close under the slope, with a ditch behind it.", "NH-1": "A small shelf cut into the slope and stone under the low side.", "NH-2": "The old way for storm water ran right through here. The channels take it away, and that makes this plot possible.",
        "NH-3": "The steepest plot of the four. It has the sun.", "NH-4": "Gentle ground by the gate, where water from the slope needs somewhere to go.",
    }
    cards = []
    for n, reason in why.items():
        r = levels[n]
        key = "S6-" + re.sub(r"[^\w-]+", "-", n.replace("'", ""))
        c = {"id": key, "name": n, "shows": n, "group": "stone_base", "at_m": mid(F.plan[n]["footprint_m"]), "job": f"A level floor on {r['base_least_m']:.2f} to {r['base_most_m']:.2f} m of stone, with {count(r['steps'], 'step')} at the door"}
        c["why"] = f"{reason} {r['stone_m3']:.0f} m³ of stone and {r.get('cut_m3', 0):.0f} m³ of digging."
        if (a := r.get("rain_before_channel_m2")) and a > 2 * r["rain_past_m2"] + 500:
            c["why"] += f" Before the channels, water from {a / 1e4:.1f} ha of hillside ran past it."
        cards.append(c | {"basis": "design", "sources": ["RW-REC-044"]})
    up = [r for r in g["levels"] if r["kind"] == "raised"]
    cel, t5, ramp, roll, pads, tot = levels["ST-cellar"], g["path_t5"], g["horse_ramp"], g["log_roll"], g["pads"], g["totals"]
    ch = {c["name"]: c for c in g["rain"]["drains"]}
    dirty = {c["id"]: c for c in g["rain"]["dirty_water"]}
    one = lambda n: f"{n} ({ch[n]['length_m']} m long, {ch[n]['wide_m']} m wide, {ch[n]['dig_m3']} m³)"
    slack = [n for n, c in ch.items() if c["full_litres_s"] < c["litres_s_at_50_mm_h"]]
    near = [h for h in g["rain"]["hollows"] if h["holds_m3"] > 5 and h["nearest_m"] < 30]
    relief = sum(h.get("outlet", {}).get("dig_m3", 0) for h in near)
    river, undo, face = g["river"], {u["name"]: u for u in g["undone"]}, g["street_surface"]
    w = F.mill["weirs"]
    say = {
        "S6-raised-stores": (f"{len(up)} buildings that stand off the ground", f"The granary and the second grain store stand on stone piers, so mice can't get in and air can. The hay barn, boards, charcoal and privies stand on low posts. The mill's river corner sits on a stone pier {levels['Sawmill']['base_most_m']} m tall, as in the game.", ["RW-GAME-017", "RW-REC-044"], mid(F.plan["ST-granary"]["footprint_m"]), "Buildings on piers and posts"),
        "S6-ST-cellar": ("The one floor below ground", f"The floor lies at {cel['floor_m']} m, {count(cel['steps'], 'step')} down, with earth against the back wall and a drain running out downhill. Nothing else is dug in, because cellars under homes here would fill with water.", ["RW-REC-044"], mid(F.plan["ST-cellar"]["footprint_m"]), "The cellar"),
        "S6-graded-pads": ("Two yards made nearly level", f"The stables get an even {pads['WK-stables']['slope_pct']:.0f}% slope ({pads['WK-stables']['cut_m3']} m³ dug) and the pack yard {pads['YD-pack-apron']['slope_pct']:.0f}% ({pads['YD-pack-apron']['cut_m3']} m³). Water runs off, and loads stay on. Every other yard keeps the ground it has.", ["RW-HIST-046", "RW-REC-044"], mid(F.plan["YD-pack-apron"]["footprint_m"]), "Two level yards"),
        "S6-path-t5": ("An easier climb for people carrying water", f"The steepest piece of the bucket path climbs {t5['climb_before_pct']:.0f}%. Cutting {t5['cut_m3']} m³ over {t5['length_m']:.0f} m brings it down to {t5['climb_after_pct']:.0f}%, on a path {t5['tread_m']} m wide.", ["RW-REC-042"], next(x for x in F.movement["tight_spots"] if x["id"] == "T5")["at_m"], "The bucket path, cut easier"),
        "S6-horse-ramp": ("A cobbled way down to the river for horses", f"{ramp['wide_m']} m wide and {ramp['length_m']:.0f} m long, falling one metre in six. That follows advice for livestock ramps in general, not for horses on wet cobbles, so the trough still matters (RW-HIST-056).", ["RW-HIST-056", "RW-REC-042"], ramp["foot_m"], "The horse ramp"),
        "S6-log-roll": ("Where logs go into the river", f"{roll['rock_free_width_m']:.0f} m of bank without rocks, {roll['from_yard_m']} m from the log yard. A log 4 or 5 m long can roll in sideways without catching.", ["RW-HIST-079", "RW-REC-043"], roll["at_m"], "The log bank"),
        "S6-north-channel": ("Stone-lined channels that keep the hill out of the village", f"The game has none, but the slope above drains {ch['Stables channel']['serves_m2'] / 1e4:.0f} ha towards the Inn. {one('North channel')} and {one('East branch')} run into the {one('Stables channel')}. They carry 25 mm of rain in an hour. Planks take the road over them.", ["RW-HIST-015", "RW-HIST-055"], ch["North channel"]["ends_at_m"], "North, stables and east channels"),
        "S6-west-channel": ("The same on the mill side", f"{one('West channel')} and {one('West branch')}. They keep {ch['West channel']['serves_m2'] / 1e4:.1f} ha of hillside water off Sven's yard and away from the log yard.", ["RW-HIST-015", "RW-HIST-055"], ch["West channel"]["ends_at_m"], "West channels"),
        "S6-dirty-water": ("Where dirty water ends up", f"Rain off the dung heap, the stables and the upper privies reaches the river {dirty['WK-stables']['outfall_m']['horse ramp foot']:.0f} m from the foot of the horse ramp, on the washing side. The lower privies drain {dirty['WK-privies-south']['nearest_m']['upstream water spot']:.0f} m from the upstream bank where people draw water in a flood. A small ditch turns clean rain away from the pits, and in a flood people draw above that point. The usual bucket spot is on the other arm.", ["RW-GAME-022", "RW-HIST-020"], old["S6-dirty-water"]["at_m"], "Dirty water"),
        "S6-street-and-undo": ("The street we keep and the trial roads we take out", f"The game lays its street as separate pieces over a dip, up to {face['most_m']} m deep. We count that street as ground that was always there. The trial cart roads through the village go back to how they were: {sum(u['cut_m3'] for u in undo.values()):.0f} m³ of cutting and {sum(u['fill_m3'] for u in undo.values()):.0f} m³ of fill that nobody has to dig.", ["RW-GAME-015", "RW-REC-033", "RW-REC-034", "RW-REC-061"], old["S6-street-and-undo"]["at_m"], "Street and old trial roads"),
        "S6-hollows-and-outlets": (f"{len(near)} hollows where water would stand", f"They lie within 30 m of a building. Small outlet trenches would drain them, {relief} m³ of digging in all. A family digs one when its own yard gets muddy.", ["RW-HIST-055"], near[0]["at_m"], "Puddles near buildings"),
        "S6-weirs": ("Two low weirs in the river", f"Timber boxes filled with river stone. One crosses the mill arm for {w[0]['long_m']:.0f} m and the other the far arm for {w[1]['long_m']:.0f} m. They hold the water {F.mill['raise_m']} m higher, which gives the wheel its fall. We fitted the wheel to the river. The river didn't change for the wheel.", ["RW-REC-073", "RW-REC-064"], [round(sum(p[k] for p in w[0]["line_m"]) / 2, 1) for k in (0, 1)], "The weirs"),
        "S6-open-ground-and-climate": ("All the digging, added up", f"{tot['cut_m3']:.0f} m³ for buildings, yards and paths, {tot['person_days']} days for one person. {tot['channels_m3']} m³ for the channels, {tot['channels_person_days']} days. {tot['stone_m3']:.0f} m³ of stone for the bases, from the river and the foot of the slope. We take the soil as half a metre to a metre of dark earth over river gravel, thinner on the slopes.", ["RW-HIST-015", "RW-HIST-020"], old["S6-open-ground-and-climate"]["at_m"], "The digging, added up"),
    }
    for k, (job, text, sources, at, name) in say.items():
        cards.append({"id": k, "name": name, "group": "open" if k == "S6-open-ground-and-climate" else "civil", "at_m": list(at), "job": job, "why": text, "basis": "design", "sources": sources})
    d["items"] = cards
    d["note"] = "Design trials on the game's surveyed ground. Rain is a trial storm of 25 mm in an hour, with 50 mm as a harder test. The channels and the weirs are ours. Skyrim shows neither."
    base = [levels[n] for n in why]
    tall = max(base, key=lambda r: r["base_most_m"])
    d["asks_of_S7"] = [
        dict(id="ask-plinths", title="Stone bases and steps", detail=f"Model level floors on 0.20 to {tall['base_most_m']} m of mossy fieldstone, with the steps given here. {tall['id']} stands tallest."),
        dict(id="ask-granary-cellar", title="Granary and cellar", detail=f"Clear air under the granary on piers up to {levels['ST-granary']['base_most_m']} m. The cellar is half sunk, with earth on top and {count(cel['steps'], 'step')} down."),
        dict(id="ask-crossings", title="Planks over the channels", detail="A simple plank bridge wherever a channel meets a path."),
        dict(id="ask-log-roll", title="The log bank", detail=f"{roll['rock_free_width_m']:.0f} m of clear bank, no fence and no rocks."),
        dict(id="ask-south-privy-ditch", title="The ditch behind the lower privies", detail="A small stone-lined horseshoe that turns clean rain away on both sides."),
    ]
    save(F, 6, d)
    return d


# ---- S7
ENDS = (36, 49)  # Roof ends the owned kits have
LOOK = {
    "Sleeping Giant Inn": ("the sign you steer by", "Crossed horns on the gable, a painted mug on an iron hook, a lantern on the porch"), "Riverwood Trader": ("two doors on the street", "Two stacked doors to the street, a painted scale for a sign, a low loading step"),
    "Alvor's house and forge": ("smoke and glow", "Dark shingles instead of thatch, plaster over the hearth, a low stone edge for sparks"), "Gerdur's house": ("wide and quiet", "Crossed horns, moss on the north side, a garden at the back"),
    "Sven's house": ("the pattern for the new homes", "Weathered planks, herbs beside the path, a low woven fence"), "Faendal's house": ("the smallest home", "A chopping block, a bow by the door, trees right behind"), "Sawmill": ("open frame and turning wheel", "Open timber on stone piers, split shingles, the wheel in the mill arm"),
}
NEW = {
    "NH-1": ("the sawyer's home", "Dark upright planks, corner posts showing", "Set back 3 m under the roof, facing the lane", "Two shuttered bays and a slit in the loft", "Sawhorse, hewing block, short boards stacked with sticks between"),
    "NH-2": ("the inn helpers' home", "Three log courses below, upright planks above", "To one side, facing the street", "Shutters in pairs, a hook for drying", "Washing line, tubs, dried herbs, a saddle on a peg"),
    "NH-3": ("the gardeners' home", "Weathered planks, moss on the north eave", "At the corner, towards the garden", "One low kitchen shutter", "Herb rack, seed crates, a salting crock"),
    "NH-4": ("the woodcutters' home", "Dark logs low down, planks in the gable", "A wide shallow step by the gate", "Two shutters towards the low sun", "Cant hooks, a sharpening stone, a charcoal rake"),
}


def s7(F):
    d = F.draft(7)
    old = {i.get("shows") or i["id"]: i for i in d["items"]}
    levels = {r["id"]: r for r in F.grading["levels"]}
    seen = F.street["buildings"]
    steps = max(len(v) for v in seen.values())
    third = {n: sum(s["all_share"] >= 1 / 3 for s in v) for n, v in seen.items()}
    past = {e["id"]: e for e in d["elevations"]}
    d["elevations"] = [past[n] | {"plinth_m": levels[n]["base_most_m"], "steps": levels[n]["steps"], "seen_steps": third.get(n), "seen_known_steps": sum(s["known_share"] >= 1 / 3 for s in seen[n]) if n in seen else None} for n in (*LOOK, *NEW)]
    for e in d["elevations"]:
        e["details"] = LOOK[e["id"]][1] if e["id"] in LOOK else NEW[e["id"]][4]
    ends = {e["id"]: e for e in d["elevations"]}
    dims = lambda n: f"{ends[n]['long_m']:g} × {ends[n]['deep_m']:g} m, {ends[n]['ridge_m']:g} m from floor to ridge, with a {ends[n]['roof_deg']:g}° roof in {ends[n]['roof_mat']}"
    cards = []
    for n, (tag, look) in LOOK.items():
        c = {k: v for k, v in old[n].items() if k in ("id", "shows", "group", "sources", "basis")}
        c |= {"name": f"{n}, {tag}", "at_m": mid(F.plan[n]["footprint_m"]), "job": dims(n) + ".", "why": f"{look}. " + (f"You can see at least a third of it from {third[n]} of {steps} steps along the street." if n in third else "It stands off the street, among the trees.")}
        c["sources"] = ["RW-REC-073" if s == "RW-REC-059" else s for s in c["sources"]]
        if c["basis"] == "calculated" and n == "Alvor's house and forge":
            c["basis"] = "design"
        cards.append(c)
    d["variation_matrix"] = []
    for n, (tag, wall, porch, shutters, props) in NEW.items():
        gap = F.plan[n]["keeps_clear"]
        d["variation_matrix"].append(dict(id=n, household=f"{WORK[n][1]} (5 people)", wall_finish=wall, porch=porch, windows=shutters, trade_props=props, skirt_check=gap))
        cards.append({"id": f"S7-{n}", "name": f"{n}, {tag}", "shows": n, "group": "new_home", "at_m": mid(F.plan[n]["footprint_m"]), "job": dims(n) + ".", "why": f"The same six-bay body as Sven's, so it belongs, and its own trade at the door. {wall}. {props}. " + (f"Seen from {third[n]} of {steps} steps along the street." if n in third else ""), "basis": "design", "sources": ["RW-REC-044", "RW-REC-045"]})
        cards[-1]["why"] = cards[-1]["why"].strip()
    k, per = len(F.new), 0.05
    main, full, eave = 965 / 6 * k, 1065 / 6 * k, 1273 / 6 * k
    word = f"{k} new homes"
    d["overhang_wood"] = [
        dict(scope=f"{word}, no eaves", area_m2=round(main), logs_m3=round(main * per, 1), note="A steep main roof with a lower one along the side, like the Trader's"),
        dict(scope=f"{word}, one roof over everything", area_m2=round(full), logs_m3=round(full * per, 1), note="The figure the wood budget uses"),
        dict(scope=f"{word}, with half a metre of eaves", area_m2=round(eave), logs_m3=round(eave * per, 1), note=f"Eaves add {(eave - full) * per:.1f} m³"),
        dict(scope="Alvor's house and forge", area_m2=232, logs_m3=11.6, note="Shingles instead of thatch, for safety"),
        dict(scope="Alvor's, with half a metre of eaves", area_m2=270, logs_m3=13.5, note="More drip edge over the forge"),
        dict(scope="Three gate caps", area_m2=0, logs_m3=0.0, note="Already counted on S5"),
    ]
    tall = max(r["base_most_m"] for r in F.grading["levels"] if r["kind"] == "stone base")
    say = {
        "S7-granary-and-cellar": ("Granary and cellar", "One store up in the air, one in the earth", "Grain wants dry air and no mice, so it stands on stone piers. Butter and roots want cool and damp, so they lie under turf. You can tell which is which from across the street."),
        "S7-work-stores": ("Stables, hay barn, board rack, charcoal and privies", "Work buildings, all in the same dark timber and shingles as the mill", "Open racks show boards drying. Slatted walls show hay breathing. Nobody has to explain them."),
        "S7-gates-and-fences": ("Gates, fences and the trough", "Three plain frames, low woven fences and a wooden trough", "The village kit we own has a gate with solid doors and no woven fence, so these get made. Doors would promise a defence that isn't there."),
        "S7-kit-inventory": ("Parts we already own", "382 parts in five packs, measured without opening Unreal", old["S7-kit-inventory"]["why"].split("(")[0].split(" — ")[0] if False else "Wall bays are 2 m wide and doors 0.90 × 1.87 m. Roof ends come at about 36° and 49° only. The one roof tile is clay, so it can't stand in for split pine."),
        "S7-blender-list": ("Parts that have to be made", "Eight pieces, listed here and not modelled yet", "Whole bays only, nothing stretched, nothing faked with paint. These eight pieces are what makes it Riverwood and not any northern village."),
        "S7-roof-overhang-wood": ("Wood for the roofs", f"{full * per:.0f} m³ of logs for {k} new roofs, {eave * per:.0f} with eaves", "Eaves throw rain clear of the walls. The wood for them is small beside a year's firewood."),
        "S7-street-views-r8": ("What you see from the street", f"The sawmill shows from {third.get('Sawmill', 0)} of {steps} steps", f"This is how a stranger knows where they are: the mill on one side, the mountain on the other and the Inn at the end. The new homes hide {F.street['seen_share_known_only'] - F.street['seen_share']:.0%} of it. Trees, fences and smoke aren't counted."),
        "S7-wide-gaps-r7": ("Between the houses", "Working ground instead of empty lawn", f"Homes now stand about as close as in a real hamlet, so there's no empty ground to fill. A strip 1.5 to 3 m wide round every house holds firewood, barrels, herbs and a chopping block. Doors and roof drips stay clear."),
        "S7-beauty-with-reason": ("Made with care", "Carved horns, painted signs, lanterns and flowers", "People who own little still make things lovely with what they have. A rowan by a split-log bench costs an afternoon."),
        "S7-open-mesh-shapes-r6": ("What drawings can't show", "Wood grain, sagging ridges and moss", "The parts' sizes are measured, not their looks. Sven's house and the wheel get checked first, before any other home is dressed."),
    }
    for key, (name, job, why) in say.items():
        c = {x: y for x, y in old[key].items() if x in ("id", "group", "at_m", "basis", "sources")}
        cards.append(c | {"name": name, "job": job, "why": why})
        cards[-1]["sources"] = [s for s in c["sources"] if s != "RW-REC-059"]
        if key == "S7-wide-gaps-r7":
            cards[-1]["sources"] = ["RW-GAME-018", "RW-REC-067"]
    d["items"] = cards
    d["note"] = "Part sizes are measured from the kits without opening Unreal. Street views leave out trees, fences, rocks and smoke."
    for p in d["blender_list"]:
        p["used_for"] = p["used_for"].replace("6 new homes", f"{k} new homes").replace("12 stone-base buildings", f"{len(why_bases(F))} buildings")
        p["piece"] = re.sub(r"\(0\.20–[\d.]+ m\)", f"(0.20–{tall} m)", p["piece"])
    rules = {"R1": f"Old homes keep thatch. Alvor's, the sawmill and the {k} new homes wear shingles", "R3": "Homes on the street turn their long side to it. Homes set back turn to their yard", "R4": f"Stone bases take up the slope, 0.20 to {tall} m. No floating floors, no buried doors", "R7": "A working strip of 1.5 to 3 m round every wall, with doors kept free",
             "R8": f"Keep the sawmill in view from the street: {third.get('Sawmill', 0)} of {steps} steps"}
    for r in d["rules_status"]:
        r["rule"] = rules.get(r["id"], r["rule"])
    titles = {"S4": f"Plots and buildings, {len(F.plan)} shapes", "S5": "Boundaries and plain gates", "S6": f"Shaping the ground, {F.grading['totals']['person_days'] + F.grading['totals']['channels_person_days']} days of digging", "S7": "Buildings, parts and street"}
    for r in d["ready_for_unreal"]:
        r["title"] = titles.get(r["sheet"], r["title"])
        r |= {"status": "Drawn and checked. Models wait for the user's go", "ready": True}
    save(F, 7, d)
    return d


def why_bases(F):
    return [r for r in F.grading["levels"] if r["kind"] == "stone base"]


def pins(F, n):
    """S1 and S2 put known places where they stand now."""
    d = F.draft(n)
    file = F.src / f"draft/S{n}.yaml"
    s = file.read_text(encoding="utf-8")
    for i in d["items"]:
        ref = F.marks.get(i.get("game_ref"))
        if ref and i.get("at_m") and np.ndim(i["at_m"]) == 1 and math.dist(i["at_m"], ref["at_m"]) > 1:
            block = re.search(rf"- id: {re.escape(i['id'])}\n(?:(?!\s*- id: ).*\n)*", s)
            s = s.replace(block[0], re.sub(r"at_m: \[[^\]]*\]", f"at_m: {[round(float(v), 2) for v in ref['at_m'][:2]]}", block[0]), 1)
    file.write_text(s, encoding="utf-8", newline="\n")


# ---- S1
def s1(F):
    pins(F, 1)
    sun, low, up = F.facts["winter_sun"]["45 north"], F.facts["flood"]["lowest_ground_under_m"], F.facts["flood"]["at_level"]
    dark, high = sun["days_a_year_without_sun"], sun["midwinter"]["at"]
    ours = F.mill["storm"]
    say = {
        "3D winter solstice sun hours": f"The mountain stands in the way of the low winter sun. At 45 degrees north the mill island still gets {high['Sawmill']} hours at midwinter, and the bridge {high['Stone bridge']}. The back of the bench gets none for weeks: {dark['Riverwood Trader']} days at the Trader, {dark[SVEN]} at Sven's, {dark[FAENDAL]} at Faendal's and {dark[GERDUR]} at Gerdur's. Nobody knows Skyrim's real latitude. Trees and clouds are left out.",
        "Open-channel flood levels and storm peaks": f"The lowest ground is under the Sawmill, {low['Sawmill']} m above the river, and under Alvor's, {low[ALVOR]} m. A rise of 1 m touches no building. At 2 m the water reaches both of them. At 4 m it reaches the Inn, the Trader and Sven's. Our worst storm, {ours['flow_m3s']} m³ a second, rises {ours['above_m']} m above the weirs and {ours['below_m']} m below them.",
        "Floods, log jams and low workshops": f"In our worst storm every floor stays dry, and the lowest one, at {ours['lowest_floor']}, has {ours['floor_above_water_m']} m to spare. The ground round the forge and the mill gets wet in a bad year. That's the price of working beside the water. The low paths to the water go under from +1 m, so people use a higher spot until it drops.",
    }
    file = F.src / "draft/S1.yaml"
    s = file.read_text(encoding="utf-8")
    for name, why in say.items():
        s, n = re.subn(rf"(    name: {re.escape(name)}\n    job: .*\n    why: ).*", lambda m: m[1] + json.dumps(why, ensure_ascii=False), s)
        if n != 1:
            raise ValueError(f"S1 has {n} cards called {name}")
    file.write_text(s, encoding="utf-8", newline="\n")


# ---- S2
def s2(F):
    pins(F, 2)
    d, t = F.draft(2), F.stage
    y, m, wood, money = t["year"], t["months"], t["year"]["wood_m3"], t["year"]["money_d"]
    work = {k: sum(v) for k, v in m["work_days"].items()}
    sold = F.growth["settled"]["saw_shifts"] - sum(m["saw_shifts"])
    shifts, loads, away = sum(m["saw_shifts"]), round(sum(m["pack_loads"])), sum(m["days_paid_outside"])
    spare, up = wood["forest_can_give"] - wood["total"], F.goods["upkeep"]["additional_wood_m3"]
    brought = sum(y["brought_in_kg"].values()) / 1000
    peak, room = t["stores_at_peak"], t["room_m2"]
    sun, trip = F.infill["sun"], F.trip
    dark = lambda n: f", {sun[n]['with_buildings']['days_without_sun']} days a year without direct sun" if n in sun else ""
    place = lambda n: f"{F.dry_words(F.plan[n]['footprint_m']).capitalize()}{dark(n)}."
    logs, years, area = wood["sawlogs"], F.growth["years"], F.stage["room_m2"]
    water = F.movement["water"]["trips_a_day"][F.people["now"]]
    mill = F.mill
    say = {
        "S2-home-inn": f"The Inn has ten guest beds, and few travellers come (RW-LORE-011). About 3 guests a night in season and 1 in winter pay {money['inn']:,}d a year, and their horses {money['stable']}d. {place('Sleeping Giant Inn')}",
        "S2-home-trader": f"Everything the village can't grow comes through here, so the grain and cool food are kept nearby. {place('Riverwood Trader')}",
        "S2-home-alvor": f"Alvor mends axes, saw blades and horseshoes. Repairs for outsiders bring in {money['repair']}d a year. The hearth burns under the building's own roof, so thatch changes to shingles. {place(chr(65) + 'lvor' + chr(39) + 's house and forge')}",
        "S2-home-gerdur": f"She owns the mill and lives behind the others, on the upper side. {place('Gerdur' + chr(39) + 's house')}",
        "S2-home-sven": f"A mill worker's home, with songs at the Inn in the evening. {place('Sven' + chr(39) + 's house')}",
        "S2-home-faendal": f"One person, a bow and a job at the mill. {place('Faendal' + chr(39) + 's house')}",
        "S2-new-woodland": f"The village burns and builds with {wood['total']:.0f} m³ of wood a year. One household fells it in winter, hauls it and tends the charcoal. S4 gives them the home by the south gate.",
        "S2-new-millyard": f"They run the saw for {shifts:.0f} half days in spring for the village, and about {sold:.0f} more by autumn for boards to sell. In between they hew beams and mend roofs, paths and the mill. S4 puts them near the walkway.",
        "S2-new-gardens": f"They look after {F.people['garden_ha'] * 1e4:,.0f} m² of beds, salt and dry food for winter, and help with the grinding. No wheat grows here. S4 puts them beside the garden.",
        "S2-new-services": f"They make the Inn's beds, wash its linen and look after the horses: two of the village's own and one or two guests' on a usual night. S4 puts them between the Trader and the Inn.",
        "S2-work-grinding": f"At 2 kg of flour an hour, bread for the village and the Inn takes {work['grinding']:.0f} days of work a year. The saw takes {work['mill']:.0f}. The mill is the landmark, but the grindstone is the job.",
        "S2-work-sawmill": f"Two low weirs hold the river back {mill['raise_m']} m, which turns the wheel at {mill['wheel']['speed_m_s']} m/s with {mill['wheel']['kw']} kW. The saw needs {mill['wheel']['needs_kw']}. It could run {mill['wheel']['can_saw_days']} days a year. The village needs about {shifts + sold:.0f} half days: {shifts:.0f} in spring for itself and the rest for boards to sell.",
        "S2-work-calendar": f"Spring is sawing for the village, summer and autumn are work on Whiterun's farms, winter is felling. People spend {away:,.0f} days a year working away from home for wages. Late summer has the only days to spare.",
        "S2-wood-ceiling": f"The near woods can give about {wood['forest_can_give']:.0f} m³ a year without shrinking. The village uses {wood['total']:.0f}, and {wood['fires']:.0f} of that is firewood. {up:.0f} m³ goes on repairs. That leaves {spare - up:.0f} m³ to sell or build with, so more logs come in by sled from further off.",
        "S2-budget-strain": f"{brought:.0f} tonnes of food, fodder and iron cost {money['bill']:,}d a year. The Inn, the stables, the forge and wages bring in {money['bill'] + money['balance']:,}d. That's {-money['balance']:,}d short, or {-money['poor_harvest']:,}d after a poor harvest. Boards at 3½d each close the gap in a normal year. A poor harvest is more than the village can carry alone.",
        "S2-stores-winter": f"No loads come from December to March, so {loads} loads have to arrive before that. The last ones in November matter most: miss them, and the oats run out first, then the hay, then the bread.",
        "S2-room-needed": f"Worked out from the fullest day of the year. Firewood takes the most room, {area['firewood']} of {area['total']} m². The log yard fits the {logs} logs the village saws for itself.",
        "S2-open-ordinary-sales": f"A village of 14 burns far less than one of {t['people']}, so it has trees to sell and trees to build with. One home at a time, all {len(F.new)} new ones stand after about {years:.0f} years if no dry year slows the saw. That needs a buyer who pays 3½d a board. It also needs logs brought down by sled every winter, about {F.growth['settled']['sled_logs']} a year even once the building is done. The books on this sheet count no sales.",
    }
    items = []
    for i in d["items"]:
        if i["id"] == "S2-new-stabling":
            continue  # The inn household looks after the horses now
        if i["id"] in say:
            i["why"] = say[i["id"]]
        if i["id"] == "S2-work-sawmill":
            i["sources"] = ["RW-REC-073", *[x for x in i["sources"] if x not in ("RW-REC-059", "RW-REC-073")]]
        if i["id"] == "S2-open-ordinary-sales":
            i["sources"] = ["RW-LORE-006", "RW-HIST-069", "RW-REC-040", DATA + "growth.json"]
        if i["id"] == "S2-wood-ceiling":
            i["job"] = "Every stick of firewood, charcoal, poles and logs comes from the near woods"
            i["sources"] = ["RW-REC-070", "cities/riverwood/forest.md"]
        if i["id"] == "S2-budget-strain":
            i["sources"] = [x for x in i["sources"] if x != "RW-REC-047"]
        items.append(i)
    d["items"] = items
    for c in d["strain_cues"]:
        if "firewood" in json.dumps(c).lower() and "264.5" in c["why"] or c["why"].startswith("Every spare strip"):
            c["why"] = f"Every spare strip hides winter firewood: {peak['firewood_covered_m2']} m² under cover."
        if "sawmill's working time" in c["why"] or c["why"].startswith("Hand-grinding"):
            c["why"] = f"Grinding by hand takes {work['grinding']:.0f} days of work a year. The saw takes {work['mill']:.0f}."
        if "Money goes on food first" in c["why"]:
            c["why"] = "Money goes on food first, so roofs get patched and yards stay cheap woven rods."
    save(F, 2, d)
    file = F.src / "draft/S2.yaml"
    s = file.read_text(encoding="utf-8")
    for a, b in {"Unloading 63 pack loads (8-animal strings)": f"Unloading {loads} pack loads", "Grinding (~618 d/yr)": f"Grinding ({work['grinding']:.0f} days a year)", "Dry loose hay and 199 m² of stacked pine": f"Dry hay and {peak['firewood_covered_m2']} m² of stacked pine", "inside 85.44 ha working forest": "at the edge of the near woods",
                 "from the 85.44 ha working woods": "from the near woods", "(58 per year)": f"({logs} a year)", "all six homes stand after about 11 years": f"the {len(F.new)} new homes stand after about {years:.0f} years", "Design number: 44 people in 12 homes": f"Design number: {t['people']} people in {t['homes']} homes"}.items():
        s = s.replace(a, b)
    s = re.sub(r"the \d+ new homes stand after about [\d.]+ years", f"the {len(F.new)} new homes stand after about {years:.0f} years", s)
    file.write_text(s, encoding="utf-8", newline="\n")
    return d


def run(city, only=()):
    done = []
    for n, job in dict(s1=s1, s2=s2, s3=s3, s4=s4, s5=s5, s6=s6, s7=s7).items():
        if not only or n.upper() in only:
            job(Facts(city))
            done.append(n.upper())
    return done


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("wrote", *run(sys.argv[1] if len(sys.argv) > 1 else "riverwood", sys.argv[2:]))
