"""E27 blocker lane blk-exp-route: EXP route of the eight starting classes, Lv1-50, along the 2.0 main story + class/job quests.

Writes (lane only):
  stage/data/original-client/progression/e27-blk-exp-route/exp-route.json
  stage/data/original-client/progression/e27-blk-exp-route/check_exp_route.py   (copied from the lane copy)
Run:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/blk-exp-route/build_exp_route.py

What it does (details and labels in STATUS.md):
  * Route per class = home-city 2.0 MSQ route of data/original-client/quests/msq-arr.json up to 70058, plus the class chain (Lv1-30) and the
    job chain (Lv30-50) of data/original-client/quests/class-*.json. Every ExpFactor / ClassJobLevel[0] / PreviousQuest / ClassJobUnlock /
    ClassJobCategory0 value is re-read from the TC Quest sheet (the JSON files only give membership and order).
  * Simulation in the server's own units (career EXP, 100 x level per level, RunService.cs:828):
      quest  = round(floor(ExpFactor x ScaledQuestXP(Lq) x QuestExpModifier(Lq) / 100) x 100 Lp / ExpToNext(Lp))   ClientQuests.cs:271-275
      duty   = round(InstanceClearExp x 100 Lp / ExpToNext(Lp)), every clear                                       RunService.cs:228-241, DutyHost.cs:146-150
      kill   = round(expPerKillAtLevel(Lm) x MobExpFactor x clamp(1 + 0.1 (Lm - Lp), 0, 1.3))                       FieldMonsterHp.cs:81-89
  * Quests are taken greedily: any eligible class/job quest first, otherwise the next MSQ quest in route order. A gate = the next route
    quest (MSQ or class/job) needs a higher level than the player has and nothing else on the route is eligible.
  * At every gate: EXP supplied vs needed, deficit, and kills of the nearest field monsters (data/original-client/spawns/<territory>.json,
    ambient groups, tcName re-read from BNpcName) that close it, at the project factor x3 and at x1.
  * Remedy pass: the same walk, closing each gate with original systems in this order: class hunting log (MonsterNote), side quests
    (Quest sheet), repeat of an unlocked at-level duty (InstanceContent), then field kills. FATE and leve counts are listed with EXP OPEN.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LANE = Path(__file__).resolve().parent
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
STORY_SCHEMAS = ROOT / "state/test-work/story-schemas"
QSCHEMA = STORY_SCHEMAS / "04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
SCHEMA73 = ROOT / "work/world-evidence-pack/v2/research_completion/combat_stats/schema7_3"
OUT_DIR = LANE / "stage/data/original-client/progression/e27-blk-exp-route"
TOOL_DIR = LANE / "stage/tools/e27-blk-exp-route"
PROPOSED_CFC = (11, 13, 5)   # clear-exp rows proposed by this lane: 對龍城塞石衛塔, 山中戰線澤梅爾要塞, 毒霧洞窟黃金谷 (sheet values)
sys.path.insert(0, str(ROOT / "tools/job_audit"))
sys.path.insert(0, str(ROOT / "tools/story"))
from local_excel import read_sheet  # noqa: E402
import _msq_schema as S  # noqa: E402

CLASSES = {  # abbr -> (ClassJob id, class file, job abbr list in the order they are walked)
    "GLA": (1, "class-GLA-PLD.json", ["PLD"]), "PGL": (2, "class-PGL-MNK.json", ["MNK"]),
    "MRD": (3, "class-MRD-WAR.json", ["WAR"]), "LNC": (4, "class-LNC-DRG.json", ["DRG"]),
    "ARC": (5, "class-ARC-BRD.json", ["BRD"]), "CNJ": (6, "class-CNJ-WHM.json", ["WHM"]),
    "THM": (7, "class-THM-BLM.json", ["BLM"]), "ACN": (26, "class-ACN-SMN-SCH.json", ["SMN"]),
}
SCENARIOS = {"ACN+SCH": ("ACN", ["SMN", "SCH"])}   # extra: ACN walks both job chains (same level track)
END_QUEST = 70058
MAX_LEVEL = 50
STALL_KILLS = 20          # implementation_choice: a gate "stalls" when the best nearby field group needs more than 20 kills at x3
QUEST_FILES_Q = ["Name", "ExpFactor", "ClassJobLevel[0]", "JournalGenre", "Expansion", "IsRepeatable", "Festival", "GrandCompany",
                 "ClassJobCategory0", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]", "PreviousQuestJoin", "BeastTribe",
                 "InstanceContentUnlock", "DeliveryQuest", "ClassJobUnlock", "ClassJobRequired", "IssuerLocation"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_inputs():
    pg = read_sheet(EXD, "ParamGrow", SCHEMA73, row_ids=set(range(1, 61)))
    off = {c["offset"]: c["name"] for c in pg.columns}
    assert off[0] == "ExpToNext" and off[24] == "ScaledQuestXP" and off[38] == "QuestExpModifier" and off[16] == "HuntingLogExpReward", off
    param = {lv: {k: pg.rows[lv][k] for k in ("ExpToNext", "ScaledQuestXP", "QuestExpModifier", "HuntingLogExpReward")} for lv in range(1, 61)}
    Q = S.read(EXD, "Quest", QSCHEMA, want=set(QUEST_FILES_Q))
    cfc = S.read(EXD, "ContentFinderCondition", STORY_SCHEMAS / "ContentFinderCondition.yml",
                 want={"Name", "Content", "ContentLinkType", "ClassJobLevelRequired", "ClassJobLevelSync", "ContentType", "TerritoryType"})
    ic = S.read(EXD, "InstanceContent", STORY_SCHEMAS / "InstanceContent.yml",
                want={"InstanceClearExp", "FinalBossExp", "BossExp[0]", "BossExp[1]", "BossExp[2]", "BossExp[3]", "BossExp[4]"})
    cjc = read_sheet(EXD, "ClassJobCategory")
    mn = read_sheet(EXD, "MonsterNote")
    mnt = read_sheet(EXD, "MonsterNoteTarget")
    bn = read_sheet(EXD, "BNpcName")
    return param, Q, cfc, ic, cjc, mn, mnt, bn


def main():
    param, Q, cfc, ic, cjc, mn, mnt, bn = load_inputs()
    msq = json.load(open(ROOT / "data/original-client/quests/msq-arr.json", encoding="utf-8"))
    msq_q = {x["questId"]: x for x in msq["quests"]}
    v3 = json.load(open(ROOT / "data/original-client/monster-hp-v3.json", encoding="utf-8"))
    kill_table = {int(k): int(v) for k, v in v3["expPerKillAtLevel"].items()}
    server_clear = json.load(open(ROOT / "data/original-client/duties/clear-exp.json", encoding="utf-8"))["duties"]
    hosted = {int(p.stem[4:]) for p in (ROOT / "data/original-client/duties").glob("cfc-*.json")}   # a duty data file exists (INFERRED: hostable)
    fates = []
    for f in ("work/e27/lanes/fate-1/stage/data/original-client/e27-fate-1/fates.json", "work/e27/lanes/fate-2/stage/data/original-client/e27-fate-2/fates.json"):
        for x in json.load(open(ROOT / f, encoding="utf-8"))["fates"]:
            terr = x["territory"].get("id") or x["territory"].get("territoryType")
            fates.append({"fateId": x["fateId"], "name": x["name"], "territory": terr, "min": x["level"]["min"], "max": x["level"]["max"], "src": f})
    leves = json.load(open(ROOT / "work/e27/lanes/leve/stage/data/original-client/e27-leve/battle-leves.json", encoding="utf-8"))["leves"]

    # ---- spawn data (ambient groups only, as FieldWorld.OriginalSpawns.cs:47 reads them)
    spawns = {}
    for p in sorted((ROOT / "data/original-client/spawns").glob("[0-9]*.json")):
        d = json.load(open(p, encoding="utf-8"))
        t = d["territory"]["territoryType"]
        groups = []
        for g in d["ambient"]:
            nid = g["bnpcName"]["id"]["value"]
            groups.append({"groupKey": g["groupKey"], "bnpcNameId": nid, "tcName": g["bnpcName"]["tcName"]["value"],
                           "points": [(pt["level"], pt["position"]) for pt in g["points"]]})
        spawns[t] = {"placeName": d["territory"]["placeName"], "groups": groups}
    name_min_level = {}
    name_zone_level = {}
    for t, s in spawns.items():
        for g in s["groups"]:
            for lv, _ in g["points"]:
                k = (g["bnpcNameId"], t)
                if k not in name_zone_level or lv < name_zone_level[k]: name_zone_level[k] = lv
    for t, s in spawns.items():
        for g in s["groups"]:
            for lv, _ in g["points"]:
                k = g["bnpcNameId"]
                if k not in name_min_level or lv < name_min_level[k][0]:
                    name_min_level[k] = (lv, t)

    tt = S.read(EXD, "TerritoryType", STORY_SCHEMAS / "TerritoryType.yml", want={"PlaceNameRegion", "PlaceName"})
    region = {t: r["PlaceNameRegion"] for t, r in tt.items()}
    place_of = {t: r["PlaceName"] for t, r in tt.items()}

    # ---- unit rules
    def orig_quest(qid):
        r = Q[qid]; L = min(60, max(1, r["ClassJobLevel[0]"]))
        return r["ExpFactor"] * param[L]["ScaledQuestXP"] * param[L]["QuestExpModifier"] // 100

    def to_career(orig, lp):
        return int(round(orig * 100 * lp / param[lp]["ExpToNext"]))   # C# Math.Round default = banker's rounding, as Python round()

    def kill_career(lm, lp, factor):
        base = kill_table[min(max(lm, 1), max(kill_table))]
        return int(round(base * factor * min(1.3, max(0.0, 1 + 0.1 * (lm - lp)))))

    def includes(cat, class_id):
        return cjc.rows.get(cat, {}).get(f"Column{class_id + 1}") is True

    def prereqs(qid):
        r = Q[qid]
        pre = [r[f"PreviousQuest[{i}]"] for i in range(3) if r[f"PreviousQuest[{i}]"]]
        return pre, ("any" if r["PreviousQuestJoin"] == 2 else "all")

    def satisfied(qid, done):
        pre, join = prereqs(qid)
        if not pre: return True
        return any(p in done for p in pre) if join == "any" else all(p in done for p in pre)

    # duty EXP by InstanceContent id
    ic_to_cfc = {v["Content"]: k for k, v in cfc.items() if v["ContentLinkType"] == 1 and v["Content"]}

    def duty_exp_sheet(icid):
        r = ic[icid]; c = r["InstanceClearExp"]
        return c if c > 0 else r["FinalBossExp"] + sum(r[f"BossExp[{i}]"] for i in range(5))

    def duty_exp_server(icid):
        c = ic_to_cfc.get(icid)
        e = server_clear.get(str(c)) if c is not None else None
        if not e: return 0
        return e["clearExp"] if e["clearExp"] > 0 else e["finalBossExp"] + sum(e["bossExp"])

    def duty_exp(icid, mode):
        if mode == "sheet": return duty_exp_sheet(icid)
        o = duty_exp_server(icid)
        if mode == "proposed" and o == 0 and ic_to_cfc.get(icid) in PROPOSED_CFC: return duty_exp_sheet(icid)
        return o

    def quest_kills(qid):
        x = msq_q.get(qid)
        if not x: return 0
        n = 0
        for st in x["steps"]:
            if "kill" in st:   # same counting as work/e21/msq-exp/gap.py (INFERRED: count per target x targets)
                kc = st.get("killCountPerTarget")
                n += sum(int(c or 0) for c in kc) if isinstance(kc, list) else sum(kc.values()) if isinstance(kc, dict) else int(kc or 1) * max(1, len(st["kill"]))
        return n

    # ---- city of each class: the start-variant (ClassJobUnlock = class) issuer territory -> the MSQ route containing that territory early
    city_terr = {"uldah": None, "gridania": None, "limsa": None}
    for city, route in msq["routes"].items():
        city_terr[city] = [msq_q[q]["issuer"].get("territoryId") for q in route[:8]]

    # ---- hunting log entries per class (MonsterNote rows (index+1)*10000 + nn; ClassJob.MonsterNote = index)

    def hunting_log(class_id):
        out = []
        for nn in range(1, 51):
            rid = class_id * 10000 + nn   # INFERRED: row = ClassJob id x 10000 + entry; the checker asserts the row name starts with the ClassJob name
            r = mn.rows.get(rid)
            if not r: continue
            targets = []
            for i in range(4):
                t = r[f"Column{2 + i}"]
                if not t: continue
                tr = mnt.rows[t]
                nid = tr["Column1"]
                zones = [tr[f"Column{2 + z}"] for z in range(3) if tr[f"Column{2 + z}"]]   # MonsterNoteTarget.PlaceNameZone[0..2]
                terrs = [tt_ for tt_ in spawns if place_of.get(tt_) in zones]
                zl = sorted((name_zone_level[(nid, tt_)], tt_) for tt_ in terrs if (nid, tt_) in name_zone_level)
                lv = zl[0] if zl else name_min_level.get(nid)
                targets.append({"monsterNoteTarget": t, "bnpcNameId": nid, "name": bn.rows[nid]["Column0"] if nid in bn.rows else None,
                                "count": r[f"Column{6 + i}"], "placeNameZones": zones, "fieldMinLevel": lv[0] if lv else None,
                                "fieldTerritory": lv[1] if lv else None,
                                "levelBasis": "min point level in a spawn territory of the target's PlaceNameZone" if zl else ("min point level anywhere (no spawn in the target zones)" if lv else None)})
            ok = all(t["fieldMinLevel"] is not None for t in targets)
            out.append({"monsterNoteRow": rid, "name": r["Column0"], "rewardExp": r["Column1"], "targets": targets,
                        "availableFromLevel": max(t["fieldMinLevel"] for t in targets) if ok and targets else None,
                        "fieldPlaced": ok})
        return out

    # ---- side quests: ARR, not on any route/class file, not repeatable, no festival/GC/beast tribe/delivery, ExpFactor > 0, Lv1-50
    route_ids = set()
    for r in msq["routes"].values(): route_ids |= set(r)
    class_ids_all = set()
    for f in (ROOT / "data/original-client/quests").glob("class-*.json"):
        class_ids_all |= {x["questId"] for x in json.load(open(f, encoding="utf-8"))["quests"]}
    msq_genres = {Q[q]["JournalGenre"] for q in route_ids if q in Q and "主線" in (msq_q[q].get("journalCategory") or "")}
    side_all = [qid for qid, r in Q.items() if r["Expansion"] == 0 and qid not in route_ids and qid not in class_ids_all
                and not r["IsRepeatable"] and r["Festival"] == 0 and r["GrandCompany"] == 0 and r["BeastTribe"] == 0
                and r["DeliveryQuest"] == 0 and r["ExpFactor"] > 0 and 1 <= r["ClassJobLevel[0]"] <= MAX_LEVEL and r["Name"]
                and r["JournalGenre"] not in msq_genres and r["ClassJobRequired"] == 0]

    # ---- duties that can be repeated: unlocked by a done quest (Quest.InstanceContentUnlock) or already cleared on the route
    unlock_by = {}
    for qid, r in Q.items():
        if r["InstanceContentUnlock"] and r["Expansion"] == 0:
            unlock_by.setdefault(r["InstanceContentUnlock"], []).append(qid)

    def nearby(territory, position, lp, factor, need_level, exp_now):
        """Nearest ambient groups in the territory with a point level giving a useful EXP; kills to reach need_level (kill by kill)."""
        s = spawns.get(territory)
        if not s: return None
        rows = []
        for g in s["groups"]:
            best = None
            for lv, pos in g["points"]:
                if not (lp - 2 <= lv <= lp + 3): continue
                dist = math.dist([pos[0], pos[2]], [position[0], position[2]]) if position else None
                key = (abs(lv - (lp + 1)), dist if dist is not None else 0)
                if best is None or key < best[0]: best = (key, lv, dist)
            if best is None: continue
            lm = best[1]
            kills = {}
            for fac in (3.0, 1.0):
                lvl, e, n = lp, exp_now, 0
                while lvl < need_level and n < 100000:
                    e += kill_career(lm, lvl, fac); n += 1
                    while e >= 100 * lvl and lvl < MAX_LEVEL + 10: e -= 100 * lvl; lvl += 1
                kills["x%g" % fac] = n
            rows.append({"bnpcNameId": g["bnpcNameId"], "tcName": g["tcName"], "groupKey": g["groupKey"], "monsterLevel": lm,
                         "distanceM": round(best[2], 1) if best[2] is not None else None,
                         "careerExpPerKillAtGate": kill_career(lm, lp, factor), "killsToClose": kills})
        rows.sort(key=lambda r: (r["distanceM"] if r["distanceM"] is not None else 1e9, r["killsToClose"]["x3"]))
        return {"territory": territory, "placeName": s["placeName"], "groups": rows[:3]}

    out_classes = {}
    scen = [(c, CLASSES[c][2], c) for c in CLASSES] + [(v[0], v[1], k) for k, v in SCENARIOS.items()]
    for abbr, jobs, label in scen:
        class_id, cfile, _ = CLASSES[abbr]
        cd = json.load(open(ROOT / "data/original-client/quests" / cfile, encoding="utf-8"))
        cq = {x["questId"]: x for x in cd["quests"]}
        chain = [o for o in cd["order"] if o["role"] != "guild-join-prerequisite" and o["abbr"] in [abbr] + jobs]
        chain = [o for o in chain if Q[o["questId"]]["ClassJobUnlock"] in (0, class_id)]
        chain.sort(key=lambda o: (Q[o["questId"]]["ClassJobLevel[0]"], 0 if o["phase"] == "class" else 1))
        sv = [o["questId"] for o in chain if Q[o["questId"]]["ClassJobUnlock"] == class_id]
        # city: the MSQ route holding the start-class variant (ClassJobUnlock = class) of 冒險者入門
        city = [c for c, r in msq["routes"].items() if any(Q[q]["ClassJobUnlock"] == class_id for q in r)]
        assert len(city) == 1, (abbr, city)
        city = city[0]
        route = msq["routes"][city]
        route = route[:route.index(END_QUEST) + 1]
        skipped_route = [q for q in route if Q[q]["ClassJobUnlock"] not in (0, class_id)]
        route = [q for q in route if q not in skipped_route]
        class_seq = [o["questId"] for o in chain]
        phase_of = {o["questId"]: o["phase"] for o in chain}
        unreachable_prereqs = {}
        pool = set(route) | set(class_seq)
        for qid in pool:
            pre, join = prereqs(qid)
            outside = [p for p in pre if p not in pool]
            if outside and (join == "all" or all(p not in pool for p in pre)):
                unreachable_prereqs[qid] = outside
        hl = hunting_log(class_id)
        jobs_town = {"uldah": "烏爾達哈", "gridania": "格里達尼亞", "limsa": "利姆薩・羅敏薩"}[city]

        def option(system, lvl, e, need_level, factor, duty_mode, done, cleared_duties, used_hl, used_side, gate):
            """Close one gate with one system (or all, 'combined'; or none) from the given state; residual by field kills. Pure."""
            st = {"lvl": lvl, "e": e}
            usedHl, usedSide, duties, steps = set(), set(), [], []
            tot = {"hunting": 0, "side": 0, "dutyRepeat": 0, "fieldKills": 0, "fieldKillCount": 0}

            def add(c):
                st["e"] += c
                while st["lvl"] < 60 and st["e"] >= 100 * st["lvl"]: st["e"] -= 100 * st["lvl"]; st["lvl"] += 1

            def short(): return st["lvl"] < need_level
            if system in ("hunting-log", "combined"):
                for h in hl:
                    if not short(): break
                    if h["monsterNoteRow"] in used_hl or not h["fieldPlaced"] or h["availableFromLevel"] > st["lvl"]: continue
                    usedHl.add(h["monsterNoteRow"]); c0 = 0
                    for t in h["targets"]:
                        for _ in range(t["count"]):
                            c = kill_career(t["fieldMinLevel"], st["lvl"], factor); c0 += c; add(c)
                    c = to_career(h["rewardExp"], st["lvl"]); c0 += c; add(c); tot["hunting"] += c0
                    steps.append({"system": "hunting-log", "monsterNoteRow": h["monsterNoteRow"], "name": h["name"], "rewardExp": h["rewardExp"], "career": c0})
            if system in ("side-quests", "combined"):
                while short():
                    el = [q for q in side_all if q not in used_side and q not in usedSide and Q[q]["ClassJobLevel[0]"] <= st["lvl"]
                          and includes(Q[q]["ClassJobCategory0"], class_id) and Q[q]["ClassJobUnlock"] in (0, class_id)
                          and satisfied(q, done | used_side | usedSide)]
                    if not el: break
                    q = max(el, key=lambda q: (orig_quest(q), -q))
                    usedSide.add(q); c = to_career(orig_quest(q), st["lvl"]); add(c); tot["side"] += c
                    steps.append({"system": "side-quest", "questId": q, "name": Q[q]["Name"], "questLevel": Q[q]["ClassJobLevel[0]"], "originalExp": orig_quest(q), "career": c})
            if system in ("duty-repeat", "combined"):
                while short():
                    have = done | used_side | usedSide
                    av = []
                    for cid, cr in cfc.items():
                        if cr["ContentLinkType"] != 1 or cr["ContentType"] != 2 or not cr["Content"]: continue
                        if not (cr["ClassJobLevelRequired"] <= st["lvl"] <= cr["ClassJobLevelSync"]): continue
                        icid = cr["Content"]
                        o = duty_exp(icid, duty_mode)
                        if o <= 0: continue
                        if icid in cleared_duties or any(u in have for u in unlock_by.get(icid, [])):
                            av.append((o, cid, icid, None)); continue
                        # not unlocked yet: the unlock quest, if it is an eligible side quest now, is taken first (one more activity)
                        for u in unlock_by.get(icid, []):
                            if u in side_all and Q[u]["ClassJobLevel[0]"] <= st["lvl"] and includes(Q[u]["ClassJobCategory0"], class_id) and satisfied(u, have):
                                av.append((o, cid, icid, u)); break
                    if not av: break
                    o, cid, icid, u = max(av, key=lambda a: (a[0], a[3] is None, -a[1]))
                    if u is not None:
                        usedSide.add(u); c = to_career(orig_quest(u), st["lvl"]); add(c); tot["side"] += c
                        steps.append({"system": "side-quest", "questId": u, "name": Q[u]["Name"], "questLevel": Q[u]["ClassJobLevel[0]"],
                                      "originalExp": orig_quest(u), "career": c, "why": "unlocks %s" % cfc[cid]["Name"]})
                        if not short(): break
                    c = to_career(o, st["lvl"]); add(c); tot["dutyRepeat"] += c; duties.append(cid)
                    steps.append({"system": "duty-clear", "cfc": cid, "name": cfc[cid]["Name"], "dutyDataFile": cid in hosted,
                                  "serverPaysClearExp": str(cid) in server_clear, "originalExp": o, "career": c})
            n = 0
            grp = (gate.get("nearby") or {}).get("groups") or []
            lm = grp[0]["monsterLevel"] if grp else st["lvl"]
            while short():
                c = kill_career(lm, st["lvl"], factor); add(c); n += 1; tot["fieldKills"] += c
            tot["fieldKillCount"] = n
            if n: steps.append({"system": "field-kills", "monster": grp[0]["tcName"] if grp else None, "bnpcNameId": grp[0]["bnpcNameId"] if grp else None,
                                "monsterLevel": lm, "kills": n})
            return {"lvl": st["lvl"], "e": st["e"], "steps": steps, "usedHl": usedHl, "usedSide": usedSide, "duties": duties, "totals": tot,
                    "activities": len(usedHl) + len(usedSide) + len(duties), "residualKills": n, "dutyClears": len(duties)}

        def walk(remedy: bool, duty_mode: str, factor: float):
            lvl, e = 1, 0
            done, trace, gates = set(), [], []
            mi = 0; class_left = list(class_seq)
            used_hl, used_side, duty_repeats = set(), set(), []
            totals = {"quest": 0, "duty": 0, "questKills": 0, "hunting": 0, "side": 0, "dutyRepeat": 0, "fieldKills": 0, "fieldKillCount": 0}
            cleared_duties = set()
            last_terr, last_pos = None, None

            def add(c):
                nonlocal lvl, e
                e += c
                while lvl < 60 and e >= 100 * lvl: e -= 100 * lvl; lvl += 1

            def total_need(target):   # career EXP still needed to stand at `target`
                return sum(100 * l for l in range(lvl, target)) - e if target > lvl else 0

            def do_quest(qid, kind):
                nonlocal last_terr, last_pos
                lv_before = lvl
                kills = quest_kills(qid) if kind == "msq" else 0
                kc = 0
                L = Q[qid]["ClassJobLevel[0]"]
                for _ in range(kills):
                    c = kill_career(L, lvl, factor); kc += c; add(c)
                dc = 0; duties = []
                x = msq_q.get(qid) or cq.get(qid) or {}
                for inst in x.get("instances") or []:
                    icid = inst["instanceContentId"]
                    o = duty_exp(icid, duty_mode)
                    c = to_career(o, lvl) if o else 0; dc += c; add(c)
                    duties.append({"instanceContent": icid, "cfc": ic_to_cfc.get(icid), "name": inst.get("name"), "originalExp": o, "career": c})
                    cleared_duties.add(icid)
                o = orig_quest(qid); c = to_career(o, lvl); add(c)
                totals["quest"] += c; totals["duty"] += dc; totals["questKills"] += kc
                done.add(qid)
                iss = (x.get("issuer") or {})
                if iss.get("territoryId") in spawns: last_terr, last_pos = iss["territoryId"], iss.get("position")
                trace.append({"questId": qid, "name": Q[qid]["Name"], "kind": kind, "questLevel": L, "expFactor": Q[qid]["ExpFactor"],
                              "originalExp": o, "playerLevelAtTurnIn": lv_before, "careerExp": c, "questKills": kills, "questKillCareer": kc,
                              "duties": duties, "levelAfter": lvl, "expAfter": e})

            def eligible(qid):
                return Q[qid]["ClassJobLevel[0]"] <= lvl and satisfied(qid, done)

            while mi < len(route) and lvl < 60:
                nxt_class = next((q for q in class_left if eligible(q)), None)
                if nxt_class is not None:
                    class_left.remove(nxt_class); do_quest(nxt_class, phase_of[nxt_class]); continue
                q = route[mi]
                if eligible(q):
                    do_quest(q, "msq"); mi += 1; continue
                if not satisfied(q, done) and Q[q]["ClassJobLevel[0]"] <= lvl:
                    pending = [c for c in class_left if satisfied(c, done)]
                    if not pending:   # prerequisite outside the pool: record and treat as done
                        gates.append({"kind": "prerequisite-outside-route", "traceIndex": len(trace), "questId": q, "name": Q[q]["Name"], "prereqs": prereqs(q)[0]})
                        done.update(prereqs(q)[0]); continue
                # level gate
                cands = [(Q[q]["ClassJobLevel[0]"], q, "msq")] + [(Q[c]["ClassJobLevel[0]"], c, "class/job") for c in class_left if satisfied(c, done)]
                need_level, blocked, bkind = min(cands)
                if need_level > MAX_LEVEL and bkind != "msq":
                    need_level, blocked, bkind = cands[0]
                if lvl >= MAX_LEVEL and need_level > MAX_LEVEL: break
                x = msq_q.get(blocked) or cq.get(blocked) or {}
                iss = x.get("issuer") or {}
                cand_t = [(iss.get("territoryId"), iss.get("position"), "issuer of the blocked quest")]
                if last_terr: cand_t.append((last_terr, last_pos, "issuer territory of the last done route quest with field spawns"))
                reg = region.get(iss.get("territoryId")) or region.get(last_terr)
                cand_t += [(t, None, "same PlaceNameRegion %s as the blocked quest issuer territory (no position: distance not comparable)" % reg)
                           for t in sorted(spawns) if reg is not None and region.get(t) == reg]
                deficit = total_need(need_level)
                g = {"kind": "level", "traceIndex": len(trace), "atLevel": lvl, "expIntoLevel": e, "needLevel": need_level, "blockedQuest": blocked,
                     "blockedName": Q[blocked]["Name"], "blockedKind": bkind, "blockedIssuerTerritory": iss.get("territoryId"),
                     "deficitCareer": deficit,
                     "deficitOriginalApprox": round(deficit / (100 * lvl) * param[lvl]["ExpToNext"]),
                     "suppliedCareerSoFar": sum(t["careerExp"] + t["questKillCareer"] + sum(d["career"] for d in t["duties"]) for t in trace),
                     "neededCareerTotal": sum(100 * l for l in range(1, need_level))}
                g["nearby"] = None; terr = None
                seen = set()
                for t, pos, src in cand_t:
                    if t in seen or t not in spawns: continue
                    seen.add(t)
                    nb = nearby(t, pos, lvl, factor, need_level, e)
                    if nb and nb["groups"]:
                        nb["source"] = src; g["nearby"] = nb; terr = t; break
                best = min((r["killsToClose"]["x3"] for r in (g["nearby"] or {}).get("groups", [])), default=None)
                g["stall"] = best is None or best > STALL_KILLS
                g["fates"] = sorted({(f["fateId"], f["name"]) for f in fates if f["territory"] == terr and f["min"] <= lvl <= f["max"] + 2})
                g["fates"] = [{"fateId": a, "name": b} for a, b in g["fates"]][:8]
                g["leves"] = [{"leveId": l["leveId"], "name": l["name"], "classJobLevel": l["classJobLevel"]} for l in leves
                              if l["town"]["name"] == jobs_town and lvl - 4 <= l["classJobLevel"] <= lvl][:8]
                closing = []
                if remedy:
                    opts = {k: option(k, lvl, e, need_level, factor, duty_mode, done, cleared_duties, used_hl, used_side, g) for k in ("hunting-log", "side-quests", "duty-repeat", "combined")}
                    g["options"] = {k: {"activities": v["activities"], "residualKills": v["residualKills"], "dutyClears": v["dutyClears"], "closes": v["residualKills"] == 0} for k, v in opts.items()}
                    order = ("hunting-log", "side-quests", "duty-repeat", "combined")
                    closing_opts = [k for k in order if opts[k]["residualKills"] == 0 and opts[k]["activities"] > 0]
                    # implementation_choice: fewest activities among the options that close the gate without kills; else combined
                    pick = min(closing_opts, key=lambda k: (opts[k]["activities"], order.index(k))) if closing_opts else "combined"
                    o = opts[pick]
                    g["chosen"] = pick
                    lvl, e = o["lvl"], o["e"]
                    used_hl |= o["usedHl"]; used_side |= o["usedSide"]; duty_repeats.extend(o["duties"])
                    for k in ("hunting", "side", "dutyRepeat", "fieldKills", "fieldKillCount"): totals[k] += o["totals"][k]
                    closing = o["steps"]
                else:
                    o = option("none", lvl, e, need_level, factor, duty_mode, done, cleared_duties, used_hl, used_side, g)
                    lvl, e = o["lvl"], o["e"]
                    for k in ("fieldKills", "fieldKillCount"): totals[k] += o["totals"][k]
                    closing = o["steps"]
                g["closedBy"] = closing
                gates.append(g)
                assert lvl >= need_level
            return {"remedy": remedy, "dutyMode": duty_mode, "mobExpFactor": factor, "endLevel": lvl, "endExpIntoLevel": e, "totals": totals, "gates": gates, "trace": trace,
                    "huntingLogUsed": sorted(used_hl), "sideQuestsUsed": sorted(used_side), "dutyRepeats": duty_repeats,
                    "classQuestsNotDone": class_left, "msqDone": mi}

        runs = {}
        for mode in ("server", "proposed", "sheet"):
            runs[f"plain-{mode}"] = walk(False, mode, 3.0)
            runs[f"remedy-{mode}"] = walk(True, mode, 3.0)
        runs["plain-server-x1"] = walk(False, "server", 1.0)
        # quest-only level without any kills or duties, original units (sanity vs work/e21/msq-exp/msq-exp.json 'endLevel' 42)
        lvl, e = 1, 0
        for qid in route:
            e += orig_quest(qid)
            while lvl < 60 and e >= param[lvl]["ExpToNext"]: e -= param[lvl]["ExpToNext"]; lvl += 1
        def lv_gates(run): return [g for g in run["gates"] if g["kind"] == "level"]
        summary = []
        rs, rh, rp = lv_gates(runs["remedy-server"]), lv_gates(runs["remedy-sheet"]), lv_gates(runs["remedy-proposed"])
        for g in lv_gates(runs["plain-server"]):
            key = (g["atLevel"], g["needLevel"], g["blockedQuest"])
            ms = next((x for x in rs if (x["atLevel"], x["needLevel"], x["blockedQuest"]) == key), None)
            mh = next((x for x in rh if x["blockedQuest"] == g["blockedQuest"]), None)
            mp = next((x for x in rp if x["blockedQuest"] == g["blockedQuest"]), None)
            grp = (g["nearby"] or {}).get("groups") or []
            summary.append({"from": g["atLevel"], "to": g["needLevel"], "blockedQuest": g["blockedQuest"], "blockedName": g["blockedName"],
                            "blockedKind": g["blockedKind"], "deficitCareer": g["deficitCareer"], "deficitOriginalApprox": g["deficitOriginalApprox"],
                            "territory": (g["nearby"] or {}).get("territory"), "placeName": (g["nearby"] or {}).get("placeName"),
                            "nearest": [{"tcName": x["tcName"], "bnpcNameId": x["bnpcNameId"], "monsterLevel": x["monsterLevel"], "x3": x["killsToClose"]["x3"], "x1": x["killsToClose"]["x1"]} for x in grp],
                            "stall": g["stall"], "fates": len(g["fates"]), "leves": len(g["leves"]),
                            "remedyServer": ms and {"chosen": ms["chosen"], "options": ms["options"]},
                            "remedyProposed": mp and {"chosen": mp["chosen"], "options": mp["options"], "atLevel": mp["atLevel"]},
                            "remedySheetDuties": mh and {"chosen": mh["chosen"], "options": mh["options"], "atLevel": mh["atLevel"]}})
        out_classes[label] = {
            "gateSummary": summary,
            "class": abbr, "classJobId": class_id, "jobs": jobs, "city": city, "classFile": cfile,
            "routeQuests": len(route), "classJobQuests": len(class_seq), "skippedStartVariants": skipped_route,
            "unreachablePrerequisites": {str(k): v for k, v in sorted(unreachable_prereqs.items())},
            "msqOnlyOriginalUnitsEndLevel": lvl,
            "huntingLog": {"entries": len(hl), "fieldPlaced": sum(1 for h in hl if h["fieldPlaced"]), "rewardExpTotal": sum(h["rewardExp"] for h in hl),
                           "rows": hl},
            "runs": runs}

    side_info = {"count": len(side_all), "rule": "Expansion 0, not on an MSQ route or class file, IsRepeatable false, Festival/GrandCompany/BeastTribe/DeliveryQuest 0, "
                 "ExpFactor > 0, ClassJobLevel[0] 1-50, JournalGenre not an MSQ genre, ClassJobRequired 0; per walk also ClassJobCategory0 includes the class, "
                 "ClassJobUnlock 0 or the class, PreviousQuest satisfied by done quests"}
    inputs = {str(p.relative_to(ROOT)).replace("\\", "/") if str(p).startswith(str(ROOT)) else str(p): sha(p) for p in [
        ROOT / "data/original-client/quests/msq-arr.json", ROOT / "data/original-client/monster-hp-v3.json",
        ROOT / "data/original-client/duties/clear-exp.json", ROOT / "data/original-client/duties/index.json",
        ROOT / "work/e27/lanes/fate-1/stage/data/original-client/e27-fate-1/fates.json",
        ROOT / "work/e27/lanes/fate-2/stage/data/original-client/e27-fate-2/fates.json",
        ROOT / "work/e27/lanes/leve/stage/data/original-client/e27-leve/battle-leves.json", QSCHEMA,
        EXD / "Quest_65536_tc.exd", EXD / "ParamGrow_0.exd", EXD / "MonsterNote_10001_tc.exd", EXD / "MonsterNoteTarget_0.exd",
        EXD / "InstanceContent_0.exd", EXD / "ContentFinderCondition_0_tc.exd"] + sorted((ROOT / "data/original-client/spawns").glob("[0-9]*.json"))}
    doc = {
        "schema": "e27-blk-exp-route-v1",
        "generatedBy": "work/e27/lanes/blk-exp-route/build_exp_route.py",
        "status": "engineering data; nothing played. Kill counts use the project rule original-front-exp-v3 x MobExpFactor (implementation_choice), not an original value.",
        "rules": {
            "questExp": "original = floor(ExpFactor x ScaledQuestXP(Lq) x QuestExpModifier(Lq) / 100) (formula shape INFERRED, community datamining; anchors 65564 Lv4 = 1040 and 66057 Lv46 = 25300 asserted by the checker); career = round(original x 100 Lp / ExpToNext(Lp)) (MEASURED src/Reimagined.Runs/ClientQuests.cs:271-275)",
            "dutyExp": "every clear: round(clear x 100 Lp / ExpToNext(Lp)) (MEASURED src/Reimagined.OriginalFront/DutyHost.cs:147-150, src/Reimagined.Runs/RunService.cs:228-241). 'server' = only the CFCs in data/original-client/duties/clear-exp.json (6 rows; ClearExp is loaded only from that file, Program.cs:253 + DutyHost.cs:37-48, so others pay 0 today); 'proposed' = server + InstanceClearExp for CFC 11, 13, 5 (this lane's proposal); 'sheet' = InstanceContent.InstanceClearExp of every duty (T1)",
            "killExp": "career = round(expPerKillAtLevel(Lm) x MobExpFactor x clamp(1 + 0.1 (Lm - Lp), 0, 1.3)) (MEASURED src/Reimagined.Server/FieldMonsterHp.cs:81-89; factor default 3.0; table data/original-client/monster-hp-v3.json, implementation_choice). The server uses the level at field-run entry (FieldWorld.cs:1612); the walk uses the current level (INFERRED equivalent between level-ups). Original per-kill EXP: OPEN (no local table, work/lane-batch2-prep/out/hp-v3.md section 8)",
            "level": "career EXP to next = 100 x level (MEASURED src/Reimagined.Runs/RunService.cs:828, 838-846)",
            "questKills": "MSQ kill steps counted as in work/e21/msq-exp/gap.py (killCountPerTarget x targets), monster level = quest level (INFERRED)",
            "order": "greedy: an eligible class/job quest first, else the next MSQ quest in route order; a quest is eligible at ClassJobLevel[0] <= player level with PreviousQuest satisfied (PreviousQuestJoin 2 = any, else all) (INFERRED order; MEASURED values)",
            "startVariants": "a quest with ClassJobUnlock != 0 is taken only when it equals the class (route and class file); guild-join quests are not walked (the class is the start class)",
            "stall": f"gate stalls when the nearest suitable group needs more than {STALL_KILLS} kills at x3 (implementation_choice)",
            "nearby": "ambient groups of data/original-client/spawns/<territory>.json with a point level in [Lp-2, Lp+3]; ranked by distance from the blocked quest issuer; tcName re-read from BNpcName by the checker",
            "remedyChoice": "per gate four options are walked from the same state: hunting log only (MonsterNote rows in entry order, entry available at the highest field min level of its targets), side quests only (highest EXP first), duty clears only (an unlocked dungeon with ClassJobLevelRequired <= Lp <= ClassJobLevelSync, its unlock side quest taken first when eligible), and all three in that order; residual by field kills. Chosen = fewest activities among the options that close without kills, else combined (implementation_choice)",
        },
        "paramGrow": {str(l): param[l] for l in range(1, 61)},
        "killTable": {str(k): v for k, v in sorted(kill_table.items())},
        "sideQuests": side_info,
        "inputs": inputs,
        "classes": out_classes,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "exp-route.json", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    TOOL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LANE / "check_exp_route.py", TOOL_DIR / "check_exp_route.py")
    for label, c in out_classes.items():
        r = c["runs"]
        def gl(run): return sum(1 for g in run["gates"] if g["kind"] == "level")
        def st(run): return sum(1 for g in run["gates"] if g.get("stall"))
        print(f"{label:8} {c['city']:8} msq {c['routeQuests']} cls {c['classJobQuests']} | quest-only Lv{c['msqOnlyOriginalUnitsEndLevel']} | "
              f"plain-server gates {gl(r['plain-server'])} stalls {st(r['plain-server'])} fieldKills {r['plain-server']['totals']['fieldKills']} | "
              f"remedy-server HL {len(r['remedy-server']['huntingLogUsed'])} side {len(r['remedy-server']['sideQuestsUsed'])} duty {len(r['remedy-server']['dutyRepeats'])} | "
              f"end Lv{r['plain-server']['endLevel']}/{r['remedy-server']['endLevel']}")


if __name__ == "__main__":
    main()
