"""Build individually sourced city residents from the verified TC ENpc roster."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import zlib

PROJECT = Path(__file__).resolve().parents[2]
WORK = PROJECT / "work"
sys.path.insert(0, str(WORK))
sys.path.insert(0, str(PROJECT / "tools/asset_formats"))
from export_sqpack import entries, extract
from export_native_clip import export
from inspect_native import animation, skeleton, material
import npc_palette
import npc_surfaces

TOWNS = PROJECT / "state/conversion-cache/towns"
CACHE = TOWNS / "npc-assets"
PALETTE = TOWNS / "human-palette/native-lumina.mdl"
XAT = WORK / "asset_formats/XAT/XATHavokInterop.exe"
ENGINE = WORK / "engine_route"
ACTOR = PROJECT / "tools/engine_route/NativeActor"
SLOTS = (("Head", "met", "mv"), ("Body", "top", "tv"), ("Hands", "glv", "gv"),
         ("Legs", "dwn", "dv"), ("Feet", "sho", "sv"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


class Source:
    def __init__(self, sqpack):
        self.sqpack = sqpack
        self.bank = sqpack / "ffxiv"
        self.index = dict(entries(self.bank / "040000.win32.index2"))

    def packed(self, name):
        return self.index.get(zlib.crc32(name.encode("ascii")) ^ 0xffffffff)

    def select(self, paths):
        for path in paths:
            if self.packed(path) is not None:
                return path
        raise ValueError(f"Missing original resource from {paths}")

    def read(self, path):
        value = self.packed(path)
        if value is None:
            raise ValueError(f"Missing resource {path}")
        with (self.bank / f"040000.win32.dat{(value & 14) >> 1}").open("rb") as stream:
            return extract(stream, (value & ~15) * 8)[0]

    @lru_cache()
    def est(self, table):
        raw = self.read(f"chara/xls/charadb/{table}.est")
        count = struct.unpack_from("<I", raw)[0]
        return {struct.unpack_from("<HH", raw, 4 + i * 4): struct.unpack_from("<H", raw, 4 + count * 4 + i * 2)[0]
                for i in range(count)}

    def material(self, equip, slot, variant, accessory=False):
        root, code = ("accessory","a") if accessory else ("equipment","e")
        path = f"chara/{root}/{code}{equip:04}/{code}{equip:04}.imc"
        raw = self.read(path)
        count, mask = struct.unpack_from("<HH", raw)
        if variant > count or not mask & (1 << slot):
            raise ValueError(f"{path} lacks slot {slot} variant {variant}")
        entry = variant * mask.bit_count() + (mask & ((1 << slot) - 1)).bit_count()
        material, _, attributes, _, _ = struct.unpack_from("<BBHBB", raw, 4 + entry * 6)
        return max(1,material), attributes & 1023

    @lru_cache()
    def eqp(self, equip):
        equip = equip or 1
        raw = self.read("chara/xls/equipmentparameter/equipmentparameter.eqp")
        blocks = int.from_bytes(raw[:8], "little")
        block, entry = divmod(equip,160)
        if not (blocks >> block) & 1:
            return 0
        position = ((blocks & ((1 << block) - 1)).bit_count() * 160 + entry) * 8
        return struct.unpack_from("<Q",raw,position)[0]

    @lru_cache()
    def deformers(self):
        raw = self.read("chara/xls/bonedeformer/human.pbd")
        count = struct.unpack_from("<I",raw)[0]
        headers = [struct.unpack_from("<HHIf",raw,4+i*12) for i in range(count)]
        tree = [struct.unpack_from("<hhhh",raw,4+count*12+i*8) for i in range(count)]
        result = {}
        for race, node, offset, _ in headers:
            if not offset: continue
            bones = struct.unpack_from("<I",raw,offset)[0]
            names = struct.unpack_from(f"<{bones}H",raw,offset+4)
            matrix_offset = (offset+4+bones*2+3) & ~3
            matrices = {}
            for i, name_offset in enumerate(names):
                start = offset+name_offset
                name = raw[start:raw.index(b"\0",start)].decode("ascii")
                matrices[name] = struct.unpack_from("<12f",raw,matrix_offset+i*48)
            parent = tree[node][0]
            result[race] = (headers[tree[parent][3]][0] if parent >= 0 else None, matrices)
        return result

    def pbd_chain(self, model, race):
        result = []
        while model != race:
            if race not in self.deformers():   # chain ended at a root race without a deformer table (c0101): nothing further to chain
                break
            parent, matrices = self.deformers()[race]
            output = CACHE / "rigs" / f"c{race:04}" / "pbd.json"
            if not output.exists():
                write_json(output,matrices)
            result.insert(0,str(output))
            race = parent
        return result

    def geometry(self, native, variant, stains=(0,0)):
        suffix = f"-d{stains[0]:03}-{stains[1]:03}" if any(stains) else ""
        out = CACHE / "parts" / (Path(native).stem + f"-v{variant:04}" + suffix)
        modern = TOWNS / "character-bridge-v2/AssetBridge.dll"
        if not modern.exists(): modern=TOWNS/"character-bridge/AssetBridge.dll"
        refresh = False
        if modern.exists() and (out/"model.gltf").exists():
            for surface in json.loads((out/"model.gltf").read_text("utf8"))["materials"]:
                if surface.get("pbrMetallicRoughness",{}).get("baseColorTexture") is not None: continue
                if material(self.read(surface["name"]))["shader"] == "character.shpk":
                    refresh = True
                    break
        if refresh or not (out / "evidence.json").exists():
            bridge = (TOWNS / "stain-bridge-legacy" if any(stains) else ENGINE / "cane-bridge") / "AssetBridge.dll"
            if modern.exists(): bridge=modern
            args = ["--stains",str(stains[0]),str(stains[1])] if any(stains) else []
            subprocess.run([str(ENGINE / "dotnet10/dotnet.exe"), str(bridge), str(self.sqpack), native, str(out),
                            "--material-variant", str(variant), "--neutral-hair", *args], cwd=bridge.parent, check=True,
                           stdout=subprocess.DEVNULL,timeout=115)
        return {"model": str(out / "model.gltf"), "skin": str(out / "skin-data.json"), "native": native}

    # ENpc main-hand model family -> attachoffset (atch) entry key.  Evidence level per family is recorded in WEAPON_EVIDENCE.
    # Families are tied to categories through Item.ModelMain x Item.ItemUICategory (TC sheets); the key itself is not stored in any
    # sheet, so only families confirmed by the project's own player/NPC converters are marked "confirmed".
    WEAPON_KEYS = {401: "2ax", 403: "2ax", 501: "2sp", 801: "2st", 1001: "2st", 5001: "saw", 5201: "hmm",
                   201: "swd", 301: "2ff", 601: "2bw", 701: "stf", 901: "rod", 1708: "2bk",
                   7001: "pic", 7201: "fsh", 5101: "mlt", 5301: "mlt", 5601: "alm", 5401: "let", 5501: "ndl",
                   # phase 2: families that share the ItemUICategory of a confirmed family take its key (inferred, see WEAPON_EVIDENCE)
                   202: "swd", 814: "rod", 603: "2bw", 302: "2ff", 1709: "2bk", 1710: "2bk", 1701: "2bk"}

    WEAPON_EVIDENCE = {k: "confirmed: key used by the project's player/NPC converters (prepare_race_gear, prepare_player_races, prepare_class_playback)"
                       for k in (401, 403, 501, 801, 1001, 5001, 5201, 201, 601, 701, 901, 1708)}
    WEAPON_EVIDENCE.update({301: "inferred: 2ff is the two-handed fist key (bt_2ff_* action timelines); ItemUICategory 1 = fist weapon",
                            7001: "inferred: pickaxe ('pic'); ItemUICategory 28", 7201: "inferred: fishing rod ('fsh'); ItemUICategory 32",
                            5101: "inferred: hammer key with the same offsets as 'hmm'; ItemUICategory 14", 5301: "inferred: as 5101; ItemUICategory 18",
                            5601: "inferred: alchemist key 'alm'; ItemUICategory 24", 5401: "inferred: leatherworker key 'let' (hidden, scale 0); ItemUICategory 20",
                            5501: "inferred: weaver needle key 'ndl' (hidden, scale 0); ItemUICategory 22",
                            202: "inferred: ItemUICategory 2 (sword) like confirmed family 201 -> 'swd'", 814: "inferred: ItemUICategory 9 (one-hand rod) like confirmed 901 -> 'rod'",
                            603: "inferred: ItemUICategory 4 (bow) like confirmed 601 -> '2bw'", 302: "inferred: ItemUICategory 1 (fist) like 301 -> '2ff'",
                            1709: "inferred: ItemUICategory 10 (grimoire) like confirmed 1708 -> '2bk'", 1710: "inferred: as 1709", 1701: "inferred: ItemUICategory 10/98 (grimoire) like 1708 -> '2bk'"})

    def clip(self, race, key):
        """Resolve an ActionTimeline key (e.g. 'emote/s_doze') to the human PAP take for this race; returns (fbx, pap, take)."""
        racecode = f"c{race:04}"
        candidates = [race, 104] if race%100==4 else [race, 1101] if race==1201 else [race]
        candidates += [201 if (race//100)%2==0 else 101, 101]
        pap = self.select([f"chara/human/c{model:04}/animation/a0001/bt_common/{key}.pap" for model in dict.fromkeys(candidates)])
        data = self.read(pap)
        parsed = animation(data)
        take = parsed["animations"][0]
        out = CACHE / "rigs" / racecode
        motion = out / ("clip-" + key.replace("/", "-") + ".fbx")
        if not motion.exists():
            hkt = out / "b0001.hkt"
            if not hkt.exists():
                self.rig(race, "base", 1)
            payload = out / ("clip-" + key.replace("/", "-") + ".hkt")
            start = parsed["havok_offset"]
            payload.write_bytes(data[start:start + parsed["havok_bytes"]])
            export(XAT, payload, hkt, take["havok_index"], motion)
        return motion, pap, take["name"]

    def sheathed(self, race, value):
        weapon, body, variant = ((value >> shift) & 0xffff for shift in (0,16,32))
        kind = self.WEAPON_KEYS[weapon]
        atch = f"chara/xls/attachoffset/c{race:04}.atch"
        raw = self.read(atch)
        count, states = struct.unpack_from("<HH",raw)
        entries = [raw[4+i*4:7+i*4][::-1].decode("ascii") for i in range(count)]
        index = entries.index(kind)
        position = 4 + count*4 + 32 + (index*states+1)*32
        label, scale, *values = struct.unpack_from("<I7f",raw,position)
        bone = raw[label:raw.index(b"\0",label)].decode("ascii")
        if scale == 0:
            raise ValueError(f"entry {kind} is hidden in {atch} (scale 0, bone {bone}): nothing is drawn by design")
        if not bone.startswith("j_buki"):
            raise ValueError(f"Unexpected sheathed attachment in {atch}: {bone}")
        root = f"chara/weapon/w{weapon:04}/obj/body/b{body:04}"
        imc = self.read(f"{root}/b{body:04}.imc")
        variants, mask = struct.unpack_from("<HH",imc)
        if mask != 1 or variant > variants: raise ValueError(f"Missing weapon variant {variant} in {root}")
        material, _, attributes, _, _ = struct.unpack_from("<BBHBB",imc, 4+variant*6)
        native = f"{root}/model/w{weapon:04}b{body:04}.mdl"
        out = CACHE / "weapons" / f"w{weapon:04}b{body:04}-v{variant:04}"
        if not (out / "evidence.json").exists():
            bridge = ENGINE / "cane-bridge/AssetBridge.dll"
            subprocess.run([str(ENGINE / "dotnet10/dotnet.exe"), str(bridge), str(self.sqpack), native, str(out),
                            "--material-variant",str(max(1,material)), "--weapon-attribute-mask",str(attributes & 1023)],
                           cwd=bridge.parent,check=True,stdout=subprocess.DEVNULL)
        return {"model":str(out/"model.gltf"),"native_path":native,"bone":bone,"offset":values[:3],
                "rotation_rad":values[3:],"scale":scale,"native_atch":atch,"entry":kind,"state":1,
                "model_main":str(value),"item_variant":variant,"material_variant":material}

    def rig(self, race, slot, sid):
        tag = {"base":"b", "face":"f", "hair":"h", "met":"m", "top":"t"}[slot] + f"{sid:04}"
        racecode = f"c{race:04}"
        native = f"chara/human/{racecode}/skeleton/{slot}/{tag}/skl_{racecode}{tag}.sklb"
        raw = self.read(native)
        out = CACHE / "rigs" / racecode
        out.mkdir(parents=True, exist_ok=True)
        hkt = out / f"{tag}.hkt"
        if not hkt.exists():
            hkt.write_bytes(raw[skeleton(raw)["havok_offset"]:])
        if slot != "base":
            target = hkt.with_suffix(".fbx")
            if not target.exists():
                subprocess.run([str(XAT), "toFbxSkeleton", str(hkt), "0", str(target)], check=True, capture_output=True)
            return native, target
        candidates = [race,104] if race%100==4 else [race,1101] if race==1201 else [race]
        candidates += [201 if (race//100)%2==0 else 101, 101]   # races without their own idle (e.g. c0301) use the Midlander animation (WP04 fallback)
        pap = self.select([f"chara/human/c{model:04}/animation/a0001/bt_common/resident/idle.pap" for model in candidates])
        data = self.read(pap)
        parsed = animation(data)
        take = next(a for a in parsed["animations"] if a["name"] == "cbnm_id0")
        motion = out / "idle.fbx"
        if not motion.exists():
            payload = out / "idle.hkt"
            start = parsed["havok_offset"]
            payload.write_bytes(data[start:start + parsed["havok_bytes"]])
            export(XAT, payload, hkt, take["havok_index"], motion)
        return native, motion, pap


def race_id(fields):
    race, tribe = fields["Race"], fields["Tribe"]
    family = (1 if tribe == 1 else 3) if race == 1 else {2:5, 3:11, 4:7, 5:9, 6:13, 7:15, 8:17}[race]
    return (family + fields["Gender"]) * 100 + 1


def build(source, city, station, resident, include_weapons=True, actor_directory=None, actor_options=None):
    base, equip = resident["base"], resident["equipment"]
    race = race_id(base)
    if base["BodyType"]==4:
        race=race//100*100+4
        hair=base["HairStyle"]
        if source.packed(f"chara/human/c{race:04}/obj/hair/h{hair:04}/model/c{race:04}h{hair:04}_hir.mdl") is None:
            race=9104+100*base["Gender"]
    colors = npc_palette.customize_colors(PALETTE, *[base[k] for k in ("Race","Gender","Tribe","SkinColor","HairColor","EyeColor")])
    code = f"c{race:04}"
    root_skl, idle, idle_path = source.rig(race, "base", 1)
    config = {"rig_clip":"idle", "animations":{"idle":str(idle)}, "parts":[], "partial_skeletons":[]}
    if resident.get("idleTimeline"):   # a pose the Behavior/ActionTimeline data names for this NPC (sit, doze, lie ...); played under the clip name "idle"
        pose_fbx, pose_pap, pose_take = source.clip(race, resident["idleTimeline"])
        config["animations"]["idle"] = str(pose_fbx)
        idle_path = pose_pap
        config["pose_clip"] = {"timeline": resident["idleTimeline"], "pap": pose_pap, "take": pose_take}
    skeletons = [root_skl]
    def partial(model, kind, item, table):
        number = source.est(table).get((item,model))
        if number:
            for candidate in dict.fromkeys([model] + ([1101] if model == 1201 else []) + [101]):
                try:
                    path, file = source.rig(candidate, kind, number)
                    break
                except ValueError:
                    continue
            else:   # no extra skeleton in the index for this race: recorded, the part is drawn on the base skeleton (WP04)
                config.setdefault("skeleton_gaps", []).append(f"{kind}{number:04} race {model}")
                return
            if path not in skeletons:
                skeletons.append(path)
                config["partial_skeletons"].append(str(file))
    flags = {key:source.eqp(0 if (equip["Model"+key] & 0xffff) == 0xffff else equip["Model"+key] & 0xffff) for key in ("Head","Body","Legs","Hands","Feet")}
    head = flags["Head"]
    for kind, field, tag, suffix in (("face","Face","f","fac"),("hair","HairStyle","h","hir")):
        index = base[field]
        if kind == "face" and base["Race"] == 8:      # phase 2: Viera face files are f0001-f0004 (existence-verified in build_npcs); no +100
            index %= 100
        elif kind == "face" and base["Tribe"] % 2 == 0 and index < 100:
            index += 100
        native = f"chara/human/{code}/obj/{kind}/{tag}{index:04}/model/{code}{tag}{index:04}_{suffix}.mdl"
        part = source.geometry(native, 1)
        part["colors"] = colors
        part["kind"] = kind   # lets the builder map legacy hair palette names e_*/c_* onto j_* bones when the hair has no extra skeleton
        if kind == "face":
            part.update(attribute_prefix="atr_fv_", attribute_mask=base["FacialFeature"])
        if kind == "hair" and not (head >> 43) & 1:
            if (head >> 42) & 1: continue
            if (head >> 41) & 1: part["hide_attributes"] = ["atr_top"]
        config["parts"].append(part)
        partial(race, kind, index, kind + "skeletontemplate")
    model_races = list(dict.fromkeys([race] + ([1101] if race == 1201 else []) +
                                     ([201] if base["Gender"] else []) + [101]))
    if race%100==4:
        model_races=[race]
        parent=race
        while parent in source.deformers():
            parent=source.deformers()[parent][0]
            model_races.append(parent)
    if base["Race"] in [4,6,7] and flags["Body"] & (1 << 13) and flags["Legs"] & (1 << 22):
        tail = base["ExtraFeature1"]
        native = f"chara/human/{code}/obj/tail/t{tail:04}/model/{code}t{tail:04}_til.mdl"
        try:
            part = source.geometry(native,1)
        except subprocess.CalledProcessError:
            # phase 2: Hrothgar tails t0002-t0004 have a model but no material folder (their mdl names mt_c1501t0001_a.mtrl, which exists only
            # under t0001): the NPC is built without the tail and the gap is recorded (not guessed).
            config.setdefault("skeleton_gaps", []).append(f"tail t{tail:04} {code}: material folder missing in the index, drawn without tail")
            part = None
        if part is not None:
            part["colors"] = colors
            config["parts"].append(part)
    for slot, (field, suffix, attribute) in enumerate(SLOTS):
        value = equip["Model" + field]
        if (value & 0xffff) == 0xffff:   # 0xFFFF = slot explicitly empty
            continue
        if value == 0:
            # phase 2: an unset Body/Hands/Legs/Feet slot is the game's default equipment e0000 (the bare body part), not an absent mesh; before
            # this a quest NPC with e.g. no Legs row was drawn without legs (seen: 1005199 in s1t2).  Head stays empty (bare head).
            if suffix == "met":
                continue
            value = 1 << 16
        item, variant = value & 0xffff, (value >> 16) & 0xff
        native = source.select([f"chara/equipment/e{item:04}/model/c{model:04}e{item:04}_{suffix}.mdl"
                                for model in model_races])
        material, mask = source.material(item, slot, variant)
        stains = (equip["Dye"+field],equip["Dye2"+field])
        part = source.geometry(native, material, stains)
        part.update(attribute_prefix="atr_" + attribute + "_", attribute_mask=mask, colors=colors,
                    appearance_model=item, appearance_variant=variant, material_variant=material, stains=stains)
        part["deformers"] = source.pbd_chain(int(Path(native).name[1:5]),race)
        config["parts"].append(part)
        if suffix in ("met","top"):
            model_race = int(Path(native).name[1:5])
            owner = race if source.est("extra_"+suffix).get((item,race)) else model_race
            partial(owner, suffix, item, "extra_" + suffix)
    neck = equip["ModelNeck"]
    if neck and flags["Body"] & (1 << 11) and head & (1 << 45):
        item, variant = neck & 0xffff, (neck >> 16) & 0xff
        native = source.select([f"chara/accessory/a{item:04}/model/c{model:04}a{item:04}_nek.mdl"
                                for model in model_races])
        material, mask = source.material(item,1,variant,True)
        part = source.geometry(native,material)
        part.update(attribute_prefix="atr_nv_",attribute_mask=mask,deformers=source.pbd_chain(int(Path(native).name[1:5]),race))
        config["parts"].append(part)
    npc_surfaces.prepare_parts(config["parts"],base,resident["baseId"],PALETTE,source)
    if include_weapons and equip["ModelMainHand"] and (equip["ModelMainHand"] & 0xffff) != 0xffff:
        try:
            config["attachments"] = [source.sheathed(race,equip["ModelMainHand"])]
        except (KeyError, ValueError) as error:   # weapon family without a sheathed attach entry: drawn without the weapon, recorded below
            config["attachments"] = []
            config["weapon_gap"] = f"{type(error).__name__} {error} main hand {equip['ModelMainHand']}"
    config["appearance_items"] = equip
    config["npc_manifest"] = {"npc_base_id":resident["baseId"], "npc_resident_id":resident["baseId"],
                              "native_model_paths":[p["native"] for p in config["parts"]], "native_skeleton_paths":skeletons,
                              "native_idle_path":idle_path, "race_model":race, "native_colors":colors,
                              "customize":base, "gear_source":resident["equipmentSource"], "weapon_gap":config.get("weapon_gap"), "skeleton_gaps":config.get("skeleton_gaps"),
                              "pose_clip":config.get("pose_clip"), "weapon_family":(equip["ModelMainHand"] & 0xffff) if equip["ModelMainHand"] else None}
    if actor_options:
        config.update(actor_options)
    directory = actor_directory or TOWNS / city / "npcs"
    scene = directory / (station + ".scn")
    staged = directory / f"{station}-{os.getpid()}.scn"
    archive = actor_directory or CACHE / city
    recipe = archive / (station + ".json")
    write_json(recipe, config)
    directory.mkdir(parents=True, exist_ok=True)
    godot = next((ENGINE / "godot").glob("*_console.exe"))
    evidence = archive / (station + "-build.json")
    log = archive / (station + "-godot.log")
    command = [str(godot), "--headless", "--log-file", str(log), "--path", str(ACTOR), "--script",
               "build_actor.gd", "--", str(recipe), str(staged), str(evidence)]
    try:
        subprocess.run(command, check=True, env={**os.environ, "APPDATA":str(WORK / "client-user")})
    except subprocess.CalledProcessError:
        if not config.get("attachments"):
            raise
        # the sheathed attachment (e.g. a bone absent from the skeleton) must not cost the NPC: rebuild without it and record why
        config["weapon_gap"] = "attachment build failed, see " + log.name
        config["npc_manifest"]["weapon_gap"] = config["weapon_gap"]
        config["attachments"] = []
        write_json(recipe, config)
        subprocess.run(command, check=True, env={**os.environ, "APPDATA":str(WORK / "client-user")})
    report = json.loads(evidence.read_text("utf-8"))
    if report["status"] or not staged.exists() or not report["manifest"]["clips"]["idle"]["tracks"]:
        raise ValueError("Failed resident scene validation")
    staged.replace(scene)
    report["output"] = str(scene)
    write_json(evidence, report)
    return {"baseId":resident["baseId"], "name":resident["residentName"], "title":resident["title"], "scene":scene.name,
            "heightScale":(npc_palette.customize_scale(PALETTE, base["Race"], base["Gender"], base["Tribe"], base["Height"]) if base["Height"]<=100 else 1.0) * base["Scale"],
            "heightSlider":base["Height"],
            "race":base["Race"], "gender":base["Gender"], "tribe":base["Tribe"], "sceneBytes":scene.stat().st_size}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqpack", default="D:/Download/FINAL FANTASY XIV TC/game/sqpack", type=Path)
    parser.add_argument("--city", choices=["gridania","limsa","uldah"])
    parser.add_argument("--station", choices=["quest","gear","route"])
    args = parser.parse_args()
    src = Source(args.sqpack)
    cmp_data = src.read("chara/xls/charamake/human.cmp")
    if not PALETTE.exists() or PALETTE.read_bytes() != cmp_data:
        PALETTE.parent.mkdir(parents=True, exist_ok=True)
        temp = PALETTE.with_suffix(f".{os.getpid()}.tmp")
        temp.write_bytes(cmp_data)
        temp.replace(PALETTE)
    cities = json.loads((PROJECT / "evidence/towns/resident-sources.json").read_text("utf-8"))["towns"]
    for city, residents in cities.items():
        if args.city and args.city != city: continue
        roster_path = TOWNS / city / "npcs/roster.json"
        roster = json.loads(roster_path.read_text("utf-8")) if roster_path.exists() else {}
        for station,resident in residents.items():
            if args.station and args.station != station: continue
            print(f"Building {city}/{station} ENpcBase/{resident['baseId']}", flush=True)
            roster[station] = build(src,city,station,resident)
            write_json(roster_path,roster)


if __name__ == "__main__":
    main()
