"""Join unique quest IDs and reverse-index object placement candidates without running the game."""
from collections import Counter
from pathlib import Path
import sys,json,hashlib
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
h=here.parent
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}

sys.path.insert(0,str(w/"systems/solo-round2"))
from native import rows as native_rows
prior=read(h/"object-coverage/verified.json")
gaps=prior["unresolved"]
short=b.module(h/"short-main")
u=short.u
ids=[int(n) for n,rows in gaps.items() if any(r["tag"]=="travel" for r in rows)]
assert len(ids)==45
levels=native_rows("Level",["Object","Territory","Type"])
out=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(ids):
    r=ops["IsAcceptEvent"]
    pops={a:i for a,i in tab.items() if a.startswith("POPRANGE")}
    areas={a:i for a,i in tab.items() if a.startswith("TERRITORYTYPE")}
    pcs=[i for i,x in enumerate(r) if x[3]=="BASE_ID_TERRITORY_TYPE"]
    for row in gaps[str(n)]:
        if row['tag']!='travel':continue
        seq=row["stage"]
        npc,=row["npcs"]
        level,origin=row["npcs"][npc][0]
        assert levels[level]==dict(Type=8,Object=int(npc),Territory=origin)
        listener,=[i for i,v in row["listeners"] if v==5020000]
        assert t[f"QuestListenerParams[{listener}].ActorSpawnSeq"]==seq
        marks={a:[i,levels[i]["Territory"]] for a,i in pops.items() if i in levels and levels[i]["Type"]==40}
        candidates=[i for i,z in marks.values() if z==areas["TERRITORYTYPE0"]]
        events=[i for i in pcs if any(x[3]==f"SEQ_{seq}" for x in r[max(0,i-3):i])]
        reasons=[]
        if len(events)!=1:reasons.append("dispatch")
        if len(candidates)!=1:reasons.append("marker")
        if len(areas)!=1 or len(pcs)>1:reasons.append("multiple")
        if areas["TERRITORYTYPE0"]==origin:reasons.append("same-area")
        if len(gaps[str(n)])>1:reasons.append("other-steps")
        out.append(dict(id=n,stage=seq,origin=origin,npc=int(npc),level=level,listener=listener,
            pcs=pcs,events=events,markers=marks,areas=areas,candidates=candidates,review=reasons,live=False,sha=digest))
assert len(out)==47
assert [r["candidates"] for r in out[:4]]==[[5851918],[5856605],[5858677],[5866506]]
assert out[0]["markers"]["POPRANGE1"]==[5851876,433]
table=["# 47 個移動候選段","","區域欄採 TERRITORYTYPE0。多區域或多次回呼時保持 OPEN，不能直接推進。","","|任務|段|來源區|監聽列|候選區|同區 Type 40|另待查|","|---|---|---|---|---|---|---|"]
for x in out:
    table.append("|"+"|".join(map(str,[x["id"],x["stage"],x["origin"],x["listener"],x["areas"]["TERRITORYTYPE0"],x["candidates"],", ".join(x["review"]) or "實機"]))+"|")
(here/"routes.md").write_text("\n".join(table)+"\n",encoding="utf8",newline="\n")
(here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
print(sum(not r["review"] for r in out),Counter(a for r in out for a in r["review"]))
