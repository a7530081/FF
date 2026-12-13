"""Checker of lane blk-territories-arr. Read-only on the repository; needs a scratch directory (generator copies, nothing in the repo is written).

  python -I -B -X utf8 check_blk_territories.py SCRATCH_DIR [STAGE_DIR] [--siblings DIR] [--applied]

  STAGE_DIR   a tree holding the patch's data/ folder (the lane keeps it as stage/); default: stage/ next to this file
  --siblings  tree of the optional patch blk-territories-arr-siblings.patch (lane: stage-siblings/); checked for newness/shape/names/reproducibility only
  --applied   compare the 22 ARR files and the selected SB 144 with their original stages separately. Default stage
              is work/e27/lanes/blk-territories-arr/stage. SCRATCH_DIR must be new. Exit 2 means OPEN, 1 means failure. Coverage
              is computed on the repository alone (BLK_ROOT=<repo> may point the checker at a repository while it runs from another tree)

Optional input overrides: BLK_ROOT, E27_TC, E27_EXD, FFXIV_SQPACK, E27_ASSET_INDEX.
The asset index should be <asset tree>/index/assets.sqlite with raw/lgb under the same tree.
The generator baseline in --applied mode must be the original ARR stage, not the merged data tree.
Use a new scratch path for each run. A changed reviewed SB tool requires re-review before replay.

Checks (each prints PASS/FAIL):
  1  every file of the stage is NEW (absent from the repository tree); npc files never shadow an existing data/original-client/npcs/<id>.json
  2  the stage satisfies the whole need list: coverage with the stage has no GAP row; without the stage it has (so the stage is what closes them)
  3  placement-file shape the host reads (territory, npcs[].enpcBaseId, npcs[].spawn.policy; quest-gated has questIds)
  4  every NPC name is verbatim ENpcResident (TC sheet) and every level-only position equals its TC Level sheet row (Type 8, same Territory)
  5  every need (quest issuer/target/todo Level row) is placed in a file of the territory that the Level row names, with the same base id
  6  generator reproducibility: regenerate into SCRATCH and compare every stage file byte for byte
  7  travel delta: regenerated warps/territories/flight equal the main-tree files; the 10 aetherytes without arrival now have one; added zone lines are paired
  8  applied mode also replays the selected SB 144 from the read-only local LGB index and TC sheets
"""
import argparse, collections, json, subprocess, sys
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


def replay_sb(scratch):
    """Rebuild only SB territory 144, stopping before the unrelated travel pass."""
    import re
    import os
    out = B.fresh(scratch / "sb144")
    src = B.SB_STAGE.parent
    assets = Path(os.getenv("E27_ASSET_INDEX") or B.ROOT.parent / "nj4h96/index/assets.sqlite").resolve()
    index = assets.as_uri() + "?mode=ro&immutable=1"
    if not assets.is_file():
        raise FileNotFoundError(assets)

    def reviewed(path, digest):
        if B.sha(path) != digest:
            raise RuntimeError("review changed SB dependency before replay: " + path.name)
        return path.read_text("utf-8")

    layout = reviewed(src / "sblayout.py", "4bc457ef1cdabbda63722e549c00eaabf22ad402012ad36a20762e7f2318beec")
    layout = re.sub("^NJ = .*", lambda _: "NJ = " + repr(assets.parents[1].as_posix() + "/"), layout, flags=re.M)
    layout = re.sub("^SQLITE = .*", lambda _: "SQLITE = " + repr(index), layout, flags=re.M)
    layout = B.redirect(layout, 'b = open(NJ + rp, "rb").read()', '''from pathlib import Path
        source = (Path(NJ) / rp).resolve()
        if not source.is_relative_to(Path(NJ) / "raw/lgb"):
            raise ValueError("outside raw/lgb")
        b = source.read_bytes()''')
    (out / "sblayout.py").write_text(layout, "utf-8")

    # TV.prepare normally writes schemas to the shared travel directory.
    tv = B.portable((B.ROOT / "tools/original-client/travel/_sheets.py").read_text("utf-8"))
    tv = B.redirect(tv, 'EXPANDED = ROOT / "work" / "lane-travel" / "build" / "schemas_expanded"',
                    'EXPANDED = Path(__file__).parent / "tv-expanded"')
    (out / "travel_sheets.py").write_text(tv, "utf-8")
    npc = reviewed(B.ROOT / "tools/territory/npcs/build_npcs.py", "dbdf18cddf5caf1d45a3418a7d75d5402f6215c5b353a5ae82405443d391a236")
    npc = re.sub("^SQLITE = .*", lambda _: "SQLITE = " + repr(index), npc, flags=re.M)
    npc = re.sub("^INDEX2 = .*", lambda _: "INDEX2 = Path(%r)" % (B.SQPACK / "ffxiv/040000.win32.index2").as_posix(), npc, flags=re.M)
    npc = B.redirect(npc, "EXD = S.EXD", "EXD = S.EXD = Path(%r)" % B.EXD.as_posix())
    (out / "npc_source.py").write_text(npc, "utf-8")
    code = reviewed(src / "build_blk_npcs_sb.py", "e2bd763fa4075d462fa0cb6fed922934a6a699bc1efa1a49a813e0d241236d71")
    code = code[:code.index('(OUT / "data/original-client/npcs-sb-summary.json")')]
    code = B.redirect(code, 'REPO / "tools/original-client/travel/_sheets.py"', 'HERE / "travel_sheets.py"')
    code = B.redirect(code, 'TS.EXPANDED = SCR', 'TS.EXD = Path(%r)\nTS.EXPANDED = SCR' % B.EXD.as_posix())
    code = B.redirect(code, 'src = (REPO / "tools/territory/npcs/build_npcs.py")', 'src = (HERE / "npc_source.py")')
    (out / "run.py").write_text(code, "utf-8")
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(out / "run.py"), str(B.ROOT),
                    str(out / "out"), str(out / "work"), "--territories", "144"],
                   check=True, cwd=out, stdout=subprocess.PIPE)
    return out / "out" / B.GOLD


def compare_144(arr, sb):
    left, right = B.jl(arr), B.jl(sb)
    a = {n["instanceId"]: n for n in left["npcs"]}
    b = {n["instanceId"]: n for n in right["npcs"]}
    check(len(a) == len(left["npcs"]) == 14 and len(b) == len(right["npcs"]) == 138
          and len(right["eobjs"]) == 73 and a.keys() <= b.keys(),
          "1c 144 ARR 14 unique instances covered by SB 138 NPCs and 73 EObjs")
    fields = collections.Counter()
    for i in sorted(a.keys() & b.keys()):
        x, y = a[i], b[i]
        for key in x.keys() | y.keys():
            if key not in x or key not in y or x[key] != y[key]:
                fields[key] += 1
        if x["position"] != y["position"]:
            print("DIFF 144 instance %s position ARR %s SB %s" % (i, x["position"], y["position"]))
    print("DIFF 144 changed fields across common instances:", dict(sorted(fields.items())))
    check(all((a[i]["enpcBaseId"], a[i]["name"]) == (b[i]["enpcBaseId"], b[i]["name"])
              for i in a.keys() & b.keys()), "1d 144 shared identities and names agree")
    # Pin both independently reviewed source documents. Never treat a different file as an equivalent substitute.
    check(B.sha(arr) == "0fdcfbab8e909fe9effe8dfaf9e72aeeb2577dc92353d7a47198b45df0d665ad" and B.sha(sb) == "d2b6c5c0c7bfd048f8c130e8998761234da725e6d487cd242a4fe6d4569c3026",
          "1e 144 both source snapshots match the reviewed SHA-256 values")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scratch", type=Path)
    ap.add_argument("stage", nargs="?", type=Path)
    ap.add_argument("--siblings", type=Path)
    ap.add_argument("--applied", action="store_true")
    opt = ap.parse_args()
    applied, sib = opt.applied, opt.siblings
    stage = (opt.stage or (B.ARR_STAGE if applied else HERE / "stage")).resolve()
    scratch = B.fresh(opt.scratch)
    # All child tools (including SceneBridge) must use scratch even when launched from the repository.
    import os
    os.environ.update(TMP=str(scratch), TEMP=str(scratch), TMPDIR=str(scratch), BLK_ROOT=str(B.ROOT))
    if not stage.is_dir():
        raise FileNotFoundError(stage)
    files = sorted(p for p in stage.rglob("*.json"))
    rel = [p.relative_to(stage).as_posix() for p in files]
    check(bool(rel), "stage has %d files" % len(rel))
    if applied:
        raw_diff = [r for r in rel if not (B.ROOT / r).is_file() or (B.ROOT / r).read_bytes() != (stage / r).read_bytes()]
        print("DIFF applied vs original ARR (byte comparison):", raw_diff)
        check(len(rel) == 23 and raw_diff == [B.GOLD], "1 exactly 22 original ARR byte matches plus the 144 substitution")
        selected = B.SB_STAGE / B.GOLD
        check((B.ROOT / B.GOLD).read_bytes() == selected.read_bytes(), "1a applied 144 byte-equal to SB source")
        compare_144(stage / B.GOLD, selected)
        if FAILS:
            print("RESULT FAILED source mismatch")
            return 1
        files.append(B.ROOT / B.GOLD)  # also check the selected SB file's shape and names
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
        check(bool(srel) and all(not (B.ROOT / r).exists() for r in srel), "1b all %d optional sibling files remain new" % len(srel))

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
    check(n_need > 0 and not unplaced, "5 %d quest NPC/EObj placement needs of %d quests, all placed in evaluated tree%s" % (n_need, len(quests), "" if not unplaced else " unplaced: %s" % unplaced[:3]))

    # 6 reproducibility
    run = scratch / "repro"
    command = [sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "blk_territories.py"), "generate", str(run)]
    if applied:
        command += ["--baseline", str(stage)]
    subprocess.run(command, check=True, stdout=subprocess.PIPE, cwd=scratch)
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
    if applied:
        sb = replay_sb(scratch)
        check(sb.read_bytes() == selected.read_bytes() == (B.ROOT / B.GOLD).read_bytes(),
              "8 regenerated SB 144 equals both selected source and applied bytes, sha256 " + B.sha(sb))
        print("SCOPE offline data replay only. ARR and SB differ. Client placement and behavior remain OPEN.")
    print("RESULT", "OK" if not FAILS else "FAILED %d" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, subprocess.CalledProcessError, RuntimeError, ModuleNotFoundError) as exc:
        print("OPEN incomplete validation:", exc)
        sys.exit(1 if FAILS else 2)
