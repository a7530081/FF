import sys,json,pickle,re,collections
sys.path.insert(0,"D:/Download/remake/work/item-data")
sys.path.insert(0,"D:/Download/remake/tools/story")
from _lib import *
import _msq_schema as QS
sys.stdout.reconfigure(encoding="utf-8")
W=ROOT/"work/lane-store"
it,_=pickle.load(open(W/"item.pkl","rb"))
ia=pickle.load(open(W/"ia.pkl","rb"))
uic=pickle.load(open(W/"uic.pkl","rb"))
fsci=pickle.load(open(W/"fsci.pkl","rb"))
ss=pickle.load(open(W/"ss.pkl","rb"))
NAME=lambda i: it.get(i,{}).get(9) or ""
def walk(o,out,keys):
    if isinstance(o,dict):
        for k,v in o.items():
            if k in keys and isinstance(v,int): out.add(v)
            else: walk(v,out,keys)
    elif isinstance(o,list):
        for x in o: walk(x,out,keys)
# ---------------- local sources
src=collections.defaultdict(set)
sh=json.load(open(OUT/"shops.json",encoding="utf-8")); s=set(); walk(sh,s,{"item"}); src["GilShop"]=s
lo=json.load(open(OUT/"loot.json",encoding="utf-8")); s=set(); walk(lo,s,{"item","itemId"}); src["MobDrop/dungeon candidates (community, loot.json)"]=s
src["SpecialShop receive (cols 1-60)"]={v.get(c) for v in ss.values() for c in range(1,61) if v.get(c)}
def colset(sheet,cols,schema=False):
    r,_=by_src(sheet,schema=schema); return {x for v in r.values() for c in cols for x in [v.get(c)] if isinstance(x,int) and not isinstance(x,bool) and x>0}
src["Recipe result"]=colset("Recipe",[4])
src["GatheringItem"]=colset("GatheringItem",[0,4])
src["Achievement reward"]=colset("Achievement",[7,23])
src["Leve reward"]=colset("Leve",[9,10,15,22])
src["RetainerTaskNormal"]=colset("RetainerTaskNormal",[0,7])
want={f"Reward[{i}]" for i in range(7)}|{f"OptionalItemReward[{i}]" for i in range(5)}
q=QS.read(EXD,"Quest",QSCH,want=want)
s=set()
for v in (q.values() if isinstance(q,dict) else q):
    for k in want:
        x=v.get(k)
        if isinstance(x,int) and x>0: s.add(x)
src["Quest reward (all expansions)"]=s
for k,v in src.items(): print("source",k,len(v))
allsrc=set().union(*src.values())
def sources_of(i): return [k for k,v in src.items() if i in v]
# ---------------- kinds
def kind(i):
    v=it.get(i,{}); n=v.get(9) or ""; d=v.get(8) or ""; u=v.get(15)
    a=ia.get(v.get(30),{}).get(4) if v.get(30) else None
    if a==1322: return "mount"
    if a==853: return "minion"
    if u==94 and ("：" in n): return "orchestrion"
    if "髮型樣式" in n: return "hairstyle"
    if "臉部配件" in n: return "face-paint"
    if "情感動作" in d: return "emote"
    if "肖像教材" in n: return "portrait-material"
    if u==55: return "dye"
    if u==112: return "outfit-set"
    if v.get(17): return "outfit-piece"   # EquipSlotCategory != 0
    if u in (57,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80): return "furniture"
    if u in (44,46,45): return "consumable"
    return "other"
def unlocks(i):
    v=it.get(i,{}); a=ia.get(v.get(30),{}) if v.get(30) else {}
    t=a.get(4)
    if t==1322: return {"sheet":"Mount","row":a.get(5)}
    if t==853: return {"sheet":"Companion","row":a.get(5)}
    if t==2633: return {"sheet":"UnlockLink","row":a.get(5)}
    if t: return {"actionType":t,"data0":a.get(5)}
    return None
# ---------------- Mount / Companion names
mn,_=by_src("Mount",schema=False); cn,_=by_src("Companion",schema=False)
print({c:(x if not isinstance(x,str) else x[:10]) for c,x in list(mn[1].items())[:5]})
# ---------------- FittingShop
fs,_=by_src("FittingShop",schema=False)
cat,_=by_src("FittingShopCategory",schema=False)
sets,_=by_src("FittingShopItemSet",schema=False)
catname={k:(v.get(1) if 1 in v and isinstance(v.get(1),str) else "") for k,v in cat.items()}
catname={k:(v.get(0) if isinstance(v.get(0),str) else v.get(1)) for k,v in cat.items()}
# which col is string? decide by type
for k,v in cat.items():
    for c,x in v.items():
        if isinstance(x,str): catname[k]=x
shop_of_cat={}
for r,v in fs.items():
    for c,x in v.items():
        if x: shop_of_cat.setdefault(x,[]).append(r)
fit_items={}   # item -> info
fit_sets={}
for cid,subs in fsci.items():
    for sr in subs:
        e=sr[0]
        if not e: continue
        if e>=1000000:
            st=sets.get(e); 
            if not st: continue
            sname=st.get(6)
            fit_sets.setdefault(e,{"name":sname,"items":[st.get(c) for c in range(6) if st.get(c)],"categories":set()})["categories"].add(cid)
            for c in range(6):
                x=st.get(c)
                if x: fit_items.setdefault(x,{"sets":set(),"categories":set(),"direct":False}); fit_items[x]["sets"].add(e); fit_items[x]["categories"].add(cid)
        else:
            fit_items.setdefault(e,{"sets":set(),"categories":set(),"direct":False}); fit_items[e]["direct"]=True; fit_items[e]["categories"].add(cid)
print("fitting items",len(fit_items),"sets",len(fit_sets))
# ---------------- Mirage store sets
ms,_=by_src("MirageStoreSetItem",schema=False)
mset={k:[v.get(c) for c in range(11) if v.get(c)] for k,v in ms.items() if any(v.values()) and k}
print("mirage sets",len(mset))
# ---------------- Orchestrion store
orr,_=by_src("Orchestrion")
orch_item={}
for i,v in it.items():
    n=v.get(9) or ""
    if v.get(15)==94 and n.startswith("管弦樂琴樂譜："): orch_item.setdefault(n.split("：",1)[1],[]).append(i)
orch_store={}
for k,v in orr.items():
    if (v.get(1) or "").startswith("道具商城"):
        nm=v.get(0); orch_store[k]=(nm,orch_item.get(nm,[]))
print("orchestrion store",len(orch_store),"matched",sum(1 for a in orch_store.values() if a[1]))
# ---------------- build catalogue
cat_out={}
def add(i,tier,extra=None):
    if i in cat_out and cat_out[i]["tierRank"]<=TR[tier]: 
        if extra: cat_out[i]["evidence"].append(extra)
        return
    cat_out[i]={"item":i,"name":NAME(i),"kind":kind(i),"unlocks":unlocks(i),"tier":tier,"tierRank":TR[tier],"localSources":sources_of(i),"evidence":[extra] if extra else []}
TR={"sheet-listed":0,"description-text":1,"no-other-source-inferred":2}
for i,info in fit_items.items():
    add(i,"sheet-listed",{"fittingShop":{"categories":sorted(info["categories"]),"categoryNames":sorted({catname.get(c,"") for c in info["categories"]}),"sets":sorted(info["sets"]),"direct":info["direct"]}})
for k,(nm,items) in orch_store.items():
    for i in items: add(i,"description-text",{"orchestrionRow":k,"text":"道具商城購買或者作為商品附加特典道具獲得"})
# inferred
inferred_kinds={"mount","minion","emote","hairstyle","face-paint","orchestrion"}
for i,v in it.items():
    if not v.get(9): continue
    k=kind(i)
    if k in inferred_kinds and i not in allsrc and i not in cat_out and not v.get(21) is None:
        add(i,"no-other-source-inferred",{"note":"no id in any of the %d local source sets"%len(src)})
for i,r in cat_out.items():
    if r["unlocks"] and r["unlocks"].get("sheet")=="Mount": r["unlocks"]["name"]=mn.get(r["unlocks"]["row"],{}).get(0)
    if r["unlocks"] and r["unlocks"].get("sheet")=="Companion": r["unlocks"]["name"]=cn.get(r["unlocks"]["row"],{}).get(0)
    r["nameMissing"]=not r["name"]; r["untradable"]=bool(it[i].get(22)); r["unique"]=bool(it[i].get(21)); r["ilvl"]=it[i].get(11); r["equipSlotCategory"]=it[i].get(17); r["uiCategory"]=uic.get(it[i].get(15),{}).get(0)
    r["buyPriceMid"]=it[i].get(25)
    del r["tierRank"]
out=[cat_out[i] for i in sorted(cat_out)]
json.dump({"generated":"2026-12-06","note":"Candidate store goods; see findings.md for method and uncertainty. Names verbatim from TC Item sheet.","sourceSets":{k:len(v) for k,v in src.items()},"count":len(out),"items":out},open(W/"store-catalogue.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
# stats
C=collections.Counter((r["tier"],r["kind"]) for r in out)
for k,x in sorted(C.items()): print(k,x)
C2=collections.Counter((r["tier"],r["kind"],bool(r["localSources"])) for r in out if r["tier"]!="no-other-source-inferred")
print("--- with local source flag")
for k,x in sorted(C2.items()): print(k,x)
pickle.dump({"fit_sets":fit_sets,"mset":mset,"catname":catname,"fit_items":fit_items,"orch_store":orch_store,"shop_of_cat":shop_of_cat},open(W/"aux.pkl","wb"))
