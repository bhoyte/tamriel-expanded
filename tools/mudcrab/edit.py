"""Cut the six shots, the drawing and the sound into the finished 60-second film.

Run: python tools/mudcrab/edit.py            needs every shot's full-quality frames
Writes pipeline/mudcrab/mudcrab_short.mp4 (1080 x 1920, 24 fps) and mudcrab_short.srt.
"""

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / "pipeline/mudcrab"
FPS, W, H = 24, 1080, 1920
CUT = [("shot1", 8), ("shot2", 9), ("parchment", 10), ("shot4", 9), ("shot5", 14), ("shot6", 10)]
SAID = [(2.0, 5.8, "Riverwood fills its buckets.\nOne stone opens its eyes."), (9.3, 14.5, "Skyrim's alchemists know mudcrab chitin well.\nBut look beneath the shell."),
        (18.6, 23.2, "Some freshwater crabs hatch in miniature.\nTheir first shelter is their mother."), (28.2, 32.0, "Here on the White River,\ncould one stone be hiding a whole family?"),
        (36.4, 38.2, "A shadow crosses the bank."), (44.3, 47.8, "The stone raises two claws.\nThe shadow moves on."), (51.6, 55.0, "The threat passes.\nAnd the rock returns to sleep.")]
# One light lift for all the crab shots, so they read on a phone; the pale sky stays as it is.
v = np.arange(256) / 255
curve = v ** (1 / 1.28)
LIFT = np.clip(255 * (curve * (1 - v**3) + v * v**3), 0, 255).round().astype("u1")


def frames():
    for name, seconds in CUT:
        n = seconds * FPS
        if name == "parchment":
            page = Image.open(ROOT / "parchment.png").convert("RGB")
            for i in range(n):  # A slow push, kept inside the area phones leave clear
                k = 1 / (1 + 0.04 * i / n)
                yield page.transform((W, H), Image.AFFINE, (k, 0, 492 * (1 - k), 0, k, 960 * (1 - k)), Image.BICUBIC).tobytes()
        else:
            for i in range(1, n + 1):
                yield LIFT[np.asarray(Image.open(ROOT / f"{name}_final/{i:04d}.png").convert("RGB"))].tobytes()


def main():
    missing = [f"{s}/{i}" for s, q in CUT if s != "parchment" for i in range(1, q * FPS + 1) if not (ROOT / f"{s}_final/{i:04d}.png").exists()]
    if missing:
        raise SystemExit(f"{len(missing)} frames still to render, first {missing[0]}")
    out = ROOT / "mudcrab_short.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(ROOT / "sound/mix.wav"),
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-c:a", "aac", "-b:a", "256k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    count = 0
    for f in frames():
        p.stdin.write(f)
        count += 1
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    stamp = lambda s: f"00:00:{int(s):02d},{round(s % 1 * 1000):03d}"
    out.with_suffix(".srt").write_text("\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n" for i, (a, b, t) in enumerate(SAID, 1)), encoding="utf-8")
    print("FILM", count, "frames")


if __name__ == "__main__":
    main()
