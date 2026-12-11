"""Join observed Sastasha spawns to the TC sheets, local field cache and source presentation."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.request import urlopen

from prepare_mounts import PROJECT, TABLES, read_sheet
from prepare_sastasha_rooms import BG, ROOT, ROOMS

MODS="https://raw.githubusercontent.com/awgil/ffxiv_bossmod/6e74941cb3ad427f04422e98bb1eb348433d8098/BossMod.Modules/RealmReborn/Dungeon/D01Sastasha/"
SOURCES={"sapphire-s1d1.json":"https://raw.githubusercontent.com/SapphireServer/Sapphire/620aed104d06943b229c1dd2d18e60fd5088d76d/data/bnpcs/s1d1/s1d1.json"}
for filename in ("D011Chopper.cs","D012CaptainMadison.cs","D013DennTheOrcatoothed.cs"):
    SOURCES[filename]=MODS+filename
OBSERVED={411:("D011Chopper.cs",[351]),413:("D012CaptainMadison.cs",[]),416:("D012CaptainMadison.cs",[9]),
          417:("D013DennTheOrcatoothed.cs",[556]),418:("D013DennTheOrcatoothed.cs",[555,835])}


def load(path):
    return json.loads(path.read_text("utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(fetch=False):
    community=ROOT/"community"
    community.mkdir(parents=True,exist_ok=True)
    for filename,url in SOURCES.items():
        if fetch and not (community/filename).exists():
            with urlopen(url,timeout=30) as response:
                data=response.read()
            (community/filename).write_bytes(data)
    authority_evidence=load(community/"sapphire-s1d1.json")
    spawn=[item["baseInfo"] for group in authority_evidence.values() for item in group["bnpcs"].values()]
    cfc=read_sheet(TABLES,"ContentFinderCondition",row_ids={4}).rows[4]
    territory=read_sheet(TABLES,"TerritoryType",row_ids={1036}).rows[1036]
    assert cfc["Column53"]==1036 and "bg/"+territory["Column1"]==BG+"/level/s1d1"
    bases=read_sheet(TABLES,"BNpcBase",row_ids=set(OBSERVED)).rows
    models=load(ROOT/"enemies.json").values()
    action_ids={a for _,ids in OBSERVED.values() for a in ids}
    actions=read_sheet(TABLES,"Action",PROJECT/"tools/job_audit/schemas",row_ids=action_ids).rows
    actors=[]
    for bid,(module,ids) in OBSERVED.items():
        found=[row for row in spawn if row["baseId"]==bid]
        assert found and len({row["nameId"] for row in found})==1
        name_id=found[0]["nameId"]
        name=read_sheet(TABLES,"BNpcName",row_ids={name_id}).rows[name_id]["Column0"]
        bindings=next(row for row in models if row.get("baseId")==bid or bid in row.get("baseIds",[]))
        assert bindings["nameId"]==name_id
        raw=bases[bid]
        module_text=(community/module).read_text("utf-8-sig")
        assert re.search(r"=\s*0x0*"+f"{bid:X}"+r"\s*,",module_text,re.I)
        attacks=[]
        for aid in ids:
            assert re.search(r"=\s*"+str(aid)+r"\s*,",module_text)
            binding=bindings["animations"]["attacks"]["sastasha-action."+str(aid)]
            action=actions[aid]
            attacks.append({"action":aid,"name":action["Name"],"sourceActionTimeline":action["AnimationEnd"],
                            "sourceHitTimeline":action["ActionTimelineHit"],"releaseClip":binding.get("release"),
                            "presentationLibrary":"class-adapters" if aid==9 else "sastasha" if aid in (351,555,556) else None})
        actors.append({"bnpcBaseId":bid,"bnpcNameId":name_id,"name":name,"modelChara":raw["Column3"],
            "bnpcCustomize":raw["Column4"],"npcEquip":raw["Column5"],"nativeScale":raw["Column0"],
            "nativeModelPath":bindings["nativePath"],"variant":bindings["variant"],
            "scene":Path(bindings["animatedScene"]).relative_to(PROJECT).as_posix(),"sceneSha256":digest(Path(bindings["animatedScene"])),
            "communityModule":module,"observedSpawns":[{k:r[k] for k in ("instanceId","position")} for r in found],"skills":attacks})
    rooms=[]
    for room,(source_id,_) in ROOMS.items():
        folder=ROOT/room
        data=load(folder/"region.json")
        field=load(folder/"field-build.json")
        assert any(row["instanceId"]==source_id for row in spawn)
        rooms.append({"room":room,"sourceInstance":source_id,"center":data["center"],"sampleCount":len(data["ground"]["heights"]),
            "connectedSamples":sum(data["walkable"]),"terrainPlates":sum(x["layer"]=="native_terrain" for x in data["instances"]),
            "nativeLights":len(data.get("lights",[])),"nativeModels":field["uniqueModels"],"nativeInstances":field["instanceCount"],
            "packedSha256":digest(folder/"field.scn")})
    presentation=load(ROOT.parent/"vfx/sastasha/presentation.json")
    audio=load(ROOT.parent/"vfx/sastasha/audio-bindings.json")
    sounds={}
    for key,binding in audio["bindings"].items():
        events=binding["release"]["events"]
        sounds[key]=[{"scd":e["path"],"entry":e["soundIndex"],"sourceFrame":e["time"]+e.get("actorTime",0)+e.get("trackTime",0),
                      "decodedSha256":e["decodedAudio"]["decodedSha256"]} for e in events]
    result={"tcBuild":"2026.11.05.0000.0000","contentFinderCondition":4,"territoryType":1036,"name":cfc["Column0"],
        "level":cfc["Column66"],"syncLevel":cfc["Column67"],"bgPath":BG+"/level/bg.lgb","platePath":BG+"/bgplate/terrain.tera",
        "communitySources":{k:{"url":u,"sha256":digest(community/k)} for k,u in SOURCES.items()},
        "rooms":rooms,"actors":actors,"nativeActionPresentation":presentation["actions"],"audio":sounds,
        "scope":"TC records supply the names, character appearance, terrain, animation, effects and audio. The version-pinned international observations associate actors with skills and spawn positions. The playable room bounds, actor positions inside a bounded fight, AI, timing and damage are adaptations. TC server behaviour and audiovisual frame parity have not been established."}
    destination=PROJECT/"evidence/client/sastasha/source.json"
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true",help="Retrieve missing version-pinned observational source files.")
    audit(parser.parse_args().fetch)
