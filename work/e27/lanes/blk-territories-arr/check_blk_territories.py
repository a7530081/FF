"""Checker of lane blk-territories-arr. Read-only on the repository; needs a scratch directory (generator copies, nothing in the repo is written).

  python -I -B -X utf8 check_blk_territories.py SCRATCH_DIR [STAGE_DIR] [--siblings DIR] [--applied]

  STAGE_DIR   a tree holding the patch's data/ folder (the lane keeps it as stage/); default: stage/ next to this file
  --siblings  tree of the optional patch blk-territories-arr-siblings.patch (lane: stage-siblings/); checked for newness/shape/names/reproducibility only
  --applied   the patch is already applied in the repository tree: check 1 becomes "every stage file equals the repository file", and the coverage
              is computed on the repository alone (BLK_ROOT=<repo> may point the checker at a repository while it runs from another tree)

Checks (each prints PASS/FAIL):
  1  every file of the stage is NEW (absent from the repository tree); npc files never shadow an existing data/original-client/npcs/<id>.json
  2  the stage satisfies the whole need list: coverage with the stage has no GAP row; without the stage it has (so the stage is what closes them)
  3  placement-file shape the host reads (territory, npcs[].enpcBaseId, npcs[].spawn.policy; quest-gated has questIds)
  4  every NPC name is verbatim ENpcResident (TC sheet) and every level-only position equals its TC Level sheet row (Type 8, same Territory)
  5  every need (quest issuer/target/todo Level row) is placed in a file of the territory that the Level row names, with the same base id
  6  generator reproducibility: regenerate into SCRATCH and compare every stage file byte for byte
  7  travel delta: regenerated warps/territories/flight equal the main-tree files; the 10 aetherytes without arrival now have one; added zone lines are paired
"""
import collections, glob, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import blk_territories as B   # noqa: E402

FAILS = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    applied = "--applied" in sys.argv
    sib = None
    if "--siblings" in sys.argv:
        i = sys.argv.index("--siblings")
        sib = Path(sys.argv[i + 1])
        args = [a for a in args if a != sys.argv[i + 1]]
    scratch = Path(args[0])
    stage = Path(args[1]) if len(args) > 1 else HERE / "stage"
    files = sorted(p for p in stage.rglob("*.json"))
    rel = [p.relative_to(stage).as_posix() for p in files]
    check(bool(rel), "stage has %d files" % len(rel))
    if applied:
        check(all((B.ROOT / r).exists() and (B.ROOT / r).read_bytes() == (stage / r).read_bytes() for r in rel), "1 all %d stage files are in the repository tree, byte-equal" % len(rel))
        after = B.analyze(None)
        check(len(after["blockers"]) == 0, "2 coverage on the repository tree alone: %d territories with a gap" % len(after["blockers"]))
    else:
        check(all(not (B.ROOT / r).exists() for r in rel), "1 all %d stage files are new in the repository tree" % len(rel))
        before = B.analyze(None)
        after = B.analyze(stage)
        check(len(before["blockers"]) > 0 and len(after["blockers"]) == 0,
              "2 coverage: %d territories with a gap without the stage, %d with it" % (len(before["blockers"]), len(after["blockers"])))
    sib_files = sorted(sib.rglob("*.json")) if sib else []
    if sib:
        srel = [p.relative_to(sib).as_posix() for p in sib_files]
        check(all(not (B.ROOT / r).exists() for r in srel) or applied, "1b all %d sibling files are new" % len(srel))

    docs = {}
    for p in files + sib_files:
        docs[p] = json.loads(p.read_text("utf-8"))
    npc_files = [p for p in files + sib_files if p.parent.name == "npcs"]
    bad = []
    for p in npc_files:
        d = docs[p]
        if d.get("schema") != "original-client-npcs/1" or d.get("territory") != int(p.stem) or not isinstance(d.get("npcs"), list):
            bad.append(p.name)
            continue
        for n in d["npcs"]:
            if "enpcBaseId" not in n or "policy" not in (n.get("spawn") or {}) or (n["spawn"]["policy"] == "quest-gated" and "questIds" not in n["spawn"]):
                bad.append("%s:%s" % (p.name, n.get("enpcBaseId")))
    add_files = [p for p in files if p.parent.name == "npcs-additions"]
    for p in add_files:
        d = docs[p]
        if d.get("schema") != "original-client-npcs-additions/1" or d.get("territory") != int(p.stem):
            bad.append(p.name)
    check(not bad, "3 placement file shape (%d npc files, %d additions files)%s" % (len(npc_files), len(add_files), "" if not bad else " bad: " + ", ".join(bad[:5])))

    # 4 names and Level rows (TC sheets through the scratch copy of the existing readers)
    lwd = B.prep_scratch(scratch)
    sys.path.insert(0, str(lwd / "tools"))
    import sh                                        # noqa: E402
    from common import level_rows                    # noqa: E402
    ids = set()
    entries = []
    for p in npc_files + add_files:
        d = docs[p]
        for k in ("npcs", "levelOnlyNpcs"):
            for n in d.get(k, []):
                ids.add(n["enpcBaseId"]); entries.append((p, n))
    res = sh.read("ENpcResident", ids).rows
    wrong = [(p.name, n["enpcBaseId"], n.get("name")) for p, n in entries
             if n.get("name") and n["name"] != (res.get(n["enpcBaseId"], {}).get("Singular") or res.get(n["enpcBaseId"], {}).get("Column0"))]
    check(not wrong, "4a %d NPC entries: names verbatim ENpcResident%s" % (len(entries), "" if not wrong else " wrong: %s" % wrong[:3]))
    rows = level_rows()
    off = []
    lv_entries = 0
    for p in npc_files + add_files:
        T = int(p.stem)
        for n in docs[p]["npcs"]:
            if n.get("layerClass") == "level-only":
                lv_entries += 1
                r = rows.get(n["instanceId"])
                if not r or r["type"] != 8 or r["territory"] != T or r["object"] != n["enpcBaseId"] or [round(r["x"], 4), round(r["y"], 4), round(r["z"], 4)] != n["position"]:
                    off.append((p.name, n["instanceId"]))
    check(not off, "4b %d level-only entries equal their Level sheet row (Type 8, Territory, Object, XYZ)%s" % (lv_entries, "" if not off else " off: %s" % off[:3]))

    # 4c every levelOnlyEobjs row is a Type 45 Level row of the same territory and object
    bad_e, n_e = [], 0
    for p in npc_files + add_files:
        for o in docs[p].get("levelOnlyEobjs", []):
            n_e += 1
            r = rows.get(o["levelRow"])
            if not r or r["type"] != 45 or r["territory"] != int(p.stem) or r["object"] != o["eobjBaseId"] or [round(r["x"], 4), round(r["y"], 4), round(r["z"], 4)] != o["position"]:
                bad_e.append((p.name, o["levelRow"]))
    check(not bad_e, "4c %d levelOnlyEobjs rows equal their Level sheet row (Type 45, Territory, Object, XYZ)%s" % (n_e, "" if not bad_e else " off: %s" % bad_e[:3]))

    # 5 every need placed in the territory the Level row names
    have, files_t = B.load_have(None if applied else stage)
    quests, _ = B.scan_quests()
    unplaced = []
    n_need = 0
    for q in quests:
        for t, b in q["npc"]:
            n_need += 1
            if ("npc", b) not in have[t]:
                unplaced.append((q["id"], t, b))
        for t, b in q["eobj"]:
            n_need += 1
            if ("eobj", b) not in have[t]:
                unplaced.append((q["id"], t, b))
    check(not unplaced, "5 %d quest NPC/EObj placement needs of %d quests, all placed with the stage%s" % (n_need, len(quests), "" if not unplaced else " unplaced: %s" % unplaced[:3]))

    # 6 reproducibility
    run = scratch / "repro"
    import subprocess
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "blk_territories.py"), "generate", str(run)], check=True, capture_output=True)
    diff = [r for r in rel if not (run / "stage" / r).exists() or (run / "stage" / r).read_bytes() != (stage / r).read_bytes()]
    extra = [p.relative_to(run / "stage").as_posix() for p in (run / "stage").rglob("*.json") if p.relative_to(run / "stage").as_posix() not in rel]
    if sib:
        srel = [p.relative_to(sib).as_posix() for p in sib_files]
        diff += [r for r in srel if not (run / "stage-siblings" / r).exists() or (run / "stage-siblings" / r).read_bytes() != (sib / r).read_bytes()]
        extra += [p.relative_to(run / "stage-siblings").as_posix() for p in (run / "stage-siblings").rglob("*.json") if p.relative_to(run / "stage-siblings").as_posix() not in srel]
    check(not diff and not extra, "6 generator output equals the stage byte for byte (%d files)%s" % (len(rel), "" if not (diff or extra) else " diff %s extra %s" % (diff[:3], extra[:3])))

    # 7 travel
    gs = json.loads((run / "generate-summary.json").read_text("utf-8"))["travel"]
    check(all(gs["sameAsMain"].values()), "7a regenerated warps/territories/flight equal the main-tree files: %s" % gs["sameAsMain"])
    check(gs["withoutArrivalBefore"] == 10 and gs["withoutArrivalAfter"] == 0, "7b aetherytes without arrival: %d -> %d" % (gs["withoutArrivalBefore"], gs["withoutArrivalAfter"]))
    zadd = json.loads((stage / "data/original-client/travel/blk-territories-arr/zone-lines-added.json").read_text("utf-8"))["zoneLines"]
    check(bool(zadd) and all(z["paired"] and z["destPosition"] for z in zadd), "7c %d added zone lines, all paired with a destination position" % len(zadd))
    print("RESULT", "OK" if not FAILS else "FAILED %d" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
