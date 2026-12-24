"""Cut the shots and the sound into the 60-second film.

Run: python tools/mudcrab/edit.py            needs every shot's full-quality frames; writes mudcrab_short.mp4 (1080 x 1920) and .srt
     python tools/mudcrab/edit.py rough      uses the small preview frames for the biology shots; writes mudcrab_rough.mp4 (720 x 1280) and .srt
Times come from cut.py.
"""

import subprocess
import sys

import numpy as np
from PIL import Image

from cut import CUT, FPS, ROOT, VOICE, long

ROUGH = "rough" in sys.argv
W, H = (720, 1280) if ROUGH else (1080, 1920)
# One light lift for the surface shots, so they read on a phone; the pale sky stays as it is.
v = np.arange(256) / 255
curve = v ** (1 / 1.28)
LIFT = np.clip(255 * (curve * (1 - v**3) + v * v**3), 0, 255).round().astype("u1")


def path(name, frame):
    return ROOT / f"{name}_{'still' if ROUGH and name.startswith('brood') else 'final'}/{frame:04d}.png"


def main():
    shown = [(name, round(start * FPS) + i) for name, seconds, start in CUT for i in range(1, seconds * FPS + 1)]
    missing = [q for q in shown if not path(*q).exists()]
    if missing:
        raise SystemExit(f"{len(missing)} frames still to render, first {missing[0]}")
    out = ROOT / ("mudcrab_rough.mp4" if ROUGH else "mudcrab_short.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(ROOT / "sound/mix.wav"),
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "20" if ROUGH else "15", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-c:a", "aac", "-b:a", "256k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    for name, frame in shown:
        im = Image.open(path(name, frame)).convert("RGB")
        a = np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS))
        p.stdin.write((a if name.startswith("brood") else LIFT[a]).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    stamp = lambda s: f"00:{int(s) // 60:02d}:{int(s) % 60:02d},{round(s % 1 * 1000):03d}"
    out.with_suffix(".srt").write_text("\n".join(f"{i}\n{stamp(a)} --> {stamp(a + long(k) + 0.2)}\n{t}\n" for i, (k, (a, t)) in enumerate(VOICE.items(), 1)), encoding="utf-8")
    print("FILM", out.name, len(shown), "frames")


if __name__ == "__main__":
    main()
