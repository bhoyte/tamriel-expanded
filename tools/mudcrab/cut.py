"""The 60-second cut in one place: the film, the sound and the subtitles all read their times from here."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "pipeline/mudcrab"
FPS = 24
CUT = [  # Shot, seconds in the film, second of the shot where we come in
    ("shot1", 5, 0.0), ("shot2", 4, 3.0), ("brood_door", 8, 0.0), ("brood_male", 4, 0.0), ("brood_ovary", 5, 0.0),
    ("brood_sweep", 9, 0.0), ("brood_hatch", 7, 0.0), ("shot5", 10, 1.2), ("shot6", 8, 2.0)]
VOICE = {  # Line: when it starts in the film, and its subtitle
    "1": (0.5, "Riverwood fills its buckets.\nOne stone opens its eyes."),
    "2": (4.8, "Skyrim's alchemists know mudcrab chitin well.\nBut look beneath the shell."),
    "openings": (12.7, "Two openings.\nBehind each, a chamber that stores sperm."),
    "male": (17.4, "Under his narrow flap,\nthe rods that deliver it."),
    "ovary": (21.5, "Inside her, the ovary\nswells orange with yolk."),
    "eggs": (27.6, "She carries her eggs on bristles,\nand fans them clean."),
    "hatch": (37.9, "No larva.\nWhat hatches is already a crab."),
    "5b": (48.1, "The stone raises two claws.\nThe shadow moves on."),
    "4": (53.0, "Here on the White River,\ncould one stone be hiding a whole family?")}
START = {}
for _name, _seconds, _ in CUT:
    START[_name] = sum(s for _, s, _ in CUT[: len(START)])
assert sum(s for _, s, _ in CUT) == 60


def at(shot, local):
    """When a moment of a shot falls in the film."""
    return START[shot] + local - next(i for n, _, i in CUT if n == shot)


def long(line):
    p = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ROOT / f"voice/{line}.mp3")]
    return float(subprocess.run(p, capture_output=True, text=True, check=True).stdout)
