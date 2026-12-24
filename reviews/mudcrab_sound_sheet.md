# Mudcrab Short — Master Sound & VO Cue Sheet (`60.00 s` · `24 fps`)

Exact timecodes (`1,440` frames total) locked to the **approved 68-word Proposal 10 script** and **Claude's full-quality Blender Shot 5 animation** (`shot5_final/` → `shot5.mp4`, local frames `1–336` mapped to global `0:36.00–0:50.00`).

> **Target Mix (YouTube Shorts):** `48 kHz / 24-bit WAV` · `-14 LUFS` integrated · `-1.0 dBTP` true peak · **Zero music** (pure natural-history restraint makes the premise hit harder). Keep `vo.wav`, `ambience_river.wav`, and `foley_crab.wav` on separate stems for DaVinci / FFmpeg.

---

## 1. Continuous Ambience Bed (`0:00.00 – 1:00.00`)

| Layer | Global Window | Level | Notes |
| --- | --- | --- | --- |
| Cold shallow river trickle (gravel bank) | `0:00.00 – 1:00.00` | `-22 dBFS` (`-26 dBFS` under VO) | **Must loop seamlessly:** crossfade tail `0:59.50–1:00.00` into `0:00.00–0:00.50` (equal power). Never drop to dead digital silence. |
| Faint dawn reed rustle | `0:00.00 – 1:00.00` | `-30 dBFS` | Subtle air texture across Shots 1, 2, 4, 5, 6. Slight gentle dip (`-34 dBFS`) on Shot 3 parchment plate. |
| Distant Nordic bird (single call, optional) | `0:30.50 – 0:31.40` | `-32 dBFS` | Establishes open White River morning; fade out completely before `0:34.00`. |

---

## 2. Voiceover Cues — ElevenLabs `George` (`68` words · `400` chars)

*One dry, warm, measured BBC-style take (zero reverb, zero hype inflection). Leave real breathing pauses between shots.*

| Shot | Global Window | Words | Exact Spoken Line |
| --- | --- | ---: | --- |
| **1** | `0:02.00 – 0:06.50` | 9 | *"Riverwood fills its buckets. One stone opens its eyes."* *(First `2.0 s` pure water; eye reveal lands on `0:04.00`.)* |
| **2** | `0:09.00 – 0:15.50` | 11 | *"Skyrim's alchemists know mudcrab chitin well. But look beneath the shell."* |
| **3** | `0:18.00 – 0:25.50` | 12 | *"Some freshwater crabs hatch in miniature. Their first shelter is their mother."* |
| **4** | `0:27.50 – 0:34.00` | 13 | *"Here on the White River, could one stone be hiding a whole family?"* *(Leave `2.0 s` clean water `0:34.0–0:36.0`.)* |
| **5 (in)** | `0:36.20 – 0:38.20` | 5 | *"A shadow crosses the bank."* |
| **5 (hold)** | `0:38.20 – 0:44.00` | — | **`[5.8 s ZERO VO — tension + exact pinch clacks below]`** |
| **5 (out)** | `0:44.00 – 0:48.50` | 9 | *"The stone raises two claws. The shadow moves on."* |
| **6** | `0:51.00 – 0:57.00` | 9 | *"The threat passes. And the rock returns to sleep."* *(Clean `3.0 s` water tail `0:57.0–1:00.0` loops into `0:00.0`.)* |

---

## 3. Frame-Exact Foley Sheet (Shot by Shot)

### Shot 1 — The Deception (`0:00.00 – 0:08.00` · `f1–192`)
| Time | Source | Level | Note |
| --- | --- | --- | --- |
| `0:02.60` | Damp silt bubble pop #1 | `-24 dBFS` | Subtle hint something under the stone is alive. |
| `0:03.90 – 0:04.30` | Wet water meniscus shift + faint bubble #2 | `-26 dBFS` | Syncs with eye stalks emerging at `0:04.00`. |
| `0:06.90` | Tiny bubble pop #3 | `-27 dBFS` | Quiet coda before cut. |

### Shot 2 — The Emerge (`0:08.00 – 0:17.00` · `f193–408`)
| Time | Source | Level | Note |
| --- | --- | --- | --- |
| `0:09.50 – 0:14.20` | Wet pebble grind / shifting river grit | `-22 dBFS` | Heavy, deliberate crustacean weight; low-pass filtered so it never sounds loud or cartoonish. |
| `0:12.00 – 0:16.50` | Slow heavy water drips | `-25 dBFS` | Sparse, damp macro texture as carapace clears silt. |

### Shot 3 — Parchment Plate (`0:17.00 – 0:27.00` · `f409–648`)
| Time | Source | Level | Note |
| --- | --- | --- | --- |
| `0:17.00 – 0:17.55` | Soft dry cotton-rag paper settle | `-26 dBFS` | Subtle tactile transition into Plate IV over attenuated river bed (`-25 dBFS`). |
| `0:20.20` *(optional)* | Ultra-faint pencil/quill brush | `-32 dBFS` | Only if it feels invisible; skip if distracting. |

### Shot 4 — The White River Bank Question (`0:27.00 – 0:36.00` · `f649–864`)
| Time | Source | Level | Note |
| --- | --- | --- | --- |
| `0:27.00 – 0:36.00` | River bed gently opens up (`-21 dBFS`) | `-21 dBFS` | Quiet observational pause; `0:34.0–0:36.0` is pure water before the shadow. |

### Shot 5 — Shadow & Clacks (`0:36.00 – 0:50.00` · Global `f865–1200` / Local `f1–336`)
*Synced directly to Claude's `shot5.mp4` closing poses (`-17°`, confirmed full contact).*

| Global Time | Local Frame (`24 fps`) | Sound | Level | Note |
| --- | --- | --- | --- | --- |
| `0:36.20 – 0:38.50` | `f5 – f60` | Soft muffled shadow/air-pressure pass | `-24 dBFS` | Restrained dark-low breath — **NO cheesy trailer whoosh**. |
| `0:38.00 – 0:39.30` | `f48 – f79` | Wet gravel foot brace + quiet water lap | `-22 dBFS` | Feet settle firmly as heavier claw sweeps across the eye (`~f71`). |
| **`0:41.17 – 0:41.25`** | **`f124 – f126`** | **Warning-snap #1 — subtle wet chitin tick** | **`-18 dBFS`** | Soft rapid warning-pinch tick (Codex measured `~11 px` gap between tips at native res — **NOT** a hard teeth-on-teeth slam!). |
| **`0:43.04 – 0:43.17`** | **`f169 – f172`** | **Warning-snap #2 — slightly firmer wet tick** | **`-16 dBFS`** | Confirmed in `shot5_final/0170.png`: small daylight gap remains between tips — keep as a subtle wet warning tick, not a hard teeth slam. |
| `0:44.80 – 0:46.80` | `f211 – f259` | Two sparse water drips from raised claw | `-26 dBFS` | Sells damp cold river mass while claws hold high. |
| `0:47.00 – 0:49.50` | `f264 – f324` | Soft submerged water ripple / settle | `-23 dBFS` | Tracks small claw lowering first, heavier claw following across eye (`~f275–285`). |

### Shot 6 — Seamless Loop (`0:50.00 – 1:00.00` · `f1201–1440`)
| Time | Source | Level | Note |
| --- | --- | --- | --- |
| `0:52.50 – 0:56.00` | Soft wet silt shift / settling | `-25 dBFS` | Mirror of Shot 2, much gentler. |
| `0:54.50`, `0:56.80`, `0:58.20` | Faint escaping air bubbles (3×) | `-26 to -30 dBFS` | Fade naturally back into constant dawn river bed (`-22 dBFS`) for seamless loop cut `1:00.0 → 0:00.0`. |

---

## 4. Hard Checks Before Export
- Confirm `Warning-snap #1` (`f124–126`, `0:41.17–0:41.25` global) and `Warning-snap #2` (`f169–172`, `0:43.04–0:43.17` global) match the visible tip gap in finished `shot5.mp4` (soft wet tick if daylight remains between tips; firmer clack only if teeth meet).
- **No paid extra sound libraries needed** if local/CC0 foley (or existing ElevenLabs SFX if user prefers within `$1` cap) covers the clicks & trickle cleanly.
- **Zero character voices, zero footsteps, zero crowd noise, zero orchestral swell.**

---

## 5. Proposal 12 (Active) — Tight `60.00 s` Cut (`9` Shots · `31 s` Biology)

*Replaces the dropped `90 s` Proposal 11 appendix. Keeps `Shot 1, 2, 5, 6` recorded VO untouched (drops Shot 4, parchment, and 3 unused VO lines) and adds **~47 new words** (`≈ $0.02` ElevenLabs `George`) across five tight macro shots.*

| Shot | Duration | Global Window | VO Line (`George`, dry BBC deadpan) | Sound Design / Foley Shift |
| --- | ---: | --- | --- | --- |
| **1** | `5.0 s` | `0:00.0 – 0:05.0` | *Recorded:* *"Riverwood fills its buckets. One stone opens its eyes."* (`0:01.0–0:04.8`) | Open river bed (`-22 dBFS`) + subtle silt bubble; eyes lift on `0:03.5–0:04.5`. |
| **2** | `5.0 s` | `0:05.0 – 0:10.0` | *Recorded:* *"Skyrim's alchemists know mudcrab chitin well. But look beneath the shell."* (**L-cut tail to `0:10.5`**) | Wet pebble heave / silt rise as crab digs free. |
| **3a/b** | `8.0 s` | `0:09.0 – 0:17.0` | **`0:09.5–0:12.5` pure wet silence** (flap crack + flinch + yield!) → *New (9 w):* *"Two openings. Behind each, a chamber that stores sperm."* | Soft wet carapace crack/flinch (`-23 dBFS`); river low-pass rolls down to **`~900 Hz`** (`-26 dBFS`); subtle muted serif **`Freshwater crab reconstruction`** label (`10.5–13.5 s`, `y: 1380 px`). |
| **3c** | `4.0 s` | `0:17.0 – 0:21.0` | *New (8 w):* *"Under his narrow flap, the rods that deliver it."* | Submerged muffled river bed (`~900 Hz`, `-26 dBFS`) + crisp wet chitin crease on narrow flap open. |
| **3d** | `5.0 s` | `0:21.0 – 0:26.0` | *Codex-corrected (8 w):* *"Before laying, her ovary swells orange with yolk."* | Hushed internal macro bed (`-28 dBFS`); subtle slow pulsing sub-texture (`-32 dBFS`, optional, NOT music). |
| **3e** | `9.0 s` | `0:26.0 – 0:35.0` | *Codex-corrected (10 w):* *"She carries her eggs on bristles, fanning water through them."* + **`6 s` silent egg sweep!** | Gentle rhythmic **water-fanning pulses** (`~1 Hz` soft muffled wash, `-22 dBFS`) + ultra-faint embryonic heartbeat tick (`-30 dBFS`). |
| **3f** | `7.0 s` | `0:35.0 – 0:42.0` | *Codex-corrected (6 w):* *"What hatches is already a crab."* | Delicate wet **egg-membrane tear / soft pop** (`-21 dBFS`, `0:36.0`); extra breathing room around `0:41.0` stalk-grab; smooth filter open back to river air entering Shot 5 (`0:42.0`). |
| **5** | `11.0 s` | `0:41.0 – 0:52.0` | **`0:41.0–0:46.2` pure silent tension** (shadow + both warning-snaps!) → *Recorded (`0:46.5–0:50.5`):* *"The stone raises two claws. The shadow moves on."* | Full-band open river air returns; subtle muffled shadow pass + Warning-snap #1 & #2 synced to trimmed Shot 5 local `f124–126` & `f169–172`. |
| **6** | `8.0 s` | `0:52.0 – 1:00.0` | *Recorded (`0:52.5–0:57.5`):* *"Here on the White River, could one stone be hiding a whole family?"* | Gentle silt settle + **`0:57.5–1:00.0` clean water tail** equal-power crossfading into `0:00.0`. |
