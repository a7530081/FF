"""Before/after emission sheet: py -I tests/client/make_emission_sheet.py <out-name> <scene> <view>... (rows = views, columns = emission off / on (single-layer only, shipped) / layered (every constant); hour 00 frames of DayNightCheck.gd tags em-off-<view>, em-on-<view>)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
d = Path(__file__).resolve().parents[2] / "evidence/territories/lighting/daynight"
out, scene, views = sys.argv[1], sys.argv[2], sys.argv[3:]
first = Image.open(d / f"{scene}-{views[0]}-em-off-{views[0]}-00.png")
w, h = first.size[0] // 2, first.size[1] // 2
sheet = Image.new("RGB", (w * 3, h * len(views)))
draw = ImageDraw.Draw(sheet)
for r, v in enumerate(views):
    for c, tag in enumerate(("off", "on", "layered")):
        sheet.paste(Image.open(d / f"{scene}-{v}-em-{tag}-{v}-00.png").convert("RGB").resize((w, h)), (c * w, r * h))
        draw.text((c * w + 6, r * h + 4), f"{v} emission {tag}", fill=(255, 255, 0))
sheet.save(d / out)
