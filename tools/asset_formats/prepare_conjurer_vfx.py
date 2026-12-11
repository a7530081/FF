"""Recover starter presentation from the selected TC skill rows and linked timelines."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import struct
import sys
import wave

from build_vfx_contract import curve, fields, last, records as nested_records
from native_vfx import avfx, child, tmb, value

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "job_audit"))
from local_excel import read_sheet

LAYERED_TIMELINES = {"polyglot", "overpower", "ballad", "fire", "class-adapters", "sastasha", "actions"}
GENERIC = False

def export_sounds(dest, actions, timelines, dotnet, tool, sqpack):
    from decode_enemy_audio import decode_acm
    from render_mount_sound import read_scd, render
    def flat_sounds(source, origin=0, parent_actor=0, seen=()):
        # Nested C002 timelines contribute their C063 calls at the parent's native frame.
        found=[]
        for call in timelines.get(source,[]):
            frame=origin+call["time"]+call.get("actorTime",0)+call.get("trackTime",0)
            actor=call.get("actorIndex",0) or parent_actor
            if call["tag"]=="C002":
                nested=call["path"].removesuffix(".tmb")+".tmb"
                if nested not in seen: found.extend(flat_sounds(nested,frame,actor,seen+(source,)))
            elif call["tag"]=="C063":
                found.append({**call,"time":frame,"actorTime":0,"trackTime":0,"actorIndex":actor,"nestedIn":source})
        return found
    raw = dest / "audio"
    raw.mkdir(exist_ok=True)
    bindings, wanted, outputs, empty_sounds, unsupported = {}, set(), {}, {}, {}
    for action, entry in actions.items():
        if GENERIC and "release" not in entry: continue
        source_sounds=[(event,entry["release"],None) for event in (flat_sounds(entry["release"]) if GENERIC else timelines[entry["release"]])]
        if entry.get("visualCalls") and entry["hit"]!=entry["release"]:
            source_sounds.extend((event,entry["hit"],"impact") for event in (flat_sounds(entry["hit"]) if GENERIC else timelines[entry["hit"]]))
        for event,source,assigned_phase in source_sounds:
            if event["tag"] != "C063":
                continue
            if "targetTimelineOffset" in entry:
                # The release target track and separate hit TMB name the same sound.
                if source == entry["release"] and event.get("actorIndex",0) == 1 and (not GENERIC or
                        any((event["path"],event["soundIndex"])==(other["path"],other["soundIndex"]) for other in flat_sounds(entry["hit"]))) and entry["hit"]!=entry["release"]:
                    continue
                if assigned_phase == "impact":
                    event = {**event, "time": event["time"] + entry["targetTimelineOffset"]}
            if GENERIC and not event.get("path"):
                continue
            if int(action) in (141,3561) or GENERIC:
                native, index = event["path"], event["soundIndex"]
                install = sqpack.parent.parent
                blob = read_scd(install, native)
                header, = struct.unpack_from("<H", blob, 14)
                sound_count, tracks, sections = struct.unpack_from("<3H", blob, header)
                desc, = struct.unpack_from("<I", blob, header+32+4*index)
                if (sound_count, tracks, sections, blob[desc+3], blob[desc]) == (1, 0, 0, 16, 0):
                    empty_sounds[native] = {"soundType":"Empty","trackCount":tracks,"audioSectionCount":sections,
                                            "sourceSha256":hashlib.sha256(blob).hexdigest(),"soundIndex":index}
                    continue
                volume, = struct.unpack_from("<f", blob, desc+8)
                if volume == 0:
                    empty_sounds[native] = {"soundType":"Normal","trackCount":tracks,"audioSectionCount":sections,
                                            "masterVolume":volume,"sourceSha256":hashlib.sha256(blob).hexdigest(),"soundIndex":index}
                    continue
                if int(action)==141: assigned_phase="impact" if event["actorIndex"]==1 else "release"
                if GENERIC:
                    assigned_phase="hit" if source==entry["hit"] and source!=entry["release"] else "impact" if event.get("actorIndex",0)==1 else "release"
                output = raw / (Path(native).stem + ".wav")
                try:
                    recipe = render(install, output, native) if not (GENERIC and native in outputs) else None
                except (ValueError, KeyError, struct.error) as problem:
                    if not GENERIC: raise
                    unsupported.setdefault(native, {"soundIndex":index,"reason":str(problem)})
                    continue
                if recipe: outputs[native] = {"output":output.relative_to(dest).as_posix() if GENERIC else str(output),"index":index,"duration":recipe["playTimeMs"]/1000,
                                   "sourceSha256":recipe["sourceSha256"],"decodedSha256":recipe["render"]["sha256"],
                                   "soundDescriptor":recipe}
            else:
                wanted.add((event["path"], event["soundIndex"]))
            phase = assigned_phase or ("impact" if event["path"].lower().endswith("_t.scd") else "release")
            binding = bindings.setdefault(str(action) + "." + phase, {"release": {"events": []}})
            binding["release"]["events"].append({**event, "sourceTimeline": source})
    request = raw / "sections.json"
    request.write_text(json.dumps([{"nativePath":path,"index":index} for path,index in sorted(wanted)]), "utf-8")
    if wanted: subprocess.run([str(dotnet), str(tool), str(request), str(sqpack), str(raw)], check=True)
    for section in json.loads((raw / "lumina-selected-sections.json").read_text("utf-8")) if wanted else []:
        pcm, channels, rate = decode_acm(Path(section["formatPath"]).read_bytes(), Path(section["audioPath"]).read_bytes())
        output = Path(section["audioPath"]).with_suffix(".wav")
        if not pcm or not any(pcm): raise ValueError("Empty native audio " + section["nativePath"])
        with wave.open(str(output), "wb") as stream:
            stream.setparams((channels, 2, rate, 0, "NONE", ""))
            stream.writeframes(pcm)
        outputs[section["nativePath"]] = {"output":str(output), "index":section["index"],
            "duration":len(pcm)/(2*channels*rate), "sourceSha256":section["sourceSha256"],
            "decodedSha256":hashlib.sha256(output.read_bytes()).hexdigest()}
    for binding in bindings.values():
        for event in binding["release"]["events"]:
            if event["path"] in outputs: event["decodedAudio"] = outputs[event["path"]]
    for binding in bindings.values():
        binding["release"]["events"]=[event for event in binding["release"]["events"] if "decodedAudio" in event]
    (dest/"audio-bindings.json").write_text(json.dumps({"bindings":bindings,"decodedAudio":outputs,"emptySounds":empty_sounds,"unsupportedSounds":unsupported},indent=2),"utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", choices=["conjurer", "marauder", "archer", "polyglot", "overpower", "ballad", "ley-lines", "acid-mist", "fire", "class-adapters","sastasha","actions"], default="conjurer")
    parser.add_argument("--ids", help="Comma-separated Action rows for --job actions")
    parser.add_argument("--rigs", default="", help="Extra effect rigs for --job actions, e.g. m0001:monster,d1007:demihuman")
    parser.add_argument("--sound-tool", type=Path, help="Previously built single-section Lumina/ACM bridge")
    for key in ["tables", "sqpack", "dotnet", "bridge", "output"]:
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    global GENERIC
    GENERIC = args.job == "actions"
    unresolved = {}
    dest = args.output.resolve()
    raw = dest / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    bridge = [str(args.dotnet.resolve()), str(args.bridge.resolve()), str(args.sqpack.resolve())]
    schema = Path(__file__).resolve().parents[1] / "job_audit/schemas"
    sheets = {name: read_sheet(args.tables, name, schema) for name in
              ("Action", "ActionTimeline", "ActionCastTimeline", "ActionCastVFX", "VFX")}
    records, timelines, effects, texture_names = {}, {}, {}, {}

    def resource(path):
        filename = hashlib.sha256(path.encode()).hexdigest()[:12] + "-" + Path(path).name
        target = raw / filename
        if not target.exists():
            temp = raw / "incoming"
            done = subprocess.run(bridge + [path, str(temp), "--raw"], check=not GENERIC, capture_output=GENERIC)
            if done.returncode or not (temp / "native-lumina.mdl").exists():
                raise LookupError("native file unavailable: " + path)
            (temp / "native-lumina.mdl").replace(target)
        data = target.read_bytes()
        records[path] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "file": filename}
        return data

    def decode_effect(path):
        if path in effects:
            return
        data = resource(path)
        parsed = avfx(data)
        particles = []
        skipped_births = []
        for node in (n for n in parsed["tree"] if n["tag"] == "Ptcl"):
            primary = child(node, "TC1")
            channel = child(primary, "TLst")
            texture = None
            if channel and channel["size"] and fields(primary).get("bEna"):
                index = data[channel["offset"] + 8]
                if index < len(parsed["textures"]):
                    texture = parsed["textures"][index]
                    texture_names[texture] = hashlib.sha256(texture.encode()).hexdigest()[:12] + "-" + Path(texture).stem + ".png"
            colors = (curve(last(node, "Col")) or {}).get("components", {})
            scale = (curve(last(node, "Scl")) or {}).get("components", {})
            rotation = (curve(last(node, "Rot")) or {}).get("components", {})
            position = (curve(last(node, "Pos")) or {}).get("components", {})
            simple = child(node, "Smpl")
            params = fields(child(node, "Data"))
            particles.append({"type": value(node, "PrVT"), "blend": value(node, "RMT"), "texture": texture,
                              "linePoints": params.get("PnC"),
                              "windmillUv": params.get("WUvT"),
                              "model": params.get("MdNo", params.get("MNO")),
                              "life": value(child(node, "Life"), "Val", "f32"),
                              "scaleKeys": (scale.get("X") or {}).get("keys", []),
                              "rotationKeys": {key: track.get("keys", []) for key,track in rotation.items() if key in ("X","Y","Z")},
                              "verticalKeys": (position.get("Y") or {}).get("keys", []),
                              "powderIntervalCount": value(simple, "CrIC"),
                              "powderIntervalLife": value(simple, "CrIL"),
                              "rgbKeys": (colors.get("RGB") or {}).get("keys", []),
                              "brightnessKeys": (colors.get("Bri") or {}).get("keys", []),
                              "alphaKeys": (colors.get("A") or colors.get("SclA") or {}).get("keys", [])})
        models = []
        for mesh in parsed["models"]:
            vertices = mesh["vertices"]
            models.append({"positions": [v["position"][:3] for v in vertices], "uv": [v["uvs"][0] for v in vertices],
                           "colors": [v["colorBytes"] for v in vertices],
                           "indices": [i for face in mesh["triangles"] for i in face]})
        effects[path] = {"particles": particles, "models": models}
        if args.job=="archer" or args.job in LAYERED_TIMELINES:
            groups = lambda tag: [node for node in parsed["tree"] if node["tag"] == tag]
            emitters, binders, tracks = groups("Emit"), groups("Bind"), groups("TmLn")
            births = []
            for schedule in groups("Schd"):
                for group in nested_records(schedule, "Item", "bEna"):
                    if not group["bEna"]: continue
                    for layer in nested_records(tracks[group["TlNo"]], "Item", "bEna"):
                        if not layer["bEna"]: continue
                        if GENERIC and not 0<=layer["EmNo"]<len(emitters): continue
                        if GENERIC and not 0<=layer["BdNo"]<len(binders):
                            # No binder: the effect instance's own TMB bind decides the anchor.
                            binding={"BPT":-1,"BPTP":0,"BPID":0}
                        else:
                            binding=fields(child(binders[layer["BdNo"]], "PrpS"))
                        anchor=binding.get("BPT")
                        if anchor not in ((-1, 0, 1) if GENERIC else (0, 1)):
                            skipped_births.append({"emitter":layer["EmNo"],"binder":layer["BdNo"],"bindPoint":anchor,"reason":"unsupported-bind-point"})
                            continue
                        def add_emitter(index,frame,parents):
                            if index in parents: return
                            emitter=emitters[index]
                            for item in nested_records(emitter,"ItPr","bEnb"):
                                if item["bEnb"] and item["CrPr"]>0:
                                    births.append({"particle":item["TgtB"],"anchor":anchor,"bindType":binding["BPTP"],
                                        "bindId":binding["BPID"],"frame":frame+item["GenD"]})
                                    if GENERIC:
                                        every=(curve(child(emitter,"CrI")) or {}).get("keys",[])
                                        count=(curve(child(emitter,"CrC")) or {}).get("keys",[])
                                        births[-1].update(binder=layer["BdNo"],emitter=index,emitterType=fields(emitter).get("EVT"),
                                            emitterLife=value(child(emitter,"Life"),"Val","f32"),layerEnd=group["StTm"]+layer["EdTm"],
                                            interval=every[0]["data"][2] if len(every)==1 else None,
                                            count=count[0]["data"][2] if len(count)==1 else None,probability=item["CrPr"],
                                            emitterStart=frame,inheritScale=bool(item.get("ICbS")),inheritPosition=bool(item.get("ICbP")),
                                            inheritRotation=bool(item.get("ICbR")))
                            if args.job in LAYERED_TIMELINES:
                                # The final cumulative ItEm also holds the preceding ItPr entries.
                                start=fields(emitter).get("PrCn",0)
                                count=fields(emitter).get("EmCn",0)
                                raw_children=nested_records(emitter,"ItEm","bEnb")
                                if count and len(raw_children)!=start+count: raise ValueError("Incomplete nested emitter table "+path)
                                for sub in raw_children[start:start+count]:
                                    if sub["bEnb"] and sub["CrPr"]>0:
                                        add_emitter(sub["TgtB"],frame+sub["GenD"],parents|{index})
                        add_emitter(layer["EmNo"],group["StTm"]+layer["StTm"],set())
            effects[path]["births"] = births
            if GENERIC:
                effects[path]["skippedBirths"] = skipped_births
                links=[]
                for binder in binders:
                    link={"type":fields(binder).get("BnVr"),"start":fields(child(binder,"PrpS")),"goal":fields(child(binder,"PrpG"))}
                    link["start"]={k:link["start"].get(k) for k in ("BPT","BPTP","BPID")}
                    link["goal"]={k:link["goal"].get(k) for k in ("BPT","BPTP","BPID")}
                    carry=child(child(child(binder,"Data"),"COF"),"Keys").get("keys") if child(binder,"Data") else None
                    if carry: link["carryOver"]=carry
                    link["life"]=fields(binder).get("Life")
                    for name,tag in (("point1","Prp1"),("point2","Prp2")):
                        prop=fields(child(binder,tag)) if child(binder,tag) else {}
                        if prop: link[name]={k:prop.get(k) for k in ("BPT","BPTP","BPID","bRng","RnPT","RnPX","RnPY","RnPZ","RnRd")}
                    links.append(link)
                effects[path]["binders"]=links
                # Emitter transform curves: particles created with ICbS/ICbP inherit them.
                frames=[]
                for emitter in emitters:
                    scale=curve(last(emitter,"Scl")) or {}
                    place=curve(last(emitter,"Pos")) or {}
                    frames.append({"scale":{axis:track.get("keys",[]) for axis,track in scale.get("components",{}).items() if axis in ("X","Y","Z")},
                        "scaleAxes":scale.get("axisConnect") or 0,
                        "position":{axis:track.get("keys",[]) for axis,track in place.get("components",{}).items() if axis in ("X","Y","Z")},
                        "randomAxes":sorted(axis for group in (scale,place) for axis in group.get("components",{}) if axis.endswith("R"))})
                effects[path]["emitters"]=frames
                for particle, node in zip(particles, groups("Ptcl")):
                    native=fields(node)
                    particle["loop"]=[native.get("LpSt",0),native.get("LpEd",0)]
                    particle["rotationOrder"]=native.get("RoOT")
                    particle["directionType"]=native.get("DirT")
                    particle["rotationBase"]=native.get("RBDT")
                    position=(curve(last(node,"Pos")) or {}).get("components",{})
                    particle["positionTracks"]={axis:track.get("keys",[]) for axis,track in position.items() if axis in ("X","Y","Z")}
                    particle["positionRandom"]={axis:track.get("keys",[]) for axis,track in position.items() if axis in ("XR","YR","ZR")}
                    # Type-specific block (line, polyline, laser, decal, ring, disc ...): raw fields and curves.
                    block=child(node,"Data")
                    if block:
                        particle["data"]=fields(block)
                        shaped={}
                        for item in block.get("children",[]):
                            if not item.get("children"): continue
                            made=curve(item)
                            if not made: continue
                            if made.get("keys"): shaped[item["tag"]]=made["keys"]
                            elif made.get("components"): shaped[item["tag"]]={axis:track.get("keys",[]) for axis,track in made["components"].items() if track}
                        particle["dataCurves"]=shaped
                    # Enabled texture slots. A particle with no primary map but a distortion or other map
                    # is not an untextured solid.
                    particle["textureSlots"]=[tag for tag in ("TC1","TC2","TC3","TC4","TN","TR","TD","TP")
                        if child(node,tag) and fields(child(node,tag)).get("bEna")]
                    particle["drawPriority"]=native.get("DwPr")
                    particle["depthOffset"]=native.get("DpOf")
                    rotation_all=(curve(last(node,"Rot")) or {}).get("components",{})
                    particle["rotationRandom"]={axis:track.get("keys",[]) for axis,track in rotation_all.items() if axis in ("XR","YR","ZR")}
                    scale_all=(curve(last(node,"Scl")) or {}).get("components",{})
                    particle["scaleRandom"]={axis:track.get("keys",[]) for axis,track in scale_all.items() if axis in ("XR","YR","ZR")}
            for particle, node in zip(particles, groups("Ptcl")):
                scales = (curve(last(node,"Scl")) or {}).get("components", {})
                particle["scaleTracks"] = {axis: track["keys"] for axis, track in scales.items()}
                if args.job in LAYERED_TIMELINES:
                    stages=[{k:curve(last(stage,k)) or {} for k in ("Scl","Scr")} for stage in node["children"] if stage["tag"]=="UvSt"]
                    particle["scaleAxes"]=(curve(last(node,"Scl")) or {}).get("axisConnect") or 0
                    channels=[]
                    for tag in ("TC1","TC2"):
                        tex=fields(last(node,tag))
                        if not tex.get("bEna"):continue
                        if tag=="TC2" and not 0<=tex.get("TxNo",-1)<len(parsed["textures"]): continue
                        texture=particle["texture"] if tag=="TC1" else parsed["textures"][tex["TxNo"]]
                        if not texture:continue
                        texture_names[texture]=hashlib.sha256(texture.encode()).hexdigest()[:12]+"-"+Path(texture).stem+".png"
                        channels.append({"map":texture,"colorToAlpha":bool(tex["bC2A"]),"colorOp":tex["TCCT"],"alphaOp":tex["TCAT"],
                            "uv":stages[tex["UvSN"]] if tex["UvSN"]<len(stages) else {},"border":[tex["TBUT"],tex["TBVT"]]})
                    particle["channels"]=channels
                    colors=(curve(last(node,"Col")) or {}).get("components",{})
                    particle["alphaMultiplier"]=(colors.get("SclA") or {}).get("keys",[]) if colors.get("A") else []
        if path.endswith(("/abi_thm_abl012c4m.avfx", "/m0005och01c0t.avfx")) and not GENERIC:
            schedules = [nested_records(n, "Item", "bEna") for n in parsed["tree"] if n["tag"] == "Schd"]
            layers = [nested_records(n, "Item", "bEna") for n in parsed["tree"] if n["tag"] == "TmLn"]
            emitters = [n for n in parsed["tree"] if n["tag"] == "Emit"]
            births = []
            for schedule in schedules:
                for group in schedule:
                    for layer in layers[group["TlNo"]]:
                        emitter = emitters[layer["EmNo"]]
                        parts = nested_records(emitter, "ItPr", "bEnb")
                        if not group["bEna"] or not layer["bEna"] or fields(emitter).get("EVT") != 0:
                            continue
                        interval = curve(child(emitter, "CrI"))["keys"]
                        count = curve(child(emitter, "CrC"))["keys"]
                        if len(interval) != 1 or len(count) != 1 or count[0]["data"][2] != 1:
                            raise ValueError(f"Unverified point emitter for {path}")
                        step = int(interval[0]["data"][2])
                        for frame in range(layer["StTm"], layer["EdTm"], step):
                            births.extend({"particle": item["TgtB"], "frame": group["StTm"] + frame + item["GenD"]}
                                          for item in parts if item["bEnb"] and item["CrPr"] == 100)
            effects[path]["births"] = births
            for particle, node in zip(particles, (n for n in parsed["tree"] if n["tag"] == "Ptcl")):
                curves = curve(last(node, "Scl"))
                particle["scaleTracks"] = {axis: channel["keys"] for axis, channel in (curves or {}).get("components", {}).items()}
                if args.job=="acid-mist":
                    particle["uvStages"] = [
                        {key:(curve(last(group, key)) or {}).get("components",{}) for key in ("Scl","Scr")}
                        for group in node["children"] if group["tag"]=="UvSt"]
                    channel = fields(child(node,"TC2"))
                    if channel.get("bEna"):
                        secondary = parsed["textures"][channel["TxNo"]]
                        texture_names[secondary] = hashlib.sha256(secondary.encode()).hexdigest()[:12] + "-" + Path(secondary).stem + ".png"
                        particle["secondaryTexture"] = secondary
                    colors = (curve(last(node,"Col")) or {}).get("components",{})
                    particle["alphaMultiplier"] = (colors.get("SclA") or {}).get("keys",[])

    def timeline(path):
        if path in timelines:
            return
        entries = [entry for entry in tmb(resource(path))["entries"] if entry["tag"] in ("C002", "C010", "C012", "C063")]
        timelines[path] = entries
        for entry in entries:
            linked = entry["path"]
            if entry["tag"] == "C002":
                timeline(linked if linked.endswith(".tmb") else linked + ".tmb")
            elif entry["tag"] == "C012":
                decode_effect(linked)

    def timeline_path(row):
        return "chara/action/" + sheets["ActionTimeline"].rows[row]["Key"] + ".tmb"

    def effect_path(row):
        return "vfx/common/eff/" + sheets["VFX"].rows[row]["Column0"] + ".avfx"

    failed_effects = {}

    def safe_effect(path):
        try:
            decode_effect(path)
            return True
        except (LookupError, ValueError, KeyError, IndexError, struct.error, UnicodeError) as problem:
            failed_effects[path] = "%s: %s" % (type(problem).__name__, problem)
            effects.pop(path, None)
            return False

    def safe_timeline(path, seen=()):
        """Generic variant of timeline(): a broken nested reference removes that call only."""
        if path in timelines:
            return
        entries = [entry for entry in tmb(resource(path))["entries"] if entry["tag"] in ("C002", "C010", "C012", "C063")]
        kept = []
        for entry in entries:
            linked = entry["path"]
            if entry["tag"] == "C002":
                nested = linked if linked.endswith(".tmb") else linked + ".tmb"
                if nested in seen: continue
                try:
                    safe_timeline(nested, seen + (path,))
                except (LookupError, ValueError, struct.error, UnicodeError) as problem:
                    failed_effects[nested] = "%s: %s" % (type(problem).__name__, problem)
                    continue
            elif entry["tag"] == "C012" and not safe_effect(linked):
                continue
            kept.append(entry)
        timelines[path] = kept

    def generic_action(action_id):
        action = sheets["Action"].rows[action_id]
        entry = {"name": action["Name"], "castTime100ms": action.get("Cast100ms"), "omen": action.get("Omen")}
        end_key = sheets["ActionTimeline"].rows[action["AnimationEnd"]]["Key"]
        hit_key = sheets["ActionTimeline"].rows[action["ActionTimelineHit"]]["Key"]
        if not end_key: raise LookupError("Action %d has no release timeline" % action_id)
        if "[SKL_ID]" in end_key + hit_key:
            if action_id not in action_rigs: raise LookupError("Action %d needs the caster skeleton for %s" % (action_id, end_key))
            end_key = end_key.replace("[SKL_ID]", action_rigs[action_id])
            hit_key = hit_key.replace("[SKL_ID]", action_rigs[action_id])
            entry["skeleton"] = action_rigs[action_id]
        entry["release"] = "chara/action/" + end_key + ".tmb"
        safe_timeline(entry["release"])
        entry["hit"] = "chara/action/" + hit_key + ".tmb" if hit_key else entry["release"]
        if hit_key:
            try: safe_timeline(entry["hit"])
            except LookupError as problem:
                failed_effects[entry["hit"]] = str(problem)
                entry["hit"] = entry["release"]
        if action["AnimationStart"]:
            cast = sheets["ActionCastTimeline"].rows[action["AnimationStart"]]
            start_key = sheets["ActionTimeline"].rows[cast["Name"]]["Key"].replace("[SKL_ID]", action_rigs.get(action_id, "[SKL_ID]"))
            if start_key:
                try:
                    safe_timeline("chara/action/" + start_key + ".tmb")
                    entry["start"] = "chara/action/" + start_key + ".tmb"
                except LookupError as problem: failed_effects["chara/action/" + start_key + ".tmb"] = str(problem)
            if cast["VFX"] and sheets["VFX"].rows[cast["VFX"]]["Column0"] and safe_effect(effect_path(cast["VFX"])):
                entry["sharedCast"] = effect_path(cast["VFX"])
        if action["VFX"]:
            row = sheets["ActionCastVFX"].rows[action["VFX"]]["VFX"]
            if row and sheets["VFX"].rows[row]["Column0"] and safe_effect(effect_path(row)):
                entry["cast"] = effect_path(row)

        def expanded(source, origin=0, parent_actor=0, seen=()):
            calls, motions = [], []
            for call in timelines.get(source, []):
                frame = origin + call["time"] + call.get("actorTime", 0) + call.get("trackTime", 0)
                actor = call.get("actorIndex", 0) or parent_actor
                if call["tag"] == "C002":
                    nested = call["path"].removesuffix(".tmb") + ".tmb"
                    if nested in timelines and nested not in seen:
                        more = expanded(nested, frame, actor, seen + (source,))
                        calls.extend(more[0]); motions.extend(more[1])
                elif call["tag"] == "C012":
                    calls.append({"tag": "C012", "path": call["path"], "time": frame, "sourceTimeline": source,
                                  "actorIndex": actor, "sourceBindType": call["bind1"]["type"], "bind1": call["bind1"], "bind2": call["bind2"]})
                elif call["tag"] == "C010":
                    motions.append({"clip": call["path"], "frame": frame, "duration": call["duration"], "actorIndex": actor,
                                    "sourceFrames": call["animationFrameRange"], "timeControl": call["timeControl"], "sourceTimeline": source})
            return calls, motions

        release_calls, release_motion = expanded(entry["release"])
        hit_calls, hit_motion = expanded(entry["hit"]) if entry["hit"] != entry["release"] else ([], [])
        entry["visualCalls"] = {"release": release_calls, "hit": hit_calls,
            "charge": [{"tag": "C012", "path": entry[key], "time": 0} for key in ("sharedCast", "cast") if key in entry]}
        entry["motion"] = {"release": release_motion, "hit": hit_motion,
            "start": expanded(entry["start"])[1] if "start" in entry else []}

        # Presentation clock facts used by the client; every number is a native frame.
        def anchor_of(call, birth, in_hit):
            if birth["anchor"] in (0, 1): return birth["anchor"]
            return 1 if in_hit or call["actorIndex"] == 1 else 0
        target_onsets, arrivals = [], []
        for call in release_calls:
            effect = effects[call["path"]]
            for birth in effect.get("births", []):
                binder = effect["binders"][birth["binder"]] if 0 <= birth.get("binder", -1) < len(effect.get("binders", [])) else {}
                if binder.get("type") == 1 and binder.get("carryOver") and binder["start"].get("BPT") == 0 and binder["goal"].get("BPT") == 1:
                    full = [key["time"] for key in binder["carryOver"] if key["data"][2] >= 1.0]
                    if full: arrivals.append(call["time"] + birth["frame"] + min(full))
                elif anchor_of(call, birth, False) == 1:
                    target_onsets.append(call["time"] + birth["frame"])
        def sounds(source, origin=0, parent_actor=0, seen=()):
            rows = []
            for call in timelines.get(source, []):
                frame = origin + call["time"] + call.get("actorTime", 0) + call.get("trackTime", 0)
                actor = call.get("actorIndex", 0) or parent_actor
                if call["tag"] == "C002":
                    nested = call["path"].removesuffix(".tmb") + ".tmb"
                    if nested in timelines and nested not in seen: rows.extend(sounds(nested, frame, actor, seen + (source,)))
                elif call["tag"] == "C063":
                    rows.append((call["path"], call["soundIndex"], frame, actor))
            return rows
        release_sounds = sounds(entry["release"])
        hit_sounds = sounds(entry["hit"]) if entry["hit"] != entry["release"] else []
        shared = [(r[2], h[2]) for r in release_sounds if r[3] == 1 for h in hit_sounds if r[:2] == h[:2]]
        target_track = [r[2] for r in release_sounds if r[3] == 1] + [c["time"] for c in release_calls if c["actorIndex"] == 1]
        hit_first = min([h[2] for h in hit_sounds] + [c["time"] for c in hit_calls], default=0)
        if arrivals: entry["impactFrame"], entry["impactSource"] = min(arrivals), "linear-binder-arrival"
        elif shared: entry["impactFrame"], entry["impactSource"] = min(s[0] for s in shared), "release-target-sound-equals-hit-sound"
        elif target_onsets: entry["impactFrame"], entry["impactSource"] = min(target_onsets), "first-target-bound-particle"
        elif target_track: entry["impactFrame"], entry["impactSource"] = min(target_track), "first-target-track-event"
        else: entry["impactFrame"], entry["impactSource"] = 0, "no-target-event-in-release-timeline"
        entry["hitTimelineOffset"] = (min(s[0] - s[1] for s in shared) if shared else max(0, entry["impactFrame"] - hit_first)) if hit_calls or hit_sounds else 0
        entry["targetTimelineOffset"] = entry["hitTimelineOffset"]
        release_target_paths = {call["path"] for call in release_calls
            if any(anchor_of(call, birth, False) == 1 for birth in effects[call["path"]].get("births", []))}
        for call in hit_calls:
            call["time"] += entry["hitTimelineOffset"]
            if call["path"] in release_target_paths: call["duplicateOfRelease"] = True
        entry["flightArrivals"] = sorted(set(arrivals))
        return entry

    actions = {}
    ids = {"conjurer": (119,120,121,135), "marauder": (31,37,46,48,7531), "archer": (97,98,100,101), "polyglot": (7422,16507), "overpower": (41,), "ballad": (110,114,3561), "ley-lines": (3573,), "acid-mist":(364,1014), "fire":(141,), "class-adapters":(9,25798),"sastasha":(351,555,556),
           "actions":tuple(int(x.split("@")[0]) for x in (args.ids or "").split(",") if x)}[args.job]
    # Monster timelines are stored per skeleton: "id@m0373" names the rig that fills [SKL_ID].
    action_rigs = {int(x.split("@")[0]): x.split("@")[1] for x in (args.ids or "").split(",") if "@" in x}
    for action_id in ids:
        if GENERIC:
            try:
                actions[action_id] = generic_action(action_id)
            except (LookupError, ValueError, KeyError, struct.error, UnicodeError) as problem:
                unresolved[action_id] = "%s: %s" % (type(problem).__name__, problem)
            continue
        action = sheets["Action"].rows[action_id]
        entry = {"name": action["Name"], "release": timeline_path(action["AnimationEnd"]),
                 "hit": timeline_path(action["ActionTimelineHit"])}
        if action["AnimationStart"]:
            cast = sheets["ActionCastTimeline"].rows[action["AnimationStart"]]
            entry["start"] = timeline_path(cast["Name"])
            timeline(entry["start"])
            if cast["VFX"]:
                entry["sharedCast"] = effect_path(cast["VFX"])
                decode_effect(entry["sharedCast"])
        if action["VFX"]:
            entry["cast"] = effect_path(sheets["ActionCastVFX"].rows[action["VFX"]]["VFX"])
            decode_effect(entry["cast"])
        for key in ("release", "hit"):
            timeline(entry[key])
        if args.job in LAYERED_TIMELINES:
            def expanded(source,origin=0,parent_actor=0):
                calls=[]
                for call in timelines[source]:
                    frame=origin+call["time"]+call.get("actorTime",0)+call.get("trackTime",0)
                    actor=call.get("actorIndex",0) or parent_actor
                    if call["tag"]=="C002":
                        calls.extend(expanded(call["path"].removesuffix(".tmb")+".tmb",frame,actor))
                    elif call["tag"]=="C012":
                        cue={"tag":"C012","path":call["path"],"time":frame,"sourceTimeline":source,"actorIndex":actor}
                        if action_id==141: cue["sourceBindType"]=call["bind1"]["type"]
                        calls.append(cue)
                return calls
            entry["visualCalls"]={phase:expanded(entry[key]) for phase,key in (("release","release"),("hit","hit"))}
            entry["visualCalls"]["charge"]=[{"tag":"C012","path":entry[key],"time":0} for key in ("sharedCast","cast") if key in entry]
            if action_id == 3561:
                calls = entry["visualCalls"]["release"]
                entry["visualCalls"]["release"] = [c for c in calls if c["actorIndex"] == 0]
                entry["visualCalls"]["recipient"] = [c for c in calls if c["actorIndex"] == 1]
            if args.job == "sastasha":
                # A target effect may be in the caster timeline. Keep that track
                # for the actual hit, including its original relative onset.
                calls=entry["visualCalls"]["release"]
                recipient=[c for c in calls if c["actorIndex"]==1]
                entry["visualCalls"]["release"]=[c for c in calls if c["actorIndex"]!=1]
                if recipient:
                    entry["visualCalls"]["hit"]=recipient
                if action_id==351:
                    # The release's target track and the explicit target TMB
                    # both issue the same SCD index at native frame 2.
                    pair=[(e["path"],e["soundIndex"],sum(e.get(k,0) for k in ("time","actorTime","trackTime")))
                          for src in ("release","hit") for e in timelines[entry[src]] if e["tag"]=="C063" and
                          (src=="hit" or e.get("actorIndex")==1)]
                    if len(pair)!=2 or pair[0]!=pair[1]:raise ValueError("Chopper hit sound changed")
                    entry["targetTimelineOffset"]=0
            if args.job == "overpower":
                target_sound, = [e for e in timelines[entry["release"]] if e["tag"] == "C063" and e["actorIndex"] == 1]
                hit_sound, = [e for e in timelines[entry["hit"]] if e["tag"] == "C063"]
                assert (target_sound["path"], target_sound["soundIndex"]) == (hit_sound["path"], hit_sound["soundIndex"])
                def frame(e): return e["actorTime"] + e["trackTime"] + e["time"]
                entry["targetTimelineOffset"] = frame(target_sound) - frame(hit_sound)
                for call in entry["visualCalls"]["hit"]:
                    call["time"] += entry["targetTimelineOffset"]
        actions[action_id] = entry
    if args.job == "ley-lines":
        ground = effect_path(377)
        decode_effect(ground)
        actions[3573]["ground"] = ground
        original = avfx(resource(ground))
        ground_effect = effects[ground]
        for texture in original["textures"]:
            texture_names[texture] = hashlib.sha256(texture.encode()).hexdigest()[:12] + "-" + Path(texture).stem + ".png"
        emitter = next(n for n in original["tree"] if n["tag"] == "Emit")
        ground_effect["emitterLife"] = value(child(emitter, "Life"), "Val", "f32")
        ground_effect["interval"] = curve(child(emitter, "CrI"))["keys"][0]["data"][2]
        ground_effect["spawns"] = {item["TgtB"]: item["GenD"] for item in nested_records(emitter, "ItPr", "bEnb") if item["bEnb"]}
        for particle, node in zip(ground_effect["particles"], (n for n in original["tree"] if n["tag"] == "Ptcl")):
            uv = [n for n in node["children"] if n["tag"] == "UvSt"]
            source_fields = fields(node)
            particle["loopStart"] = source_fields.get("LpSt", 0)
            particle["loopEnd"] = source_fields.get("LpEd", 0)
            particle["uvTransforms"] = [{tag: (curve(last(group, tag)) or {}).get("components", {}) for tag in ["Scl", "Scr"]} for group in uv]
            particle["primaryIsMask"] = bool(fields(child(node, "TC1")).get("bC2A"))
            channel = fields(child(node, "TC2"))
            particle["secondaryTexture"] = original["textures"][channel["TxNo"]] if channel.get("bEna") else None
            particle["secondaryIsMask"] = bool(channel.get("bC2A"))
        for mesh, original_mesh in zip(ground_effect["models"], original["models"]):
            mesh["uv2"] = [v["uvs"][1] for v in original_mesh["vertices"]]
    requests = [{"nativePath": path, "filename": name} for path, name in sorted(texture_names.items())]
    request_path = dest / "texture-requests.json"
    request_path.write_text(json.dumps(requests), encoding="utf-8")
    subprocess.run(bridge + [str(request_path), str(dest / "textures"), "--texture-batch"], check=True)
    exported = json.loads((dest / "textures/texture-export.json").read_text(encoding="utf-8"))
    if len(exported) != len(requests) or any(item.get("error") for item in exported):
        raise ValueError("Incomplete native texture export for " + args.job)
    textures = {item["nativePath"]: {"file": Path(item["path"]).name, "format": item["format"],
                "sourceSha256": item["sourceSha256"], "outputSha256": item["outputSha256"]} for item in exported}
    result = {"actions": actions, "timelines": timelines, "effects": effects, "textures": textures,
              "sources": records, "inputSheets": {key: sheet.sources for key, sheet in sheets.items()}}
    if args.job=="archer" or args.job in LAYERED_TIMELINES:
        config=Path(__file__).resolve().parents[2]/"config/characters/appearance.json"
        races={row["modelRaceCode"] for row in json.loads(config.read_text("utf-8"))["identities"]}
        bind_points={}
        rigs={race:"human" for race in races}
        if args.job=="sastasha":
            rigs.update(m0017="monster",d1007="demihuman")
        for extra in filter(None, args.rigs.split(",")):
            rigs[extra.split(":")[0]]=extra.split(":")[1]
        for race,kind in sorted(rigs.items()):
            eid=f"chara/{kind}/{race}/skeleton/base/b0001/eid_{race}b0001.eid"
            try: raw_eid=resource(eid)
            except LookupError as problem:
                if not GENERIC: raise
                unresolved["eid:"+race]=str(problem)
                continue
            if raw_eid[:8]!=b"die\x002101" or len(raw_eid)!=16+64*struct.unpack_from("<I",raw_eid,8)[0]:
                if GENERIC:
                    unresolved["eid:"+race]="Unsupported EID format "+raw_eid[:8].hex()
                    continue
                raise ValueError("Unsupported EID format "+eid)
            points={}
            for at in range(16,len(raw_eid),64):
                name,index,*coords=struct.unpack_from("<32si6f",raw_eid,at)
                points[index]={"bone":name.split(b"\0")[0].decode("ascii"),"offset":coords[:3]}
            bind_points[race]=points
        result["bindPoints"]=bind_points
    if GENERIC:
        result["unresolvedActions"]=unresolved
        result["failedDependencies"]=failed_effects
    (dest / "presentation.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if args.sound_tool:
        export_sounds(dest, actions, timelines, args.dotnet.resolve(), args.sound_tool.resolve(), args.sqpack.resolve())
    if args.job=="polyglot":
        evidence=Path(__file__).resolve().parents[2]/"evidence/client/polyglot/source.json"
        evidence.parent.mkdir(parents=True,exist_ok=True)
        proof={}
        for id,entry in actions.items():
            proof[id]={"name":entry["name"],"timelines":{key:{"path":entry[key],"sha256":records[entry[key]]["sha256"]}
                for key in ("start","release","hit")},"calls":{}}
            for phase,events in entry["visualCalls"].items():
                proof[id]["calls"][phase]=[{"atFrame":call["time"],"path":call["path"],"sha256":records[call["path"]]["sha256"],
                    "particles":len(effects[call["path"]]["particles"]),"embeddedModels":len(effects[call["path"]]["models"]),
                    "renderedTypes":sorted({p["type"] for p in effects[call["path"]]["particles"] if p["type"] in (1,2,5,8) and p["texture"] and p["life"]>0})}
                    for call in events]
        waves=json.loads((dest/"audio-bindings.json").read_text("utf-8"))["bindings"] if args.sound_tool else {}
        sounds={id:[{"nativePath":event["path"],"section":event["soundIndex"],"frame":event["time"]+event.get("actorTime",0)+event.get("trackTime",0),
                     "sourceSha256":event["decodedAudio"]["sourceSha256"],"duration":event["decodedAudio"]["duration"]} for event in v["release"]["events"]]
            for id,v in waves.items()}
        evidence.write_text(json.dumps({"actions":proof,"sounds":sounds,"nativeTextures":len(textures),
            "uv":"Texture-border Mirror with native 2D axis links; both color channels, source vertex colors and alpha keys.",
            "scope":"Point-in-time samples of native powder, windmill, quad and embedded models. Particle births include nested emitters; random scatter, camera-only effects, full repeated emissions, noise/distortion and original shader parity are not implemented."},
            ensure_ascii=False,indent=2)+"\n","utf-8")
    if args.job=="archer":
        project=Path(__file__).resolve().parents[2]
        report={}
        for row,action in actions.items():
            timeline=action["release"]
            emitted=[]
            for event in timelines[timeline]:
                if event["tag"]!="C012": continue
                path=event["path"]
                original=effects[path]
                anchors={}
                for birth in original["births"]:
                    particle=original["particles"][birth["particle"]]
                    if particle["texture"] and particle["type"] in (1,2,5,8) and particle["life"]>0:
                        endpoint="caster" if birth["anchor"]==0 else "target"
                        anchors.setdefault(endpoint,[]).append(int(event["actorTime"]+event["trackTime"]+event["time"]+birth["frame"]))
                emitted.append({"avfx":path,"sha256":records[path]["sha256"],"firstParticleFrame":{k:min(frames) for k,frames in anchors.items()}})
            report[row]={"name":action["name"],"release":timeline,"timelineSha256":records[timeline]["sha256"],
                         "visuals":emitted,"sounds":[{"path":e["path"],"section":e["soundIndex"],"frame":e["actorTime"]+e["trackTime"]+e["time"]}
                                    for e in timelines[timeline] if e["tag"]=="C063"]}
        evidence=project/"evidence/client/archer/source.json"
        evidence.parent.mkdir(parents=True,exist_ok=True)
        evidence.write_text(json.dumps({"actions":report,"sourceTextures":len(textures),
            "casterBindSources":{path:record["sha256"] for path,record in records.items() if path.endswith(".eid")},
            "damageCircle":"Target binder type 2 resolves on the caster-facing edge of the target model's measured cylinder.",
            "arrow":{"sourceItem":1889,"meshAttribute":"atr_arrow",
            "launchClock":"Original C043 weapon attribute windows","flight":"Client interpolates the detached native arrow between the weapon and its target during each C043 window."},
            "scope":"Direct release C012 calls with positive-life textured powder, windmill, quad and model particles at the source AVFX endpoint. Native TMB timing, model vertices, color/scale keys and original C063 sections. Includes one sample per active emitter particle entry. Strip/light primitives, randomized emission and secondary-layer blending are not evaluated."},
            ensure_ascii=False,indent=2)+"\n","utf-8")
    if args.job=="acid-mist":
        timeline=actions[364]["release"]
        if timeline!=actions[1014]["release"]: raise ValueError("Acid Mist variants have different releases")
        event=next(e for e in timelines[timeline] if e.get("path","").endswith("/m0005och01c0t.avfx"))
        effect=effects[event["path"]]
        report={"rows":[364,1014],"name":actions[364]["name"],"timeline":timeline,"timelineSha256":records[timeline]["sha256"],
                "nativeEvent":event,"nativeAvfxSha256":records[event["path"]]["sha256"],"births":effect["births"],
                "displayedParticles":[{"particle":i,"type":effect["particles"][i]["type"],"life":effect["particles"][i]["life"],
                    "model":effect["particles"][i]["model"],"texture":effect["particles"][i]["texture"],
                    "secondary":effect["particles"][i].get("secondaryTexture")} for i in (3,4)],
                "textures":{k:v for k,v in textures.items() if "/monster/m0005/" in k}}
        (Path(__file__).resolve().parents[2]/"evidence/enemy-motion/acid-mist-release-source.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if args.job == "ley-lines":
        art = next(path for path in effects if path.endswith("/abi_thm_abl012c4m.avfx"))
        sound = next(event for event in timelines[actions[3573]["release"]] if event["tag"] == "C063")
        proof = {
            "actionId": 3573, "name": actions[3573]["name"], "releaseTimeline": actions[3573]["release"],
            "sourceTimelineSha256": records[actions[3573]["release"]]["sha256"],
            "primaryReleaseEvents": timelines[actions[3573]["release"]],
            "displayedAvfx": art, "avfxSha256": records[art]["sha256"], "particleBirths": effects[art]["births"],
            "primaryTextures": {p["texture"]: textures[p["texture"]] for p in effects[art]["particles"]},
            "sound": {"nativePath": sound["path"], "index": sound["soundIndex"]},
            "scope": "Caster-origin C4 release meshes and the original C063 sound. Weapon-bound C2/C3, C1, shared ending AVFX, secondary texture compositing and randomized transforms remain outside this release rendering.",
        }
        if args.sound_tool:
            audio = json.loads((dest / "audio-bindings.json").read_text("utf-8"))["decodedAudio"][sound["path"]]
            proof["sound"].update({k: audio[k] for k in ["duration", "sourceSha256", "decodedSha256"]})
        report = Path(__file__).resolve().parents[2] / "evidence/client/ley-lines-release-source.json"
        report.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        crest = ground_effect["models"][0]
        counterpart = next(path for path in effects if path.endswith("/abi_thm_abl012c1m.avfx"))
        cast_models = avfx(resource(counterpart))["models"]
        same_geometry = len(original["models"]) == len(cast_models) and all(
            ground_model["vertices"] == cast_model["vertices"] and ground_model["triangles"] == cast_model["triangles"]
            for ground_model, cast_model in zip(original["models"], cast_models))
        if not same_geometry or ground_effect["emitterLife"] != -1:
            raise ValueError("The field must share the original deployment crest and have an indefinite emitter.")
        ground_proof = {"vfxRow":377, "nativePath":ground, "nativeSha256":records[ground]["sha256"],
            "sameCrestAsAction3573Release":counterpart, "identicalNativeGeometryRecords":len(cast_models), "crestVertices":len(crest["positions"]),
            "crestTriangles":len(crest["indices"]) // 3, "bounds":[[min(v[i] for v in crest["positions"]),max(v[i] for v in crest["positions"])] for i in range(3)],
            "emitterLife":ground_effect["emitterLife"], "creationInterval":ground_effect["interval"], "spawnFrameOffsets":ground_effect["spawns"],
            "textures":{name:textures[name] for name in original["textures"]}, "sourceVfxTable":sheets["VFX"].sources}
        (report.parent / "ley-lines-ground-source.json").write_text(json.dumps(ground_proof,indent=2) + "\n", encoding="utf-8")
    print(f"{len(actions)} actions, {len(timelines)} timelines, {len(effects)} AVFX, {len(textures)} native textures")


if __name__ == "__main__":
    main()
