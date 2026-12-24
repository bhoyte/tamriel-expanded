"""Put the film together from the real shots: 60 seconds, with the recorded voice, the river and the crab.

Run: python tools/mudcrab/rough_cut.py            writes pipeline/mudcrab/mudcrab_rough2.mp4
     python tools/mudcrab/rough_cut.py still 12.5 30 ...      saves those seconds as pictures
     python tools/mudcrab/rough_cut.py part 42 50             writes those seconds alone, without sound

Add the word "final" to any of these to use the full-quality frames at 1080 x 1920. The whole film then becomes four things:
     mudcrab_short.mp4            the finished Short
     mudcrab_segment.mp4          the same film with no words on screen, lightly compressed, to slot into a longer video
     sound/segment_voice.wav, sound/segment_river.wav     its narration alone, and its river and crab alone
     mudcrab_short.srt            captions for the narration (add the word "captions" to write only these)
"""

import json
import subprocess
import sys
from functools import partial
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

import cut
from cut import FPS, ROOT, START, long

FINAL = "final" in sys.argv
ARGS = [q for q in sys.argv[1:] if q != "final"]  # Leave sys.argv alone: the helper processes read it to learn that this is the final film
W, H, SR = (1080, 1920, 48000) if FINAL else (720, 1280, 48000)
UP = W / 720  # Lettering keeps its size in the picture
BEATS = [  # Seconds long, frames, first second of them, where we are, what the corner says
    (8.5, "river_cut", 0, "river", "1  She leaves the male and crawls in"),
    (5, "river_cut", 8.5, "river", "2  She holds still; we drop below"),
    (6, "river_cut", 13.5, "river", "3  She opens"),
    (4, "lit_male_still", 0, "past", "4  Weeks earlier: the male"),
    (4.5, "lit_ovary_still", 0, "past", "5  Weeks earlier: inside her"),
    (8.5, "river_cut", 1000 / FPS, "under", "6  The sweep down her eggs"),
    (3.4, "lit_hatch_still", 0, "under", "7  One egg opens"),
    (2.1, "lit_hatch_still", 4.9, "under", "7  Later: it holds on"),
    (5, "river_cut", 19.5, "river", "8  Days later: the young leave"),
    (7.5, "river_cut", 24.5, "river", "9  The shadow, and her claws"),
    (5.5, "river_cut", 32, "river", "10  A stone again")]
BEGIN = [sum(b[0] for b in BEATS[:i]) for i in range(len(BEATS))]
assert abs(sum(b[0] for b in BEATS) - 60) < 1e-6
if FINAL:
    BEATS = [(s, "river_final" if f == "river_cut" else f.replace("_still", "_final"), *q) for s, f, *q in BEATS]
MELT = {3: 0.5, 5: 0.6, 7: 0.6, 8: 0.7}  # These cuts dissolve
VOICE = {"1": 5.6, "2": 9.6, "openings": 15.3, "male": 19.9, "ovary": 23.7, "eggs": 29.2, "hatch": 39.4, "5b": 51.7, "4": 55.6}
WORDS = [(16.0, 18.8, "Reconstructed from freshwater crabs"), (19.8, 22.4, "Weeks earlier"), (42.4, 44.6, "Days later")]
SNAPS = 50.3, 51.5
DEPTH = {}
for q in (ROOT / BEATS[0][1] / "notes.jsonl").read_text().splitlines():
    q = json.loads(q)
    DEPTH[q["frame"]] = q["eye"]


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
    if BEATS[i][1].startswith("river"):
        n = min(n, round((BEATS[i][2] + BEATS[i][0]) * FPS))  # The river scene moves on to another moment, so hold its last frame through a dissolve
    while not (folder / f"{n:04d}.png").exists():
        n -= 1
    a = np.asarray(Image.open(folder / f"{n:04d}.png").convert("RGB").resize((W, H), Image.LANCZOS), "f4") / 255
    a = a ** (1 / 1.18)
    if where == "past":
        y, x = np.mgrid[0:H, 0:W].astype("f4")
        a = a * np.clip(1.15 - 0.6 * (((x / W - 0.5) * 1.3) ** 2 + ((y / H - 0.5) * 1.2) ** 2) * 2, 0.3, 1)[..., None]
    return a


def frame(n, words_too=True):
    t = n / FPS
    i = beat(t)
    a = picture(i, t)
    if i in MELT and t - BEGIN[i] < MELT[i]:
        k = (t - BEGIN[i]) / MELT[i]
        a = picture(i - 1, t) * (1 - k) + a * k
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1"))
    for a0, a1, words in WORDS if words_too else []:
        k = min(1, max(0, (t - a0) / 0.4), max(0, (a1 - t) / 0.4))
        if k > 0:
            over = Image.new("L", (W, H))
            ImageDraw.Draw(over).text((W / 2, (960 if words == "Days later" else 920) * UP), words, 255, ImageFont.truetype("georgiai.ttf", round(30 * UP)), anchor="mm", stroke_width=1)
            im.paste((10, 14, 12), (0, 0), over.filter(ImageFilter.GaussianBlur(7 * UP)).point(lambda q: int(min(255, q * 3) * k * 0.75)))  # So pale skin behind never hides it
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
    bed = mix.copy()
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
    gain = 0.85 / np.abs(mix).max()
    mix *= gain
    if FINAL:
        for name, part in (("voice", voice), ("river", bed)):  # The river here does not dip under the voice, so it can be mixed again
            wavfile.write(ROOT / f"sound/segment_{name}.wav", SR, (part * gain).astype("f4"))
    raw = ROOT / f"sound/{'final' if FINAL else 'rough2'}.f32"
    mix.astype("f4").tofile(raw)
    return raw


if __name__ == "__main__":
    if "still" in ARGS:
        for t in ARGS[1:]:
            Image.frombytes("RGB", (W, H), frame(round(float(t) * FPS))).save(ROOT / f"rough2_{float(t):04.1f}.png")
        raise SystemExit
    if "part" in ARGS:
        a, b = (float(q) for q in ARGS[1:])
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(ROOT / "rough2_part.mp4")], stdin=subprocess.PIPE)
        for n in range(round(a * FPS), round(b * FPS)):
            p.stdin.write(frame(n))
        p.stdin.close()
        raise SystemExit(p.wait())
    said = None if "captions" in ARGS else str(sound())

    def film(out, words_too, *how):
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", said,
                              "-af", f"loudnorm=I={-14 if FINAL else -15}:TP=-1.5", "-ar", str(SR), "-c:v", "libx264", *how, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
        with Pool(8) as pool:
            for a in pool.imap(partial(frame, words_too=words_too), range(1440), 8):
                assert len(a) == W * H * 3, "a frame came back the wrong size"
                p.stdin.write(a)
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg failed")
        print("FILM", out, flush=True)

    if not FINAL:
        film(ROOT / "mudcrab_rough2.mp4", True, "-preset", "fast", "-crf", "22")
        raise SystemExit
    clock = lambda s: f"00:{int(s // 60):02d}:{int(s % 60):02d},{int(round(s % 1 * 1000)) % 1000:03d}"
    after = dict(zip(VOICE, [*list(VOICE.values())[1:], 60]))  # No caption runs into the next one or past the end
    (ROOT / "mudcrab_short.srt").write_text("\n".join(f"{i}\n{clock(at)} --> {clock(min(at + long(n) + 0.3, after[n]))}\n{cut.VOICE[n][1]}\n" for i, (n, at) in enumerate(VOICE.items(), 1)), encoding="utf-8")
    if "captions" in ARGS:
        raise SystemExit
    film(ROOT / "mudcrab_short.mp4", True, "-preset", "slow", "-crf", "17")
    film(ROOT / "mudcrab_segment.mp4", False, "-preset", "fast", "-crf", "12")
