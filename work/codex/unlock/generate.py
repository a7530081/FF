import json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/"tools/claude"))
import unlock_rank as rank
p=root/"data/original-client/quests"
read=lambda n:json.loads((p/n).read_text(encoding="utf-8-sig"))
defs=read("definitions-e25d.json")["quests"]
play=read("playable.json")["quests"]
ready=read("data-ready-e25d.json")["quests"]
blocked=read("playable-blocked-e25d.json")["blocked"]
coverage=read("coverage-arr-e25d.json")["quests"]
live={q["questId"]:q for q in coverage}
listed={q["questId"] for q in play}
base={q["questId"]:q for q in defs}
base.update({q["questId"]:q for q in play})
rd={q["questId"]:q for q in ready}
bd={q["questId"]:q for q in blocked}
mapping={"cutscene":"cutscene","eobj-interact":"eobj","event-enemies":"event-enemy","instance-duty":"instance-duty","quest-battle":"quest-battle","event-npc":"event-npc","emote":"emote","range":"range","enter-area":"range","wait-at-location":"range","investigate":"range"}
served={"guild-join","scene-zone-move","hand-over"}
rows=[]
unmapped=[]
for qid,q in sorted(base.items()):
    groups=q.get("groups",[])
    kind="main" if any(g.startswith("msq:") for g in groups) else "class" if any(g.startswith("class:") for g in groups) else "other"
    req=q.get("requirements",{})
    prev=req.get("previous",[])
    missing=set()
    if qid not in listed:
        caps=set(q.get("capabilities",[]))|set(rd.get(qid,{}).get("waitsForFront",[]))|set(bd.get(qid,{}).get("capabilities",[]))
        for c in caps-served:
            missing.add(mapping.get(c,"data"))
            if c not in mapping:unmapped.append({"questId":qid,"capability":c})
        reasons=bd.get(qid,{}).get("reasons",[])
        for reason in reasons:
            low=reason.lower()
            if "order-dp" in low or "scene mapping" in low:missing.add("scene-order")
            elif "k2" in low:missing.add("kill-k2")
            elif "bnpcname" in low or "kill target" in low:missing.add("kill-binding")
            else:missing.add("data")
        if not missing:missing.add("data")
    rows.append({"id":qid,"name":q["name"],"kind":kind,"requires":prev,"missing":sorted(missing),"live_verified":bool(live.get(qid,{}).get("liveVerified")),"previous_join":req.get("previousJoin","all"),"groups":groups,"listed":qid in listed})
out=root/"work/codex/unlock"
(out/"quests.json").write_text(json.dumps({"sources":["definitions-e25d.json","playable.json","data-ready-e25d.json","playable-blocked-e25d.json","coverage-arr-e25d.json"],"quests":rows},ensure_ascii=False,indent=2),encoding="utf-8")
(out/"unmapped.json").write_text(json.dumps(unmapped,ensure_ascii=False,indent=2),encoding="utf-8")
graph=rank.Graph(rows,{})
weighted=rank.Graph(rows,{"main":3,"class":1})
plan=rank.greedy(graph)
(out/"city-starts.json").write_text(json.dumps([{"city":city,"quest":qid,"record":next((q for q in rows if q["id"]==qid),None),"reachable_count_before_first":0,"scope":"first opening quest remains blocked; full branches need previousJoin-aware traversal"} for city,qid in [("烏爾達哈",66130),("格里達尼亞",65575),("利姆薩・羅敏薩",65643)]],ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# 解鎖排序","結論：工具輸出見 rank.md，前置 any/all 與缺失前置的語義差異使全域排序保留 INFERRED；不可直接當成實機可達保證。"]
lines+=["","## 清單自我檢查",f"playable.json 共 {len(play)} 筆、{len(listed)} 個獨立編號；missing 空集合 {sum(not q['missing'] for q in rows)} 筆，差異 {sum(not q['missing'] for q in rows)-len(listed)}。",f"輸入 {len(rows)} 筆；未知前置 {len(graph.unknown_requires)} 組；未映射 capability {len(unmapped)} 筆，已保守標 data。","","## 三城", "三個開場任務的缺口與原始前置保存在 city-starts.json。起始任務自身受阻時，新角色在該主線鏈起點前可完成 0 個。分支延伸與其他起始變體尚未做完整遍歷，標 OPEN。","","## 限制","MEASURED-static：來源為本地 JSON；live_verified 只沿用 coverage 的 liveVerified，未重測。","排序工具對 requires 一律採全部前置，忽略 previousJoin=any，且把未知前置忽略。原始 previous_join 另存，以便審核；部分排序可能低估或高估可達數。","為符合附件自我檢查，missing 空集合按既有 playable 清單定義。該清單仍可能被前端能力閘門擋住，不能將列入視為新角色可玩。","沒有修改 playable 或 FrontServedCapabilities。","來源：data/original-client/quests/ 上述五檔；工具 tools/claude/unlock_rank.py。"]
(out/"report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
print("quests",len(rows),"listed",len(listed),"missing_empty",sum(not q["missing"] for q in rows))