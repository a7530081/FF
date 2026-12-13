#!/usr/bin/env python
"""E27 open-retainer checker (engineering check on DATA only; no client or server behaviour is claimed).

  python -I -B -X utf8 tools/original-client/e27-open-retainer/check_retainer_data.py [--tables DIR]

Structural checks always run on the committed data/original-client/e27-open-retainer/*.json.
Source checks (names verbatim against the TC sheets, committed files == rebuilt files) run when the tables folder exists.
Exit 0 = all pass.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_retainer_data as B   # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DATA = os.path.join(ROOT, "data", "original-client", "e27-open-retainer")
fails = []
REPO_FOR_LIST = [ROOT]
n = 0


def check(label, ok, extra=""):
    global n
    n += 1
    if not ok:
        fails.append(label + (" :: " + str(extra) if extra else ""))


def load(name):
    with open(os.path.join(DATA, name), encoding="utf8") as f:
        return json.load(f)


def structural():
    qd = load("retainer-unlock-quests.json")
    quests = {q["questId"]: q for q in qd["quests"]}
    check("three quests", sorted(quests) == [66968, 66969, 66970])
    names = {66968: "僱員大探險（格里達尼亞）", 66969: "僱員大探險（利姆薩・羅敏薩）", 66970: "僱員大探險（烏爾達哈）"}
    enemies = {66968: ("飢餓禿鷲", 2757), 66969: ("凶殘螳螂", 2755), 66970: ("狂熱土狗", 2756)}
    targets = {66968: 1000233, 66969: 1003275, 66970: 1001963}
    for qid, q in quests.items():
        check("name %d" % qid, q["name"] == names[qid], q["name"])
        check("level 17 %d" % qid, q["level"] == 17)
        check("no previous quest %d" % qid, q["previousQuests"] == [])
        check("mutually exclusive %d" % qid, sorted(q["questLock"]) == sorted(set(quests) - {qid}), q["questLock"])
        check("two enemies of the right BNpcName %d" % qid, len(q["enemies"]) == 2 and all((e["name"], e["bnpcNameId"]) == enemies[qid] for e in q["enemies"]))
        check("target is the city desk %d" % qid, q["target"]["enpcBaseId"] == targets[qid] and q["target"]["title"] == "僱員窗口")
        check("reward 探險幣 x6 + 418 gil %d" % qid, q["rewards"]["gil"] == 418 and q["rewards"]["items"] and q["rewards"]["items"][0]["itemId"] == 21072 and q["rewards"]["items"][0]["count"] == 6)
        check("UNLOCK_RETAINER 179 labelled INFERRED %d" % qid, q["unlock"]["instruction"] == "UNLOCK_RETAINER" and q["unlock"]["value"] == 179 and q["unlock"]["label"] == "INFERRED")
        check("eobj found %d" % qid, q["eobj"] is not None and q["eobj"]["eobjBaseId"] in (2004103, 2004104, 2004105))
        check("not listed %d" % qid, q["listed"] is False and "event-npc" in q["capabilitiesNeeded"] and "eobj-interact" in q["capabilitiesNeeded"])
    dd = load("retainer-desks.json")
    check("three desks", sorted(d["enpcBaseId"] for d in dd["desks"]) == [1000233, 1001963, 1003275])
    for d in dd["desks"]:
        check("desk %d carries CustomTalk 720905" % d["enpcBaseId"], any(h["kind"] == "CustomTalk" and h["handlerId"] == 720905 and h.get("label") == "CmnDefRetainerDesk_00009" for h in d["handlers"]))
        check("desk %d is standing" % d["enpcBaseId"], d["spawnPolicy"] == "standing")
    check("customtalk menu rows", [dd["customTalk"]["rows"][k]["text65"] for k in ("720905", "720906", "720907")] == ["管理僱員", "傳喚僱員", "解雇僱員"])
    it = {i["itemId"]: i["name"] for i in load("retainer-items.json")["items"]}
    check("bell item 7064 = 傳喚鈴", it.get(7064) == "傳喚鈴")
    check("venture coin 21072 = 探險幣", it.get(21072) == "探險幣")
    sh = load("retainer-venture-sheets.json")["sheets"]
    check("sheet row counts", sh["RetainerTask"]["rows"] == 1104 and sh["RetainerTaskNormal"]["rows"] == 972 and sh["RetainerTaskRandom"]["rows"] == 125, {k: v["rows"] for k, v in sh.items()})
    gaps = load("retainer-gaps.json")["gaps"]
    check("gap states are known words", all(g["state"] in ("MISSING", "STUB", "PARTLY", "TRIAL-ONLY") for g in gaps))
    check("every gap has evidence", all(g["evidence"] for g in gaps))
    reg = load("register.json")
    check("no active registry", reg.get("enabled") is False and reg.get("register") == [])
    check("only original proposals", sorted(x["questId"] for x in reg["dataReady"]) == list(B.QUESTS))
    check("register lists 3 data-ready quests, none playable", len(reg["dataReady"]) == 3 and all(x["waitsForFront"] for x in reg["dataReady"]))
    # never listed in the live catalog (read-only look at the main tree when it is there)
    pj = os.path.join(REPO_FOR_LIST[0], "data", "original-client", "quests", "playable.json")
    if os.path.exists(pj):
        with open(pj, encoding="utf8") as f:
            txt = f.read()
        check("quests absent from playable.json", not any(str(q) in txt for q in (66968, 66969, 66970)))


def sources(tables, repo):
    def rows(sheet):
        with open(os.path.join(tables, sheet + ".json"), encoding="utf8") as f:
            return {r[0]: r for r in json.load(f)["rows"]}
    quest, bnpc, enpc = rows("Quest"), rows("BNpcName"), rows("ENpcResident")
    qd = load("retainer-unlock-quests.json")
    for q in qd["quests"]:
        check("Quest.json name %d" % q["questId"], quest[q["questId"]][1] == q["name"], quest[q["questId"]][1])
        for e in q["enemies"]:
            check("BNpcName.json %d" % e["bnpcNameId"], bnpc[e["bnpcNameId"]][1] == e["name"])
        check("ENpcResident event npc %d" % q["eventNpc"]["enpcBaseId"], enpc[q["eventNpc"]["enpcBaseId"]][1] == q["eventNpc"]["name"])
        check("ENpcResident issuer %d" % q["issuer"]["enpcBaseId"], enpc[q["issuer"]["enpcBaseId"]][1] == q["issuer"]["name"])
        check("ENpcResident target %d" % q["target"]["enpcBaseId"], enpc[q["target"]["enpcBaseId"]][1] == q["target"]["name"])
    rebuilt = B.build_all(repo, tables)
    for name, doc in rebuilt.items():
        check("committed %s == rebuilt" % name, load(name) == doc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default=B.DEFAULT_TABLES)
    ap.add_argument("--structural-only", action="store_true")
    ap.add_argument("--repo", default=ROOT, help="repo root holding data/story and data/original-client (default: this tree)")
    a = ap.parse_args()
    REPO_FOR_LIST[0] = a.repo
    structural()
    if not a.structural_only:
        sources(a.tables, a.repo)
        mode = "structural+sources"
    else:
        mode = "structural only (explicit)"
    print("open-retainer check [%s]: %d checks, %d failed" % (mode, n, len(fails)))
    for f in fails:
        print("FAIL", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
