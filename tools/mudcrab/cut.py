"""The 60-second cut in one place: the film, the sound and the subtitles all read their times from here."""

import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "pipeline/mudcrab"
FPS = 24
CUT = [  # Shot, seconds in the film, second of the shot where we come in
    ("shot1", 5, 0.0), ("shot2", 4, 3.0), ("brood_door", 8, 0.0), ("brood_male", 4, 0.0), ("brood_ovary", 5, 0.0),
    ("brood_sweep", 9, 0.0), ("brood_hatch", 7, 0.0), ("shot5", 10, 1.4), ("shot6", 8, 2.0)]
# The standoff: both pinches and the big claw coming down keep their own speed. Only the still hold between them runs double.
RAMP = {"shot5": ((0, 6, 7.3, 10), (1.4, 7.4, 10.0, 12.7))}  # Seconds into the film's shot, seconds of the source
LABEL = (10.5, 13.5, "Reconstructed from freshwater crabs")
VOICE = {  # Line: when it starts in the film, and its subtitle
    "1": (0.5, "Riverwood fills its buckets.\nOne stone opens its eyes."),
    "2": (4.8, "Skyrim's alchemists know mudcrab chitin well.\nBut look beneath the shell."),
    "openings": (12.7, "Two openings.\nBehind each, a chamber that stores sperm."),
    "male": (17.4, "Under his narrow flap,\nthe rods that deliver it."),
    "ovary": (21.5, "Before laying,\nher ovary swells orange with yolk."),
    "eggs": (27.6, "She carries her eggs on bristles,\nfanning water through them."),
    "hatch": (38.8, "What hatches is already a crab."),
    "5b": (48.1, "The stone raises two claws.\nThe shadow moves on."),
    "4": (53.0, "Here on the White River,\ncould one stone be hiding a whole family?")}
START = {}
for _name, _seconds, _ in CUT:
    START[_name] = sum(s for _, s, _ in CUT[: len(START)])
assert sum(s for _, s, _ in CUT) == 60


def at(shot, local):
    """When a moment of a shot falls in the film."""
    return START[shot] + float(np.interp(local, *RAMP[shot][::-1])) if shot in RAMP else START[shot] + local - next(i for n, _, i in CUT if n == shot)


def source(shot, second):
    """Which second of the shot we see, this far into its place in the film."""
    return float(np.interp(second, *RAMP[shot])) if shot in RAMP else second + next(i for n, _, i in CUT if n == shot)


def long(line):
    p = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ROOT / f"voice/{line}.mp3")]
    return float(subprocess.run(p, capture_output=True, text=True, check=True).stdout)
