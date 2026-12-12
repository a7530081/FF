"""Checker for data/original-client/quests/e27-gap-data-3 (E27 lane gap-data-3).

Validates every per-quest definition against the local TC sheets and decoded quest scripts:
  - actor ids against the script defines, actor / target names verbatim against ENpcResident / EObjName,
  - every scene number of a play plan exists in data/story/scenes/<q>.json; listed speakers and empty handlers are true,
  - quest-battle prompts against the yes_no_battle define, territory defines,
  - Level rows (object, type, territory, position) of targets and enemy rows, BNpcName text of bound kills,
  - OPEN items stay null (no guessed scene / name), register.json is inert.
Run (from anywhere):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-3/check_gap_data_3.py
  options: --root <repo root> --data-dir <folder with the definitions> --exd <TC named_tables/exd>
"""
import argparse, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parents[3]))
    ap.add_argument("--data-dir", default=str(HERE))
    ap.add_argument("--exd", default="D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
    a = ap.parse_args()
    root, data, exd = Path(a.root), Path(a.data_dir), Path(a.exd)
    sys.path.insert(0, str(root / "tools/job_audit"))
    from local_excel import read_sheet
    enpc = read_sheet(exd, "ENpcResident", source_columns={0}).rows
    eobj = read_sheet(exd, "EObjName", source_columns={0}).rows
    bname = read_sheet(exd, "BNpcName", source_columns={0}).rows
    level = read_sheet(exd, "Level").rows
    errs, n = [], 0

    def err(q, msg):
        errs.append("%s: %s" % (q, msg))

    def nm(rows, i):
        return (rows.get(i) or {}).get("Column0") or None

    def chk_level(q, row, obj, terr, pos, what):
        r = level.get(row)
        if r is None:
            return err(q, "%s Level row %s missing" % (what, row))
        if r["Column5"] != obj:
            err(q, "%s Level row %d object %s != %s" % (what, row, r["Column5"], obj))
        if terr is not None and r["Column8"] != terr:
            err(q, "%s Level row %d territory %s != %s" % (what, row, r["Column8"], terr))
        if pos is not None and math.dist(pos, [r["Column%d" % i] for i in range(3)]) > 0.01:
            err(q, "%s Level row %d position differs" % (what, row))

    reg = json.loads((data / "register.json").read_text("utf-8"))
    if reg.get("enabled") is not False or reg.get("register") != []:
        err("register", "register.json must stay inert (enabled false, register [])")
    files = sorted(p for p in data.glob("*.json") if p.stem.isdigit())
    if sorted(int(p.stem) for p in files) != sorted(b["questId"] for b in reg["blocked"]):
        err("register", "blocked[] does not list exactly the definition files")
    for p in files:
        d = json.loads(p.read_text("utf-8"))
        q = d["questId"]
        if int(p.stem) != q:
            err(q, "file name / questId mismatch")
        story = json.loads((root / ("data/story/scenes/%d.json" % q)).read_text("utf-8"))
        D, S = story["defines"], {s["scene"]: s for s in story["scenes"]}
        if story["nativeId"] != d["nativeId"]:
            err(q, "nativeId differs from the script")
        if d["e27"]["status"] != "closed" or d["e27"]["registrable"] is not False:
            err(q, "quest must stay closed")
        for st in d["steps"]:
            for t in st["targetEnpc"]:
                if nm(enpc, t["enpcBaseId"]) != t.get("name"):
                    err(q, "seq %d target %d name %r != sheet %r" % (st["seq"], t["enpcBaseId"], t.get("name"), nm(enpc, t["enpcBaseId"])))
                if t.get("levelRow") and "e27 gap-data-3" in (t.get("evidence") or ""):
                    chk_level(q, t["levelRow"], t["enpcBaseId"], t["territoryId"], t["position"], "target %d" % t["enpcBaseId"])
            for x in st["interactions"]:
                if x.get("confidence") != "e27-inferred":
                    continue
                n += 1
                dv = D.get(x["actorDefine"])
                if dv is None:
                    err(q, "define %s not in script" % x["actorDefine"])
                    continue
                if x["actorDefine"].startswith("TERRITORYTYPE"):
                    if x.get("territoryTypeId") != dv["value"] or x["actorId"] is not None:
                        err(q, "territory trigger %s mismatch" % x["actorDefine"])
                else:
                    if x["actorId"] != dv["value"]:
                        err(q, "%s value %s != actorId %s" % (x["actorDefine"], dv["value"], x["actorId"]))
                    rows = eobj if x["actorDefine"].startswith("EOBJECT") else enpc
                    if nm(rows, x["actorId"]) != x["actorName"]:
                        err(q, "actor %s name %r != sheet %r" % (x["actorId"], x["actorName"], nm(rows, x["actorId"])))
                if x["headScene"] is None:
                    if x.get("playPlan") is not None or not x.get("sceneCandidates"):
                        err(q, "open interaction %s must have playPlan null and sceneCandidates" % x["actorDefine"])
                    for c in x.get("sceneCandidates") or []:
                        for s in c:
                            if s not in S:
                                err(q, "candidate scene %d missing" % s)
                    if not any(o.get("kind") == "text" and "seq %d" % st["seq"] in o.get("detail", "") for o in d["e27"]["open"]):
                        err(q, "open interaction %s at seq %d not listed in e27.open" % (x["actorDefine"], st["seq"]))
                    continue
                scs = [p["scene"] for p in x["playPlan"]]
                if scs[0] != x["headScene"]:
                    err(q, "headScene != first planned scene")
                for s in scs + ([x["repeatScene"]] if x.get("repeatScene") is not None else []):
                    if s not in S:
                        err(q, "scene %d missing in script" % s)
                spk = {k for s in scs for k in (st2.get("speakerKey") for st2 in S[s]["steps"]) if k}
                if set(x.get("speakers", [])) != spk:
                    err(q, "speakers %s != script %s" % (x.get("speakers"), sorted(spk)))
                for s in x.get("emptyHandlers", []):
                    if not all(st2["kind"] == "return" for st2 in S[s]["steps"]):
                        err(q, "scene %d is not an empty handler" % s)
                for b in x["e27"]["basis"]:
                    if "; key " in b:
                        for key in b.split("; key ")[1].split(" ")[0].split("/"):
                            if key not in spk:
                                err(q, "basis speaker %s not in scenes %s" % (key, scs))
                qb = x.get("startsQuestBattle")
                yn = [st2 for s in scs for st2 in S[s]["steps"] if st2["kind"] == "yes_no_battle"]
                if bool(qb) != bool(yn):
                    err(q, "startsQuestBattle / yes_no_battle mismatch for %s" % x["actorDefine"])
                if qb and D[qb["define"]]["value"] != qb["questBattleId"]:
                    err(q, "quest battle define value mismatch")
                if qb and "battleTerritoryTypeId" in qb and D["TERRITORYTYPE0"]["value"] != qb["battleTerritoryTypeId"]:
                    err(q, "battle territory define mismatch")
            if "e27EnemyRows" in st:
                for e in st["e27EnemyRows"]:
                    if D[e["define"]]["value"] != e["levelRow"]:
                        err(q, "%s value != Level row %s" % (e["define"], e["levelRow"]))
                    chk_level(q, e["levelRow"], e["object"], e["territoryId"], e["position"], e["define"])
                    if level[e["levelRow"]]["Column9"] != 9:
                        err(q, "%s Level row type is not 9 (BNpc)" % e["define"])
            for k in st.get("kills", []):
                if k.get("bnpcNameId") and "e27 gap-data-3" in (k.get("nameEvidence") or ""):
                    if not (nm(bname, k["bnpcNameId"]) == k.get("bnpcName") == k.get("name")):
                        err(q, "kill name or alias mismatch: bnpcName %r / name %r vs sheet %r" % (k.get("bnpcName"), k.get("name"), nm(bname, k["bnpcNameId"])))
                    for lr in k.get("layoutLevelRows", []):
                        chk_level(q, lr, k["bnpcBaseId"], None, None, "kill %d" % k["bnpcBaseId"])
                if not k.get("bnpcNameId") and "e27 gap-data-3" in (k.get("nameEvidence") or "") and not k.get("nameEvidence", "").startswith("OPEN"):
                    err(q, "unbound kill must be marked OPEN")
        for res in d["e27"].get("resolved", []):
            if res.get("kind") == "kill-name" and nm(bname, res["bnpcNameId"]) != res["name"]:
                err(q, "resolved kill name not verbatim")
            for ev in res.get("evidence", []):
                src = ev["source"]
                if src.startswith("data/original-client/spawns/") and ".json:" in src:
                    path, ln = src.split(" ")[0].rsplit(":", 1)
                    lines = (root / path).read_text("utf-8").splitlines()
                    row = src.split("Level row ")[1].split(":")[0]
                    if not ln.isdigit() or ('"levelRowId": %s' % row) not in lines[int(ln) - 1]:
                        err(q, "spawn evidence line does not hold Level row %s" % row)
    print("checked %d definitions, %d e27 interactions; %d error(s)" % (len(files), n, len(errs)))
    for e in errs:
        print("  ERROR", e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
