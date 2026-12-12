"""Compare all composed results to independently assembled, asymmetric synthetic host observations."""
from collections import Counter
from pathlib import Path
import json,sys

def load(p):return json.loads(p.read_bytes())
def verify(work):
    from catalog import CHECK,DISPLAYS,Snapshot,View,evaluate
    root=work.parents[1]
    sys.path.insert(0,str(work/"systems/solo-round2"))
    from native import rows
    versions={}
    for folder,tag in [("arr-post","arr"),("hw-base","hw"),("sb-base","sb"),("shb-base","shb"),("ew-base","ew"),("dt-base","dt")]:
        for q in load(work/folder/"optional-quests/inventory.json")["new"]:
            assert int(q) not in versions;versions[int(q)]=tag
    assert len(versions)==3828
    slots=[tuple(f"TodoParams[{i}].{k}" for k in ("ToDoCompleteSeq","ToDoQty","CountableNum",*(f"ToDoLocation[{j}]" for j in range(8)))) for i in range(24)]
    native=rows("Quest",[k for fs in slots for k in fs],set(versions))
    keys=set()
    for q in sorted(versions):
        ts=load(root/f"data/story/quests/quests/{q}.json")["objectives"]["todos"]
        assert len(ts)==len({t["index"] for t in ts})
        for t in ts:
            i=t["index"];seq,qty,c,*ps=[native[q][k] for k in slots[i]]
            assert (seq,qty,c,[p for p in ps if p])==(t["completesSeq"] or 0,t["qty"],t["countableNum"],t["levels"])
            keys.add((q,i))
        assert {i for i,fs in enumerate(slots) if native[q][fs[0]] or any(native[q][k] for k in fs[3:])}<=set(t["index"] for t in ts)
    checks={(int(q),int(i)):rule for q,rs in CHECK.TABLE.items() for i,rule in rs.items()}
    assert len(keys)==13066 and keys==set(checks)==set(DISPLAYS)
    byVersion={v:Counter(quests=sum(n==v for n in versions.values())) for v in sorted(set(versions.values()))}
    families=Counter();tests=Counter();arity=Counter()
    for (q,i),rule in checks.items():
        fam,row=DISPLAYS[q,i]
        byVersion[versions[q]]["matchedSlots"]+=1
        families[fam]+=1
        nibbles={a+b:(4*j+2*k+i)%16 for j,a in enumerate("ABCDEF") for k,b in enumerate("LH")}
        obs={("GetQuestUI8"+k,):v for k,v in nibbles.items()}
        obs.update({("GetQuestUI16A",):223,("GetNeedDailySupplyPoint",):(224,13),("GetCustomTodoWork","self"):(3,6),("GetCompletedCustomTodoCount",):(2,4)})
        for w in (8,16):
            for b in range(1,w+1):obs[("GetQuestBitFlag"+str(w),b)]=bool((b+i)%2)
        def item(sig):
            val=sig[0]%17+2;obs[("GetNumOfItems",*sig)]=val;return val
        def expr(x):
            if type(x) is int:return x
            if type(x) is str:return nibbles[x]
            if "packed" in x:return nibbles[x["packed"][0]]+16*nibbles[x["packed"][1]]
            return item(x["itemCount"])
        if fam in ("hw","five"):display=tuple(expr(x) for x in row)
        elif fam=="arity":display=(item(row),2,5768,False)
        elif fam=="item":display=(item(row["signature"]),*row["tail"])
        elif fam=="custom":display=(3,6)
        else:
            kind=row["kind"]
            if kind=="always-zero-pair":display=(0,0)
            elif kind=="threshold":display=(nibbles["AH"],row["below"] if nibbles["AH"]<row["threshold"] else 0)
            elif kind=="counter-gate":
                val=nibbles[row["field"]];display=(0 if nibbles["AL"]==0 and val>=1 else val,1)
            elif kind=="daily-supply":display=(223,224,13)
            elif kind=="custom-count":display=(2,4)
            else:raise AssertionError(kind)
        if rule is False or rule==["unconditional-false"]:checked=False
        elif rule[0]=="packed-at-least":checked=nibbles["AL"]+16*nibbles["BH"]>=rule[1]
        elif rule[0] in ("bit","bit16"):checked=obs[("GetQuestBitFlag8" if rule[0]=="bit" else "GetQuestBitFlag16",rule[1])]
        elif rule[0]=="daily-supply":checked=False
        elif rule[0]=="item-count":checked=item(rule[1])>=rule[2]
        else:checked=nibbles[rule[0]]>=rule[1]
        who,tick,seq=27,58,5
        def call(observations,guard=11,enabled=True):
            snap=Snapshot(who,tick,q,seq,i,guard,observations)
            return evaluate(who,tick,q,seq,i,snap,enabled=enabled)
        got=call(obs)
        assert got==View(display,checked) and tuple(map(type,got.display))==tuple(map(type,display)) and type(got.checked) is bool,(q,i,fam,row,got,display)
        arity[len(display)]+=1
        assert call(obs,enabled=False)==View(None,None) and call(obs,guard=seq)==View((0,0),False)
        unknown=call(obs,guard=None)
        assert unknown==View((0,0) if fam=="other" and row["kind"]=="always-zero-pair" else None,False if rule==["unconditional-false"] else None)
        snap=Snapshot(who,tick,q,seq,i,11,obs)
        for ids in [(who+1,tick,q,seq,i),(who,tick+1,q,seq,i),(who,tick,q+1,seq,i),(who,tick,q,seq+1,i),(who,tick,q,seq,i+1)]:
            assert evaluate(*ids,snap,enabled=True)==View(None,None);tests["identityRefusals"]+=1
        tests["matchedExamples"]+=1
        if fam=="custom":
            assert call({("GetCustomTodoWork","self"):(None,None)}).display==(None,None)
            assert call({}).display is None;tests["knownNilVsUnknown"]+=1
        if fam=="other" and row["kind"]=="daily-supply":
            first=call({("GetQuestUI16A",):225,("GetNeedDailySupplyPoint",):224})
            assert first==View(None,True)
            assert call({("GetQuestUI16A",):223,("GetNeedDailySupplyPoint",):(224,13)})==View((223,224,13),False)
        if fam=="arity":
            assert call({("GetNumOfItems",*row):7}).display==(7,2,5768,False)
            assert call({("GetNumOfItems",row[0],row[1],0,1):7}).display is None
        if display and display[0] and not checked:tests["nonzeroDisplayUnchecked"]+=1
        empty=call({})
        if empty.display is None and type(empty.checked) is bool:tests["knownCheckUnknownDisplay"]+=1
        if empty.display is not None and empty.checked is None:tests["knownDisplayUnknownCheck"]+=1
    return dict(scope=len(versions),nativeSlots=len(keys),displayOnly=0,checkOnly=0,duplicates=0,noNativeSlot=len(set(versions)-{q for q,i in keys}),byVersion=byVersion,displaySources=families,returnArity=arity,tests=tests)
