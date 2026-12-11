import json,pathlib,sys,hashlib,gzip
root=pathlib.Path(__file__).resolve().parents[3]
r10=pathlib.Path("D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10")
catalog=r10/"legacy/r6/catalog"
out=root/"work/codex/lookups"
sys.path.insert(0,str(root/"tools/job_audit"))
import local_excel as L
exd=pathlib.Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
def dump(n,d):(out/n).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
verified={}
def table(name):
    sp=catalog/f"schema/{name}.json";s=read(sp)
    header=(exd/(name+".exh")).read_bytes()
    digest=hashlib.sha256(header).hexdigest()
    if digest!=s["header_sha256"]:raise ValueError(name+" EXH does not match R10")
    native=L.read_sheet(exd,name)
    bycol={c["sourceColumn"]:c for c in native.columns}
    mapping={}
    for f in s["fields"]:
        c=bycol[f["original_index"]]
        if c["offset"]!=f["original_offset"] or c["type"]!=f["original_type_code"]:raise ValueError(name+" field layout mismatch")
        mapping[f["name"]]=c["name"]
    if len(mapping)!=s["column_count"]:raise ValueError(name+" field count mismatch")
    verified[name]={"header_sha256":digest,"schema":sp.relative_to(r10).as_posix(),"schema_json_sha256":hashlib.sha256(sp.read_bytes()).hexdigest(),"layout_matches":True,"semantics":"Pinned community field meanings; matching bytes alone do not verify gameplay semantics."}
    return {rid:{label:row[key] for label,key in mapping.items()} for rid,row in native.rows.items()}
objects=table("EObj")
events=table("EventAction")
pg=table("ParamGrow")
index=read(root/"data/territories/served-index.json")["territories"]
counts=[]
for bg,entry in index.items():
    tid=entry.get("territoryId")
    if tid is None or tid>=200 or entry.get("served") not in ("field","town"):continue
    p=root/f"state/conversion-cache/territories/{bg}/scene/markers.json"
    if not p.exists():continue
    markers=read(p).get("markers",{}).get("eventObjects",[])
    members=[{"instance":m.get("InstanceId"),"baseId":m.get("nativeData",{}).get("ParentData",{}).get("BaseId")} for m in markers]
    unknown=[m["baseId"] for m in members if m["baseId"] not in objects]
    count=sum(objects.get(m["baseId"],{}).get("PopType")==1 for m in members)
    counts.append({"territory":tid,"bg":bg,"total":len(markers),"popType1":count,"unknownBases":sorted(set(x for x in unknown if x is not None)),"source":p.relative_to(root).as_posix()})
dump("06-event-objects.json",{"evidence":"MEASURED-static values under pinned R10 field interpretation","layout_verification":verified["EObj"],"rows":counts,"over40":[q["territory"] for q in counts if q["popType1"]>40],"scope":"22 baked canonical ARR town/field territories; all retained layers counted. Unbaked variants remain OPEN."})
health=read(out/"02-health.json")
health["ParamGrow_named"]={str(l):pg[l] for l in (1,50)}
health["R10_layout_verification"]=verified["ParamGrow"]
dump("02-health.json",health)
defs=read(root/"data/original-client/quests/definitions-e25d.json")["quests"]
used={}
for q in defs:
    p=root/f"data/story/quests/quests/{q['questId']}.json"
    if not p.exists():continue
    for param in read(p).get("questParams",[]):
        symbol=param.get("instruction","")
        if "EVENTACTION" in symbol.upper().replace("_",""):
            value=param.get("value")
            if isinstance(value,int):
                used.setdefault(value,[]).append({"quest":q["questId"],"symbol":symbol,"source":p.relative_to(root).as_posix()})
eventout={"evidence":"MEASURED-static","layout_verification":verified["EventAction"],"declared_parameter_ids":[{"id":eid,"row":events.get(eid),"uses":uses} for eid,uses in sorted(used.items())],"OPEN":"Parameter namespace is lexical evidence. Time units and actual runtime consumers need independent verification."}
dump("05-event-actions.json",eventout)
dump("r10-schema-verification.json",verified)
unlocks=read(out/"01-unlocks.json")
rewarded=[q for q in unlocks["quests"] if q["actionReward"]]
unlocks["reward_count"]=len(rewarded)
unlocks["reward_unlock_equals_quest_id"]=sum(q["action"]["UnlockLink"]==q["questId"] for q in rewarded)
unlocks["mapping_validation"]="Every nonzero reward row in this selected set was compared directly with its Quest row id; this does not cover every Action globally."
dump("01-unlocks.json",unlocks)
report=(out/"report.md").read_text(encoding="utf-8")
report+="\n## R10 補充核對\nR10 legacy/r6/catalog/schema 提供同 build 的 EObj 20 欄、EventAction 6 欄、ParamGrow 15 欄。三張 EXH 的 SHA-256、每欄 original_index、offset、type 已與本機 EXD 逐一相符，詳 r10-schema-verification.json。\n"
report+=f"EObj 原先 21/20 欄不符已由固定版本 schema 解決；22 個已烘焙城鎮／野外的 PopType 1 計數見 06-event-objects.json。超過 40 的地圖 { [q['territory'] for q in counts if q['popType1']>40] }。欄名語義依固定社群 schema，未實機驗證。\n"
report+=f"57 個門檻中 {len(rewarded)} 個有 ActionReward，{unlocks['reward_unlock_equals_quest_id']} 個獎勵 UnlockLink 直接等於任務列號，0 值清單 {unlocks['reward_unlock_zero']}。\n"
report+=f"EventAction 已取得具名欄位；在既有任務參數中找到 {len(used)} 個不同 EventAction 候選列號。原始 CastTime 值已匯出，時間單位及 consumer 保留 OPEN。\n"
report+="R10 的 QB40/EventAction16 範例亦顯示 CastTime=5，但文件明示詞彙候選不等於 runtime consumer 證明。未將範例誤當完整任務驗收。\n"
(out/"report.md").write_text(report,encoding="utf-8")
print("Verified R10 headers and fields",list(verified))
print("PopType>40",[q["territory"] for q in counts if q["popType1"]>40])
print("Reward mapping",len(rewarded),unlocks["reward_unlock_equals_quest_id"],"EventAction parameter IDs",len(used))