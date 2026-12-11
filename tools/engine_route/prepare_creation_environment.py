"""Recover the creation sky, floor and aether ribbons from the installed z1c1 effect."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zlib

from prepare_mounts import BRIDGE, DOTNET, PROJECT, SQPACK, write_json
from export_sqpack import entries, extract
from native_vfx import avfx, child

ROOT = "bg/ffxiv/zon_z1/chr/z1c1/level/"
EFFECT = "bg/ffxiv/zon_z1/common/vfx/eff/z1c1_yuka01o.avfx"


def main():
    bank = SQPACK / "ffxiv"
    index = dict(entries(bank / "020000.win32.index2"))
    hashes = {}

    def read(path):
        value = index[zlib.crc32(path.encode("ascii")) ^ 0xffffffff]
        with (bank / f"020000.win32.dat{(value & 14) >> 1}").open("rb") as stream:
            data = extract(stream, (value & ~15) * 8)[0]
        hashes[path] = hashlib.sha256(data).hexdigest()
        return data

    if (ROOT + "vfx.lgb").encode() not in read(ROOT + "z1c1.lvb") or EFFECT.encode() not in read(ROOT + "vfx.lgb"):
        raise ValueError("Installed character creation scene no longer references the selected effect")
    effect = avfx(read(EFFECT))
    particles = [node for node in effect["tree"] if node["tag"] == "Ptcl"]
    dest = PROJECT / "state/conversion-cache/creation/environment"
    dest.mkdir(parents=True, exist_ok=True)
    layers, textures = [], {}
    for index in (1, 4, 5, 21):
        particle = particles[index]
        mesh_id = int(child(child(particle, "Data"), "MdNo")["rawHex"], 16)
        texture_id = int(child(child(particle, "TC1"), "TLst")["rawHex"], 16)
        path = effect["textures"][texture_id]
        textures[path] = Path(path).stem + ".png"
        model = effect["models"][mesh_id]
        layers.append({"particle": index, "model": mesh_id, "texture": textures[path],
                       "tint": child(child(child(particle, "Col"), "RGB"), "Keys")["keys"][0]["data"],
                       "positions": [v["position"][:3] for v in model["vertices"]],
                       "uvs": [v["uvs"][0] for v in model["vertices"]],
                       "opacity": [v["colorBytes"][3] for v in model["vertices"]], "indices": model["triangles"]})
    requests = [{"nativePath": path, "filename": name} for path, name in textures.items()]
    write_json(dest / "environment-textures.json", requests)
    subprocess.run([DOTNET, BRIDGE, SQPACK, dest / "environment-textures.json", dest, "--texture-batch"], check=True)
    write_json(dest / "environment.json", layers)
    write_json(PROJECT / "evidence/client/creation/aetherial-source.json", {
        "scene": ROOT + "z1c1.lvb", "hashes": hashes,
        "textures": json.loads((dest / "texture-export.json").read_text("utf-8")),
        "layers": [{k: v for k, v in row.items() if k not in ("positions", "uvs", "indices", "opacity")}
                   | {"triangles": len(row["indices"])} for row in layers],
        "scope": "Original embedded sky, two ribbon surfaces and floor. Godot approximates additive mixing and animation."})


if __name__ == "__main__":
    main()
