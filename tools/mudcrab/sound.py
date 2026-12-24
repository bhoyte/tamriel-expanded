"""Make the river, the crab's sounds and the mix in code. No recordings are downloaded or bought.

Run: python tools/mudcrab/sound.py      needs the voice files from voice.py
Writes vo.wav, ambience_river.wav, foley_crab.wav and mix.wav (48 kHz, 24-bit) to pipeline/mudcrab/sound/.
Times come from cut.py and follow the movements in crab_shot.py and brood.py.
"""

import subprocess

import numpy as np
from scipy.signal import butter, fftconvolve, sosfiltfilt

from cut import CUT, ROOT, START, VOICE, at as when, source

OUT, SR, LONG = ROOT / "sound", 48000, 60
N = SR * LONG
rng = np.random.default_rng(4)


def level(db):
    return 10 ** (db / 20)


def band(x, low, high, order=2):
    return sosfiltfilt(butter(order, (low, high), "bandpass", fs=SR, output="sos"), x, axis=0)


def around(low, high, slope=0.0):
    """Stereo noise that joins up with itself after 60 seconds."""
    f = np.fft.rfftfreq(N, 1 / SR)
    shape = np.where((f > low) & (f < high), (np.maximum(f, low) / low) ** slope, 0)
    out = [np.fft.irfft(shape * np.exp(1j * rng.uniform(0, 6.283, len(f))), N) for _ in range(2)]
    x = np.stack(out, 1)
    return x / np.sqrt((x**2).mean())


def slow(fastest, depth):
    """A gentle swell that also joins up after 60 seconds."""
    t = np.arange(N) / N
    x = sum(np.sin(2 * np.pi * (k * t + rng.uniform())) / k**0.5 for k in range(1, int(fastest * LONG)))
    return 1 + depth * x / np.abs(x).max()


def put(track, at, sound, db, pan=0.0):
    """Add a mono sound at a time, peak level in dB; past the end it wraps to the start."""
    s = sound / max(np.abs(sound).max(), 1e-9) * level(db)
    i = (int(at * SR) + np.arange(len(s))) % N
    track[i, 0] += s * np.sqrt((1 - pan) / 2) * 1.414
    track[i, 1] += s * np.sqrt((1 + pan) / 2) * 1.414


def bubble(pitch, seconds=0.05, rise=0.25):
    t = np.arange(int(seconds * 4 * SR)) / SR
    return np.sin(2 * np.pi * pitch * (t + rise * t**2 / (2 * seconds))) * np.exp(-t / seconds * 1.6) * np.minimum(t / 0.0015, 1)


def swell(seconds, low, high, peak=0.4):
    n = int(seconds * SR)
    t = np.linspace(0, 1, n)
    shape = np.where(t < peak, t / peak, (1 - t) / (1 - peak))
    return band(rng.normal(size=n), low, high) * np.sin(shape * np.pi / 2) ** 2


def grit(seconds, grains):
    """Wet gravel shifting: many tiny knocks under a dull rub."""
    x = 0.22 * swell(seconds, 180, 900, 0.5)
    for _ in range(grains):
        k = bubble(rng.uniform(500, 2300), rng.uniform(0.002, 0.007), 0) * rng.uniform(0.1, 1) ** 2
        i = int(np.clip(rng.normal(0.5, 0.2), 0, 0.9) * len(x))
        k = k[: len(x) - i]
        x[i : i + len(k)] += k
    return band(x, 120, 2600)


def tick(seconds=0.035):
    """A wet, light pinch. The tips never quite meet, so it is not a hard clack."""
    t = np.arange(int(0.12 * SR)) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1450, 1, 0.006), (2380, 0.7, 0.004), (3900, 0.35, 0.0025)))
    return x + 0.5 * band(rng.normal(size=len(t)), 900, 5200) * np.exp(-t / (seconds / 4))


def drip():
    return np.concatenate([bubble(rng.uniform(900, 1300), 0.012, 0.6), np.zeros(int(0.02 * SR)), 0.5 * bubble(rng.uniform(600, 850), 0.02, 0.9)])


river = 0.8 * around(180, 900, -0.7) * slow(0.5, 0.25)[:, None] + 0.45 * around(900, 5200, -0.9) * slow(1.2, 0.35)[:, None]
for _ in range(2600):  # The trickle itself
    s = bubble(np.exp(rng.normal(6.75, 0.42)), rng.uniform(0.008, 0.035), rng.uniform(0.1, 0.7))
    put(river, rng.uniform(0, LONG), s, rng.normal(-8, 6), rng.uniform(-0.8, 0.8))
river *= level(-30) / np.sqrt((river**2).mean())
river += around(2500, 8000, -1.2) * slow(0.25, 0.9)[:, None] * level(-45)  # Reeds

# Under her, and inside her, the river turns dull and close
below = np.zeros(N)
below[int(when("brood_door", 3.5) * SR) : int(START["shot5"] * SR)] = 1
k = np.hanning(int(1.2 * SR))
below = fftconvolve(np.pad(below, len(k), mode="edge"), k / k.sum(), "same")[len(k) : -len(k)][:, None]
river = river * (1 - below) + below * 0.95 * sosfiltfilt(butter(2, 800, "lowpass", fs=SR, output="sos"), river, axis=0)

foley = np.zeros((N, 2))
heard = {n: (source(n, 0), source(n, s)) for n, s, _ in CUT}


def cue(shot, local, sound, db, pan=0.0):
    """Place a sound at a moment of a shot, if the cut still shows that moment."""
    if heard[shot][0] <= local < heard[shot][1]:
        put(foley, when(shot, local), sound, db, pan)


def tear():
    """A wet skin giving way: small soft pops over a slick rub."""
    x = 0.35 * swell(0.9, 700, 4200, 0.3)
    for _ in range(16):
        p = bubble(rng.uniform(420, 1500), rng.uniform(0.004, 0.014), 0.8) * rng.uniform(0.3, 1)
        i = int(rng.uniform(0, 0.75) * len(x))
        p = p[: len(x) - i]
        x[i : i + len(p)] += p
    return x


for local, pitch, db in ((2.6, 620, -30), (3.88, 540, -28), (4.33, 700, -30)):
    cue("shot1", local, bubble(pitch, 0.03, 0.9), db, 0.05)
for local, long_, db in ((1.4, 0.9, -25), (2.9, 1.0, -23), (4.5, 1.1, -21), (6.2, 1.0, -24)):
    cue("shot2", local, grit(long_, 46), db, rng.uniform(-0.15, 0.15))
for local in (3.9, 4.4, 5.7, 6.1):
    cue("shot2", local, drip(), rng.uniform(-33, -28), rng.uniform(-0.4, 0.4))
cue("shot2", 4.7, swell(1.0, 250, 1300), -30)
for local, long_, low, high, db in ((0.5, 0.8, 160, 1500, -23), (1.3, 0.5, 160, 1500, -26), (2.5, 2.0, 120, 1100, -22)):
    cue("brood_door", local, swell(long_, low, high, 0.35), db, 0.05)  # Her flap: a crack, the flinch, then it gives
cue("brood_door", 0.62, bubble(310, 0.03, 0.5), -25), cue("brood_door", 1.8, tick(), -27, 0.05), cue("brood_door", 2.9, grit(0.9, 20), -30, 0.2)
cue("brood_male", 0.1, swell(1.6, 140, 1200, 0.4), -24), cue("brood_male", 1.75, bubble(260, 0.03, 0.4), -28)
for n in range(3):  # Inside her: a slow, soft squeeze
    cue("brood_ovary", 0.2 + n * 1.6, swell(1.3, 45, 190, 0.45), -25)
for n in range(9):  # Water fanned through the eggs, and many small hearts
    cue("brood_sweep", 0.1 + n * 0.98, swell(0.9, 150, 780, 0.4), -26 if n else -23, 0.25 * (-1) ** n)
for n in range(18):
    cue("brood_sweep", 2.0 + n / 2.6, bubble(85, 0.035, 0), -28)
for local, db in ((0.55, -33), (0.85, -32), (1.2, -31)):
    cue("brood_hatch", local, tick(), db, 0.05)
cue("brood_hatch", 1.65, tear(), -20), cue("brood_hatch", 2.9, tear(), -26, 0.1), cue("brood_hatch", 4.2, swell(0.8, 400, 2200), -30), cue("brood_hatch", 5.9, tick(), -30, 0.25)
cue("shot5", 2.0, grit(1.1, 46), -25)
for local in (4.2, 8.9, 10.3):
    cue("shot5", local, drip(), rng.uniform(-33, -28), rng.uniform(-0.4, 0.4))
put(foley, START["shot5"] + 0.05, swell(2.4, 45, 170, 0.6), -24)  # The shadow: a dull change in the air
cue("shot5", 10.2, swell(2.4, 45, 150, 0.4), -29)
cue("shot5", 5.10, tick(), -10, 0.12), cue("shot5", 7.00, tick(), -8, 0.12)
for local, long_, db in ((2.1, 1.1, -28), (3.8, 1.2, -29), (5.2, 1.4, -31)):
    cue("shot6", local, grit(long_, 46), db, rng.uniform(-0.15, 0.15))
for local, pitch, db in ((4.5, 560, -30), (7.4, 690, -31), (8.2, 780, -34)):
    cue("shot6", local, bubble(pitch, 0.03, 0.9), db, 0.05)

voice, duck = np.zeros((N, 2)), np.ones(N)
for name, (at, _) in VOICE.items():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / f"voice/{name}.mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    s = np.frombuffer(raw, "f4").astype(float)
    i = int(at * SR)
    voice[i : i + len(s)] += s[:, None]
    duck[max(0, i - SR // 4) : i + len(s)] = level(-4)
k = np.hanning(SR // 3)
duck = fftconvolve(np.pad(duck, len(k), mode="edge"), k / k.sum(), "same")[len(k) : -len(k)]
voice *= level(-18) / np.sqrt((voice[np.abs(voice[:, 0]) > 0.01] ** 2).mean())
OUT.mkdir(exist_ok=True)


def save(name, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", str(OUT / name)], input=x.astype("f4").tobytes(), check=True)


mix = voice + river * duck[:, None] + foley
save("vo.wav", voice)
save("ambience_river.wav", river)
save("foley_crab.wav", foley)
save("raw.wav", mix)
said = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(OUT / "raw.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
loud = float(said.rsplit("I:", 1)[1].split("LUFS")[0])
gain = -14 - loud
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "raw.wav"), "-af", f"volume={gain}dB,aresample=192000,alimiter=limit=0.85:level=false:attack=3:release=60,aresample=48000", "-c:a", "pcm_s24le", str(OUT / "mix.wav")], check=True)
(OUT / "raw.wav").unlink()
print("SOUND raw", loud, "LUFS, gain", round(gain, 1), "dB; join step", round(float(np.abs(mix[0] - mix[-1]).max()), 4))
