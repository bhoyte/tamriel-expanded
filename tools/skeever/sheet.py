"""Contact sheet of chosen grey frames: python tools/skeever/sheet.py out.png 1 200 ..."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2] / "pipeline/skeever/gray"
picks = [int(q) for q in sys.argv[2:]]
wide = 8
sheet = Image.new("RGB", (wide * 236, -(-len(picks) // wide) * 420))
for i, n in enumerate(picks):
    im = Image.open(root / f"{n:04d}.png").convert("RGB").resize((234, 416))
    ImageDraw.Draw(im).text((6, 6), f"{(n - 1) / 24:.1f} s", (255, 255, 0))
    sheet.paste(im, (i % wide * 236, i // wide * 420))
sheet.save(sys.argv[1])
