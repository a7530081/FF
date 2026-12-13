"""Checker for data/original-client/duties/e27-ew (lane c5-ew-duties, Endwalker MSQ duties and trials).

Default-off data: the checker fails if any file is registered/enabled or carries a finalDeathBinding.
Re-reads every boss name from the installed TC BNpcName sheet (Column0) and BNpcBase (Column3 ModelChara, Column10 rank)
when the sheets are present, the CFC facts from data/original-client/catalogue/duties.json and the clear steps from
data/story/msq/quests/<id>.json.  replay() is the offline reference for the death-credit rule.
Stage convention: credit only while the quest sequence equals atSeq (the 5010000 todo's completesSeq value), then the
quest moves to nextSeq (the following todo's value), as src/Reimagined.Runs/DutyQuestResults.cs reads it.
Run: python -I -B -X utf8 check_e27_ew.py [--selftest]   (repo root = E27_REPO or three folders up)
"""
import copy, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("E27_REPO") or HERE.parents[3])
TABLES = Path(os.environ.get("E27_TABLES") or REPO.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")
HELPER_MC = 480
ABS = re.compile(r"[A-Za-z]:[\\/]")


def load_docs(folder=HERE):
    docs = {}
    for p in sorted(folder.glob("cfc-*.json")):
        docs[p.name] = json.loads(p.read_text(encoding="utf8"))
    reg = json.loads((folder / "register.json").read_text(encoding="utf8"))
    return docs, reg


def sheets():
    if not TABLES.exists():
        return None
    sys.path.insert(0, str(REPO / "tools/job_audit"))
    from local_excel import read_sheet
    return {"names": read_sheet(TABLES, "BNpcName", source_columns={0}).rows, "bases": read_sheet(TABLES, "BNpcBase").rows,
            "ic": read_sheet(TABLES, "InstanceContent").rows}


def derive_clear(qid, terr):
    q = json.loads((REPO / "data/story/msq/quests" / ("%d.json" % qid)).read_text(encoding="utf8"))
    todos = q["objectives"]["todos"]
    out = []
    for i, t in enumerate(todos):
        if 5010000 in {x["id"] for x in t["targets"]} and terr in {d["territoryId"] for d in t["levelDetails"]}:
            out.append((qid, t["completesSeq"], todos[i + 1]["completesSeq"] if i + 1 < len(todos) else None))
    return out, q["name"]


def check(docs, reg, sh):
    bad = []
    cat = {d["id"]: d for d in json.loads((REPO / "data/original-client/catalogue/duties.json").read_text(encoding="utf8"))["duties"]}
    listed = {d["file"]: d for d in reg["duties"]}
    if reg.get("enabled") or reg.get("registered"):
        bad.append("register.json switched on")
    if ABS.search(json.dumps(reg, ensure_ascii=False)):
        bad.append("register.json holds an absolute path")
    held = {h["cfc"] for h in reg["heldOrOpen"]} | {s["cfc"] for s in reg["soloBattlesOpen"]}
    for h in reg["heldOrOpen"]:
        k = cat.get(h["cfc"])
        want = []
        for q in h["quests"]:
            want += [[a, b] for a, b, _ in derive_clear(q, h["territoryType"])[0]]
        if not k or k["territoryType"] != h["territoryType"] or h["clearSequence"] != want:
            bad.append("held %d: territory or clearSequence differs from catalogue/data/story" % h["cfc"])
    for fn, d in docs.items():
        tag = fn
        cfc = d["cfc"]
        if ABS.search(json.dumps(d, ensure_ascii=False)):
            bad.append(tag + ": absolute path in data")
        if fn not in listed:
            bad.append(tag + ": not in register.json duties")
        if cfc in held:
            bad.append(tag + ": also listed as held/open")
        r = d["registration"]
        if r["enabled"] or r["registered"] or r["state"] != "registered-inert":
            bad.append(tag + ": registration not inert")
        c = d["completion"]
        if c["enabled"] or c["finalDeathBinding"] is not None:
            bad.append(tag + ": completion switched on")
        k = cat.get(cfc)
        if not k:
            bad.append(tag + ": CFC missing in catalogue")
            continue
        for a, b in (("tcName", "name"), ("territoryType", "territoryType"), ("levelSync", "levelSync"), ("levelRequired", "classJobLevelRequired"),
                     ("itemLevelRequired", "itemLevelRequired"), ("itemLevelSync", "itemLevelSync"), ("allowUndersized", "allowUndersized")):
            if d[a] != k[b]:
                bad.append("%s: %s %r != catalogue %r" % (tag, a, d[a], k[b]))
        if d["party"]["total"] != k["members"]["totalPlayers"]:
            bad.append(tag + ": party size differs from catalogue")
        want = []
        for q in d["entry"]["msqQuests"]:
            w, name = derive_clear(q["id"], d["territoryType"])
            want += w
            if q["tcName"] != name:
                bad.append("%s: quest %d name %r != %r" % (tag, q["id"], q["tcName"], name))
        got = [(s["quest"], s["atSeq"], s["nextSeq"]) for s in c["clearSequence"]]
        if len(got) != 1 or got != want or any(x[1] in (None, 0, 255) or x[2] is None for x in got):
            bad.append("%s: clearSequence %r != data/story %r" % (tag, got, want))
        if [[x[0], x[1]] for x in got] != listed.get(fn, {}).get("clearSequence"):
            bad.append(tag + ": register clearSequence differs")
        b = d["boss"]
        f = b["finalBody"]
        rule = b["deathCreditRule"]
        if not f or rule["requireNameId"] != f["bnpcNameId"] or rule["requireBaseId"] != f["bnpcBase"] or b["bnpcNameId"] != f["bnpcNameId"]:
            bad.append(tag + ": final body / death rule inconsistent")
            continue
        if listed.get(fn, {}).get("bnpcBase") != f["bnpcBase"] or listed.get(fn, {}).get("bnpcNameId") != f["bnpcNameId"]:
            bad.append(tag + ": register boss differs")
        others = b["midBosses"] + b["helperBodiesWithBossNames"] + b["otherRank2Bodies"] + b["heldBodies"] + b["otherSameNameBodies"]
        if any((x["bnpcNameId"], x["bnpcBase"]) == (f["bnpcNameId"], f["bnpcBase"]) for x in others):
            bad.append(tag + ": final body also listed as non-crediting body")
        if b["placement"]["status"] != "OPEN" or b["placement"]["lookup"]["finalBaseInstances"]:
            bad.append(tag + ": placement claimed without a reviewed native anchor")
        if sh:
            row = sh["ic"].get(d["instanceContent"])
            if not row or row["Column47"] != cfc:
                bad.append(tag + ": InstanceContent row does not point at this CFC")
            if b["displayName"] != sh["names"].get(b["bnpcNameId"], {}).get("Column0"):
                bad.append(tag + ": boss displayName differs from BNpcName Column0")
            for x in [f] + others:
                br = sh["bases"].get(x["bnpcBase"])
                if x["displayName"] != sh["names"].get(x["bnpcNameId"], {}).get("Column0"):
                    bad.append("%s: name %d text differs from sheet" % (tag, x["bnpcNameId"]))
                if not br or br["Column3"] != x["modelChara"] or br["Column10"] != x["rank"]:
                    bad.append("%s: base %d ModelChara/rank differ from sheet" % (tag, x["bnpcBase"]))
            for x in b["alsoNameRows"]:
                if x["displayName"] != sh["names"].get(x["bnpcNameId"], {}).get("Column0"):
                    bad.append("%s: alsoName %d text differs from sheet" % (tag, x["bnpcNameId"]))
            fb = sh["bases"].get(f["bnpcBase"], {})
            if fb.get("Column10") != 2 or fb.get("Column3") == HELPER_MC:
                bad.append(tag + ": final base is not a rank-2 non-helper body")
            for x in b["helperBodiesWithBossNames"]:
                if sh["bases"].get(x["bnpcBase"], {}).get("Column3") != HELPER_MC:
                    bad.append(tag + ": helper list holds a non-helper base")
    for fn in listed:
        if fn not in docs:
            bad.append("register lists missing file " + fn)
    return bad


def replay(doc, events, quest_seq):
    """Offline reference for the death-credit rule. events: list of (kind, territory, nameId, baseId).
    quest_seq: {quest: current seq}. Returns new seq map and the list of credited (quest, atSeq).  Kinds: 'death', 'leave'."""
    seq = dict(quest_seq)
    rule = doc["boss"]["deathCreditRule"]
    terr = doc["territoryType"]
    credited, cleared, inside = [], False, True
    for kind, t, nid, bid in events:
        if kind == "leave":
            inside = False
            continue
        if kind != "death" or not inside or cleared or t != terr:
            continue
        if (nid, bid) != (rule["requireNameId"], rule["requireBaseId"]):
            continue
        cleared = True
        for s in doc["completion"]["clearSequence"]:
            if seq.get(s["quest"]) == s["atSeq"]:
                seq[s["quest"]] = s["nextSeq"]
                credited.append((s["quest"], s["atSeq"]))
    return seq, credited


def selftest(docs, reg, sh):
    fn = sorted(docs)[0]
    muts = [
        ("registered", lambda d: d["registration"].__setitem__("registered", True)),
        ("binding", lambda d: d["completion"].__setitem__("finalDeathBinding", {"x": 1})),
        ("seq", lambda d: d["completion"]["clearSequence"][0].__setitem__("atSeq", 99)),
        ("next", lambda d: d["completion"]["clearSequence"][0].__setitem__("nextSeq", None)),
        ("party", lambda d: d["party"].__setitem__("total", 3)),
        ("helper-as-final", lambda d: d["boss"]["midBosses"].append(copy.deepcopy(d["boss"]["finalBody"]))),
        ("rule", lambda d: d["boss"]["deathCreditRule"].__setitem__("requireBaseId", 9020)),
        ("placement", lambda d: d["boss"]["placement"].__setitem__("status", "MEASURED")),
        ("ilvl", lambda d: d.__setitem__("itemLevelSync", 999)),
        ("abspath", lambda d: d.__setitem__("source", "D:\\Download\\nj4h96\\x.json")),
    ]
    if sh:
        muts += [("name", lambda d: d["boss"].__setitem__("displayName", d["boss"]["displayName"] + "X")),
                 ("rank", lambda d: d["boss"]["finalBody"].__setitem__("rank", 6))]
    missed = []
    for label, m in muts:
        dd = copy.deepcopy(docs)
        m(dd[fn])
        if not check(dd, reg, sh):
            missed.append(label)
    r2 = copy.deepcopy(reg)
    r2["heldOrOpen"][0]["clearSequence"][0][1] += 1
    n = len(muts) + 1
    if not check(docs, r2, sh):
        missed.append("held-seq")
    return n, missed


def main():
    docs, reg = load_docs()
    sh = sheets()
    bad = check(docs, reg, sh)
    print("checked %d duty files, %d held/open, %d solo (sheets %s), %d issues" % (
        len(docs), len(reg["heldOrOpen"]), len(reg["soloBattlesOpen"]), "read" if sh else "absent: sheet checks skipped", len(bad)))
    for b in bad:
        print("  " + b)
    rc = 1 if bad else 0
    if "--selftest" in sys.argv:
        n, missed = selftest(docs, reg, sh)
        print("selftest %d/%d mutations detected%s" % (n - len(missed), n, (" missed: " + ", ".join(missed)) if missed else ""))
        rc |= 1 if missed else 0
    return rc


if __name__ == "__main__":
    sys.exit(main())
