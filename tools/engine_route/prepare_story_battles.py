"""Prepare source field geometry and source-bound monster animation for the MSQ routes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

from prepare_job_trials import ACTOR, BRIDGE, BUILDER, DOTNET, ENGINE, PROJECT, XAT, field, run
from prepare_town_npcs import Source, animation, export, skeleton, write_json
from native_vfx import tmb
sys.path.insert(0,str(PROJECT/"tools/job_audit"))
from local_excel import read_sheet

ROOT = PROJECT/"state/conversion-cache/story-battles"
SHA = lambda data: hashlib.sha256(data).hexdigest()


def scene_field(sqpack, trial):
    field(sqpack,{**trial,"arena":bool(trial.get("instanceContentId")),"halfWidth":7,
                  "plateMargin":160 if trial["questId"]==67193 else 55},ROOT)
    path = ROOT/str(trial["questId"])/"models/model-lookup.json"
    lookup = json.loads(path.read_text("utf-8"))
    for entry in lookup.values():
        original = Path(entry["model"]).with_name("model.gltf")
        asset = json.loads(original.read_text("utf-8"))
        split = {}
        # Godot's ArrayMesh accepts 256 surfaces per mesh. Keep every source
        # primitive and transform, attaching identity children for extra chunks.
        for index, mesh in enumerate(list(asset["meshes"])):
            parts = mesh["primitives"]
            if len(parts)<=240:
                continue
            mesh["primitives"] = parts[:240]
            split[index] = []
            for start in range(240,len(parts),240):
                split[index].append(len(asset["meshes"]))
                asset["meshes"].append({**mesh,"primitives":parts[start:start+240]})
        if split:
            for node in list(asset["nodes"]):
                for extra in split.get(node.get("mesh"),[]):
                    node.setdefault("children",[]).append(len(asset["nodes"]))
                    asset["nodes"].append({"mesh":extra})
            output = original.with_name("model-godot.gltf")
            write_json(output,asset)
            entry["model"] = str(output)
    write_json(path,lookup)


def build_actor(source, trial, actions, casts, timelines, cache_root=ROOT, static_poses=()):
    native = trial["nativeModelPath"]
    family = native.split("/")[2]
    variant = trial["nativeMaterialVariant"]
    cache = cache_root/"actors"/str(trial["bnpcBaseId"])
    cache.mkdir(parents=True,exist_ok=True)
    model = cache/"model.gltf"
    if not model.exists():
        run([DOTNET,BRIDGE,source.sqpack,native,cache,"--material-variant",variant])
    prefix = "/".join(native.split("/")[:3])
    skl_path = f"{prefix}/skeleton/base/b0001/skl_{family}b0001.sklb"
    profile = trial.get("motionSources",{})
    resident = f"{prefix}/animation/a0001/bt_common/resident/"+profile.get("resident","monster.pap")
    skl = source.read(skl_path)
    bones = cache/"skeleton.hkt"
    bones.write_bytes(skl[skeleton(skl)["havok_offset"]:])
    library, sources, bindings, clips = {}, {}, {}, {}

    def attach(pap_path, name):
        pair = (pap_path,name)
        if pair in library:
            return library[pair]
        data = source.read(pap_path)
        meta = animation(data)
        row = next((a for a in meta["animations"] if a["name"]==name),None)
        if row is None:
            raise ValueError(f"{pap_path} does not contain {name}")
        key = name if pap_path == resident else Path(pap_path).stem+"_"+name
        stamp = SHA(data)
        stem = SHA((pap_path+stamp).encode())[:12]
        hkt,fbx = cache/(stem+".hkt"),cache/(stem+f"-{row['havok_index']}.fbx")
        if not fbx.exists():
            hkt.write_bytes(data[meta["havok_offset"]:meta["tmb_offset"]])
            export(XAT,hkt,bones,row["havok_index"],fbx)
        library[pair] = key
        sources[key] = {"pap":pap_path,"sha256":stamp,"clip":name,"index":row["havok_index"]}
        clips[key] = str(fbx)
        return key

    idle = attach(profile.get("idlePap",resident),profile.get("idleTake","cbbm_id0"))
    death_take=profile.get("deathTake","cbbm_ded")
    death = attach(resident,death_take) if death_take else ""
    native_names = {r["name"] for r in animation(source.read(resident))["animations"]}
    for attack in trial["actions"]:
        aid = attack["bossVisualActionId"]
        row = actions[aid]
        cast = casts.get(row["AnimationStart"],{})
        phases = {}
        for phase,ref in (("anticipation",cast.get("Name",0)),("release",row["AnimationEnd"])):
            if not ref:
                continue
            key = timelines[ref]["Key"].replace("[SKL_ID]",family)
            asset = "chara/action/"+key+".tmb"
            if source.packed(asset) is None:
                raise ValueError(f"Missing {asset} for boss Action/{aid}")
            timeline = source.read(asset)
            names = list(dict.fromkeys(r["path"] for r in tmb(timeline)["entries"] if r["tag"]=="C010"))
            if len(names)!=1:
                raise ValueError(f"Expected one native C010, got {names} in {asset}")
            name = names[0]
            path = f"{prefix}/animation/a0001/bt_common/{key}.pap"
            if source.packed(path) is None:
                if phase == "anticipation" and name not in native_names:
                    continue
                if name not in native_names:
                    raise ValueError(f"Missing matching {name} in {path}")
                path = resident
            clip = attach(path,name)
            phases[phase] = clip
            sources[clip].setdefault("timelines",[]).append(
                {"action":aid,"actionTimeline":ref,"path":asset,"sha256":SHA(timeline),"phase":phase})
        if "release" not in phases:
            raise ValueError(f"Missing release for {attack}")
        bindings[attack.get("bindingId","story-action."+str(attack["id"]))] = phases
    config = {"idle":idle,"clips":clips,"part":{"model":str(model),"skin":str(cache/"skin-data.json")},
              "output":str(cache/"enemy.scn"),"nativeModel":native,"evidence":str(cache/"actor-evidence.json")}
    write_json(cache/"build.json",config)
    script = cache/"build.gd"
    script.write_text(BUILDER,"utf-8")
    run([ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe","--headless","--log-file",cache/"actor-build.log","--path",ACTOR,"--script",script,
         "--",cache/"build.json"])
    evidence = json.loads(Path(config["evidence"]).read_text("utf-8"))
    if evidence["status"] or any(r["changed_bones_at_45pct"] < 1 for key,r in evidence["clips"].items() if key not in static_poses):
        raise ValueError(f"Missing source bone movement for {native}")
    result = {"nativePath":native,"variant":variant,"model":str(model),"animatedScene":config["output"],
              "sourceSkeleton":skl_path,"skeletonSha256":SHA(skl),"sourceClips":sources,
              "animations":{"idle":idle,"death":death,"attacks":bindings}}
    write_json(cache/"binding.json",result)
    print(f'{trial["questId"]}: {evidence["bone_count"]} bones and {len(clips)} original clips',flush=True)
    return native + (f"@v{variant:04d}" if variant!=1 else ""),result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("part",choices=("field","actors"))
    p.add_argument("--install",type=Path,default=Path("D:/Download/FINAL FANTASY XIV TC"))
    p.add_argument("--quest",type=int)
    p.add_argument("--workers",type=int,default=2)
    args = p.parse_args()
    all_trials = json.loads((PROJECT/"config/story/battles.json").read_text("utf-8"))["trials"]
    trials = [t for t in all_trials if args.quest is None or t["questId"]==args.quest]
    if not trials:
        p.error("Unknown story quest")
    sqpack = args.install/"game/sqpack"
    if args.part == "field":
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(lambda t: scene_field(sqpack,t),trials))
        return
    tables = args.install/"素材提取/named_tables/exd"
    schema = PROJECT/"tools/job_audit/schemas"
    actions = read_sheet(tables,"Action",schema,row_ids={a["bossVisualActionId"] for t in trials for a in t["actions"]}).rows
    casts = read_sheet(tables,"ActionCastTimeline",schema,row_ids={r["AnimationStart"] for r in actions.values()}).rows
    refs = {r["AnimationEnd"] for r in actions.values()}|{r["Name"] for r in casts.values()}
    timelines = read_sheet(tables,"ActionTimeline",schema,row_ids=refs).rows
    source = Source(sqpack)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda t: build_actor(source,t,actions,casts,timelines),trials))
    lookup = {}
    for t in all_trials:
        file = ROOT/"actors"/str(t["bnpcBaseId"])/"binding.json"
        if file.exists():
            entry = json.loads(file.read_text("utf-8"))
            entry["presentationScale"] = t.get("presentationScale",1)
            variant = entry["variant"]
            key = entry["nativePath"]+(f"@v{variant:04d}" if variant!=1 else "")
            lookup[key] = entry
    write_json(ROOT/"enemies.json",lookup)


if __name__=="__main__":
    main()
