"""Verify the four native personal enmity symbols through actual multiplayer combat."""
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
from check_story_play import run_client_check


def compare_rows():
    folder = Path(__file__).resolve().parents[2] / "evidence/client/controls"
    observations = json.loads((folder / "enmity-list.json").read_text("utf-8"))["observations"]
    comparison = Image.new("RGB", (460, 192), "#111924")
    label = ImageDraw.Draw(comparison)
    font = ImageFont.load_default(size=17)
    for index, level in enumerate(("low", "rising", "high", "self")):
        row = observations["threat-" + level]
        x, y, width, height = map(int, row["rowRect"])
        with Image.open(folder / f"enmity-{level}.png") as screenshot:
            crop = screenshot.crop((x - 3, y - 3, x + width + 3, y + height + 3))
            comparison.paste(crop, (2, 3 + index * 48))
        values = f"{int(row['playerEnmity'])} / {int(row['otherEnmity'])}"
        label.text((285, 12 + index * 48), values, font=font, fill="#e1e4e5")
    comparison.save(folder / "enmity-symbols.png")


if __name__ == "__main__":
    run_client_check("enmity-list", Path(__file__).with_name("check_enmity_list.gd").resolve(), __doc__)
    if "--render" in sys.argv:
        compare_rows()
