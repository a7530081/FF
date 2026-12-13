"""Checker for data/original-client/progression/e27-blk-exp-route/exp-route.json (lane blk-exp-route). Read-only.

Run (repo root):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e27-blk-exp-route/check_exp_route.py [--dir <folder holding exp-route.json>] [--root <repo root>]
  default --dir = <root>/data/original-client/progression/e27-blk-exp-route. Exit 1 on FAIL; changed inputs print STALE and exit 1.

Checks, against the installed TC sheets and the repo data (exit 1 on any failure):
  1. ParamGrow columns by byte offset (0 ExpToNext, 16 HuntingLogExpReward, 24 ScaledQuestXP, 38 QuestExpModifier) and every value in the file.
     Quest EXP formula anchors: 65564 (Lv4) = 1040 and 66057 (Lv46) = 25300 (published values, consolegameswiki, T3).
  2. Kill table = data/original-client/monster-hp-v3.json expPerKillAtLevel.
  3. Every walked quest: Name, ExpFactor and ClassJobLevel[0] re-read from the Quest sheet; originalExp recomputed; route membership and
     order against msq-arr.json and class-*.json; start variants (ClassJobUnlock) only of the class.
  4. Every duty EXP against InstanceContent (sheet mode) or duties/clear-exp.json (server mode); CFC name against ContentFinderCondition.
  5. Full replay of every run from the recorded events with an independent implementation of the three server rules
     (quest/duty conversion, kill EXP with the level clamp, 100 x level per level): level and EXP after each quest, and every gate closed.
  6. Every monster name (nearby groups, field-kill steps, hunting-log targets) verbatim from BNpcName by id; nearby groups exist in the
     spawn file with a point at the stated level; hunting-log rows: name starts with the ClassJob name, Reward = MonsterNote Column1.
  7. Side quests used: Quest sheet Name, level, Expansion 0, not repeatable, ExpFactor > 0.
  8. Input file hashes recorded in the file still match; a mismatch prints STALE (rebuild with work/e27/lanes/blk-exp-route/build_exp_route.py).
  9. Every nearby group's killsToClose (x3 and x1) recomputed kill by kill from the gate state; stall flag; gateSummary = plain-server gates.
 10. FATE names (Fate sheet Column0) and leve names (Leve sheet Column0) by id; hunting-log target levels against the spawn data of the
     target's PlaceNameZone territories (TerritoryType.PlaceName).
"""
from __future__ import annotations

import argparse
import os
import hashlib
import json
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=None)
ap.add_argument("--root", default=None)
a = ap.parse_args()


def find_root(p: Path) -> Path:
    for q in [p] + list(p.parents):
        if (q / "data/original-client/quests/msq-arr.json").exists() and (q / "tools/story/_msq_schema.py").exists():
            return q
    raise SystemExit("repo root not found; pass --root")


ROOT = Path(a.root).resolve() if a.root else find_root(Path(__file__).resolve().parent)
DIR = Path(a.dir).resolve() if a.dir else ROOT / "data/original-client/progression/e27-blk-exp-route"
TC = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
SS = ROOT / "state/test-work/story-schemas"
sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.path.insert(0, str(ROOT / "tools/story"))
from local_excel import read_sheet  # noqa: E402
import _msq_schema as S  # noqa: E402

FAIL: list[str] = []
N = {"checks": 0}


def ok(cond, msg):
    N["checks"] += 1
    if not cond:
        FAIL.append(msg)


doc = json.load(open(DIR / "exp-route.json", encoding="utf-8"))

# The input inventory cannot request arbitrary files, even inside the repository.
FIELDS = {134, 135, 137, 138, 139, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156, 180}
REPO_FILES = {
    "data/original-client/quests/msq-arr.json", "data/original-client/monster-hp-v3.json",
    "data/original-client/duties/clear-exp.json", "data/original-client/duties/index.json",
    "work/e27/lanes/fate-1/stage/data/original-client/e27-fate-1/fates.json",
    "work/e27/lanes/fate-2/stage/data/original-client/e27-fate-2/fates.json",
    "work/e27/lanes/leve/stage/data/original-client/e27-leve/battle-leves.json",
    "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
} | {f"data/original-client/spawns/{t}.json" for t in FIELDS}
SHEET_FILES = {"Quest_65536_tc.exd", "ParamGrow_0.exd", "MonsterNote_10001_tc.exd",
               "MonsterNoteTarget_0.exd", "InstanceContent_0.exd", "ContentFinderCondition_0_tc.exd"}
inputs = {name: ROOT / name for name in REPO_FILES}
inputs.update({"exd/" + name: EXD / name for name in SHEET_FILES})
if set(doc["inputs"]) != set(inputs):
    raise SystemExit("FAIL unexpected or missing input keys")
for rel, path in sorted(inputs.items()):
    if (path.resolve() != path or not path.is_file()
            or hashlib.sha256(path.read_bytes()).hexdigest() != doc["inputs"][rel]):
        print("STALE", rel)
        raise SystemExit(1)

# 1 ParamGrow
pg = read_sheet(EXD, "ParamGrow", ROOT / "work/world-evidence-pack/v2/research_completion/combat_stats/schema7_3", row_ids=set(range(1, 61)))
off = {c["offset"]: c["name"] for c in pg.columns}
ok((off.get(0), off.get(16), off.get(24), off.get(38)) == ("ExpToNext", "HuntingLogExpReward", "ScaledQuestXP", "QuestExpModifier"), f"ParamGrow offsets {off}")
P = {}
for lv in range(1, 61):
    row = {c["name"]: pg.rows[lv][c["name"]] for c in pg.columns if c["offset"] in (0, 16, 24, 38)}
    P[lv] = row
    ok(doc["paramGrow"][str(lv)] == row, f"ParamGrow row {lv} differs")
Q = S.read(EXD, "Quest", SS / "04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
           want={"Name", "ExpFactor", "ClassJobLevel[0]", "Expansion", "IsRepeatable", "ClassJobUnlock"})


def orig(qid):
    L = min(60, max(1, Q[qid]["ClassJobLevel[0]"]))
    return Q[qid]["ExpFactor"] * P[L]["ScaledQuestXP"] * P[L]["QuestExpModifier"] // 100


ok(orig(65564) == 1040, f"anchor 65564 = {orig(65564)} (published 1040)")
ok(orig(66057) == 25300, f"anchor 66057 = {orig(66057)} (published 25300)")

# 2 kill table
v3 = json.load(open(ROOT / "data/original-client/monster-hp-v3.json", encoding="utf-8"))
KT = {int(k): int(v) for k, v in v3["expPerKillAtLevel"].items()}
ok({int(k): v for k, v in doc["killTable"].items()} == KT, "kill table differs from monster-hp-v3.json")


def career_of(o, lp):  # ClientQuests.cs:275 / RunService.cs:237: Math.Round(o * CareerToNext(Lp) / ExpToNext(Lp)), banker's rounding
    return int(round(o * 100 * lp / P[lp]["ExpToNext"]))


def kill(lm, lp, f):  # FieldMonsterHp.cs:82
    return int(round(KT[min(max(lm, 1), max(KT))] * f * min(1.3, max(0.0, 1 + 0.1 * (lm - lp)))))


# sheets for 4/6/7
cfc = S.read(EXD, "ContentFinderCondition", SS / "ContentFinderCondition.yml", want={"Name", "Content", "ContentLinkType"})
ic = S.read(EXD, "InstanceContent", SS / "InstanceContent.yml",
            want={"InstanceClearExp", "FinalBossExp", "BossExp[0]", "BossExp[1]", "BossExp[2]", "BossExp[3]", "BossExp[4]"})
srv = json.load(open(ROOT / "data/original-client/duties/clear-exp.json", encoding="utf-8"))["duties"]
ic2cfc = {v["Content"]: k for k, v in cfc.items() if v["ContentLinkType"] == 1 and v["Content"]}


def duty_sheet(i):
    r = ic[i]
    return r["InstanceClearExp"] if r["InstanceClearExp"] > 0 else r["FinalBossExp"] + sum(r[f"BossExp[{k}]"] for k in range(5))


def duty_server(i):
    e = srv.get(str(ic2cfc.get(i)))
    if not e: return 0
    return e["clearExp"] if e["clearExp"] > 0 else e["finalBossExp"] + sum(e["bossExp"])


PROPOSED = (11, 13, 5)


def duty(i, mode):
    if mode == "sheet": return duty_sheet(i)
    o = duty_server(i)
    return duty_sheet(i) if mode == "proposed" and o == 0 and ic2cfc.get(i) in PROPOSED else o


fate_sheet = read_sheet(EXD, "Fate")
leve_sheet = read_sheet(EXD, "Leve")
tts = S.read(EXD, "TerritoryType", SS / "TerritoryType.yml", want={"PlaceName"})


bn = read_sheet(EXD, "BNpcName")
mn = read_sheet(EXD, "MonsterNote")
cj = read_sheet(EXD, "ClassJob", row_ids=set(range(0, 30)))
msq = json.load(open(ROOT / "data/original-client/quests/msq-arr.json", encoding="utf-8"))
spawn_cache = {}


def spawn(t):
    if type(t) is not int or t not in FIELDS:
        raise SystemExit("FAIL unexpected spawn field")
    if t not in spawn_cache:
        spawn_cache[t] = json.load(open(ROOT / f"data/original-client/spawns/{t}.json", encoding="utf-8"))
    return spawn_cache[t]


def name_ok(nid, name, where):
    ok(nid in bn.rows and bn.rows[nid]["Column0"] == name, f"{where}: BNpcName {nid} is {bn.rows.get(nid, {}).get('Column0')!r}, file has {name!r}")


for label, c in doc["classes"].items():
    cid = c["classJobId"]
    if c["classFile"] not in {"class-GLA-PLD.json", "class-PGL-MNK.json", "class-MRD-WAR.json", "class-LNC-DRG.json",
                              "class-ARC-BRD.json", "class-CNJ-WHM.json", "class-THM-BLM.json", "class-ACN-SMN-SCH.json"}:
        raise SystemExit("FAIL unexpected class file")
    class_file = ROOT / "data/original-client/quests" / c["classFile"]
    if class_file.resolve() != class_file:
        raise SystemExit("FAIL redirected class file")
    cfile = json.loads(class_file.read_bytes())
    cls_ids = {o["questId"] for o in cfile["order"]}
    route = msq["routes"][c["city"]]
    route = route[:route.index(70058) + 1]
    # hunting log rows
    cname = cj.rows[cid]["Column0"]
    for h in c["huntingLog"]["rows"]:
        r = mn.rows.get(h["monsterNoteRow"])
        ok(r is not None and r["Column0"] == h["name"] and h["name"].startswith(cname) and r["Column1"] == h["rewardExp"],
           f"{label} hunting log {h['monsterNoteRow']} {h['name']} vs sheet {r and (r['Column0'], r['Column1'])} / ClassJob {cname}")
        for t in h["targets"]:
            name_ok(t["bnpcNameId"], t["name"], f"{label} HL {h['monsterNoteRow']}")
            if t["fieldMinLevel"] is not None:
                lv = [p["level"] for g in spawn(t["fieldTerritory"])["ambient"] if g["bnpcName"]["id"]["value"] == t["bnpcNameId"] for p in g["points"]]
                ok(lv and min(lv) == t["fieldMinLevel"], f"{label} HL {h['monsterNoteRow']} target {t['bnpcNameId']} level {t['fieldMinLevel']} vs spawns/{t['fieldTerritory']} {min(lv) if lv else None}")
                if t["levelBasis"].startswith("min point level in a spawn territory"):
                    ok(tts[t["fieldTerritory"]]["PlaceName"] in t["placeNameZones"], f"{label} HL {h['monsterNoteRow']} territory {t['fieldTerritory']} not in zones {t['placeNameZones']}")
    hl = {h["monsterNoteRow"]: h for h in c["huntingLog"]["rows"]}
    for rname, run in c["runs"].items():
        f = run["mobExpFactor"]; mode = run["dutyMode"]
        st = {"l": 1, "e": 0}

        def add(x):
            st["e"] += x
            while st["l"] < 60 and st["e"] >= 100 * st["l"]:
                st["e"] -= 100 * st["l"]; st["l"] += 1

        gates_at = {}
        for g in run["gates"]:
            gates_at.setdefault(g["traceIndex"], []).append(g)
        pos_route = 0
        for i in range(len(run["trace"]) + 1):
            for g in gates_at.get(i, []):
                if g["kind"] != "level": continue
                ok((g["atLevel"], g["expIntoLevel"]) == (st["l"], st["e"]), f"{label} {rname} gate before {g['blockedQuest']}: state {st} vs {g['atLevel']}/{g['expIntoLevel']}")
                need = sum(100 * x for x in range(st["l"], g["needLevel"])) - st["e"]
                ok(need == g["deficitCareer"], f"{label} {rname} gate {g['blockedQuest']} deficit {g['deficitCareer']} vs {need}")
                ok(Q[g["blockedQuest"]]["ClassJobLevel[0]"] == g["needLevel"] or g["blockedKind"] == "msq", f"{label} gate level {g['blockedQuest']}")
                nb = g.get("nearby")
                for fz in g["fates"]:
                    ok(fate_sheet.rows.get(fz["fateId"], {}).get("Column0") == fz["name"], f"{label} FATE {fz['fateId']} name {fz['name']!r}")
                for lz in g["leves"]:
                    ok(leve_sheet.rows.get(lz["leveId"], {}).get("Column0") == lz["name"], f"{label} leve {lz['leveId']} name {lz['name']!r}")
                best = None
                if nb:
                    sp = spawn(nb["territory"])
                    for x in nb["groups"]:
                        for fac, key in ((3.0, "x3"), (1.0, "x1")):
                            l2, e2, n2 = st["l"], st["e"], 0
                            while l2 < g["needLevel"]:
                                e2 += kill(x["monsterLevel"], l2, fac); n2 += 1
                                while e2 >= 100 * l2: e2 -= 100 * l2; l2 += 1
                            ok(n2 == x["killsToClose"][key], f"{label} {rname} gate {g['blockedQuest']} {x['tcName']} {key} kills {x['killsToClose'][key]} vs {n2}")
                        ok(st["l"] - 2 <= x["monsterLevel"] <= st["l"] + 3, f"{label} nearby level band")
                        best = x["killsToClose"]["x3"] if best is None else min(best, x["killsToClose"]["x3"])
                        name_ok(x["bnpcNameId"], x["tcName"], f"{label} {rname} nearby")
                        grp = [y for y in sp["ambient"] if y["groupKey"] == x["groupKey"]]
                        ok(len(grp) == 1 and grp[0]["bnpcName"]["id"]["value"] == x["bnpcNameId"] and any(p["level"] == x["monsterLevel"] for p in grp[0]["points"]),
                           f"{label} nearby group {x['groupKey']} Lv{x['monsterLevel']} not in spawns/{nb['territory']}.json")
                for s in g["closedBy"]:
                    if s["system"] == "hunting-log":
                        h = hl[s["monsterNoteRow"]]; c0 = 0
                        for t in h["targets"]:
                            for _ in range(t["count"]):
                                k = kill(t["fieldMinLevel"], st["l"], f); c0 += k; add(k)
                        k = career_of(h["rewardExp"], st["l"]); c0 += k; add(k)
                        ok(c0 == s["career"], f"{label} {rname} HL {s['monsterNoteRow']} career {s['career']} vs {c0}")
                    elif s["system"] == "side-quest":
                        q = s["questId"]; r = Q[q]
                        ok(r["Name"] == s["name"] and r["ClassJobLevel[0]"] == s["questLevel"] and r["Expansion"] == 0 and not r["IsRepeatable"]
                           and r["ExpFactor"] > 0 and r["ClassJobUnlock"] in (0, cid) and q not in route and q not in cls_ids, f"{label} side quest {q}")
                        k = career_of(orig(q), st["l"]); ok(k == s["career"], f"{label} {rname} side {q} career {s['career']} vs {k}"); add(k)
                    elif s["system"] == "duty-clear":
                        icid = cfc[s["cfc"]]["Content"]
                        o = duty(icid, mode)
                        ok(o == s["originalExp"] and cfc[s["cfc"]]["Name"] == s["name"], f"{label} duty clear {s['cfc']}")
                        k = career_of(o, st["l"]); ok(k == s["career"], f"{label} duty career {s['cfc']}"); add(k)
                    elif s["system"] == "field-kills":
                        if s["bnpcNameId"] is not None: name_ok(s["bnpcNameId"], s["monster"], f"{label} {rname} field kills")
                        for _ in range(s["kills"]): add(kill(s["monsterLevel"], st["l"], f))
                    else:
                        ok(False, f"unknown step {s['system']}")
                ok(st["l"] >= g["needLevel"], f"{label} {rname} gate {g['blockedQuest']} not closed: Lv{st['l']} < {g['needLevel']}")
                ok(g["stall"] == (best is None or best > 20), f"{label} {rname} gate {g['blockedQuest']} stall flag")
            if i == len(run["trace"]): break
            t = run["trace"][i]; q = t["questId"]; r = Q[q]
            ok(r["Name"] == t["name"] and r["ExpFactor"] == t["expFactor"] and r["ClassJobLevel[0]"] == t["questLevel"], f"{label} {q} sheet values")
            ok(r["ClassJobUnlock"] in (0, cid), f"{label} {q} start variant of another class")
            if t["kind"] == "msq":
                ok(q in route and route.index(q) >= pos_route, f"{label} {q} MSQ order"); pos_route = route.index(q)
            else:
                ok(q in cls_ids, f"{label} {q} not in {c['classFile']}")
            ok(t["playerLevelAtTurnIn"] == st["l"] and Q[q]["ClassJobLevel[0]"] <= st["l"], f"{label} {rname} {q} taken at Lv{st['l']} below quest level")
            kc = 0
            for _ in range(t["questKills"]):
                k = kill(t["questLevel"], st["l"], f); kc += k; add(k)
            ok(kc == t["questKillCareer"], f"{label} {rname} {q} quest-kill career")
            for d in t["duties"]:
                o = duty(d["instanceContent"], mode)
                ok(o == d["originalExp"], f"{label} {rname} {q} duty {d['instanceContent']} EXP {d['originalExp']} vs {o}")
                k = career_of(o, st["l"]) if o else 0; ok(k == d["career"], f"{label} duty career"); add(k)
            o = orig(q); ok(o == t["originalExp"], f"{label} {q} originalExp")
            k = career_of(o, st["l"]); ok(k == t["careerExp"], f"{label} {rname} {q} career {t['careerExp']} vs {k}"); add(k)
            ok((st["l"], st["e"]) == (t["levelAfter"], t["expAfter"]), f"{label} {rname} {q} after: {st} vs {t['levelAfter']}/{t['expAfter']}")
        ok((st["l"], st["e"]) == (run["endLevel"], run["endExpIntoLevel"]), f"{label} {rname} end state")
        ok(run["msqDone"] == len([q for q in route if Q[q]["ClassJobUnlock"] in (0, cid)]), f"{label} {rname} MSQ not finished")

for label, c in doc["classes"].items():
    pg_ = [g for g in c["runs"]["plain-server"]["gates"] if g["kind"] == "level"]
    ok(len(pg_) == len(c["gateSummary"]), f"{label} gateSummary length")
    for g, sm in zip(pg_, c["gateSummary"]):
        grp = (g["nearby"] or {}).get("groups") or []
        ok((sm["from"], sm["to"], sm["blockedQuest"], sm["deficitCareer"], sm["stall"]) == (g["atLevel"], g["needLevel"], g["blockedQuest"], g["deficitCareer"], g["stall"])
           and [(n["bnpcNameId"], n["x3"], n["x1"]) for n in sm["nearest"]] == [(x["bnpcNameId"], x["killsToClose"]["x3"], x["killsToClose"]["x1"]) for x in grp],
           f"{label} gateSummary {sm['blockedQuest']} differs from plain-server")
        for key, rn in (("remedyServer", "remedy-server"), ("remedyProposed", "remedy-proposed"), ("remedySheetDuties", "remedy-sheet")):
            if sm.get(key):
                m = [x for x in c["runs"][rn]["gates"] if x["kind"] == "level" and x["blockedQuest"] == sm["blockedQuest"] and x.get("chosen") == sm[key]["chosen"]]
                ok(m, f"{label} gateSummary {key} {sm['blockedQuest']} not in {rn}")

if FAIL:
    print("\n".join("FAIL " + x for x in FAIL[:80]))
    print(f"{len(FAIL)} failures in {N['checks']} checks")
    sys.exit(1)
print(f"OK: {N['checks']} checks, {len(doc['classes'])} class walks, {sum(len(c['runs']) for c in doc['classes'].values())} runs")
