"""Composite the 1080x1920 19th-century naturalist parchment plate (Plate IV)
for the Mudcrab Short using our four antique copperplate engravings.

Zero external API spend. Verifiably exact anatomy & handedness:
  - Adult ventral view (head/mouth at top, supine belly-up) is NOT mirrored:
    animal's LEFT (heavier crusher claw) sits on VIEWER'S RIGHT, matching
    front_1.png, shot5_start.png, and check_below.png.
  - Eggs are attached by fine feathery pleopod threads to the INNER FACE of
    the swung-open abdominal flap; the thoracic sternum above is bare.
  - Strictly 6 walking legs (3 per side) + 2 front claws on all crab figures.
  - Study III juvenile visibly grips the mother's curved abdominal fold.
  - Decluttered 10-second Shorts layout inside safe zone (x: 60-920, y: 240-1460).

Outputs:
  - pipeline/mudcrab/parchment.html
  - pipeline/mudcrab/parchment.png (1080x1920)
"""
from __future__ import annotations

import pathlib
import subprocess
import tempfile

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "pipeline/mudcrab"
SRC_DIR = OUT_DIR / "parchment_src"
CLEAN_DIR = OUT_DIR / "parchment_clean"
OUT_HTML = OUT_DIR / "parchment.html"
OUT_PNG = OUT_DIR / "parchment.png"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def whiten_parchment_bg(src: pathlib.Path, dst: pathlib.Path) -> None:
    """Divide each channel by its measured corner paper RGB so multiply leaves ZERO box seam."""
    arr = np.asarray(Image.open(src).convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    m = max(16, min(h, w) // 20)
    corners = np.concatenate([
        arr[:m, :m].reshape(-1, 3),
        arr[:m, -m:].reshape(-1, 3),
        arr[-m:, :m].reshape(-1, 3),
        arr[-m:, -m:].reshape(-1, 3),
    ], axis=0)
    paper = np.median(corners, axis=0)
    norm = arr / np.maximum(paper, 1.0) * 255.0
    luma = norm.mean(axis=-1, keepdims=True)
    t = np.clip((luma - 232.0) / 18.0, 0.0, 1.0)
    out = norm * (1.0 - t) + 255.0 * t
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dst, format="PNG", optimize=True)


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Plate IV — Possible Brood Care</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  html,body{
    width:1080px;height:1920px;overflow:hidden;
    background:
      radial-gradient(ellipse 72% 60% at 50% 45%, #f4e9cf 0%, #e7d7b3 58%, #d2be92 86%, #b89e71 100%);
    font-family:Georgia,'Times New Roman',serif;
    color:#2e2114;
    position:relative;
  }
  .grain{
    position:absolute;inset:0;pointer-events:none;opacity:0.42;
    background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='360' height='360'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.75' numOctaves='4' seed='11'/><feColorMatrix values='0.24 0 0 0 0.72 0 0.21 0 0 0.64 0 0 0.15 0 0.46 0 0 0 0.22 0'/></filter><rect width='360' height='360' filter='url(%23n)'/></svg>");
  }
  .fox{position:absolute;border-radius:50%;filter:blur(42px);pointer-events:none;opacity:0.22;background:#9a7b4c}
  .frame-outer{position:absolute;left:32px;top:38px;right:32px;bottom:38px;border:2.2px solid rgba(74,55,35,0.68);pointer-events:none}
  .frame-inner{position:absolute;left:42px;top:48px;right:42px;bottom:48px;border:1px solid rgba(74,55,35,0.48);pointer-events:none}

  /* Shorts safe-zone centered left of right-rail icons */
  .content{position:absolute;left:64px;top:256px;width:856px;height:1190px}

  .header{text-align:center}
  .eyebrow{font-size:17px;letter-spacing:4.4px;font-weight:700;color:#6b5235;text-transform:uppercase}
  .rule{width:460px;height:1.2px;background:#6b5235;margin:12px auto 14px}
  h1{font-size:66px;font-weight:700;font-style:italic;letter-spacing:0.3px;color:#2b1e11;line-height:1.05}
  .subtitle{font-size:21px;font-style:italic;color:#5a432a;margin-top:8px}

  .fig-bar{
    display:flex;justify-content:space-between;align-items:baseline;
    border-top:1px solid rgba(91,67,40,0.34);
    padding-top:12px;margin-top:24px;
  }
  .fig-lbl{font-size:16px;font-weight:700;letter-spacing:2px;color:#523c24;text-transform:uppercase}
  .fig-sub{font-size:14.5px;font-style:italic;color:#6b5336}

  /* Adult supine ventral stage — NO horizontal flip so animal-left claw sits on viewer's RIGHT */
  .adult-stage{position:relative;width:856px;height:540px;margin:8px auto 0}
  .adult-img{
    position:absolute;left:50%;top:50%;
    width:570px;height:760px;object-fit:contain;
    transform:translate(-50%,-50%);
    mix-blend-mode:multiply;
    filter:contrast(1.06) brightness(1.03);
    pointer-events:none;
  }
  .overlay-svg{position:absolute;inset:0;width:856px;height:540px;pointer-events:none;overflow:visible;z-index:4}

  .callout{position:absolute;font-size:15px;line-height:1.3;color:#3d2c1b;font-style:italic;z-index:5}
  .callout b{font-style:normal;font-size:15px;letter-spacing:0.3px;color:#2b1e11}
  /* Placed strictly outside the crab's horizontal leg span (x: 196..659) */
  .c-claw{right:2px;top:52px;width:190px;text-align:right}
  .c-legs{left:2px;bottom:86px;width:180px;text-align:left}
  .c-flap{right:2px;bottom:34px;width:215px;text-align:right}

  /* Magnified studies row */
  .studies-hdr{
    display:flex;justify-content:space-between;align-items:baseline;
    border-top:1px solid rgba(91,67,40,0.44);
    border-bottom:1px solid rgba(91,67,40,0.32);
    padding:9px 0;margin-top:26px;
  }
  .studies-hdr-main{font-size:15.5px;font-weight:700;letter-spacing:2px;color:#4a3520;text-transform:uppercase}
  .studies-hdr-sub{font-size:14px;font-style:italic;color:#6b5336}

  .studies-row{display:flex;justify-content:space-between;align-items:flex-start;margin-top:28px;gap:10px}
  .study{width:262px;text-align:center}
  .medallion{
    width:244px;height:244px;margin:0 auto;border-radius:50%;
    background:#f1e4c6;
    border:3px solid #3b2c1d;
    box-shadow:inset 0 0 0 4px #f1e4c6, inset 0 0 0 5.2px #6b5235;
    overflow:hidden;position:relative;
  }
  .medallion img{
    width:100%;height:100%;object-fit:cover;
    mix-blend-mode:multiply;
    filter:contrast(1.06) brightness(1.03);
  }
  .medallion.zoom-egg img{transform:scale(1.12)}
  .medallion.zoom-hatch img{transform:scale(1.18)}
  .medallion.zoom-shelter img{transform:scale(1.12) translateY(3%)}
  .st-title{font-size:16px;font-weight:700;letter-spacing:1.6px;color:#2f2113;margin-top:16px}
  .st-desc{font-size:15px;font-style:italic;color:#594228;line-height:1.3;margin-top:5px}
  .arrow{width:20px;margin-top:108px;color:#7a4526;font-size:26px;font-weight:700;text-align:center;flex-shrink:0}

  .archive-mark{
    position:absolute;bottom:68px;left:0;right:0;text-align:center;
    font-size:13px;letter-spacing:3.8px;color:#6d5639;opacity:0.65;text-transform:uppercase;
  }
</style>
</head>
<body>
  <div class="fox" style="left:-60px;top:160px;width:420px;height:360px"></div>
  <div class="fox" style="right:-50px;bottom:220px;width:460px;height:400px"></div>
  <div class="fox" style="right:60px;top:80px;width:300px;height:250px"></div>
  <div class="grain"></div>
  <div class="frame-outer"></div>
  <div class="frame-inner"></div>

  <div class="content">
    <div class="header">
      <div class="eyebrow">Tamriel Natural History &middot; Plate IV</div>
      <div class="rule"></div>
      <h1>Possible brood care</h1>
      <div class="subtitle">Freshwater crab parallel &mdash; unconfirmed in Skyrim mudcrabs</div>
    </div>

    <div class="fig-bar">
      <span class="fig-lbl">Fig. 1 &middot; Adult underside (supine)</span>
      <span class="fig-sub">6 walking legs &middot; 2 claws &middot; open brood flap</span>
    </div>

    <div class="adult-stage">
      <img class="adult-img" src="parchment_clean/adult_ventral.png" alt="Supine adult freshwater crab with open brood flap"/>
      <svg class="overlay-svg" viewBox="0 0 856 540">
        <!-- Dashed crimson ellipse hugging the golden-amber egg mass inside the open flap -->
        <ellipse cx="428" cy="430" rx="52" ry="37" fill="none" stroke="#8a3324" stroke-width="2.6" stroke-dasharray="6 4"/>
        <!-- Leader: heavier animal-LEFT claw on VIEWER'S RIGHT (supine ventral) -->
        <line x1="664" y1="84" x2="532" y2="116" stroke="#5a432a" stroke-width="1.5"/>
        <circle cx="532" cy="116" r="3.4" fill="#5a432a"/>
        <!-- Leader: lifted abdominal flap (lands on open inner rim below egg mass) -->
        <line x1="644" y1="472" x2="468" y2="472" stroke="#5a432a" stroke-width="1.5"/>
        <circle cx="468" cy="472" r="3.4" fill="#5a432a"/>
        <!-- Connector sweeping down-left from eggs straight toward Study I -->
        <path d="M382,452 C328,494 274,524 222,556" fill="none" stroke="#8a3324" stroke-width="2.3" stroke-dasharray="6 5"/>
        <polygon points="214,561 220,545 231,556" fill="#8a3324"/>
      </svg>
      <div class="callout c-claw"><b>Heavier left claw</b><br/>(viewer&rsquo;s right<br/>when belly-up)</div>
      <div class="callout c-legs"><b>3 walking legs / side</b><br/>Matches Skyrim<br/>crab skeleton</div>
      <div class="callout c-flap"><b>Lifted abdominal flap</b><br/>Eggs attached inside<br/>by fine threads</div>
    </div>

    <div class="studies-hdr">
      <span class="studies-hdr-main">Proposed mudcrab development</span>
      <span class="studies-hdr-sub">Six-legged reconstruction</span>
    </div>

    <div class="studies-row">
      <div class="study">
        <div class="medallion zoom-egg"><img src="parchment_clean/study1_egg.png" alt="Late egg with two dark eyes"/></div>
        <div class="st-title">I &middot; LATE EGG</div>
        <div class="st-desc">Two eyes show through the egg</div>
      </div>
      <div class="arrow">&rarr;</div>
      <div class="study">
        <div class="medallion zoom-hatch"><img src="parchment_clean/study2_hatchling.png" alt="Newly hatched miniature crab"/></div>
        <div class="st-title">II &middot; HATCHLING</div>
        <div class="st-desc">Soft, pale miniature crab</div>
      </div>
      <div class="arrow">&rarr;</div>
      <div class="study">
        <div class="medallion zoom-shelter"><img src="parchment_clean/study3_shelter.png" alt="Juvenile gripping mother's abdominal fold"/></div>
        <div class="st-title">III &middot; SHELTER</div>
        <div class="st-desc">Young grips mother&rsquo;s fold</div>
      </div>
    </div>
  </div>

  <div class="archive-mark">Tamriel Expanded &middot; Survey Archive</div>
</body>
</html>
"""


def build() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    for stem in ("adult_ventral", "study1_egg", "study2_hatchling", "study3_shelter"):
        whiten_parchment_bg(SRC_DIR / f"{stem}.jpg", CLEAN_DIR / f"{stem}.png")
    OUT_HTML.write_text(HTML, encoding="utf-8")
    with tempfile.TemporaryDirectory() as td:
        cmd = [
            EDGE,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--user-data-dir={td}",
            "--window-size=1080,1920",
            "--virtual-time-budget=5000",
            f"--screenshot={OUT_PNG}",
            OUT_HTML.as_uri(),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if r.returncode != 0 or not OUT_PNG.exists():
            raise RuntimeError(f"Edge render failed: rc={r.returncode} {r.stderr}")
    print(f"Wrote {OUT_PNG} ({OUT_PNG.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build()
