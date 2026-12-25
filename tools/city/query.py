"""Read-only, dependency-free queries. Returns local JSON for agents or DCC scripts."""

from pathlib import Path
import argparse, json, math

path = Path(__file__).resolve().parents[2] / "pipeline/urban/whiterun-terrain/city.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?", default="", help="Property ID or part of a title")
    parser.add_argument("--ward")
    parser.add_argument("--use")
    parser.add_argument("--walk", choices=["water", "bread", "waste", "feed", "haul"])
    parser.add_argument("--earthworks", type=float, help="Filter absolute centre change in metres")
    parser.add_argument("--former", help="Look up one of the 205 former site IDs")
    parser.add_argument("--pad", type=float, help="Filter maximum footprint cut or support in metres")
    a = parser.parse_args()
    D = json.loads(path.read_text(encoding="utf8"))
    P = D["buildings"]
    if a.former:
        prior = next((r for r in D["review"] if r["id"] == a.former.upper()), None)
        if prior is None:
            parser.error("No flagged site with that ID")
        if a.name or a.walk or a.ward or a.use or a.earthworks is not None or a.pad is not None:
            parser.error("Use --former on its own. Query a replacement ID for its routes.")
        targets = set(prior["allocations"]) | {prior["to"]}
        print(
            json.dumps({"review": prior, "destinations": [b for b in P if b["id"] in targets]}, indent=2)
        )
        return
    results = [
        b
        for b in P
        if (a.name.upper() == b["id"] or a.name.casefold() in b["title"].casefold())
        and (not a.ward or b["ward"].casefold() == a.ward.casefold())
        and (not a.use or b["use"] == a.use)
        and (a.pad is None or max(b["foundation"][k] for k in ("cut", "fill")) > a.pad)
        and (a.earthworks is None or abs(b["delta"]) > a.earthworks)
    ]
    exact = [b for b in results if b["title"].casefold() == a.name.casefold()]
    if exact:
        results = exact
    if not results:
        parser.error("No matching property")
    if len(results) > 1:
        if a.walk:
            parser.error("Use a unique ID to select one route")
        value = [
            {
                k: b[k]
                for k in ["id", "title", "ward", "street", "xyz", "residents", "delta", "foundation"]
            }
            for b in results
        ]
    elif not a.walk:
        value = results[0]
    else:
        b = results[0]
        if a.walk not in b:
            parser.error("Choose a conduit house for feed or a collection court for haul")
        trip = b[a.walk]
        dest = trip.get("id", trip.get("to"))
        origin = D["origin"]
        s = D["scale"]
        line = [
            [(D["nodes"][n][j] - origin[j]) * s for j in (0, 1)] + [D["nodes"][n][2] - origin[2] * s]
            for n in trip["via"]
        ]
        if dest:

            def approach(site, station):
                door = site["entrance"]
                steps = site["foundation"]["steps"]
                if not steps:
                    return [door]
                # Pitch line over the treads, followed by the level link to the road axis.
                return [
                    door,
                    [door[i] + (station[i] - door[i]) * 0.30 * steps / site["run"] for i in range(2)]
                    + [station[2]],
                ]

            arrival = next(t for t in P if t["id"] == dest)
            line = approach(b, line[0]) + line + approach(arrival, line[-1])[::-1]
        # Feeds stop at a street branch. Use the headworks schedule for pipe elevations.
        value = {
            "from": b["id"] if dest else "summit",
            "to": dest or b["id"],
            "street_nodes": trip["via"],
            "metres": round(sum(math.dist(x, y) for x, y in zip(line, line[1:])), 3),
            "blender_xyz_m": line,
            "unreal_xyz_cm": [
                [round(x * 100, 2), round(-y * 100, 2), round(z * 100, 2)] for x, y, z in line
            ],
        }
    print(json.dumps(value, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
