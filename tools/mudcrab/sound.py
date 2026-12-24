"""Make the river, the crab's sounds and the mix in code. No recordings are downloaded or bought.

Run: python tools/mudcrab/sound.py      needs the voice files from voice.py
Writes vo.wav, ambience_river.wav, foley_crab.wav and mix.wav (48 kHz, 24-bit) to pipeline/mudcrab/sound/.
Times follow reviews/mudcrab_sound_sheet.md and the movements in crab_shot.py.
"""

import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfiltfilt

ROOT = Path(__file__).resolve().parents[2] / "pipeline/mudcrab"
OUT, SR, LONG = ROOT / "sound", 48000, 60
N = SR * LONG
rng = np.random.default_rng(4)
VOICE = {"1": 2.0, "2": 9.3, "3": 18.6, "4": 28.2, "5a": 36.4, "5b": 44.3, "6": 51.6}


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

foley = np.zeros((N, 2))
for at, pitch, db in ((2.6, 620, -30), (3.88, 540, -28), (4.33, 700, -30), (6.9, 760, -33), (54.5, 560, -30), (57.4, 690, -31), (58.2, 780, -34)):
    put(foley, at, bubble(pitch, 0.03, 0.9), db, 0.05)
for at, long, db in ((9.4, 0.9, -25), (10.9, 1.0, -23), (12.5, 1.1, -21), (14.2, 1.0, -24), (38.0, 1.1, -25), (51.2, 1.0, -28), (52.5, 1.1, -28), (53.8, 1.2, -29), (55.2, 1.4, -31)):
    put(foley, at, grit(long, 46), db, rng.uniform(-0.15, 0.15))
for at in (10.4, 11.9, 12.4, 13.7, 14.1, 15.3, 16.2, 40.2, 44.9, 46.3):
    put(foley, at, drip(), rng.uniform(-33, -28), rng.uniform(-0.4, 0.4))
for at, long, db in ((9.6, 1.0, -31), (12.7, 1.0, -30), (28.0, 0.7, -32), (31.4, 0.8, -32), (47.0, 1.3, -30), (48.3, 1.2, -30)):
    put(foley, at, swell(long, 250, 1300), db)
put(foley, 17.0, swell(0.55, 1200, 6500, 0.25), -34)  # Paper
put(foley, 36.2, swell(2.4, 45, 170, 0.6), -24)  # The shadow: a dull change in the air
put(foley, 46.2, swell(2.4, 45, 150, 0.4), -29)
put(foley, 41.10, tick(), -10, 0.12)
put(foley, 43.00, tick(), -8, 0.12)

voice, duck = np.zeros((N, 2)), np.ones(N)
for name, at in VOICE.items():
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
