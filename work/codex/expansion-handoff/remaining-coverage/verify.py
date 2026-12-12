"""唯讀比對 9424bb3 已提交的離線證據，輸出本目錄的 verified.json。"""
from collections import Counter
from pathlib import Path
import json
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REV = "9424bb3633ab8ab3f3ac4fdb6c25f772f011b476"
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

    batch = verified(H + "sixteen-journeys")
    assert batch["synthetic"] and batch["totals"] == {"full": 16, "end": 35, "open": 11}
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
    before_next = set(accepted.values()) & others

    # 每個獨立套件多次結算仍只認一件任務。確認下一件有真實服務接取斷言。
    overlay = baseline.copy()
    extra = []
    for key, following, check_count, paid_field, runs, fragments in [
        (67205, 67692, 258, "payments", 2, [
            "TakeFinale(Op(),k,start,true,true).Entry?.Seq==1",
            "ack.Cleared && ack.Reward?.Gil==10000",
            "ack.Accepted && ack.Entry?.Quest==67692 && ack.Entry.Seq==1"]),
        (67768, 67769, 207, "paid", 3, [
            "TakeStar(Op(),k,take,true).Entry?.Seq==1",
            "ack.Cleared && ack.Reward?.Gil==4500",
            "TakeAfterStar(Op(),next,post,true,true).Entry?.Seq==1"]),
    ]:
        path = f"hw-base/{key}-service"
        doc = verified(path)
        code = source(path + "/Probe.cs")
        result = doc["result"]
        assert doc["synthetic"] and "stage-2-acceptance" in doc["open"]
        assert result["checks"] == check_count and result[paid_field] == result["following"] == runs
        assert all(s in code for s in fragments) and f"Quest={following}," in code
        assert overlay[key] == "end" and rows[following]["previous"] == [key]
        overlay[key] = "full"
        accepted[key] = following
        extra.append({"id": key, "next": following, "path": path, "base": doc["base"],
                      "checks": check_count, "paidAndFollowingRuns": runs, "open": doc["open"]})
    assert Counter(overlay.values()) == {"full": 18, "end": 33, "open": 11}
    after_next = set(accepted.values()) & others
    assert len(before_next) == 14 and after_next - before_next == {67692, 67769}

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
    talks = set(verified(H + "multi-talk-handoff")["result"]["tested"]) & others
    assert paid <= others and talks == {67159, 69928}
    assert not (talks & after_next)
    # 只表示上述來源沒證明 675 中任一件已從自身接取一路到另接下一件。
    through_next = set()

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
            "sixteenJourneys": counts(baseline), "withSeparateRuns": counts(overlay),
            "otherStations": len(other),
            "otherAcceptToPayout": {"proven": len(other & paid), "unclassified": len(other - paid)},
            "otherThroughNext": {"proven": len(other & through_next),
                                 "unclassified": len(other - through_next)},
            "otherAsNext": len(other & after_next),
            "otherFinalCallback": split(other, dispatch),
            "otherItemData": split(other, rewards),
        }

    total = summary(set(rows))
    by_era = {v: {"label": label, **summary(eras[v])} for v, label in VERSIONS.items()}
    assert [(r["stations"], r["dutyQuests"], r["encounters"]) for r in by_era.values()] == [
        (138, 13, 14), (162, 11, 12), (157, 13, 15), (155, 15, 18), (125, 10, 14)]
    assert total["otherFinalCallback"] == {"branch": 589, "fallthrough": 81, "absent": 5}
    assert total["otherItemData"] == {"none": 325, "items": 326, "open": 24}
    output = {
        "snapshot": REV, "live": False, "registered": False,
        "scope": "已列來源的合成重播及靜態證據。未分類不等於尚未實作，不能相加為全版剩餘工時。",
        "total": total, "versions": by_era,
        "duty": {
            "base": H + "sixteen-journeys/verified.json",
            "keys": "full 為合成接取至另接，end 只證末段，open 為該整合未解。兩筆補驗各自獨立。",
            "separateRuns": extra,
            "withSeparateRunsIds": {s: sorted(k for k, v in overlay.items() if v == s)
                                    for s in STATUSES},
            "noSequenceExcludedQuestCfc": sorted(unused)
        },
        "other": {
            "keys": "只認自身接取至領獎或另接的直接證據。下列標記可重疊，前站另接僅證本件起始。",
            "acceptToPayout": {"source": "hw-base/mog-dialogues", "id": 67159,
                               "assumedScene": 823, "netGil": 485, "eligibilityOnly": 67160},
            "asNextOfSixteen": sorted(before_next),
            "asNextOfSeparateRuns": sorted(after_next - before_next),
            "multiTalkHandoff": sorted(talks),
            "staticOnly": "final-dispatch 的 255 分支與 quest-reward-quality-audit 的物品資料不證明完成。",
            "noRegisteredCallbacks": sorted(others.intersection(dispatch["absent"])),
            "unresolvedItemData": sorted(others.intersection(rewards["open"])),
        }
    }
    (HERE / "verified.json").write_bytes((json.dumps(output, ensure_ascii=False, indent=2) + "\n").encode())
    print(total)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("驗證需要 Python 斷言")
    main()
