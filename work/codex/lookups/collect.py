import json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root/"tools/story"),str(root/"tools/job_audit")]
import _msq_schema as S
import local_excel as L
out=root/"work/codex/lookups"
exd=pathlib.Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
schemas=root/"state/test-work/story-schemas"
qsch=schemas/"04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
def dump(n,data):
    (out/n).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
qrows=S.read(exd,"Quest",qsch,want={"Name","ActionReward"})
actions=L.read_sheet(exd,"Action",root/"tools/job_audit/schemas")
gates=read(root/"evidence/jobs/quest-lock-interim.json")["quests"]
unlocks=[]
for q in gates:
    raw=qrows.get(q["questId"],{})
    aid=raw.get("ActionReward",0)
    action=actions.rows.get(aid,{})
    unlocks.append({"questId":q["questId"],"name":raw.get("Name",q["questName"]),"actionReward":aid,"action":{k:action.get(k) for k in ("Name","ClassJobLevel","UnlockLink")},"source":"Quest.ActionReward + Action schema; original 57 interim gates"})
nonzero=[u["action"]["UnlockLink"] for u in unlocks if u["actionReward"] and isinstance(u["action"].get("UnlockLink"),int)]
dump("01-unlocks.json",{"evidence":"MEASURED-static","gate_count":len(gates),"quests":unlocks,"reward_unlock_zero":[u["questId"] for u in unlocks if u["actionReward"] and u["action"].get("UnlockLink")==0],"nonzero_range":[min(nonzero),max(nonzero)] if nonzero else None,"mapping_validation":"OPEN: a range alone does not prove the linked index namespace."})
pg=S.read(exd,"ParamGrow")
cj=L.read_sheet(exd,"ClassJob")
tribe=L.read_sheet(exd,"Tribe")
def at(sheet,row,offset):
    col=next(c["name"] for c in sheet.columns if c["offset"]==offset)
    return sheet.rows[row][col]
jobs=[{"id":rid,"name":cj.rows[rid].get("Column0"),"abbreviation":at(cj,rid,4),"hp":at(cj,rid,56),"vit":at(cj,rid,62)} for rid in (1,6,7,19,24,25)]
tribes=[{"id":rid,"vit":at(tribe,rid,11)} for rid in tribe.rows if rid]
dump("02-health.json",{"evidence":"MEASURED-static","ParamGrow":{"1":pg[1],"50":pg[50]},"ClassJob":jobs,"Tribe":tribes,"existing_rule":read(root/"data/original-client/level-health.json").get("formula"),"OPEN":"ParamGrow base-HP and the two requested formula input meanings are not verified. Existing rule explicitly uses inferred low-level constants. No verified derivation of official 159."})
opening=[]
for qid in (65621,65659,65660,65644,65645,66104,66105):
    p=root/f"data/story/quests/quests/{qid}.json"
    q=read(p) if p.exists() else {}
    params={v["instruction"]:v.get("value") for v in q.get("questParams",[])}
    opening.append({"id":qid,"name":q.get("name"),"TERRITORYTYPE0":params.get("TERRITORYTYPE0"),"POPRANGE0":params.get("POPRANGE0"),"issuer_territory":q.get("issuer",{}).get("placement",{}).get("territoryId"),"source":p.relative_to(root).as_posix()})
dump("03-opening.json",{"evidence":"MEASURED-static","quests":opening,"OPEN":"null means the exact instruction is absent in the parsed quest definition; no substitution was guessed."})
cfc=S.read(exd,"ContentFinderCondition",schemas/"ContentFinderCondition.yml")
qb=S.read(exd,"QuestBattle",schemas/"QuestBattle.yml")
arrays={r[0]:r[1:] for r in read(pathlib.Path("D:/Download/nj4h96/tables/ArrayEventHandler.json"))["rows"]}
links=[]
for cid,c in cfc.items():
    if c.get("ContentLinkType")!=5:continue
    bid=c.get("Content")
    battle=qb.get(bid,{})
    ref=battle.get("Quest",0)
    values=arrays.get(ref)
    nonzero_values=[v for v in values if isinstance(v,int) and v] if values is not None else []
    resolved=(nonzero_values[-1] if nonzero_values else None) if values is not None else ref
    links.append({"cfc":cid,"name":c.get("Name"),"questBattle":bid,"questField":ref,"arrayValues":values,"lastNonzero":resolved,"validQuest":resolved in qrows,"questName":qrows.get(resolved,{}).get("Name")})
dump("04-quest-battle.json",{"evidence":"MEASURED-static","rows":links,"total":len(links),"resolved":sum(x["validQuest"] for x in links),"unresolved":[x for x in links if not x["validQuest"]],"OPEN":"Exact membership of the historical seven missing rows needs reconciliation with the prior record; array last-nonzero mapping is a structural candidate."})
eventaction=S.read(exd,"EventAction")
definitions=read(root/"data/original-client/quests/definitions-e25d.json")["quests"]
ids=set()
def scan(v):
    if isinstance(v,dict):
        for k,x in v.items():
            if "eventaction" in k.lower() and isinstance(x,int) and not isinstance(x,bool):ids.add(x)
            scan(x)
    elif isinstance(v,list):
        for x in v:scan(x)
scan(definitions)
dump("05-event-actions.json",{"evidence":"MEASURED-static","ids_named_eventAction":sorted(ids),"rows":{str(i):eventaction.get(i) for i in ids},"raw_table_rows":eventaction,"OPEN":"Existing EventAction reader has anonymous physical columns. Time naming/units and IDs encoded in script instructions rather than named fields remain unresolved."})
try:
    eobj=S.read(exd,"EObj",root/"tools/territory/transport/schemas_src/EObj.yml")
    eobj_error=None
except (ValueError,StopIteration) as error:
    eobj={}
    eobj_error=type(error).__name__+": "+str(error)
index=read(root/"data/territories/served-index.json")["territories"]
objects=[]
for bg,entry in index.items():
    tid=entry.get("territoryId")
    if tid is None or tid>=200 or entry.get("served") not in ("field","town"):continue
    p=root/f"state/conversion-cache/territories/{bg}/scene/markers.json"
    if not p.exists():continue
    markers=read(p).get("markers",{}).get("eventObjects",[])
    count=0;unknown=[]
    for m in markers:
        base=m.get("nativeData",{}).get("ParentData",{}).get("BaseId")
        row=eobj.get(base,{})
        if row.get("PopType")==1:count+=1
        if "PopType" not in row:unknown.append(base)
    objects.append({"territory":tid,"bg":bg,"total":len(markers),"popType1":count if eobj else None,"unknownBases":sorted(set(x for x in unknown if x is not None)),"source":p.relative_to(root).as_posix()})
dump("06-event-objects.json",{"evidence":"MEASURED-static","rows":objects,"schema_error":eobj_error,"over40":[x["territory"] for x in objects if isinstance(x["popType1"],int) and x["popType1"]>40],"scope":"Served cached ARR town/field markers with canonical territory <200. Unbaked territory variants are OPEN; raw layout counts include all retained marker layers."})
dump("07-special-shop.json",{"status":"OPEN","reason":"The historical second-tab-failed NPC was not uniquely located in the checked E25 click-session and original-client-play records. No handler ID or page-table association was guessed.","checked":["docs/original-client-play.md","work/e25/click-session.md"],"next":"Locate the specific barter-shop failure record before decoding its handler and page rows."})
blocked=read(root/"data/original-client/quests/playable-blocked-e25d.json")["blocked"]
k2=[q for q in blocked if any("K2" in reason for reason in q.get("reasons",[]))]
defby={q["questId"]:q for q in definitions}
krows=[]
for q in k2:
    d=defby.get(q["questId"],{})
    steps=[{"seq":s.get("seq"),"type":s.get("type"),"hasKills":bool(s.get("kills")),"targetEnpc":s.get("targetEnpc",[])} for s in d.get("steps",[]) if s.get("type")=="kill" or s.get("targetEnpc")]
    krows.append({"id":q["questId"],"name":q["name"],"steps":steps,"same_sequence_candidates":[s["seq"] for s in steps if s["hasKills"] and s["targetEnpc"]],"scope":"normalized definition steps; exact raw QuestListener row pairing remains OPEN"})
dump("08-kill-talk.json",{"evidence":"MEASURED-static","count":len(krows),"expected_from_document":28,"quests":krows,"OPEN":"This exports normalized same-step candidates; raw kill/talk listener indices and sequence mapping still need verification."})
summary=[
("技能解鎖",f"核對 {len(unlocks)} 個過渡門檻；獎勵技能及 UnlockLink 已匯出，命名空間仍 OPEN。"),
("血量","已匯出 ParamGrow 1/50 全欄、職業係數與種族耐力；公式欄位解讀及 159 重現 OPEN。"),
("離開開場","七項任務的精確指令與發任務區域已匯出；缺少指令以 null 標示，OPEN。"),
("任務戰鬥",f"CFC type 5 共 {len(links)} 列，候選對到 Quest {sum(x['validQuest'] for x in links)} 列；歷史七筆逐項比較 OPEN。"),
("讀條時間","原始 EventAction 已讀；Time 欄位名稱及完整任務引用仍 OPEN。"),
("物件數量",f"核對已烘焙 {len(objects)} 個城鎮／野外區域；PopType schema 與實際欄數不合，超過40清單無法驗證，OPEN。"),
("兌換商店","特定失敗 NPC 尚未唯一定位，OPEN。"),
("擊殺後交談",f"找到 {len(krows)} 個 K2 候選，已匯出同序列步驟；原始 listener 對照 OPEN。")]
report=["# 八項靜態查表","結論：下表列出已直接讀到的欄位與尚未能驗證的部分。仍有 OPEN，任務進行中，不以候選當結論。","| 項目 | 結果 |","| --- | --- |"]+[f"| {a} | {b} |" for a,b in summary]
report+=["來源與等級：現有 tools/story/_msq_schema.py、tools/job_audit/local_excel.py，讀本機繁中 EXD、既有解析 JSON 及衍生 markers，已取得的值標 MEASURED-static；其餘依各 JSON 的 OPEN 欄說明。","原始輸出 01–08 各一檔。無遊戲執行、無安裝下載、未修改 data 或 state。"]
(out/"report.md").write_text("\n\n".join(report)+"\n",encoding="utf-8")
print("Read-only lookups produced 01-08; open items retained.")
print("Battle links",len(links),"resolved",sum(x["validQuest"] for x in links),"K2",len(krows),"maps",len(objects))