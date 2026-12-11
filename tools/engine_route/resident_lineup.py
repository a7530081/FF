"""Crop the nine actual client dialogue captures at their projected skeleton heads."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    root = Path(__file__).resolve().parents[2]
    evidence = root / "evidence/client"
    report = json.loads((evidence / "town-origins.json").read_text(encoding="utf-8"))
    if not report["passed"]:
        raise ValueError("Town interaction verification must pass before composing a lineup")
    width, height, label, gap, pad = 340, 312, 44, 8, 14
    sheet = Image.new("RGB", (pad * 2 + width * 3 + gap * 2,
                              pad * 2 + (height + label) * 3 + gap * 2), "#13191d")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("msjh.ttc", 21)
    small = ImageFont.truetype("msjh.ttc", 16)
    for row, (job, city) in enumerate((("THM","烏爾達哈"), ("CNJ","格里達尼亞"), ("MRD","利姆薩・羅敏薩"))):
        contacts = report["origins"][job]["residents"]
        for col, station in enumerate(("quest", "gear", "route")):
            person = contacts[station]
            with Image.open(evidence / "residents" / Path(person["screenshot"]).name) as original:
                w, h = original.size
                fx, fy = person["faceScreen"]
                crop_w = round(h * .44)
                crop_h = round(crop_w * height / width)
                left = max(0, min(w - crop_w, round(fx * w - crop_w / 2)))
                top = max(0, min(h - crop_h, round(fy * h - crop_h * .44)))
                picture = original.crop((left, top, left + crop_w, top + crop_h))
                at = (pad + col * (width + gap), pad + row * (height + label + gap))
                sheet.paste(picture.resize((width, height), Image.Resampling.LANCZOS), at)
            y = at[1] + height + label / 2
            draw.text((at[0] + 6, y), person["name"], fill="#eee8df", font=font, anchor="lm")
            draw.text((at[0] + width - 6, y), city, fill="#c8baa1", font=small, anchor="rm")
    sheet.save(evidence / "residents/resident-lineup.jpg", quality=92, subsampling=0)


if __name__ == "__main__":
    main()
