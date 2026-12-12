"""FINAL step for lane gap-data-5 (2026-12-12).  Usage:
  python -I -B -X utf8 finalize_gap_data_5.py <tree>
<tree> is a scratch directory OUTSIDE the repo into which work/e27/lanes/gap-data-5/gap-data-5.patch was applied.
It rewrites only <tree>/data/original-client/quests/e27-gap-data-5/:
  1. retired variant 66672 (WAVE3-SUMMARY item 4: never offered, out-of-scope; same rule as gap-unlock-2 and the gap-data-6 FINAL):
     the definition file is dropped, its evidence moves to register.json "retired";
  2. check_gap_data_5.py: TC path also from E27_TC_TABLES; new drift check against the CURRENT definitions-e25d.json and
     quests/scenes/<id>.json (everything outside the corrected steps must equal the base); retired-variant facts re-checked
     from the sheets; the slice partition counts retired entries.
The lane builder (build_gap_data_5.py) does not reproduce these two edits; this script does.
"""
import json
import sys
from pathlib import Path

tree = Path(sys.argv[1])
F = tree / "data/original-client/quests/e27-gap-data-5"
reg_p, rec_p, chk_p = F / "register.json", F / "66672.json", F / "check_gap_data_5.py"


def dump(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


reg = json.loads(reg_p.read_text("utf-8"))
rec = json.loads(rec_p.read_text("utf-8"))
e = rec["e27"]
reg["held"] = [h for h in reg["held"] if h["questId"] != 66672]
reg["retired"] = [{
    "questId": 66672, "name": rec["name"], "nativeId": rec["nativeId"],
    "issuerEnpc": rec["issuer"]["enpcBaseId"], "supersededBy": e["resolved"][0]["supersededBy"],
    "decision": "retired variant: never offered, no definition file (WAVE3-SUMMARY item 4; gap-unlock-2 retired list; gap-data-6 FINAL)",
    "gatesInBase": e["remainingGates"], "missingCapabilities": e["missingCapabilities"],
    "evidence": e["resolved"][0]["evidence"], "open": e["open"],
}]
# 3. closing-only capability rule (same as gap-data-6 FINAL, taken from Codex takeover2/gap-data-6 and gap-cap-4): a definition with an
#    interact-eobj interaction also requires eobj-interact.  INFERRED and stricter than the base convention (123 base quests have EObj
#    interactions without the capability); it can only keep a quest closed, never open one.
EOBJ_NOTE = ("INFERRED closing-only (FINAL 2026-12-12): eobj-interact added because the definition has interact-eobj interactions "
             "(rule shared with gap-cap-4 and the gap-data-6 FINAL); base definitions-e25d lacks it")
added = {}
for p in sorted(F.glob("[0-9]*.json")):
    r = json.loads(p.read_text("utf-8"))
    if "eobj-interact" in r["capabilities"]:
        continue
    if not any(i["trigger"] == "interact-eobj" for s in r["steps"] for i in s["interactions"]):
        continue
    r["capabilities"] = sorted(r["capabilities"] + ["eobj-interact"])
    r["e27"]["missingCapabilities"] = sorted(set(r["e27"]["missingCapabilities"]) | {"eobj-interact"})
    r["e27"]["capabilityNote"] = EOBJ_NOTE
    added[r["questId"]] = r["e27"]["missingCapabilities"]
    dump(p, r)
for h in reg["held"]:
    if h["questId"] in added:
        h["missingCapabilities"] = added[h["questId"]]
reg["capabilityAddedFinal"] = {"quests": sorted(added), "note": EOBJ_NOTE}
print("eobj-interact added:", sorted(added))
reg["note"] = reg["note"] +" retired = retired variants kept as evidence only (no definition file, never offered)."
reg["finalNote"] = ("FINAL 2026-12-12 (HEAD 5e744f74): 66672 moved from held to retired; checker gains a drift check against "
                    "definitions-e25d.json / quests/scenes and the retired-variant check. enabled/registered/live false.")
dump(reg_p, reg)
rec_p.unlink()

src = chk_p.read_text("utf-8")


def rep(a, b):
    global src
    assert src.count(a) == 1, a
    src = src.replace(a, b)


rep('import math\nimport sys\n', 'import math\nimport os\nimport re\nimport sys\n')
rep('DEFAULT_TABLES = "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"',
    'DEFAULT_TABLES = os.environ.get("E27_TC_TABLES", "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")  # read-only TC named_tables')
rep('''    def story(self, q):''', '''    def defs(self):
        if "defs" not in self.cache:
            d = json.loads((self.root / "data/original-client/quests/definitions-e25d.json").read_text("utf-8"))
            self.cache["defs"] = {x["questId"]: x for x in d["quests"]}
        return self.cache["defs"]

    def sheet(self, name):
        key = "full:" + name
        if key not in self.cache:
            self.cache[key] = self.read_sheet(self.tables, name).rows
        return self.cache[key]

    def story(self, q):''')
rep('''def check_aku(''', '''def check_drift(cx: Ctx, q: int, rec: dict, smap: dict | None, errs: list):
    """FINAL: the record and scene map must equal the CURRENT base outside the corrected steps."""
    def bad(msg):
        errs.append("%d: drift: %s" % (q, msg))
    base = cx.defs().get(q)
    if base is None:
        return bad("not in definitions-e25d.json")
    e = rec["e27"]
    touched = {c["seq"] for c in e.get("corrections", []) if "seq" in c} | {r["seq"] for r in e["resolved"] if "seq" in r}
    if e["gatesBefore"] != base["gates"]:
        bad("base gates changed")
    for k in set(rec) | set(base):
        if k not in ("e27", "gates", "steps", "issuer", "receiver", "sceneMapFile", "capabilities") and rec.get(k) != base.get(k):
            bad("field %s differs from base" % k)
    extra = set(rec["capabilities"]) - set(base["capabilities"])
    if not set(base["capabilities"]) <= set(rec["capabilities"]) or extra - {"eobj-interact"}:
        bad("capabilities %s are not the base %s (+ eobj-interact)" % (rec["capabilities"], base["capabilities"]))
    if extra and not e.get("capabilityNote"):
        bad("eobj-interact added without capabilityNote")
    if any(i["trigger"] == "interact-eobj" for s in rec["steps"] for i in s["interactions"]) and "eobj-interact" not in rec["capabilities"]:
        bad("interact-eobj interaction without the eobj-interact capability")
    if not set(rec["capabilities"]) <= set(e["missingCapabilities"]) | set(e.get("frontServedCapabilities", [])):
        bad("e27.missingCapabilities does not cover the unserved capabilities")
    for role in ("issuer", "receiver"):
        if rec[role] != base[role] and not any(r["id"].startswith(role) for r in e["resolved"]):
            bad("%s differs from base without a resolved placement" % role)
    if [s["seq"] for s in rec["steps"]] != [s["seq"] for s in base["steps"]]:
        return bad("step list differs")
    for a, b in zip(rec["steps"], base["steps"]):
        if a["seq"] in touched:
            if {k: v for k, v in a.items() if k not in ("kills", "interactions")} != {k: v for k, v in b.items() if k not in ("kills", "interactions")}:
                bad("seq %d differs outside kills/interactions" % a["seq"])
        elif a != b:
            bad("seq %d differs but has no correction" % a["seq"])
    if smap is not None:
        sb = json.loads((cx.root / ("data/original-client/quests/scenes/%d.json" % q)).read_text("utf-8"))
        if smap.get("readinessBefore") != sb.get("readiness"):
            bad("scene map readinessBefore != current repo readiness")
        for k in set(smap) | set(sb):
            if k not in ("e27", "interactions", "noScene", "readiness", "readinessBefore", "unusedScenes") and smap.get(k) != sb.get(k):
                bad("scene map field %s differs from repo" % k)
        ua = [m for m in smap["interactions"] if m["sequence"] not in touched]
        ub = [m for m in sb["interactions"] if m["sequence"] not in touched]
        if ua != ub:
            bad("scene map interactions outside corrected sequences differ from repo")


def check_retired(cx: Ctx, reg: dict, errs: list):
    """FINAL: retired variants (no definition file) re-checked from the TC sheets and the base definition."""
    if not reg.get("retired"):
        return
    en = cx.rows("ENpcResident", {r["issuerEnpc"] for r in reg["retired"]})
    lv = cx.sheet("Level")
    qs = cx.sheet("Quest")
    for r in reg["retired"]:
        q = r["questId"]
        base = cx.defs().get(q) or {}
        if (en.get(r["issuerEnpc"]) or {}).get("Column0"):
            errs.append("%d: retired issuer %d has a name" % (q, r["issuerEnpc"]))
        if base.get("issuer", {}).get("enpcBaseId") != r["issuerEnpc"] or base.get("nativeId") != r["nativeId"] or base.get("name") != r["name"]:
            errs.append("%d: retired entry does not match definitions-e25d" % q)
        if base.get("gates") != r["gatesInBase"]:
            errs.append("%d: retired gatesInBase differ from definitions-e25d" % q)
        if any((x or {}).get("Column5") == r["issuerEnpc"] for x in lv.values()):
            errs.append("%d: issuer %d has a Level row" % (q, r["issuerEnpc"]))
        same = sorted(i for i, x in qs.items() if x and x.get("Column0") == r["name"] and i != q)
        if same != [r["supersededBy"]]:
            errs.append("%d: same-name Quest rows %s != successor %s" % (q, same, r["supersededBy"]))
        if "本任務已經過調整" not in json.dumps(base, ensure_ascii=False):
            errs.append("%d: base definition lacks the retired ToDo notice" % q)


def check_aku(''')
rep('''        if sorted(set(sl) - {c["questId"] for c in reg["covered"]}) != sorted(recs):
            errs.append("held + covered != slice")''', '''        if sorted(set(sl) - {c["questId"] for c in reg["covered"]}) != sorted(set(recs) | {r["questId"] for r in reg.get("retired", [])}):
            errs.append("held + retired + covered != slice")
    check_retired(cx, reg, errs)''')
rep('''        check_quest(cx, q, rec, smaps.get(q), errs)''', '''        check_quest(cx, q, rec, smaps.get(q), errs)
        check_drift(cx, q, rec, smaps.get(q), errs)''')
chk_p.write_text(src, encoding="utf-8", newline="\n")
print("finalized", F)
