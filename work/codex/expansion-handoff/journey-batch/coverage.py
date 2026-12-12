"""Reconcile every primary duty quest once, keeping last-stage tests separate from whole routes."""
from collections import Counter, defaultdict
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent


def read(path):
    return json.loads(path.read_bytes())


def run():
    combined=read(HERE/"verified.json")
    names={p["directory"] for p in combined["suites"]}
    assert len(names)==16 and combined["checks"]==27194
    def results(d):
        assert d in names
        return read(WORK/d/"verified.json")["result"]
    primary=read(HAND/"duty-return/verified.json")["bindings"]
    old=results("expansion-handoff/duty-service")["paths"]
    events=defaultdict(list)
    for r,p in zip(primary,old,strict=True):
        assert (r["quest"],r["sequence"],r["cfc"])==(p["id"],p["Stage"],p["Cfc"])
        events[r["quest"]].append(dict(stage=r["sequence"],cfc=r["cfc"],area=r["area"] and r["area"]["territory"],r10Line=r["r10Line"]))
    assert len(events)==62 and len(primary)==73
    direct=Counter(p["id"] for p in results("expansion-handoff/duty-reward-quality")["paths"])
    assert len(direct)==42 and sum(direct.values())==74
    linked=defaultdict(list)
    for sub in ["expansion-handoff/contact-complete","expansion-handoff/contact-journey"]:
        for p in results(sub)["paths"]:
            assert p["stages"][0]==1 and p["stages"][-1]==255 and p["following"]==p["id"]+1
            linked[p["id"]].append(p["following"])
    assert len(linked)==6 and not set(linked)&set(direct)
    assert all(p["following"]==70285 for p in results("ew-base/70284-service")["paths"])
    linked[70284]=[70285]*4
    assert results("sb-base/68610-service")["next"]==68611
    linked[68610]=[68611]
    assert set(linked)&set(direct)=={70284}
    held={r["quest"] for r in read(HAND/"duty-receivers/verified.json")["open"]}
    assert held=={67170,68043,68848,69210,69934,69973,70213}
    held.add(69985)
    reasons={67176:"場景 21 和 24 同文",69190:"場景 37 未證實派送",70415:"場景 22 未證實派送",
             70000:"缺單人戰鬥結果",68089:"此組止於四人互動，另版已重播至 68498"}
    assert set(events)-set(linked)-set(direct)==held|set(reasons)
    supplemental=read(WORK/"sb-base/68089-replay/verified.json")
    assert supplemental["result"]["following"]==68498 and supplemental["live"] is False
    lines=["# 62 件主線任務的核對終點","",
           "21 份修補同時套入時，8 件由接取一路到下一站，41 件核對到交件，13 件尚未走完。這三組互斥。68089 的另一份重播單列。場景、勝利、選項、收據都是模擬輸入，所有實機結果 OPEN。","",
           "|資料片／站|任務|階段／CFC → 返區|R10 行|隔離重播到達點|","|---|---|---|---|---|"]
    out=[]
    excluded=[]
    for era,label in zip(("hw","sb","shb","ew","dt"),("蒼天","紅蓮","漆黑","曉月","黃金"),strict=True):
        main=[q for q in read(WORK/(era+"-base")/"quest-status.json") if q.get("group")=="main"]
        for q in sorted(main,key=lambda v:v["station"]):
            k=q["id"]
            stages=sorted(events.get(k,[]),key=lambda v:v["stage"])
            for d in q["duties"]:
                if not any(r["cfc"]==d["cfc"] for r in stages):
                    assert d["sequence"]==[]
                    excluded.append((k,d["cfc"]))
            if not stages:continue
            assert all(any(d["cfc"]==r["cfc"] and d.get("sequence",[d.get("seq")])==[r["stage"]] for d in q["duties"]) for r in stages)
            assert len({r["r10Line"] for r in stages})==1
            route="、".join(f'{r["stage"]}／{r["cfc"]} → {r["area"] or "直達 255"}' for r in stages)
            if k in linked:
                state="full"
                summary=f'接取至另接 {linked[k][0]}（{len(linked[k])} 條）'
            elif k in direct:
                state="end"
                summary=f'末段交件（{direct[k]} 條）'
            else:
                state="open"
                summary=reasons.get(k,"原標點為範圍，待另驗接收者" if k==68848 else "缺 255 受理及提示")
            lines.append(f'|{label}／{q["station"]}|{k} {q["name"]}|{route}|{stages[0]["r10Line"]}|{summary}|')
            out.append(dict(id=k,era=era,station=q["station"],name=q["name"],duties=stages,status=state,
                            detail=summary,live=False,next=linked[k][0] if k in linked else None))
    totals=Counter(x["status"] for x in out)
    assert totals==dict(full=8,end=41,open=13) and len({x["id"] for x in out})==62
    assert sorted(excluded)==[(68025,59),(68068,243),(68089,242)]
    lines.extend(["","紅蓮 68025／59、68068／243、68089／242 三筆沒有階段，不作勝利依據。[68089 另案](../../sb-base/68089-replay/STATUS.md)的重播不計入此表的八件。"])
    report=dict(base=combined["base"],live=False,totals=totals,rows=out,excluded=sorted(excluded))
    (HERE/"coverage.json").write_text(json.dumps(report,indent=1,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    (HERE/"coverage.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    print(totals)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
