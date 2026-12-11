"""Check resident garments against local stain rows, source indices and the undyed bake."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image

from prepare_town_npcs import PROJECT, TOWNS, Source, SLOTS

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet


def read(path):
    return json.loads(path.read_text("utf-8"))


def stm_diffuse(table, template, stain):
    """Independent check of the 7.x legacy STM's direct or indexed half-float triples."""
    version, count = struct.unpack_from("<HH", table, 2)
    assert version == 0x101 and struct.unpack_from("<H", table, 10)[0] == 0
    keys = struct.unpack_from(f"<{count}I", table, 8)
    offset = struct.unpack_from("<I", table, 8 + 4 * (count + keys.index(template)))[0]
    start = 8 + count * 8 + offset * 2
    length = struct.unpack_from("<H", table, start)[0] * 2
    start += 10
    if length == 0:
        return (0, 0, 0)
    if length == 6:
        index = 0
    elif length == 6 * 254:
        index = stain - 1
    else:
        index = table[start + length - 254 + stain] - 1
        if index < 0 or 6 * (index + 1) > length - 254:
            return (0, 0, 0)
    return struct.unpack_from("<3e", table, start + index * 6)


def albedo(gltf, material):
    texture = material["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    return gltf["images"][gltf["textures"][texture]["source"]]["uri"]


def material_check(part, plain, selected, tables):
    gltf = read(part / "model.gltf")
    dependencies = read(part / "evidence.json")["dependencies"]
    results = []
    for material in gltf["materials"]:
        name = material["name"]
        if "baseColorTexture" not in material["pbrMetallicRoughness"]:
            continue
        texture = albedo(gltf, material)
        before = np.array(Image.open(plain / texture).convert("RGBA"))
        after = np.array(Image.open(part / texture).convert("RGBA"))
        changed = np.any(before[:, :, :3] != after[:, :, :3], axis=2)
        assert np.array_equal(before[:, :, 3], after[:, :, 3]), f"Coverage changed for {name}"
        evidence = next((d for d in dependencies if d.get("path") == name and d.get("nativeStain")), None)
        if not evidence:
            assert not changed.any(), f"Unselected material changed: {name}"
            continue
        stain = evidence["nativeStain"]
        assert stain["sha256"] == sha256(tables).hexdigest() and stain["stains"] == selected
        rows = []
        for row in stain["rows"]:
            assert row["stain"] == selected[row["channel"]] and row["writes"] > 0
            if row["flags"] & 1:
                rgb = stm_diffuse(tables, row["template"], row["stain"])
                assert np.allclose(rgb, row["diffuseLinear"], atol=1e-7), (name, row, rgb)
                rows.append(row["row"])
        if not rows:
            assert not changed.any()
            continue
        index_path = next(m["Path"] for m in evidence["dependencies"] if m["Usage"] == "Index")
        index_file = next(d["converted"] for d in dependencies if d.get("path") == index_path)
        with Image.open(part / index_file) as source:
            index = np.array(source.convert("RGB"))
        h, w = before.shape[:2]
        red, green = (index[(np.arange(h) * index.shape[0] // h)[:, None],
                            (np.arange(w) * index.shape[1] // w)[None, :], i] for i in (0, 1))
        even = np.rint(red / 17).astype(int) * 2
        selected_pixels = (np.isin(even, rows) & (green > 0)) | (np.isin(even + 1, rows) & (green < 255))
        assert not np.any(changed & ~selected_pixels), f"Non-dyeable texel changed in {name}"
        results.append({"material":name, "materialSha256":evidence["sourceSha256"], "colorIndex":index_path,
                        "diffuseRows":rows, "availablePixels":int(selected_pixels.sum()), "changedPixels":int(changed.sum()),
                        "changedVisiblePixels":int(np.sum(changed & (after[:, :, 3] > 51))),
                        "outsideMaskChanges":int(np.sum(changed & ~selected_pixels)),
                        "albedo":str((part / texture).relative_to(PROJECT)).replace("\\", "/")})
    return results


def main(args):
    towns = read(PROJECT / "evidence/towns/resident-sources.json")["towns"]
    stm_path = "chara/base_material/stainingtemplate.stm"
    stm = Source(args.sqpack).read(stm_path)
    garments = []
    stain_ids = set()
    for city, residents in towns.items():
        for station, resident in residents.items():
            scene = TOWNS / city / "npcs" / (station + ".scn")
            recipe = read(TOWNS / "npc-assets" / city / (station + ".json"))
            for field, suffix, _ in SLOTS:
                selected = [resident["equipment"][k + field] for k in ("Dye", "Dye2")]
                if not any(selected):
                    continue
                part = next(p for p in recipe["parts"] if p["native"].endswith("_" + suffix + ".mdl"))
                folder = Path(part["model"]).parent
                base_name = Path(part["native"]).stem + f"-v{part['material_variant']:04}"
                assert folder.name == base_name + f"-d{selected[0]:03}-{selected[1]:03}"
                materials = material_check(folder, folder.parent / base_name, selected, stm)
                assert materials and any(m["changedVisiblePixels"] for m in materials), (city, station, field)
                stain_ids.update(filter(None, selected))
                garments.append({"city":city, "station":station, "name":resident["residentName"], "baseId":resident["baseId"],
                                 "gearSource":resident["equipmentSource"], "slot":field, "nativeModel":part["native"],
                                 "scene":scene.relative_to(PROJECT).as_posix(), "stains":selected, "materials":materials})
    dye = read_sheet(args.tables, "Stain", row_ids=stain_ids)
    assert set(dye.rows) == stain_ids and garments
    report = {"passed":True, "sourceSTM":stm_path, "stmSha256":sha256(stm).hexdigest(),
              "stainSources":dye.sources, "names":{k:v["Column0"] for k,v in dye.rows.items()}, "garments":garments}
    target = PROJECT / "evidence/towns/resident-stains.json"
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"Verified {len(garments)} tinted garment entries and {len(stain_ids)} native dyes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqpack", type=Path, default=Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack"))
    parser.add_argument("--tables", type=Path, default=Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
    main(parser.parse_args())
