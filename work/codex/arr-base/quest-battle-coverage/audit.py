"""Audit native inputs and installed per-quest scene maps for all ARR quest/battle pairs."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ARR = HERE.parent
ROOT = HERE.parents[3]
GAME = ROOT.parent / "FINAL FANTASY XIV TC"
EXD = GAME / "素材提取/named_tables/exd"
ROUTES = GAME / "FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/quest_progress_execution.jsonl.gz"
sys.path.insert(0,str(ROOT/"tools/story"))
import _msq_schema as sheets

SCHEMAS = {
    "Quest":ROOT/"state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
    "QuestBattle":ROOT/"state/test-work/story-schemas/QuestBattle.yml",
    "Level":ROOT/"tools/engine_route/town_schemas/Level.yml",
}


def doc(path):
    return json.loads(path.read_bytes())


def native(name, ids, want=None):
    sheets.MISSING_PAGES.clear()
    result = sheets.read(EXD, name, SCHEMAS.get(name), rows=ids, want=want)
    if sheets.MISSING_PAGES:
        raise ValueError(f"{name}: missing local pages {sheets.MISSING_PAGES}")
    return result


def params(row, key, count, value):
    return {row[f"{key}[{i}].ScriptInstruction"]:row[f"{key}[{i}].{value}"]
            for i in range(count) if row[f"{key}[{i}].ScriptInstruction"]}


def route_candidates(ids):
    out=defaultdict(list)
    with gzip.open(ROUTES,"rt",encoding="utf8") as stream:
        for line_no, line in enumerate(stream,1):
            row=json.loads(line)
            if row["quest_id"] not in ids:
                continue
            for step in row["steps"]:
                if step["interaction"] != "SinglePlayerDuty":
                    continue
                for entry in step.get("remaining_consumers") or []:
                    f=entry.get("known_step_fields")
                    if f:
                        out[row["quest_id"],(f.get("SinglePlayerDutyOptions") or {}).get("Index",0)].append({
                            "line":line_no, "seq":step["sequence"], "actor":f.get("DataId"), "territory":f.get("TerritoryId")})
    return out


def scope_order():
    model=doc(ARR/"roadmap.json")
    kinds={r["id"]:r["kind"] for r in model["input_graph"]}
    stations=defaultdict(dict)
    for city, rows in model["route_stations"].items():
        for rank,s in enumerate(rows,1):
            for q in s["quests"]:
                stations[q][city]=rank
    return kinds,stations


def audit(tree):
    qdir=tree/"data/original-client/quest-battles"
    index=doc(qdir/"index.json")["battles"]
    pairs=[(r["questId"],r["questBattleId"]) for r in index]
    if len(set(pairs))!=len(pairs) or len(pairs)!=103:
        raise ValueError("Quest/battle pair scope changed")
    ids={q for q,b in pairs}; battles={b for q,b in pairs}
    quest=native("Quest",ids); qb=native("QuestBattle",battles)
    files={b:doc(qdir/f"{b}.json") for b in battles}
    layout_ids={e["levelRow"] for d in files.values() for e in d["enemies"]["layout"]}
    levels=native("Level",layout_ids,{"Type","Object","Territory","X","Y","Z"})
    name_ids={e["nameCandidate"]["bnpcNameId"] for d in files.values() for e in d["enemies"]["layout"]
              if (e.get("nameCandidate") or {}).get("bnpcNameId")}
    names=native("BNpcName",name_ids,{"Column0"})
    routes=route_candidates(ids)
    kinds,stations=scope_order()
    catalog_dir=tree/"data/original-client/quests"
    defs={r["questId"]:r for r in doc(catalog_dir/"definitions-e25d.json")["quests"]}
    play={r["questId"]:r for r in doc(catalog_dir/"playable.json")["quests"]}
    native_binds=[]
    coverage=[]
    for q,b in pairs:
        quest_row=quest[q]
        defines=params(quest_row,"QuestParams",50,"ScriptArg")
        symbols=[key for key,value in defines.items() if value==b and re.fullmatch(r"QUESTBATTLE\d+",key)]
        if len(symbols)!=1:
            raise ValueError(f"{q}/{b}: ambiguous native Quest script reference {symbols}")
        symbol=symbols[0]
        scene_doc=doc(tree/f"data/story/scenes/{q}.json")
        prompts=[]
        for sc in scene_doc["scenes"]:
            for call in sc["steps"]:
                if call.get("kind")=="yes_no_battle" and call["args"][0].get("define")==symbol:
                    prompts.append({"scene":sc["scene"],"instruction":call["i"],"extra_args":call["args"][1:]})
        scene_map=doc(catalog_dir/f"scenes/{q}.json")
        prompt_scenes={p["scene"] for p in prompts}
        mapped=[]
        for inter in scene_map["interactions"]:
            for sc in inter["scenes"]:
                if sc["scene"] in prompt_scenes:
                    mapped.append({"scene":sc["scene"],"seq":inter["sequence"],"actor":inter["actor"]["id"],
                                   "confidence":inter["confidence"],"active_qb":(sc.get("startsQuestBattle") or {}).get("questBattleId"),
                                   "entry_held":(sc.get("promptEvidence") or {}).get("entryTriggerStatus")=="unverified"})
        result_rows=[]; listeners=defaultdict(list)
        for i in range(64):
            k=f"QuestListenerParams[{i}]."
            actor,seq=quest_row[k+"Listener"],quest_row[k+"ActorSpawnSeq"]
            if actor:
                listeners[(seq,actor)].append(i)
            if actor in (5010000,5020000):
                result_rows.append({"row":i,"listener":actor,"seq":seq})
        leads=[dict(r,tc_listener_slots=list(listeners[(r["seq"],r["actor"])])) for r in routes[(q,int(symbol[11:]))]]
        for m in mapped:
            m["tc_listener_slots"]=list(listeners[(m["seq"],m["actor"])])
        base_doc=files[b]
        qb_row=qb.get(b,{})
        script_params=params(qb_row,"QuestBattleParams",220,"ScriptValue") if qb_row else {}
        enemy_data=[]
        for e in base_doc["enemies"]["layout"]:
            param,lid=e["param"],e["levelRow"]
            l=levels.get(lid,{})
            n=e.get("nameCandidate") or {}
            name=n.get("bnpcNameId") or 0
            enemy_data.append({"param":param,"layout":lid,"base":e["bnpcBaseId"],"reference_name_id":name,
                "display_name":n.get("displayNameTC"),"tc_name_text_matches": bool(name and names.get(name,{}).get("Column0")==n.get("displayNameTC")),
                "tc_qb_param_equals_layout":script_params.get(param)==lid,
                "tc_level_type_base_territory":l.get("Type")==9 and l.get("Object")==e["bnpcBaseId"] and l.get("Territory")==e["territoryTypeId"],
                "tc_position_matches_rounded":all(k in l for k in "XYZ") and max(abs(l[k]-x) for k,x in zip("XYZ",e["position"]))<0.0011})
        cat=defs.get(q,{})
        typed=[{"seq":s["seq"],"explicit_battle":s.get("questBattleId"),"next":cat["steps"][i+1]["seq"] if i+1<len(cat["steps"]) else 255}
                for i,s in enumerate(cat.get("steps",[])) if s["type"]=="quest-battle"]
        later=[r for r in result_rows if r["listener"]==5020000]
        todo_seqs=[quest_row[f"TodoParams[{i}].ToDoCompleteSeq"] for i in range(24)]
        single_def=len([k for k,v in defines.items() if re.fullmatch(r"QUESTBATTLE\d+",k) and v])==1
        exact=single_def and qb_row.get("Quest")==q and len(later)==1 and len(typed)==1 and typed[0]["seq"]==later[0]["seq"] and later[0]["seq"] in todo_seqs
        if exact:
            native_binds.append({"questId":q,"questBattleId":b,"seq":later[0]["seq"],"listenerRow":later[0]["row"],"todoIndex":todo_seqs.index(later[0]["seq"])})
        proposal=base_doc.get("adaptedProposal") or {}
        native_ids={v for k,v in defines.items() if re.fullmatch(r"TERRITORYTYPE\d+",k)}
        archive=base_doc["entry"]
        coverage.append({"quest":q,"battle":b,"name":quest_row["Name"],"scope":kinds[q],"main_stations":stations[q],
            "native_instruction":symbol,"native_battle_row_exists":bool(qb_row),"native_battle_quest":qb_row.get("Quest"),
            "file_owner":base_doc["quest"]["id"],"shared_with":sorted(x for x,y in pairs if y==b and x!=q),
            "native_quest_territory_arguments":sorted(native_ids),"file_territories":base_doc["territory"]["territoryTypeIds"],
            "native_prompt_calls":prompts,"mapped_actor_candidates":mapped,"unused_prompt_scenes":sorted(prompt_scenes & {s['scene'] for s in scene_map["unusedScenes"]}),
            "file_entry":{"seq":archive.get("questSequence"),"actor":(archive.get("actor") or {}).get("id"),"scene":archive.get("promptScene"),"confidence":archive.get("confidence")},
            "route_candidates_reference":leads,"route_and_mapped_agree":any((l["seq"],l["actor"])==(m["seq"],m["actor"]) for l in leads for m in mapped),
            "entry_dispatch_proven_live":False,"enemies":enemy_data,"wave_members":[w["members"] for w in proposal.get("waves",[])],
            "ally_layout_count":len(base_doc["allies"]["layout"]),"start_position":(proposal.get("start") or {}).get("position"),
            "sheet_time_limit":qb_row.get("TimeLimit"),"time_limit_unit":"minutes (project inference)",
            "win_rule":base_doc["winLose"]["win"]["adapted"],"lose_rule":base_doc["winLose"]["lose"]["adapted"],"win_lose_source":base_doc["winLose"]["win"]["source"],
            "content_listeners":result_rows,"current_rule_steps":typed,"native_result_match":exact,"listed":q in play,
            "return_target":"runtime caller returnTo; actual original-client destination/ground unmeasured"})
    coverage.sort(key=lambda r:(0 if r["scope"]=="main" else 1 if r["scope"]=="class" else 2,
                                min(r["main_stations"].values(),default=10000),r["quest"],r["battle"]))
    return coverage, sorted(native_binds,key=lambda r:r["questId"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    tree=args.root.resolve(strict=True)
    out=args.out.resolve()
    if not out.is_relative_to(HERE) or not tree.is_relative_to(ARR):
        parser.error("Requires an ARR verification checkout and B2 output")
    coverage,native_binds=audit(tree)
    out.mkdir(parents=True,exist_ok=True)
    for filename,obj in [("native-matrix.json",coverage),("native-result-bindings.json",native_binds)]:
        (out/filename).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(len(coverage),Counter(r["scope"] for r in coverage),len(native_binds))
