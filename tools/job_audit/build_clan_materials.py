"""Resolve original creator face meshes and material overrides for each TC clan."""
import hashlib
import json
from pathlib import Path
import re
import sys

from build_job_trials import PROJECT, TABLES, save

sys.path.insert(0, str(PROJECT / "tools/engine_route"))
from prepare_town_npcs import Source

EVIDENCE = PROJECT / "evidence/client/creation"


def mesh_materials(source, path):
    original = source.read(path)
    return sorted(set(m.decode("ascii") for m in re.findall(rb"/(mt_[a-z0-9_]+\.mtrl)\x00", original)))


def clan_materials(source, path, folder, tag, base, clan, variant=""):
    if base == clan:
        return {}
    base_tag, clan_tag = f"{tag}{base:04}", f"{tag}{clan:04}"
    result = {}
    for name in mesh_materials(source, path):
        prefix = f"{folder}/{clan_tag}/material/{variant}"
        other = prefix + name.replace(base_tag, clan_tag)
        if source.packed(other) is not None:
            result[name] = other
    return result


def faces(source, menu):
    code = menu["modelRaceCode"]
    clan = menu["tribeId"]
    folder = f"chara/human/{code}/obj/face"
    result = {}
    for row in menu["faces"]:
        face = row["id"]
        template = face + 100 if clan % 2 == 0 else face
        meshes = []
        for candidate in dict.fromkeys([template, face]):
            tag = f"f{candidate:04}"
            path = f"{folder}/{tag}/model/{code}{tag}_fac.mdl"
            if source.packed(path) is not None:
                meshes.append((candidate, path))
        mesh_id, path = meshes[0]
        overrides = clan_materials(source, path, folder, "f", mesh_id, template)
        if mesh_id != template:
            # The secondary clan only supplies a subset of the materials. Its face and the
            # shared mesh have the same native facial skeleton binding.
            templates = source.est("faceskeletontemplate")
            assert overrides and templates[(template,int(code[1:]))] == templates[(mesh_id,int(code[1:]))]
        result[str(face)] = {"meshPath":path,"meshId":mesh_id,"templateFaceId":template,"materialOverrides":overrides}
    return result


def main():
    source = Source(TABLES.parents[2] / "game/sqpack")
    menus = json.loads((EVIDENCE / "tc-creation-identities.json").read_text("utf-8"))["menus"]
    resolved, materials = {}, {}
    for menu in menus:
        code = menu["modelRaceCode"]
        face_rows = faces(source, menu)
        anatomy, body = {}, {}
        if menu["tribeId"] % 2 == 0 and menu["raceId"] in (4,6,7,8):
            kind, tag, suffix, variant = ("zear","z","zer","") if menu["raceId"] == 8 else ("tail","t","til","v0001/")
            folder = f"chara/human/{code}/obj/{kind}"
            mesh = f"{folder}/{tag}0001/model/{code}{tag}0001_{suffix}.mdl"
            anatomy = clan_materials(source, mesh, folder, tag, 1, 101, variant)
            primary = f"mt_{code}b0001_a.mtrl"
            secondary = f"chara/human/{code}/obj/body/b0101/material/v0001/mt_{code}b0101_a.mtrl"
            if source.packed(secondary) is not None:
                body[primary] = secondary
        for group in [anatomy,body] + [f["materialOverrides"] for f in face_rows.values()]:
            for path in group.values():
                raw = source.read(path)
                textures = sorted(set(x.decode("ascii") for x in re.findall(rb"(chara/[a-z0-9_/]+\.tex)\x00",raw)))
                assert textures and all(source.packed(t) is not None for t in textures), path
                materials[path] = {"sha256":hashlib.sha256(raw).hexdigest(),"nativeTextures":textures}
        resolved[str(menu["sourceMenuId"])] = {"modelRaceCode":code,"tribeId":menu["tribeId"],"faces":face_rows,
                                                 "anatomyOverrides":anatomy,"bodyOverrides":body}
    save(EVIDENCE / "tc-clan-materials.json", {"menus":resolved,"materials":materials,
         "sourceReferences":["https://www.xivmodarchive.com/modid/173038"]})
    print(sum(len(v["faces"]) for v in resolved.values()), "TC creator face records,",len(materials),"native material overrides")


if __name__ == "__main__":
    main()
