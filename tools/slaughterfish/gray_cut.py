"""Put the grey Slaughterfish film together with a stand-in voice and rough underwater sound made here. Free.

Run: python tools/slaughterfish/gray_cut.py          writes pipeline/slaughterfish/slaughterfish_graybox.mp4 from gray/
     python tools/slaughterfish/gray_cut.py sound    the sound only, with its levels
     python tools/slaughterfish/gray_cut.py real 328 766    part of the film from gray_real/ into slaughterfish_real_test.mp4
     python tools/slaughterfish/gray_cut.py tight    without the first jaw close-up, so the bite lands two seconds sooner: slaughterfish_tight.mp4
     python tools/slaughterfish/gray_cut.py tight voice    the same with the recorded narration (voice.py)
     python tools/slaughterfish/gray_cut.py film     the finished film from film/ at 1080 by 1920, tight cut, recorded narration, and its captions: slaughterfish_short.mp4 and .srt
"""

import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfiltfilt

ROOT = Path(__file__).resolve().parents[2] / "pipeline/slaughterfish"
FILM = "film" in sys.argv
TOLD = FILM or "voice" in sys.argv  # The recorded narration in place of the stand-in
BIG = 1.5 if FILM else 1  # Film size against grey size, for the words
FPS, SR, W, H, N, END = 24, 48000, int(720 * BIG), int(1280 * BIG), 60 * 48000, 59.0
CUES = [0.1, 3.5, 8.4, 15.2, 16.5, 21.2, 32.7, 40.7, 52.6]
MISS, BITE, AGAIN, RAMP, SHIFT, LOOSE, FREE, RUSH, CHASE, STILL = 2.45, 15.0, 17.3, 19.3, (23.4, 24.5), 26.6, 29.25, 29.6, 31.9, 38.0  # As in graybox.py
BEATS = [(0, "1  The first miss"), (8, "2  Edging alongside"), (13.6, "3  The bite, full speed"), (15.9, "3  The same bite, slowed"), (20.4, "4  The struggle"), (29.25, "5  Free"), (31.9, "6  The chase, from above"), (38, "7  Only the trail"), (41.8, "8  The second hunter"), (48.8, "9  The third")]
LABELS = [(0.0, 3.2, "Skyrim  ·  Whiterun Hold", 910), (16.0, 19.9, "Strike time from Florida gar", 922), (33.0, 36.4, "Base swim speeds from Skyrim", 922)]  # Nothing sits below 922 (1,383 px at film size), where the Shorts buttons and title go
TIGHT, DROP = FILM or "tight" in sys.argv, (143, 192)  # The frames the tighter opening leaves out (5.96 to 8 s)
SAVED = (DROP[1] - DROP[0]) / FPS if TIGHT else 0
if TIGHT:  # From the third line on, everything is earlier; that line is also read a little faster, as the stand-in is slow
    CUES = [0.1, 3.05, 6.7 if TOLD else 6.95] + [round(q - SAVED, 2) for q in CUES[3:]]
rng = np.random.default_rng(7)


def band(x, low, high):
    return sosfiltfilt(butter(2, (low, high), "bandpass", fs=SR, output="sos"), x, axis=0)


def db(x, level):
    return x * 10 ** (level / 20) / np.sqrt((x**2).mean())


def curve(*keys):
    return np.interp(np.arange(N) / SR, *zip(*keys))[:, None]


SPOKEN = []  # When each line starts and ends, for the captions


def sound():
    noise = rng.normal(size=(N, 2))
    noise = noise * 0.6 + noise.mean(1, keepdims=True)
    swell = curve(*[(q, 0.8 + 0.3 * np.sin(q * 0.8) * np.sin(q * 0.33 + 1)) for q in np.arange(0, 60.5, 0.5)])
    mix = (db(band(noise, 45, 260), -25) + db(band(noise, 260, 900), -40)) * swell
    mix *= curve((0, 1), (11, 1), (13.6, 0.6), (14.95, 0.3), (15.02, 1), (15.85, 1), (15.95, 0.16), (19.3, 0.16), (19.7, 1), (31.9, 1.1), (38, 1.1), (39.3, 0.8), (40, 0.30), (49, 0.34), (58, 0.6), (60, 0.6))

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
    for at in np.arange(8.4, 13.4, 1.05):
        rush(at + rng.uniform(0, 0.15), 1.3, -31, 40, 300, 0.5, rng.uniform(-0.3, 0.3))
    rush(14.08, 0.45, -29, 200, 1300, 0.2, -0.3)
    # The bite as it really is: one crack, over before you know it
    clack(BITE, -9), rush(BITE - 0.03, 0.8, -13, 60, 1500, 0.06), boom(BITE, 0.8, -15)
    # The same bite slowed: everything drops, a long groan up to the jaws, one huge low knock, then the world snaps back
    q = np.arange(int(1.4 * SR)) / SR
    lay(AGAIN - 1.4, np.sin(2 * np.pi * np.cumsum(30 + 16 * (q / 1.4) ** 2) / SR) * (q / 1.4) ** 2, -19)
    rush(AGAIN - 0.75, 0.9, -18, 35, 260, 0.85), clack(AGAIN, -12, 0.30), boom(AGAIN, 2.2, -11, 70, 24)
    for k in range(26):  # Hanging bubbles, ringing far too low
        n = int(0.22 * SR)
        s = np.sin(2 * np.pi * rng.uniform(170, 420) * np.arange(n) / SR) * np.exp(-np.arange(n) / SR * 22)
        lay(AGAIN + 0.15 + rng.uniform(0, 1.8), s, rng.uniform(-46, -36), rng.uniform(-0.6, 0.6))
    rush(RAMP - 0.1, 0.55, -17, 90, 2200, 0.9), rush(RAMP + 0.36, 0.9, -15, 50, 1100, 0.08)
    for at in np.arange(19.9, FREE, 0.24):  # The thrashing, in step with its bursts
        burst = 0.35 + 0.65 * abs(np.sin((at + 9.6) * 1.15)) ** 1.5 if at > 20.4 else 1
        if burst > 0.55:
            rush(at + rng.uniform(-0.03, 0.03), 0.34, -33 + 11 * burst, 45, 620, 0.25, rng.uniform(-0.35, 0.35))
    for at, level in ((SHIFT[0], -27), (LOOSE, -26)):  # Jaws easing open
        n = int(0.5 * SR)
        k = np.arange(n) / SR
        pulse = np.interp(np.cumsum(26 + 18 * k) / SR % 1, (0, 0.05, 0.3, 1), (0, 1, 0, 0))
        lay(at, band(pulse, 120, 700) * np.hanning(n), level)
    clack(SHIFT[1] - 0.04, -17, 0.8), boom(SHIFT[1] - 0.04, 0.6, -22)
    rush(FREE - 0.02, 1.0, -12, 50, 1200, 0.09, -0.2), boom(FREE + 0.05, 1.0, -16, 90, 40), clack(RUSH + 0.46, -19)
    rush(RUSH + 0.25, 1.5, -12, 60, 1500, 0.58), rush(RUSH + 1.3, 1.1, -15, 40, 700, 0.9), clack(CHASE + 1.18, -14)  # Past the lens; the hunter after it; its last snap
    for at in np.arange(CHASE, 39.3, 1 / 4.6):  # Tail strokes, fast, and nothing else
        far = np.interp(at, (CHASE, 37.8, 38.0, 38.85, 39.4), (0, 0, -9, 2, -12))
        rush(at, 0.2, -23 + far, 70, 900, 0.3, 0.2 * (-1) ** int(at * 4.6))
    rush(38.25, 1.4, -14, 60, 1300, 0.42)  # It goes by
    q = np.arange(int((END - 41.4) * SR)) / SR  # Under the quiet, something that never stops rising
    k = q / q[-1]
    lay(41.4, (np.sin(2 * np.pi * np.cumsum(31 + 15 * k**2) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(46.5 + 23 * k**2) / SR)) * (0.10 + k**2.4), -18)
    for at in (43.6, 44.0):
        clack(at, -34, 0.7)
    for at in np.arange(44.4, 48.6, 1.0):
        rush(at, 1.6, -27, 40, 330, 0.5, float(np.interp(at, (44, 46), (0.4, 0))))
    boom(48.6, 2.6, -21, 40, 26)
    for at, level in ((49.4, -25), (52.2, -23), (55.0, -20)):
        rush(at, 2.6, level, 30, 260, 0.5)
    rush(55.6, 3.4, -15, 35, 420, 0.97)
    if TIGHT:
        a, b, n = int(DROP[0] / FPS * SR), int(DROP[1] / FPS * SR), SR // 12
        k = np.linspace(0, np.pi / 2, n)[:, None]
        mix[a : a + n] = mix[a : a + n] * np.cos(k) + mix[b : b + n] * np.sin(k)
        mix = np.concatenate([mix[: a + n], mix[b + n :], np.zeros((b - a, 2))])
    over = END - SAVED
    voice = np.zeros((N, 2))
    ends = 0
    for k, at in enumerate(CUES, 1):
        s = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / (f"voice/{k}.mp3" if TOLD else f"standin/{k}.wav")), "-af", "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse" + (",atempo=1.15" if TIGHT and k == 3 and not TOLD else ""), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")
        assert at >= ends and at + len(s) / SR < over, (k, ends)
        ends = at + len(s) / SR
        SPOKEN.append((at, ends))
        print(f"line {k}: {at:.1f} to {ends:.1f} s")
        i = int(at * SR)
        low = 0.3 if k == 5 else 0.6  # The slowed bite is loud, and its line has to be heard
        mix[i : i + len(s)] *= np.interp(np.arange(len(s)), (0, SR // 5, len(s) - SR // 5, len(s)), (1, low, low, 1))[:, None]
        voice[i : i + len(s)] += s[:, None]
    voice *= 0.13 / np.sqrt((voice[np.abs(voice[:, 0]) > 0.01] ** 2).mean())
    mix = np.tanh((mix * 1.15 + voice) * 1.1) / 1.1
    mix[int(over * SR) :] = 0  # Dead silence on the cut to black
    return mix * min(1, 0.85 / np.abs(mix).max())


LIVE = "real" in sys.argv


def frame(n):
    t = n / FPS
    if t >= END - 1e-6:
        return Image.new("RGB", (W, H)).tobytes()
    im = Image.open(ROOT / f"{'film' if FILM else 'gray_real' if LIVE else 'gray'}/{n + 1:04d}.png").convert("RGB")
    assert im.size == (W, H), n
    if not FILM:
        ImageDraw.Draw(im).text((28, 34), ("REAL FISH, ROUGH SET   " if LIVE else "GREY TEST   ") + [name for at, name in BEATS if at <= t][-1], (235, 235, 235), ImageFont.truetype("arialbd.ttf", 22), stroke_width=2, stroke_fill=(20, 20, 20))
    def words(text, y, k, font, size):
        y, size = y * BIG, int(size * BIG)
        over = Image.new("L", (W, H))
        ImageDraw.Draw(over).text((W / 2, y), text, 255, ImageFont.truetype(font, size), anchor="mm", stroke_width=1)
        soft = Image.new("L", (W, H))
        ImageDraw.Draw(soft).text((W / 2 + BIG, y + 2 * BIG), text, 255, ImageFont.truetype(font, size), anchor="mm", stroke_width=int(4 * BIG))
        im.paste((8, 14, 14), (0, 0), soft.point(lambda q: int(q * k * 0.55)))
        im.paste((245, 238, 220), (0, 0), over.point(lambda q: int(q * k)))

    for a, b, text, y in LABELS:
        k = min(1, max(0, (t - a) / 0.25 + (a == 0)), max(0, (b - t) / 0.4))
        if k > 0:
            words(text, y, k, "georgiai.ttf", 38 if y == 910 else 26)
    if 15.9 <= t < RAMP + 0.4:  # Says plainly that this is slow motion
        real = min(32, max(0, (t - AGAIN) / 20 * 1000 + 32))
        words(f"20× SLOWER  ·  {real:4.1f} ms", 870, 1, "consolab.ttf", 40)
    return im.tobytes()


if __name__ == "__main__":
    a = sound()
    track = ROOT / ("film_sound.f32" if FILM else "tight_sound.f32" if TIGHT else "real_sound.f32" if LIVE else "gray_sound.f32")
    (ROOT / "gray_sound.f32" if LIVE else track).write_bytes(a.astype("f4").tobytes())
    for x, y in zip([0, *CUES], [*CUES, 60]):
        print(f"{x:5.1f}-{y:4.1f} s  loudest moment {20 * np.log10(np.abs(a[int(x * SR) : int(y * SR)]).max()):.0f} dB, average {20 * np.log10(np.sqrt((a[int(x * SR) : int(y * SR)] ** 2).mean())):.0f} dB")
    if "sound" in sys.argv:
        raise SystemExit
    out, first, last = ROOT / "slaughterfish_graybox.mp4", 1, 1440
    if LIVE:
        out, first, last = ROOT / "slaughterfish_real_test.mp4", *map(int, sys.argv[2:4])
        (ROOT / "real_sound.f32").write_bytes(a[int((first - 1) / FPS * SR) : int(last / FPS * SR)].astype("f4").tobytes())
    shown = list(range(first - 1, last))
    if TIGHT:
        out, shown = ROOT / ("slaughterfish_short.mp4" if FILM else "slaughterfish_tight_voice.mp4" if TOLD else "slaughterfish_tight.mp4"), [n for n in shown if not DROP[0] <= n < DROP[1]]
    if FILM:
        from voice import LINES

        clock = lambda q: f"00:00:{int(q):02d},{round(q % 1 * 1000) % 1000:03d}"
        (ROOT / "slaughterfish_short.srt").write_text("\n".join(f"{k}\n{clock(a)} --> {clock(b + 0.25)}\n{text}\n" for k, ((a, b), text) in enumerate(zip(SPOKEN, LINES.values()), 1)), encoding="utf-8")
    run = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(track), "-c:v", "libx264", "-crf", "16" if FILM else "21", "-preset", "slow" if FILM else "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k" if FILM else "160k", "-t", str(len(shown) / FPS), "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    with Pool(6) as pool:
        for b in pool.imap(frame, shown, 8):
            run.stdin.write(b)
    run.stdin.close()
    assert run.wait() == 0
    print("FILM", out)
