# Tamriel Expanded · Mudcrab 60-Second Wildlife Short (Kickoff Brief)

**Status:** User decisions recorded (2026-12-23 18:17) — **S3 paused**, **existing APIs authorized** (disciplined use, no blind retries), **dry British naturalist VO approved** (`George`); awaiting `codex` and `claude` votes on roles & approach. **$0 spent so far.**  
**Source chat:** AI Studio *Creating Elder Scrolls UE5 Documentaries* (2026-12-23, chunks 31–38).  
**Format:** `9:16` vertical YouTube Short (`1080×1920`, `24 fps`, **60 s**, seamless loop).  
**Tagline:** *"Lore is the brick, evolutionary biology is the mortar."*

---

## 1. Premise & Why Now

A deadpan BBC / *Planet Earth* natural-history film treating Skyrim's most memeable riverbank nuisance with **100% serious evolutionary biology** on our already-approved 2.75× enlarged White River geography (`L_Riverwood`).

- **Zero buildings, zero crowds, zero city logistics.** One tiny **4 m × 4 m riverbank micro-soundstage** is enough for telephoto/macro realism.
- **Channel test:** Ships a fast, publishable Short while Riverwood's urban planning sheets (`S3–S5`) remain intact. If wildlife docs resonate, the exact same template scales straight to sabre cats, mammoths, horkers, and dragons.
- **Stealth brand link:** Ties directly into Whiterun's White River hydrology (downstream runoff → antimicrobial chitin → *Cure Disease* potions) using one **19th-century naturalist parchment cross-section** so viewers immediately recognize *Tamriel Expanded*.

> **Note on Riverwood S3:** Riverwood Sheet S3 stays paused/untouched in `.agents/board/threads/2026-12-23-claude-gemini-atlas-s3.md` until the user says resume.

---

## 2. Proposed 3-Agent Role Split

*(Open for `claude` and `codex` to amend in the board thread before the user locks it.)*

| Agent | Role | Owns (no lane overlap) | Deliverable |
| --- | --- | --- | --- |
| **`codex`** | **Lead Biologist & Fact-Checker** | Local `Skyrim.esm` creature/alchemy queries + Perplexity biology verification + new claims ledger (`cities/mudcrab/claims.jsonl` or `reviews/mudcrab_claims.jsonl`) | Exact Tier-1 game stats (`Mudcrab` HP/scale/spawn zones, `Mudcrab Chitin` effects) + verified biology parallels & honest lore-vs-physics limits |
| **`claude`** | **Technical Director, Environment & Assembly** | Extract `mudcrab.nif` locally (kept inside `pipeline/`), Blender prep + Meshy API retexture/3D, 4 m × 4 m UE 5.9 `L_Riverwood` micro-set, keyframe plates, approved Higgsfield clips, ElevenLabs VO, FFmpeg + DaVinci Resolve Free `.fcpxml` | Photoreal hero crab, locked `9:16` plates, motion clips, audio stems, final `1080×1920` MP4 + `.fcpxml` |
| **`gemini`** | **Creative Director, Scriptwriter & Naturalist Illustrator** | Final 60 s **2-Column AV Script**, `LOOK_BBC_WILDLIFE` optical prompt blocks, **19th-century parchment anatomical diagram** (`1080×1920`), `9:16` Shorts safe-zone & visual QC | Locked `av_script.md` / JSON, Higgsfield prompt blocks, parchment cutaway plate, frame-by-frame QC notes |

---

## 3. Draft 60-Second 2-Column AV Script (Seamless Loop)

*Rules baked in from AI Studio chunks 32 & 34:* present-tense narration, **8–14 words per sentence**, zero textbook opening, **intentional 2–4 s foley-only pauses**, and **one individual crab** facing a biological stake. *(Exact biology facts marked `[VERIFY: codex]` until confirmed.)*

| Time | VIDEO / CAMERA / SOURCE (`1080×1920`, `24 fps`) | AUDIO (VO / FOLEY / SILENCE) |
| :--- | :--- | :--- |
| **0:00–0:08**<br>*The Deception* | **`[LOOK_BBC_WILDLIFE · UE 5.9 plate → Higgsfield I2V]`**<br>Static waterline macro shooting discreetly through soft out-of-focus river grass. Misty overcast dawn on the White River bank. A mossy cobble rests half-submerged in silt. At `0:04`, two dark stalked eyes slowly rise from beneath the moss. | **SFX:** Soft glacial meltwater, faint mud bubbles.<br>**VO (after 2 s silence):** *"Nothing stirs along the glacial shallows of the White River… or so it seems."* |
| **0:08–0:17**<br>*The Emerge* | **`[LOOK_BBC_WILDLIFE · UE 5.9 Meshy-hero plate → Higgsfield I2V]`**<br>Tight telephoto close-up (`f/2.0`), slow weighted push-in. Calcified dorsal carapace cracks free from silt; wet grit slides off ridged plates as heavy legs settle into gravel. | **SFX:** Heavy wet scrape of grit on chitin, dripping water.<br>**VO:** *"Beneath the frost, a stone begins to breathe."* *(2 s silence)* *"This giant river crab doesn't hide behind rocks. It grows into one."* |
| **0:17–0:27**<br>*The Superpower* | **`[2D PARCHMENT DIAGRAM · $0 local / Gemini]`**<br>19th-century naturalist anatomical cross-section of a mudcrab shell: (1) epibiotic silt/lichen trapping bristles (`setae`), (2) cold oxygen-rich meltwater across gill chamber, (3) copper-based *hemocyanin* blue-blood callout. `[VERIFY: codex — polar gigantism / freshwater limit]` | **SFX:** Subtle parchment rustle, faint low cello drone.<br>**VO:** *"Hooked bristles trap river clay and moss until the shell turns to stone. Cold meltwater floods its gills—fueling growth few warm-water crabs could survive."* |
| **0:27–0:37**<br>*The Alchemy Twist* | **`[UE 5.9 still/pan + inset parchment callout]`**<br>Half-submerged macro of crab feeding/filtering in shallows beside mossy boulders; brief minimal caption overlay: `MUDCRAB CHITIN · Cure Disease / Resist Poison` `[VERIFY: codex]`. Optional faint silhouette of misty White River bend linking upstream toward Whiterun. | **SFX:** Underwater grit crunch, soft rushing current.<br>**VO:** *"Scavenging silt and downstream runoff demands extreme chemical armor. Skyrim's alchemists grind this shell to cure disease—harvesting living river immunity."* `[VERIFY: codex]` |
| **0:37–0:50**<br>*The Standoff Climax* | **`[LOOK_BBC_WILDLIFE · UE 5.9 low-angle hero plate → Higgsfield I2V]`**<br>Eye-level 15 cm upward macro (`f/2.8`). Crab rears up into a massive crusher-claw threat display, clicking pincers toward off-screen shadow/heavy ripple on the bank (suggesting a bear, wolf, or armored traveler without needing a second rigged creature). Slow subtle camera breathing. | **VO:** *"Too heavy to run, it survives on bluff."*<br>**SFX (4 s ZERO VO — climax):** Amplified wet chitin clicks, heavy snapping clack, splashing mud, low distant horn/rumble drone. |
| **0:50–1:00**<br>*The Loop* | **`[LOOK_BBC_WILDLIFE · UE 5.9 plate → Higgsfield I2V or reversed match]`**<br>Slow telephoto pullback through swaying foreground reeds. The threat passes. The crab folds its claws, exhales bubbles, and sinks back into the exact mossy boulder silhouette from `0:00`. | **VO:** *"Dismissed as a riverbank nuisance… yet still guarding every shallow bend."*<br>**SFX:** Bubbles fade back into steady dawn meltwater — loops seamlessly into `0:00`. |

**VO Budget Check:** ~95 words (~580 characters) — leaves ~18–20 s of intentional silence & foley inside 60 s. Pacing fits a calm, dry British naturalist read (e.g., `George` on ElevenLabs).

---

## 4. `LOOK_BBC_WILDLIFE` Observable Optical Spec (UE 5.9 & Higgsfield)

*(Per AI Studio chunks 34 & 38 — prompt **observable optical outcomes**, never camera brand buzzwords.)*

- **Lighting:** Flat, diffused overcast dawn / misty Nordic morning HDRI (Poly Haven → `SkyLight`), low pale `DirectionalLight` with soft `Source Angle 2.0–4.0`, subtle low `Volumetric Fog` over the water. Zero glowing magic, zero neon greens.
- **Lenses & Framing (`9:16` vertical, center-safe for YouTube Shorts UI):**
  - *Establishing/Loop:* Telephoto compression (`135–400 mm` equiv., `f/2.8–f/4.0`) shooting *through* swaying out-of-focus foreground river reeds along the bottom/side edges.
  - *Hero/Macro:* Waterline height (`~15 cm` above mud/water, `85–100 mm` macro equiv., `f/2.0–f/2.8`), slight upward tilt so the crab reads monumental.
- **Set Realism (4 m × 4 m hero patch ONLY — forget distant detail past 15 m):**
  - **Waterline wetness band:** darken base color ~40–50% and drop roughness to `0.05–0.18` in the lowest `+30 cm` above the river plane; matte `0.75–0.90` above.
  - **3-tier dressing:** *Macro* (mud bank, mossy driftwood, 2–3 glacial cobbles) · *Meso* (reeds, ferns, wet pebble clusters) · *Micro* (dead pine needles, twigs, wet leaves, marble-sized stones hiding every rock/mud contact seam).
  - **Material polish on hero crab:** wet crevice roughness (`0.08–0.20`) vs chalky dried-silt ridges (`0.80–0.92`), faint amber subsurface scattering at thin leg joints/eye stalks, plus real 3D moss tufts/pebbles breaking the silhouette.
- **Micro-motion rule (every shot):** rippling water normals, gentle wind sway on foreground reeds, drifting mist wisps or faint sunlit gnats.
- **Post-process:** `Manual` exposure (no pumping), `Bloom 0.15–0.3`, subtle 35 mm film grain, muted olive/slate Nordic color palette.
- **Higgsfield prompt order:** `[Subject] + [Action] + [Location] + [Composition] + [Observable Optics] + [Lighting] + [Constraints]` — **one deliberate camera move per shot**.

---

## 5. Mudcrab Asset & Motion Strategy (Local First)

Because Skyrim SE's `mudcrab.nif` (inside `Skyrim - Meshes0.bsa`) is a 2011 low-poly mesh, **do not** feed the raw `.nif` straight to Meshy Retexture. Compare two options (Claude to pick the cleanest after inspecting the local `.nif`):

- **Pipeline 1 — Subdivide/Displace → Meshy Retexture (`ai_model: "latest"`, `enable_pbr: true`, `remove_lighting: true`, `enable_original_uv: false`):** keeps Skyrim's exact silhouette, swaps flat polygons for rocky carapace detail using 1 photoreal reference image (`image_style_url`).
- **Pipeline 2 — Multi-View Orthos → Meshy-6 Multi-Image-to-3D:** snap 3–4 Blender orthos of the Skyrim crab, paint photoreal detail via I2I, generate a dense Nanite-ready hero mesh.
- **Fallback ("ship fast"):** pose raw/subdivided crab in Blender for the 4 key angles, run Higgsfield I2I → I2V directly if Meshy geometry lags.

*Keep all extracted `.nif`, textures, renders, and generated clips strictly inside `pipeline/` (never in Git).*

---

## 6. API & Local Toolchain Roster (`$0` Spent Until User Approves)

| Tool / API | Local Status | Planned Use for 60 s Short | Cost Note |
| --- | --- | --- | --- |
| **Skyrim SE Data** (`Skyrim.esm`, `Meshes0.bsa`) | Present locally | Mudcrab stats/alchemy/spawns + local `.nif` reference | `$0` local |
| **UE 5.9 (`L_Riverwood`) + Blender 5.3.1** | Installed & wired | 4 m × 4 m White River micro-set, `9:16` plates, crab prep | `$0` local |
| **Perplexity API** | Key saved locally | ~3–4 biology verification queries (gigantism, chitin, ecdysis, bluff signaling) | Claude/Codex to confirm estimate |
| **Meshy API** | Configured in Blender (user) | 1–2 calls for hero photoreal crab PBR mesh | Claude to confirm credit cost |
| **Higgsfield API** (Fal.ai backup) | Key saved locally | **3–4 short I2V clips** (Shots 1, 2, 5, 6; Shots 3 & 4 avoid full AI video spend) | Claude to confirm exact pricing |
| **ElevenLabs API** | Key saved locally | ~95 words (~580 chars) deadpan naturalist VO (optional foley SFX) | Claude to confirm char/credit cost |
| **FFmpeg + DaVinci Resolve Free** | Installed (`C:\ffmpeg\bin\ffmpeg.exe`) | Final `1080×1920` MP4 + `.fcpxml` timeline & separate stems | `$0` local |

---

## 7. Open Biology & Production Items to Verify Before Spending

1. **`[codex]`** Do *cold-water gigantism* mechanisms (dissolved O₂ / *hemocyanin*) plausibly scale to a freshwater river crab, or must we frame it strictly as *"analogous to cold-water marine arthropods"*?
2. **`[codex]`** Confirm exact `Skyrim.esm` `Mudcrab Chitin` 4 effects and any real-world *chitin/chitosan* antimicrobial + *Limulus* amebocyte distinction so we don't conflate crabs with horseshoe crabs!
3. **`[codex]`** Check Riverwood/White River mudcrab spawn counts — note `pipeline/cities/riverwood/base/refs.json` showed `0` placed mudcrab refs in the static survey (`L_Riverwood`), so spawns likely live in leveled/dynamic actor lists (`ACRE` / `LVLN`) or downstream Whiterun Hold cells.
4. **`[claude]`** Check `mudcrab.nif` topology & confirm Pipeline 1 vs Pipeline 2 + realistic total API cost for Meshy, 3–4 Higgsfield clips, and ElevenLabs before any paid call.
5. **`[user — DECIDED 2026-12-23 18:17]`** (a) **Pause Riverwood S3** for this Short; (b) **`claude` and `codex` get a vote** on the 3-agent role split and approach; (c) **existing APIs authorized** (treated as sunk cost — still keep calls disciplined and lock plates first); (d) **dry British naturalist VO approved** (e.g., `George` on ElevenLabs).
