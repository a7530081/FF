"""Cutscene subtitle export + global speaker table (WP02 round 3). Run AFTER build_quest_scenes.py (idempotent post-pass).

Reads: data/story/scenes/*.json (+ system/opening_*.json), data/story/opening/*.json (NCUT define -> cutscene id), Cutscene sheet,
quest text sheets, the asset index + raw CUTB files (read-only, string scan only, no parser).
Writes: data/story/cutscenes/<cutsceneId>.json, data/story/cutscenes/index.json; patches the scene files in place
(PlayCutScene steps get cutsceneFile/lines; talk steps get a 'global-consistent' speaker where the rule allows).

Scope. The default run is the main-scenario set (the ids in data/story/msq/quests plus the opening scripts), exactly as before.
`--all-nonmsq` (after `build_quest_scenes.py --all-nonmsq`) recomputes the global speaker table over EVERY quest, patches only the
non-main quests, leaves the main-scenario scene files and the existing cutscene files untouched, writes cutscene files only for
cutscenes no main quest plays, and lists what the whole-set table would change for the main quests in the evidence
(`mainScenarioSpeakerChanges`) instead of applying it. Files are read in passes, not held in memory together.
"""
from __future__ import annotations
import argparse, json, re, sqlite3, struct, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_quest_scenes as B  # noqa: E402

P = B.PROJECT
SC = P / "data/story/scenes"
OUT = P / "data/story/cutscenes"
STR = re.compile(rb"[\x20-\x7e]{4,}")
KEYRE = re.compile(r"TEXT_([A-Z0-9]+_\d+)_(.+)")
MIN_SUPPORT = 2
EVIDENCE = P / "evidence/story/cutscene-export.json"


def dump(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


def steps_of(o):
    if isinstance(o, dict):
        if "kind" in o and "method" in o:
            yield o
        for v in o.values():
            yield from steps_of(v)
    elif isinstance(o, list):
        for v in o:
            yield from steps_of(v)


def defines_in(a, acc):
    if isinstance(a, dict):
        if "define" in a:
            acc.append(a["define"])
        for v in a.values():
            defines_in(v, acc)
    elif isinstance(a, list):
        for v in a:
            defines_in(v, acc)


def token_of(key):
    m = KEYRE.match(key)
    if not m:
        return None
    parts = [p for p in m.group(2).split("_") if not p.isdigit()]
    return "_".join(parts) or None


def scan_cutb(b):
    ents, off = [], 12
    while b[off:off + 2] == b"CT":
        t, h, o, s = struct.unpack("<4sIII", b[off:off + 16])
        ents.append((t.decode(), o, s))
        off += 16
    ttl = [(i, e[1], e[2]) for i, e in enumerate(ents) if e[0] == "CTTL"]
    starts = [20 + 16 * t[0] + t[1] for t in ttl]  # absolute start: offset is relative to the entry's offset field (cutb_parse.py)
    import bisect
    chunks = collections.OrderedDict()
    pre = {"models": set(), "pap": set(), "vfx": set(), "other": collections.Counter()}
    sound, level, qref = [], [], []
    for m in STR.finditer(b):
        s = m.group().decode()
        pos = m.start()
        sec = bisect.bisect_right(starts, pos) - 1 if starts and pos >= starts[0] else -1
        if s.startswith("TEXT_"):
            chunks.setdefault(sec, {"keys": [], "cameras": [], "animTags": []})["keys"].append(s)
        elif s.startswith("Camera"):
            chunks.setdefault(sec, {"keys": [], "cameras": [], "animTags": []})["cameras"].append(s)
        elif re.fullmatch(r"c[bf][a-z]{2}_\w+", s):
            chunks.setdefault(sec, {"keys": [], "cameras": [], "animTags": []})["animTags"].append(s)
        elif s.endswith(".scd"):
            sound.append(s)
        elif re.fullmatch(r"quest/\d+/\w+", s):
            qref.append(s)
        elif "/level/" in s and not s.startswith("bg/"):
            level.append(s)
        elif s.endswith(".mdl"):
            pre["models"].add(s)
        elif s.endswith(".pap"):
            pre["pap"].add(s)
        elif s.endswith(".avfx"):
            pre["vfx"].add(s)
        elif "/" in s and "." in s:
            pre["other"][s.rsplit(".", 1)[-1]] += 1
    return ents, chunks, sound, level, qref, pre, [(i, o, s) for i, o, s in ttl]


def cutscene_ids(d, st, ncut, cutrows):
    """Cutscene ids a PlayCutScene step plays, with the define names that led to them."""
    names = []
    defines_in((st.get("args") or [None])[:1], names)
    ids, via = [], []
    for n in names:
        v = d["defines"].get(n, {})
        cid = v.get("value") if "cutscene" in v else ncut.get(n)
        if cid is None and isinstance(v.get("value"), int) and v["value"] in cutrows:
            cid = v["value"]
        if cid is not None:
            ids.append(cid)
            via.append(n)
    a0 = (st.get("args") or [None])[0]
    if not ids and isinstance(a0, dict) and "expr" in a0:
        m = re.search(r"([a-z]{4,}\d{5})$", a0["expr"], re.I)
        hit = [k for k, v in cutrows.items() if m and v and v.rsplit("/", 1)[-1] == m.group(1).lower()]
        if len(hit) == 1:
            ids.append(hit[0])
            via.append(a0["expr"] + " (name-embedded path stem)")
    return ids, via


def main():
    global SC, OUT, EVIDENCE
    ap = argparse.ArgumentParser()
    ap.add_argument("--all-nonmsq", action="store_true", help="whole-set speaker table, patch only the non-main quests (see module doc)")
    ap.add_argument("--scenes-dir", help="scene directory (default data/story/scenes)")
    ap.add_argument("--out", help="cutscene directory (default data/story/cutscenes)")
    ap.add_argument("--evidence", help="evidence file (default evidence/story/cutscene-export[-nonmsq].json)")
    args = ap.parse_args()
    all_mode = args.all_nonmsq
    if args.scenes_dir:
        SC = Path(args.scenes_dir)
    if args.out:
        OUT = Path(args.out)
    EVIDENCE = Path(args.evidence) if args.evidence else P / ("evidence/story/cutscene-export%s.json" % ("-nonmsq" if all_mode else ""))
    OUT.mkdir(parents=True, exist_ok=True)
    cutrows = {r[0]: r[1] for r in B.jload(B.PACK / "tables/Cutscene.json")["rows"]}
    ncut = {}
    for city in ("uldah", "gridania", "limsa"):
        for n, v in B.jload(P / ("data/story/opening/%s.json" % city))["defines"].items():
            if n.startswith("NCUT_") and "cutsceneId" in v:
                ncut[n] = v["cutsceneId"]
    # quest text sheet index
    sheets = {}
    for sub in ("cut_scene", "quest"):  # quest wins on a name clash
        for f in (B.PACK / "tables" / sub).rglob("*.json"):
            sheets[f.stem.upper()] = f
    sheet_cache = {}

    def sheet(nat):
        if nat not in sheet_cache:
            f = sheets.get(nat)
            sheet_cache[nat] = {r[1]: r[2] for r in B.jload(f)["rows"] if len(r) > 2 and r[1]} if f else None
        return sheet_cache[nat]

    msq_ids = {int(p.stem) for p in (P / "data/story/msq/quests").glob("*.json")}
    numeric = sorted((p for p in SC.glob("[0-9]*.json")), key=lambda p: int(p.stem))
    main_files = [p for p in numeric if int(p.stem) in msq_ids] + sorted((SC / "system").glob("opening_*.json"))
    if all_mode:
        patch_files = [p for p in numeric if int(p.stem) not in msq_ids]
        read_files = [p for p in numeric if int(p.stem) in msq_ids] + patch_files
    else:
        patch_files = read_files = main_files
    patch_set = set(patch_files)
    # --- pass 1: cutscene references and the R1-R3 speaker names of every read file (documents are not kept) ---
    refs = collections.defaultdict(lambda: {"quests": set(), "systems": set(), "defines": set()})
    tokname = collections.defaultdict(lambda: collections.defaultdict(set))
    speakers = {}
    for f in read_files:
        d = B.jload(f)
        who = ("q", d["questId"]) if "questId" in d else ("s", f.stem)
        for st in steps_of(d["scenes"]):
            if st["method"] != "PlayCutScene":
                continue
            ids, via = cutscene_ids(d, st, ncut, cutrows)
            for cid, n in zip(ids, via):
                r = refs[cid]
                (r["quests"] if who[0] == "q" else r["systems"]).add(who[1])
                r["defines"].add(n)
        if "questId" in d:
            sp = d.get("speakers") or {}
            speakers[d["questId"]] = sp
            # global speaker table: aggregated from R1-R3 only so reruns are stable
            for tok, v in sp.items():
                if v.get("name") and str(v.get("basis", "")).startswith("R"):
                    tokname[tok][v["name"]].add(d["questId"])
        del d
    db = sqlite3.connect("file:%s?mode=ro" % (B.PACK / "index/assets.sqlite").as_posix(), uri=True)
    consistent, conflict = {}, {}
    for tok, nm in tokname.items():
        if len(nm) == 1:
            n, qs = next(iter(nm.items()))
            consistent[tok] = (n, len(qs))
        else:
            conflict[tok] = {n: len(q) for n, q in nm.items()}
    # --- speaker names per quest, for the cutscene lines (the names the patch loop leaves in the speaker maps) ---
    qspeak = {}
    for qid, sp in speakers.items():
        names = {t: v["name"] for t, v in sp.items() if v.get("name")}
        for tok, v in sp.items():
            if tok in consistent and consistent[tok][1] >= MIN_SUPPORT and not v.get("name"):
                names[tok] = consistent[tok][0]
        qspeak[qid] = names

    # --- cutscene export ---
    idx, tot = [], collections.Counter()
    linecount = {}
    shared_with_main = []
    for cid in sorted(refs):
        path = cutrows.get(cid)
        if all_mode and (OUT / ("%d.json" % cid)).exists():
            old = B.jload(OUT / ("%d.json" % cid))
            linecount[cid] = len(old["lines"])
            if sorted(set(old["playedByQuests"]) | set(q for q in refs[cid]["quests"])) != sorted(old["playedByQuests"]):
                shared_with_main.append({"cutsceneId": cid, "playedByMain": old["playedByQuests"], "alsoPlayedBy": sorted(set(refs[cid]["quests"]) - set(old["playedByQuests"]))})
            tot["existing_not_rewritten"] += 1
            continue
        row = db.execute("select raw from assets where kind='cutb' and game_path=?", ("cut/" + path + ".cutb",)).fetchone() if path else None
        if not row:
            tot["no_file"] += 1
            linecount[cid] = None
            continue
        raw = B.PACK / row[0]
        b = raw.read_bytes()
        ents, chunks, sound, level, qref, pre, ttl = scan_cutb(b)
        r = refs[cid]
        qs = sorted(r["quests"])
        lines, unres = [], []
        seen = collections.Counter()
        for sec, ch in chunks.items():
            for k in ch["keys"]:
                seen[k] += 1
                m = KEYRE.match(k)
                nat = m.group(1) if m else None
                text, src = None, None
                tab = sheet(nat) if nat else None
                if tab and k in tab:
                    text, src = tab[k], "key-prefix sheet"
                tok = token_of(k)
                spk = None
                if tok:
                    nt = B.norm_token(tok)
                    names = {qspeak.get(q, {}).get(nt) for q in qs} - {None}
                    if len(names) == 1:
                        spk = next(iter(names)); sb = "quest R1-R3"
                    elif not names and nt in consistent and consistent[nt][1] >= MIN_SUPPORT:
                        spk = consistent[nt][0]; sb = "global-consistent"
                    else:
                        sb = None
                ln = {"key": k, "token": tok, "text": text, "section": sec}
                if spk:
                    ln["speaker"] = spk; ln["speakerBasis"] = sb
                if text is None:
                    unres.append({"key": k, "reason": "no sheet for prefix" if tab is None else "key not in its sheet"})
                lines.append(ln)
        own = {q: sheet(B.jload(SC / ("%d.json" % q))["nativeId"].upper()) for q in qs[:3]}
        notown = 0
        for ln in lines:
            ok = any(tab and ln["key"] in tab for tab in own.values())
            ln["inPlayingQuestSheet"] = bool(ok) if qs else None
            if qs and not ok:
                notown += 1
        doc = {"schemaVersion": 1, "cutsceneId": cid, "cutb": "cut/" + path + ".cutb", "bytes": len(b), "raw": row[0],
               "playedByQuests": qs, "playedBySystemScripts": sorted(r["systems"]), "defines": sorted(r["defines"]),
               "level": level[:1], "questSheetRef": qref[:2], "sound": sound,
               "orderBasis": "byte order of the strings in the file; each line carries the index of the CTTL directory entry whose span holds it. Whether playback follows this order is unproven.",
               "lines": lines, "duplicateKeys": sum(1 for v in seen.values() if v > 1), "unresolvedKeys": unres,
               "chunks": [{"section": s, "cameras": c["cameras"], "animTags": c["animTags"], "keys": len(c["keys"])} for s, c in chunks.items()],
               "preload": {"models": sorted(pre["models"]), "pap": sorted(pre["pap"]), "vfx": sorted(pre["vfx"]), "otherCountsByExt": dict(pre["other"])}}
        dump(OUT / ("%d.json" % cid), doc)
        linecount[cid] = len(lines)
        tot["files"] += 1; tot["bytes"] += len(b); tot["lines"] += len(lines)
        tot["lines_with_text"] += sum(1 for l in lines if l["text"])
        tot["lines_with_speaker"] += sum(1 for l in lines if l.get("speaker"))
        tot["not_in_playing_quest_sheet"] += notown
        tot["unresolved"] += len(unres)
        tot["no_lines"] += 0 if lines else 1
        tot["with_sound"] += 1 if sound else 0
        idx.append({"cutsceneId": cid, "path": path, "bytes": len(b), "lines": len(lines), "quests": len(qs), "systems": sorted(r["systems"]),
                    "notInPlayingQuestSheet": notown, "unresolved": len(unres)})
    # --- pass 2: patch talk steps (global-consistent speakers) and PlayCutScene steps; main files are only evaluated in --all-nonmsq ---
    extra = extra1 = marked = 0
    unresolved = collections.defaultdict(lambda: {"lines": 0, "quests": set(), "cand": collections.Counter(), "sample": None})
    totalsteps = withspk = 0
    main_changes = collections.Counter()
    main_change_rows = collections.defaultdict(list)
    for f in read_files:
        d = B.jload(f)
        patching = f in patch_set
        if "questId" in d:
            sp = d.get("speakers") or {}
            for st in steps_of(d["scenes"]):
                if st.get("kind") not in ("talk", "short_talk") or not st.get("speakerKey"):
                    continue
                tok = B.norm_token(st["speakerKey"])
                if not patching:
                    # evaluate only: what would the whole-set table do to this main-scenario step?
                    old = st.get("speaker") if str(st.get("speakerBasis", "")).startswith("global") else None
                    if st.get("speaker") and not str(st.get("speakerBasis", "")).startswith("global"):
                        continue
                    new = consistent[tok][0] if tok in consistent and consistent[tok][1] >= MIN_SUPPORT else None
                    if old != new:
                        kind = "lost" if new is None else ("gained" if old is None else "renamed")
                        main_changes[kind] += 1
                        main_change_rows[(tok, old, new, kind)].append(d["questId"])
                    continue
                totalsteps += 1
                if st.get("speaker") and not str(st.get("speakerBasis", "")).startswith("global"):
                    withspk += 1
                    continue
                if str(st.get("speakerBasis", "")).startswith("global"):
                    st.pop("speaker", None); st.pop("speakerBasis", None); st["speakerUnresolved"] = "no data join"
                if tok in consistent and consistent[tok][1] >= MIN_SUPPORT:
                    st["speaker"] = consistent[tok][0]
                    st["speakerBasis"] = "global-consistent (%d quests)" % consistent[tok][1]
                    st.pop("speakerUnresolved", None)
                    extra += 1
                    withspk += 1
                else:
                    if tok in consistent:
                        extra1 += 1
                    u = unresolved[tok]
                    u["lines"] += 1
                    u["quests"].add(d["questId"])
                    for c in (sp.get(tok) or {}).get("candidates", []):
                        u["cand"][c] += 1
                    if not u["sample"] and st.get("text"):
                        u["sample"] = {"questId": d["questId"], "key": st.get("textKey"), "text": st["text"][:40]}
            if patching:
                for tok, v in sp.items():
                    if tok in consistent and consistent[tok][1] >= MIN_SUPPORT and not v.get("name"):
                        v["name"] = consistent[tok][0]; v["basis"] = "global-consistent (%d quests)" % consistent[tok][1]
                        v.pop("status", None)
        if patching:
            for st in steps_of(d["scenes"]):
                if st["method"] == "PlayCutScene":
                    cids = sorted(set(cutscene_ids(d, st, ncut, cutrows)[0]))
                    st["cutsceneIds"] = cids
                    st["cutsceneFiles"] = ["data/story/cutscenes/%d.json" % c for c in cids if linecount.get(c) is not None]
                    st["cutsceneLines"] = [linecount.get(c) for c in cids]
                    marked += 1
            dump(f, d)
        del d
    suffix = "-nonmsq" if all_mode else ""
    dump(OUT / ("index%s.json" % suffix), {"schemaVersion": 1, "cutscenes": idx})
    top = sorted(unresolved.items(), key=lambda kv: -kv[1]["lines"])[:30]
    spk = {"tokensWithR1R3Name": len(tokname), "consistent": len(consistent),
           "consistentSupport>=%d" % MIN_SUPPORT: sum(1 for v in consistent.values() if v[1] >= MIN_SUPPORT),
           "conflicting": len(conflict), "conflictExamples": dict(list(sorted(conflict.items(), key=lambda kv: -sum(kv[1].values())))[:15]),
           "talkSteps": totalsteps, "withSpeakerAfter": withspk, "addedByGlobalConsistent": extra,
           "stepsOfConsistentTokensBelowSupport": extra1,
           "top30Unresolved": [{"token": t, "lines": v["lines"], "quests": len(v["quests"]), "conflictsInR1R3": conflict.get(t), "candidateNamesSeen": [n for n, _ in v["cand"].most_common(4)], "sample": v["sample"]} for t, v in top]}
    ev = {"cutscenes": dict(tot), "marked_PlayCutScene_steps": marked, "speakers": spk}
    if all_mode:
        ev["scope"] = "non-main quests patched; main-scenario scene files and existing cutscene files not rewritten"
        ev["cutscenesAlsoPlayedByNonMainQuestsNotRewritten"] = shared_with_main
        ev["mainScenarioSpeakerChanges"] = {
            "note": "NOT applied. Main-scenario talk steps whose global-consistent speaker would change under the whole-set table (steps counted; rows grouped by token).",
            "steps": dict(main_changes),
            "tokens": [{"token": k[0], "old": k[1], "new": k[2], "kind": k[3], "quests": len(v), "questIds": sorted(set(v))[:20]}
                       for k, v in sorted(main_change_rows.items(), key=lambda kv: -len(kv[1]))]}
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(ev, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()
