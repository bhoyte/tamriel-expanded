"""Put the grey Slaughterfish film together with a stand-in voice and rough underwater sound made here. Free.

Run: python tools/slaughterfish/gray_cut.py          writes pipeline/slaughterfish/slaughterfish_graybox.mp4 from gray/
     python tools/slaughterfish/gray_cut.py sound    the sound only, with its levels
"""

import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parents[2] / "pipeline/slaughterfish"
FPS, SR, W, H, N, END = 24, 48000, 720, 1280, 60 * 48000, 59.2
CUES = [2.0, 9.0, 19.5, 29.0, 41.5, 47.2, 51.5]
MISS, HIT, SHIFT, LOOSE, CLEAR = 1.2, 23.55, (33.0, 34.1), 41.7, 44.35  # As in graybox.py
BEATS = [(0, "1  The first miss"), (8, "2  Edging alongside"), (19, "3  The sideways snap"), (28, "4  Rival or meal?"), (41, "5  The escape"), (46.6, "6  Clear water"), (55.9, "6  The third fish")]
LABEL = 21.7, 25.2, "Strike reconstructed from Florida gar"
rng = np.random.default_rng(7)


def band(x, low, high):
    return sosfiltfilt(butter(2, (low, high), "bandpass", fs=SR, output="sos"), x, axis=0)


def db(x, level):
    return x * 10 ** (level / 20) / np.sqrt((x**2).mean())


def curve(*keys):
    return np.interp(np.arange(N) / SR, *zip(*keys))[:, None]


def sound():
    noise = rng.normal(size=(N, 2))
    noise = noise * 0.6 + noise.mean(1, keepdims=True)
    swell = curve(*[(q, 0.8 + 0.3 * np.sin(q * 0.8) * np.sin(q * 0.33 + 1)) for q in np.arange(0, 60.5, 0.5)])
    mix = (db(band(noise, 45, 260), -25) + db(band(noise, 260, 900), -40)) * swell
    mix *= curve((0, 1), (19, 1), (21.4, 0.55), (23.4, 0.35), (23.6, 1), (28, 1), (44, 1), (47, 0.7), (56, 0.6), (60, 0.6))

    def lay(at, s, level, pan=0.0):
        i = int(at * SR)
        s = db(s, level)[: N - i, None] * np.array([1 - pan, 1 + pan])
        mix[i : i + len(s)] += s

    def rush(at, long, level, low=60, high=900, peak=0.25, pan=0.0):  # A body of water shoved aside
        n = int(long * SR)
        k = np.arange(n) / n
        lay(at, band(rng.normal(size=n), low, high) * np.where(k < peak, (k / peak) ** 2, np.exp(-(k - peak) * 5)), level, pan)

    def clack(at, level, deep=1.0):  # Jaws shutting: a hard knock with a low body to it
        q = np.arange(SR // 3) / SR
        s = sum(a * np.sin(2 * np.pi * f * deep * q) * np.exp(-q * d) for f, a, d in ((210, 1, 32), (470, 0.7, 48), (980, 0.5, 80), (1650, 0.25, 120)))
        s[: SR // 60] += band(rng.normal(size=SR), 500, 3000)[: SR // 60] * 0.9 * np.exp(-np.arange(SR // 60) / 180)
        lay(at, s, level)

    def boom(at, long, level, start=74, stop=34):
        q = np.arange(int(long * SR)) / SR
        lay(at, np.sin(2 * np.pi * np.cumsum(stop + (start - stop) * np.exp(-q * 5)) / SR) * np.exp(-q * 3.2 / long) * np.clip(q * 200, 0, 1), level)

    rush(MISS - 0.06, 1.1, -13, 50, 1100, 0.10, 0.2), boom(MISS, 1.0, -16), clack(MISS + 0.11, -14), rush(MISS + 0.25, 1.8, -24, 80, 1400, 0.2, -0.3)
    for at in np.arange(8.4, 18.8, 1.05):
        rush(at + rng.uniform(0, 0.15), 1.3, -31, 40, 300, 0.5, rng.uniform(-0.3, 0.3))
    rush(19.68, 0.45, -29, 200, 1300, 0.2, -0.3)
    q = np.arange(int(2.0 * SR)) / SR  # The held breath before the snap
    lay(HIT - 2.0, np.sin(2 * np.pi * np.cumsum(38 + 14 * (q / 2) ** 2) / SR) * (q / 2) ** 2.5, -23)
    rush(HIT - 0.62, 0.75, -17, 40, 500, 0.85), clack(HIT, -12, 0.45), boom(HIT, 2.4, -13, 88, 30), rush(HIT + 0.05, 2.4, -20, 40, 380, 0.15)
    for at in np.arange(25.9, CLEAR, 0.24):  # The thrashing, in step with its bursts
        burst = 0.35 + 0.65 * abs(np.sin(at * 1.15)) ** 1.5 if at > 28 else 1
        if burst > 0.55:
            rush(at + rng.uniform(-0.03, 0.03), 0.34, -33 + 11 * burst, 45, 620, 0.25, rng.uniform(-0.35, 0.35))
    for at, level in ((SHIFT[0], -27), (LOOSE, -26)):  # Jaws easing open
        n = int(0.5 * SR)
        k = np.arange(n) / SR
        pulse = np.interp(np.cumsum(26 + 18 * k) / SR % 1, (0, 0.05, 0.3, 1), (0, 1, 0, 0))
        lay(at, band(pulse, 120, 700) * np.hanning(n), level)
    clack(SHIFT[1] - 0.04, -17, 0.8), boom(SHIFT[1] - 0.04, 0.6, -22)
    rush(CLEAR - 0.02, 1.7, -12, 50, 1200, 0.09, -0.2), boom(CLEAR + 0.05, 1.1, -16, 90, 40), clack(CLEAR + 0.62, -20), rush(CLEAR + 0.7, 2.6, -25, 60, 700, 0.15, 0.3)
    q = np.arange(int((END - 55.9) * SR)) / SR  # The third one comes in under everything, then nothing
    k = q / q[-1]
    lay(55.9, (np.sin(2 * np.pi * np.cumsum(33 + 17 * k**2) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(49.5 + 26 * k**2) / SR)) * k**2.2, -17)
    rush(56.1, 3.05, -24, 40, 420, 0.95, 0.4)
    voice = np.zeros((N, 2))
    ends = 0
    for k, at in enumerate(CUES, 1):
        s = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / f"standin/{k}.wav"), "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")
        assert at >= ends and at + len(s) / SR < END, k
        ends = at + len(s) / SR
        print(f"line {k}: {at:.1f} to {ends:.1f} s")
        i = int(at * SR)
        mix[i : i + len(s)] *= np.interp(np.arange(len(s)), (0, SR // 5, len(s) - SR // 5, len(s)), (1, 0.6, 0.6, 1))[:, None]
        voice[i : i + len(s)] += s[:, None]
    voice *= 0.13 / np.sqrt((voice[np.abs(voice[:, 0]) > 0.01] ** 2).mean())
    mix = np.tanh((mix * 1.15 + voice) * 1.1) / 1.1
    mix[int(END * SR) :] = 0  # Dead silence on the cut to black
    return mix * min(1, 0.85 / np.abs(mix).max())


def frame(n):
    t = n / FPS
    if t >= END - 1e-6:
        return Image.new("RGB", (W, H)).tobytes()
    im = Image.open(ROOT / f"gray/{n + 1:04d}.png").convert("RGB")
    assert im.size == (W, H), n
    ImageDraw.Draw(im).text((28, 34), "GREY TEST   " + [name for at, name in BEATS if at <= t][-1], (235, 235, 235), ImageFont.truetype("arialbd.ttf", 22), stroke_width=2, stroke_fill=(20, 20, 20))
    k = min(1, max(0, (t - LABEL[0]) / 0.4), max(0, (LABEL[1] - t) / 0.4))
    if k > 0:
        over = Image.new("L", (W, H))
        ImageDraw.Draw(over).text((W / 2, 1000), LABEL[2], 255, ImageFont.truetype("georgiai.ttf", 30), anchor="mm", stroke_width=1)
        im.paste((245, 238, 220), (0, 0), over.point(lambda q: int(q * k)))
    return im.tobytes()


if __name__ == "__main__":
    a = sound()
    (ROOT / "gray_sound.f32").write_bytes(a.astype("f4").tobytes())
    for x, y in zip([0, *CUES], [*CUES, 60]):
        print(f"{x:5.1f}-{y:4.1f} s  loudest moment {20 * np.log10(np.abs(a[int(x * SR) : int(y * SR)]).max()):.0f} dB, average {20 * np.log10(np.sqrt((a[int(x * SR) : int(y * SR)] ** 2).mean())):.0f} dB")
    if "sound" in sys.argv:
        raise SystemExit
    out = ROOT / "slaughterfish_graybox.mp4"
    run = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(ROOT / "gray_sound.f32"), "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-t", "60", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    with Pool(6) as pool:
        for b in pool.imap(frame, range(1440), 8):
            run.stdin.write(b)
    run.stdin.close()
    assert run.wait() == 0
    print("FILM", out)
