"""Trace a TC starting weapon, apply its IMC variant and reuse the existing player rig."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def value_from_column(sheet, key, source_column):
    column = next(column for column in sheet.columns if column["sourceColumn"] == source_column)
    return sheet.rows[key][column["name"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "tables", "sqpack", "dotnet", "bridge"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--job", choices=["CNJ", "MRD", "GLA"], required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    sys.path.insert(0, str(project / "tools/job_audit"))
    from local_excel import read_sheet, fingerprint

    class_id, scene, part = {"CNJ": (6, "conjurer", "cane"), "MRD": (3, "marauder", "axe"), "GLA": (1, "gladiator", "sword")}[args.job]
    career = read_sheet(args.tables, "ClassJob", row_ids={class_id})
    item_id = value_from_column(career, class_id, 31)
    item = read_sheet(args.tables, "Item", row_ids={item_id})
    item_name = item.rows[item_id]["Column0"]
    model_main = value_from_column(item, item_id, 47)
    weapon, body, variant = ((model_main >> shift) & 0xffff for shift in (0, 16, 32))
    base = f"chara/weapon/w{weapon:04}/obj/body/b{body:04}"
    model_path = f"{base}/model/w{weapon:04}b{body:04}.mdl"
    imc_path = f"{base}/b{body:04}.imc"
    actor = project / "state/conversion-cache/c0101"
    output = actor / "material-v2" / part
    cmd = [str(args.dotnet.resolve()), str(args.bridge.resolve()), str(args.sqpack.resolve())]
    bridge_dir = args.bridge.resolve().parent
    subprocess.run([*cmd, imc_path, str(output / "imc"), "--raw"], cwd=bridge_dir, check=True)
    imc = output / "imc/native-lumina.mdl"
    data = imc.read_bytes()
    count, part_mask = struct.unpack_from("<HH", data)
    if part_mask != 1 or variant > count or len(data) != 4 + (count + 1) * 6:
        raise ValueError("Unexpected weapon variant table")
    material, _, attributes, _, _ = struct.unpack_from("<BBHBB", data, 4 + variant * 6)
    subprocess.run([*cmd, model_path, str(output), "--material-variant", str(material),
                    "--weapon-attribute-mask", str(attributes & 1023)], cwd=bridge_dir, check=True)
    visibility = json.loads((output / "weapon-visibility.json").read_text(encoding="utf-8"))
    config = json.loads((actor / "source-config-starter-materials.json").read_text(encoding="utf-8"))
    weapon_data = {"model": str(output / "model.gltf"), "bone": "n_buki_r", "native_path": model_path,
                   "item_id": item_id, "item_name": item_name, "item_variant": variant, "material_variant": material}
    config["attachments"] = [weapon_data]
    config["appearance_items"].update(main_hand=item_id, main_hand_provenance=f"ClassJob{class_id} -> Item{item_id} -> {hex(model_main)}")
    write_json(actor / f"source-config-{scene}.json", config)
    write_json(project / f"evidence/client/starter-{args.job.lower()}-source.json", {
        "job": args.job, "classJobRow": class_id, "classJobWeaponSourceColumn": 31, "itemModelMainSourceColumn": 47,
        "modelMain": hex(model_main), "sourceTables": career.sources + item.sources, "weapon": weapon_data,
        "imcSourcePath": imc_path, "imc": fingerprint(imc), "visibility": visibility,
        "nativeModel": fingerprint(output / "native-lumina.mdl"), "scope": "Native starter weapon, variant and right-hand attachment. Cast motions and full shader parity are separate."
    })


if __name__ == "__main__":
    main()
