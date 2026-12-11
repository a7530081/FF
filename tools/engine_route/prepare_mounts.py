"""Trace TC collection entries and build the rideable native models and motions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import struct

from prepare_job_trials import ACTOR, BRIDGE, BUILDER, DOTNET, ENGINE, PROJECT, Source, XAT, animation, export, run, skeleton, write_json
sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet

TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SQPACK = Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack")
SCHEMA = Path(__file__).with_name("travel_schemas")
CACHE = PROJECT / "state/conversion-cache/mounts"
RIDES = {15: ("66049", 0), 318: ("70058", 1), 222: ("67205", 0), 247: ("67895", 0)}
SPEED_SOURCE = "https://www.ffxiv.com.tw/web/store/product_detail.aspx?id=M0022_260113090422"
WAGON_SOURCE = "https://www.ffxiv.com.tw/web/store/product_detail.aspx?id=M0011_250611000124"


def convert(source, row, model, entry):
    family = f"m{model['Column3']:04}"
    body = f"b{model['Column6']:04}"
    prefix = f"chara/monster/{family}"
    native = f"{prefix}/obj/body/{body}/model/{family}{body}.mdl"
    variant = max(1,model["Column7"])
    imc = source.read(f"{prefix}/obj/body/{body}/{body}.imc")
    count, mask = struct.unpack_from("<HH",imc)
    if variant > count or mask != 1: raise ValueError(f"Invalid mount material {family} {variant}")
    material = imc[4+6*variant] or 1
    cache = CACHE / str(entry["id"])
    cache.mkdir(parents=True,exist_ok=True)
    mesh = cache / "model.gltf"
    if not mesh.exists(): run([DOTNET,BRIDGE,SQPACK,native,cache,"--material-variant",material])
    sk = f"{prefix}/skeleton/base/b0001/skl_{family}b0001.sklb"
    pap = f"{prefix}/animation/a0001/bt_common/resident/mount.pap"
    sk_bytes, pa_bytes = source.read(sk), source.read(pap)
    meta = animation(pa_bytes)
    bones, motion = cache / "skeleton.hkt", cache / "mount.hkt"
    bones.write_bytes(sk_bytes[skeleton(sk_bytes)["havok_offset"]:])
    motion.write_bytes(pa_bytes[meta["havok_offset"]:meta["tmb_offset"]])
    clips = {}
    for name in ["cbnm_id0","cbnm_02f_lp0","cbnm_fmt_id0","cbnm_fmt_02f_lp0","cbnm_fmt_takeoff","cbnm_fmt_landing",
                 "cbnm_jump_1","cbnm_jump_2","cbnm_jump_3"]:
        row = next((c for c in meta["animations"] if c["name"] == name),None)
        if row is None: continue
        out = cache / (name + ".fbx")
        if not out.exists(): export(XAT,motion,bones,row["havok_index"],out)
        clips[name] = str(out)
    if not {"cbnm_id0","cbnm_02f_lp0","cbnm_fmt_id0","cbnm_jump_1","cbnm_jump_2","cbnm_jump_3"}.issubset(clips):
        raise ValueError(f"Missing mount motions for {family}")
    config = {"idle":"cbnm_id0","loops":[k for k in clips if "lp" in k or "id0" in k],
              "clips":clips,"part":{"model":str(mesh),"skin":str(cache/"skin-data.json")},
              "output":str(cache/"mount.scn"),"nativeModel":native,"evidence":str(cache/"motion.json")}
    write_json(cache/"config.json",config)
    script = cache/"build.gd"
    script.write_text(BUILDER,"utf-8")
    run([ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe","--headless","--log-file",cache/"motion-build.log",
         "--path",ACTOR,"--script",script,"--",cache/"config.json"])
    report=json.loads((cache/"motion.json").read_text("utf-8"))
    if report["status"] or not report["ridingSockets"]: raise ValueError(f"Missing native mount seats for {family}: {report['ridingSockets']}")
    print(entry["name"], report["ridingSockets"], flush=True)
    return {"scene":str(cache/"mount.scn"),"nativeModel":native,"pap":pap,"skeleton":sk,"sockets":report["ridingSockets"],"clips":list(clips)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount", type=int, choices=RIDES, help="Rebuild one playable mount and retain existing verified scenes")
    parser.add_argument("--catalog-only",action="store_true",help="Refresh catalog evidence without conversion")
    parser.add_argument("--icons-only",action="store_true",help="Convert the configured mounts' native collection icons")
    args = parser.parse_args()
    if args.icons_only:
        rides=json.loads((PROJECT/"config/travel/mounts.json").read_text("utf-8"))["mounts"]
        prepare_icons(rides)
        return
    mounts = read_sheet(TABLES,"Mount",SCHEMA)
    actor_manifest = CACHE/"actors.json"
    converted = json.loads(actor_manifest.read_text("utf-8")) if args.mount and actor_manifest.exists() else {}
    rides = []
    names = [{"id":k,"name":r["Singular"],"modelCharaId":r["ModelChara"],"iconId":r["Icon"],"seatCount":1+r["ExtraSeats"],
              "flyingCondition":r["FlyingCondition"]} for k,r in mounts.rows.items() if r["Singular"] and r["ModelChara"] and r["Icon"]]
    write_json(CACHE/"catalog.json",{"source":mounts.sources,"rows":names})
    dialogue=read_sheet(TABLES/"quest/024","StmBda308_02484")
    controls=read_sheet(TABLES,"Addon",row_ids={7645,7646,7647})
    write_json(PROJECT/"evidence/travel/mount-catalog.json",{
        "filter":"TC Mount rows with a nonempty Singular, ModelChara and Icon",
        "source":mounts.sources,"entries":len(names),"seatCounts":dict(sorted(Counter(e["seatCount"] for e in names).items())),
        "catalog":"state/conversion-cache/mounts/catalog.json","configuredPlayableIds":sorted(RIDES),
        "flightControl":{"sheet":"Addon","source":controls.sources,"labels":{i:r["Column0"] for i,r in controls.rows.items()}},
        "diving":{"questId":68020,"questName":read_sheet(TABLES,"Quest",row_ids={68020}).rows[68020]["Column0"],
                  "dialogueSources":dialogue.sources,"unlockEvent":dialogue.rows[54]["Column0"],
                  "unlockText":dialogue.rows[54]["Column1"],"firstUnderwaterObjective":dialogue.rows[2]["Column1"]}})
    if args.catalog_only: return
    conditions = read_sheet(TABLES,"MountFlyingCondition",SCHEMA)
    models = read_sheet(TABLES,"ModelChara",row_ids={mounts.rows[k]["ModelChara"] for k in RIDES})
    source = Source(SQPACK)
    for entry in names:
        i=entry["id"]
        if i not in RIDES: continue
        q, speed = RIDES[i]
        if not args.mount or i == args.mount or str(i) not in converted:
            converted[str(i)]=convert(source,mounts.rows[i],models.rows[entry["modelCharaId"]],entry)
        rides.append({**entry,"flight":True,"groundSpeedTier":speed,"unlockQuestId":int(q),
                      "nativeFlyingQuest":conditions.rows[entry["flyingCondition"]]["Quest"],
                      "officialSource":{318:SPEED_SOURCE,222:WAGON_SOURCE,247:"https://www.ffxiv.com.tw/web/store/product_detail.aspx?id=M0014_260113142208"}.get(i),"cacheScene":f"mounts/{i}/mount.scn"})
    write_json(CACHE/"actors.json",converted)
    prepare_icons(rides)
    call=read_sheet(TABLES,"Action",PROJECT/"tools/job_audit/schemas",row_ids={4}).rows[4]
    write_json(PROJECT/"config/travel/mounts.json",{"mounts":rides,"acquisition":"單機主線收藏獎勵","flightQuest":70058,
                                                   "callCast100ms":call["Cast100ms"]})


def prepare_icons(rides):
    requests=[]
    for ride in rides:
        icon=ride["iconId"]
        requests.append({"nativePath":f"ui/icon/{icon//1000*1000:06d}/{icon:06d}.tex","filename":f"{icon:06d}.png"})
    manifest=CACHE/"icon-requests.json"
    write_json(manifest,requests)
    run([DOTNET,BRIDGE,SQPACK,manifest,CACHE/"icons","--texture-batch"])


if __name__ == "__main__":
    main()
