"""Put the grey Skeever film together with a stand-in voice, or the rough one with the real voice, over rough sound made here.

Run: python tools/skeever/gray_cut.py            writes pipeline/skeever/skeever_graybox.mp4 from gray/
     python tools/skeever/gray_cut.py rough      writes pipeline/skeever/skeever_rough.mp4 from rough/
     python tools/skeever/gray_cut.py final      from final/, full size: skeever_short.mp4 and skeever_short.srt to upload,
                                                 and for a longer video later skeever_segment.mp4 (no words) and sound/segment_voice.wav, sound/segment_cellar.wav
"""

import subprocess
import sys
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parents[2] / "pipeline/skeever"
FPS, SR, W, H, N = 24, 48000, 720, 1280, 60 * 48000
CUES = [2.0, 10.0, 22.0, 36.2, 43.5, 53.5]
BEATS = [(0, "1  The cold cellar"), (7.4, "1  In under the wall"), (10, "2  The pile"), (21, "3  One slides down to the cold bend"), (31, "4  The silent call"), (43, "5  She squeezes in"), (47.6, "5  The landing"), (53, "6  Shelter, and back to the start")]
LABEL = 10.5, 13.5, "Reconstructed from Norway rats"
rng = np.random.default_rng(4)
TAKE = sys.argv[1] if len(sys.argv) > 1 else "gray"
FILM = ROOT / ("skeever_graybox.mp4" if TAKE == "gray" else f"skeever_{TAKE}.mp4")
FINAL = TAKE == "final"
if FINAL:
    FILM, W, H = ROOT / "skeever_short.mp4", 1080, 1920
WORDS = [  # Captions, broken where the voice breathes
    "They say skeevers can't stand the cold.\nLook behind the barrels.",
    "Eyes still shut, they fight the cold together.\nEach one burrows in, and they keep trading places.",
    "One slips clear of the warmth.\nOut here, heat drains fast.",
    "To us, silence.\nAbove our hearing, a cold pup is calling.",
    "She lifts its nape.\nIt tucks for the ride.",
    "Skyrim calls them pests.\nIn the cold, all they have is each other.",
]
SAID = []  # When each line starts and ends
if TAKE != "gray":
    BEATS[-1] = (52, BEATS[-1][1])  # The last shot starts a second sooner
    CUES[4:] = 44.4, 52.8  # She lifts it as he says so, and the last line is over her face


def band(x, low, high):
    return sosfiltfilt(butter(2, (low, high), "bandpass", fs=SR, output="sos"), x, axis=0)


def db(x, level):
    return x * 10 ** (level / 20) / np.sqrt((x**2).mean())


def curve(*keys):
    return np.interp(np.arange(N) / SR, *zip(*keys))[:, None]


def sound():
    noise = rng.normal(size=(N, 2))
    noise = noise * 0.6 + noise.mean(1, keepdims=True)
    swell = curve(*[(q, 0.75 + 0.35 * np.sin(q * 0.9) * np.sin(q * 0.37 + 1)) for q in np.arange(0, 60.5, 0.5)])
    open_, dull = db(band(noise, 90, 1100), -24) * swell, db(band(noise, 60, 420), -30)
    inside = curve((0, 0), (6.6, 0), (9.6, 1), (20.9, 1), (21.2, 0.6), (30.9, 0.6), (31.2, 0.5), (47.4, 0.6), (47.8, 1), (54.6, 1), (57.6, 0), (60, 0))
    mix = open_ * (1 - inside) + dull * inside

    def straw(at, long, level, thick=140):
        n = int(long * SR)
        ticks = np.zeros(n)
        count = int(thick * long / 3)
        ticks[rng.integers(0, n, count)] = rng.normal(size=count) * rng.exponential(size=count)
        hush = np.convolve(np.abs(ticks), np.exp(-np.arange(2400) / 500), "same") * rng.normal(size=n)  # Each stalk is a soft brush, not a click
        if TAKE != "gray":  # Longer, softer rustles that swell and fade; no hiss
            n = int(long * 1.9 * SR)
            slow = np.convolve(rng.random(n // 2400 + 8), np.hanning(7) / np.hanning(7).sum(), "same")
            lull = np.interp(np.arange(n), np.arange(len(slow)) * 2400, slow) ** 2
            grains = np.convolve((rng.random(n) < 260 / SR) * rng.exponential(size=n), np.exp(-np.arange(1800) / 420), "same")
            hush, level = grains * lull * rng.normal(size=n), level - 4
        s = db(band(hush, 900, 4200) if TAKE == "gray" else band(hush, 500, 2300), level - 2) * np.hanning(n)
        i = int(at * SR)
        mix[i : i + n] += s[:, None][: N - i]

    def tap(at, level, low=70, high=420):
        s = rng.normal(size=SR // 6) * np.exp(-np.arange(SR // 6) / 900)
        i = int(at * SR)
        mix[i : i + len(s)] += db(band(s, low, high), level)[:, None]

    def scrape(at, long, level):  # Fur and feet against dry earth, in uneven shoves
        n = int(long * SR)
        s = np.arange(n) / SR
        shove = np.clip(np.sin(s * 7 + 0.8 * np.sin(s * 3.1)), 0, None) ** 1.5
        i = int(at * SR)
        mix[i : i + n] += (db(band(rng.normal(size=n), 160, 1500) * shove, level) * np.hanning(n))[:, None]

    for at in np.arange(9.3, 20.6, 0.9):
        straw(at + rng.uniform(0, 0.4), rng.uniform(0.5, 1.1), rng.uniform(-39, -34), 90)
    scrape(22.0, 3.0, -31), straw(24.6, 1.0, -37), straw(28.6, 1.2, -38)
    for q in range(5):
        tap(31.5 + q * 0.34, -34)
    for q in range(7):
        tap(39.4 + q * 0.42, -33 + 0.5 * q)
    scrape(42.4, 2.3, -28), straw(44.8, 0.7, -33), scrape(45.9, 1.9, -30), straw(49.35, 0.7, -27, 220), tap(49.5, -25), straw(50.4, 2.4, -32), straw(53.1, 1.6, -31, 200)
    creak = np.arange(int(1.1 * SR)) / SR
    pulse = np.interp(np.cumsum(18 + 16 * np.sin(creak * 2.6)) / SR % 1, (0, 0.04, 0.3, 1), (0, 1, 0, 0))
    i = int(0.9 * SR)
    mix[i : i + len(creak)] += db(band(pulse, 180, 900), -40)[:, None] * np.hanning(len(creak))[:, None]
    voice = np.zeros((N, 2))
    ends = 0
    for k, at in enumerate(CUES, 1):
        s = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / (f"standin/{k}.wav" if TAKE == "gray" else f"voice/{k}.mp3")), "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")
        assert at >= ends and at + len(s) / SR < 60, k
        ends = at + len(s) / SR
        print(f"line {k}: {at:.1f} to {ends:.1f} s")
        SAID.append((at, ends))
        i = int(at * SR)
        mix[i : i + len(s)] *= 0.7 if TAKE == "gray" else np.interp(np.arange(len(s)), (0, SR // 5, len(s) - SR // 5, len(s)), (1, 0.62, 0.62, 1))[:, None]
        voice[i : i + len(s)] += s[:, None]
    voice *= 0.13 / np.sqrt((voice[np.abs(voice[:, 0]) > 0.01] ** 2).mean())
    if TAKE == "gray":
        mix = mix * 1.5 + voice
    else:  # Under a real voice the cellar sits lower, and it all but stops while the pup calls
        if FINAL:
            (ROOT / "sound").mkdir(exist_ok=True)
            for name, part in (("voice", voice), ("cellar", mix * 0.62)):
                wavfile.write(ROOT / f"sound/segment_{name}.wav", SR, part.astype("f4"))
        mix = mix * 0.62 * curve((0, 1), (30.6, 1), (31.6, 0.40), (35.8, 0.40), (37, 0.8), (43, 1), (60, 1)) + voice
    return mix * min(1, 0.85 / np.abs(mix).max())


def frame(n, words=True):
    t = n / FPS
    im = Image.open(ROOT / f"{TAKE}/{n + 1:04d}.png").convert("RGB")
    if TAKE == "rough":
        im = im.resize((W, H), Image.LANCZOS)
    assert im.size == (W, H), n
    big = W / 720
    if not FINAL:
        ImageDraw.Draw(im).text((28, 34), "ROUGH   " + [name for at, name in BEATS if at <= t][-1], (235, 235, 235), ImageFont.truetype("arialbd.ttf", 22), stroke_width=2, stroke_fill=(20, 20, 20))
    k = min(1, max(0, (t - LABEL[0]) / 0.4), max(0, (LABEL[1] - t) / 0.4))
    if k > 0 and words:
        over = Image.new("L", (W, H))
        ImageDraw.Draw(over).text((W / 2, 920 * big), LABEL[2], 255, ImageFont.truetype("georgiai.ttf", round(30 * big)), anchor="mm", stroke_width=1)
        im.paste((245, 238, 220), (0, 0), over.point(lambda q: int(q * k)))
    return im.tobytes()


def film(out, words, louder, *how):
    clean = ["-af", f"volume={louder}dB,alimiter=limit=0.84:level=false"] if louder else []
    run = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(ROOT / "gray_sound.f32"), *clean, "-c:v", "libx264", *how, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k" if FINAL else "160k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    with Pool(6) as pool:
        for a in pool.imap(partial(frame, words=words), range(1440), 8):
            assert len(a) == W * H * 3, "a frame came back the wrong size"
            run.stdin.write(a)
    run.stdin.close()
    assert run.wait() == 0
    print("FILM", out, flush=True)


def captions():
    clock = lambda s: f"00:{int(s // 60):02d}:{int(s % 60):02d},{round(s % 1 * 1000) % 1000:03d}"
    after = [at for at, _ in SAID[1:]] + [60]  # No caption runs into the next one or past the end
    (ROOT / "skeever_short.srt").write_text("\n".join(f"{i}\n{clock(a)} --> {clock(min(b + 0.3, c))}\n{w}\n" for i, ((a, b), c, w) in enumerate(zip(SAID, after, WORDS), 1)), encoding="utf-8")


if __name__ == "__main__":
    a = sound()
    if FINAL:
        captions()
        if "words" in sys.argv:  # Sound tracks and captions only
            raise SystemExit
    (ROOT / "gray_sound.f32").write_bytes(a.astype("f4").tobytes())
    if FINAL:
        film(FILM, True, 7, "-preset", "slow", "-crf", "17")
        film(ROOT / "skeever_segment.mp4", False, 7, "-preset", "fast", "-crf", "12")
    else:
        film(FILM, True, 0 if TAKE == "gray" else 6, "-crf", "21")
    (ROOT / "gray_sound.f32").unlink()
