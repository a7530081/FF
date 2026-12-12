"""Classify an explicit, offline sequence of observations without opening live records."""
from pathlib import Path
import json, sys
if not __debug__:raise RuntimeError()
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
def classify(events):
    if not events:return "OPEN"
    key=events[0].get("route")
    if not key or any(e.get("route")!=key or e.get("cancelled") is not False for e in events):return "OPEN"
    if [e.get("order") for e in events]!=list(range(len(events))):return "OPEN"
    if any(type(e.get("scene"))!=int or e["scene"]<0 or e.get("finished") is not True for e in events[1:]):return "OPEN"
    if events[0].get("facts")!=("win",5004,222,633,1,2):return "OPEN"
    labels=[]
    for e in events[1:]:
        f=e.get("facts")
        if not f or len(f)!=6 or f[4]!=2 or f[5] not in (2,3):return "OPEN"
        if f[:4]==("arrival",5020000,6685358,636):labels.append("arrival")
        elif f[:4]==("contact",1018044,6493836,156):labels.append("contact")
        else:return "OPEN"
        if f[5]==3 and e is not events[-1]:return "OPEN"
    if not labels or len(set(labels))!=len(labels) or events[-1]["facts"][5]!=3:return "OPEN"
    return "observed:"+"-".join(labels)
def run():
    short=b.module(HAND/"short-main")
    audit=b.module(WORK/"sb-base/68060-intro")
    (n,t,k,line,ref,ops,tab,seqs,digest),=short.sources([67894])
    assert tab["ACTOR8"]==1018044 and tab["ACTOR15"]==1018045
    assert (tab["TERRITORYTYPE0"],tab["TERRITORYTYPE1"])==(633,636)
    for slot,actor,kind in [(15,5020000,15),(18,1018044,1)]:
        assert [t[f"QuestListenerParams[{slot}].{col}"] for col in ("ActorSpawnSeq","Listener","QuestUInt8A")]==[2,actor,kind]
    r=ops["IsAcceptEvent"]
    assert [r[j][3] for j in (137,140,158)]==["SEQ_2","BASE_ID_TERRITORY_TYPE","ACTOR8"]
    assert all(r[j][:3]==("LOADBOOL",7,1) for j in (143,161))
    assert not any(x[3] in ("ACTOR8","SEQ_2","TERRITORYTYPE1") for f,a in ops.items() if f.startswith("OnScene") for x in a)
    lv=short.u.native("Level",{6493836,6685358,6685062})
    assert [(lv[i]["Type"],lv[i]["Object"],lv[i]["Territory"]) for i in (6493836,6685358,6685062)]==[(8,1018044,156),(51,0,636),(8,1018045,636)]
    locations=[]
    for zone in (156,636):
        _,buf,_,_,layers=audit.area_layout(zone)
        for layer in layers:
            for o in layer.get("objects",[]):
                at=o["at"]
                actor=audit.local.u32(buf,at+48)
                if actor in (1018044,1018045) and audit.local.u32(buf,at)==8:
                    locations.append([zone,actor,o["id"],layer["name"],at])
    assert [x[:4] for x in locations]==[[156,1018044,6493836,"QST_HeaVng103"],[636,1018045,6685062,"QST_HeaVng103"]]
    win=("win",5004,222,633,1,2)
    a=("arrival",5020000,6685358,636,2,3)
    c=("contact",1018044,6493836,156,2,3)
    def sample(*facts):return [dict(order=i,route="same-actor-attempt-instance-result",facts=f,cancelled=False,scene=900+i,finished=True) for i,f in enumerate(facts)]
    for first,second in [(a,c),(c,a)]:
        assert classify(sample(win,first))=="observed:"+first[0]
        assert classify(sample(win,first[:5]+(2,),second))=="observed:"+first[0]+"-"+second[0]
        assert classify(sample(win,first,second))=="OPEN"
        assert classify(sample(win,first[:5]+(2,)))=="OPEN"
        for change in [dict(route="other"),dict(order=0),dict(scene=None),dict(cancelled=True),dict(finished=False)]:
            s=sample(win,first)
            s[1].update(change)
            assert classify(s)=="OPEN"
    assert classify(sample(win,("contact",1018044,6493836,636,2,3)))=="OPEN"
    assert classify(sample(win,("contact",1018045,6685062,636,2,3)))=="OPEN"
    result=dict(base="384abee3",quest=n,source=digest,locations=locations,marker=6685358,syntheticOrders=4,negative=16,live=False,dispatch="OPEN")
    (HERE/"verified.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
if __name__=="__main__":run()
