"""Map the exact pre-duty prerequisites and native objective markers for the 41 end-only routes."""
from collections import Counter
from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
sys.path.insert(0,str(HAND/"duty-batch"))
from verify import read,module


def run():
    audit=module(HAND/"quest-reward-quality-audit")
    book={k:q for k,(_,q) in audit.proposals().items()}
    rows=[r for r in read(HAND/"ten-journeys/verified.json")["quests"] if r["status"]=="end"]
    assert len(rows)==41
    ids={r["id"] for r in rows}
    follows={q:[k for k,item in book.items() if q in item["requirements"]["previous"]] for q in ids}
    assert all(len(follows[q])==1 for q in ids)
    selected=ids|{v[0] for v in follows.values()}
    cols={"IssuerStart","IssuerLocation","TargetEnd","ClassJobLevel[0]","ClassJobCategory0",
          "PreviousQuest[0]","PreviousQuest[1]","PreviousQuest[2]","PreviousQuestJoin"}
    tc=audit.u.native("Quest",selected,cols)
    markers={q["IssuerLocation"] for q in tc.values()}
    stages={}
    for r in rows:
        k=r["id"]
        stages[k]=[s for s in book[k]["steps"] if 0<s["seq"]<r["duties"][0]["stage"]]
        for s in stages[k]:
            markers.update(n for a in s["areaRows"] for n in a["rows"])
    levels=audit.u.native("Level",markers,{"Type","Territory","Object"})
    def issuer(k):
        v=book[k]
        n=tc[k]
        actor=v["issuer"]
        gate=v["requirements"]
        prior=[n[f"PreviousQuest[{i}]"] for i in range(3) if n[f"PreviousQuest[{i}]"]]
        assert prior==gate["previous"] and n["ClassJobCategory0"]==gate["categoryId"]
        assert actor["enpcBaseId"]==n["IssuerStart"] and n["ClassJobLevel[0]"]==v["level"]
        level=n["IssuerLocation"]
        loc=levels.get(level,{})
        exact=loc.get("Type")==8 and loc["Object"]==n["IssuerStart"]
        return dict(id=k,previous=prior,join=gate["previousJoin"],rawJoin=n["PreviousQuestJoin"],
                    actor=n["IssuerStart"],level=level,zone=loc.get("Territory"),direct=exact,
                    category=gate["categoryId"],minimum=v["level"],definitionHash=audit.links.digest(v))
    counts=Counter()
    prefix=Counter()
    out=[]
    lines=["# 41 件已驗交件的前置和前段","","依資料片內站序，括號列進入副本前的任務段數。比對對象和位置只能縮小候選，不能自動派送場景。","",
           "|站|任務|前置|入場前目標|首場 CFC|下一站|","|---|---|---|---|---|---|"]
    for r in rows:
        k=r["id"]
        start=issuer(k)
        after=issuer(follows[k][0])
        assert tc[k]["TargetEnd"]==book[k]["receiver"]["enpcBaseId"] and start["category"]==142
        trail=[]
        labels=[]
        for s in stages[k]:
            candidates=[(8,a["enpcBaseId"]) for a in s["targetEnpc"]]+[(45,a["eobjId"]) for a in s["targetEobj"]]
            points=[dict(id=v,**levels.get(v,{})) for a in s["areaRows"] for v in a["rows"]]
            matches=[p for p in points if (p.get("Type"),p.get("Object")) in candidates]
            if s["type"]=="unresolved":kind="未解"
            elif len(points)==len(candidates)==len(matches)==1 and s["type"] in ("talk","interact-eobj"):
                kind="角色" if s["type"]=="talk" else "物件"
            elif any(p.get("Type")==51 for p in points):kind="範圍"
            else:kind="另核"
            labels.append(kind)
            counts[kind]+=1
            trail.append(dict(stage=s["seq"],kind=s["type"],classification=kind,targets=candidates,
                         markers=points,matched=[p["id"] for p in matches],dispatch="OPEN"))
        if not labels:category="直接入場階段"
        elif all(t in ("角色","物件") for t in labels):category="逐段單一對應"
        else:category="有缺口"
        prefix[category]+=1
        out.append(dict(quest=k,station=r["station"],version=r["era"],start=start,stages=trail,category=category,
                        duties=r["duties"],next=after,live=False))
        seq="、".join(labels) or "接取即副本階段"
        lines.append(f'|{r["era"]} {r["station"]}|{k} {r["name"]}|{"、".join(map(str,start["previous"]))}|{seq}（{len(labels)}）|{r["duties"][0]["cfc"]}|{after["id"]}|')
    assert {r["quest"] for r in out if len(r["start"]["previous"])==2}=={68836,69913}
    assert {r["quest"] for r in out if not r["stages"]}=={70065,70427}
    assert levels[5857996]==dict(Type=51,Object=0,Territory=398)
    stats=dict(total=len(rows),steps=sum(counts.values()),classes=counts,first=prefix,exact=sum(r["start"]["direct"] for r in out),
               nextExact=sum(r["next"]["direct"] for r in out))
    report=dict(basis=read(HAND/"ten-journeys/verified.json")["base"],registered=False,live=False,stats=stats,quests=out)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    (HERE/"routes.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    print(stats)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
