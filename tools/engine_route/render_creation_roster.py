"""Lay out the 32 verified original character previews from the actual creation form."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[2]
FOLDER = PROJECT / "evidence/client/creation/identity-selection"


def main():
    check = json.loads((FOLDER / "checks.json").read_text("utf-8"))
    if not check["passed"] or len(check["identities"]) != 32:
        raise ValueError("All 32 identity selections must pass the client check first")
    roster = Image.new("RGB", (1000, 1992), "#151c28")
    draw = ImageDraw.Draw(roster)
    labels = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc", 18)
    for identity in check["identities"]:
        menu = identity["row"]
        x, y = menu % 4 * 250, menu // 4 * 249
        with Image.open(FOLDER / f"menu-{menu:02}.png") as screen:
            w, h = screen.size
            tile = screen.crop((int(w*.32),int(h*.19),int(w*.68),int(h*.86)))
            tile.thumbnail((246,213),Image.Resampling.LANCZOS)
            roster.paste(tile,(x+(250-tile.width)//2,y))
        sex = "女" if identity["gender"] else "男"
        draw.text((x+125,y+225),f"{identity['name']} · {identity['clan']} · {sex}",font=labels,fill="#ede1bd",anchor="mm")
    roster.save(FOLDER / "roster.jpg",quality=93)


if __name__ == "__main__":
    main()
