"""Join the 32 TC creator menus to playable race, tribe, gender and native body codes."""
import json
import os
import sys

from build_job_trials import PROJECT, TABLES, save
from local_excel import fingerprint, read_sheet

sys.path.insert(0,str(PROJECT/"tools/asset_formats"))
from npc_palette import customize_scale, model_color, shared_page_count


def options(row, label):
    offset = next(slot * 117 for slot in range(28) if row[f"Column{slot * 117}"] == label)
    for i in range(100):
        value = row[f"Column{offset + 3 + i}"]
        if value:
            yield i + 1, value


def rendered_options(menu_id, code, race, tribe, gender, legacy_model):
    if menu_id == 0:
        verified = PROJECT / "state/conversion-cache/creation/appearance/verified-options.json"
        if verified.is_file():
            return json.loads(verified.read_text("utf-8"))
        return legacy_model
    folder = PROJECT / "state/conversion-cache/creation/races" / str(menu_id)
    report_path = folder / "render-check.json"
    if not report_path.is_file():
        return {}
    report = json.loads(report_path.read_text("utf-8"))
    if not report.get("passed"):
        return {}
    manifest = json.loads((folder / "manifest.json").read_text("utf-8"))
    assert report["row"] == menu_id and set(report["jobs"]) == {"THM","CNJ","MRD","ARC"}
    assert [manifest[key] for key in ("sourceMenuId","modelRaceCode","raceId","tribeId","gender")] == [
        menu_id, code, race, tribe, gender]
    assert set(manifest["scenes"]) == {"THM","CNJ","MRD","ARC"}
    for job, scene in manifest["scenes"].items():
        assert scene == f"{job}.scn" and (folder / scene).stat().st_size > 0
        rendered = report["jobs"][job]
        assert rendered["sourceMenuId"] == menu_id and rendered["skinBindings"]
        assert rendered["rig"] == f"chara/human/{code}/skeleton/base/b0001/skl_{code}b0001.sklb"
        checks = {(r["kind"], r["id"]) for r in rendered["optionChecks"] if r["matches"]}
        expected = {(slot, n) for slot in ("face","hair") for n in manifest[slot+"Ids"]}
        if checks != expected:
            return {}  # This actor has been rebuilt and is awaiting its new rendering check.
    for slot, ids in (("face",manifest["faceIds"]), ("hair",manifest["hairIds"])):
        assert ids
        for part in ids:
            key = f"{slot}-{part}"
            assert manifest["appearance"][key]["triangles"] > 0
            assert (folder / "appearance" / (key + ".scn")).stat().st_size > 0
    return manifest


def main():
    races = read_sheet(TABLES, "Race")
    tribes = read_sheet(TABLES, "Tribe")
    menus = read_sheet(TABLES, "CharaMakeType")
    customize = read_sheet(TABLES, "CharaMakeCustomize")
    # The Hyur tribes have distinct skeleton families. The order of Race rows differs from the asset code order.
    base_codes = {2:5, 3:11, 4:7, 5:9, 6:13, 7:15, 8:17}
    path = PROJECT / "config/characters/appearance.json"
    config = json.loads(path.read_text("utf-8"))
    cmp_path=PROJECT/"state/conversion-cache/towns/human-palette/native-lumina.mdl"
    identities, source = [], []
    for i,row in sorted(menus.rows.items()):
        race,tribe,gender = [row[f"Column{k}"] for k in (3365,3366,3367)]
        body = (1 if tribe == 1 else 3) if race == 1 else base_codes[race]
        code = f"c{(body + gender) * 100 + 1:04}"
        faces = [{"id":slot + (4 if race == 7 else 0), "iconId":icon} for slot,icon in options(row,238)]
        hairs = []
        for _,entry in options(row,234):
            h = customize.rows[entry]
            assert not h["Column6"] and not h["Column3"] and not h["Column2"], ("Unexpected gated creator hairstyle",i,entry)
            hairs.append({"id":h["Column4"],"iconId":h["Column0"],"requiredFaceId":h["Column5"],"rowId":entry,
                          "availableAtCreation":True,"unlockLink":h["Column3"]})
        ready = rendered_options(i, code, race, tribe, gender, config["models"]["c0101"])
        face_ids = [int(n) for n in ready.get("faceIds",[])]
        hair_ids = [int(n) for n in ready.get("hairIds",[])]
        assert set(face_ids) <= {f["id"] for f in faces} and set(hair_ids) <= {h["id"] for h in hairs}
        assert ("modelRaceCode" not in ready or ready["modelRaceCode"]==code) and bool(face_ids)==bool(hair_ids)
        # A rendered Hrothgar face is selectable only when the row also has an original compatible hairstyle.
        face_ids = [face for face in face_ids if any(h["id"] in hair_ids and h["requiredFaceId"] in (0,face) for h in hairs)]
        hair_ids = [hair for hair in hair_ids if any(h["id"]==hair and (not h["requiredFaceId"] or h["requiredFaceId"] in face_ids) for h in hairs)]
        restrictions={str(h["id"]):h["requiredFaceId"] for h in hairs if h["id"] in hair_ids and h["requiredFaceId"]}
        default_face=ready.get("defaultFaceId", (face_ids or [faces[0]["id"]])[0])
        default_hair=ready.get("defaultHairId", next(h["id"] for h in hairs if h["requiredFaceId"] in (0, default_face)
                               and (not hair_ids or h["id"] in hair_ids)))
        assert not face_ids or (default_face in face_ids and default_hair in hair_ids
                                and restrictions.get(str(default_hair),default_face)==default_face)
        identity={"sourceMenuId":i,"raceId":race,"tribeId":tribe,"gender":gender,
                  "raceName":races.rows[race]["Column0"],"tribeName":tribes.rows[tribe]["Column0"],
                  "modelRaceCode":code,"available":bool(face_ids),"faceIds":face_ids,"hairIds":hair_ids,
                  "defaultFaceId":default_face, "defaultHairId":default_hair,
                  "hairFaceRequirements":restrictions,"heightMin":customize_scale(cmp_path,race,gender,tribe,0),
                  "heightMax":customize_scale(cmp_path,race,gender,tribe,100)}
        assert 0 < identity["heightMin"] <= identity["heightMax"] < 3
        identities.append(identity)
        source.append({"sourceMenuId":i,"raceId":race,"tribeId":tribe,"gender":gender,"modelRaceCode":code,
                       "faces":faces,"hairs":hairs})
    assert len(identities)==32 and len({r["modelRaceCode"] for r in identities})==18
    assert len({(r["raceId"],r["tribeId"],r["gender"]) for r in identities})==32
    config["identities"]=identities
    config["models"]["c0101"]={key:identities[0][key] for key in ("faceIds","hairIds")}
    cmp=cmp_path.read_bytes()
    interface=1+shared_page_count(cmp)//2
    highlights=[]
    for index in range(192):
        color=model_color(cmp,1,0,"highlight",index)[:3].hex().upper()
        offset=interface*1024+4*index
        highlights.append({"index":index,"color":"#"+color,"swatch":"#"+cmp[offset:offset+3].hex().upper()})
    config["hairHighlightColors"]=list(dict.fromkeys(s["color"] for s in highlights))
    temp=path.with_suffix(f".{os.getpid()}.tmp")
    save(temp,config)
    temp.replace(path)
    save(PROJECT/"state/conversion-cache/creation/appearance/colors/highlights.json",{
        "native":"chara/xls/charamake/human.cmp","sha256":fingerprint(cmp_path)["sha256"],
        "nativePage":1,"swatchPage":interface,"swatches":highlights})
    save(PROJECT/"evidence/client/creation/tc-creation-identities.json",{"menus":source,
        "sheets":{s.name:s.sources for s in (races,tribes,menus,customize)},
        "heightSource":{"nativePath":"chara/xls/charamake/human.cmp",**fingerprint(cmp_path)},
        "sourceReferences":["https://www.ffxiv.com.tw/web/intro/guide/game_manual/start/",
          "https://www.ffxiv.com.tw/web/intro/races/index.html",
          "https://github.com/Ottermandias/Penumbra.GameData/blob/main/Enums/Race.cs",
          "https://github.com/imchillin/Anamnesis/issues/1391"]})
    print(f"32 TC creator identities, 18 skeleton families, {sum(r['available'] for r in identities)} verified playable identities")


if __name__ == "__main__":
    main()
