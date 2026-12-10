"""Regenerate the README images from the demo report and the chart examples.

Run from the repo root:  python docs/build_images.py
Needs python-docx, matplotlib, LibreOffice (soffice) and poppler (pdftoppm).
"""
import io
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "strategy-report" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import charts as C  # noqa: E402
import report as R  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

DOCS = ROOT / "docs"


def report_pages():
    tmp = Path(tempfile.mkdtemp())
    docx = tmp / "demo.docx"
    R.main([str(ROOT / "skills" / "strategy-report" / "examples" / "demo.md"), "-o", str(docx), "--pdf"])
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "3", str(docx.with_suffix(".pdf")), str(tmp / "p")], check=True)
    for k in (1, 2, 3):
        Image.open(tmp / f"p-{k}.png").convert("RGB").save(DOCS / f"example-report-p{k}.png", optimize=True)


def gallery(names=("dumbbell", "slope", "fan", "waterfall", "line", "mix")):
    theme = R.make_theme("mono")
    try:
        font = ImageFont.truetype("Georgia Bold.ttf", 22)
    except OSError:
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 22)
        except OSError:
            font = ImageFont.load_default()
    tiles = []
    for name in names:
        spec = R.chart_spec(name, C.CHARTS[name]["example"].split("\n"), 1)
        im = Image.open(io.BytesIO(C.render(spec, theme, dpi=110))).convert("RGB")
        im.thumbnail((620, 360))
        tile = Image.new("RGB", (660, 420), "white")
        tile.paste(im, ((660 - im.width) // 2, 50 + (360 - im.height) // 2))
        ImageDraw.Draw(tile).text((20, 14), name, fill=(26, 26, 26), font=font)
        tiles.append(tile)
    pad = 14
    sheet = Image.new("RGB", (3 * 660 + 4 * pad, 2 * 420 + 3 * pad), (232, 232, 232))
    for k, tile in enumerate(tiles):
        sheet.paste(tile, (pad + (k % 3) * (660 + pad), pad + (k // 3) * (420 + pad)))
    sheet.save(DOCS / "chart-gallery.png", optimize=True)


if __name__ == "__main__":
    report_pages()
    gallery()
    print("wrote", ", ".join(sorted(p.name for p in DOCS.glob("*.png"))))
