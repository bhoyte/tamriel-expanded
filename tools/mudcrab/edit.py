"""Cut the shots and the sound into the 60-second film.

Run: python tools/mudcrab/edit.py            needs every shot's full-quality frames; writes mudcrab_short.mp4 (1080 x 1920) and .srt
     python tools/mudcrab/edit.py rough      uses the small preview frames for the biology shots; writes mudcrab_rough.mp4 (720 x 1280) and .srt
Times come from cut.py.
"""

import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cut import CUT, FPS, LABEL, ROOT, VOICE, long, source

ROUGH = "rough" in sys.argv
W, H = (720, 1280) if ROUGH else (1080, 1920)
# One light lift for the surface shots, so they read on a phone; the pale sky stays as it is.
v = np.arange(256) / 255
curve = v ** (1 / 1.28)
LIFT = np.clip(255 * (curve * (1 - v**3) + v * v**3), 0, 255).round().astype("u1")


def path(name, frame):
    return ROOT / f"{name}_{'still' if ROUGH and name.startswith('brood') else 'final'}/{frame:04d}.png"


def main():
    shown = []
    for name, seconds, _ in CUT:
        for i in range(seconds * FPS):
            a, b = (round(source(name, (i + k) / FPS) * FPS) for k in (0, 1))
            shown.append((name, a + 1, a + 2 if b - a == 2 else a + 1))  # At double speed, two frames become one
    missing = [(n, f) for n, *q in shown for f in q if not path(n, f).exists()]
    if missing:
        raise SystemExit(f"{len(missing)} frames still to render, first {missing[0]}")
    out = ROOT / ("mudcrab_rough.mp4" if ROUGH else "mudcrab_short.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(ROOT / "sound/mix.wav"),
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "20" if ROUGH else "15", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-c:a", "aac", "-b:a", "256k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    label = Image.new("L", (W, H))  # Inside the area phones leave clear
    ImageDraw.Draw(label).text((round(W * 0.454), round(H * 0.719)), LABEL[2], 255, ImageFont.truetype("georgiai.ttf", round(W * 0.037)), anchor="mm")
    label = np.asarray(label, float)[..., None] / 255
    for n, (name, one, two) in enumerate(shown):
        a = np.mean([np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), float) for im in (Image.open(path(name, f)).convert("RGB") for f in sorted({one, two}))], 0)
        a = a.round().astype("u1") if name.startswith("brood") else LIFT[a.round().astype("u1")]
        show = 0.80 * min(1, max(0, (n / FPS - LABEL[0]) / 0.6), max(0, (LABEL[1] - n / FPS) / 0.6))
        if show > 0:
            shade = np.asarray(Image.fromarray((label[..., 0] * 255).astype("u1")).resize((W // 8, H // 8)).resize((W, H)), float)[..., None] / 255
            a = a * (1 - 0.45 * show * shade)
            a = (a * (1 - label * show) + np.array((238, 230, 212)) * label * show).round().astype("u1")
        p.stdin.write(a.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    stamp = lambda s: f"00:{int(s) // 60:02d}:{int(s) % 60:02d},{round(s % 1 * 1000):03d}"
    out.with_suffix(".srt").write_text("\n".join(f"{i}\n{stamp(a)} --> {stamp(a + long(k) + 0.2)}\n{t}\n" for i, (k, (a, t)) in enumerate(VOICE.items(), 1)), encoding="utf-8")
    print("FILM", out.name, len(shown), "frames")


if __name__ == "__main__":
    main()
