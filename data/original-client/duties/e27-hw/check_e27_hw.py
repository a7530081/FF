"""Checker for data/original-client/duties/e27-hw (lane c5-hw-duties, Heavensward MSQ duties).

Default-off data: the checker fails if any file is registered/enabled or carries a finalDeathBinding.
Re-reads every boss name from the installed TC BNpcName sheet (Column0) and BNpcBase (Column3 ModelChara, Column10 rank)
when the sheets are present, the CFC facts from data/original-client/catalogue/duties.json and the clear steps from
data/story/msq/quests/<id>.json.  replay() is the offline reference for the death-credit rule.
Run: python -I -B -X utf8 check_e27_hw.py [--selftest]   (repo root = E27_REPO or three folders up)
"""
import copy, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("E27_REPO") or HERE.parents[3])
TABLES = Path(os.environ.get("E27_TABLES") or REPO.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")
HELPER_MC = 480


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
    out = []
    for t in q["objectives"]["todos"]:
        if 5010000 in {x["id"] for x in t["targets"]} and terr in {d["territoryId"] for d in t["levelDetails"]}:
            out.append((qid, t["completesSeq"]))
    return out, q["name"]


def check(docs, reg, sh):
    bad = []
    cat = {d["id"]: d for d in json.loads((REPO / "data/original-client/catalogue/duties.json").read_text(encoding="utf8"))["duties"]}
    listed = {d["file"]: d for d in reg["duties"]}
    if reg.get("enabled") or reg.get("registered"):
        bad.append("register.json switched on")
    held = {h["cfc"] for h in reg["heldOrOpen"]} | {s["cfc"] for s in reg["soloBattlesOpen"]}
    for fn, d in docs.items():
        tag = fn
        cfc = d["cfc"]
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
        # clear sequence re-derived
        want = []
        for q in d["entry"]["msqQuests"]:
            w, name = derive_clear(q["id"], d["territoryType"])
            want += w
            if q["tcName"] != name:
                bad.append("%s: quest %d name %r != %r" % (tag, q["id"], q["tcName"], name))
        got = [(s["quest"], s["completesSeq"]) for s in c["clearSequence"]]
        if not got or got != want:
            bad.append("%s: clearSequence %r != data/story %r" % (tag, got, want))
        if [list(x) for x in got] != listed.get(fn, {}).get("clearSequence"):
            bad.append(tag + ": register clearSequence differs")
        for s in c["clearSequence"]:
            todos = json.loads((REPO / "data/story/msq/quests" / ("%d.json" % s["quest"])).read_text(encoding="utf8"))["objectives"]["todos"]
            want_next = todos[s["todoIndex"] + 1]["completesSeq"] if s["todoIndex"] + 1 < len(todos) else None
            try:
                have_next = next_seq(d, s)
            except ValueError:
                have_next = None
            if want_next is None or have_next != want_next:
                bad.append("%s: next seq after quest %d todo %d is %r, data/story %r" % (tag, s["quest"], s["todoIndex"], have_next, want_next))
        b = d["boss"]
        f = b["finalBody"]
        rule = b["deathCreditRule"]
        if not f or rule["requireNameId"] != f["bnpcNameId"] or rule["requireBaseId"] != f["bnpcBase"] or b["bnpcNameId"] != f["bnpcNameId"]:
            bad.append(tag + ": final body / death rule inconsistent")
            continue
        others = [x for x in b["midBosses"] + b["helperBodiesWithBossNames"] + b["otherRank2Bodies"] + b["heldBodies"]]
        if any((x["bnpcNameId"], x["bnpcBase"]) == (f["bnpcNameId"], f["bnpcBase"]) for x in others):
            bad.append(tag + ": final body also listed as non-crediting body")
        if b["placement"]["status"] != "OPEN":
            bad.append(tag + ": placement claimed without native evidence")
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
    quest_seq: {quest: current seq}. Returns new seq map and the list of credited steps.  Kinds: 'death', 'leave'."""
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
            # completesSeq is the sequence in which the 5010000 todo is ACTIVE (MEASURED: objectives.sequences of the
            # quest hold the 5010000 listener in that seq). The clear is accepted while the quest is AT completesSeq,
            # as DutyQuestResults.cs does (Sequences.Contains(progress.Seq)), and moves it to the next todo's seq.
            if seq.get(s["quest"]) == s["completesSeq"]:
                seq[s["quest"]] = next_seq(doc, s)
                credited.append((s["quest"], s["completesSeq"]))
    return seq, credited


def next_seq(doc, step):
    """Seq of the todo after the clear todo (the postResult 5020000 step of the same quest, todoIndex + 1)."""
    for p in doc["completion"]["postResult"]:
        if p["quest"] == step["quest"] and p["todoIndex"] == step["todoIndex"] + 1:
            return p["completesSeq"]
    raise ValueError("no next todo for quest %d todo %d" % (step["quest"], step["todoIndex"]))


def selftest(docs, reg, sh):
    fn = sorted(docs)[0]
    muts = [
        ("registered", lambda d: d["registration"].__setitem__("registered", True)),
        ("binding", lambda d: d["completion"].__setitem__("finalDeathBinding", {"x": 1})),
        ("seq", lambda d: d["completion"]["clearSequence"][0].__setitem__("completesSeq", 99)),
        ("next-seq", lambda d: d["completion"]["postResult"][0].__setitem__("completesSeq", 99)),
        ("party", lambda d: d["party"].__setitem__("total", 3)),
        ("helper-as-final", lambda d: d["boss"]["midBosses"].append(copy.deepcopy(d["boss"]["finalBody"]))),
        ("rule", lambda d: d["boss"]["deathCreditRule"].__setitem__("requireBaseId", 434)),
        ("placement", lambda d: d["boss"]["placement"].__setitem__("status", "MEASURED")),
        ("ilvl", lambda d: d.__setitem__("itemLevelSync", 999)),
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
    return len(muts), missed


def main():
    docs, reg = load_docs()
    sh = sheets()
    bad = check(docs, reg, sh)
    print("checked %d duty files (sheets %s), %d issues" % (len(docs), "read" if sh else "absent: sheet checks skipped", len(bad)))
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
