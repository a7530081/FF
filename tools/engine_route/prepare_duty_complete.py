"""Export the localized Duty Complete graphic and inspect its original Image ULD."""
import argparse
import hashlib
import json
import shutil
import struct
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from prepare_mounts import BRIDGE, DOTNET, PROJECT, SQPACK, TABLES, read_sheet, run, write_json


CACHE = PROJECT / "state/conversion-cache/ui/duty-complete"
EVIDENCE = PROJECT / "evidence/client/duty-complete"
IMAGE_ID = 120022
TEXTURE = f"ui/icon/120000/tc/{IMAGE_ID}.tex"
LAYOUT = "ui/uld/image.uld"
ENGLISH_URL = "https://v2.xivapi.com/api/asset?path=ui/icon/120000/en/120022.tex&format=png"
ENGLISH_HASH = "795271adc9fd971ad2f6d780003d51c2499bc21dfc2afa5f79ba0690911d858c"


def timeline_data(data):
    """Only the four key-group formats actually used by Image.uld are needed."""
    tag = data.index(b"tlhd0100")
    count, = struct.unpack_from("<I", data, tag + 8)
    timeline_start = tag + 16
    result = []
    formats = {(0, 25): ("label", "<HBB"), (2, 1): ("scale", "<ff"),
               (3, 6): ("alpha", "<B"), (4, 24): ("multiplyAndAddRgb", "<6h")}
    for _ in range(count):
        timeline_id, size, group1_count, group2_count = struct.unpack_from("<IIHH", data, timeline_start)
        timeline = {"id": timeline_id, "frameSets": []}
        frame_start = timeline_start + 12
        for group in range(group1_count + group2_count):
            first, last, frame_size, track_count = struct.unpack_from("<IIII", data, frame_start)
            frame_set = {"group": 1 if group < group1_count else 2, "first": first, "last": last, "tracks": {}}
            track_start = frame_start + 16
            for _ in range(track_count):
                usage, kind, track_size, key_count = struct.unpack_from("<4H", data, track_start)
                name, fmt = formats[(usage, kind)]
                keys = []
                key_start = track_start + 8
                for _ in range(key_count):
                    frame, key_size, interp, _, acceleration, deceleration = struct.unpack_from(
                        "<IHBBff", data, key_start)
                    values = [round(v, 6) for v in struct.unpack_from(fmt, data, key_start + 16)]
                    keys.append({"frame": frame, "value": values[0] if len(values) == 1 else values,
                                 "interpolation": interp, "acceleration": acceleration, "deceleration": deceleration})
                    key_start += key_size
                if key_start != track_start + track_size:
                    raise ValueError(f"Invalid Image ULD {name} track size")
                frame_set["tracks"][name] = keys
                track_start += track_size
            if track_start != frame_start + frame_size:
                raise ValueError("Invalid Image ULD frame size")
            timeline["frameSets"].append(frame_set)
            frame_start += frame_size
        if frame_start != timeline_start + size:
            raise ValueError("Invalid Image ULD timeline size")
        result.append(timeline)
        timeline_start += size
    return result


def comparison(tc, reference):
    if hashlib.sha256(reference.read_bytes()).hexdigest() != ENGLISH_HASH:
        raise ValueError("Unexpected English reference hash")
    original = EVIDENCE / "reference-en.png"
    if reference.resolve() != original.resolve():
        shutil.copyfile(reference, original)
    canvas = Image.new("RGB", (900, 376), (28, 32, 42))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=17)
    with Image.open(original) as english:
        for y, label, banner in [(0, "Taiwan client  /  120022", tc), (188, "English client  /  120022", english)]:
            draw.text((16, y + 10), label, font=font, fill=(210, 219, 230))
            image = banner.convert("RGBA")
            image.thumbnail((850, 184), Image.Resampling.LANCZOS)
            canvas.paste(image, ((canvas.width - image.width) // 2, y + 6), image)
    canvas.save(EVIDENCE / "tc-english.png")
    return {"sameImageId": IMAGE_ID, "englishNativePath": "ui/icon/120000/en/120022.tex",
            "referenceUrl": ENGLISH_URL, "referencePngSha256": ENGLISH_HASH, "tcText": "完成！",
            "englishText": "DUTY COMPLETE", "comparison": "tc-english.png"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--english-reference", type=Path, default=EVIDENCE / "reference-en.png",
                        help="Optional decoded English texture for a bilingual reference image")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    sheet = read_sheet(TABLES, "ScreenImage")
    rows = [{"id": i, "Image": row["Column0"], "Jingle": row["Column1"], "Type": row["Column2"],
             "Lang": row["Column3"]} for i, row in sheet.rows.items() if row["Column0"] == IMAGE_ID]
    if not any(r["id"] == 4 and r["Lang"] for r in rows):
        raise ValueError("Localized ScreenImage/4 no longer points to the verified graphic")
    with tempfile.TemporaryDirectory(prefix="duty-banner-") as scratch:
        work = Path(scratch)
        batch = work / "texture.json"
        write_json(batch, [{"nativePath": TEXTURE, "filename": "banner-tc.png"}])
        run([DOTNET, BRIDGE, SQPACK, batch, CACHE, "--texture-batch"])
        texture, = json.loads((CACHE / "texture-export.json").read_text("utf-8"))
        run([DOTNET, BRIDGE, SQPACK, LAYOUT, work, "--uld"])
        layout = json.loads((work / "image-layout.json").read_text("utf-8"))
        run([DOTNET, BRIDGE, SQPACK, LAYOUT, work, "--raw"])
        blob = (work / "native-lumina.mdl").read_bytes()
        if hashlib.sha256(blob).hexdigest() != layout["sourceSha256"]:
            raise ValueError("Inconsistent ULD export")
        nodes = [{k: n[k] for k in ("NodeId", "NodeType", "W", "H", "OriginX", "OriginY", "Alpha", "TimelineId")}
                 for n in layout["widgets"]["Nodes"]]
        presentation = {"source": LAYOUT, "sourceSha256": layout["sourceSha256"], "nodes": nodes,
                        "atlasCount": len(layout["atlas"]), "partCount": len(layout["parts"]),
                        "timelines": timeline_data(blob), "timeUnit": "native ULD frame"}
    write_json(CACHE / "presentation.json", presentation)
    png = CACHE / "banner-tc.png"
    if hashlib.sha256(png.read_bytes()).hexdigest() != texture["outputSha256"]:
        raise ValueError("Inconsistent localized PNG")
    with Image.open(png) as tc:
        alpha = tc.getchannel("A")
        if tc.size != (texture["width"], texture["height"]) or alpha.getextrema() != (0, 255):
            raise ValueError("Lost native size or transparency")
        other = comparison(tc, args.english_reference) if args.english_reference.is_file() else None
        source = {"screenImageRows": rows, "columns": sheet.columns, "sheetFiles": sheet.sources,
                  "schemaReference": "https://v2.xivapi.com/api/sheet/ScreenImage/4",
                  "localizedAsset": {**texture, "path": png.relative_to(PROJECT).as_posix(),
                                     "alphaBounds": alpha.getbbox()}, "comparison": other, "imageLayout": presentation,
                  "verified": "Same image ID in local TC data and the visually verified English Duty Complete graphic.",
                  "limits": ["Three TC ScreenImage rows select this graphic. The original ordinary duty director's selected row is unconfirmed.",
                             "ScreenImage/4 Jingle is -1. Audio triggered by the duty director is independent and unverified.",
                             "Image.uld has a dynamic image node. A direct ScreenImage Type-to-ULD link and the client playback rate in seconds remain unverified."]}
    write_json(EVIDENCE / "source.json", source)
    print(f"Exported localized image {IMAGE_ID}, {len(rows)} matching rows, {len(presentation['timelines'])} ULD timelines")


if __name__ == "__main__":
    main()
