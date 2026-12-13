"""Checker for lane job-SCH. Usage: python -I -B -X utf8 check_job_sch.py --root <repo root>   (root must contain the applied patch)
Static data checks only; nothing here proves client or server behaviour."""
import argparse, json, os, sys

SERVED = set()   # filled in main() from the source files
SCH = {66633: ("被遺忘的學問", 30), 66634: ("找回失去的記憶", 35), 66635: ("現實化的怨恨", 40), 66636: ("還原古代設計", 45),
       66637: ("軍事學治療法", 45), 66638: ("新時代的學者", 50), 66663: ("復甦的上古武器（萬辭全書）", 50), 67207: ("再會石綠湖", 50)}
PRE = {65995: ("固執的夾擊戰術", 20), 65996: ("灑脫的佯攻戰術", 25), 65997: ("巴術最高級命題的證明", 30), 66049: ("青葉的思考", 20)}
ACTIONS = {66633: (185, "鼓舞激勵之策"), 66634: (186, "士氣高揚之策"), 66637: (189, "生命活性法"), 66638: (188, "野戰治療陣"), 65997: (172, "中毀滅")}

def served_caps(root):
    """Served set = ClientQuests.cs FrontServedCapabilities AND event_flow.py SUPPORTED_CAPABILITIES, read from the files (no snapshot)."""
    import re
    cs = open(os.path.join(root, "src/Reimagined.Runs/ClientQuests.cs"), encoding="utf8").read()
    m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs)
    py = open(os.path.join(root, "work/original-client-run/event_flow.py"), encoding="utf8").read()
    m2 = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", py, re.M)
    if not m or not m2: raise SystemExit("served capability declaration not found (ClientQuests.cs / event_flow.py)")
    rules = set(re.findall(r'"([^"]+)"', m.group(1)))
    front = set(re.findall(r"'([^']+)'", m2.group(1)))
    if rules != front:
        raise ValueError("Front and rules capability sets differ")
    return rules

def load(root, rel):
    with open(os.path.join(root, rel), encoding="utf8") as f:
        return json.load(f)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", required=True); a = ap.parse_args()
    bad = []
    def chk(c, m):
        if not c: bad.append(m)
    base = "data/original-client/quests"
    d = f"{base}/e27-job-SCH"
    defs = {q["questId"]: q for q in load(a.root, f"{base}/definitions-e25d.json")["quests"]}
    cls = {q["questId"]: q for q in load(a.root, f"{base}/class-ACN-SMN-SCH.json")["quests"]}
    playable = {q["questId"] for q in load(a.root, f"{base}/playable.json")["quests"]}
    cov = {q["questId"]: q for q in load(a.root, f"{base}/coverage-arr-e25d.json")["quests"]}
    inv = load(a.root, f"{d}/inventory.json"); reg = load(a.root, f"{d}/register.json")
    SERVED.update(served_caps(a.root))
    chk(sorted(inv["servedCapabilities"]) == sorted(SERVED),
        f"served capability list in inventory.json {sorted(inv['servedCapabilities'])} differs from ClientQuests.cs/event_flow.py {sorted(SERVED)}: rerun build_job_sch.py")
    bound = {b["questId"] for b in load(a.root, "data/original-client/quest-battles/instance-bindings.json")["battles"]}
    held = {r["questId"]: r for r in reg["held"]}
    chk(set(held) == set(SCH) | set(PRE), "held ids differ")
    for qid, (name, lvl) in {**SCH, **PRE}.items():
        p = f"{d}/{qid}.json"
        chk(os.path.exists(os.path.join(a.root, p)), f"missing {p}")
        if not os.path.exists(os.path.join(a.root, p)): continue
        doc = load(a.root, p)
        chk(doc.get("enabled") is False and doc.get("registered") is False and doc.get("live") is False, f"{qid}: must be disabled/unregistered/not live")
        chk(doc["definition"] == defs[qid], f"{qid}: definition differs from definitions-e25d.json")
        chk(doc["inventory"]["name"] == name and doc["inventory"]["level"] == lvl, f"{qid}: name/level mismatch with the expected TC row")
        chk(defs[qid]["name"] == name, f"{qid}: definitions name differs")
        row = doc["inventory"]
        chk(row["unservedCapabilities"] == [c for c in defs[qid]["capabilities"] if c not in SERVED], f"{qid}: unserved capability list wrong")
        chk(row in inv["quests"], f"{qid}: inventory drift")
        expected = [b["questBattleId"] for b in cls.get(qid, {}).get("questBattles", [])]
        chk([b["id"] for b in row["questBattles"]] == expected, f"{qid}: battle list drift")
        for b in row["questBattles"]:
            bid = b["id"]
            src = load(a.root, f"data/original-client/quest-battles/{bid}.json")
            chk(src["quest"]["id"] == qid and qid not in bound, f"{qid}: review instance gate")
            chk(b["entry"] == {k: src["entry"][k] for k in ("headScene", "promptScene", "confidence")}, f"{qid}: entry mismatch")
            chk(any(t.startswith(f"QB{bid}: absent from instance-bindings.json") for t in row["instanceBlockers"]), f"{qid}: missing instance blocker")
        chk(len(row["instanceBlockers"]) == len(expected) and held.get(qid, {}).get("instanceBlockers") == row["instanceBlockers"], f"{qid}: held battle mismatch")
        chk(bool(row["instanceBlockers"]) or bool(row["unservedCapabilities"]) or bool(row["coverageBlockedBy"]) or qid in playable, f"{qid}: no blocker recorded and not playable")
        if qid in cls:
            k = cls[qid]
            chk([p["id"] for p in k["requirements"]["previousQuests"]] == row["previous"], f"{qid}: previous quests differ from class file")
            act = k["rewards"]["action"]
            chk((act or {}).get("id") == (row["rewards"]["action"] or {}).get("id"), f"{qid}: reward action differs")
        if qid in ACTIONS:
            chk(row["rewards"]["action"] == {"id": ACTIONS[qid][0], "name": ACTIONS[qid][1]}, f"{qid}: expected reward action {ACTIONS[qid]}")
        chk(row["coverageStatus"] == cov[qid]["status"], f"{qid}: coverage status drifted (rerun build)")
    chk(len(inv["quests"]) == len(SCH) + len(PRE), "inventory quest count")
    for r in reg["register"]:
        q = r["questId"]; caps = defs[q]["capabilities"]
        chk(all(c in SERVED for c in caps), f"register {q}: unserved capability")
        chk(not cov[q]["blockedBy"], f"register {q}: coverage blockedBy not empty")
        chk(q not in playable, f"register {q}: already in playable.json")
    chk(not reg["register"], "register is expected to be empty today (instance and content blockers remain); update STATUS if this changed")
    # job unlock chain shape: 66633 needs 65997 + 66049 (all); each later SCH quest needs its predecessor
    chain = [66633, 66634, 66635, 66636, 66637, 66638]
    for i, qid in enumerate(chain[1:], 1): chk(cls[qid]["requirements"]["previousQuests"][0]["id"] == chain[i - 1], f"{qid}: chain predecessor")
    chk([p["id"] for p in cls[66633]["requirements"]["previousQuests"]] == [65997, 66049], "66633 prerequisites")
    for m in bad: print("FAIL", m)
    print("job-SCH check:", "OK" if not bad else f"{len(bad)} failures")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
