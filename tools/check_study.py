"""Check the planning records and optionally rebuild the proposed land use map."""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Duplicate JSON field")
    return dict(pairs)


def load(name):
    def invalid(value):
        raise ValueError(value)
    data = json.loads((ROOT/"state"/f"{name}.json").read_text(encoding="utf-8"),
                      object_pairs_hook=unique, parse_constant=invalid)
    if data["version"] != 1 or data["study"] != "whiterun-approach":
        raise ValueError(name)
    return data


def check():
    city, plan, shots = map(load, ["city_manifest","urban_plan","shot_list"])
    anchors = {a["id"]:a for a in city["anchors"]}
    if len(anchors) != len(city["anchors"]):
        raise ValueError("Duplicate anchor")
    for point in anchors.values():
        if len(point["xyz"]) != 3 or any(type(n) is not int for n in point["xyz"]):
            raise ValueError(point["id"])
    route = [anchors[key] for key in city["approach_order"]]
    if any(a["world"] != "Tamriel" for a in route):
        raise ValueError("Check worldspace registration")
    for case in plan["household_sensitivity"]:
        if math.ceil(plan["population"]["residents"]/case["residents_per_household"]) != case["households_required"]:
            raise ValueError("Household estimate out of date")
    if shots["paid_generation_authorized"] is not False or shots["budget_usd"] != 0 or shots["people"] is not False:
        raise ValueError("Scope differs from director brief")
    if len({s["id"] for s in shots["shots"]}) != len(shots["shots"]):
        raise ValueError("Duplicate shot")
    return route


def plot():
    from whiterun import district_model, make_map, DEST
    city = load("city_manifest")
    zones = district_model(city,load("urban_plan"))
    DEST.mkdir(parents=True,exist_ok=True)
    (DEST/"Plan.svg").write_text(make_map(city,zones),encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plot",action="store_true")
    args = parser.parse_args()
    route = check()
    print("Study references, scope and household estimates checked.")
    if args.plot:
        plot()
