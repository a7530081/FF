"""One row per quest. Do not sum partial-path simulation results as completed quests."""
from collections import Counter,defaultdict
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent


def read(p):
    return json.loads(p.read_bytes())


def main():
    digest=read(HERE/"verified.json")
    def results(name):
        return read(HAND/name/"verified.json")["result"]["paths"]
    primary=read(HAND/"duty-return/verified.json")["bindings"]
    actors=read(HAND/"duty-objective-roles/verified.json")["rows"]
    talks={r["id"]:r for r in results("duty-talk-service")}
    pairs={r["id"] for r in results("duty-double")}
    reports=defaultdict(list)
    for r in results("duty-turn-in"):
        reports[r["id"]].append(r)
    grouped=defaultdict(list)
    for b,o,s in zip(primary,actors,results("duty-service"),strict=True):
        q=b["quest"]
        assert (q,b["sequence"],b["cfc"])==(s["id"],s["Stage"],s["Cfc"])==(o["binding"][0],o["binding"][1],o["cfc"])
        grouped[q].append(dict(stage=b["sequence"],cfc=b["cfc"],r10Line=b["r10Line"],
                              actorCandidate=bool(o["candidate"]),area=b["area"] and b["area"]["territory"]))
    assert set(reports)&set(talks)=={70284}
    assert set(reports)|set(talks)|{70000}==set(grouped)
    assert {q for q,rows in grouped.items() if len(rows)==2}==pairs|{70284}
    assert len(grouped)==62 and len(primary)==73
    assert sum(b["actorCandidate"] for rows in grouped.values() for b in rows)==26
    assert [x["following"] for x in results("../ew-base/70284-service")]==[70285]*4
    assert read(WORK/"sb-base/68610-service/verified.json")["result"]["next"]==68611
    lines=["# 62 個主線任務的副本重播範圍","",
           "每列一個任務，依資料片內站序排列。每場以「階段／CFC → 返區」顯示，直達 255 另列。星號表示另有末項與同一個體死亡的合成檢查。R10 欄為任務流程檔行號。所有實機狀態均 OPEN。","",
           "同一列的個別測試可以從不同階段開始。只有特別標出接取到下一站的兩列，在這一批從接取連續重播至領獎及接續。連續雙場可能另有獨立的末段驗證。","",
           "|版本／站|任務|階段／CFC → 返區|R10|本批證明到哪裡|",
           "|---|---|---|---|---|"]
    excluded=[]
    totals=Counter()
    for era,label in zip(("hw","sb","shb","ew","dt"),("蒼天","紅蓮","漆黑","曉月","黃金")):
        main=[q for q in read(WORK/(era+"-base")/"quest-status.json") if q.get("group")=="main"]
        for q in sorted(main,key=lambda x:x["station"]):
            k=q["id"]
            rows=sorted(grouped.get(k,[]),key=lambda x:x["stage"])
            for d in q["duties"]:
                if not any(x["cfc"]==d["cfc"] for x in rows):
                    assert d["sequence"]==[]
                    excluded.append((k,d["cfc"]))
            if not rows:continue
            assert all(any(d["cfc"]==r["cfc"] and d.get("sequence",[d.get("seq")])==[r["stage"]] for d in q["duties"]) for r in rows)
            assert len({r["r10Line"] for r in rows})==1
            route="、".join(f'{r["stage"]}／{r["cfc"]}{"＊" if r["actorCandidate"] else ""} → {r["area"] or "直達 255"}'
                          for r in rows)
            state="連續雙場，" if k in pairs else ""
            if k in reports:
                accepted=[x for x in reports[k] if x["paid"]]
                if accepted:
                    state+=f"單次領獎（{len(accepted)} 條）"
                    if accepted[0]["gain"]:state+=f'，風脈 {accepted[0]["wind"]}'
                    totals["paid"]+=1
                else:
                    state+="255 缺完整交件條件"
                    totals["heldReport"]+=1
            if k in talks:
                t=talks[k]
                if t["Candidate"]:
                    state+=f'交談至 {t["after"]}，待'+dict(finish="另交件",talk="再交談",area="返區",four="四人互動")[t["Kind"]]
                    totals["contact"]+=1
                else:
                    state+=f'留在 {t["before"]}，缺交談依據'
                    totals["heldContact"]+=1
            if k==70000:state="連續雙場，第 5 段另核對單人戰鬥入口"
            if k==70284:state="[接取至 70285，含四種選項](../../ew-base/70284-service/STATUS.md)"
            if k==68610:state="[接取至 68611，含跨區交件](../../sb-base/68610-service/STATUS.md)"
            lines.append(f'|{label}／{q["station"]}|{k} {q["name"]}|{route}|{rows[0]["r10Line"]}|{state}|')
    assert sorted(excluded)==[(68025,59),(68068,243),(68089,242)]
    assert totals==dict(paid=42,heldReport=7,contact=10,heldContact=3)
    assert len(lines)==70
    lines+=["","紅蓮另有 68025／59、68068／243、68089／242 三筆未指定階段的宣告，未拿來接受勝利。詳見[原生與 R10 的對應](../duty-return/matrix.md)。"]
    (HERE/"coverage.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    print(len(grouped),len(primary),totals,digest["checks"])


if __name__=="__main__":
    main()
