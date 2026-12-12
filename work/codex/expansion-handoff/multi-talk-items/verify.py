"""Single offline suite. Invoke from the repository root with -B -X utf8."""
import json
from itertools import permutations
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from rules import Attempt, Receipt, TERMS, preview, propose
from evidence import HERE, collect


def exercise(q,r):
    values=tuple((x["scene"],x["npc"],x["level"],x["territory"],x["item"],x["early"],x["late"])
                 for x in r["items"])
    endpoint=(r["receiver"],r["level"],r["territory"])
    assert TERMS[q]==(r["seq"],values,endpoint,r["trade"],r["reward"],r["complete"])
    active=Attempt("test","one",f"offer-{q}",q)
    rows=[]
    pairs=[]
    for x in r["items"]:
        key=f'{q}-{x["npc"]}'
        talk=Receipt(active,key,"talk-ended",r["seq"],x["scene"],x["npc"],x["level"],x["territory"])
        issue=talk._replace(kind="issued",key=key+"-item",items=((x["item"],1),),reference=key)
        rows.extend([talk,issue])
        pairs.append((talk,issue))
    rows=tuple(rows)
    expected=tuple(sorted((x["item"],1) for x in r["items"]))
    trade=Receipt(active,"trade","event-trade-result-1",255,r["trade"],*endpoint,expected,active.acceptance)
    reward=Receipt(active,"reward","reward-confirmed",255,r["reward"],*endpoint,(),trade.key)
    finish=Receipt(active,"complete","completion-observed",255,r["complete"],*endpoint,(),reward.key)
    debit=trade._replace(key="debit",kind="debit-confirmed",reference=trade.key)
    events=(trade,reward,finish,debit)
    spent=frozenset()
    def check(a=active,s=255,proof=rows,tradeRows=events,used=spent,enabled=True):
        return propose(a,s,proof,tradeRows,used,enabled=enabled)
    negative=0
    def refuse(**kw):
        nonlocal negative
        assert check(**kw) is None,kw
        negative+=1
    assert propose(active,255,rows,events,spent) is None and preview(active,255,rows) is None
    refuse(enabled=1)
    refuse(s=r["seq"])
    refuse(a=active._replace(owner="different"))
    refuse(a=active._replace(character="different"))
    refuse(a=active._replace(acceptance="retaken"))
    refuse(a=active._replace(quest=67159))
    refuse(proof=())
    refuse(proof=rows[::2])
    refuse(proof=rows+rows[:2])
    refuse(tradeRows=events[:-1])
    refuse(tradeRows=events[::-1])
    refuse(used=frozenset({active.acceptance}))
    refuse(used=frozenset({debit.key}))
    for i,ev in enumerate(rows+events):
        for attr,value in (
            ("attempt",active._replace(acceptance="old")),
            ("key",""),("seq",ev.seq+1),("npc",ev.npc+1),("level",ev.level+1),
            ("territory",ev.territory+1),("scene",ev.scene+1),("accepted",False),("kind","UI8-only"),
            ("reference","different"),("items",((2000000,1),)),("items",((expected[0][0],True),))):
            altered=list(rows+events)
            altered[i]=ev._replace(**{attr:value})
            refuse(proof=tuple(altered[:-4]),tradeRows=tuple(altered[-4:]))
    for i in range(len(rows)):
        refuse(proof=rows[:i]+rows[i+1:])
    refuse(proof=(rows[0],rows[1]._replace(key=rows[0].key),*rows[2:]))
    refuse(proof=(rows[0],rows[1]._replace(items=rows[3].items),*rows[2:]))
    refuse(tradeRows=(trade._replace(items=expected[:-1]),reward,finish,debit))
    refuse(tradeRows=(trade,reward,finish,debit._replace(items=expected[:1]*len(expected))))
    if r["complete"]!=r["reward"]:
        refuse(tradeRows=(trade,reward,finish._replace(scene=r["reward"]),debit))
    projections={}
    for seq,field in ((r["seq"],"early"),(255,"late")):
        projections[seq]=preview(active,seq,rows,enabled=True)
        assert projections[seq]==tuple((x[field],x["item"],1) for x in r["items"])
        assert preview(active,seq,rows[::2],enabled=True) is None
    assert projections[255]!=projections[r["seq"]]
    assert {x["talk"] for x in r["items"]}&{x["late"] for x in r["items"]}
    orders=0
    for perm in permutations(pairs):
        plan=check(proof=tuple(entry for pair in perm for entry in pair))
        assert plan and plan.shown==projections[255]
        orders+=1
    assert spent==frozenset() and check()==plan
    refuse(used=plan.spent)
    refuse(used=plan.spent,tradeRows=(trade,reward,finish,debit._replace(key="again")))
    return dict(refusals=negative,receiptSetOrders=orders,projections=projections)


def main():
    if not __debug__:raise RuntimeError("Assertions must be enabled")
    groups=collect()
    proposals={k:exercise(k,v) for k,v in groups.items() if k in TERMS}
    assert set(proposals)=={67189,68816} and len(groups)==12
    summary=dict(quests=len(groups),people=sum(r["people"] for r in groups.values()),trades=len(proposals),
              items=sum(len(v.get("items",[])) for v in groups.values()),
              rejected=sum(v["refusals"] for v in proposals.values()),awards=0,enabled=False,live=False)
    payload=dict(base="a4bc1d55d4a2b278a35cfd16fd6b7c82b37490de",summary=summary,groups=groups,replay=proposals)
    (HERE/"verified.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    target="tools/multi-talk-items/rules.py"
    source=(HERE/"rules.py").read_text(encoding="utf8").splitlines()
    diff=[f"diff --git a/{target} b/{target}","new file mode 100644","--- /dev/null","+++ b/"+target,
          f"@@ -0,0 +1,{len(source)} @@",*["+"+x for x in source]]
    (HERE/"items.patch").write_text("\n".join(diff)+"\n",encoding="utf8",newline="\n")
    print(summary)


if __name__=="__main__":
    main()
