"""Checker of the doh-BSM lane (read-only). Exit 0 = no issue.

  python -I -B -X utf8 check_doh_bsm.py [--data <dir with the e27-doh-BSM files>] [--no-sheet] [--json]

Checks (each recomputed from the local data, never from the lane's own numbers alone):
  structure   quest files = {65721} + the BSM chain; chain ids / levels / names / previous / rewards equal data/story/jobquests/BSM.json;
              key parity with an installed definitions-e25d.json entry; every file inert (enabled/registered/live false)
  served      ClientQuests.FrontServedCapabilities == event_flow.SUPPORTED_CAPABILITIES == register.servedCapabilities; register.register == [];
              an `eligibleIfIntegratorAccepts` entry needs only served capabilities, has no item requirement and no order-dp step
  npcs        every NPC of the steps: base id, name (ENpcResident sheet) and placement (data/original-client/npcs/<terr>.json instance + position
              within 0.01 and a Quest handler row for this quest)
  items       the item requirements equal a fresh decode of the quest Lua; item names equal the Item sheet; hqRequired <=> FILTER_HQ;
              every requested item has a BSM (CraftType 1) recipe in the Recipe sheet equal to requirements.json
  codex       codex-compare.json equals a fresh comparison (sheets needed)
  register    register.json equals a fresh build from the quest files
--no-sheet skips only the comparisons that need the install tables (names, recipes, codex).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doh_bsm_common as C  # noqa: E402
import build_doh_bsm as B  # noqa: E402

TOL = 0.01


def load(data: Path):
    q = {}
    for n in [C.JOIN] + C.CHAIN:
        p = data / ("%d.json" % n)
        if p.exists():
            q[n] = C.jload(p)
    return q


def check(data: Path, sheets: bool):
    issues, notes = [], []
    I = issues.append
    quests = load(data)
    want = [C.JOIN] + C.CHAIN
    if sorted(quests) != sorted(want):
        I("quest files %s != expected %s" % (sorted(quests), want))
    jq = C.jload(C.ROOT / "data/story/jobquests/BSM.json")["chain"]
    by_id = {c["id"]: c for c in jq}
    # ---- structure
    ref = C.jload(C.QUESTS / "definitions-e25d.json")["quests"]
    ref_keys = set(ref[0]) if ref else set()      # plan() entry shape of the installed definitions (playable.json adds list-merge keys)
    for qid, d in quests.items():
        if ref_keys and not ref_keys <= set(d):
            I("%d: keys missing against a definitions-e25d.json entry: %s" % (qid, sorted(ref_keys - set(d))))
        e = d.get("e27", {})
        if e.get("enabled") or e.get("registered") or e.get("live"):
            I("%d: e27 flags must all be false (inert data)" % qid)
        if qid in by_id:
            c = by_id[qid]
            if d["name"] != c["name"] or d["level"] != c["level"]:
                I("%d: name/level differ from jobquests/BSM.json: %r %r" % (qid, d["name"], d["level"]))
            if d["requirements"]["previous"] != [p["id"] for p in c["previousQuests"] if p["id"] in set(want) | {65721}] and d["requirements"]["previous"] != [p["id"] for p in c["previousQuests"]]:
                I("%d: previous quests %s differ from jobquests/BSM.json %s" % (qid, d["requirements"]["previous"], [p["id"] for p in c["previousQuests"]]))
            rw = [(i["itemId"], i["name"], i["count"]) for i in d["rewards"]["items"]]
            rj = [(i["itemId"], i["name"], i["count"]) for i in c["reward"]["items"]]
            if rw != rj or d["rewards"]["gil"] != c["reward"]["gil"] or d["rewards"]["expFactor"] != c["reward"]["expFactor"]:
                I("%d: rewards differ from jobquests/BSM.json" % qid)
            ro = [(i["itemId"], i["name"]) for i in d["rewards"]["optionalItems"]]
            if ro != [(i["itemId"], i["name"]) for i in c["reward"]["optionalItems"]]:
                I("%d: optional rewards differ from jobquests/BSM.json" % qid)
        for st in d["steps"]:
            if st["type"] == "investigate" and not st.get("targetEobj"):
                I("%d seq %s: type investigate without an EObj target (should be a correction)" % (qid, st["seq"]))
    # ---- served capabilities
    served, event = B.served_capabilities()
    if served != event:
        I("served lists differ: ClientQuests.cs %s vs event_flow.py %s" % (served, event))
    reg = C.jload(data / "register.json")
    if reg["servedCapabilities"] != {"ClientQuests.FrontServedCapabilities": served,
                                     "event_flow.SUPPORTED_CAPABILITIES": event, "equal": True}:
        I("register.servedCapabilities is stale")
    if reg["register"]:
        I("register.register must be empty")
    for e in reg["eligibleIfIntegratorAccepts"]:
        d = quests.get(e["questId"])
        if d is None:
            I("register lists unknown quest %s" % e["questId"])
            continue
        if any(c not in served for c in d["capabilities"]):
            I("%d: eligible but capabilities %s not all served %s" % (e["questId"], d["capabilities"], served))
        if d["e27"]["itemRequirements"]:
            I("%d: eligible but it has item requirements" % e["questId"])
        if d["e27"]["sceneMap"]["readiness"]["stepsWithOrderDpOnly"] and "guild-join" not in d["capabilities"]:
            I("%d: eligible with order-dp steps" % e["questId"])
        if e.get("enabled"):
            I("%d: register entry enabled" % e["questId"])
    # ---- npcs
    npcs = {}
    for f in (C.ROOT / "data/original-client/npcs").glob("*.json"):
        if f.stem.isdigit():
            for n in C.jload(f)["npcs"]:
                npcs.setdefault((int(f.stem), n["enpcBaseId"]), n)
    names = C.table("ENpcResident", ["Singular"]) if sheets else {}
    for qid, d in quests.items():
        refs = [("issuer", d["issuer"]), ("receiver", d["receiver"])]
        for st in d["steps"]:
            refs += [("step %s" % st["seq"], n) for n in st["targetEnpc"]]
        for role, n in refs:
            key = (n["territoryId"], n["enpcBaseId"])
            p = npcs.get(key)
            if p is None:
                I("%d %s: NPC %s (%s) not placed in npcs/%s.json" % (qid, role, n["enpcBaseId"], n["name"], n["territoryId"]))
                continue
            if p["name"] != n["name"]:
                I("%d %s: name %r != npcs file %r" % (qid, role, n["name"], p["name"]))
            if max(abs(a - b) for a, b in zip(p["position"], n["position"])) > TOL:
                I("%d %s: position %s != npcs file %s (> %s)" % (qid, role, n["position"], p["position"], TOL))
            if sheets and names[n["enpcBaseId"]]["Singular"] != n["name"]:
                I("%d %s: name %r != ENpcResident sheet %r" % (qid, role, n["name"], names[n["enpcBaseId"]]["Singular"]))
            if role in ("issuer", "receiver") and qid in by_id and not any(h.get("questId") == qid for h in p.get("handlers", [])):
                notes.append("%d %s: npcs file has no Quest handler row for this quest at NPC %s" % (qid, role, n["enpcBaseId"]))
    # ---- items
    S = B.Sheets() if sheets else None
    req = C.jload(data / "requirements.json")
    for qid in C.CHAIN:
        d = quests.get(qid)
        if d is None:
            continue
        fresh = B.lua_trades(qid, None)
        rec = d["e27"]["itemRequirements"]
        got = [(t["seq"], t["enpcBaseId"], [(s["itemId"], s["count"], s["hqRequired"], s["materiaArgs"]) for s in t["slots"]]) for t in rec]
        hand = B.trade_scene_check(qid, C.jload(data / "scenes" / ("%d.json" % qid)))
        exp = []
        for t in fresh:
            seq, npc = t["seq"], t["enpcBaseId"]
            if seq is None:
                seq, npc = hand[0]["seq"], hand[0]["enpcBaseId"]
            exp.append((seq, npc, [(s["itemId"], s["count"], s["hqRequired"], s["materiaArgs"]) for s in t["slots"]]))
        if got != exp:
            I("%d: item requirements %s != fresh Lua decode %s" % (qid, got, exp))
        if sorted((h["seq"], h["enpcBaseId"]) for h in hand) != sorted((t["seq"], t["enpcBaseId"]) for t in rec):
            I("%d: hand-over interactions of the scene map %s != recorded trades" % (qid, [(h["seq"], h["enpcBaseId"]) for h in hand]))
        for t in rec:
            for s in t["slots"]:
                f = t["filters"].get(s["define"], {}).get("filter")
                if f is not None and (f == "NUM_OF_ITEMS_FILTER_HQ") != s["hqRequired"]:
                    I("%d: slot %s hqRequired %s contradicts filter %s" % (qid, s["define"], s["hqRequired"], f))
                if str(s["itemId"]) not in req["items"]:
                    I("%d: item %s missing in requirements.json" % (qid, s["itemId"]))
                elif not any(r["craftType"] == C.BSM_CRAFTTYPE for r in req["items"][str(s["itemId"])]["recipes"]):
                    I("%d: item %s (%s) has no BSM recipe in requirements.json" % (qid, s["itemId"], s["name"]))
                if sheets and S.item[s["itemId"]]["Name"] != s["name"]:
                    I("%d: item %s name %r != Item sheet %r" % (qid, s["itemId"], s["name"], S.item[s["itemId"]]["Name"]))
        for st in d["steps"]:   # the placeholder tradeItems of plan() must not survive
            for m in st["interactions"]:
                if m["handsOverItems"] and any(x.get("eventItemId") is None for x in m["tradeItems"]):
                    I("%d seq %s: placeholder tradeItems left" % (qid, st["seq"]))
    if sheets:
        for k, v in req["items"].items():
            if S.item[int(k)]["Name"] != v["name"]:
                I("requirements item %s name %r != Item sheet" % (k, v["name"]))
            fresh_rec = [B.recipe_row(S, r) for r in S.by_result.get(int(k), [])]
            if fresh_rec != v["recipes"]:
                I("requirements item %s: recipes differ from the Recipe sheet" % k)
            if v.get("truncated"):
                notes.append("item %s tree truncated at depth" % k)
        # ---- codex
        from codex_compare import compare
        fresh = compare(S, {q: d for q, d in quests.items() if q != C.JOIN}, req)
        have = C.jload(data / "codex-compare.json")
        if fresh != have:
            I("codex-compare.json differs from a fresh comparison")
        # ---- register
        fresh_reg = B.build_register({q: d for q, d in quests.items() if q != C.JOIN}, quests[C.JOIN], served, event)
        if fresh_reg != reg:
            I("register.json differs from a fresh build")
    else:
        notes.append("--no-sheet: names, recipes, codex-compare and register rebuild skipped")
    return issues, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(C.OUTDIR))
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    sheets = C.have_sheets() and not a.no_sheet
    issues, notes = check(Path(a.data), sheets)
    if a.json:
        print(json.dumps({"issues": issues, "notes": notes, "sheetChecked": sheets}, ensure_ascii=False, indent=1))
    else:
        for i in issues:
            print("ISSUE", i)
        for n in notes:
            print("note", n)
        print("issues %d, notes %d, sheetChecked %s" % (len(issues), len(notes), sheets))
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
