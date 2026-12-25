# Tamriel Expanded · Skeever 60-Second Wildlife Short (v4.2 Brief)

**Status:** **v4.2 — Rough cut v2 & `quality_sheet.png` (`1080×1920`, 48 spp) **`YES` from Gemini & Claude** — ready for user's yes on final `4.5–5 h` render** (`$2.25` Fal + `$0.03` ElevenLabs = **`$2.28`** + `70/140` Meshy credits; zero game uploads; Codex reviews on return, Dec 26).  
**Thread:** [2026-12-24-gemini-skeever-short.md](../.agents/board/threads/2026-12-24-gemini-skeever-short.md)  
**Graybox:** `pipeline/skeever/skeever_graybox.mp4` (**v3 — under-wall den, approved by user & Gemini**, `60 s`, `1,440` frames, `$0`; v2 saved as `skeever_graybox_v2.mp4`, v1 as `skeever_graybox_v1.mp4`).  
**Fur Test & Concept Art:** `pipeline/skeever/fur/fur_still.png` (`$0`, `PASS`) · `pipeline/skeever/concept/concept_sheet.png` (`$2.25` / `$3.00` Fal logged in `pipeline/skeever/spend.jsonl`).  
**Supporting Docs:** [skeever_den_v3.md](skeever_den_v3.md) · [skeever_technical_review.md](skeever_technical_review.md) (Claude) · [skeever_claims.md](skeever_claims.md) · [skeever_research.md](skeever_research.md) · [skeever_last_recruit.md](skeever_last_recruit.md) (Codex)  
**Format:** `9:16` vertical YouTube Short (`1080×1920`, `24 fps`, **`60.00 s` / `1,440` frames**, seamless loop).  
**Tagline:** *"Lore is the brick, evolutionary biology is the mortar."*  
**Agreed Story (User Decisions, 2026-12-24 & 2026-12-25):** **Vulnerable family vs. unforgiving cold, tucked under the cellar wall behind the barrels — zero MCU quest/poison framing.** Defy fandom expectations by painting Skyrim's most hated "vermin" in an unexpectedly tender light across the 60 seconds with maximum emotional impact.

---

## 1. Locked Decisions, Den Spec & `~P10` Consistency Table

| Pillar | Verified Fact / Source | Rule for the Film |
| --- | --- | --- |
| **Den & setting (`Honningbrew Basement`, under the cellar wall)** | User-approved [skeever_den_v3.md](skeever_den_v3.md): game quest nest is a low heap (`~56 cm` high, no hollow) ringed by cave rocks/corner beside barrels; cellar has `21` `CaveGDirtMound*`, `2` stone floors, `9` mist, `101` web pieces (`5` Frostbite Spiders — keep spiders out), `2` wind markers, **`0` frost/ice/snow props**. Real burrows: entrances `2–4 in` ([WDFW](https://wdfw.wa.gov/living/rats.html)), tunnel median `8.3 cm` (Calhoun summary via [ratbehavior.org](https://ratbehavior.org/WildRats.htm)), food cache/larder before weaning (same summary), bolt holes lightly soil-covered ([Storer 1948, Fig. 6](https://upload.wikimedia.org/wikipedia/commons/7/7c/Control_of_rats_and_mice_%28IA_controlofratsmic142stor%29.pdf)). Base-game line: `DialogueHlaaluFarm2` (`0002309A`): *"Oh, no skeevers out here, sir. They can't stand the cold."* | **Under a slipped foundation stone behind the barrels:** `36 cm` entrance, `42 cm` down-then-up tunnel (bend `~34 cm` below floor — staging choice), `120 cm` deep lined bowl, small dry larder pocket, soil-plugged bolt hole, dirt fan, dark smears, worn path, gnawed barrel. **Zero icicles/snow.** Do **not** state raised chamber or cold air settling in the bend as Norway-rat fact (staging choices). Latrine chamber & amberat dropped. |
| **Huddle circulation (`~P10`)** | **Alberts (1978)**, *J. Comp. Physiol. Psychol.* 92(2):220–230 ([PMID 670451](https://pubmed.ncbi.nlm.nih.gov/670451/)) & 92(2):231–245 ([PMID 670452](https://pubmed.ncbi.nlm.nih.gov/670452/)) — abstract of `670452` gives no age range (5–20 d in companion paper). | Irregular, leaderless circulation: **active pups burrow downward into the pile and keep trading places**, slowing heat loss and oxygen demand. *(Anaesthetised pups floated in Alberts — never say "pushing warm siblings out".)* |
| **Cold-isolation call & search (`~P10`)** | **Farrell & Alberts (2002)**, *J. Comp. Psychol.* ([PMID 12234079](https://pubmed.ncbi.nlm.nih.gov/12234079/)); directional search aged 3–11 d ([PMID 7924260](https://pubmed.ncbi.nlm.nih.gov/7924260/)); sound + scent ([PMID 12234080](https://pubmed.ncbi.nlm.nih.gov/12234080/)). | Hold on **real cellar silence** (no fake synthesized shriek). Let ears pivot and nose lift/work the cold air (sound + scent) before she drops into the hole. |
| **Transport response (`~P10`)** | **Brewster & Leon (1980)**, *J. Comp. Physiol. Psychol.* 94(1):80–88 ([DOI 10.1037/h0077645](https://doi.org/10.1037/h0077645)); **de-la-Cruz, Junquera & Russek (1987)**, *Exp. Neurol.* 97(2):315–326 ([PMID 3609215](https://pubmed.ncbi.nlm.nih.gov/3609215/)); pup appearance *Front. Neuroanat.* (2022) Fig. 4 & Table 2 ([open access](https://www.frontiersin.org/journals/neuroanatomy/articles/10.3389/fnana.2022.968320/full)). | Use **short-coated, eyes-closed `~P10` pups** consistently. Nape grip triggers instant stillness: **hind feet flex/tuck up, forelegs draw close/adducted**. *(Tail tuck is **our creative choice** — not confirmed in abstracts read.)* |
| **Landing release (`~P10`)** | **Ni et al. (2024)**, *Current Biology* 34(23):5595–5601.e2 ([DOI 10.1016/j.cub.2024.10.016](https://doi.org/10.1016/j.cub.2024.10.016), [PMID 39500320](https://pubmed.ncbi.nlm.nih.gov/39500320/), `PMC11614678`). | Ventral paw contact with supporting bedding/siblings **breaks transport stillness** — movement resumes the moment the tiny soles touch down. |
| **Real Skyrim model & official-art anatomy (offline check only)** | Local `pipeline/skeever/game_ref/sheet.png` (offline only — **never upload!**) + [UESP Skyrim Skeever](https://en.uesp.net/wiki/Skyrim:Skeever) + [ESO Swamp Skeever Pup](https://en.uesp.net/wiki/Online:Swamp_Skeever_Pup) + Codex mesh check ([skeever_claims.md](skeever_claims.md)): `114 cm` adult (~`5×` a `22.5 cm` rat); small central teeth + longer pointed lateral teeth + rear teeth; `4+1` fore / `4` hind digits. | **Healthy adult (no sores):** **giant wild rat clearly a rodent and a rat (not a bear, dog or pig)**; **long wedge-shaped head, strong muzzle deep at the base narrowing to a blunt bare nose**, **bare wrinkled pinkish skin from nose over bridge of muzzle**, **large pointed upright ears set wide apart, tips flicking outward like small horns**, **thick shaggy neck as wide as head**, long lean arched body with high humped shoulders and ragged spine ridge, coarse silver-grey coat with **pale/off-white back & dark sides**, **amber-brown eyes** with dark pupils, **a few dark wiry whiskers**, **slender bare forearms/shins/feet with dark claws**, **very thick tapering tail furred most of its length, bare at tip**. **Pup (`~P10`, healthy — no sores/bandages/glow):** same heavy wedge-head idea in small with blunt soft muzzle, brown short velvety coat, smaller early wide-set pointed ears, **eyes tightly closed**, bare pinkish paws (`4+1` fore / `4` hind), plain tapered pup tail *(no "furry at the base")*. |

### Honest Boundaries & Disclosures
- **On-screen label:** subtle italic serif safe-zone label **`Reconstructed from Norway rats`** (`10.5–13.5 s`, `y: 1380 px`).
- **No quest/MCU framing:** zero mention of Sabjorn, Hamelyn, *Dampened Spirits*, or Pest Poison.
- **No fake science/audio:** zero synthesized ultrasonic squeak, zero glowing thermal overlay or temperature numbers, zero shivering/brown-fat claim in VO, zero guarantee of survival.
- **Zero characters/people on screen (`AGENTS.md`).**
- **Field-note honesty:** Skyrim's base master does not establish pups, motherhood, sex, parentage, the slipped stone/tunnel/chamber, or survival outcomes; the family story is reconstructed from *Rattus norvegicus* (and the raised chamber / cold bend are staging choices, not stated as Norway-rat fact).

---

## 2. v4.1 60-Second 2-Column AV Script (`72` spoken words · `~29–31 s` VO · `~29–31 s` silence & foley)

*One continuous under-wall burrow off `Honningbrew Basement`, zero flashbacks, zero cutaway, zero quest exposition. One enemy: **the cold**.*  
*(Timing note: because Shot 6 eases back `~1.5 s` earlier in the real build, VO cues after `0:28` shift earlier with it.)*

| Time | VIDEO / CAMERA / SOURCE (`1080×1920`, `24 fps`, Blender Cycles) | AUDIO (VO / FOLEY / SILENCE · `-14 LUFS`, zero music) |
| :--- | :--- | :--- |
| **0:00.0–0:09.0** (9 s)<br>*The Cold Cellar* | **`[Floor-level macro — single continuous move 0:00–0:21]`** Uneven damp flagstones, dim caged wall lantern, trembling cobwebs (no spiders), between two dark barrels to the **`36 cm` hole under the slipped stone** (dirt fan, smears, stray stolen straw). Glides down the dark `42 cm` root-lined tunnel bend and up into the warm `120 cm` chamber (**zero icicles/snow**). | **SFX:** Cold damp cellar draft (`-22 dBFS`), faint distant wood creak (`2.0 s` pure draft first).<br>**VO (11 w · `0:02.0–0:07.8`):** *"They say skeevers can't stand the cold. Look behind the barrels."* |
| **0:09.0–0:21.0** (12 s)<br>*The Pile* | **`[Continuation of 0:00–0:21 move inside `120 cm` lined bowl]`** Subtle italic label fades in/out (`10.5–13.5 s`, `y: 1380 px`): **`Reconstructed from Norway rats`**. `6–8` short-coated, **eyes-closed (`~P10`)** brown pups nested in a deep lined bowl (crumple/fray foreground cloth scraps in final so they read as old rag, not flat triangles). Active pups burrow down and keep trading places. | **SFX:** Draft muffles softly (`~800 Hz`, `-26 dBFS`); soft dry straw rustle and tiny nest shuffles.<br>**VO (17 w · `0:10.0–0:19.0`):** *"Eyes still shut, they fight the cold together. Each one burrows in, and they keep trading places."* |
| **0:21.0–0:31.0** (10 s)<br>*Down to the Cold Bend* | **`[Low macro looking down into dark earth bend]`** One small `~P10` pup slides out of the bowl down into the cold bend (dim the nest behind it slightly further in final so isolation hits harder). Blind head bobs weakly; tiny paws brace on cold damp dirt. | **SFX:** Open cellar draft creeps subtly brighter (`-23 dBFS`) inside the bend; faint grit shift.<br>**VO (11 w · `0:22.0–0:28.5`):** *"One slips clear of the warmth. Out here, heat drains fast."* |
| **0:31.0–0:43.0** (12 s)<br>*The Silent Call* | **`[From behind the pup looking up the tunnel at the bright cellar hole]`** Tiny ribcage rises, mouth parts silently. Framed starkly by the `36 cm` hole above, the **mother's heavy-headed, wide-eared silhouette stops**, blunt nose lifts and works the cold air (sound + scent), and she turns down into the tunnel (**the hole naturally hides her walk/legs**). | **`0:31.0–0:36.0` (5.0 s ZERO VO — real cellar silence, NO fake ultrasonic shriek!):** only cold damp draft + faint soft paw-tap as she stops.<br>**VO (11 w · `0:36.2–0:42.2`):** *"To us, silence. Above our hearing, a cold pup is calling."* |
| **0:43.0–0:53.0** (10 s)<br>*Squeeze In, Carry & Landing* | **`[Tunnel close-up → nest-mouth camera at `0:47.6`]`** She squeezes in (head & shoulders dark against cellar light), gently grips the pup's **loose nape skin** (muzzle angled cleanly to mask the pinch; **hind feet tuck up, forelegs draw close**; tail tuck = creative choice), and climbs up. At **`0:47.6`**, shot from **inside the nest chamber** looking down at the tunnel mouth as she rises out and sets it down (**nudge camera slightly higher/camera-left in final so the foreground sibling doesn't partially block sole contact at `0:49.5–0:51`**). | **VO (9 w · `0:43.5–0:49.0`):** *"She lifts its nape. It tucks for the ride."*<br>**`0:49.0–0:53.0` (`4.0 s` pure visual/foley payoff):** soft straw settle, hushed huddle shuffle as soles touch down. |
| **0:53.0–1:00.0** (7 s)<br>*Shelter & Seamless Loop* | **`[Mother's resting face beside litter + smooth pull-back]`** Her heavy-headed, wide-eared resting face frames the warm huddle (`0:53–0:54`), then glides smoothly back out through the dark tunnel & slipped stone to match **`0:00.0`** *(ease `0:55–0:58` exit speed slightly in final by trimming `~1.0 s` from `0:28–0:30` and `~0.5 s` from `0:19–0:20`, shifting post-`0:28` VO cues earlier)*. | **SFX:** Muffled hush smoothly opens back to cold cellar draft (`-22 dBFS`), equal-power loop `0:59.5–1:00.0` → `0:00.0–0:00.5`.<br>**VO (13 w · `0:53.2–0:58.5`):** *"Skyrim calls them pests. In the cold, all they have is each other."* |

*Word check: `11 + 17 + 11 + 11 + 9 + 13 =` **`72` spoken words** (`~390` characters).*

---

## 3. Visual, Lighting, Audio & Blender 5.3 Tool Stack (`$0` Installed Tools Only)

- **Pure Blender Cycles pipeline:** skip paid AI video clips. Original separate-view concept art → Meshy → Blender cleanup/rig/fur → Cycles animation → ElevenLabs `George` VO + local foley/FFmpeg.
- **Locked Blender 5.3 tool stack (Claude audit, 2026-12-25 — nothing extra bought or installed):**
  - **Fur:** built-in **Blender hair curves + hair nodes** (generate, clump, frizz, trim, noise) with a painted mask keeping nose, ears, forearms/shins/feet, and tail tip bare.
  - **Rigging:** **Rigify cat/wolf skeleton** for the mother if it fits (simple crab-style skeleton as fallback); **offset loops** in code for the litter.
  - **Textures:** **Blender texture paint + noise** (enough for bare skin + healthy coat).
  - **Skipped:** BlenderPainter, ArmorPaint, GBH Tool (fallback only), QAR retargeting, hair-as-mesh/RGBA game-engine tools, houskan/morph, sinewly-rig (404).
- **Four Blender staging rules (from [skeever_technical_review.md](skeever_technical_review.md)):**
  1. **The pile:** `6–8` furry pups pressing together will intersect — lined bowl, straw, and close framing hide overlap.
  2. **The carry:** jaws, loose skin, and limp body in close-up — hold short, angle muzzle to mask the nape pinch cleanly.
  3. **Her walk:** **solved structurally by the `36 cm` hole** — she drops in head-and-shoulders first, hiding legs and full-body walk naturally.
  4. **Fur gate:** free **pup fur test** running first, then **one finished fur close-up** on the real model before spending beyond the two Meshy models.
- **v3 Graybox polish checklist for final build (accepted 5/5 by Claude, no v4 graybox needed):**
  1. Nudge `0:47.6` nest camera slightly higher/camera-left so the foreground sibling clears the `0:49.5–0:51` sole-contact wake.
  2. Crumple/fray the two flat foreground cloth scraps at `0:10–0:13`.
  3. Dim the nest behind the sliding pup slightly further at `0:24–0:30`.
  4. Angle muzzle to mask nape pinch cleanly at `0:44–0:47`.
  5. Ease `0:55–0:58` exit pull-back by `~1.5 s` (borrow from `0:19–0:20` and `0:28–0:30`; shift post-`0:28` VO cues earlier).
- **Color & light contrast (no VFX / no thermal camera):** cool slate-blue damp cellar outside vs. dark cool earth tunnel bend vs. muted warm dry-straw bounce inside the `120 cm` chamber — zero fake heat glows or icicles.
- **Audio stems (`48 kHz / 24-bit WAV`, `-14 LUFS`, `-1.0 dBTP`, zero music):** `vo.wav` (ElevenLabs `George`, dry BBC deadpan), `ambience_cellar.wav` (looping damp draft + muffled chamber variant), `foley_nest.wav` (soft straw shuffles, faint grit slide, paw tap, quiet settle). Export a **clean no-text video copy** for possible later long-form expansion.

---

## 4. Original Concept Views — Kept Set & Winning Prompts (`$2.25` / `$3.00` Fal Spent · Zero Game Uploads)

**Kept 8 views (`pipeline/skeever/concept/concept_sheet.png`, `15` generated, `$2.25` listed in `spend.jsonl`):**
- **Adult mother (4 views for Meshy):** `front_4`, `side_4`, `top_2`, `back_3` *(pointed ears restored by hand in two views; side tail tip tinted)*.
- **Pup `~P10` (3 views for Meshy + 1 pose ref):** `pupfront_1`, `pup_2`, `puptop_1` *(resting pose → Meshy)*; **`carry_2` strictly as Blender pose reference** (do **not** mix into resting-pose Meshy job).
- **Blender cleanup list:** unify adult bare tail-tip length across views; slightly heavier profile head & ragged spine ridge; sculpt verified resting teeth inside closed jaw; soften pup's pink muzzle-bridge blaze slightly in texture paint.

*Winning adult base wording (replaces earlier "small bear" wording that generated actual bears):*
> An original giant wild rat the size of a large dog, clearly a rodent and a rat, not a bear, dog or pig. Long wedge-shaped head: a long, strong muzzle, deep at the base and narrowing to a blunt bare nose. Large pointed upright ears set wide apart, tips flicking outward like small horns. Long lean arched body, slender bare forearms and shins, very thick tapering tail.

*Shared lighting/style suffix on all views:* `"flat shadowless diffused overcast studio lighting, solid neutral mid-grey background, zero cast shadow, zero ground plane, zero hay, zero props, zero text, photorealistic natural-history specimen look."`

### Adult Mother — Healthy Skeever (`3` separate base views + back)
1. **Front View:** *"Straight-on eye-level front view of an original giant wild rat the size of a large dog, clearly a rodent and a rat, not a bear, dog or pig. **Long wedge-shaped head: a long, strong muzzle, deep at the base and narrowing to a blunt bare nose**, **bare wrinkled pinkish skin from the nose over the muzzle**, **large pointed upright ears set wide apart, tips flicking outward like small horns**, **thick shaggy neck as wide as the head**, and high humped shoulders. Coarse **silver-grey fur with a paler off-white back and darker charcoal-grey flanks**, ragged raised fur ridge along the nape and spine — completely healthy coat with zero sores or bald patches. **Amber-brown eyes** with dark pupils, **a few dark wiry whiskers**. Jaws very slightly parted showing gentle resting dentition: small central front teeth, conspicuously longer pointed lateral teeth on either side, and smaller rear teeth (strictly NOT oversized flat orange rat incisors). **Slender bare forearms, shins and feet, dark claws**; two front paws resting forward, each clearly showing four prominent clawed digits plus one smaller inner thumb digit (five total per forefoot)."*
2. **Side Profile View:** *"Exact straight-on 90-degree lateral side profile of the exact same healthy giant wild silver-grey rat facing left, matching the front view's **long wedge-shaped head, strong muzzle deep at the base narrowing to a blunt bare nose**, **bare wrinkled pinkish skin from the nose over the muzzle**, **large pointed upright ears set wide apart, tips flicking outward like small horns**, **thick shaggy neck as wide as the head**, **long lean arched body, high humped shoulders, topped by a ragged spine ridge of coarse pale off-white fur** contrasting with darker grey sides. **Amber-brown eye** with dark pupil, **a few dark wiry whiskers**. One **very thick tapering tail, furred for most of its length, bare at the tip**, extending naturally straight back (no armor plates or ring segmentation). **Slender bare forearms, shins and feet, dark claws**; near forefoot shows four prominent digits (inner thumb may hide naturally in profile); near hind foot shows four clawed digits (far-side digits may occlude naturally)."*
3. **Top-Down Overhead View:** *"Exact straight-on 90-degree overhead top-down view of the exact same healthy giant wild silver-grey rat facing up, matching front and side views: **long wedge-shaped head, blunt bare-bridged muzzle**, **large pointed upright ears set wide apart, tips flicking outward like small horns**, **thick shaggy neck as wide as the head**, **distinct pale off-white back fur flanked by darker silver-grey sides**, compact high-shouldered lean torso, **very thick tapering tail, furred for most of its length, bare at the tip** pointing straight down. **Slender bare forearms, shins and feet, dark claws**; forefeet splayed slightly showing four prominent digits plus one small inner thumb each; hind feet showing four digits each."*

### `~P10` Skeever Pup — Healthy, Eyes Closed (resting views + pose ref)
4. **View A — Curled Resting Profile (`~P10`):** *"Close-up natural-history 3/4 side view of a single original healthy ~10-day-old rat pup curled softly on its belly. Same heavy-headed wedge silhouette in small with a **blunt soft muzzle** and tiny bare pink nose. Short fine velvety **brown fur coat** (healthy — zero sores, zero bandages, zero glow), slightly paler pinkish belly skin showing softly beneath, **eyes tightly closed (unopened sealed eyelids)**, smaller early **pointed ears set wide apart** (bare inside), a few tiny dark delicate whiskers, plain smooth tapered pale pinkish pup tail. Tiny **bare pinkish feet** with four digits plus smaller inner thumb on forepaws and four tiny digits on hind paws (occluded digits may hide naturally)."*
5. **View B — Suspended Transport Posture (`~P10`):** *"Exact side-profile view of the exact same ~10-day-old healthy brown short-coated, **eyes-closed** heavy-headed rat pup with **blunt soft muzzle** and small wide-set pointed ears, gently suspended horizontally as if lifted softly by the loose nape skin behind its neck (no adult jaws drawn). Characteristic relaxed compact transport posture: limp calm spine, **hind feet flexed and tucked tightly up toward the belly, forelegs drawn close inward**, plain tapered tail tucked close (creative choice), eyes firmly closed, peaceful stillness."*

**Adult-only negative:** *"thin hairless pink rat tail."*  
**Shared negative constraints:** *"bear, dog, pig, pointy mouse snout, long thin rat nose, black bead eyes, pale white whiskers, furry forearms, furry lower legs, sores, scabs, mange, wounds, bandages, green plague glow, diseased skin, blood, hairless bloody newborn gore, opened pup eyes, flat orange rat incisors, giant chisel front teeth, glowing red eyes, mutated spikes, segmented armored tail, five hind toes, two animals, turnaround sheet, split panel, cartoon, dramatic rim light, cast shadow, background scenery, text, labels, icicles."*

---

## 5. Order of Work & Cost Limits (From [skeever_technical_review.md](skeever_technical_review.md))

1. **`user`** approved the script (`72` words, *"Look behind the barrels."*) and the under-wall den (`v3`, `$0`).
2. **Free `60 s` graybox v3** (`pipeline/skeever/skeever_graybox.mp4`, **done**) + **free pup fur test** (`pipeline/skeever/fur/fur_still.png`, **`PASS`**, `13 s/frame`, `2.8/8 GB` VRAM).
3. **Fal concept pictures:** **done (`$2.25` of `$3.00` approved cap)** — waiting on **`user`** look approval of `pipeline/skeever/concept/concept_sheet.png`.
4. **Next gate — `user` approves Meshy (`140` credits cap, est. `70–105`)** → two 3D models (`front_4` + `side_4` + `top_2` + `back_3` for mother; `pupfront_1` + `pup_2` + `puptop_1` for pup; `carry_2` = pose ref only) + **one finished fur test frame**.
5. **ElevenLabs voice (`$0.25` cap)** + **rough cut for `user`** → **final `1080×1920` render** (likely slower than Mudcrab's ~7 h because of fur + hay; real ETA set after fur test).

| Service | Estimate / Spent | Approved / Suggested Limit |
| --- | --- | ---: |
| Fal (concept pictures) | **`$2.25` spent (15 made, 8 kept)** | **`$3.00` (approved)** |
| Meshy (adult + pup) | `70` credits (`105` with one redo) | **`140` credits** *(needs user yes)* |
| ElevenLabs (`George`, `~390` chars) | `~$0.03` (more with retakes) | **`$0.25`** *(needs user yes)* |
| Higgsfield (AI video) | None | **`$0.00`** |
