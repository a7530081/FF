"""Extract the mount list's own icon, focus, passenger and favorite artwork."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
from prepare_target_hud import ENGINE, PROJECT, SQPACK

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from build_job_trials import TABLES, read_sheet


def build():
    folder = PROJECT / "state/conversion-cache/ui/windows/mountnotebook"
    native = "ui/uld/mountnotebook.uld"
    subprocess.run([ENGINE/"dotnet10/dotnet.exe", ENGINE/"cane-bridge/AssetBridge.dll",
                    SQPACK, native, folder, "--uld"], check=True)
    data = json.loads((folder / "mountnotebook-layout.json").read_text("utf-8-sig"))
    out = folder / "entries"
    out.mkdir(exist_ok=True)
    parts = {g["Id"]: g["Parts"] for g in data["parts"]}
    atlas = {a["Id"]: a for a in data["atlas"]}
    components = {c["Id"]: c["Nodes"] for c in data["components"]}
    evidence = {"source": native, "sourceSha256": data["sourceSha256"], "textures": {}}
    nodes = {"frame": (1019, 9), "focus": (1019, 7), "favorite": (1019, 3),
             "favorites-tab": (1022, 2), "row-hover": (1020, 7), "row-selected": (1020, 8),
             "passengers": (None, 89), "mount-tab": (None, 62)}
    for name, (component, node_id) in nodes.items():
        container = components[component] if component else data["widgets"]["Nodes"]
        node = next(n["Node"] for n in container if n["NodeId"] == node_id)
        part = parts[node["PartListId"]][node["PartId"]]
        tex = atlas[part["TextureId"]]
        x, y, w, h = (part[k] for k in ("U", "V", "W", "H"))
        with Image.open(folder / Path(tex["path"]).name) as image:
            tile = image.crop((x, y, x+w, y+h)).convert("RGBA")
        tile.save(out / (name+".png"))
        evidence["textures"][name] = {"componentId": component, "nodeId": node_id,
            "group": node["PartListId"], "part": node["PartId"], "rect": [x, y, w, h],
            "texture": tex["nativePath"], "sha256": tex["sha256"],
            "rgbaSha256": hashlib.sha256(tile.tobytes()).hexdigest()}

    rides = json.loads((PROJECT / "config/travel/mounts.json").read_text("utf-8"))["mounts"]
    rows = read_sheet(TABLES, "MountTransient", row_ids={r["id"] for r in rides})
    ids = [8323, 8324, 8326, 8480, 8487]
    labels = read_sheet(TABLES, "Addon", row_ids=set(ids))
    collection = {"labels": {i: labels.rows[i]["Column0"] for i in ids},
                  "descriptions": {i: r["Column0"] for i, r in rows.rows.items()}}
    (out / "collection.json").write_text(json.dumps(collection, ensure_ascii=False, indent=2), "utf-8")
    evidence.update(descriptionSource="MountTransient(row=Mount.id), column 0", addonRows=ids,
                    mountRows=[r["id"] for r in rides],
                    officialFavorites="https://na.finalfantasyxiv.com/lodestone/topics/detail/cc70f5b1c61174463b431d06424e6be8f2701ef6",
                    officialPassengers="https://na.finalfantasyxiv.com/lodestone/topics/detail/97afed7c0efbbe8260755f948d0cf2b912d71121")
    proof = PROJECT / "evidence/client/collection-windows/mount-entry-sources.json"
    proof.parent.mkdir(parents=True, exist_ok=True)
    proof.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), "utf-8")


if __name__ == "__main__":
    build()
