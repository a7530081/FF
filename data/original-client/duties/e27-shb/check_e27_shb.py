"""Checker for data/original-client/duties/e27-shb (lane c5-shb-duties, Shadowbringers MSQ duties and trials).

Default-off data: the checker fails if any file is registered/enabled or carries a finalDeathBinding.
Re-reads every boss name from the installed TC BNpcName sheet (Column0) and BNpcBase (Column3 ModelChara, Column10 rank)
when the sheets are present, the CFC facts from data/original-client/catalogue/duties.json and the clear steps from
data/story/msq/quests/<id>.json.  replay() is the offline reference for the death-credit rule.
Run: python -I -B -X utf8 check_e27_shb.py [--selftest]   (repo root = E27_REPO or three folders up)
Same rule set as data/original-client/duties/e27-hw (lane c5-hw-duties); the held/open entries and the two quests that
carry two duties (69179, 69190) are re-derived from data/story as well.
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


def derive_clear(qid, terr, full=False):
    q = json.loads((REPO / "data/story/msq/quests" / ("%d.json" % qid)).read_text(encoding="utf8"))
    out = []
    todos = q["objectives"]["todos"]
    for i, t in enumerate(todos):
        if 5010000 in {x["id"] for x in t["targets"]} and terr in {d["territoryId"] for d in t["levelDetails"]}:
            if full:
                seqrow = [x for x in q["objectives"]["sequences"] if x["seq"] == t["completesSeq"]]
                ok = bool(seqrow) and any(l["id"] == 5010000 and l["todoIndex"] == t["index"] for l in seqrow[0]["listeners"])
                out.append((qid, t["completesSeq"], todos[i + 1]["completesSeq"] if i + 1 < len(todos) else None, ok))
            else:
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
        full = []
        for q in d["entry"]["msqQuests"]:
            full += derive_clear(q["id"], d["territoryType"], full=True)[0]
        gotf = [(s.get("quest"), s.get("acceptedAtSeq"), s.get("advancesToSeq"), True) for s in c["clearSequence"]]
        if gotf != full:
            bad.append("%s: acceptedAtSeq/advancesToSeq or listener sequence differ from data/story %r" % (tag, full))
        if [list(x) for x in got] != listed.get(fn, {}).get("clearSequence"):
            bad.append(tag + ": register clearSequence differs")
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
    for h in reg["heldOrOpen"]:
        k = cat.get(h["cfc"])
        if not k or k["name"] != h["tcName"] or k["territoryType"] != h["territoryType"] or k["members"]["totalPlayers"] != h["party"] \
                or k["levelSync"] != h["levelSync"] or k["itemLevelSync"] != h["itemLevelSync"]:
            bad.append("held %s: facts differ from catalogue" % h["cfc"])
            continue
        want = []
        for q in h["quests"]:
            want += derive_clear(q, h["territoryType"])[0]
        if [list(x) for x in want] != h["clearSequence"] or not want:
            bad.append("held %s: clearSequence differs from data/story" % h["cfc"])
        if len(h["bodyCandidates"]) < 2:
            bad.append("held %s: fewer than two body candidates (should be bound or open)" % h["cfc"])
        if sh:
            if h["nameCandidate"]["displayName"] != sh["names"].get(h["nameCandidate"]["bnpcNameId"], {}).get("Column0"):
                bad.append("held %s: name text differs from sheet" % h["cfc"])
            for x in h["bodyCandidates"]:
                br = sh["bases"].get(x["bnpcBase"])
                if x["bnpcNameId"] != h["nameCandidate"]["bnpcNameId"] or not br or br["Column10"] != 2 or br["Column3"] == HELPER_MC:
                    bad.append("held %s: body %d is not a rank-2 non-helper body of the candidate name" % (h["cfc"], x["bnpcBase"]))
    # two duties under one quest: every pair re-derived, and the stages differ
    steps_by_cfc = {d["cfc"]: [tuple(x) for x in d["clearSequence"]] for d in reg["duties"] + reg["heldOrOpen"]}
    for pair in reg.get("sameQuestTwoDuties", []):
        seen = set()
        for cfc, seq in pair["duties"]:
            if (pair["quest"], seq) not in steps_by_cfc.get(cfc, []):
                bad.append("sameQuest %d: CFC %d step %d not in its clearSequence" % (pair["quest"], cfc, seq))
            if seq in seen:
                bad.append("sameQuest %d: two duties share stage %d" % (pair["quest"], seq))
            seen.add(seq)
    for s in reg["soloBattlesOpen"]:
        k = cat.get(s["cfc"])
        if not k or k["name"] != s["tcName"] or k["members"]["totalPlayers"] != 1:
            bad.append("solo %s: not a one-player catalogue row with this name" % s["cfc"])
        if sh and sh["ic"].get(s["instanceContent"], {}).get("Column47") != s["cfc"]:
            bad.append("solo %s: InstanceContent row does not point at this CFC" % s["cfc"])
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
            # accepted only while the quest is AT the listener's sequence (objectives.sequences; DutyQuestResults.cs
            # accepts when progress.Seq is in clearSequence); it moves the quest to the next todo's sequence
            if seq.get(s["quest"]) == s["acceptedAtSeq"]:
                seq[s["quest"]] = s["advancesToSeq"]
                credited.append((s["quest"], s["acceptedAtSeq"]))
    return seq, credited


def selftest(docs, reg, sh):
    fn = sorted(docs)[0]
    muts = [
        ("registered", lambda d: d["registration"].__setitem__("registered", True)),
        ("binding", lambda d: d["completion"].__setitem__("finalDeathBinding", {"x": 1})),
        ("seq", lambda d: d["completion"]["clearSequence"][0].__setitem__("completesSeq", 99)),
        ("accept-seq", lambda d: d["completion"]["clearSequence"][0].__setitem__("acceptedAtSeq", d["completion"]["clearSequence"][0]["acceptedAtSeq"] - 1)),
        ("advance-seq", lambda d: d["completion"]["clearSequence"][0].__setitem__("advancesToSeq", 99)),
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
    rmuts = [
        ("reg-on", lambda r: r.__setitem__("registered", True)),
        ("held-seq", lambda r: r["heldOrOpen"][0]["clearSequence"][0].__setitem__(1, 99)),
        ("held-one-body", lambda r: r["heldOrOpen"][0].__setitem__("bodyCandidates", r["heldOrOpen"][0]["bodyCandidates"][:1])),
        ("held-party", lambda r: r["heldOrOpen"][0].__setitem__("party", 5)),
        ("same-stage", lambda r: r["sameQuestTwoDuties"][0]["duties"][1].__setitem__(1, r["sameQuestTwoDuties"][0]["duties"][0][1])),
        ("solo-cfc", lambda r: r["soloBattlesOpen"][0].__setitem__("tcName", "X")),
    ]
    for label, m in rmuts:
        rr = copy.deepcopy(reg)
        m(rr)
        if not check(docs, rr, sh):
            missed.append(label)
    return len(muts) + len(rmuts), missed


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
