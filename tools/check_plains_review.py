"""Offline integrity checks for a completed local build, including the studio index."""

from html.parser import HTMLParser
import sys

from plains_kit import recipe
from plains_placements import OUT, ROOT, SPEC, placements, read, require


class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = set()
        self.links = set()
        self.flags = set()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if "id" in data:
            require(data["id"] not in self.targets, data["id"])
            self.targets.add(data["id"])
        for k in ("href", "src"):
            if k in data:
                self.links.add(data[k])
        if tag == "rect" and data["fill"] == "#eea759":
            self.flags.add(data["id"][5:])


def check(revision):
    require(revision.isalnum(), revision)
    data = read(OUT / (revision + ".json"))
    require(data["stage"] == "Verified", "Reopen the review in Unreal first")
    designs, register = placements()
    sites = read(OUT / "placements.json")
    require(
        data["actors"].keys() == sites["rows"].keys() == register.keys(), "Site IDs"
    )
    require(data["recipes"].keys() == designs.keys(), "Archetype IDs")
    require(set(data["variants"]) == {"QNW", "QSW", "QNE", "QSE"}, "Stall variants")
    require(
        data["verified_awnings"] == 36 and not data["issues"],
        "Unresolved import issues",
    )
    files = ROOT / "pipeline/unreal/Whiterun/Content"

    def package(name, extension):
        path = files / (name.removeprefix("/Game/") + extension)
        require(path.is_file() and path.stat().st_size > 0, str(path))

    package(data["level"], ".umap")
    packs = set()
    for key, kit in {**data["recipes"], **data["variants"]}.items():
        package(kit["source"], ".umap")
        package(kit["blueprint"].split(".")[0], ".uasset")
        if key in designs:
            parts = recipe(designs[key])
            require(len(parts) == kit["part_count"] == kit["packed"], key)
            for part in parts:
                asset = part["asset"]
                if asset.startswith("/Game/"):
                    packs.add(asset.split("/")[2])
                    package(asset, ".uasset")
                if asset.startswith("TRIM_"):
                    require(asset in data["meshes"], asset)
    require(set(data["packs"]) == packs and len(packs) == 9, "Pack coverage")
    main = {d["id"] for d in read(SPEC)["custom_nordic_trims"]}
    imported = {d["id"] for d in read(OUT / "trims/checks.json")}
    require(
        main <= imported and len(main) == 7 and len(imported) == 11, "Mesh coverage"
    )
    for name in imported | {"SM_WR_PlainsGround"}:
        require(data["meshes"][name]["nanite"], name)
        package(data["level"].rsplit("/", 1)[0] + "/Meshes/" + name, ".uasset")
    for season in data["season_controls"]:
        script = OUT / "seasons" / (season.title() + ".py")
        require(
            (script.resolve().parents[4] / "tools/plains_season.py").is_file(), season
        )
        compile(script.read_text(encoding="utf8"), str(script), "exec")
    index = Index()
    index.feed((OUT / "Plains.html").read_text(encoding="utf8"))
    for link in index.links:
        require(
            link[1:] in index.targets
            if link.startswith("#")
            else (OUT / link).is_file(),
            link,
        )
    require(
        {s[5:] for s in index.targets if s.startswith("site-")} == set(register), "Map"
    )
    for key, record in sites["rows"].items():
        actor = data["actors"][key]
        require(
            actor["position"] == register[key]["ue5_cm"][:2] + [record["ground_cm"]],
            key,
        )
        require(actor["yaw"] == register[key]["yaw"], key)
        require((key in index.flags) == (record["corner_range_cm"] > 50), key)
    require(
        sum(i["residents"] for i in register.values())
        + 5 * sites["arcade_pool_households"]
        == 5500,
        "Population ledger",
    )
    print(
        f"{revision} passed. {len(designs)} kits, {len(register)} sites, {len(index.flags)} foundation reviews."
    )


if __name__ == "__main__":
    check(sys.argv[1])
