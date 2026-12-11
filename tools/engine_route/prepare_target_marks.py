"""Recover the TC target cursor and the renderer's target-line masks."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import zlib

from PIL import Image

from prepare_job_trials import BRIDGE, DOTNET, PROJECT
from export_sqpack import entries, extract

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet


TARGET_MASKS = {
    "common/graphics/texture/-target_line.tex": "target-line.png",
    "common/graphics/texture/-target_line_glow.tex": "target-line-glow.png",
}


def source_settings(tables):
    addon = read_sheet(tables, "Addon", row_ids={7575, 7576})
    commands = read_sheet(tables, "TextCommand", row_ids={304, 305})
    settings = {}
    for kind, addon_id, command_id in [("target", 7575, 304), ("link", 7576, 305)]:
        command = commands.rows[command_id]
        settings[kind] = {
            "addon": addon_id,
            "label": addon.rows[addon_id]["Column0"],
            "textCommand": command_id,
            "localCommand": command["Column1"],
            "command": command["Column3"],
        }
    sheets = {
        Path(entry["path"]).name: entry["sha256"]
        for sheet in [addon, commands] for entry in sheet.sources
    }
    return settings, sheets


def original_masks(sqpack, client):
    bank = sqpack / "ffxiv"
    index = dict(entries(bank / "000000.win32.index2"))
    source = []
    for path, name in TARGET_MASKS.items():
        if path.encode() + b"\x00" not in client:
            raise ValueError(f"Missing original renderer reference: {path}")
        key = zlib.crc32(path.encode()) ^ 0xffffffff
        record = index[key]
        with (bank / f"000000.win32.dat{(record & 14) >> 1}").open("rb") as file:
            raw = extract(file, (record & ~15) * 8)[0]
        fmt, width, height = struct.unpack_from("<IHH", raw, 4)
        source.append({
            "nativePath": path,
            "filename": name,
            "index2Hash": f"{key:08x}",
            "nativeSize": [width, height],
            "textureFormat": fmt,
            "rawSha256": hashlib.sha256(raw).hexdigest(),
        })
    return source


def main():
    install = Path("D:/Download/FINAL FANTASY XIV TC")
    sqpack = install / "game/sqpack"
    tables = install / "素材提取/named_tables/exd"
    dest = PROJECT / "state/conversion-cache/ui/targetcursor"
    dest.mkdir(parents=True, exist_ok=True)
    bridge = [DOTNET, BRIDGE, sqpack]
    subprocess.run([*bridge, "ui/uld/targetcursor.uld", dest, "--uld"], check=True)
    client = (install / "game/ffxiv_dx11.exe").read_bytes()
    masks = original_masks(sqpack, client)
    request = [{"nativePath": path, "filename": name} for path, name in TARGET_MASKS.items()]
    batch = dest / "textures.json"
    batch.write_text(json.dumps(request), encoding="utf-8")
    subprocess.run([*bridge, batch, dest, "--texture-batch"], check=True)
    assets = json.loads((dest / "texture-export.json").read_text(encoding="utf-8-sig"))
    if len(assets) != len(request) or any("error" in row for row in assets):
        raise ValueError("Missing target presentation texture.")
    exports = {asset["nativePath"]: asset for asset in assets}
    for row in masks:
        exported = exports[row["nativePath"]]
        if row["rawSha256"] != exported["sourceSha256"]:
            raise ValueError(f"Exported TEX differs from its source: {row['nativePath']}")
        filename = dest / row["filename"]
        row["pngSha256"] = hashlib.sha256(filename.read_bytes()).hexdigest()
        with Image.open(filename) as image:
            rgba = image.convert("RGBA")
            row["rgbaRanges"] = [list(limits) for limits in rgba.getextrema()]
            row["alphaBounds"] = list(rgba.getchannel("A").getbbox())

    settings, sheet_hashes = source_settings(tables)
    proof = {
        "cursor": "ui/uld/targetcursor.uld",
        "targetLineTextures": masks,
        "sourceClientSha256": hashlib.sha256(client).hexdigest(),
        "assetBank": "ffxiv/000000",
        "displaySettings": settings,
        "displaySettingSheets": sheet_hashes,
        "scope": "The two TEX paths occur literally in the installed renderer and resolve in the original common pack. Both carry a white arrow mask. Event timing, runtime tint and enemy linkage need behavioral sources.",
    }
    output = PROJECT / "evidence/client/target-marks-source.json"
    output.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

