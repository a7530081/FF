"""Checker for the job-BLM lane (data/original-client/quests/e27-job-BLM).

Read-only. Usage (Python 3.10+):
  python -I -B -X utf8 tools/e27/check_job_blm.py [--root REPO] [--data DIR] [--names]
--data defaults to <root>/data/original-client/quests/e27-job-BLM (override to test a staged copy).
--names additionally compares every kill BNpcName id with the installed TC BNpcName sheet (skipped if the sheet folder is absent).
Exit code 0 = all checks pass. Checks are static data checks; none of them proves client behaviour.
"""
import argparse, json, os, re, sys
from pathlib import Path

IDS = [65889, 66609, 66610, 66611, 66612, 66613, 66614, 66659, 67214]
ACTIONS = {65889: 157, 66609: 158, 66610: 154, 66611: 159, 66612: 153, 66614: 162}
TABLES = Path(os.environ.get("E27_TC_EXD") or Path(__file__).resolve().parents[3] / "FINAL FANTASY XIV TC" / "素材提取/named_tables/exd")


def load(p):
    return json.loads(Path(p).read_text("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--data", default=None)
    ap.add_argument("--names", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    data = Path(a.data) if a.data else root / "data/original-client/quests/e27-job-BLM"
    qd = root / "data/original-client/quests"
    errors, notes = [], []

    def err(m): errors.append(m)

    src = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text("utf-8")
    m = re.search(r"FrontServedCapabilities.*?\{([^}]*)\}", src)
    served = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    if not served: err("could not parse FrontServedCapabilities")

    defs = {q["questId"]: q for q in load(qd / "definitions-e25d.json")["quests"]}
    cls = {q["questId"]: q for q in load(qd / "class-THM-BLM.json")["quests"]}
    playable = {q["questId"]: q for q in load(qd / "playable.json")["quests"]}
    register = load(data / "register.json")

    if register.get("register") != []: err("BLM remains held")
    held = {row["questId"]: row for row in register["closed"]}
    if sorted(held) != IDS or len(held) != len(register["closed"]): err("closed rows must cover each quest once")
    mine = {}
    for qid in IDS:
        f = data / f"{qid}.json"
        if not f.exists(): err(f"{qid}: missing {f.name}"); continue
        q = load(f); e = q.get("e27")
        mine[qid] = q
        if q.get("questId") != qid: err(f"{qid}: questId mismatch")
        if not e: err(f"{qid}: no e27 block"); continue
        body = {k: v for k, v in q.items() if k != "e27"}
        if body != defs.get(qid): err(f"{qid}: definition body differs from definitions-e25d.json (regenerate or document the change)")
        c = cls.get(qid, {})
        if q["name"] != c.get("name") or q["level"] != c.get("level"): err(f"{qid}: name/level differ from class-THM-BLM.json")
        want = ACTIONS.get(qid)
        got = [x["id"] for x in e["unlocks"]["actions"]]
        if want is not None and got != [want]: err(f"{qid}: unlock action {got} != {want}")
        if want is None and got: err(f"{qid}: unexpected unlock actions {got}")
        ra = (c.get("rewards", {}).get("action") or {}).get("id")
        if ra != want: err(f"{qid}: rewards.action {ra} != expected {want}")
        if sorted(set(q["capabilities"]) - served) != e["unservedCapabilities"]: err(f"{qid}: unservedCapabilities stale")
        if held.get(qid, {}).get("unservedCapabilities") != e["unservedCapabilities"]:
            err(f"{qid}: closed capabilities stale")
        if sorted(served) != e["frontServedCapabilities"]: err(f"{qid}: frontServedCapabilities stale vs ClientQuests.cs")
        if e["status"].startswith("CLOSED") and not e["blockers"]: err(f"{qid}: closed without blockers")
        for b in e["blockers"]:
            if not {"code", "detail", "label"} <= set(b): err(f"{qid}: blocker lacks code/detail/label")
            if not re.search(r"MEASURED|INFERRED|OPEN", b["label"]): err(f"{qid}: blocker label has no evidence tag: {b['code']}")
        for s in q["steps"]:
            for k in s.get("kills", []):
                if k.get("bnpcNameId") is None and k.get("bnpcBaseId"):
                    notes.append(f"{qid} seq {s['seq']}: kill BNpcBase {k['bnpcBaseId']} unnamed (must stay unbound)")

    # reachability exactly as ClientQuests.Reachable (aliases ignored: none of these ids has one; checked below)
    aliases = load(qd / "playable.json").get("aliases", {})
    for qid in IDS:
        if str(qid) in aliases or any(str(qid) in (v if isinstance(v, list) else [v]) for v in aliases.values()):
            err(f"{qid}: appears in playable aliases; reachability model here ignores aliases")
    reg_ids = {r["questId"] if isinstance(r, dict) else r for r in register["register"]}
    table = {k: v for k, v in playable.items()}
    for qid in reg_ids:
        if qid in mine: table[qid] = mine[qid]
        else: err(f"register lists {qid} without a definition file")
    memo = {}

    def reach(i):
        if i in memo: return memo[i]
        memo[i] = False
        q = table.get(i)
        if not q or any(c not in served for c in q.get("capabilities", [])): return False
        req = q["requirements"]; prev = req.get("previous", [])
        ok = not prev or (any(reach(p) for p in prev) if req.get("previousJoin") == "any" else all(reach(p) for p in prev))
        memo[i] = ok
        return ok

    for qid in IDS:
        r = reach(qid)
        if qid in reg_ids and not r: err(f"{qid}: registered but not reachable under the front's capabilities")
        if qid not in reg_ids and r: err(f"{qid}: reachable but not registered (missing from register.json)")
    for qid in reg_ids:
        if mine.get(qid, {}).get("e27", {}).get("unservedCapabilities"): err(f"{qid}: registered with unserved capabilities")
    if set(register.get("alreadyInPlayableJson", [])) - set(playable): err("alreadyInPlayableJson lists a quest that is not in playable.json")
    notes.append(f"registered: {sorted(reg_ids)}; closed: {sorted(set(IDS) - reg_ids)}")

    if a.names:
        if not TABLES.exists(): notes.append("names: TC sheet folder absent, skipped")
        else:
            sys.path.insert(0, str(root / "tools/job_audit"))
            from local_excel import read_sheet
            sheet = read_sheet(TABLES, "BNpcName", source_columns={0})
            n = 0
            for qid, q in mine.items():
                for s in q["steps"]:
                    for k in s.get("kills", []):
                        if k.get("bnpcNameId") is None: continue
                        n += 1
                        if sheet.rows.get(k["bnpcNameId"], {}).get("Column0") != k.get("name"):
                            err(f"{qid}: BNpcName {k['bnpcNameId']} text != '{k.get('name')}'")
            notes.append(f"names: {n} kill rows compared with the TC BNpcName sheet")

    for n in notes: print("note:", n)
    for e in errors: print("FAIL:", e)
    print("PASS" if not errors else f"{len(errors)} failure(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
