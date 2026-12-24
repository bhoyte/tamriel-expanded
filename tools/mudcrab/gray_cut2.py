"""Put the grey-box film together: 60 seconds of new staging, with the recorded voice and a rough sound bed.

Run: python tools/mudcrab/gray_cut2.py            writes pipeline/mudcrab/mudcrab_graybox2.mp4
     python tools/mudcrab/gray_cut2.py still 12.5 30 ...      saves those seconds as pictures
Shots already made are drained of colour, so only the story is on show.
"""

import json
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfiltfilt

from cut import FPS, ROOT, START, long

W, H, SR = 720, 1280, 48000
BEATS = [  # Seconds long, frames, first second of them, where we are, what the corner says
    (8.5, "gray2_river", 0, "river", "1  She leaves the male and crawls in"),
    (5, "gray2_river", 8.5, "river", "2  She holds still; we drop below"),
    (6, "gray2_river", 13.5, "river", "3  She opens"),
    (4, "gray_him", 0, "past", "4  Weeks earlier: the male"),
    (4.5, "brood_ovary_still", 0, "past", "5  Weeks earlier: inside her"),
    (8.5, "brood_sweep_still", 0.5, "under", "6  The sweep down her eggs"),
    (3.4, "brood_hatch_still", 0, "under", "7  One egg opens"),
    (2.1, "brood_hatch_still", 4.9, "under", "7  Later: it holds on"),
    (5, "gray2_river", 19.5, "river", "8  Days later: the young leave"),
    (7.5, "gray2_river", 24.5, "river", "9  The shadow, and her claws"),
    (5.5, "gray2_river", 32, "river", "10  A stone again")]
BEGIN = [sum(b[0] for b in BEATS[:i]) for i in range(len(BEATS))]
assert abs(sum(b[0] for b in BEATS) - 60) < 1e-6
MELT = {3: 0.5, 5: 0.6, 7: 0.6, 8: 0.7}  # These cuts dissolve
VOICE = {"1": 5.6, "2": 9.6, "openings": 15.3, "male": 19.9, "ovary": 23.7, "eggs": 29.2, "hatch": 39.4, "5b": 51.7, "4": 55.6}
WORDS = [(16.0, 18.8, "Reconstructed from freshwater crabs"), (19.8, 22.4, "Weeks earlier"), (42.4, 44.6, "Days later")]
SNAPS = 50.3, 51.5
SHADE = 45.6, 46.9, 53.2, 54.8  # The shadow comes on, covers her, starts to go, has gone
DEPTH = {}
for f in (ROOT / "gray2_river").glob("depth_*.json"):
    DEPTH |= {int(k): v for k, v in json.loads(f.read_text()).items()}


def beat(t):
    return max(i for i, b in enumerate(BEGIN) if b <= t + 1e-6)


def number(i, t):
    return int(round((t - BEGIN[i] + BEATS[i][2]) * FPS)) + 1


def below(i, t):
    """Is the camera under the water?"""
    where = BEATS[i][3]
    return where == "under" or where == "river" and DEPTH.get(number(i, t), 1) < 0


def picture(i, t):
    folder, where = ROOT / BEATS[i][1], BEATS[i][3]
    n = number(i, t)
    if "gray" in BEATS[i][1]:  # The next frames belong to another beat, so hold the last one through a dissolve
        n = min(n, round((BEATS[i][2] + BEATS[i][0]) * FPS))
    while not (folder / f"{n:04d}.png").exists():
        n -= 1
    a = np.asarray(Image.open(folder / f"{n:04d}.png").convert("RGB").resize((W, H), Image.BILINEAR), "f4") / 255
    a = a ** (1 / 1.45) if where in ("river", "air") or "gray" in BEATS[i][1] else a ** (1 / 1.2)
    grey = a @ np.array((0.3, 0.59, 0.11), "f4")
    warm = np.clip((a[..., 0] - a[..., 2] - 0.12) / 0.2, 0, 1)[..., None]  # Eggs and yolk keep their colour, so the eye can follow them
    a = grey[..., None] + (a - grey[..., None]) * (0.25 + 0.6 * warm)
    y, x = np.mgrid[0:H, 0:W].astype("f4")
    if where == "past":
        edge = np.clip(1.15 - 0.75 * (((x / W - 0.5) * 1.3) ** 2 + ((y / H - 0.5) * 1.2) ** 2) * 2, 0.2, 1)
        a = a * np.array((1.14, 0.92, 0.62), "f4") * edge[..., None]
    elif below(i, t):
        a = a * (np.array((0.80, 1.03, 0.98), "f4") * (1 - warm) + warm) * (1.12 - 0.3 * y / H)[..., None]
        for q in range(26):  # Drifting specks
            u, v = (q * 0.377 + 0.013 * t * (1 + q % 3)) % 1, (q * 0.619 + 0.02 * t) % 1
            a[int(v * (H - 4)) : int(v * (H - 4)) + 3, int(u * (W - 4)) : int(u * (W - 4)) + 3] += 0.16
    return a


def frame(n):
    t = n / FPS
    i = beat(t)
    a = picture(i, t)
    if i in MELT and t - BEGIN[i] < MELT[i]:
        k = (t - BEGIN[i]) / MELT[i]
        a = picture(i - 1, t) * (1 - k) + a * k
    if SHADE[0] < t < SHADE[3]:  # The shadow slides over everything but the sky
        x = np.linspace(0, 1, W)
        on = np.clip((1.4 * (t - SHADE[0]) / (SHADE[1] - SHADE[0]) - x) / 0.4, 0, 1) * (1 - np.clip((1.4 * (t - SHADE[2]) / (SHADE[3] - SHADE[2]) - x) / 0.4, 0, 1))
        sky = np.clip((a.min(2) - 0.86) / 0.06, 0, 1)
        a = a * (1 - 0.5 * on[None, :, None] * (1 - sky[..., None]))
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1"))
    d = ImageDraw.Draw(im)
    d.text((28, 34), f"GREY BOX   {BEATS[i][4]}", (255, 255, 255), ImageFont.truetype("arialbd.ttf", 24), stroke_width=2, stroke_fill=(20, 20, 20))
    for a0, a1, words in WORDS:
        k = min(1, max(0, (t - a0) / 0.4), max(0, (a1 - t) / 0.4))
        if k > 0:
            over = Image.new("L", (W, H))
            ImageDraw.Draw(over).text((W / 2, 920), words, 255, ImageFont.truetype("georgiai.ttf", 30), anchor="mm", stroke_width=1)
            im.paste((245, 238, 220), (0, 0), over.point(lambda q: int(q * k)))
    return im.tobytes()


def sound():
    read = lambda f, ch=2: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4").reshape(-1, ch).astype(float)
    N = 60 * SR
    clear, old = read(ROOT / "sound/ambience_river.wav")[: 11 * SR], read(ROOT / "sound/foley_crab.wav")
    river, join = np.zeros((N + 12 * SR, 2)), np.linspace(0, 1, SR)[:, None]
    piece = clear.copy()
    piece[:SR] *= np.sqrt(join)
    piece[-SR:] *= np.sqrt(join[::-1])
    for at in range(0, N, 10 * SR):
        river[at : at + len(piece)] += piece
    river = river[:N]
    dull = sosfiltfilt(butter(2, 700, "lowpass", fs=SR, output="sos"), river, axis=0)
    ts = np.arange(1440) / FPS
    wet = np.interp(np.arange(N) / SR, ts, np.convolve(np.pad([below(beat(t), t) for t in ts], 3, mode="edge").astype(float), np.ones(7) / 7, "valid"))[:, None]
    past = np.interp(np.arange(N) / SR, ts, np.convolve(np.pad([BEATS[beat(t)][3] == "past" for t in ts], 6, mode="edge").astype(float), np.ones(13) / 13, "valid"))[:, None]
    mix = (river * (1 - wet) + dull * wet) * (1 - 0.97 * past)

    def lift(a, b, at, gain=1.0):
        """Reuse part of the approved crab sounds at a new time."""
        s = old[int(a * SR) : int(b * SR)] * gain
        fade = min(len(s) // 4, SR // 20)
        s[:fade] *= np.linspace(0, 1, fade)[:, None]
        s[-fade:] *= np.linspace(1, 0, fade)[:, None]
        i = int(at * SR)
        s = s[: N - i]
        mix[i : i + len(s)] += s

    door, male, ova, sweep, hatch = (START[f"brood_{n}"] for n in ("door", "male", "ovary", "sweep", "hatch"))
    lift(START["shot2"], START["shot2"] + 4, 1.2), lift(START["shot2"], START["shot2"] + 3, 4.6), lift(door + 0.4, door + 2.2, 13.8), lift(door + 2.5, door + 5, 14.8, 1.3)
    lift(male, male + 4, 19.5), lift(ova, ova + 4.5, 23.5), lift(sweep + 0.5, sweep + 9, 28), lift(hatch, hatch + 3.4, 36.5), lift(hatch + 4.9, hatch + 7, 39.9)
    lift(START["shot2"], START["shot2"] + 3.5, 42.5, 0.6), lift(door + 2.5, door + 5, 45.2), lift(START["shot5"], START["shot5"] + 2.5, 45.6), lift(START["shot6"], START["shot6"] + 5.5, 54.5)
    for at, was in zip(SNAPS, (45.7, 47.6)):
        lift(was - 0.12, was + 0.35, at - 0.12)
    voice = np.zeros((N, 2))
    ends = 0
    for name, at in VOICE.items():
        assert at > ends, name
        ends = at + long(name)
        s = read(ROOT / f"voice/{name}.mp3", 1)
        i = int(at * SR)
        voice[i : i + len(s)] += s
        mix[max(0, i - SR // 5) : i + len(s)] *= 0.63
    voice *= 0.126 / np.sqrt((voice[np.abs(voice[:, 0]) > 0.01] ** 2).mean())
    mix += voice
    mix *= 0.85 / np.abs(mix).max()
    raw = ROOT / "sound/graybox2.f32"
    mix.astype("f4").tofile(raw)
    return raw


if __name__ == "__main__":
    if "still" in sys.argv:
        for t in sys.argv[2:]:
            Image.frombytes("RGB", (W, H), frame(round(float(t) * FPS))).save(ROOT / f"gray2_{float(t):04.1f}.png")
        raise SystemExit
    out = ROOT / "mudcrab_graybox2.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(sound()),
                          "-af", "loudnorm=I=-15:TP=-1.5", "-ar", str(SR), "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    with Pool(8) as pool:
        for a in pool.imap(frame, range(1440), 8):
            p.stdin.write(a)
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    print("GREY BOX", out)
