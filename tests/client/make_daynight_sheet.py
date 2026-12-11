"""Contact sheet: py -I tests/client/make_daynight_sheet.py <scene> <view> <out-name> <tag> [hours csv] [columns] [divisor]
Frames <scene>-<view>-<tag>-<HH or HHMM>.png of tests/client/DayNightCheck.gd laid out in a grid (default hours 6,12,18,0)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
d = Path(__file__).resolve().parents[2] / "evidence/territories/lighting/daynight"
scene, view, out, tag = sys.argv[1:5]
hours = (sys.argv[5] if len(sys.argv) > 5 else "6,12,18,0").split(",")
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 2
div = int(sys.argv[7]) if len(sys.argv) > 7 else 2     # frame size divisor
def name(h):
    v = float(h)
    return "%02d" % int(v) if v == int(v) else "%02d%02d" % (int(v), round((v - int(v)) * 60))
first = Image.open(d / f"{scene}-{view}-{tag}-{name(hours[0])}.png")
w, h = first.size[0] // div, first.size[1] // div
rows = (len(hours) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows))
draw = ImageDraw.Draw(sheet)
for i, hv in enumerate(hours):
    n = name(hv)
    im = Image.open(d / f"{scene}-{view}-{tag}-{n}.png").convert("RGB").resize((w, h))
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y))
    draw.text((x + 6, y + 4), f"{n[:2]}:{n[2:] or '00'} {scene} {view}", fill=(255, 255, 0))
sheet.save(d / out)
