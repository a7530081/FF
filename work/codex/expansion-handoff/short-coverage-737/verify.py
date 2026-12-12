"""唯讀比對 8579267 已提交的離線證據，輸出本目錄的 verified.json 與 starts.md。"""
from collections import Counter
from pathlib import Path
import json
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REV = "8579267"
H = "expansion-handoff/"
VERSIONS = {"hw": "蒼天", "sb": "紅蓮", "shb": "暗影", "ew": "曉月", "dt": "黃金"}
STATUSES = ("full", "end", "open")


def source(name):
    return subprocess.check_output(
        ["git", "show", f"{REV}:work/codex/{name}"], cwd=ROOT
    ).decode("utf-8-sig")


def read(path):
    return json.loads(source(path))


def verified(path):
    doc = read(path + "/verified.json")
    assert doc["live"] is False and doc.get("registered", False) is False
    return doc


def main():
    rows, eras, declared, unused = {}, {}, [], []
    for era in VERSIONS:
        folder = era + "-base/"
        route = read(folder + "routes/main.json")
        records = [q for q in read(folder + "quest-status.json") if q["group"] == "main"]
        ids = [q["id"] for q in records]
        assert ids == [q["id"] for q in route]
        assert [q["station"] for q in records] == list(range(1, len(ids)+1))
        assert len(ids) == len(set(ids)) and set(ids).isdisjoint(rows)
        eras[era] = set(ids)
        for q in records:
            key = q["id"]
            rows[key] = q
            for ref in q["duties"]:
                stages = [ref["seq"]] if "seq" in ref else ref["sequence"]
                if not stages:
                    unused.append((key, ref["cfc"]))
                declared.extend((key, seq, ref["cfc"]) for seq in stages)
    assert len(rows) == 737
    assert sorted(unused) == [(68025, 59), (68068, 243), (68089, 242)]
    scope = read(H + "duty-service/scope.json")
    expected = [(q["quest"], q["seq"], q["cfc"]) for q in scope]
    assert len(expected) == len(set(expected)) == 73
    assert sorted(declared) == sorted(expected)

    batch = verified(H + "forty-six-journeys")
    assert batch["synthetic"] and batch["totals"] == {"full": 46, "end": 5, "open": 11}
    baseline, fights, accepted = {}, [], {}
    for q in batch["quests"]:
        key = q["id"]
        assert key not in baseline and key in eras[q["era"]] and q["live"] is False
        assert (rows[key]["name"], rows[key]["station"]) == (q["name"], q["station"])
        assert q["status"] in STATUSES and len(q["duties"]) in (1, 2)
        baseline[key] = q["status"]
        fights.extend((key, ref["stage"], ref["cfc"]) for ref in q["duties"])
        if q["status"] == "full":
            assert key in rows[q["next"]]["previous"]
            accepted[key] = q["next"]
    assert Counter(baseline.values()) == batch["totals"]
    assert sorted(fights) == sorted(expected) and {k for k, _, _ in expected} == set(baseline)
    others = set(rows) - baseline.keys()
    assert len(others) == 675
    after_next = set(accepted.values()) & others

    assert len(set(accepted.values())) == 46 and len(after_next) == 43
    assert len(batch["suites"]) == 52 and batch["checks"] == 44814
    assert set(accepted.values()) - others == {67153, 67781, 69314}
    # 其餘站點只計具名的正證，不能從某個套件沒有列出推論沒有做過。
    mog = verified("hw-base/mog-dialogues")
    proof = mog["replay"]
    probe = source("hw-base/mog-dialogues/Probe.cs")
    assert mog["quest"] == 67159 and rows[67160]["previous"] == [67159]
    assert proof["netGil"] == 485 and proof["unlockedByRules"] == 67160
    assert sorted(proof["serviceRoute"]) == list(range(5)) and proof["cutsceneAssumed"] == 823
    assert all(s in probe for s in [
        "svc.QuestAccept(New(),id,take.Npc).Entry?.Seq==1",
        "svc.MogDialogueConfirmed(New(),movie,true).Entry?.Seq==255",
        "payment=svc.QuestComplete(op,id,finish.Npc,0)",
        "payment.Accepted && payment.Cleared && payment.Reward?.Gil==485",
        'rules.AcceptBlock(next,follow,"PLD",60,19)==null'])
    paid = {mog["quest"]}
    evidence = {"67159": {"from": "hw-base/mog-dialogues", "netGil": 485,
                         "assumed": 823, "eligibilityOnly": 67160}}
    for folder, ident, attempts, gil, tokens in [
        ("hw-base/67890-service", 67891, 2, 848,
         ["Quest:67891,Seq:255", "ack.Cleared && ack.Reward?.Gil==848", "secondPaid++"]),
        ("sb-base/68080-service", 68081, 20, 565,
         ["Quest=68081", "Accept(svc,next,after,255)", "ack.Cleared && ack.Reward?.Gil==565", "secondPaid++"]),
        ("dt-base/70446-service", 70446, 1, 1120,
         ["Quest:70446,Seq:255", "ok.Cleared && ok.Accepted && ok.Reward?.Gil==1120", "Gil==start+2463"])
    ]:
        src = verified(folder)
        counts = src["result"]
        assert src["synthetic"] and counts["secondPaid"] == counts["following"] == attempts
        assert accepted[ident-1] == ident and ident in after_next and ident not in paid
        program = source(folder+"/Probe.cs")
        assert all(v in program for v in tokens)
        if ident == 70446:
            assert counts["netGil"] == 2463 and src["added"] == {"checks": 43, "denied": 39}
            assert src["patches"][:-1] == verified("dt-base/70445-service")["patches"]
        else:
            assert next(s for s in batch["suites"] if s["directory"] == folder)["checks"] == counts["checks"]
        paid.add(ident)
        evidence[str(ident)] = dict(source=folder, secondPayments=attempts, gil=gil)
    assert paid == {67159,67891,68081,70446} and len(others - (paid | after_next)) == 631
    shorts = read(H + "short-main/verified.json")["rows"]
    short = {r["id"]:r for r in shorts}
    assert set(short) < others and len(short) == 16
    assert {k for k,v in short.items() if not v["callbackReads"]} == {67204,69298,70062}
    assert set(short) & after_next == paid - {67159}
    assert len(set(short) - paid) == 13
    talks = set(verified(H + "multi-talk-handoff")["result"]["tested"]) & others
    assert paid <= others and talks == {67159, 69928}
    assert not (talks & after_next)
    links2={67171:67172,67177:67178,67990:67997}
    suites=[]
    for directory,quests,counts in [
        ("hw-base/67171-service",[67171,67172],(336,256,8)),
        ("hw-base/67177-service",[67177,67178],(370,310,10)),
        ("hw-base/67185-service",[67185,67204],(120,108,2)),
        ("sb-base/short-main-service",[67984,67990,67997,68044],(1730,1262,45)),
        (H+"short-final-service",[69298,70062,70424],(945,630,21))
    ]:
        run=verified(directory)
        assert run["synthetic"] is True and run["registered"] is False
        result=run["result"]
        assert tuple(result[k] for k in ("checks","denied","paid"))==counts
        test=source(directory+"/Probe.cs")
        patch=source(run["patches"][-1])
        assert "enabled=false" in patch and "GetInventorySnapshot" in test and "Cleared" in test
        if 67997 in quests:
            assert result["missing"]==2 and sorted(result["pairs"])==[10*i+j for i in range(5) for j in range(4)]
            assert "67989,67996" in test and "(67990,i),(67997,j)" in test
        if 70062 in quests:assert result["run"]==21
        for key in quests:
            assert key in short and key not in paid and str(key) in test and str(key) in patch
            paid.add(key)
            evidence[str(key)]=dict(source=directory,gil=short[key]["gil"],next=links2.get(key))
        suites.append(dict(directory=directory,quests=quests,checks=counts[0],denied=counts[1],payments=counts[2]))
    assert set(short)==paid-{67159}
    through_next=set(links2)
    assert all(k in rows[v]["previous"] and v in paid for k,v in links2.items())
    prev=verified(H+"route-coverage-737")
    old={r["id"]:r["status"] for r in prev["rows"]}
    assert len(old)==737
    dispatch = verified(H + "final-dispatch")["groups"]
    quality = verified(H + "quest-reward-quality-audit")
    rewards = {"none": [], "items": [], "open": [q["id"] for q in quality["open"]]}
    for q in quality["rows"]:
        rewards[q["status"]].append(q["id"])
    for groups in (dispatch, rewards):
        assert sorted(k for group in groups.values() for k in group) == sorted(rows)

    def split(ids, groups):
        return {k: len(ids.intersection(group)) for k, group in groups.items()}

    def summary(ids):
        duty = ids.intersection(baseline)
        other = ids & others
        def counts(mapping):
            return {s: sum(mapping[k] == s for k in duty) for s in STATUSES}
        return {
            "stations": len(ids), "dutyQuests": len(duty),
            "encounters": sum(k in duty for k, _, _ in expected),
            "dutyProgress": counts(baseline),
            "otherStations": len(other),
            "otherAcceptToPayout": {"proven": len(other & paid), "unclassified": len(other - paid)},
            "otherThroughNext": {"proven": len(other & through_next),
                                 "unclassified": len(other - through_next)},
            "otherAsNext": len(other & after_next),
            "acceptedOnly":len(other & (after_next - paid)),
            "outsidePayoutAndNextEvidence":len(other - (paid | after_next)),
            "shortCases":len(other & set(short)),
            "otherFinalCallback": split(other, dispatch),
            "otherItemData": split(other, rewards),
        }

    total = summary(set(rows))
    by_era = {v: {"label": label, **summary(eras[v])} for v, label in VERSIONS.items()}
    assert [(r["stations"], r["dutyQuests"], r["encounters"]) for r in by_era.values()] == [
        (138, 13, 14), (162, 11, 12), (157, 13, 15), (155, 15, 18), (125, 10, 14)]
    assert total["otherFinalCallback"] == {"branch": 589, "fallthrough": 81, "absent": 5}
    assert total["otherItemData"] == {"none": 325, "items": 326, "open": 24}
    assert total["otherAcceptToPayout"] == {"proven":17, "unclassified":658}
    assert total["acceptedOnly"] == 40 and total["outsidePayoutAndNextEvidence"] == 618
    entries=[]
    links={y:x for x,y in {**accepted,**links2}.items()}
    for era in VERSIONS:
        for k in sorted(eras[era],key=lambda i:rows[i]["station"]):
            row=rows[k]
            group=baseline.get(k, "paid" if k in paid else "start" if k in after_next else "unclassified")
            entries.append(dict(era=era,id=k,name=row["name"],station=row["station"],status=group,
                            previous=row["previous"],acceptedIn=links.get(k),acceptedNext=accepted.get(k,links2.get(k)),
                            twoSteps=k in short,live=False))
    assert len(entries)==737
    assert Counter(x["status"] for x in entries)=={"full":46,"end":5,"open":11,"paid":17,"start":40,"unclassified":618}
    changed=[x["id"] for x in entries if x["status"]!=old[x["id"]]]
    assert len(changed)==13 and all(old[k]=="unclassified" and k in paid for k in changed)
    output=dict(added=suites,changed=changed,revision=REV,live=False,registered=False,versions=by_era,total=total,
                source=H+"forty-six-journeys/verified.json",short=sorted(set(short)-paid),
                otherPayout=evidence,withoutSequence=sorted(unused),rows=entries)
    (HERE/"verified.json").write_text(json.dumps(output,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    lines=["# 五版逐站核對","","每站只列一次，副本主線有多場仍計一站。其餘站的起始只計尚未核實本件領獎的接取。未分類只表示本次對照的資料不足。","",
           "|版本|全站|副本整段|副本末段|副本缺證|其餘已領|其餘起始|其餘未分類|",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for label,part in [(v["label"],v) for v in by_era.values()]+[("合計",total)]:
        fields=[part["stations"],*(part["dutyProgress"][s] for s in STATUSES),
                part["otherAcceptToPayout"]["proven"],part["acceptedOnly"],part["outsidePayoutAndNextEvidence"]]
        assert fields[0]==sum(fields[1:])
        lines.append("|"+label+"|"+"|".join(map(str,fields))+"|")
    lines+=["","## 副本主線之後已接取但尚無本件交件證據的 40 站","",
           "以合成條件走到接取為止。第 255 段分支與物品資料是獨立的靜態核對，不能據此結案。",
           "branch 為有交件分支，fallthrough 為回呼未分支，absent 為找不到該回呼。物品欄的 none 為無物品，items 為有資料，open 為待補。","","|版本|站|前一件|已受理|交件分支|物品資料|","|---|---:|---:|---|---|---|"]
    for x in entries:
        if x["status"]!="start":continue
        k=x["id"]
        stage=next(tag for tag,g in dispatch.items() if k in g)
        prize=next(tag for tag,g in rewards.items() if k in g)
        lines.append(f'|{VERSIONS[x["era"]]}|{x["station"]}|{x["acceptedIn"]}|{k} {x["name"]}|{stage}|{prize}|')
    (HERE/"starts.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    print(total)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
