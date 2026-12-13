"""Checker for data/original-client/duties/e27-dt (lane c5-dt-duties, Dawntrail 黃金遺產 MSQ duties and trials).

Default-off data: the checker fails if any file is registered/enabled or carries a finalDeathBinding.
Re-reads every boss name from the installed TC BNpcName sheet (Column0) and BNpcBase (Column3 ModelChara, Column10 rank)
when the sheets are present, the CFC facts from data/original-client/catalogue/duties.json and the clear steps from
data/story/msq/quests/<id>.json.  replay() is the offline reference for the death-credit rule.
Run: python -I -B -X utf8 check_e27_dt.py [--selftest]   (repo root = E27_REPO or three folders up)
"""
import copy, json, os, re, sys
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
            "ic": read_sheet(TABLES, "InstanceContent").rows, "enpc": read_sheet(TABLES, "ENpcResident", source_columns={0}).rows,
            "txt": read_sheet(TABLES, "InstanceContentTextData").rows}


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


def derive_msq_duties():
    """CFC ids named (INSTANCEDUNGEON#) by the Dawntrail MSQ projection (data/story/msq/quests, expansion.id 5)."""
    out = set()
    for p in (REPO / "data/story/msq/quests").glob("*.json"):
        q = json.loads(p.read_text(encoding="utf8"))
        if q["expansion"]["id"] == 5:
            out |= {x["cfcId"] for x in q["content"]["instanceContent"]}
    return out


def check(docs, reg, sh):
    bad = []
    if set(reg["msqSet"]["dutiesNamed"]) != derive_msq_duties():
        bad.append("msqSet.dutiesNamed differs from data/story/msq/quests")
    covered = {d["cfc"] for d in reg["duties"]} | {h["cfc"] for h in reg["heldOrOpen"]} | {x["cfc"] for x in reg["crossExpansionCredit"]}
    if covered != set(reg["msqSet"]["dutiesNamed"]):
        bad.append("register does not cover every MSQ duty exactly once")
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
        want_dawn = [(x["dawnContentRow"], [m["enpcResidentId"] for m in x["memberNpcRows"]]) for x in k.get("dawn", [])]
        got_dawn = [(x["dawnContentRow"], [m["enpcResidentId"] for m in x["members"]]) for x in d["party"]["dutySupport"]]
        if want_dawn != got_dawn:
            bad.append(tag + ": Duty Support rows differ from catalogue")
        if sh:
            for x in d["party"]["dutySupport"]:
                for m in x["members"]:
                    if m["name"] != sh["enpc"].get(m["enpcResidentId"], {}).get("Column0"):
                        bad.append("%s: Duty Support member %d name differs from ENpcResident" % (tag, m["enpcResidentId"]))
            for o in d["objectiveText"]["rows"]:
                if o["text"] != sh["txt"].get(o["id"], {}).get("Column0"):
                    bad.append("%s: objective row %d differs from InstanceContentTextData" % (tag, o["id"]))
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
        gotf = [(s["quest"], s["acceptedAtSeq"], s["advancesToSeq"], True) for s in c["clearSequence"]]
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
        an = b.get("arenaAnchor") or {}
        if an.get("status") not in ("OPEN", "arena-anchor-only"):
            bad.append(tag + ": arenaAnchor status must stay OPEN or arena-anchor-only")
        if an.get("status") == "arena-anchor-only" and not (an.get("nearestExitEObj") or {}).get("distanceToBossSample", 999) < 30:
            bad.append(tag + ": arena anchor is not near the observed boss sample")
        if re.search(r'(?i)[a-z]:[\\/]', json.dumps(d)):
            bad.append(tag + ": absolute local path in data")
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
        if h["state"] not in ("held", "open") or not h["bodyCandidates"] or len(h["bodyCandidates"]) < 2:
            bad.append("held %d: needs >=2 body candidates and state held/open" % h["cfc"])
        want = []
        for q in h["quests"]:
            want += derive_clear(q, h["territoryType"])[0]
        if [tuple(x) for x in h["clearSequence"]] != want:
            bad.append("held %d: clearSequence differs from data/story" % h["cfc"])
        if sh:
            for x in h["bodyCandidates"] + h.get("otherBodies", []):
                if x["displayName"] != sh["names"].get(x["bnpcNameId"], {}).get("Column0"):
                    bad.append("held %d: name %d text differs from sheet" % (h["cfc"], x["bnpcNameId"]))
    for s_ in reg["soloBattlesOpen"]:
        k = cat.get(s_["cfc"]) if s_["cfc"] else None
        if not k or k["territoryType"] != s_["territoryType"] or k["members"]["totalPlayers"] != 1 or \
                not any(r["quest"] == s_["quest"] and r["arg"] == s_["arg"] for r in k.get("questBattleReferences") or []):
            bad.append("solo %s: CFC/territory/questBattle reference differs from catalogue" % s_["quest"])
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
        ("dawn", lambda d: d["party"].__setitem__("dutySupport", [])),
        ("anchor", lambda d: d["boss"]["arenaAnchor"].__setitem__("status", "MEASURED")),
        ("abspath", lambda d: d["boss"]["arenaAnchor"].__setitem__("source", 'Z' + chr(58) + '/example/x.json')),
    ]
    if sh:
        muts += [("name", lambda d: d["boss"].__setitem__("displayName", d["boss"]["displayName"] + "X")),
                 ("rank", lambda d: d["boss"]["finalBody"].__setitem__("rank", 6)),
                 ("strip-space", lambda d: d["boss"].__setitem__("displayName", d["boss"]["displayName"] + " ")),
                 ("dawn-name", lambda d: d["party"]["dutySupport"][0]["members"][0].__setitem__("name", "X")),
                 ("objective", lambda d: d["objectiveText"]["rows"][-1].__setitem__("text", "X"))]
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
