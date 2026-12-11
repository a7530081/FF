"""Build the bounded original fields and enemy actors used in promotion trials."""
import argparse
from fnmatch import fnmatchcase
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from collections import deque
import numpy as np

from prepare_town_npcs import ACTOR, ENGINE, PROJECT, XAT, Source, animation, export, skeleton, write_json
from prepare_town_district import floor_triangles, sample
from terrain_manifest import parse
from export_enemy_animation import BUILDER

CACHE = PROJECT / "state/conversion-cache/job-trials"
DOTNET = ENGINE / "dotnet10/dotnet.exe"
BRIDGE = ENGINE / "cane-bridge/AssetBridge.dll"
SCENE = PROJECT / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"


def run(command):
    subprocess.run([str(arg) for arg in command], check=True, creationflags=subprocess.CREATE_NO_WINDOW,
                   stdout=subprocess.DEVNULL)


def attach_rivers(sqpack, cache):
    """Bind the TC river shader's wave, foam and tint to each affected material."""
    manifest = cache/"models/model-lookup.json"
    lookup = json.loads(manifest.read_text("utf-8"))
    inspector = PROJECT/"tools/engine_route/AssetBridge/bin/Release/net10.0/AssetBridge.dll"
    for native, entry in lookup.items():
        path = Path(entry["model"])
        materials = json.loads(path.read_text("utf-8"))["materials"]
        # river.shpk binds wave/foam samplers instead of an albedo. Forest
        # "_rive" and desert "_watr" materials use the same shader.
        candidates = {m["name"]:n for n,m in enumerate(materials)
                      if "baseColorTexture" not in m.get("pbrMetallicRoughness",{})}
        if not candidates:
            continue
        audit = path.parent/"material-audit.json"
        if not audit.exists():
            run([DOTNET,inspector,sqpack,native,path.parent,"--material-audit"])
        evidence = json.loads((path.parent/"evidence.json").read_text("utf-8"))
        files = {t["path"]:t["converted"] for t in evidence["dependencies"] if isinstance(t.get("converted"),str)}
        rows = []
        for m in json.loads(audit.read_text("utf-8"))["materials"]:
            if m["shader"] != "river.shpk" or m["path"] not in candidates:
                continue
            texture = {t["sampler"]:t["path"] for t in m["textures"]}
            constants = {c["id"]:c["values"] for c in m["shaderConstants"]}
            source = {"wave":texture["g_SamplerWaveMap"],"whitecap":texture["g_SamplerWhitecapMap"]}
            rows.append({"index":candidates[m["path"]],"material":m["path"],"sourceShader":m["shader"],
                         "nativeTextures":source,"wave":files[source["wave"]],"whitecap":files[source["whitecap"]],
                         "tint0":constants["d315e728"],"tint1":constants["ba163700"],
                         "surfaceTint":constants["29fa2ac1"],"flow":constants["8eb9d2a6"][0]})
        if rows:
            entry["rivers"] = rows
    write_json(manifest,lookup)
    return {row["material"] for entry in lookup.values() for row in entry.get("rivers",[])}


def field(sqpack, trial, root=CACHE):
    cache = root / str(trial["questId"])
    cache.mkdir(parents=True, exist_ok=True)
    center = trial["center"]
    base = trial["territoryBg"].split("/level/")[0]
    layout = cache / "bg-native.json"
    if not layout.exists():
        run([DOTNET, SCENE, sqpack, base + "/level/bg.lgb", layout])
    raw = cache / "terrain/native-lumina.mdl"
    if not raw.exists() and trial.get("fieldSource", {}).get("floorSource") != "lgb":
        try:
            run([DOTNET, BRIDGE, sqpack, base + "/bgplate/terrain.tera", raw.parent, "--raw"])
        except subprocess.CalledProcessError:
            if not trial.get("arena"): raise
    tiles = parse(raw.read_bytes(), base + "/bgplate/terrain.tera") if raw.exists() else {"instances":[],"plateSize":0}
    plates = [plate for plate in tiles["instances"] if max(abs(plate["matrix"][12] - center[0]),
              abs(plate["matrix"][14] - center[2])) <= tiles["plateSize"] / 2 + trial.get("plateMargin",55)]
    layout_data = json.loads(layout.read_text("utf-8-sig"))
    props = [p for p in layout_data["instances"] if p.get("modelPath") and not p.get("festivalId")
             and not p.get("temporary") and (trial.get("arena") or math.dist(p["matrix"][12:15], center) < trial.get("objectRadius",52))]
    layers = trial.get("fieldSource", {}).get("selectedLayers")
    if layers:
        props = [p for p in props if any(fnmatchcase(p["layer"], pattern) for pattern in layers)]
    excluded = trial.get("fieldSource", {}).get("excludeModelPatterns", [])
    if excluded:
        props = [p for p in props if not any(fnmatchcase(p["modelPath"], pat) for pat in excluded)]
    selected = cache / "region.build.json"
    region = {"sourcePath": base, "sourceLevel": trial["levelRow"], "center": center.copy(), "instances": plates + props}
    if trial.get("localFacing")==-1:
        region["localFacing"] = -1
    write_json(selected, region)
    converter = Path(__file__).with_name("convert_scene_models.py")
    run([sys.executable, converter, selected, "--cache", cache / "models", "--dotnet", DOTNET,
         "--bridge", BRIDGE, "--sqpack", sqpack, "--limit", len(region["instances"])])
    lookup = json.loads((cache / "models/model-lookup.json").read_text("utf-8"))
    missing = [key for key, item in lookup.items() if item["status"] != "converted"]
    if missing:
        raise ValueError(f"Missing source field meshes: {missing}")
    floor_model = trial.get("fieldSource", {}).get("arenaFloor")
    floor_entries = [p for p in props if p["modelPath"] == floor_model] if floor_model else plates + props
    river_materials = attach_rivers(sqpack,cache) if trial.get("sourceRivers") else set()
    triangles = floor_triangles(floor_entries, lookup, river_materials)
    if river_materials:
        region["excludedLiquidFloorMaterials"] = sorted(river_materials)
    if not len(triangles):
        raise ValueError(f"No native floor triangles for {floor_model or base}")
    preferred_y = float(np.percentile(triangles[:,:,1],95)) if floor_model else center[1]
    if floor_model:
        region["floorModel"] = floor_model
    # Sample only walkable native triangles overlapping the playable area.
    for axis in (0, 2):
        triangles = triangles[(triangles[:,:,axis].min(axis=1) <= center[axis]+38)
                              & (triangles[:,:,axis].max(axis=1) >= center[axis]-38)]
    half = trial.get("halfWidth",9)
    reach = min(37,half+18)
    heights = np.full((reach*2+1,reach*2+1),np.nan)
    # Bin triangles first so sampling an entire source field doesn't walk
    # every tree and every native surface at every grid point.
    bins = {}
    for tx in range(-reach//4,reach//4+1):
        for tz in range(-reach//4,reach//4+1):
            subset = triangles
            for axis, offset in [(0,tx),(2,tz)]:
                left = center[axis]+offset*4
                subset = subset[(subset[:,:,axis].max(axis=1)>=left-.001)&(subset[:,:,axis].min(axis=1)<=left+4.001)]
            bins[tx,tz] = subset
    for z in range(-reach,reach+1):
        for x in range(-reach,reach+1):
            subset = bins[x//4,z//4]
            if len(subset): heights[z+reach,x+reach]=sample(subset,center[0]+x,center[2]+z,preferred_y)
    candidates = []
    for z in range(half,len(heights)-half):
        for x in range(half,len(heights)-half):
            patch = heights[z-half:z+half+1,x-half:x+half+1]
            if not np.isfinite(patch).all(): continue
            slope = max(np.max(abs(np.diff(patch,axis=0))),np.max(abs(np.diff(patch,axis=1))))
            if slope>1.6: continue
            candidates.append((math.hypot(z-reach,x-reach)+abs(heights[z,x]-preferred_y)*.1+slope,x,z))
    walkable=None
    if trial.get("preserveSourceCenter"):
        # This quest's original marker and foes stand on a connected hillside.
        # Reject steep or unsampled cells instead of translating the four source anchors.
        z=x=reach
        patch=heights[z-half:z+half+1,x-half:x+half+1]
        if not np.isfinite(patch[half,half]): raise ValueError("Native origin has no supporting ground")
        walkable=np.zeros(patch.shape,dtype=bool)
        walkable[half,half]=True
        pending=deque([(half,half)])
        while pending:
            a,b=pending.popleft()
            for u,v in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                if 0<=u<len(patch) and 0<=v<len(patch) and not walkable[u,v] and abs(patch[u,v]-patch[a,b])<=1.6:
                    walkable[u,v]=True
                    pending.append((u,v))
        proof={"halfWidth":half,"center":center,"walkable":walkable.flatten().tolist(),
               "source":base,"verifiedAnchors":[]}
        for anchor in trial["nativeAnchors"]:
            col=round(anchor[0]-center[0])+half
            row=round(anchor[2]-center[2])+half
            floor=sample(triangles,anchor[0],anchor[2],anchor[1])
            if not walkable[row,col] or floor is None or abs(floor-anchor[1])>0.5:
                raise ValueError(f"Native source placement lacks reachable ground: {anchor}, {floor}")
            proof["verifiedAnchors"].append({"position":anchor,"meshFloor":floor})
        write_json(trial.get("navigationProof",PROJECT/"tools/job_audit/source-data"/f"{trial['questId']}-navigation.json"),proof)
    elif candidates:
        _,x,z=min(candidates)
    elif trial.get("outdoors"):
        # Natural fields have cliffs and holes. Keep an actual connected
        # component and pass its walkable cells to the authority.
        best=None
        for z in range(half,len(heights)-half,2):
            for x in range(half,len(heights)-half,2):
                patch=heights[z-half:z+half+1,x-half:x+half+1]
                if not np.isfinite(patch[half,half]): continue
                valid=np.zeros(patch.shape,dtype=bool)
                valid[half,half]=True
                queue=deque([(half,half)])
                while queue:
                    a,b=queue.popleft()
                    for u,v in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                        if 0<=u<len(patch) and 0<=v<len(patch) and not valid[u,v] and abs(patch[u,v]-patch[a,b])<=1.1:
                            valid[u,v]=True;queue.append((u,v))
                if not all(valid[half+dz,half+dx] for dx,dz in [(0,3),(0,-2),(7,5),(-7,-6)]):continue
                rank=valid.sum()-math.hypot(x-reach,z-reach)
                if best is None or rank>best[0]:best=(rank,x,z,valid)
        if best is None: raise ValueError(f"No walkable native hunting ground at {center}")
        _,x,z,walkable=best
    else: raise ValueError(f"No continuous playable floor around {center} in {base}")
    baseline=heights[z,x]
    region["sourceCenter"]=center
    region["center"]=[center[0]+x-reach,baseline,center[2]+z-reach]
    patch=heights[z-half:z+half+1,x-half:x+half+1]-baseline
    if walkable is not None:
        valid=np.argwhere(walkable)
        for r,c in np.argwhere(~np.isfinite(patch)):
            nearest=valid[np.argmin(((valid-[r,c])**2).sum(axis=1))]
            patch[r,c]=patch[tuple(nearest)]
        region["walkable"]=walkable.flatten().tolist()
    if trial.get("outdoors"):
        write_json(cache/"navigation.json",{"halfWidth":half,"walkable":region.get("walkable",[True]*patch.size),"heights":patch.round(4).flatten().tolist()})
    region["ground"] = {"size": half*2+1, "halfWidth":half, "heights":patch.round(4).flatten().tolist()}
    write_json(selected, region)
    selected.replace(cache/"region.json")
    print(trial["questId"],len(plates),"plates,",len(props),"props; ground",patch.min(),patch.max(),flush=True)


def enemy(source, trial, field_locomotion=False):
    native = trial["nativeModelPath"]
    family = native.split("/")[2]
    variant = trial["nativeMaterialVariant"]
    key = native + (f"@v{variant:04d}" if variant != 1 else "")
    existing = json.loads((PROJECT / "state/conversion-cache/enemies/model-lookup.json").read_text("utf-8"))
    if not field_locomotion and key in existing and Path(existing[key]["animatedScene"]).is_file():
        if trial.get("jobId") == "WHM":
            existing[key]["animations"]["attacks"]["quest-warning.66615"] = {"release":"cbbm_atk1"}
        return key, existing[key]
    cache = CACHE / "enemies" / (Path(native).stem + f"-v{variant:04}")
    cache.mkdir(parents=True, exist_ok=True)
    model = cache / "model.gltf"
    if not model.exists():
        run([DOTNET, BRIDGE, source.sqpack, native, cache, "--material-variant", variant])
    skl_path = f"chara/monster/{family}/skeleton/base/b0001/skl_{family}b0001.sklb"
    pap_path = f"chara/monster/{family}/animation/a0001/bt_common/resident/monster.pap"
    skl, pap = source.read(skl_path), source.read(pap_path)
    meta = animation(pap)
    bones, motion = cache / "skeleton.hkt", cache / "resident.hkt"
    bones.write_bytes(skl[skeleton(skl)["havok_offset"]:])
    motion.write_bytes(pap[meta["havok_offset"]:meta["tmb_offset"]])
    clips = {}
    names = {row["name"] for row in meta["animations"]}
    death = "cbbm_ded" if "cbbm_ded" in names else "cbbm_ft_ded_1"
    locomotion = {"move":"cbbm_02f_lp0","walk":"cbnm_01f_lp0"} if field_locomotion else {}
    source_rows = {}
    for name in ("cbbm_id0", "cbbm_atk1", death, *locomotion.values()):
        row = next(r for r in meta["animations"] if r["name"] == name)
        clip_dir = CACHE.parent/"field-hunts"/"motion"/family if name in locomotion.values() else cache
        clip_dir.mkdir(parents=True,exist_ok=True)
        fbx = clip_dir / (name + ".fbx")
        if not fbx.exists():
            export(XAT, motion, bones, row["havok_index"], fbx)
        clips[name] = str(fbx)
        if name in locomotion.values(): source_rows[name] = row["havok_index"]
    staged = cache / f"enemy-{os.getpid()}.scn"
    config = {"clips": clips, "part": {"model": str(model), "skin": str(cache / "skin-data.json")},
              "loops":["cbbm_id0",*locomotion.values()],
              "output": str(staged), "nativeModel": native, "evidence": str(cache / "actor-evidence.json")}
    write_json(cache / "config.json", config)
    script = cache / "build.gd"
    script.write_text(BUILDER, "utf-8")
    run([ENGINE / "godot/Godot_v4.7.2-stable_win64_console.exe", "--headless", "--log-file", cache/"actor-build.log", "--path", ACTOR, "--script", script,
         "--", cache / "config.json"])
    report = json.loads(Path(config["evidence"]).read_text("utf-8"))
    if report["status"] or any(c["changed_bones_at_45pct"] < 1 for c in report["clips"].values()):
        raise ValueError(f"Trial actor has missing motion: {key}")
    output = cache / "enemy.scn"
    staged.replace(output)
    report["scene"] = str(output)
    config["output"] = str(output)
    write_json(cache/"config.json",config)
    write_json(Path(config["evidence"]),report)
    binding = {"nativePath": native, "variant": variant, "model": str(model), "animatedScene": str(output),
                 "sourceSkeleton": skl_path, "sourcePap": pap_path,
                 "animations": {"idle": "cbbm_id0", "death": death, "defaultRelease": "cbbm_atk1", **locomotion}}
    if locomotion:
        binding["locomotionSource"] = {"papSha256":hashlib.sha256(pap).hexdigest(),"clipHavokIndices":source_rows,
                                      "skeletonSha256":hashlib.sha256(skl).hexdigest()}
    return key,binding


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqpack", type=Path, default=Path("D:/Download/FINAL FANTASY XIV TC/game/sqpack"))
    parser.add_argument("part", choices=["field", "actors"])
    parser.add_argument("--job")
    args = parser.parse_args()
    trials = json.loads((PROJECT / "evidence/jobs/promotion-trials.json").read_text("utf-8"))["trials"]
    if args.part == "field":
        for trial in trials:
            if not args.job or args.job == trial["jobId"]:
                # In the Black Shroud most of the nearby river bank and forest
                # canopy use mesh origins outside the small playable grid.
                envelope = {"plateMargin":140,"objectRadius":125,"sourceRivers":True,"localFacing":-1} if trial["jobId"]=="WHM" else {}
                field(args.sqpack, {**trial,**envelope})
                if trial["jobId"]=="WHM":
                    from pack_job_landscape import pack
                    pack(CACHE/str(trial["questId"]),args.sqpack,PROJECT,DOTNET,ENGINE/"godot/Godot_v4.7.2-stable_win64_console.exe",run)
    else:
        source = Source(args.sqpack)
        write_json(CACHE / "enemies.json", dict(enemy(source, trial) for trial in trials))
