"""Checker for data/original-client/quests/e27-gap-data-5 (E27 patch lane gap-data-5).

Validates every per-quest definition and scene map of this folder against the local TC sheets
(BNpcName, Level, ENpcResident, EObjName, quest text sheets) and the decoded quest scripts (data/story/scenes).
Read-only.  Exit code 0 = all checks pass.

  python -I -B -X utf8 data/original-client/quests/e27-gap-data-5/check_gap_data_5.py [--root R] [--tables T] [--aku] [--self-test]
"""
from __future__ import annotations

import argparse
import copy
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_TABLES = "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"
AKU = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
RANK = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1, 'none': 0}
NEED_TYPES = ("accept", "talk", "report", "deliver-item", "accept-and-complete", "interact-eobj", "investigate", "quest-battle", "guild-join-dialogue")


class Ctx:
    def __init__(self, root: Path, tables: Path):
        self.root, self.tables = root, tables
        sys.path.insert(0, str(root / "tools/job_audit"))
        from local_excel import read_sheet  # noqa: E402
        self.read_sheet = read_sheet
        self.cache = {}

    def rows(self, sheet, ids):
        ids = set(ids)
        have = self.cache.setdefault(sheet, {})
        need = ids - set(have)
        if need:
            got = self.read_sheet(self.tables, sheet, row_ids=need).rows
            for i in need:
                have[i] = got.get(i)
        return {i: have[i] for i in ids}

    def story(self, q):
        return json.loads((self.root / ("data/story/scenes/%d.json" % q)).read_text("utf-8"))


def readiness(rec, inters):
    miss, weak = [], []
    for st in rec["steps"]:
        if st["type"] not in NEED_TYPES:
            continue
        ms = [m for m in inters if m["sequence"] == st["seq"] and m.get("completesStep")]
        if st["type"] == "quest-battle":
            ms = [m for m in inters if m.get("startsQuestBattle") or m.get("trigger") == "duty-entry"]
            if not ms:
                miss.append(st["seq"])
            elif max(RANK.get(m["confidence"], 0) for m in ms) < 2:
                weak.append(st["seq"])
            continue
        tg = set() if st["seq"] == 0 else ({t["enpcBaseId"] for t in st["targetEnpc"]} or ({t["eobjId"] for t in st["targetEobj"]} if st["type"] == "interact-eobj" else set()))
        have = {m["actor"]["id"] for m in ms}
        if not ms or (tg - have and st["seq"] != 0):
            miss.append(st["seq"])
        elif min(max(RANK.get(m["confidence"], 0) for m in ms if m["actor"]["id"] == a) for a in (have if st["seq"] == 0 else tg)) < 2:
            weak.append(st["seq"])
    return miss, weak


def near(a, b, tol=0.01):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def check_quest(cx: Ctx, q: int, rec: dict, smap: dict | None, errs: list):
    def bad(msg):
        errs.append("%d: %s" % (q, msg))
    if rec.get("questId") != q:
        bad("questId mismatch")
    nat = rec.get("nativeId")
    if not list(cx.tables.glob("quest/*/%s.exh" % nat)):
        bad("quest text sheet %s not found" % nat)
    sto = cx.story(q)
    if sto.get("nativeId") != nat:
        bad("decoded script nativeId %s != %s" % (sto.get("nativeId"), nat))
    scenes = {s["scene"]: s for s in sto["scenes"]}
    # kills
    kills = [(st["seq"], k) for st in rec["steps"] for k in st["kills"]]
    bn = cx.rows("BNpcName", {k["bnpcNameId"] for _, k in kills if k.get("bnpcNameId")})
    lv = cx.rows("Level", {k["eventEnemy"]["levelRow"] for _, k in kills if k.get("eventEnemy")}
                 | {p["levelRow"] for p in rec["e27"]["resolved"] if p.get("levelRow")}
                 | {rec[r]["levelRow"] for r in ("issuer", "receiver") if rec[r].get("levelRow")})
    for seq, k in kills:
        if k.get("bnpcNameId"):
            row = bn.get(k["bnpcNameId"])
            if row is None or row["Column0"] != k["name"]:
                bad("seq %d kill BNpcName %s name %r != sheet %r" % (seq, k["bnpcNameId"], k["name"], row and row["Column0"]))
        ev = k.get("eventEnemy")
        if ev:
            L = lv.get(ev["levelRow"])
            pl = ev["placement"]
            if L is None or L["Column5"] != k["bnpcBaseId"] or L["Column8"] != pl["territoryId"] or L["Column9"] != 9 or not near(pl["position"], [L["Column0"], L["Column1"], L["Column2"]]):
                bad("seq %d kill Level row %s does not match base %s / territory / position" % (seq, ev["levelRow"], k["bnpcBaseId"]))
    # resolved kill rows must equal the listener rows named in the record
    for r in rec["e27"]["resolved"]:
        if r["kind"] == "kill-name":
            if not any(k.get("eventEnemy", {}).get("levelRow") == r["levelRow"] and k.get("bnpcNameId") == r["bnpcNameId"] for s, k in kills if s == r["seq"]):
                bad("resolved %s not present in steps" % r["id"])
        if r["kind"].endswith("-placement"):
            L = lv.get(r["levelRow"])
            if L is None or L["Column5"] != r["actorId"] or L["Column8"] != r["territoryId"] or not near(r["position"], [L["Column0"], L["Column1"], L["Column2"]]):
                bad("placement %s Level row %s mismatch" % (r["id"], r["levelRow"]))
            sheet = "EObjName" if r["actorKind"] == "EObj" else "ENpcResident"
            nm = cx.rows(sheet, {r["actorId"]})[r["actorId"]]
            role = r["id"].split("-")[0]
            if nm is None or rec[role].get("name") != nm["Column0"]:
                bad("%s name %r != %s %r" % (role, rec[role].get("name"), sheet, nm and nm["Column0"]))
    for role in ("issuer", "receiver"):
        a = rec[role]
        if a.get("levelRow") and a["levelRow"] in lv:
            L = lv[a["levelRow"]]
            if L is None or L["Column5"] != a["enpcBaseId"] or L["Column8"] != a["territoryId"] or not near(a["position"], [L["Column0"], L["Column1"], L["Column2"]]):
                bad("%s Level row %s mismatch" % (role, a["levelRow"]))
    # interactions authored by this lane
    ids_n = {m["actorId"] for st in rec["steps"] for m in st["interactions"] if m.get("e27Basis") and m["actorId"] < 2000000}
    ids_e = {m["actorId"] for st in rec["steps"] for m in st["interactions"] if m.get("e27Basis") and m["actorId"] >= 2000000}
    en = cx.rows("ENpcResident", ids_n)
    en.update(cx.rows("EObjName", ids_e))
    qbdef = (sto["defines"].get("QUESTBATTLE0") or {}).get("value")
    for st in rec["steps"]:
        for m in st["interactions"]:
            if not m.get("e27Basis"):
                continue
            for p in m["playPlan"]:
                if p["scene"] not in scenes:
                    bad("seq %d actor %d scene %d not in the decoded script" % (st["seq"], m["actorId"], p["scene"]))
            row = en.get(m["actorId"])
            if row is not None and (m["actorName"] or "") != row["Column0"]:
                bad("seq %d actor %d name %r != sheet %r" % (st["seq"], m["actorId"], m["actorName"], row["Column0"]))
            sb = m.get("startsQuestBattle")
            if sb:
                if sb["questBattleId"] != qbdef or not any(any(x.get("method") == "YesNoQuestBattle" for x in scenes[p["scene"]]["steps"]) for p in m["playPlan"]):
                    bad("seq %d actor %d quest battle %s not prompted in its scenes (define %s)" % (st["seq"], m["actorId"], sb["questBattleId"], qbdef))
            for b in m["e27Basis"]:
                if b.startswith("INFERRED speaker key "):
                    key = b.split()[3]
                    sp = {x.get("speakerKey") for x in scenes[m["headScene"]]["steps"]}
                    if key not in sp:
                        bad("seq %d actor %d head scene %d has no speaker %s" % (st["seq"], m["actorId"], m["headScene"], key))
    # scene map
    if smap is not None:
        used = {}
        for m in smap["interactions"]:
            for s in m["scenes"]:
                if s["scene"] not in scenes:
                    bad("scene map scene %d missing in the script" % s["scene"])
                used.setdefault((m["sequence"], s["scene"]), []).append(m["actor"]["id"])
        for k, v in used.items():
            if len(v) > 1 and k[1] not in (0, 1):
                bad("scene map seq %d scene %d assigned to %s" % (k[0], k[1], v))
        miss, weak = readiness(rec, smap["interactions"])
        if [miss, weak] != [smap["readiness"]["stepsWithoutMapping"], smap["readiness"]["stepsWithOrderDpOnly"]]:
            bad("scene map readiness %s != recomputed %s" % (smap["readiness"], (miss, weak)))
        if rec["sceneMapFile"] != "e27-gap-data-5/scenes/%d.json" % q:
            bad("sceneMapFile does not point at this folder")
    if rec["e27"]["status"] not in ("held", "superseded") or rec["e27"].get("registrable"):
        bad("record must stay closed")


def check_aku(cx: Ctx, recs: dict, errs: list):
    want = {}
    for q, rec in recs.items():
        for r in rec["e27"]["resolved"]:
            for o in r.get("observations") or []:
                want[o["uuidPrefix"]] = (q, r["bnpcBaseId"], r["bnpcNameId"], r["territoryId"], r["position"], o["distanceM"])
    seen = set()
    with gzip.open(cx.root / AKU, "rt", encoding="utf-8") as f:
        for line in f:
            o = json.loads(line)
            u = (o.get("uuid") or "")[:16]
            if u in want:
                q, b, n, t, p, d = want[u]
                if str(b) != o["base_id"] or n != o["nid"] or t != o["zone_id"] or abs(math.dist(p, (o["x"], o["y"], o["z"])) - d) > 0.02:
                    errs.append("%d: AkuTrack %s does not match base %d name %d" % (q, u, b, n))
                seen.add(u)
    for u in set(want) - seen:
        errs.append("%d: AkuTrack observation %s not found" % (want[u][0], u))


def run(cx: Ctx, folder: Path, aku: bool, recs=None, smaps=None):
    errs = []
    reg = json.loads((folder / "register.json").read_text("utf-8"))
    if reg.get("enabled") or reg.get("registered") or reg.get("register"):
        errs.append("register.json must not register anything")
    if recs is None:
        recs, smaps = {}, {}
        for h in reg["held"]:
            q = h["questId"]
            recs[q] = json.loads((folder.parent / h["file"]).read_text("utf-8"))
            smaps[q] = json.loads((folder.parent / h["sceneMapFile"]).read_text("utf-8")) if h.get("sceneMapFile") else None
    for h in reg["held"]:
        if h["remainingGates"] != recs[h["questId"]]["gates"]:
            errs.append("%d: register remainingGates differ from the record" % h["questId"])
    st = cx.root / "work/codex/arr-base/quest-status.json"
    if st.exists():
        import re
        pat = re.compile(r"no scene mapping|no BNpcName|not placed|spawn group|placement|without", re.I)
        grp = sorted([e for e in json.loads(st.read_text("utf-8")) if e["status"] != "等實機" and pat.search(e.get("reason", ""))], key=lambda e: e["id"])
        sl = [e["id"] for i, e in enumerate(grp) if i % 6 == 4]
        if sl != reg["selection"]["slice"]:
            errs.append("selection slice differs from quest-status.json: %s" % sl)
        if sorted(set(sl) - {c["questId"] for c in reg["covered"]}) != sorted(recs):
            errs.append("held + covered != slice")
    for q, rec in sorted(recs.items()):
        check_quest(cx, q, rec, smaps.get(q), errs)
    if aku:
        check_aku(cx, recs, errs)
    return errs, recs, smaps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parents[3]))
    ap.add_argument("--tables", default=DEFAULT_TABLES)
    ap.add_argument("--folder", default=str(HERE))
    ap.add_argument("--aku", action="store_true", help="also rescan the AkuTrack observation file for the cited rows (slow)")
    ap.add_argument("--self-test", action="store_true", help="also run negative mutations that must fail")
    a = ap.parse_args()
    cx = Ctx(Path(a.root), Path(a.tables))
    errs, recs, smaps = run(cx, Path(a.folder), a.aku)
    for e in errs:
        print("FAIL", e)
    n = len(recs)
    print("checked %d records, %d scene maps: %s" % (n, sum(1 for v in smaps.values() if v), "OK" if not errs else "%d failure(s)" % len(errs)))
    if a.self_test:
        muts = []
        r1 = copy.deepcopy(recs)
        q = next(q for q, r in r1.items() if any(k.get("bnpcNameId") for s in r["steps"] for k in s["kills"]))
        k = next(k for s in r1[q]["steps"] for k in s["kills"] if k.get("bnpcNameId"))
        k["name"] = k["name"] + "X"
        muts.append(("kill name", r1, smaps))
        r2 = copy.deepcopy(recs)
        k = next(k for s in r2[q]["steps"] for k in s["kills"] if k.get("eventEnemy"))
        k["eventEnemy"]["levelRow"] += 1
        muts.append(("level row", r2, smaps))
        s3 = copy.deepcopy(smaps)
        q3 = next(q for q, s in s3.items() if s)
        s3[q3]["readiness"]["stepsWithoutMapping"] = [99]
        muts.append(("readiness", recs, s3))
        ok = True
        for label, rr, ss in muts:
            e2, _, _ = run(cx, Path(a.folder), False, rr, ss)
            print("self-test %-10s -> %s" % (label, "caught" if e2 else "MISSED"))
            ok = ok and bool(e2)
        if not ok:
            errs.append("self-test")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
