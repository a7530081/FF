"""Build TC job unlock records, playable guild courses and promotion objectives."""
from build_job_trials import PROJECT, TABLES, SCHEMA, fields, save
from local_excel import read_sheet
from collections import defaultdict

CHAINS = {
    "THM": ("BLM", [65881,65883,65884,65886,65887,65888,65889,66609]),
    "CNJ": ("WHM", [65558,65584,65627,65628,65629,65976,65977,66615]),
    "MRD": ("WAR", [65847,65849,65850,65852,65853,65854,65855,66585]),
    "ARC": ("BRD", [65557,65582,65603,65604,65606,65607,65612,66621]),
    "GLA": ("PLD", [65789,65792,65797,65798,65799,65800,65801,66591]),
}
PROMOTIONS = {"BLM":"在東薩納蘭跨天橋調查虛無裂痕並討伐妖異，返回後向菈菈伊報告。",
              "WHM":"前往常影區，協助拉雅・奧・神納擊退魔物後，向恬靜路營地的她報告。",
              "WAR":"前往太陽海岸，協助索爾克維布平息恐龜騷動，再向居里斯・高吉報告。",
              "BRD":"在石場水車拜訪讓泰爾與普庫諾・珀奇，找回護身符並交給讓泰爾。",
              # No native quest battle is reconstructed for 66591 yet: the promotion adapts field practice (requiredActions) and keeps
              # the original issuer 露露茨, receiver 杰林斯 and soul crystal.
              "PLD":"本作騎士資格課業：以劍術士身分完成 3 次有效攻擊，再向烏爾達哈的杰林斯報告。"}
ROUTELESS = {"BRD", "PLD"}
# Quest-gated abilities (docs/job-official-guide.md section 4): every class/job quest that gates an implemented ability of
# the 10 implemented jobs, from data/jobs/reference/acquisition-audit.json (TC Action.UnlockLink; sheet wins over the page).
IMPLEMENTED = {"GLA","PLD","MRD","WAR","ARC","BRD","CNJ","WHM","THM","BLM"}


def gate_quests():
    import json
    audit = json.loads((PROJECT/"data/jobs/reference/acquisition-audit.json").read_text(encoding="utf-8"))
    gates = {}
    for abbr, entity in audit["entities"].items():
        for row in entity["rows"]:
            if not row.get("gated") or row["section"] != "action" or not row.get("boundQuest"): continue
            for ability in row["ourData"]["abilities"]:
                if set(ability["jobIds"]) & IMPLEMENTED:
                    gates.setdefault(row["boundQuest"]["id"], []).append(ability["abilityId"])
    return gates


def is_job_script(script): return script.startswith(("Cls","Job"))


def battle_params(row):
    """Symbolic script parameters naming a quest battle or instance (the original has a fight we do not rebuild yet)."""
    return sorted(str(row[i]) for i in range(50,100) if isinstance(row[i],str) and row[i].startswith(("QUESTBATTLE","INSTANCEDUNGEON")))
GUILD_ENROLLMENT={"THM":[65719,65880,65882],"CNJ":[65718,65669,65747],"MRD":[65715,65846,65848],
                  "ARC":[65717,65667,65755],"GLA":[65713,65821,65822]}


def main():
    classes = read_sheet(TABLES,"ClassJob")
    jobs = {id:fields(classes,id) for id in classes.rows}
    ids = {r[42] for r in jobs.values() if r[42]} | {i for _,chain in CHAINS.values() for i in chain}
    ids.update(id for chain in GUILD_ENROLLMENT.values() for id in chain)
    quests = read_sheet(TABLES,"Quest",row_ids=ids)
    rows = {id:fields(quests,id) for id in quests.rows}
    pending = {r[c] for r in rows.values() for c in (9,11,12) if r[c]} - set(rows)
    while pending:
        extra = read_sheet(TABLES,"Quest",row_ids=pending)
        additions = {i:fields(extra,i) for i in extra.rows}
        rows.update(additions)
        pending = {r[c] for r in additions.values() for c in (9,11,12)
                   if r[c] and r[1].startswith(("Cls","Job"))} - set(rows)
    gates = gate_quests()
    pending = set(gates) - set(rows)
    while pending:
        extra = read_sheet(TABLES,"Quest",row_ids=pending)
        additions = {i:fields(extra,i) for i in extra.rows}
        rows.update(additions)
        pending = {r[c] for r in additions.values() for c in (9,11,12) if r[c]} - set(rows)
    bard_params={rows[66621][i]:rows[66621][i+50] for i in range(50,100) if rows[66621][i]}
    npc_ids = {r[c] for r in rows.values() for c in (39,42) if r[c]} | {bard_params["ACTOR2"]}
    npcs = read_sheet(TABLES,"ENpcResident",SCHEMA,row_ids=npc_ids)
    layouts = read_sheet(TABLES,"Level",SCHEMA)
    by_npc = defaultdict(list)
    for key,loc in layouts.rows.items():
        if loc["Type"]==8 and loc["Object"] in npc_ids:
            by_npc[loc["Object"]].append((key,loc))
    def npc(id,location=0):
        result = layouts.rows.get(location)
        if result is None:
            location,result = by_npc[id][0] if by_npc[id] else (0,{})
        return {"id":id,"name":npcs.rows.get(id,{}).get("Singular",""),"territoryId":result.get("Territory",0),
                "levelRow":location,"position":[result.get(a,0) for a in "XYZ"]}
    index = []
    for id,j in jobs.items():
        if not j[42] or j[42] not in rows: continue
        q = rows[j[42]]
        index.append({"classJobId":id,"jobId":j[1],"jobName":j[0],"classJobParent":j[29],"startingLevel":j[45],
                      "questId":j[42],"name":q[0],"requiredLevel":q[4],"sourcePreviousQuestIds":[q[c] for c in (9,11,12) if q[c]],
                      "issuer":npc(q[39],q[40]),"receiver":npc(q[42]),"soulCrystalItemId":j[41],
                      "playable":j[1] in PROMOTIONS})
    active = []
    script_sources = []
    for base,(advanced,ordered) in CHAINS.items():
        job = next(j for j in index if j["jobId"]==advanced)
        for seq,id in enumerate(ordered):
            q = rows[id]
            script = q[1]
            text = read_sheet(TABLES/"quest"/script[-5:-2],script)
            script_sources.extend(text.sources)
            original = [r["Column1"] for r in text.rows.values() if "_TODO_" in r["Column0"] and r["Column1"]]
            promotion = id==job["questId"]
            count = 0 if promotion or q[4]==1 else 2 if q[4]<=10 else 3
            objective = PROMOTIONS[advanced] if promotion else ("向行會導師報到，確認入門課業。" if count==0 else
                f"本作行會課業：以{jobs[next(i for i,j in jobs.items() if j[1]==base)][0]}身分完成 {count} 次有效攻擊或治療。")
            active.append({"questId":id,"name":q[0],"baseJobId":base,"targetJobId":advanced,"kind":"promotion" if promotion else "class",
                "requiredLevel":q[4],"requiredClassQuestId":ordered[seq-1] if seq else 0,"requiredMsqId":66049 if promotion else 0,
                "sourcePreviousQuestIds":[q[c] for c in (9,11,12) if q[c]],"issuer":npc(q[39],q[40]),"receiver":npc(q[42]),
                "objective":objective,"sourceObjectives":original,"requiredActions":3 if promotion and advanced=="PLD" else count,
                "requiredRouteId":f"job-quest.{id}" if promotion and advanced not in ROUTELESS else None,"soulCrystalItemId":job["soulCrystalItemId"] if promotion else 0})
            if id==66621:
                item_id=bard_params["ITEM0"]
                item=read_sheet(TABLES,"EventItem",row_ids={item_id})
                cargo_id=bard_params["EOBJECT0"]
                goods=read_sheet(TABLES,"EObjName",row_ids={cargo_id})
                cargo=goods.rows[cargo_id]["Column0"]
                charm=item.rows[item_id]["Column0"]
                moogle=bard_params["ACTOR2"]
                steps=[]
                for key,symbol,label,needs_item,grants_item in [
                    ("meet-jehantel","ACTOR1",original[0],0,0),
                    ("meet-pukno-poki","ACTOR2",original[1],0,0),
                    ("search-cargo","EOBJECT0",f"調查枯葉堆的{cargo}，取回{charm}",0,item_id),
                    ("show-charm","ACTOR2",f"讓{npcs.rows[moogle]['Singular']}查看{charm}",item_id,0)]:
                    obj=bard_params[symbol]
                    matches=[(idx,row) for idx,row in layouts.rows.items() if row["Object"]==obj and row["Territory"]==153]
                    assert len(matches)==1
                    idx,loc=matches[0]
                    steps.append({"id":key,"label":label,"objectId":obj,"objectName":cargo if obj==cargo_id else npcs.rows[obj]["Singular"],
                        "territoryId":loc["Territory"],"levelRow":idx,"position":[loc[axis] for axis in "XYZ"],
                        "grantsEventItemId":grants_item,"requiresEventItemId":needs_item})
                active[-1].update(objectiveSteps=steps,turnInEventItemId=item_id,eventItemName=charm,
                    sourceObjectives=[s["label"] for s in steps]+[f"將{charm}交給讓泰爾"])
                native_sources=(text,item,goods,npcs,classes,quests,layouts)
                save(PROJECT/"evidence/jobs/bard-promotion-source.json",{
                    "quest":id,"script":script,"symbolicParameters":bard_params,"steps":steps,"eventItem":{"id":item_id,"name":charm},
                    "issuer":active[-1]["issuer"],"receiver":active[-1]["receiver"],"originalJournal":[
                        row["Column1"] for row in text.rows.values() if "_SEQ_" in row["Column0"] and row["Column1"]!="空"],
                    "classJob":23,"previousQuests":active[-1]["sourcePreviousQuestIds"],"soulCrystalItem":job["soulCrystalItemId"],
                    "reference":"https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e8c7133b92a/",
                    "sources":{s.name:s.sources for s in native_sources}})
    by_id = {q["questId"]:q for q in active}
    def append(id,base,target,kind,previous,msq,any_class):
        if id in by_id:
            targets=by_id[id].setdefault("qualifiedTargetJobIds",[by_id[id]["targetJobId"]])
            if target not in targets: targets.append(target)
            return
        q=rows[id]
        script=q[1]
        text=read_sheet(TABLES/"quest"/script[-5:-2],script)
        script_sources.extend(text.sources)
        original=[r["Column1"] for r in text.rows.values() if "_TODO_" in r["Column0"] and r["Column1"]]
        required=0 if q[4]==1 or kind=="recruitment" else 3
        result={"questId":id,"name":q[0],"baseJobId":base,"targetJobId":target,"kind":kind,"requiredLevel":q[4],
            "requiredClassQuestId":previous,"requiredMsqId":msq,"sourcePreviousQuestIds":[q[c] for c in (9,11,12) if q[c]],
            "issuer":npc(q[39],q[40]),"receiver":npc(q[42]),"requiredActions":required,"sourceObjectives":original,
            "objective":("向任務指定的人物報到。" if not required else f"本作資格課業：參與戰鬥並完成 {required} 次有效攻擊或治療，再向指定人物報告。"),
            "qualificationOnly":True,"anyCombatClass":any_class,"requiredRouteId":None,
            "soulCrystalItemId":next(j["soulCrystalItemId"] for j in index if j["jobId"]==target) if kind=="promotion" else 0}
        active.append(result)
        by_id[id]=result
    for base,chain in GUILD_ENROLLMENT.items():
        advanced,starting=CHAINS[base]
        by_id[starting[1]]["alternativeRequiredClassQuestId"]=chain[-1]
        for i,id in enumerate(chain):
            append(id,base,advanced,"enrollment",chain[i-1] if i else 0,0,True)
            by_id[id].update(qualificationOnly=False,requiresArmoury=True,enrollsJobId=base if i==1 else None)
    for row in index:
        target=row["jobId"]
        if target in PROMOTIONS: continue
        direct=row["classJobId"]==row["classJobParent"]
        base="" if direct else jobs[row["classJobParent"]][1]
        predecessors=row["sourcePreviousQuestIds"]
        if base in CHAINS and target==CHAINS[base][0]:
            append(row["questId"],base,target,"promotion",CHAINS[base][1][-1],66049,False)
            continue
        visited=[]
        def walk(id):
            if id in visited: return
            q=rows[id]
            prior=[q[c] for c in (9,11,12) if q[c] in rows and rows[q[c]][1].startswith(("Cls","Job"))]
            # The non-starting branch includes the guild receptionist and enrollment.
            # TC lists the alternate starting branch first for GLA, but last for PGL.
            if q[8]==2 and len(prior)>1:
                prior=[max(prior,key=lambda i: sum(bool(rows[i][c]) for c in (9,11,12)))]
            for previous in prior: walk(previous)
            visited.append(id)
        for id in predecessors:
            if rows[id][1].startswith(("Cls","Job")): walk(id)
        for i,id in enumerate(visited):
            previous=[rows[id][c] for c in (9,11,12) if rows[id][c] and not rows[rows[id][c]][1].startswith(("Cls","Job"))]
            append(id,base,target,"recruitment" if direct else "class",visited[i-1] if i else 0,previous[0] if previous else 0,direct)
            if not direct: by_id[id]["requiresArmoury"]=True
        msq=next((i for i in predecessors if i not in visited),0)
        append(row["questId"],base,target,"promotion",visited[-1] if visited else 0,msq,direct)
    from build_bard_lesson import lesson
    bard_lesson,_,_,proof=lesson()
    active.append(bard_lesson)
    by_id[bard_lesson["questId"]]=bard_lesson
    # Gate quests and the class/job quests leading to them that are not in the chain yet (kind "job"/"class", base and
    # target = the script's job). Adapted for the no-chore rules: offered when the level is reached, one interaction at the
    # original issuer; a quest whose original has a quest battle or instance keeps the adapted practice form (3 actions).
    # A main scenario prerequisite of the original is recorded but waived (those MSQ quests are not playable yet).
    gate_records = []
    for gate in sorted(gates):
        chain, cursor = [], gate
        while cursor and cursor not in by_id and cursor in rows and is_job_script(rows[cursor][1]):
            chain.insert(0, cursor)
            cursor = next((rows[cursor][c] for c in (9,11,12) if rows[cursor][c] in rows and is_job_script(rows[rows[cursor][c]][1])), 0)
        previous = cursor if cursor in by_id else 0
        for id in chain:
            q = rows[id]
            job = q[1][3:6].upper()
            battles = battle_params(q)
            msq = [q[c] for c in (9,11,12) if q[c] and q[c] in rows and not is_job_script(rows[q[c]][1])] +                   [q[c] for c in (9,11,12) if q[c] and q[c] not in rows]
            text = read_sheet(TABLES/"quest"/q[1][-5:-2],q[1])
            script_sources.extend(text.sources)
            original = [r["Column1"] for r in text.rows.values() if "_TODO_" in r["Column0"] and r["Column1"]]
            required = 3 if battles else 0
            record = {"questId":id,"name":q[0],"baseJobId":job,"targetJobId":job,"kind":"class" if q[1].startswith("Cls") else "job",
                "requiredLevel":q[4],"requiredClassQuestId":previous,"requiredMsqId":0,
                "sourcePreviousQuestIds":[q[c] for c in (9,11,12) if q[c]],"issuer":npc(q[39],q[40]),"receiver":npc(q[42]),
                "objective":(f"本作改編：原作的任務戰鬥尚未重建，以{job}身分完成 {required} 次有效攻擊或治療，再向指定人物報告。" if required
                             else "向任務指定的人物報到（接受與回報一次完成）。"),
                "sourceObjectives":original,"requiredActions":required,"requiredRouteId":None,"soulCrystalItemId":0,
                "gatesAbilityIds":sorted(gates.get(id,[])),"adaptation":{"questBattleParams":battles,"waivedMsqPrerequisiteIds":msq,
                    "rule":"offered at the sheet level; one interaction at the original issuer; adapted practice where a quest battle exists"}}
            active.append(record); by_id[id]=record; gate_records.append(id)
            previous = id
    for id, abilities in gates.items():
        if id in by_id: by_id[id]["gatesAbilityIds"] = sorted(set(by_id[id].get("gatesAbilityIds",[])) | set(abilities))
    save(PROJECT/"evidence/jobs/bard-35-source.json",proof)
    save(PROJECT/"data/jobs/job-quests.json",{"schemaVersion":1,"jobQuests":active,"jobQuestIndex":index})
    save(PROJECT/"evidence/jobs/job-quest-sources.json",{"physicalColumns":{"ClassJob":{"job":1,"crystal":41,"unlockQuest":42,"parent":29,"startingLevel":45},
         "Quest":{"script":1,"level":4,"previous":[9,11,12],"issuer":39,"issuerLocation":40,"receiver":42}},
         "references":["https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/eec832efc26/",
             "https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e3eba90aefc/",
             "https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/75e8ccec1f4/",
             "https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e8c7133b92a/"],
         "tables":{s.name:s.sources for s in (classes,quests,npcs,layouts)},"scripts":script_sources,
         "scope":"All 22 combat unlocks use original issuer, receiver, level and soul crystal. Three playable promotions include a shortened solo encounter; the Paladin promotion adapts field practice (no native quest battle reconstructed yet). Bard follows the source's ordered NPC, cargo and charm objectives. Other qualifications adapt field practice."})


if __name__=="__main__":
    main()
