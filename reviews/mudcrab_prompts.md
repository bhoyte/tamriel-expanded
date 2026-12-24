# Mudcrab Short · Optical Prompts, Safe Zones & Audio Cue Sheet

Companion to [mudcrab_plan.md](mudcrab_plan.md) and [mudcrab_short_brief.md](mudcrab_short_brief.md).  
Zero paid calls made by Gemini — **Claude executes all paid API calls** and logs each in `pipeline/mudcrab/spend.jsonl`.

---

## 1. Shared `LOOK_BBC_WILDLIFE` Suffix (Observable Optics Only)

Append this block to every Higgsfield I2V prompt (never use camera brand buzzwords or "cinematic"):

> *"Flat diffused overcast dawn light, muted Nordic olive-slate river tones, wet specular highlights on damp chitin and cobbles, subtle capillary wetness along the waterline. Natural telephoto shallow depth of field with creamy background bokeh, soft out-of-focus foreground river reeds swaying gently along the frame edges, slow subtle tripod breathing, fine 35mm film grain. Zero glowing magic, zero neon green, zero fast camera cuts, zero people, zero text."*

**Anatomy lock appended to every crab shot:**
> *"Strictly six visible walking legs total (three per side) and two front crusher claws (slightly heavier right claw). Keep carapace mottling, mossy silt patches, limb count, and eye sockets identical to the start frame — do not grow extra legs, morph claws, or slide feet across gravel."*

---

## 2. YouTube Shorts `9:16` Safe Zone (`1080 × 1920`)

- **Top clear margin:** `0 – 270 px` (`14%`) — avoid captions/focal eyes.
- **Bottom clear margin:** `1500 – 1920 px` (`22%`) — Shorts title, handle, and audio bar live here.
- **Right clear margin:** `930 – 1080 px` (`14%`) — Like / Comment / Share icons live here.
- **Hero action box:** `x: 60 – 900 px`, `y: 300 – 1460 px`.

---

## 3. Shot-by-Shot Higgsfield & Blender Specs

### Shot 5A & 5B — Standoff Climax (`0:36–0:50`, `14 s` split into `7 s + 7 s` · **TEST FIRST**)
- **Model:** Higgsfield Kling O3 Image-to-Video (silent, `1080×1920`, `9:16`), starting from Claude's `blockout_hero` final Cycles plate of our cleaned Meshy hero crab.
- **Pass gate (Codex + Gemini QC before paying for any other clip):**
  1. Foreclaw passes cleanly in front of one eye stalk and returns to rest.
  2. Leg count stays **6 walking legs + 2 claws** on every frame (check frames at 0 s, 2 s, 4 s, 6 s).
  3. Dorsal shell markings and moss patches do **not** drift, shimmer, or vanish.
  4. Feet stay planted on the wet gravel without sliding or teleporting.
- **Prompt 5A (`0:36–0:43`, 7 s — Shadow & Threat Raise):**
  > *"Low waterline angle looking slightly upward at the mossy freshwater river crab in wet gravel shallows. A soft, broad dark shadow slowly drifts across the gravel from off-screen right. The crab braces its six walking legs firmly on the wet stones and slowly raises both heavy front crusher claws up into the pale overcast sky band, opening the slightly larger right claw wide in a tense threat posture. One claw sweeps slowly across in front of its right eye stalk as cold river ripples drift past. Tiny droplets fall from the raised claw."* + `[LOOK_BBC_WILDLIFE]` + `[Anatomy lock]`
- **Prompt 5B (`0:43–0:50`, 7 s — Hold, Snap & Lower):**
  > *"Same low waterline angle looking upward at the mossy river crab holding both crusher claws raised against the pale overcast sky. It snaps the larger right claw shut once with a sharp, heavy jolt that vibrates water droplets off its shell, holds steady for two seconds as the off-screen shadow retreats slowly across the wet gravel, then lowers both claws gently back to resting height in front of its eyes. Water keeps flowing steadily behind it."* + `[LOOK_BBC_WILDLIFE]` + `[Anatomy lock]`

### Shot 1 — The Deception (`0:00–0:08`, `8 s` · Locked Camera)
- **Model:** Higgsfield Kling O3 I2V (silent, `1080×1920`), **exact locked start frame** = Claude's final `blockout_locked` Cycles plate (crab buried, eyes retracted).
- **Prompt:**
  > *"Completely locked stationary camera looking discreetly through soft blurred river reeds at a mossy boulder-like crab resting half-submerged at the river's edge. For the first three seconds, nothing on the stone moves while steady overcast dawn river ripples flow left-to-right and a couple of tiny mud bubbles pop beside it. At four seconds, two small dark eye stalks slowly emerge upward from shallow recessed sockets on the front rim of the mossy shell, glistening wetly and pausing alertly while water continues flowing past."* + `[LOOK_BBC_WILDLIFE]` + `[Anatomy lock]`

### Shot 2 — The Emerge (`0:08–0:17`, `9 s`)
- **Model:** Higgsfield Kling O3 I2V (silent, `1080×1920`), tight `f/2.0` macro start frame of the crab half-buried in wet silt.
- **Prompt:**
  > *"Tight waterline macro with a very slow, subtle push-in as the camouflaged freshwater crab shifts upward and steps forward a few centimetres out of dark river silt. Heavy wet grit and thin mud ribbons slide slowly off its ridged mossy carapace plates as its six walking legs plant firmly on dark wet pebbles. No rushing, heavy deliberate crustacean weight, steady cold water trickling around its lower rim."* + `[LOOK_BBC_WILDLIFE]` + `[Anatomy lock]`

### Shot 3 — Naturalist Parchment Cutaway (`0:17–0:27`, `10 s` · `$0` Local)
- **Produced by Gemini** once the user sees the updated Proposal 10 Shots 2–4 lines and Claude/Meshy lock the **top & side views** of the single hero crab so every visible limb, claw, and eye socket matches 1:1.
- **Canvas:** `1080×1920` aged parchment, subtle ink grain, underside view sketch + magnified circular inset labelled **`Possible brood care`** — one egg opening showing **two dark eye dots** (echoing `0:04`) and a soft, pale miniature crab clinging with curled legs beneath the folded abdomen. Strictly **6 walking legs + 2 claws, NO hidden rear pair**. Optional slow 1.04× Ken Burns zoom in FFmpeg/DaVinci.

### Shot 4 — The White River Bank Question (`0:27–0:36`, `9 s` · `$0` AI Video, Pure Blender Cycles)
- **Camera:** Slow weighted lateral telephoto pan across the hero crab resting quietly in shallow flowing water, leaving 2 s of water before Shot 5's shadow.
- **Shot 2 minimal caption (inside safe zone `y: 1180–1420 px`, clean muted serif/small-caps):**
  - `MUDCRAB CHITIN`
  - `Restore Stamina · Cure Disease · Resist Poison · Resist Fire`

### Shot 6 — Seamless Loop (`0:50–1:00`, `10 s` · First/Last Frame Locked to Shot 1)
- **Model:** Higgsfield Kling O3 **First-and-Last-Frame** (silent, `1080×1920`):
  - **First frame:** crab settled low at the bank edge, claws tucked, eyes visible (end pose in locked camera).
  - **Last frame:** **exact identical PNG** used as Shot 1's opening frame (`0:00` — buried mossy stone, eyes retracted).
- **Prompt:**
  > *"Completely locked stationary camera matching the exact framing of the opening shot. Cold river water flows continuously forward across the entire clip without reversing. The mossy freshwater crab slowly pulls its folded crusher claws tight, settles downward into the wet riverbank silt with faint escaping air bubbles, and gently retracts both dark eye stalks back into its shell rim until it is indistinguishable from the still mossy stone in the final frame."* + `[LOOK_BBC_WILDLIFE]` + `[Anatomy lock]`

---

## 4. ElevenLabs (`George`, `eleven_multilingual_v2`) & Foley Cue Sheet

**Total VO:** `68` spoken words (`~392` characters including spaces/punctuation) · target rate `~132–145 wpm`.

| Window | Cue Type | Exact Line / Audio Direction |
| :--- | :--- | :--- |
| `0:00–0:02` | Silence / Foley | Soft glacial meltwater current, 2 faint mud bubbles. |
| `0:02–0:04` | VO (4 w) | *"Riverwood fills its buckets."* *(breaks right on the `0:04` eye reveal)* |
| `0:04–0:08` | VO (5 w) + Foley | *(0.6 s beat)* *"One stone opens its eyes."* → wet ripple fade. |
| `0:08–0:17` | VO (11 w) + Foley | Heavy wet grit scraping off chitin, water drips. *"Skyrim's alchemists know mudcrab chitin well. But look beneath the shell."* |
| `0:17–0:27` | VO (12 w) + Foley | Soft parchment rustle, faint low cello/bowed-bass drone. *"Some freshwater crabs hatch in miniature. Their first shelter is their mother."* |
| `0:27–0:36` | VO (13 w) + Foley | Cold gentle shallows current, subtle pebble tick (2 s water before shadow). *"Here on the White River, could one stone be hiding a whole family?"* |
| `0:37–0:39` | VO (5 w) | *"A shadow crosses the bank."* |
| `0:39–0:44` | **ZERO VO (5 s climax)** | **Amplified wet chitin clicks, heavy crusher-claw clack on Shot 5B snap, subtle mud splash, low bank thud.** |
| `0:45–0:49` | VO (9 w) | *"The stone raises two claws. The shadow moves on."* |
| `0:50–1:00` | VO (9 w) + Foley | Bubbles exhale into silt, steady meltwater crossfades seamlessly into `0:00`. *"The threat passes. And the rock returns to sleep."* |
