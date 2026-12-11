"""Resolve the three starting jobs' native quest battlefields and representative enemies."""
import json
from pathlib import Path
from local_excel import read_sheet

PROJECT = Path(__file__).resolve().parents[2]
TABLES = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCHEMA = PROJECT / "tools/engine_route/town_schemas"
TARGETS = {66609:("BLM",None,"ENEMY0"), 66585:("WAR",66,"INIT_POP_3_ADAMANT_BOSS"),
           66615:("WHM",75,"INIT_POP_1_BOSS_TRANT_01")}
NAMES = {
    66609: {"rows":[2038], "base":305, "level":4308050,
            "source":"https://github.com/SapphireServer/Sapphire/blob/620aed104d06943b229c1dd2d18e60fd5088d76d/data/bnpcs/w1f3/w1f3.json",
            "association":"QST_JobBlm300.bnpcs.4308050.baseInfo records instance 4308050, baseId 305, nameId 2038, level 30 and the same native coordinates.",
            "sourceSha256":"44139f1e0adf10047551956862924f3b02bbe07d115347d41902442157c7710d"},
    66585: {"rows":[1937], "base":1720, "level":4300009,
            "source":"https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Scalekin",
            "dutyRecording":"https://www.youtube.com/watch?v=IUkIn4BqppA&t=816s",
            "association":"Pride and Duty lists name 1937/base 1720 for the level 32 boss and name 1936/base 1719 for the subordinate. Local QuestBattle 66 separately places the boss and adds."},
    66615: {"rows":[11,461], "base":1674, "level":4293124,
            "source":"https://ffxiv.gamerescape.com/wiki/Seer_Folly",
            "placementCrosscheck":"https://github.com/SapphireServer/Sapphire/blob/620aed104d06943b229c1dd2d18e60fd5088d76d/src/scripts/instances/questbattles/SeerFolly.cpp",
            "coverage":"The shared outdoor f1f1 spawn list lacks duty instance 4293124. The SeerFolly script confirms its placement key, but supplies no nameId. Rows 11 and 461 are also identically named in the English, German and Japanese sheets.",
            "association":"The summoned duty enemy is Banemite. Both TC BNpcName rows match. The specific name row for this instance is unconfirmed."},
}


def fields(sheet, row):
    return {c["sourceColumn"]:sheet.rows[row][c["name"]] for c in sheet.columns}


def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n","utf-8")


def main():
    quests = read_sheet(TABLES,"Quest",row_ids=set(TARGETS))
    battles = read_sheet(TABLES,"QuestBattle",row_ids={66,75})
    names = read_sheet(TABLES,"BNpcName",row_ids={row for source in NAMES.values() for row in source["rows"]})
    selected = {}
    for quest,(job,battle,key) in TARGETS.items():
        row = fields(battles,battle) if battle else fields(quests,quest)
        pair = 220 if battle else 50
        selected[quest] = next(row[i+pair] for i in range(4 if battle else 50,224 if battle else 100) if row[i]==key)
    level = read_sheet(TABLES,"Level",SCHEMA,row_ids=set(selected.values()))
    bases = read_sheet(TABLES,"BNpcBase",row_ids={p["Object"] for p in level.rows.values()})
    models = read_sheet(TABLES,"ModelChara",row_ids={r["Column3"] for r in bases.rows.values()})
    territories = read_sheet(TABLES,"TerritoryType",row_ids={p["Territory"] for p in level.rows.values()})
    results = []
    for quest,(job,battle,key) in TARGETS.items():
        placement = level.rows[selected[quest]]
        assert placement["Type"]==9
        base_id = placement["Object"]
        identity = NAMES[quest]
        if (base_id, selected[quest]) != (identity["base"],identity["level"]):
            raise ValueError(f"The verified enemy placement changed for Quest/{quest}")
        display_names = {names.rows[i]["Column0"] for i in identity["rows"]}
        if len(display_names) != 1:
            raise ValueError(f"The candidate name rows disagree for Quest/{quest}")
        resolved = {"bnpcNameId":identity["rows"][0]} if len(identity["rows"]) == 1 else {"bnpcNameCandidates":identity["rows"]}
        base = bases.rows[base_id]
        model_id = base["Column3"]
        model = models.rows[model_id]
        assert model["Column5"]==3
        body = model["Column6"]
        shape = model["Column3"]
        xyz = [placement[axis] for axis in "XYZ"]
        territory = placement["Territory"]
        bg = fields(territories,territory)[1]
        results.append({"questId":quest,"jobId":job,"routeId":f"job-quest.{quest}","encounterId":f"job-trial.{quest}",
                        "territoryId":territory,"territoryBg":"bg/"+bg,"center":xyz,"levelRow":selected[quest],
                        "sourceQuestBattleId":battle,"sourceParameter":key,"bnpcBaseId":base_id,"modelCharaId":model_id,
                        "nativeModelPath":f"chara/monster/m{shape:04}/obj/body/b{body:04}/model/m{shape:04}b{body:04}.mdl",
                        "nativeMaterialVariant":model["Column7"],"modelScale":base["Column0"],
                        "enemyName":display_names.pop(), **resolved, "nameEvidence":identity})
    from build_bard_lesson import lesson
    _,bard_source,bard_route,_ = lesson()
    save(PROJECT/"evidence/jobs/promotion-trials.json",{"trials":[*results,bard_source],
         "scope":"Representative actual quest enemy Level placements. Y is the native layout anchor. Collision ground must be sampled separately.",
         "sources":{s.name:s.sources for s in (quests,battles,level,bases,models,territories,names)}})
    routes = []
    for trial in results:
        quest = trial["questId"]
        enemy_id = "quest-target." + str(trial["levelRow"])
        enemy = {k:trial[k] for k in ("nativeModelPath","nativeMaterialVariant","modelScale")}
        if "bnpcNameId" in trial:
            enemy["bnpcName"] = trial["bnpcNameId"]
        else:
            enemy["bnpcNameCandidates"] = trial["bnpcNameCandidates"]
        enemy.update(id=enemy_id,name=trial["enemyName"],bnpcBase=trial["bnpcBaseId"],modelChara=trial["modelCharaId"],
                     position={"x":0,"z":0},maxHealth=700,isBoss=True,experienceReward=0,
                     attacks=[{"id":"quest-warning."+str(quest),"shape":"circle","telegraphSeconds":2,
                               "radius":2,"damage":100,"recoverySeconds":3}],
                     sourceReference=f"Quest/{quest} {trial['sourceParameter']} -> Level/{trial['levelRow']} -> BNpcBase/{trial['bnpcBaseId']} -> ModelChara/{trial['modelCharaId']}. Combat pattern reconstructed.")
        routes.append({"dungeon":{"id":trial["routeId"],"minimumPermanentLevel":30,"requiredBossIds":[enemy_id],"clearCareerExperience":0},
                       "sceneKey":"job-trial","recommendedLevel":30,"bounds":{"halfWidth":7,"halfDepth":7},
                       "actorSpawns":[{"x":0,"z":2.5}],"stages":[{"id":trial["encounterId"],"name":fields(quests,quest)[0],"enemies":[enemy]}]})
    save(PROJECT/"config/job-trials.json",[*routes,bard_route])


if __name__=="__main__":
    main()
