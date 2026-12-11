"""Re-runnable verifier for the adapted-store catalogue. Read-only on the install and on all other project files.
Output: store-catalogue-verified.json, summary.md (in this folder).
Run: python -B verify.py
"""
import sys,json,pickle,os,struct,gzip,collections,re
sys.path.insert(0,"D:/Download/remake/work/item-data"); sys.path.insert(0,"D:/Download/remake/tools/story")
from _lib import *
import _msq_schema as QS
sys.stdout.reconfigure(encoding="utf-8")
HERE=Path(__file__).parent
LS=ROOT/"work/lane-store"
EV=ROOT/"work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables"
cat=json.load(open(LS/"store-catalogue.json",encoding="utf-8"))["items"]
it=pickle.load(open(LS/"item.pkl","rb"))[0]; ia=pickle.load(open(LS/"ia.pkl","rb"))
CAND={r["item"] for r in cat}
NAME=lambda i: it.get(i,{}).get(9) or ""

def rows_of(sheet):
    """{(row,sub):{col:val}} for any sheet (schema-less)."""
    h=(EXD/f"{sheet}.exh").read_bytes(); var=struct.unpack_from(">H",h,16)[0]
    if var==2:
        return {(rid,sb["SubRow"]):{c:x for c,x in sb.items() if c!="SubRow"} for rid,subs in sub_rows(sheet).items() for sb in subs}
    r,_=by_src(sheet,schema=False); return {(k,0):v for k,v in r.items()}

# ---- 1. curated TC sheets: (sheet, item columns, role). Roles are reward/receive roles only (never cost/ingredient columns).
TC=[
 ("GilShopItem",[0],"GilShop: NPC sells for gil"),
 ("GCScripShopItem",[0],"GCScripShop: Grand Company seal/scrip shop"),
 ("FccShop",[1],"FccShop: free-company credit shop"),
 ("SpecialShop",list(range(1,61)),"SpecialShop receive item (TC layout cols 1+k)"),
 ("PvPSeries",list(range(1,33)),"PvPSeries exchange shop receive cols 1-32 (cost cols 33-64 = Item 36656)"),
 ("CollectablesShopRewardItem",[0],"CollectablesShop reward item"),
 ("LeveRewardItemGroup",[6,9,12,15,18,21,24],"Leve reward item group"),
 ("RetainerTaskNormal",[0,7],"Retainer venture result"),
 ("InstanceContent",[14,15,54],"InstanceContent reward items (duty list: cols 14,15,54)"),
 ("MobHuntReward",[1],"Hunt (mob bill) reward"),
 ("TripleTriad",[26,27,28,29],"Triple Triad NPC prize"),
 ("TreasureHuntRank",[2],"Treasure hunt rank reward"),
 ("Treasure",[8],"Treasure sheet item col 8"),
 ("SatisfactionSupplyReward",[13,14,15],"Custom delivery reward"),
 ("GCSupplyDutyReward",[2,4],"GC supply/provisioning reward"),
 ("WeeklyBingoRewardData",[1,6,10],"Wondrous Tails reward"),
 ("WKSAchievementRewardItem",[0],"Cosmic exploration achievement reward"),
 ("WKSMissionReward",[15],"Cosmic exploration mission reward"),
 ("AOZReportReward",[0],"Masked Carnivale report reward"),
 ("AOZWeeklyReward",[0],"Masked Carnivale weekly reward"),
 ("AnimaWeapon5TradeItem",[1,3,6,9],"Anima weapon trade"),
 ("GatheringItem",[0,4],"Gathering result"),
 ("Recipe",[4],"Crafting recipe result"),
 ("Achievement",[7],"Achievement item reward (col 7; col 11 is an Icon id and is NOT used)"),
 ("LotteryExchangeShop",[1,2,3,4,5,6,7,8,9,130,131],"LotteryExchangeShop"),
]
src=collections.defaultdict(list)   # item -> [evidence]
def addev(i,e):
    if i in CAND or True: src[i].append(e)
checked=[]
for sheet,cols,role in TC:
    try: R=rows_of(sheet)
    except Exception as e:
        checked.append((sheet,"ERROR "+str(e)[:60])); continue
    n=0
    for (rid,sb),v in R.items():
        for c in cols:
            x=v.get(c)
            if isinstance(x,int) and not isinstance(x,bool) and x>0:
                addev(x,{"class":"tc-sheet","sheet":sheet,"row":rid,"subrow":sb,"col":c,"role":role}); n+=1
    checked.append((sheet,n))
# Quest rewards + emote rewards
want={"Name"}|{f"Reward[{i}]" for i in range(7)}|{f"OptionalItemReward[{i}]" for i in range(5)}|{"EmoteReward"}
Q=QS.read(EXD,"Quest",QSCH,want=want)
emote_rows=collections.defaultdict(list)  # Emote.UnlockLink(col 23) -> emote rows
EM=rows_of("Emote")
for (rid,_),v in EM.items():
    if v.get(23): emote_rows[v[23]].append(rid)
emote_by_quest=collections.defaultdict(list) # emote row -> quests
nq=0
for qid,v in Q.items():
    for k in want:
        if k.startswith(("Reward","OptionalItemReward")):
            x=v.get(k)
            if isinstance(x,int) and x>0:
                addev(x,{"class":"tc-sheet","sheet":"Quest","row":qid,"questName":v.get("Name"),"col":k,"role":"Quest reward"}); nq+=1
    e=v.get("EmoteReward")
    if e: emote_by_quest[e].append((qid,v.get("Name")))
checked.append(("Quest (Reward[0-6], OptionalItemReward[0-4], EmoteReward)",nq))
# ---- 2. community tables (Teamcraft etc.; not TC-verified) keyed by TC item id
def jl(name):
    with gzip.open(EV/f"{name}.jsonl.gz","rt",encoding="utf-8") as f:
        for l in f:
            if l.strip(): yield json.loads(l)
def toint(x):
    try: return int(x)
    except: return None
COMM=[("stats_monster_drop_edges_community","item_id",lambda r:{"bnpcName":r.get("bnpc_name_tw"),"bnpcNameId":r.get("bnpc_name_id")},"Monster drop (Teamcraft, probability unknown)"),
 ("stats_container_loot_edges_community","result_item_id",lambda r:{"container":r.get("source_item_name_tw"),"containerId":r.get("source_item_id")},"Container / treasure map loot (Teamcraft)"),
 ("stats_fate_item_edges_community","item_id",lambda r:{"fate":r.get("fate_name_tw"),"fateId":r.get("fate_id")},"FATE reward (Teamcraft)"),
 ("stats_instance_item_edges_community","item_id",lambda r:{"duty":r.get("duty_names_tw"),"instanceContentId":r.get("instance_content_id")},"Instance item (Teamcraft)"),
 ("stats_duty_chest_boss_reward_details_community","item_id",lambda r:{"duty":r.get("duty_names_tw"),"context":r.get("reward_context"),"instanceContentId":r.get("instance_content_id")},"Duty chest/boss reward (official-guide derived, version unknown)"),
 ("fieldops_bozja_vendor_to_item","item_id",lambda r:{"vendorRow":r.get("id")},"Bozja vendor (BozjaBuddy)"),
 ("fieldops_crescent_event_drop_edges","item_id",lambda r:{"fateId":r.get("fate_id"),"symbol":r.get("item_source_symbol")},"Occult Crescent event drop (BOCCHI)")]
for name,col,fx,role in COMM:
    n=0
    for r in jl(name):
        i=toint(r.get(col))
        if i: addev(i,{"class":"community","table":name,"role":role,**fx(r)}); n+=1
    checked.append((name+" [community]",n))
# existing mapped data (shops.json/loot.json) as extra corroboration
def walk(o,out,keys):
    if isinstance(o,dict):
        for k,v in o.items():
            if k in keys and isinstance(v,int): out.add(v)
            else: walk(v,out,keys)
    elif isinstance(o,list):
        for x in o: walk(x,out,keys)
# ---- 3. alternative items with the same unlock target (mount/minion/emote link rows)
def unlock_key(i):
    a=ia.get(it.get(i,{}).get(30),{}) if it.get(i,{}).get(30) else {}
    t=a.get(4)
    return (t,a.get(5)) if t in (1322,853,2633) and a.get(5) else None
alt=collections.defaultdict(list)
for i in it:
    k=unlock_key(i)
    if k: alt[k].append(i)
# ---- 4. orchestrion acquisition text
OR=rows_of("Orchestrion"); orch_item={}
for i,v in it.items():
    n=v.get(9) or ""
    if v.get(15)==94 and n.startswith("管弦樂琴樂譜："): orch_item.setdefault(n.split("：",1)[1],[]).append(i)
orch_text={}
for (rid,_),v in OR.items():
    for i in orch_item.get(v.get(0),[]): orch_text[i]=(rid,v.get(1) or "")
# ---- 5. descriptions
MT=rows_of("MountTransient"); CT=rows_of("CompanionTransient")
KW=["商城","官網","任務","成就","掉落","兌換","交換","副本","討伐","寶箱","活動","贈送","金碟","戰利","賽季","獎勵","取得","入手","出售","購買","特典","贈品","紀念","禮物"]
def text_of(i,u):
    parts=[("Item.Description(col8)",it.get(i,{}).get(8) or "")]
    if u and u.get("sheet")=="Mount": 
        for c in (0,1,2): parts.append((f"MountTransient[{u['row']}].col{c}",MT.get((u["row"],0),{}).get(c) or ""))
    if u and u.get("sheet")=="Companion":
        for c in (0,1,2): parts.append((f"CompanionTransient[{u['row']}].col{c}",CT.get((u["row"],0),{}).get(c) or ""))
    return parts
STOREKW=("商城","官網")
# manual reading of TC description text (reviewed by hand 2026-12-07; everything else flagged by keyword was flavour text)
MANUAL_KEEP={8701:"祝福禮盒 description: 送給參加永結同心典禮的朋友們的禮物 (Eternal Bond ceremony gift)",
             23999:"花籃莫古利 description: 永結同心典禮的贈品 (Eternal Bond ceremony gift)"}
MANUAL_UNKNOWN={6166:"description speaks of street sale in Ul'dah (narrative, not a source)",8206:"description: 桃源老師與其侍從艷麗小姐贈送 (gift wording, source unclear)",
 24641:"description: gift of thanks commissioned for Alliance supporters (possible quest/event reward)",41483:"description: 某博物志的促銷附贈品 (promotional bundle, source unclear)",
 36859:"description: 作為計畫成功的紀念品發行 (commemorative issue, source unclear)",40384:"description: advertisement text 現在立刻購入的話，還贈送 (flavour; source unclear)"}
# ---- 6. verdicts
out=[]; chk_tables=[s for s,_ in checked]
for r in cat:
    i=r["item"]; ev=[]; seen=set()
    def take(x,via=None):
        for e in src.get(x,[]):
            if e["class"]=="tc-sheet" and e["sheet"]=="PvPSeries" and False: pass
            key=json.dumps(e,sort_keys=True,ensure_ascii=False)
            if key in seen: continue
            seen.add(key); ev.append({**e,**({"viaAlternateItem":x} if via else {})})
    take(i)
    u=r.get("unlocks"); uk=unlock_key(i)
    if uk:
        for j in alt[uk]:
            if j!=i: take(j,via=True)
    if u and u.get("sheet")=="UnlockLink" and r["kind"]=="emote":
        for er in emote_rows.get(u["row"],[]):
            for qid,qn in emote_by_quest.get(er,[]): ev.append({"class":"tc-sheet","sheet":"Quest","row":qid,"questName":qn,"col":"EmoteReward","emoteRow":er,"role":"Quest emote reward (Emote.UnlockLink col 23 == item unlock link)"})
    txt=[]; storetxt=[]
    for lab,t in text_of(i,u):
        for k in KW:
            if k in t:
                txt.append({"where":lab,"keyword":k,"snippet":t[max(0,t.find(k)-20):t.find(k)+40]})
    ot=orch_text.get(i)
    if ot: txt.append({"where":f"Orchestrion[{ot[0]}].col1 (acquisition)","keyword":"acq","snippet":ot[1]})
    # text split into store / non-store
    store_txt=[t for t in txt if any(k in t["snippet"] for k in STOREKW)]
    gen_txt=[t for t in txt if t not in store_txt and t["keyword"] not in ("獲得",)]
    tier=r["tier"]; kind=r["kind"]
    strong=[e for e in ev if e["class"]=="tc-sheet"]; comm=[e for e in ev if e["class"]=="community"]
    verdict=None; reason=None; positive=None
    if kind=="orchestrion":
        if strong or comm: verdict="keep-original-source"
        elif ot and any(k in ot[1] for k in STOREKW): verdict="sell"; positive={"type":"orchestrion-acquisition-text","where":f"Orchestrion[{ot[0]}].col1","text":ot[1]}
        elif ot and ot[1]: verdict="keep-original-source"; ev.append({"class":"tc-text","sheet":"Orchestrion","row":ot[0],"col":1,"role":"acquisition text","text":ot[1]})
        else: verdict="unknown"; reason="no Orchestrion row / acquisition text and no source in checked tables"
    else:
        if strong or comm: verdict="keep-original-source"
        elif r.get("nameMissing"): verdict="unknown"; reason="no name in TC Item sheet (row not populated); not offered"
        elif tier=="sheet-listed":
            verdict="sell"; positive={"type":"FittingShop-listing","evidence":r["evidence"][0].get("fittingShop")}
        elif store_txt: verdict="sell"; positive={"type":"description-names-store","text":store_txt}
        elif i in MANUAL_KEEP:
            verdict="keep-original-source"; ev.append({"class":"tc-text","sheet":"Item/MountTransient/CompanionTransient","row":i,"role":"description names an in-game event","text":MANUAL_KEEP[i]})
        elif i in MANUAL_UNKNOWN: verdict="unknown"; reason=MANUAL_UNKNOWN[i]
        else: verdict="sell"; positive=None
    o={"item":i,"name":r["name"],"kind":kind,"tierBefore":tier,"proposedBefore":bool(r.get("sellableProposal")),"verdict":verdict}
    if verdict=="keep-original-source":
        o["sources"]=ev; o["sourceStrength"]="tc-sheet" if any(e["class"]=="tc-sheet" for e in ev) else ("tc-text" if any(e["class"]=="tc-text" for e in ev) else "community-only (not TC-verified)")
    if gen_txt and verdict=="sell": o["textHintsNote"]="keyword hits reviewed by hand: flavour text, no acquisition statement"
    if verdict=="sell": o["positiveEvidence"]=positive or "inferred-absence"; 
    if verdict=="sell" and positive is None: o["tablesChecked"]=chk_tables
    if reason: o["reason"]=reason
    if txt: o["textHints"]=txt
    o["unlocks"]=u; o["sameUnlockAlternateItems"]=[j for j in alt.get(uk,[]) if j!=i] if uk else []
    out.append(o)
json.dump({"generated":"2026-12-07","note":"verdict: sell / keep-original-source / unknown. 'inferred-absence' = no id found in the listed tables, NOT confirmed store-only. Names verbatim from TC Item sheet.","tablesChecked":[{"table":s,"cells":n} for s,n in checked],"count":len(out),"items":out},open(HERE/"store-catalogue-verified.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
# ---- summary
C0=collections.Counter(); C1=collections.Counter()
for o in out:
    cell=(o["tierBefore"],o["kind"]); C0[cell]+=1; C1[(cell,o["verdict"])]+=1
L=["# 水晶商城目錄核對結果（lane-store-verify）\n","由 `verify.py` 產生（唯讀；來源：TC 資料表、證據包社群表、`work/lane-store/` 快取）。`inferred-absence` 只代表「在下列資料表找不到」，不是「確認為商城專屬」。\n","## 檢查的資料表（命中儲存格數）\n"]
for s,n in checked: L.append(f"- {s}: {n}")
L.append("\n## 類別前後對照\n\n| 層級 | 種類 | 原列數 | 原建議上架 | sell | keep-original-source | unknown |\n|---|---|---:|---:|---:|---:|---:|")
for cell,n in sorted(C0.items()):
    pr=sum(1 for o in out if (o["tierBefore"],o["kind"])==cell and o["proposedBefore"])
    L.append(f"| {cell[0]} | {cell[1]} | {n} | {pr} | {C1[(cell,'sell')]} | {C1[(cell,'keep-original-source')]} | {C1[(cell,'unknown')]} |")
tot=collections.Counter(o["verdict"] for o in out); L.append(f"\n合計：sell {tot['sell']}／keep-original-source {tot['keep-original-source']}／unknown {tot['unknown']}（共 {len(out)}）\n")
def srcline(o):
    e=o["sources"][:3]; p=[]
    for x in e:
        if x["class"]=="tc-sheet": p.append(f"{x['sheet']}#{x['row']}"+(f"({x.get('questName')})" if x.get('questName') else "")+f".{x['col']}"+(" [替代物品 %s]"%x["viaAlternateItem"] if "viaAlternateItem" in x else ""))
        elif x["class"]=="community": p.append(x["table"].replace("_community","")+":"+str({k:v for k,v in x.items() if k not in("class","table","role")}))
        else: p.append(f"{x['sheet']}#{x['row']} {x.get('text')}")
    return "；".join(p)+(f"（共 {len(o['sources'])} 筆）" if len(o["sources"])>3 else "")
cs=collections.Counter(o["sourceStrength"] for o in out if o["verdict"]=="keep-original-source")
L.append("keep-original-source 證據強度："+"、".join(f"{k} {v}" for k,v in cs.items())+"。社群資料（Teamcraft／官方指南衍生）不是 TC 驗證，掉落率與版本未知。\n")
L.append("## 改為 keep-original-source（保留原取得方式）\n")
for kd in ["mount","minion","emote","hairstyle","face-paint","orchestrion","outfit-piece","other"]:
    rs=[o for o in out if o["verdict"]=="keep-original-source" and o["kind"]==kd]
    if not rs: continue
    L.append(f"### {kd}（{len(rs)}）\n")
    for o in rs: L.append(f"- {o['item']} {o['name']} ← {srcline(o)}")
    L.append("")
L.append("## unknown\n")
nl=[o["item"] for o in out if o["verdict"]=="unknown" and o["kind"]=="other" and not o["name"]]
L.append(f"- 無名稱列 {len(nl)} 筆（TC Item 表沒有名稱，維持排除；ID 見 json，verdict=unknown）。\n")
for o in out:
    if o["verdict"]=="unknown" and o["name"]: L.append(f"- {o['item']} {o['name'] or '(無名稱)'} [{o['kind']}/{o['tierBefore']}] {o.get('reason')}"+("；"+"；".join(t['where']+':'+t['snippet'] for t in o.get('textHints',[])[:2]) if o.get('textHints') else ""))
open(HERE/"summary.md","w",encoding="utf-8").write("\n".join(L))
print(tot); 
for k,v in sorted(C1.items(),key=str): print(k,v)
