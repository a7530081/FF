"""Build the c0101 creation parts from their original TC meshes and available partial skeletons."""
import hashlib
import json

from prepare_mounts import ACTOR, ENGINE, PROJECT, SQPACK, Source, run, write_json
from prepare_player_races import CLANS, INDEX, hair_materials, shape

CACHE = PROJECT/"state/conversion-cache/creation/appearance"


def main():
    source = Source(SQPACK)
    settings = json.loads((PROJECT/"config/characters/appearance.json").read_text("utf-8-sig"))["models"]["c0101"]
    menu = next(m for m in json.loads(INDEX.read_text("utf-8-sig"))["menus"] if m["sourceMenuId"] == 0)
    menu["clan"] = json.loads(CLANS.read_text("utf-8-sig"))["menus"]["0"]
    parts = []
    for kind in ("face", "hair"):
        for option in settings[kind+"Ids"]:
            part = shape(source, menu, kind, option)
            if "nativeSkeleton" in part:
                part["skeletonSha256"] = hashlib.sha256(source.read(part["nativeSkeleton"])).hexdigest()
            parts.append(part)
    materials = hair_materials(source, parts)
    write_json(CACHE/"hair-materials.json", materials)
    write_json(CACHE/"source-parts.json", parts)
    run([next((ENGINE/"godot").glob("*console.exe")), "--headless", "--log-file", CACHE/"build.log",
         "--path", ACTOR, "--script", "build_player_appearance.gd", "--", PROJECT])
    proof = json.loads((CACHE/"manifest.json").read_text("utf-8"))
    fields = ("kind", "option", "native", "template", "nativeSkeleton", "modelSha256", "skeletonSha256")
    write_json(PROJECT/"evidence/client/creation/appearance-source.json", {
        "race": "c0101", "face": settings["faceIds"], "hair": settings["hairIds"],
        "sources": [{k: p[k] for k in fields if k in p} for p in parts],
        "built": proof, "hairMaterials": materials,
        "creatorMenuEvidence": "evidence/client/creation/appearance-portraits.json",
        "scope": "Native c0101 creator models. Short hairstyles with no external partial skeleton bind directly to the body rig."
    })


if __name__ == "__main__":
    main()
