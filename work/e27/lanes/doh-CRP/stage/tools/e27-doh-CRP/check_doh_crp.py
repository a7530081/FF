"""E27 lane doh-CRP checker. Re-derives every definition from data/story + the TC sheets (not from lane scratch files) and compares it with the
files of data/original-client/quests/e27-doh-CRP. Read-only.
usage: py -I -B -X utf8 tools/e27-doh-CRP/check_doh_crp.py [--root REPO] [--data DIR]   (exit 1 on any failure)
The scene snapshot (scene-dispatch-candidates.json) is INFERRED lane data and is only checked structurally (scene numbers exist in the quest Lua)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import crp_lib as L  # noqa: E402

LABELS = {"MEASURED", "INFERRED", "OPEN"}


def load_dir(data: Path):
    out = {}
    for p in sorted(data.glob("*.json")):
        out[p.name] = json.loads(p.read_text(encoding="utf-8"))
    return out


def expected_files(R):
    F = {"facts": R["facts"], "served": R["served"], "registered": R["registered"]}
    exp = {}
    for qid, d in R["defs"].items():
        d = dict(d)
        d["blockers"] = L.blockers(d, F)
        exp["%d.json" % qid] = d
    return exp, F


def check(root: Path, files: dict, data: Path, R=None):
    fails = []

    def bad(msg):
        fails.append(msg)

    R = R or L.derive(root, data / L.SCENE_SNAPSHOT)
    exp, F = expected_files(R)
    names = {"register.json", "codex-compare.json", "inventory.json", L.SCENE_SNAPSHOT} | set(exp)
    if set(files) != names:
        bad("file set differs: extra %s missing %s" % (sorted(set(files) - names), sorted(names - set(files))))
    for fn, d in exp.items():
        got = files.get(fn)
        if got is None:
            continue
        got = dict(got)
        e27 = got.pop("e27", None)
        for k in ("registrable", "registrableWhy", "sources"):
            got.pop(k, None)
        if got != json.loads(json.dumps(d)):
            diff = [k for k in set(got) | set(d) if got.get(k) != json.loads(json.dumps(d)).get(k)]
            bad("%s differs from the re-derived definition in keys %s" % (fn, sorted(diff)))
        if files[fn].get("registrable") is not False:
            bad("%s: registrable must be false" % fn)
        if files[fn].get("registrableWhy") != [b["code"] for b in d["blockers"]]:
            bad("%s: registrableWhy != blocker codes" % fn)
        for b in files[fn]["blockers"]:
            if b.get("label") not in LABELS:
                bad("%s: blocker %s without a label" % (fn, b.get("code")))
        if fn == "65720.json" and (e27 or {}).get("guildJoinRow", {}).get("questId") != 65720:
            bad("65720.json: guildJoinRow missing")
    # register invariants
    reg = files.get("register.json", {})
    for qid in reg.get("register", []):
        d = exp.get("%d.json" % qid)
        if d is None or d["blockers"] or set(d["capabilitiesNeeded"]) - R["served"]:
            bad("quest %s is registered but has blockers %s / unserved %s" % (qid, [b["code"] for b in (d or {}).get("blockers", [])], sorted(set((d or {}).get("capabilitiesNeeded", [])) - R["served"])))
    clean = [qid for qid, d in R["defs"].items() if not [b for b in exp["%d.json" % qid]["blockers"]
                                                          if b["code"] in ("scene-dispatch-weak", "scene-dispatch-missing", "multi-npc-hand-over", "npc-unplaced", "capability-unserved")]]
    if reg.get("capabilityClean") != clean:
        bad("capabilityClean %s != re-derived %s" % (reg.get("capabilityClean"), clean))
    if sorted(reg.get("front", {}).get("served", [])) != sorted(R["served"]):
        bad("register.json front.served drifted from ClientQuests.cs/event_flow.py: %s vs %s" % (reg.get("front", {}).get("served"), sorted(R["served"])))
    if R["facts"]["servedCs"] != R["facts"]["servedPy"]:
        bad("FrontServedCapabilities (cs) != SUPPORTED_CAPABILITIES (py): %s / %s" % (sorted(R["facts"]["servedCs"]), sorted(R["facts"]["servedPy"])))
    # codex compare
    cc = files.get("codex-compare.json", {})
    if cc.get("rows") != json.loads(json.dumps(L.codex_compare(root, R))):
        bad("codex-compare.json rows differ from the re-derived comparison")
    # names verbatim (re-derived from the sheet records: class chain and NPC names against data/story)
    for qid, d in R["defs"].items():
        q = json.loads((root / f"data/story/quests/quests/{qid}.json").read_text(encoding="utf-8"))
        if d["name"] != q["name"]:
            bad("%s name %r != sheet %r" % (qid, d["name"], q["name"]))
        for it in d["itemRequirements"]:
            if it["name"] != R["itemFacts"][it["itemId"]]["name"] or not it["name"]:
                bad("%s item %s name mismatch" % (qid, it["itemId"]))
    # snapshot structure
    snap = files.get(L.SCENE_SNAPSHOT, {}).get("quests", {})
    for qid in R["defs"]:
        sc = json.loads((root / f"data/story/scenes/{qid}.json").read_text(encoding="utf-8"))
        have = {s["scene"] for s in sc["scenes"]}
        for row in snap.get(str(qid), []):
            if row["head"] not in have or not set(row["scenes"]) <= have:
                bad("snapshot %s: scene %s not in the quest Lua" % (qid, row["scenes"]))
    return fails


def main(argv):
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else HERE.parents[1]
    data = Path(argv[argv.index("--data") + 1]) if "--data" in argv else root / "data/original-client/quests/e27-doh-CRP"
    files = load_dir(data)
    fails = check(root, files, data)
    for f in fails:
        print("FAIL", f)
    print("checked %d files, %d failures; registered=%s" % (len(files), len(fails), files.get("register.json", {}).get("register")))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
