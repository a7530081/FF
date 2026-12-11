"""Resolve the Raincatcher Gully Lv35 Bard lesson from the TC quest parameters."""
import json
from pathlib import Path
from build_job_trials import SCHEMA, TABLES, fields, read_sheet


def lesson():
    quest_id = 66622
    quests = read_sheet(TABLES,"Quest",row_ids={quest_id})
    q = fields(quests,quest_id)
    symbols = {q[i]:q[i+50] for i in range(50,100) if q[i]}
    script = q[1]
    text = read_sheet(TABLES/"quest"/script[-5:-2],script)
    logs = {r["Column0"].split(script.upper()+"_")[-1]:r["Column1"] for r in text.rows.values()}
    assert (q[4],q[9],q[39],q[42]) == (35,66621,symbols["ACTOR0"],symbols["ACTOR0"])
    npcs = read_sheet(TABLES,"ENpcResident",SCHEMA,row_ids={q[39]})
    eobj = symbols["EOBJECT0"]
    objects = read_sheet(TABLES,"EObjName",row_ids={eobj})
    dest_name = objects.rows[eobj]["Column0"]
    # The sheet's TODO references the object as a SeString argument.
    objective = logs["TODO_00"].replace("的等待","的"+dest_name+"等待")
    layouts = read_sheet(TABLES,"Level",SCHEMA)
    (marker_id, marker), = ((i,r) for i,r in layouts.rows.items() if r["Object"]==eobj and r["Type"]==45)
    giver = layouts.rows[q[40]]
    def xyz(row):
        return [row[k] for k in "XYZ"]
    contact = {"id":q[39],"name":npcs.rows[q[39]]["Singular"],"levelRow":q[40],
               "territoryId":giver["Territory"],"position":xyz(giver)}
    step = {"id":"wait-at-raincatcher-gully","label":"在接雨草樹林的"+dest_name+"等待",
            "objectId":eobj,"objectName":dest_name,"territoryId":marker["Territory"],
            "levelRow":marker_id,"position":xyz(marker)}
    route_id,stage_id = f"job-quest.{quest_id}",f"job-trial.{quest_id}"
    action_id = symbols["LOC_WS"]
    actions = read_sheet(TABLES,"Action",row_ids={action_id})
    action = fields(actions,action_id)
    assert (action[10],action[12],action[48]) == (23,q[4],quest_id)
    definition = {"questId":quest_id,"name":q[0],"baseJobId":"BRD","targetJobId":"BRD","kind":"job",
                  "requiredLevel":q[4],"requiredClassQuestId":q[9],"requiredMsqId":0,"sourcePreviousQuestIds":[q[9]],
                  "issuer":contact,"receiver":contact,"objective":objective+"，再向"+contact["name"]+"報告。",
                  "sourceObjectives":[objective,logs["TODO_01"]],"objectiveSteps":[step],"requiredActions":0,
                  "requiredRouteId":route_id,"soulCrystalItemId":0,"rewardActionId":action_id}
    sources = json.loads(Path(__file__).with_name("source-data").joinpath("bard35-spawns.json").read_text("utf-8"))
    levels = [symbols["ENEMY"+str(index)] for index in range(3)]
    instances = {row["instanceId"]:row for row in sources["instances"]}
    assert set(levels) == set(instances)
    bases = read_sheet(TABLES,"BNpcBase",row_ids={layouts.rows[i]["Object"] for i in levels})
    models = read_sheet(TABLES,"ModelChara",row_ids={r["Column3"] for r in bases.rows.values()})
    names = read_sheet(TABLES,"BNpcName",row_ids={r["nameId"] for r in instances.values()})
    territories = read_sheet(TABLES,"TerritoryType",row_ids={marker["Territory"]})
    # Keep the relative spacing between all four exact Level positions in the bounded game field.
    center = [(min(values)+max(values))/2 for values in zip(xyz(marker),*(xyz(layouts.rows[i]) for i in levels))]
    def local(row):
        return {"x":round(center[0]-row["X"],4),"z":round(center[2]-row["Z"],4)}
    enemies, stages, resolved = [], [], []
    for n, level in enumerate(levels):
        pos = layouts.rows[level]
        raw = instances[level]
        assert (pos["Type"],pos["Object"],pos["Territory"])==(9,raw["baseId"],marker["Territory"])
        assert max(abs(lhs-rhs) for lhs,rhs in zip(xyz(pos),raw["position"])) < .002
        base = bases.rows[pos["Object"]]
        model_id = base["Column3"]
        m = models.rows[model_id]
        assert m["Column5"]==3
        model,body = f"m{m['Column3']:04}",f"b{m['Column6']:04}"
        path = f"chara/monster/{model}/obj/body/{body}/model/{model}{body}.mdl"
        native = {"id":f"quest-target.{level}","name":names.rows[raw["nameId"]]["Column0"],"bnpcName":raw["nameId"],
                  "bnpcBase":pos["Object"],"modelChara":model_id,"nativeModelPath":path,
                  "nativeMaterialVariant":m["Column7"],"modelScale":base["Column0"]}
        resolved.append({**native,"symbol":"ENEMY"+str(n),"levelRow":level,"position":xyz(pos),"sourceLevel":raw["level"]})
        enemy = {**native,"position":local(pos),"maxHealth":400+100*n,"isBoss":False,"experienceReward":0,
                 "attacks":[{"id":f"quest-strike.{level}","shape":"circle","telegraphSeconds":2,"radius":2,
                             "damage":75,"recoverySeconds":3}],
                 "sourceReference":f"Quest/{quest_id} ENEMY{n}, Level/{level}, BNpcBase/{pos['Object']}, BNpcName/{raw['nameId']}."}
        enemies.append(enemy)
        stages.append({"id":stage_id+f".{n+1}","name":enemy["name"],"enemies":[enemy]})
    manifest = {"questId":quest_id,"jobId":"BRD","routeId":route_id,"encounterId":stages[0]["id"],
                "territoryId":marker["Territory"],"territoryBg":"bg/"+fields(territories,marker["Territory"])[1],
                "center":center,"levelRow":marker_id,"nativeModelPath":enemies[0]["nativeModelPath"],
                "nativeMaterialVariant":enemies[0]["nativeMaterialVariant"],"modelScale":enemies[0]["modelScale"],
                "sourceParameter":"EOBJECT0","enemies":resolved,"sourcePlacements":sources,
                "halfWidth":7,"preserveSourceCenter":True,"localFacing":-1,"objectRadius":105,"plateMargin":130,
                "nativeAnchors":[xyz(marker),*(e["position"] for e in resolved)]}
    route = {"dungeon":{"id":route_id,"minimumPermanentLevel":q[4],"requiredBossIds":[s["id"] for s in stages],
                        "clearCareerExperience":0},"sceneKey":"job-trial","clearStageOnAllEnemies":True,
             "recommendedLevel":q[4],"bounds":{"halfWidth":7,"halfDepth":7},"actorSpawns":[local(marker)],
             "stages":stages,"balanceNote":"將野外等待與討伐改編為個人任務試煉。三隻原怪依序出現，生命、攻擊時序與傷害採本作設定。"}
    nav=json.loads(Path(__file__).with_name("source-data").joinpath(f"{quest_id}-navigation.json").read_text("utf-8"))
    assert nav["center"]==center and nav["halfWidth"]==route["bounds"]["halfWidth"]
    assert [a["position"] for a in nav["verifiedAnchors"]]==manifest["nativeAnchors"]
    route["bounds"]["walkable"]=nav["walkable"][::-1]
    proof = {"questId":quest_id,"nativeName":q[0],"nativeScript":script,"symbolicParameters":symbols,"contact":contact,
             "waitLocation":step,"trial":manifest,"skill":{"actionId":action_id,"name":action[0],"icon":action[2],
             "level":action[12],"unlockQuest":action[48]},"previousQuest":q[9],
             "guide":"https://www.ffxiv.com.tw/web/intro/guide/battle/bard/",
             "officialQuest":"https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/c765d0b251b/",
             "scope":route["balanceNote"],"tables":{s.name:s.sources for s in (quests,text,npcs,objects,layouts,actions,bases,models,names,territories)}}
    return definition, manifest, route, proof
