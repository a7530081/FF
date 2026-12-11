"""Resolve the original duty, field, enemy model and Action rows for six MSQ fights."""
import argparse
import sys
from pathlib import Path
import zlib

from build_campaign import PROJECT, Tables, LAYOUT, digest, entries, extract, value, write, array_rows

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet
sys.path.insert(0, str(PROJECT / "tools/asset_formats"))
from terrain_manifest import parse as terrain

# Ordinary difficulty OID, BNpcName and AID associations from the matching CFC
# encounter module. The local EXD supplies model, name, cast length and ranges.
REVISION = "6e74941cb3ad427f04422e98bb1eb348433d8098"
DUTIES = [
    (68068, 20048, 0x1E20, 6385, "Stormblood/Trial/T02Lakshmi", [(9361,"circle"),(9359,"cone")]),
    (69190, 20066, 0x2949, 8352, "Shadowbringers/Trial/T03Hades", [(16722,"circle"),(16726,"cone")]),
    (70000, 20079, 0x34F3, 10448, "Endwalker/Trial/T03Endsinger", [(26180,"line"),(26156,"circle")]),
    (70495, 20095, 0x41C0, 13029, "Dawntrail/Trial/T03QueenEternal", [(36638,"line"),(36657,"cone")]),
    (70907, 20104, 0x4870, 14093, "Dawntrail/Trial/T05Necron", [(44522,"circle"),(44611,"line")]),
]

# The damage marker can be emitted by an invisible helper. The encounter's
# named boss visual has its own ActionTimeline, bound against the boss's PAP.
BOSS_VISUAL = {16722:16720, 16726:16724, 36657:36604, 44522:44521, 44611:44524}


def checked_asset(index, native):
    number = index.get(zlib.crc32(native.encode("ascii")) ^ 0xffffffff)
    if number is not None and number & 1:
        raise ValueError("Ambiguous native asset: " + native)
    return number


def terrain_source(sqpack, zone, at):
    prefix = zone.split("/level/")[0]
    bank = sqpack / prefix.split("/")[1]
    path = prefix + "/bgplate/terrain.tera"
    layout = prefix + "/level/bg.lgb"
    report = {}
    for file in bank.glob("02*.index2"):
        index = dict(entries(file))
        if checked_asset(index, layout) is not None:
            report["lgbPath"] = layout
        packed = checked_asset(index, path)
        if packed is None:
            continue
        with (bank / (file.stem.split(".")[0] + f".win32.dat{(packed&14)>>1}")).open("rb") as stream:
            binary, _ = extract(stream, (packed & ~15)*8)
        plates = terrain(binary,path)
        near = [r["modelPath"] for r in plates["instances"] if all(
            abs(r["matrix"][12 + axis] - at[axis]) <= plates["plateSize"]/2+25 for axis in (0,2))]
        report.update(terrainPath=path,terrainSha256=digest(binary),plateCount=len(plates["instances"]),
                      nearbyPlates=near)
    if "lgbPath" not in report:
        raise ValueError("Missing native scene " + layout)
    report["floorSource"] = "tera-and-lgb" if report.get("nearbyPlates") else "lgb"
    return report


def generate(install):
    sqpack = install/"game/sqpack"
    db = Tables(install/"素材提取/named_tables/exd")
    quest_ids = {67193} | {row[0] for row in DUTIES}
    quests = db.sheet("Quest",quest_ids)
    instructions = {i:{r["ScriptInstruction"]:r["ScriptArg"] for r in array_rows(b,f,"QuestParams")}
                    for i,b,f in db.bodies("Quest",quest_ids)}
    instances = db.sheet("InstanceContent",{r[1] for r in DUTIES})
    content = db.sheet("ContentFinderCondition",{r["ContentFinderCondition"] for r in instances.values()})
    territories = {r["TerritoryType"] for r in content.values()}
    level_fields = LAYOUT["sheets"]["Level"]["fields"]
    centers = {}
    for i,b,f in db.bodies("Level"):
        t = value(b,f,level_fields["Territory"])
        if t in territories and value(b,f,level_fields["Type"]) == 51:
            if t in centers:
                raise ValueError("Multiple duty centers require an explicit selection")
            centers[t] = i
    qb = next(db.bodies("QuestBattle",{112}))
    slots = LAYOUT["sheets"]["QuestBattle"]["QuestBattleParams"]
    parameters = {value(qb[1],qb[2],slots["fields"]["ScriptInstruction"],i*slots["stride"]):
                  value(qb[1],qb[2],slots["fields"]["ScriptValue"],i*slots["stride"]) for i in range(slots["count"])}
    if 112 not in [v for k,v in instructions[67193].items() if k.startswith("QUESTBATTLE")]:
        raise ValueError("Quest no longer references the verified solo duty")
    levels = db.sheet("Level",set(centers.values())|{parameters["BNPC_ENEMY_LEADER_GOBLIN_01"]})
    solo_level = parameters["BNPC_ENEMY_LEADER_GOBLIN_01"]
    solo = levels[solo_level]
    if solo["Type"] != 9:
        raise ValueError("Goblin leader is not a native battle spawn")
    bn = db.sheet("BNpcBase",{r[2] for r in DUTIES}|{solo["Object"]})
    models = db.sheet("ModelChara",{r["ModelChara"] for r in bn.values()})
    places = db.sheet("TerritoryType",territories|{solo["Territory"]})
    tank_name = 3761
    if (solo_level,solo["Object"],bn[solo["Object"]]["ModelChara"]) != (5886499,4455,1229):
        raise ValueError("The verified King Gobtank placement changed")
    # Most campaign text is trimmed for UI. Keep exact TC sheet text on nameplates,
    # including the trailing ASCII space on BNpcName 14093.
    name_sheet = read_sheet(install/"素材提取/named_tables/exd","BNpcName",source_columns={0},
                            row_ids={r[3] for r in DUTIES}|{tank_name})
    names = {i:row["Column0"] for i,row in name_sheet.rows.items()}
    actions = db.sheet("Action",{i for r in DUTIES for i,_ in r[-1]}|{parameters["ACTION_BOMB_DISPERSAL"]})
    info = [(67193,solo_level,solo["Object"],names[tank_name],[(parameters["ACTION_BOMB_DISPERSAL"],"circle")],
             {"sourceQuestBattleId":112, "sourceParameter":"BNPC_ENEMY_LEADER_GOBLIN_01",
              "positionSource":"Level.Type9 enemy placement", "sourceActionParameter":"ACTION_BOMB_DISPERSAL",
              "bnpcNameId":tank_name,
              "nameSource":"The named boss is King Gobtank G-IV. The quest points to its distinct monster body, unlike the fighter and sniper goblins. Display text is read from TC BNpcName/3761.",
              "encounterReference":"https://www.youtube.com/watch?v=oeGN5nBSL6s",
              "nameIndexReference":"https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Forgekin"})]
    for quest,instance,oid,npc_name,module,abilities in DUTIES:
        native_key = next(k for k,v in instructions[quest].items() if k.startswith("INSTANCEDUNGEON") and v==instance)
        cfc = instances[instance]["ContentFinderCondition"]
        condition = content[cfc]
        if condition["Content"] != instance:
            raise ValueError("Native duty/condition link is not reciprocal")
        info.append((quest,centers[condition["TerritoryType"]],oid,names[npc_name],abilities,
                     {"instanceContentId":instance, "contentFinderConditionId":cfc, "nativeDutyName":condition["Name"],
                      "sourceParameter":native_key, "bnpcNameId":npc_name, "sourceQuestBattleId":None,
                      "positionSource":"Level.Type51 territory center; native floor has to be sampled at this XY.",
                      "encounterReference":f"https://github.com/awgil/ffxiv_bossmod/blob/{REVISION}/BossMod.Modules/{module}.cs",
                      "association":"Normal encounter module GroupID/NameID, OID.Boss and AID; values resolved to TC game sheets. Includes helper-cast actions."}))
    chara = dict(entries(sqpack/"ffxiv/040000.win32.index2"))
    trials, encounters = [], []
    for position,(quest,level,oid,display,patterns,evidence) in enumerate(info):
        origin = levels[level]
        point = [origin[k] for k in ("X","Y","Z")]
        tid = origin["Territory"]
        field = "bg/" + places[tid]["Bg"]
        bnpc = bn[oid]
        model = models[bnpc["ModelChara"]]
        if model["Type"]!=3:
            raise ValueError("Monster model required")
        prefix,body = f"m{model['Model']:04d}",f"b{model['Base']:04d}"
        path = f"chara/monster/{prefix}/obj/body/{body}/model/{prefix}{body}.mdl"
        if checked_asset(chara,path) is None:
            raise ValueError("Original model absent: "+path)
        route,stage,enemy = f"story-battle.{quest}",f"story-trial.{quest}",f"story-target.{quest}"
        trial = {"questId":quest,"jobId":"MSQ","routeId":route,"encounterId":stage,"territoryId":tid,
                 "nativeQuestName":quests[quest]["Name"],"territoryBg":field,"center":point,"levelRow":level,
                 "bnpcBaseId":oid,"modelCharaId":bnpc["ModelChara"],"nativeModelPath":path,
                 "nativeMaterialVariant":model["Variant"],"modelScale":bnpc["Scale"],"enemyName":display,
                 "fieldSource":terrain_source(sqpack,field,point),**evidence}
        if quest == 68068:
            # The Type51 map volume is centered 49 units below the combat platform.
            trial["fieldSource"]["arenaFloor"] = field.split("/level/")[0]+"/bgparts/g3fa_a0_stge1.mdl"
        # Select one source stage layout for these single-phase adaptations. The
        # alternate / cutscene layers occupy the same world coordinates.
        layers = {
            69190:["n4fc_ab00_*"],
            70000:["u5fb_nebula01","sgbg_u5fb_ground02","sgbg_u5fb_ground01_35"],
            70495:["sgbg_x6fb_a0_gmc1a","sgbg_x6fb_a0_stg1?","sgbg_x6fb_u1_emv01"],
            70907:["x6fe_bg_a00","sgbg_x6fe_u3_emv00"],
        }
        if quest in layers:
            trial["fieldSource"]["selectedLayers"] = layers[quest]
        if quest == 70000:
            trial["fieldSource"]["excludeModelPatterns"] = ["*/u5fb_a0_nbl*.mdl"]
        floors = {70495:"x6fb_a1_stg01",70907:"x6fe_a1_stc00"}
        if quest in floors:
            trial["fieldSource"]["arenaFloor"] = field.split("/level/")[0]+"/bgparts/"+floors[quest]+".mdl"
        if quest in (70000,70495,70907):
            trial["presentationScale"] = {70000:.11,70495:.23,70907:.42}[quest]
        trial["actions"] = [{"id":a,"name":actions[a]["Name"],"castType":actions[a]["CastType"],
                             "castSeconds":actions[a]["Cast100ms"]/10,"effectRange":actions[a]["EffectRange"],
                             "xAxisModifier":actions[a]["XAxisModifier"],"adaptedShape":shape,
                             "bossVisualActionId":BOSS_VISUAL.get(a,a)} for a,shape in patterns]
        trials.append(trial)
        rules = []
        for action in trial["actions"]:
            shape = action["adaptedShape"]
            rule = {"id": f"story-action.{action['id']}", "shape":shape,
                    "telegraphSeconds": min(4.0,max(2.0,action["castSeconds"])),
                    "radius": 2.6 if shape=="circle" else 7.0, "damage": 75+position*6, "recoverySeconds":2.5,
                    "targetsPlayerPosition":shape=="circle"}
            if shape=="cone":
                rule["angleDegrees"] = 55
            if shape=="donut":
                rule["innerRadius"] = 2.3
            rules.append(rule)
        mob = {k:trial[k] for k in ("nativeModelPath","nativeMaterialVariant","modelScale")}
        mob.update(id=enemy,name=display,bnpcName=trial["bnpcNameId"],bnpcBase=oid,modelChara=bnpc["ModelChara"],
                   position={"x":0,"z":-1.7},maxHealth=720+120*position,
                   isBoss=True,experienceReward=100,attacks=rules,
                   sourceReference=f"Quest/{quest}; {evidence['sourceParameter']}; BNpcBase/{oid}; ModelChara/{bnpc['ModelChara']}")
        encounters.append({"dungeon":{"id":route,"minimumPermanentLevel":1,"requiredBossIds":[enemy],"clearCareerExperience":100},
                           "sceneKey":"story-trial","recommendedLevel":quests[quest]["ClassJobLevel.0"],
                           "actorSpawns":[{"x":0,"z":3.5},{"x":-2,"z":3},{"x":2,"z":3},{"x":0,"z":5}],
                           "bounds":{"halfWidth":7,"halfDepth":7},
                           "stages":[{"id":stage,"name":trial.get("nativeDutyName",quests[quest]["Name"]),"enemies":[mob]}],
                           "balanceNote":"本作精簡主線戰鬥，原敵人的招式改為小隊戰場警示。範圍、傷害、生命和間隔依本作配置，使用共通 Roguelike 職業構築。",
                           "sourceReference":f"config/story/battles.json#Quest/{quest}"})
    write(PROJECT/"config/story/battles.json",{"trials":trials})
    write(PROJECT/"config/story/battle-routes.json",encounters)
    print("Built",len(trials),"native story encounter routes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install",type=Path,default=Path("D:/Download/FINAL FANTASY XIV TC"))
    generate(parser.parse_args().install)
