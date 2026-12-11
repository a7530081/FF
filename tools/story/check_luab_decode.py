"""Proof run for tools/story/luab_decode.py over every named game_script/**/*.luab (read-only).

Reports: parse success, instruction coverage (every instruction visited by the structured walk), one decoded call per
CALL/TAILCALL instruction, argument resolution tiers, text-key resolution against the quest text sheets, token-scan
comparison (YesNo / QuestBattle), and a reference comparison for the first 20 Ul'dah quests against
data/story/msq/uldah-opening-steps.json. Writes evidence/story/quest-scenes-check.json.

Usage: python tools/story/check_luab_decode.py [--limit N]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import luab_decode as L  # noqa: E402
import build_quest_scenes as B  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
PACK = B.PACK


def walk_calls(steps):
    for s in steps:
        if s["op"] == "call":
            yield s
        for k in ("then", "else", "body"):
            if k in s:
                yield from walk_calls(s[k])


def text_defs(a, out):
    if isinstance(a, dict):
        d = a.get("define")
        if isinstance(d, str) and d.startswith("TEXT_"):
            out.add(d)
        for v in a.values():
            if isinstance(v, (dict, list)):
                text_defs(v, out)
    elif isinstance(a, list):
        for x in a:
            text_defs(x, out)
    return out


JOURNAL_RE = re.compile(r"_(SEQ|TODO)_\d+$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    t0 = time.time()
    data = B.Data()
    rows = data.corpus("%game_script/%")
    if args.limit:
        rows = rows[:args.limit]
    by_dir = collections.Counter()
    ok = collections.Counter()
    fails = []
    ins_total = ins_seen = unknown_ops = 0
    call_ins = decoded_calls = 0
    args_total = args_resolved = 0
    tiers = collections.Counter()
    define_miss = collections.Counter()
    text_total = text_hit = 0
    text_miss = []
    tok_scripts = collections.Counter()
    tok_calls = collections.Counter()
    quest_scripts_with_sheet = quest_scripts = 0
    cond_total = cond_complex = 0
    natives = set()
    inv_rows = inv_unref = inv_scripts = 0
    inv_detail = {}
    native_rows = collections.Counter()
    for gp, raw in rows:
        sub = "quest" if B.native_of(gp) else gp.split("|")[0].split("/")[1]
        by_dir[sub] += 1
        try:
            root = L.parse((PACK / raw).read_bytes())
            res = L.analyse(root)
        except Exception as e:  # noqa: BLE001
            fails.append({"path": gp, "error": repr(e), "where": traceback.format_exc().splitlines()[-2]})
            continue
        ok[sub] += 1
        st = res["stats"]
        ins_total += st["instructions"]
        ins_seen += st["visited"]
        unknown_ops += st["unknown_ops"]
        cond_total += st["conds"]
        cond_complex += st["conds_complex"]
        n_call = sum(1 for p in L.iter_protos(root) for i in p.code if (i & 0x3F) in (28, 29))
        call_ins += n_call
        decoded_calls += st["calls"]
        consts = set()
        for p in L.iter_protos(root):
            consts.update(c for c in p.consts if isinstance(c, str))
        referenced = set()
        for f in res["functions"]:
            for c in walk_calls(f["steps"]):
                text_defs(c["args"], referenced)
        native = B.native_of(gp)
        is_quest = native is not None
        if is_quest:
            natives.add(native.lower())
            native_rows[native.lower()] += 1
        for tkn in ("YesNo", "YesNoQuestBattle", "QUESTBATTLE0", "ENEMY0", "PlayCamera", "PlayCutScene"):
            if tkn in consts:
                tok_scripts[("quest:" if is_quest else "other:") + tkn] += 1
        qc = B.QuestCtx(data, native) if is_quest else None
        if is_quest and qc.sheet is not None:
            rows_d = [k for k, v in qc.sheet.items() if v and not JOURNAL_RE.search(k)]
            unref = [k for k in rows_d if k not in referenced]
            inv_rows += len(rows_d)
            inv_unref += len(unref)
            if unref:
                inv_scripts += 1
            if native.lower() in ("manwil001_00594", "subwil014_00596", "manwil002_00568"):
                inv_detail[native] = {"nonJournalRows": len(rows_d), "unreferenced": len(unref),
                                      "byToken": dict(collections.Counter(B.speaker_token(native, k) for k in unref))}
        if is_quest:
            quest_scripts += 1
            quest_scripts_with_sheet += 1 if qc.sheet is not None else 0
        for f in res["functions"]:
            for c in walk_calls(f["steps"]):
                if c["method"] in ("YesNo", "YesNoQuestBattle"):
                    tok_calls[c["method"]] += 1
                for a in c["args"]:
                    args_total += 1
                    if isinstance(a, dict) and "unresolved" in a:
                        tiers["unresolved"] += 1
                        continue
                    args_resolved += 1
                    if isinstance(a, dict) and "define" in a:
                        name = a["define"]
                        if name.startswith("TEXT_") and is_quest:
                            tiers["text-key"] += 1
                            text_total += 1
                            if qc.sheet is not None and name in qc.sheet:
                                text_hit += 1
                            elif len(text_miss) < 40:
                                text_miss.append([gp.split("|")[-1], name])
                        elif is_quest and (name in qc.defines or name in data.sysdef):
                            tiers["define-with-value"] += 1
                        else:
                            tiers["engine-constant"] += 1
                            define_miss[re.sub(r"\d+", "#", name)] += 1
                    elif isinstance(a, dict) and "param" in a:
                        tiers["parameter"] += 1
                    elif isinstance(a, dict) and "result" in a:
                        tiers["call-result"] += 1
                    elif isinstance(a, dict):
                        tiers["expression"] += 1
                    else:
                        tiers["literal"] += 1
    # reference comparison: first 20 Ul'dah quests
    chain = json.loads((PROJECT / "data/story/msq/chain.json").read_text(encoding="utf8"))
    ref = json.loads((PROJECT / "data/story/msq/uldah-opening-steps.json").read_text(encoding="utf8"))
    refq = {q["questId"]: q for q in ref["quests"]}
    compare = []
    for qid in chain["routes"]["uldah"][:20]:
        p = PROJECT / "data/story/scenes" / ("%d.json" % qid)
        if not p.exists():
            compare.append({"questId": qid, "error": "scene file missing"})
            continue
        sd = json.loads(p.read_text(encoding="utf8"))
        keys = set()
        cuts = 0
        for sc in sd["scenes"]:
            for stp in sc["steps"]:
                if stp["kind"] in ("talk", "system_talk", "short_talk") and stp.get("textKey"):
                    keys.add(stp["textKey"])
                if stp["kind"] == "cutscene":
                    cuts += 1
        r = refq.get(qid)
        row = {"questId": qid, "decodedDialogueKeys": len(keys), "decodedCutsceneCalls": cuts}
        if r:
            row["refDialogueLines"] = r["estimateSeconds"]["inputs"]["dialogueLines"]
            row["refCutsceneRefs"] = r["estimateSeconds"]["inputs"]["cutsceneRefs"]
            row["refStepTypes"] = [s["type"] for s in r["steps"]]
        compare.append(row)
    out = {
        "scripts": len(rows), "byDir": dict(by_dir), "parsed": dict(ok), "parseFailures": fails,
        "parseSuccessRate": round(sum(ok.values()) / max(1, len(rows)), 6),
        "instructions": ins_total, "instructionsVisited": ins_seen, "unknownOpcodes": unknown_ops,
        "instructionCoverage": round(ins_seen / max(1, ins_total), 6),
        "callInstructions": call_ins, "decodedCalls": decoded_calls,
        "args": args_total, "argsResolved": args_resolved, "argResolvedShare": round(args_resolved / max(1, args_total), 5),
        "argTiers": dict(tiers), "topEngineConstantFamilies": define_miss.most_common(30),
        "conditionals": cond_total, "conditionalsFlattenedChain": cond_complex,
        "textKeyArgs": text_total, "textKeysResolved": text_hit,
        "textKeyShare": round(text_hit / max(1, text_total), 5), "textMissSample": text_miss,
        "duplicateNativeRows": [k for k, v in native_rows.items() if v > 1],
        "inverseTextCheck": {"nonJournalSheetRows": inv_rows, "unreferencedByAnyDecodedCall": inv_unref,
                             "scriptsWithUnreferenced": inv_scripts, "detail": inv_detail},
        "questScripts": quest_scripts, "distinctQuestNatives": len(natives), "questScriptsWithTextSheet": quest_scripts_with_sheet,
        "tokenScripts": dict(tok_scripts), "decodedYesNoCalls": dict(tok_calls),
        "uldahFirst20": compare, "seconds": round(time.time() - t0, 1)}
    (PROJECT / "evidence/story").mkdir(parents=True, exist_ok=True)
    (PROJECT / "evidence/story/quest-scenes-check.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("uldahFirst20", "textMissSample", "topEngineConstantFamilies")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
