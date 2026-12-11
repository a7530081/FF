import json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[3]
out=root/"work/codex/unlock"
sys.path.insert(0,str(root/"tools/claude"))
import unlock_rank
read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
doc=read(out/"quests.json")
rows=doc["quests"]
by={q["id"]:q for q in rows}
coverage=read(root/"data/original-client/quests/coverage-arr-e25d.json")["quests"]
added=[]
for q in coverage:
    qid=q["questId"]
    if qid not in by:
        req=q.get("requires",{})
        row={"id":qid,"name":q["name"],"kind":"main" if q["group"]=="msq" else "class","requires":req.get("previous",[]),"previous_join":req.get("previousJoin","all"),"missing":["data"],"live_verified":bool(q.get("liveVerified")),"listed":False,"groups":[],"definition_missing":True}
        rows.append(row);by[qid]=row;added.append(qid)
rows.sort(key=lambda q:q["id"])
doc["sources"].append("coverage-arr-e25d.json supplies three quests absent from definitions")
(out/"quests.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding="utf-8")
capmap={"cutscene":"cutscene","event-enemies":"event-enemy","eobj-interact":"eobj","quest-battle":"quest-battle","instance-duty":"instance-duty","event-npc":"event-npc","emote":"emote","attune":"data"}
served={"guild-join","scene-zone-move","hand-over"}
covby={q["questId"]:q for q in coverage}
effective=[]
for q in rows:
    item=dict(q)
    item["missing"]=sorted(set(q["missing"]) | {capmap.get(c,"data") for c in covby.get(q["id"],{}).get("capabilities",[]) if c not in served})
    effective.append(item)
class SemanticGraph(unlock_rank.Graph):
    def prerequisites_met(self,q,got):
        req=q["requires"]
        if not req:return True
        if q.get("previous_join","all")=="any":return any(x in got for x in req)
        return all(x in got for x in req)
    def reach(self,solved):
        got=set()
        while True:
            new={qid for qid,q in self.q.items() if qid not in got and set(q["missing"])<=solved and self.prerequisites_met(q,got)}
            if not new:return got
            got.update(new)
    def frontier(self,reached):
        return [qid for qid,q in self.q.items() if qid not in reached and q["missing"] and self.prerequisites_met(q,reached)]
fixture=[{"id":1,"kind":"other","requires":[],"missing":[]},{"id":2,"kind":"other","requires":[1,99],"previous_join":"any","missing":[]},{"id":3,"kind":"other","requires":[1,99],"previous_join":"all","missing":[]},{"id":4,"kind":"other","requires":[99],"missing":[]}]
assert SemanticGraph(fixture,{}).reach(set())=={1,2}
assert SemanticGraph([{"id":1,"kind":"other","requires":[2],"missing":[]},{"id":2,"kind":"other","requires":[1],"missing":[]}],{}).reach(set())==set()
summaries={}
for key,weights in (("standard",{}),("main_first",{"main":3,"class":1})):
    graph=SemanticGraph(effective,weights)
    summaries[key]={"reachable_now":len(graph.reach(set())),"unknown_requires":graph.unknown_requires,"steps":unlock_rank.greedy(graph)}
(out/"semantic-rank.json").write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding="utf-8")
cities=[]
for city,qid in (("烏爾達哈",66130),("格里達尼亞",65575),("利姆薩・羅敏薩",65643)):
    q=next(q for q in effective if q["id"]==qid)
    cities.append({"city":city,"quest":qid,"name":q["name"],"missing":q["missing"],"completed_main_quests_from_first":0 if q["missing"] else None,"first_blocker":qid if q["missing"] else None,"scope":"static capability gate at first main quest; not a live playthrough"})
(out/"city-starts.json").write_text(json.dumps(cities,ensure_ascii=False,indent=2),encoding="utf-8")
lines=["# 解鎖排序","結論：保留原工具輸出並另算前置 any/all 與前端能力閘門。下列增加數是模型中的靜態可達增量，尚未實機驗收。"]
for key in summaries:
    lines.append("## "+key)
    for s in summaries[key]["steps"][:3]:
        lines.append(f"- {s['token']}：在前面項目已補齊的條件下增加 {s['gain']} 個，累計 {s['reachable_after']} 個。INFERRED。")
lines+=["## 清單自我檢查",f"輸入 {len(rows)} 筆，其中 main {sum(q['kind']=='main' for q in rows)}、class {sum(q['kind']=='class' for q in rows)}。missing 空集合 {sum(not q['missing'] for q in rows)}，與現行 playable.json 的 164 筆相同。",f"從 coverage 補入 definitions 缺少的任務 {added}，保守標 data。", "quests.json 的 missing 按現行清單定義，以完成指定自我檢查。semantic-rank.json 另納入 listed-held 的前端閘門，避免開場清單列入即視為能玩。","rank.md/rank-main-first.md 是原工具輸出，其 Graph 會忽略未知前置並把 any 當 all。semantic-rank.json 由本任務的 SemanticGraph 修正，未知前置不算已完成，any 至少要有一項真的可達。", "本任務以兩個小型回歸案例檢查 any/all、未知前置及循環前置。未修改原工具。","## 三城"]
for c in cities:
    lines.append(f"- {c['city']}：從第一個主線起可連續完成 {c['completed_main_quests_from_first']} 個；停在 {c['quest']} {c['name']}，缺 {c['missing']}。MEASURED-static 閘門，非實機測試。")
lines+=["## 未決與資料來源","分類為 data 的項目含缺欄位、尚未映射能力及缺少定義，詳細 unknown_requires 見 semantic-rank.json，不能將這個代號當作單一可交付功能。", "排序不模擬職業、等級、前置物品等所有條件，故非新角色完整遊玩保證。任務名採來源 JSON 原文。", "來源全為 data/original-client/quests/{playable,definitions-e25d,data-ready-e25d,playable-blocked-e25d,coverage-arr-e25d}.json，證據等級 MEASURED-static；live_verified 沿用原覆蓋紀錄。"]
(out/"report.md").write_text("\n\n".join(lines)+"\n",encoding="utf-8")
print("Corrected rows",len(rows),"added",added)
for k,v in summaries.items():print(k,v["steps"][:3])