"""Join installed TC archive entries, project conversions and the 7.3 reference snapshot."""

import hashlib
import json
import sqlite3
import struct
import sys
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACK = "state/reference-pack/ffxiv_codex_reference"
CACHE = "state/conversion-cache"
FIRE = f"{CACHE}/vfx/fire"
AUDIT = "evidence/asset-audit"
sys.path.insert(0, str(ROOT / "tools/engine_route"))
from prepare_mounts import SQPACK, TABLES, Source, animation, read_sheet


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def local_name(path):
    p = Path(path)
    return (p.relative_to(ROOT) if p.is_absolute() and p.is_relative_to(ROOT) else p).as_posix()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def connect(path):
    db = sqlite3.connect((ROOT / path).as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def row(db, table, field, value, columns):
    result = db.execute(f"select {columns} from {table} where {field}=?", (value,)).fetchone()
    return dict(result) if result else None


def archive_bytes(entry):
    # The catalogue contains the local header offset, including ZIP64 archives.
    with open(entry["archive"], "rb") as source:
        source.seek(entry["header_offset"])
        header = struct.unpack("<4s5H3I2H", source.read(30))
        assert header[0] == b"PK\x03\x04"
        name = source.read(header[-2]).decode("utf8")
        assert name == entry["member"]
        source.seek(header[-1], 1)
        compressed = source.read(entry["compressed_size"])
    if header[3] == 8:
        data = zlib.decompress(compressed, -15)
    elif header[3] == 0:
        data = compressed
    else:
        raise ValueError(f"Unsupported ZIP codec {header[3]} for {name}")
    assert len(data) == entry["raw_size"] and f"{zlib.crc32(data):08x}" == entry["crc32"]
    return data


class Mapping:
    def __init__(self):
        self.index = connect("state/assets.sqlite")
        self.ref = connect(f"{PACK}/ffxiv_tw_reference.sqlite3")
        self.files = {}
        self.converted = {}
        self.events = {}
        self.sheets = {}

    def installed_row(self, sheet, row_id, columns):
        data = read_sheet(TABLES, sheet, row_ids={row_id})
        files = [self.asset("exd/"+Path(f["path"]).name, f["sha256"], f["path"]) for f in data.sources]
        key = f"{sheet}/{row_id}"
        self.sheets[key] = {"files":files, "physicalColumns":{k:data.rows[row_id][k] for k in columns}}
        return key

    def output(self, path):
        path = local_name(path)
        if path not in self.converted:
            file = ROOT / path
            with file.open("rb") as stream:
                self.converted[path] = {"bytes": file.stat().st_size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
        return path

    def asset(self, path, expected=None, output=None):
        if path not in self.files:
            key = f"{zlib.crc32(path.lower().encode('utf8')) ^ 0xffffffff:08x}"
            candidates = self.index.execute("""
                select a.id, b.repo, b.pack, b.path archive, a.member, a.source_dat,
                       a.source_offset, a.header_offset, a.raw_size, a.compressed_size, a.crc32
                from assets a join archives b on a.archive_id=b.id where path_hash=? order by a.id
            """, (key,)).fetchall()
            found = []
            for candidate in candidates:
                entry = dict(candidate)
                entry["sha256"] = digest(archive_bytes(entry))
                found.append(entry)
            same = [e for e in found if expected and e["sha256"] == expected.lower()]
            entries = same or found
            self.files[path] = {
                "pathHash": key, "verifiedZipEntries": entries,
                "identity": "canonical path hash + exact installed bytes" if same else
                "canonical path hash + unique byte-verified ZIP member" if len(entries) == 1 else
                "ambiguous hash" if entries else "no archive index match",
                "outputs": [],
            }
        f = self.files[path]
        if expected:
            f["sourceReadSha256"] = expected.lower()
            f["archiveMatchesSourceReader"] = any(e["sha256"] == expected.lower() for e in f["verifiedZipEntries"])
            if f["archiveMatchesSourceReader"]:
                f["identity"] = "canonical path hash + exact installed bytes"
        if output:
            key = self.output(output)
            if key not in f["outputs"]:
                f["outputs"].append(key)
        return path

    def event(self, key, **data):
        self.events[key] = data

    def model(self, folder, out):
        mat = read(folder / "evidence.json")
        native = mat["nativePath"]
        self.asset(native, digest((ROOT / folder / "native-lumina.mdl").read_bytes()), out)
        deps = {}
        for d in mat["dependencies"]:
            if d.get("sourceSha256"):
                self.asset(d["path"], d["sourceSha256"])
                for tex in d.get("dependencies", []):
                    self.asset(tex["Path"], tex["sha256"])
            if d.get("path"):
                deps[d["path"]] = d.get("shader") or d.get("usage")
                self.asset(d["path"])
                if d.get("converted") and (ROOT / folder / d["converted"]).is_file():
                    self.asset(d["path"], output=folder / d["converted"])
        return {"mesh": native, "materialAndTextures": deps, "meshCount": mat.get("mainMeshes"),
                "vertices": mat.get("vertices"), "triangles": mat.get("triangles"), "scene": self.output(out)}

    def action(self):
        src = read("evidence/client/fire/source.json")
        profile = read(f"{FIRE}/presentation.json")
        audio = read(f"{FIRE}/audio-bindings.json")
        previous = read("evidence/client/fire/play.json")
        act = row(self.ref, "action_reference_tw", "action_id", 141,
                  "action_id,name_tw,icon_id,class_job_id_raw,learn_level_raw,pvp_flag_raw,cast_100ms_raw,recast_100ms_raw,runtime_ready")
        guide=row(self.ref, "official_guide_action_index", "record_key", "tw-guide:BLM:PVE:action:pve_action__02",
                  "record_key,action_id,name_tw_guide,mode,learn_level_guide,cast_time_display,recast_time_display,resource_cost_display,range_m,guide_level_context_note,source_url,source_patch,target_patch,id_mapping_status")
        assert guide["action_id"]==act["action_id"] and guide["learn_level_guide"]==act["learn_level_raw"]
        links = row(self.ref, "action_presentation_bindings_tw", "action_id", 141,
                    "cast_timeline_id_raw,cast_action_timeline_id_raw,cast_tmb_path_candidate,start_vfx_id_raw,start_vfx_path_candidate,action_cast_vfx_id_raw,cast_vfx_id_raw,cast_vfx_path_candidate,execution_timeline_id_raw,execution_tmb_path_candidate,hit_timeline_id_raw,hit_tmb_path_candidate")
        action = profile["actions"]["141"]
        assert [links[x] for x in ("cast_tmb_path_candidate","execution_tmb_path_candidate","hit_tmb_path_candidate")] == [action[x] for x in ("start","release","hit")]
        for files in src["tables"].values():
            for f in files:
                self.asset("exd/" + Path(f["path"]).name, f["sha256"], f["path"])
        for name, asset in profile["sources"].items():
            if "/human/" not in name or "/c0101/" in name:
                self.asset(name, asset["sha256"], f"{FIRE}/raw/{asset['file']}")
        for name, asset in profile["textures"].items():
            self.asset(name, asset["sourceSha256"], f"{FIRE}/textures/{asset['file']}")
        for stage, native in [("cast-started", "charge"), ("cast-completed", "release"), ("damage", "impact")]:
            effects = list(previous["phases"][native])
            calls = {timeline: [e for e in entries if e.get("path") in effects or e["tag"] == "C010"]
                     for timeline, entries in profile["timelines"].items()
                     if timeline == action[{"charge":"start","release":"release","impact":"hit"}[native]]
                     or any(e.get("path") in effects for e in entries)}
            layers = {}
            for path in effects:
                fx = profile["effects"][path]
                layers[path] = {"textureDependencies": sorted({q["texture"] for q in fx["particles"] if q.get("texture")}),
                                "particleDefinitions": len(fx["particles"])}
            self.event("action.141." + stage, nativeAction=act, referenceRows=links, officialGuideCrosscheck=guide,
                       nativeSheetEvidence="evidence/client/fire/source.json#/tables", projectAbility="thm.fire",
                       calls=calls, effects=layers, selector={"source":"casting actor","target":"selected enemy","clock":"native TMB 30 fps; authority 60 ticks/s"},
                       sourceFlight=src["flightBinder"] if native=="release" else None,
                       projectProof="evidence/client/fire/play.json#/phases/"+native,
                       boundedRenderer=src["scope"])
        for native, sound in {**src["sounds"], **src["silent"]}.items():
            decoded = audio["decodedAudio"].get(native)
            self.asset(native, sound["sourceSha256"], decoded["output"] if decoded else None)
            commands = []
            for timeline, entries in profile["timelines"].items():
                for e in entries:
                    if e.get("path")==native and e["tag"]=="C063":
                        commands.append({"timeline": timeline, **e, "absoluteNativeFrame":e["time"]+e["actorTime"]+e["trackTime"]})
            pack_rows = [dict(r) for r in self.ref.execute("select source_table,sound_reference_id from sfx_catalog_tw where lower(canonical_game_path)=lower(?)",(native,))]
            self.event("action.141.sound."+Path(native).stem, referenceCatalogMatches=pack_rows,
                       nativeAction=141, sourcePath=native, container={"soundIndex":0,**{k:v for k,v in sound.items() if k in ("trackAudioPairs","tracks","soundType","masterVolume","playTimeMs")}},
                       nativeCommands=commands, runtime="audible" if decoded else "silent: native masterVolume=0",
                       proof="evidence/client/fire/play.json#/audible" if decoded else "evidence/client/fire/source.json#/silent")
        pap="chara/human/c0101/animation/a0001/bt_common/resident/action.pap"
        raw=Source(SQPACK).read(pap)
        parts=animation(raw)
        records=parts["animations"]
        source=self.asset(pap,digest(raw),f"{CACHE}/c0101/player-starter.scn")
        export_names={"cbbm_mgc_thm_1":"cast_start","cbbm_mgc_thm_2lp":"cast_loop","cbbm_mgc_thm_3":"cast_release"}
        takes=[{"nativeName":r["name"],"havokIndex":r["havok_index"],"actorClip":export_names[r["name"]],
                "isolatedConversion":"tools/engine_route/evidence/actor-c0101/exports/"+export_names[r["name"]]+".export.json"}
               for r in records if r["name"] in export_names]
        havok_sha=digest(raw[parts["havok_offset"]:parts["tmb_offset"]])
        for take in takes:
            export=read(take["isolatedConversion"])
            assert export["source_sha256"]==havok_sha and export["animation_index"]==take["havokIndex"]
        self.event("action.141.actor-motion", actorModel="c0101", calls=[{"timeline":n,"name":e["path"],"frame":e["time"]} for n,es in profile["timelines"].items() for e in es if e["tag"]=="C010"],
                   source=source, takes=takes, sourceHavokSha256=havok_sha,
                   originalConverterCatalogId=self.files[pap]["verifiedZipEntries"][0]["id"],
                   evidence="tools/engine_route/evidence/actor-c0101/caster/scene-playback.json",
                   converted=self.output(f"{CACHE}/c0101/player-starter.scn"))

    def hud_weapon(self):
        icon = read(f"{CACHE}/ui/icons/ability-icons.json")["thm.fire"]
        decoded = next(x for x in read(f"{CACHE}/ui/icons/texture-export.json") if x["path"]==icon["path"])
        self.event("hud.action.141", sheet="Action/141.Icon", icon=icon["sourceIconId"],
                   requested=self.asset(icon["sourceNativePath"]),
                   selected=self.asset(decoded["nativePath"],decoded["sourceSha256"],decoded["path"]),
                   format=decoded["format"], size=[decoded["width"],decoded["height"]], source="state/conversion-cache/ui/icons/texture-export.json")
        layouts = [("elemental", "gauges/jobhudblm0", "NativeJobGauge.gd"),
                   ("hotbar", "hotbar/actionbar", "JobHud.gd"), ("target", "target/targetinfo/targetinfo", "TargetHud.gd")]
        for key, path, client in layouts:
            filename = f"{CACHE}/ui/{path}-layout.json"
            data = read(filename)
            atlas = {str(a["Id"]):self.asset(a["nativePath"],a["sha256"],a["path"]) for a in data["atlas"]}
            widgets = data["widgets"]
            if isinstance(widgets,dict):
                widgets=[widgets]
            self.event("hud."+key, original=self.asset(data["nativePath"],data["sourceSha256"],filename),
                       uldEntry={"widgets":[{"id":w["Id"],"nodeCount":w["NodeCount"]} for w in widgets],
                                 "partLists":[{"id":p["Id"],"count":p["PartCount"]} for p in data["parts"]],"atlasIds":atlas},
                       state="src/Reimagined.Client/"+client,
                       gating="THM/BLM elemental stance; advanced components require their own unlock predicates" if key=="elemental" else None,
                       nodeEvidence=filename)
        mapping = read(f"{CACHE}/c0101/source-config-starter-materials.json")["attachments"]
        weapon = next(w for w in mapping if w["item_id"]==2055)
        folder = Path(local_name(weapon["model"])).parent
        item=self.installed_row("Item",2055,["Column0","Column10","Column67"])
        job=self.installed_row("ClassJob",7,["Column0","Column1","Column12"])
        main=self.sheets[item]["physicalColumns"]["Column10"]
        assert [(main >> (i*16)) & 65535 for i in range(4)] == [901,15,9,0]
        assert self.sheets[job]["physicalColumns"]["Column12"]==2055
        imc="chara/weapon/w0901/obj/body/b0015/b0015.imc"
        self.event("weapon.2055.equipped", nativeSheet="ClassJob/7 starting weapon → Item/2055.ModelMain",
                   packRow=row(self.ref,"weapons_and_tools_tw","item_id",2055,"item_id,name_tw,icon_id,model_main_raw,model_sub_raw"),
                   native=self.model(folder,f"{CACHE}/c0101/player-starter.scn"),installedRows=[job,item],
                   imc=self.asset(imc,digest(Source(SQPACK).read(imc))),
                   attachment={"character":"c0101","bone":weapon["bone"],"variant":weapon["material_variant"],
                               "weaponEffectPoint5":read("evidence/client/fire/source.json")["weaponEffectPoints"][weapon["native_path"]]["points"]["5"]},
                   source=f"{CACHE}/c0101/source-config-starter-materials.json#/attachments",
                   gameplayProjection="Original item identity and right-hand attachment. Project leveling, item grants and resource balance have their own rules.")

    def music(self):
        cues = read(f"{CACHE}/audio/areas/music-bindings.json")["cues"]
        victory_source=f"{CACHE}/audio/totorak/music-bindings.json"
        victory=read(victory_source)
        cues["victory"]={**victory["cues"]["victory"],
                         "sourceField":next(x for x in victory["sourceFields"] if x["sheet"]=="InstanceContent" and x["value"]==18)}
        verified = {x["cue"]:x for x in read("evidence/client/native-music-playback.json")["cues"]}
        for key in ("system.character", "town.uldah", "field.140.exploration", "field.140.battle","victory"):
            cue=cues[key]
            pack=row(self.ref,"bgm_catalog_tw","bgm_id",cue["bgmId"],"bgm_id,canonical_game_path,same_path_bgm_ids,runtime_ready")
            assert pack["canonical_game_path"].lower()==cue["nativePath"].lower()
            installed=self.installed_row("BGM",cue["bgmId"],["Column0"])
            assert self.sheets[installed]["physicalColumns"]["Column0"].lower()==cue["nativePath"].lower()
            origin=read(Path(cue["output"]).parent / "audio-evidence.json")
            if cue.get("layout"):self.asset(cue["layout"],cue["layoutSha256"])
            context=None
            if cue.get("situation"):
                source=cue["sourceField"]
                situation=source.get("situation",source.get("value"))
                context=row(self.ref,"bgm_situations_tw","situation_id",situation,"situation_id,DaytimeID,NightID,BattleID,DaybreakID,TwilightID")
                assert all(context[k]==v for k,v in cue["situation"].items())
            elif key=="victory":
                context=dict(self.ref.execute("select instance_content_id,source_field,bgm_id,canonical_game_path from duty_bgm_bindings_tw where instance_content_id=1 and source_field='WinBGM' and bgm_id=18").fetchone())
            self.event("music."+key, sheet="BGM", packRow=pack, sourceField=cue["sourceField"], situation=cue.get("situation"),
                       contextReference=context,
                       path=self.asset(cue["nativePath"],cue["sourceSha256"],cue["output"]),
                       entry={"audioSection":0,"audioSectionCount":origin["audioSections"],**cue["audio"]}, installedRow=installed,
                       source=(victory_source if key=="victory" else f"{CACHE}/audio/areas/music-bindings.json")+f"#/cues/{key}",
                       projectPlayback=verified.get(key), director="src/Reimagined.Client/NativeMusic.gd",
                       adaptation="Native victory cue from InstanceContent/1. The project's field-hunt completion also selects this cue; official Western Thanalan wildlife do not establish this association." if key=="victory" else None,
                       officialDirectorParity="unverified")

    def enemy(self, route):
        config=next(r for r in read("config/travel/field-hunts.json") if r["dungeon"]["id"]==route)
        enemy=config["stages"][0]["enemies"][0]
        data=read(f"{CACHE}/field-hunts/enemies.json")
        actor=next(x for x in data.values() if x["nativePath"]==enemy["nativeModelPath"] and x["variant"]==enemy["nativeMaterialVariant"])
        folder=Path(local_name(actor["model"])).parent
        pap=self.asset(actor["sourcePap"],actor["locomotionSource"]["papSha256"],actor["model"])
        skel=self.asset(actor["sourceSkeleton"],actor["locomotionSource"]["skeletonSha256"],actor["model"])
        identity=row(self.ref,"monster_model_reference_tw","bnpc_base_id",enemy["bnpcBase"],"bnpc_base_id,bnpc_name_id,name_binding_status,model_chara_id,model_id,body_base_id,variant_id")
        assert identity["model_chara_id"]==enemy["modelChara"]
        base=self.installed_row("BNpcBase",enemy["bnpcBase"],["Column0","Column3"])
        name=self.installed_row("BNpcName",enemy["bnpcName"],["Column0"])
        model=self.installed_row("ModelChara",enemy["modelChara"],["Column3","Column5","Column6","Column7"])
        assert self.sheets[base]["physicalColumns"]["Column3"]==enemy["modelChara"] and self.sheets[name]["physicalColumns"]["Column0"]==enemy["name"]
        self.event("enemy."+route, projectEncounterId=enemy["id"], tcName=enemy["name"],
                   projectJoins={key:enemy[key] for key in ("bnpcName","bnpcBase","modelChara","nativeMaterialVariant")},
                   reference=identity, installedRows=[base,name,model], native=self.model(folder,actor["model"]), skeleton=skel, pap=pap,
                   takes=actor["animations"], walkRunTakeIndices=actor["locomotionSource"]["clipHavokIndices"],
                   gameRules={"route":route,"maxHp":enemy["maxHealth"],"attacks":enemy["attacks"],"source":"config/travel/field-hunts.json",
                              "provenance":"Project field combat and telegraph rules. A generic attack does not identify an official enemy Action."})

    def build(self):
        self.action()
        self.hud_weapon()
        self.music()
        self.enemy("field-hunt.140")
        self.enemy("field-hunt.140.351")
        for key, binding in self.events.items():
            status="configured in project; independent runtime proof is not assigned to this mapping"
            if key.startswith("action.141.") and "sound" not in key:
                status="separate Godot GPU capture: " + ("actor-c0101 caster rig" if key.endswith("actor-motion") else "level-8 quarry fixture")
            elif key.startswith("action.141.sound."):
                status="native zero gain; no playback expected" if binding["runtime"].startswith("silent") else "separate quarry action mixer observation"
            elif key.startswith("enemy."):
                status="separate Western Thanalan Godot evidence names the resident species; this does not identify the current run target"
            elif key.startswith("music.") and binding["projectPlayback"]:
                status="separate engine mixer and duration/loop verification"
            binding["verification"]={"installedArchive":"byte-verified for the listed asset references",
                                     "canonicalPath":"verified, see individual assets for identity method",
                                     "container":"decoded fields/entries listed; referenced limitations remain",
                                     "engineCompatibility":"see converted outputs and linked evidence",
                                     "projectRuntime":status,"officialClientPlayback":"unverified"}
        comparison=read(f"{AUDIT}/source-verification.json")
        guide=read(f"{PACK}/data/class_ui_bindings.json")
        resolver_check=read(f"{AUDIT}/resolver-check.json")
        assert resolver_check["passed"] and resolver_check["checks"]["wrongNativeEventRejected"]
        audio_check=read(f"{AUDIT}/audio-resolver-check.json")
        assert audio_check["passed"] and audio_check["checks"]["wrongSoundEntryRejected"]
        fire_play=read("evidence/client/fire/play.json")
        assert fire_play["passed"]
        captured_audio=[{"emitter":emitter,**{k:event[k] for k in ("attack_id","release_id","native_path","source_index","source_timeline","native_frame","decoded_sha256") if k in event}}
                        for emitter,events in fire_play["audible"].items() for event in events]
        return {
            "profile":"TC 7.3 — THM creation, Ul'dah, Western Thanalan, Fire",
            "installedBuild":comparison["installedBuild"], "extractionBuild":comparison["extractionBuild"],
            "referencePack":{"manifest":f"{AUDIT}/source-verification.json","sha256":comparison["manifestSha256"],
                             "snapshot":comparison["referenceSnapshot"],
                             "instructions":["CODEX_START_HERE.md","README.md","ASSET_BINDING_GUIDE.md","IMPLEMENTATION_CONTRACT.md"],
                             "THMJobGuide":next(c for c in guide["classes"] if c["class_code"]=="THM")},
            "verifications":{"inventory":"Every listed ZIP entry was read at its indexed local header and checked against member name, length and CRC. sha256 is computed from the decompressed bytes.",
                             "identity":"Canonical path comes from the native tables/container/decoder or exact documented lookup. Additional native SHA comparisons are separate.",
                             "container":"Specific native timelines, tracks, sound indexes, parts, atlas coordinates in layout documents and motion take keys are recorded by event.",
                             "converted":"outputs have independently measured byte counts and SHA-256.",
                             "event":"Each test document describes its own run. Static decoding, separate fixture tests and a continuous playthrough are distinct scopes.",
                             "officialClientComparison":"No synchronized side-by-side capture of this build's official TC client; controls, timing parity, original director and pixel equivalence unverified."},
            "projectRules":["Field HP, damage, telegraphs, rewards and encounters are project rules.",
                            "Native Fire visuals and audio are driven from project cast and damage events. TMB frame clocks and authority tick clocks have different units.",
                            "A source path, conversion or prior isolated playback alone does not prove a particular new run traversed the corresponding state."],
            "mappings":self.events,"installedRows":self.sheets,"assets":self.files,"converted":self.converted,
            "runtimeResolver":{"implementation":"src/Reimagined.Client/NativeAssetResolver.gd",
                               "consumer":"src/Reimagined.Client/NativeTimelineVisual.gd",
                               "diagnostics":f"{AUDIT}/resolver-check.json",
                               "libraries":list(resolver_check["libraries"]),"checksPassed":len(resolver_check["checks"]),
                               "audio":{"implementation":"src/Reimagined.Client/NativeEnemyAudio.gd","report":f"{AUDIT}/audio-resolver-check.json",
                                        "verifiedCues":sum(x["played"] for x in audio_check["banks"].values())},
                               "fireGpu":{"record":self.output("evidence/client/fire/play.json"),"image":self.output("evidence/client/fire/sequence.png"),
                                          "scope":fire_play["fixture"],"capturedAudio":captured_audio,
                                          "damage":fire_play["damage"],"actualDevice":fire_play["device"]}},
        }


if __name__=="__main__":
    mapping=Mapping().build()
    file=ROOT / AUDIT / "project_mapping.json"
    file.parent.mkdir(parents=True,exist_ok=True)
    temporary=file.with_suffix(".tmp")
    temporary.write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temporary.replace(file)
    print(f"{len(mapping['mappings'])} mappings, {len(mapping['assets'])} native files, {len(mapping['converted'])} local artifacts")
