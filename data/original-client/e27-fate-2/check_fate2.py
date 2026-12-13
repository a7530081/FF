"""Checker for data/original-client/e27-fate-2/fates.json (lane fate-2). Stdlib only, read-only.

Run from the repo root:  python -I -B -X utf8 data/original-client/e27-fate-2/check_fate2.py
Re-reads the sources named in fates.json (when present) and verifies every claim that is MEASURED.
Exit 0 = ok, 1 = problems. Engineering check of data only; nothing here was seen in the client.
"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TERR = {140: "w1f1", 141: "w1f2", 145: "w1f3", 146: "w1f4", 147: "w1f5", 155: "r1f1", 156: "l1f1"}


def sheet(path):
    rows = {}
    for line in gzip.open(path, "rt", encoding="utf8"):
        r = json.loads(line)
        rows[r["row_id"]] = r["values"]
    return rows


def main():
    doc = json.load(open(os.path.join(HERE, "fates.json"), encoding="utf8"))
    reg = json.load(open(os.path.join(HERE, "register.json"), encoding="utf8"))
    bad = []

    def need(c, msg):
        if not c:
            bad.append(msg)

    F = doc["fates"]
    need(reg.get("enabled") is False and reg.get("openFates") == [], "register must be disabled with no open fates")
    need(len(F) == doc["counts"]["entries"], "count mismatch")
    need(len({e["fateId"] for e in F}) == len(F), "duplicate fateId")
    for e in F:
        need(sorted(e["sharedRangeWithFateIds"]) == sorted(x["fateId"] for x in F if x["position"]["rangeInstanceId"] == e["position"]["rangeInstanceId"] and x["fateId"] != e["fateId"]), "%d sharedRange list" % e["fateId"])
    for e in F:
        i = e["fateId"]
        need(e["territory"]["territoryType"] in TERR and TERR[e["territory"]["territoryType"]] == e["territory"]["bg"], "%d territory" % i)
        need(e["open"] is False, "%d must stay closed" % i)
        need(e["rewards"]["exp"] == "OPEN" and e["objectives"]["goalCount"] == "OPEN", "%d must not invent rewards/goals" % i)
        need(bool(e["name"]) or e.get("excluded"), "%d empty name not excluded" % i)
        need(e["level"]["min"] <= e["level"]["max"], "%d level range" % i)
        need(all(c == c for c in e["position"]["centre"]) and e["position"]["radiusM"] > 0, "%d range geometry" % i)
        g = e["monsterBinding"]["grade"]
        need(g in "ABMC", "%d grade" % i)
        if g in "AB":
            need(any(m["pointsWithinTwiceRadius"] == len(m["points"]) for m in e["monsters"]), "%d grade %s without near monsters" % (i, g))
        if g == "A":
            need(any(m["corroboratedByMappy"] for m in e["monsters"]), "%d grade A without corroboration" % i)
        for m in e["monsters"]:
            need(bool(m["tcName"]), "%d monster %d has empty BNpcName text" % (i, m["bnpcNameId"]))
    src = doc["sources"]
    audit = "work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/"
    if src["fateSheet"]["path"] != audit + "fate_tc.jsonl.gz" or src["bnpcName"]["path"] != audit + "bnpcname_tc.jsonl.gz":
        raise ValueError("unexpected sheet path")
    if set(src["planevent"]["files"]) != set(TERR.values()):
        raise ValueError("unexpected territory set")
    fp = os.path.join(ROOT, src["fateSheet"]["path"])
    bp = os.path.join(ROOT, src["bnpcName"]["path"])
    checked = {"sheets": False, "planevent": 0}
    if os.path.exists(fp) and os.path.exists(bp):
        fate, bn = sheet(fp), sheet(bp)
        checked["sheets"] = True
        for e in F:
            v = fate[e["fateId"]]
            need(v[0] == e["name"], "%d name differs from Fate sheet" % e["fateId"])
            need(v[9] == e["position"]["rangeInstanceId"], "%d Location differs" % e["fateId"])
            need((v[10], v[11]) == (e["level"]["min"], e["level"]["max"]), "%d level differs" % e["fateId"])
            for m in e["monsters"] + e["monstersObservedMappy"]:
                need(bn[m["bnpcNameId"]][0] == m["tcName"], "%d BNpcName %d text differs" % (e["fateId"], m["bnpcNameId"]))
    for bg, info in src["planevent"]["files"].items():
        if info["path"] != f"state/conversion-cache/territories/{bg}/scene/layers/planevent.json":
            raise ValueError("unexpected layout path")
        p = os.path.join(ROOT, info["path"])
        if not os.path.exists(p):
            continue
        lay = json.load(open(p, encoding="utf8"))
        rng = {m["InstanceId"]: m for m in lay["markers"] if m["type"] == "EventRange"}
        for e in F:
            if e["territory"]["bg"] != bg:
                continue
            m = rng.get(e["position"]["rangeInstanceId"])
            need(m is not None and m["layer"] == e["position"]["layer"] and m["layerId"] == e["position"]["layerId"], "%d range marker not found in %s" % (e["fateId"], bg))
            if m is not None:
                need([round(c, 2) for c in m["position"]] == e["position"]["centre"], "%d centre differs" % e["fateId"])
                checked["planevent"] += 1
    need(checked["sheets"] and checked["planevent"] == len(F), "incomplete sheet or marker evidence")
    print("fates", len(F), "checked-against-sources", checked, "problems", len(bad))
    for b in bad[:30]:
        print(" -", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
