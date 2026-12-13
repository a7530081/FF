#!/usr/bin/env python
"""Lane gap-order-1 checker (read-only).  Usage: check_gap_order_1.py [--root REPO] [--no-sheets] [--write-register PATH] [--json]

Re-derives, from local data only, the scene-pin verdicts of the order-dp rows of the 14 quests this lane analysed and
fails when register.json or a definition file is stale.  Evidence labels: MEASURED (file / sheet row read here),
INFERRED (rule over MEASURED facts), OPEN.  Nothing here runs the game; no client behaviour is claimed.
"""
import argparse, glob, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLES = Path(os.environ.get("E27_TC_TABLES", "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd"))  # read-only TC named_tables; override with --tables or E27_TC_TABLES
GENERIC_KEYS = {"NPC", "NPCA", "NPCB", "NPCC", "NPCD", "NPCE", "NPCF", "ENPC", "SYSTEM", "POP_MESSAGE"}
SLICE_RULE = ("quest-status.json entries whose reason mentions 'order-dp' or 'order alone', sorted by id, index % 6 == 0 "
              "(slice 1 of 6); 173 entries -> 29")
ANALYSED = [65749, 65902, 65965, 66005, 66236, 66323, 66391, 66447, 66492, 66540, 66660, 66888, 67115, 69408]
# Hand-coded content pins.  `needs` are machine-checked against data/story/scenes/<id>.json (decoded TC script).
CONTENT_PINS = {
    66236: [
        dict(seq=1, actor=1000168, scene=3, define="ACTOR0", hook_seq="SEQ_1",
             needs=[("has", 1, "NpcTrade"), ("has", 2, "PlayCutScene"), ("lacks", 2, "Talk"), ("has", 3, "Talk"), ("lacks", 3, "NpcTrade"),
                    ("has", 4, "NameMyChocobo")],
             why="scene 1 is the NpcTrade scene (seq1 hand-over, already structure-pinned); scene 2 is a bare cutscene (NCUT0) with no speaker, so it has no listener row of its own and follows the trade; "
                 "scene 3 is the next plain Talk scene and lies before scene 4 (NameMyChocobo); IsAcceptEvent returns true for ACTOR0 at SEQ_1"),
        dict(seq=2, actor=1006001, scene=4, define="ACTOR2", hook_seq="SEQ_2",
             needs=[("has", 4, "NameMyChocobo"), ("has", 4, "Talk")],
             why="scene 4 is the only scene with NameMyChocobo (the 'name the chocobo' todo of seq 2) and speaks the CHOCOBO text key; IsAcceptEvent returns true for ACTOR2 at SEQ_2"),
        dict(seq=2, actor=1000136, scene=5, define="ACTOR1", hook_seq="SEQ_2",
             needs=[("has", 4, "NameMyChocobo"), ("has", 5, "Talk"), ("lacks", 5, "NameMyChocobo"), ("has", 6, "QuestReward")],
             why="scene 5 is the plain Talk scene between the NameMyChocobo scene (4) and the QuestReward scene (6); IsAcceptEvent returns true for ACTOR1 at SEQ_2"),
    ],
    65965: [
        dict(seq=1, actor=2005045, scene=6, define="EOBJECT0", hook_seq="SEQ_1", announce=True,
             needs=[("has", 6, "PlayQuestGimmickReaction"), ("has", 6, "FadeOut"), ("lacks", 6, "Talk"), ("has", 7, "PlayCutScene"), ("lacks", 7, "PlayQuestGimmickReaction")],
             why="the quest has 15 listener rows and 17 scenes 2..18 minus the two listener-less scenes 7 (bare cutscene N_01) and 14; scene 6 is the only scene with PlayQuestGimmickReaction "
                 "(the eobj reaction) and fades out into scene 7; IsAcceptEvent and IsAnnounce are true for EOBJECT0 at SEQ_1 only (INFERRED: scene 7 is the continuation played after scene 6)"),
    ],
}


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def norm_key(k):
    return re.sub(r"\d+$", "", k or "")


class Ctx:
    def __init__(self, root):
        self.root = Path(root)
        self.q = self.root / "data/original-client/quests"
        self.sapphire_root = self.root / "work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest"
        self._sap = None

    def scenes(self, qid):
        return jload(self.q / f"scenes/{qid}.json")

    def dec(self, qid):
        return jload(self.root / f"data/story/scenes/{qid}.json")

    def definition(self, qid):
        if not hasattr(self, "_defs"):
            self._defs = {x["questId"]: x for x in jload(self.q / "definitions-e25d.json")["quests"]}
        return self._defs[qid]

    def sapphire_file(self, qid):
        if not self.sapphire_root.exists():
            return None
        if self._sap is None:
            self._sap = {}
            for p in self.sapphire_root.rglob("*.cpp"):
                m = re.search(r"// Quest ID: (\d+)", p.read_text(encoding="utf-8", errors="replace"))
                if m:
                    self._sap[int(m.group(1))] = p
        return self._sap.get(qid)


def sapphire_map(path):
    t = Path(path).read_text(encoding="utf-8")
    consts = {n: int(v) for n, v in re.findall(r"static constexpr auto (\w+)\s*=\s*(\d+)", t)}
    seqs = {n: int(v) for n, v in re.findall(r"\b(Seq\w+)\s*=\s*(\d+)", t)}
    seqs["SeqFinish"] = 255
    out, actor, seq = [], None, None
    for ln in t.splitlines():
        m = re.match(r"\s*case (\w+):", ln)
        if m:
            actor, seq = consts.get(m.group(1)), None
        m = re.search(r"getSeq\(\) == (\w+)", ln)
        if m:
            seq = seqs.get(m.group(1))
        m = re.search(r"\bScene(\d{5})\(", ln)
        if m and "void" not in ln and actor is not None:
            out.append((actor, seq, int(m.group(1))))
    return out


def methods(dec, scene):
    for s in dec["scenes"]:
        if s["scene"] == scene:
            return {st["method"] for st in s["steps"]}
    return set()


def scene_keys(dec, scene):
    for s in dec["scenes"]:
        if s["scene"] == scene:
            return {norm_key(st["speakerKey"]) for st in s["steps"] if st["kind"] == "talk" and st.get("speakerKey")}
    return set()


def hook_true(dec, hook, seqname, define):
    """True when the decoded Lua helper `hook` has a plain (no counter gate) branch returning true for define at seqname."""
    h = dec["hooks"].get(hook)
    if not h:
        return False
    for st in h["steps"]:
        c = st.get("condition") or ""
        if f"== {seqname}" in c and re.search(r"p3 == %s\b" % define, c) and "1 <=" not in c and st["args"] == [True]:
            return True
    return False


def accept_branches(dec, define):
    h = dec["hooks"].get("IsAcceptEvent")
    if not h:
        return 0
    return len({(st.get("condition") or "") for st in h["steps"] if re.search(r"p3 == %s\b" % define, st.get("condition") or "") and not re.search(r"not \(p3 == %s\)" % define, st.get("condition") or "")})


def define_of(dec, actor):
    for k, v in dec["defines"].items():
        if v.get("value") == actor and re.match(r"(ACTOR|EOBJECT)\d+$", k):
            return k
    return None


def analyse(cx, qid):
    sc, dec = cx.scenes(qid), cx.dec(qid)
    inter = sc["interactions"]
    est = {}  # actor id -> normalised speaker keys of interactions decided by structure/join/order-exact
    bind = {}
    for i in inter:
        if i["confidence"] in ("structure", "join", "order-exact") and i["trigger"] in ("talk", "talk-issuer"):
            ks = set()
            for s in i["scenes"]:
                ks |= {norm_key(k) for k in s["speakers"]}
            ks.discard("SYSTEM")
            est.setdefault(i["actor"]["id"], set()).update(ks)
            if len(ks) == 1 and i["actor"]["name"]:
                k = next(iter(ks))
                if k not in GENERIC_KEYS:
                    bind.setdefault(k, set()).add(i["actor"]["name"])
    spf = cx.sapphire_file(qid)
    sp = sapphire_map(spf) if spf else None
    pins = {(p["seq"], p["actor"]): p for p in CONTENT_PINS.get(qid, [])}
    rows = []
    for i in inter:
        if i["confidence"] != "order-dp":
            continue
        a, seq, head = i["actor"], i["sequence"], i["headScene"]
        row = dict(seq=seq, actorId=a["id"], actorName=a["name"], trigger=i["trigger"], headScene=head, listenerRow=a["listenerRow"],
                   rules=[], evidence=[], sapphire=[], keyOurs=sorted(scene_keys(dec, head)))
        spk = row["keyOurs"]
        if i["trigger"] == "talk" and len(spk) == 1 and spk[0] not in GENERIC_KEYS and bind.get(spk[0]) == {a["name"]}:
            if sum(1 for j in inter if j["sequence"] == seq and j["actor"]["name"] == a["name"]) == 1:
                row["rules"].append("NAME-BIND")
                row["evidence"].append(f"INFERRED: speaker key {spk[0]} is bound to the actor name {a['name']} by a structure/join/order-exact interaction of this quest, and only one interaction of seq {seq} has that actor name")
        if (seq, a["id"]) in pins:
            p = pins[(seq, a["id"])]
            ok = p["scene"] == head
            for kind, sn, m in p["needs"]:
                ok = ok and ((m in methods(dec, sn)) == (kind == "has"))
            d = p["define"]
            ok = ok and hook_true(dec, "IsAcceptEvent", p["hook_seq"], d) and (not p.get("announce") or hook_true(dec, "IsAnnounce", p["hook_seq"], d))
            if ok:
                row["rules"].append("CONTENT")
                row["evidence"].append("INFERRED over MEASURED decoded-script facts: " + p["why"])
            else:
                row["rules"].append("CONTENT-FAILED")
        if sp is not None:
            got = sorted({s for (ac, sq, s) in sp if ac == a["id"] and (sq == seq or sq is None)})
            row["sapphire"] = got
            if got and head in got:
                row["rules"].append("SAPPHIRE-AGREE")
            elif got:
                allk = {k for (ac, sq, s) in sp if ac == a["id"] for k in scene_keys(dec, s)}
                e = est.get(a["id"], set())
                k_ok = len(allk) == 1 and (not e or e == allk)
                if i["trigger"] == "talk" and k_ok and set(spk) != allk:
                    row["rules"].append("KEY-CORRECTION")
                    row["correctedScenes"] = got
                    row["evidence"].append("INFERRED: every Sapphire-3.3 (reference tier) scene of actor %d carries the single speaker key %s%s, the current head scene %d carries %s (one NPC speaks under one key); "
                                           "the Sapphire scenes for seq %s are %s" % (a["id"], sorted(allk)[0], "" if not e else " (= the key of its structure/join/order-exact interactions)", head, spk or "none", seq, got))
                else:
                    row["rules"].append("SAPPHIRE-CONFLICT")
        if i["trigger"] == "interact-eobj":
            d = define_of(dec, a["id"])
            row["acceptBranches"] = accept_branches(dec, d) if d else 0
        row["verdict"] = ("pinned" if {"NAME-BIND", "CONTENT"} & set(row["rules"]) else
                          "corrected" if "KEY-CORRECTION" in row["rules"] else
                          "reference-agrees" if "SAPPHIRE-AGREE" in row["rules"] else
                          "conflict-open" if "SAPPHIRE-CONFLICT" in row["rules"] else "open")
        rows.append(row)
    # invariant: one actor speaks under one key (only actors with >=2 single-key talk scenes)
    by = {}
    for i in inter:
        if i["trigger"] == "talk":
            ks = scene_keys(dec, i["headScene"]) - {"SYSTEM"}
            if len(ks) == 1:
                by.setdefault(i["actor"]["id"], []).append((i["sequence"], i["headScene"], next(iter(ks))))
    viol = sorted(a for a, v in by.items() if len({x[2] for x in v}) > 1)
    return dict(questId=qid, name=sc["name"], level=sc["level"], sapphireFile=(str(spf.relative_to(cx.root)).replace("\\", "/") if spf else None),
                keyInconsistentActors=viol, rows=rows)


def lane_cover(cx, qid):
    out = []
    pat = re.compile(r"(?<!\d)%d(?!\d)" % qid)
    for p in sorted(glob.glob(str(cx.root / "work/e27/lanes/*/*.patch"))):
        lane = Path(p).parent.name
        if not re.match(r"(msq-|class-|job-)", lane):
            continue
        cur, hit = None, set()
        with open(p, encoding="utf-8", errors="replace") as patch:
            for ln in patch:
                if ln.startswith("+++ "):
                    cur = ln[6:].strip()
                elif ln.startswith("+") and cur and cur.startswith("data/") and pat.search(ln):
                    hit.add(cur)
        out += [{"lane": lane, "file": f} for f in sorted(hit)]
    return out


def selection(cx):
    st = jload(cx.root / "work/codex/arr-base/quest-status.json")
    grp = sorted([x for x in st if "order-dp" in (x.get("reason") or "") or "order alone" in (x.get("reason") or "")], key=lambda x: x["id"])
    return len(grp), [x for i, x in enumerate(grp) if i % 6 == 0]


def live_measurement(a):
    seqs = {}
    for r in a["rows"]:
        if r["verdict"] in ("open", "conflict-open", "reference-agrees"):
            seqs.setdefault(r["seq"], []).append(r)
    out = []
    for sq, rs in sorted(seqs.items()):
        names = sorted({(r["actorName"] or str(r["actorId"])) for r in rs})
        out.append("quest %d (%s) step seq %s: interact with %s once each (%d rows, head scenes %s) and record the scene id the server must play (EventPlay / scene id) with the visible text/speaker; "
                   "one natural pass at this step settles every row of the seq." % (a["questId"], a["name"], "report" if sq == 255 else sq, "/".join(names[:6]) + ("..." if len(names) > 6 else ""), len(rs),
                                                                               sorted({r["headScene"] for r in rs})[:8]))
    return out


def build_register(cx, with_cover=True):
    total, sl = selection(cx)
    ids = [x["id"] for x in sl]
    covered, analysed = [], []
    for x in sl:
        if x["id"] in ANALYSED:
            continue
        cov = lane_cover(cx, x["id"]) if with_cover else []
        covered.append(dict(questId=x["id"], name=x["name"], coveredBy=cov))
    for qid in ANALYSED:
        a = analyse(cx, qid)
        a["status"] = "closed-pinned" if a["rows"] and all(r["verdict"] == "pinned" for r in a["rows"]) else "open"
        a["liveMeasurement"] = [] if a["status"] == "closed-pinned" else live_measurement(a)
        analysed.append(a)
    return dict(schema="e27-gap-order-1-register/1", lane="gap-order-1", selectionRule=SLICE_RULE, groupSize=total, slice=ids, covered=covered, analysed=analysed)


def sheet_names(cx, ids):
    sys.path.insert(0, str(cx.root / "tools/job_audit"))
    from local_excel import read_sheet
    return {k: (v or {}).get("Singular") for k, v in read_sheet(TABLES, "ENpcResident", cx.root / "tools/engine_route/town_schemas", row_ids=set(ids)).rows.items()}


def check(cx, use_sheets=True):
    errs, notes = [], []
    reg = jload(HERE / "register.json")
    try:
        fresh = build_register(cx, with_cover=False)
    except FileNotFoundError as e:
        return ["cannot re-derive (missing local input): %s" % e], notes
    if fresh["slice"] != reg["slice"]:
        errs.append("slice changed: %s -> %s" % (reg["slice"], fresh["slice"]))
    if [a for a in fresh["analysed"]] != reg["analysed"]:
        for a, b in zip(fresh["analysed"], reg["analysed"]):
            if a != b:
                errs.append("register.json analysed entry %d is stale (re-run gen_lane.py)" % a["questId"])
    # covered list: every recorded lane file must still be in a lane patch (when lane folders exist)
    if (cx.root / "work/e27/lanes").exists():
        for c in reg["covered"]:
            if not c["coveredBy"]:
                errs.append("covered quest %d has no lane file" % c["questId"])
            else:
                now = {(x["lane"], x["file"]) for x in lane_cover(cx, c["questId"])}
                for x in c["coveredBy"]:
                    if (x["lane"], x["file"]) not in now:
                        errs.append("covered quest %d: %s %s no longer in the lane patch" % (c["questId"], x["lane"], x["file"]))
    else:
        notes.append("work/e27/lanes absent: covered list not re-checked")
    # definitions
    for p in sorted(HERE.glob("[0-9]*.json")):
        d = jload(p)
        qid = int(p.stem)
        if d.get("enabled") is not False:
            errs.append(f"{p.name}: must stay enabled=false")
        orig = cx.definition(qid)
        if d["definition"] != orig:
            errs.append(f"{p.name}: definition differs from definitions-e25d.json (it must be copied verbatim)")
        a = next((x for x in fresh["analysed"] if x["questId"] == qid), None)
        if not a or a["status"] != "closed-pinned":
            errs.append(f"{p.name}: quest is not closed-pinned by the rules any more")
        if d["e27"]["questName"] != cx.dec(qid)["name"]:
            errs.append(f"{p.name}: quest name differs from the decoded script")
    if use_sheets:
        try:
            ids = {r["actorId"] for a in reg["analysed"] for r in a["rows"] if r["trigger"] != "interact-eobj" and r["actorId"] < 2000000}
            got = sheet_names(cx, ids)
            for a in reg["analysed"]:
                for r in a["rows"]:
                    if r["actorId"] in got and r["actorName"] and got[r["actorId"]] != r["actorName"]:
                        errs.append(f"{a['questId']}: actor {r['actorId']} name {r['actorName']!r} != ENpcResident {got[r['actorId']]!r}")
            notes.append("ENpcResident names verified for %d actors" % len(ids))
        except Exception as e:  # sheets are optional
            notes.append("sheets skipped: %s" % e)
    return errs, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(HERE.parents[3]))
    ap.add_argument("--no-sheets", action="store_true")
    ap.add_argument("--write-register")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--tables", default=str(TABLES), help="TC named_tables/exd folder (read-only)")
    a = ap.parse_args()
    globals()["TABLES"] = Path(a.tables)
    cx = Ctx(a.root)
    if a.write_register:
        Path(a.write_register).write_text(json.dumps(build_register(cx), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("written", a.write_register)
        return 0
    errs, notes = check(cx, not a.no_sheets)
    reg = jload(HERE / "register.json")
    pin = sum(1 for q in reg["analysed"] for r in q["rows"] if r["verdict"] == "pinned")
    cor = sum(1 for q in reg["analysed"] for r in q["rows"] if r["verdict"] == "corrected")
    tot = sum(len(q["rows"]) for q in reg["analysed"])
    print("rows %d: pinned %d, corrected %d; closed quests: %s; errors: %d" % (tot, pin, cor, [q["questId"] for q in reg["analysed"] if q["status"] == "closed-pinned"], len(errs)))
    for n in notes:
        print("note:", n)
    for e in errs:
        print("ERROR:", e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
