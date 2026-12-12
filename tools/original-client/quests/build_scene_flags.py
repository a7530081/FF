"""Per-(quest, scene) EventPlay flag table for quest scenes (E26-cutflags, switch OF_QUEST_SCENE_FLAGS, default off).

Output: data/original-client/quests/scene-flags.json, read by work/original-client-run/scene_flag_table.py.

EVERY FLAG VALUE IN THE OUTPUT IS INFERRED. Which flags the server sends with an EventPlay is not in the client data. The only
per-scene source is the project's local copy of the Sapphire 3.3 quest scripts (public emulator, global 3.3, not a TC 7.3 rule):
  work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl
The scene NUMBER match between a 3.3 script and the TC 7.3 scene of the same number is INFERRED as well (cross-version join;
work/e26/ref/cutscene.md row G: only 3 of 5 sampled scenes agree in kind).

MEASURED-static parts:
  * FLAG_BITS: name -> bit of the TC 7.3 client (work/e26/ref/cutscene.md section 3, read from the project's exe copy by
    work/e26/ref/tools/cutscene_sceneflags_peek.py / _peek2.py). Only the name -> value conversion is measured.
  * scene numbers, isCutscene, cutscene ids, hasFade: data/original-client/quests/scenes/<quest>.json (client Lua).
  * reachable: computed with the front's own rule (event_flow.scene_interaction over the steps of playable.json, hand-over off):
    the scene is in the play plan of an interaction a SceneRun would play. Quests served by intro_tour.py (OF_QUEST_INTRO=1) never
    reach a SceneRun at seq 0 / 1 (that module plays them on the flat path with its own flags, OF_QUEST_INTRO_FADE_FLAGS).

Row classes:
  cutscene   the TC scene plays a cutscene (isCutscene). Value = the script's flags when the script names single measured bits
             (source ref-sapphire-3.3), else 0xC02 (source ref-majority-default: no script row; 0xC02 is what the scripts use on
             about 250 of 272 cutscene scenes, cutscene.md conclusion 3).
  other      a TC scene that is NOT a cutscene where the script uses CONDITION_CUTSCENE (applied only with switch value 2).
Sources never applied: ref-literal-or-composite (numeric literal or a SET_* composite: a 3.3 composite would import bits the
script never named) and ref-conflict (two calls of the same scene disagree).

Run: work/original-client-study/venv/Scripts/python.exe -B tools/original-client/quests/build_scene_flags.py [--check]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
OUT = PROJECT / "data/original-client/quests/scene-flags.json"
PLAYABLE = PROJECT / "data/original-client/quests/playable.json"
SCENES = PROJECT / "data/original-client/quests/scenes"
STORY = PROJECT / "data/story/scenes"
INTRO = PROJECT / "data/original-client/quests/intro-tour.json"
SAPPHIRE = PROJECT / "work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl"
FRONT = PROJECT / "work/original-client-run"

# TC 7.3 SCENE_FLAGS_* single bits, MEASURED-static (work/e26/ref/cutscene.md section 3)
FLAG_BITS = {
    "NO_DEFAULT_CAMERA": 0x1, "FADE_OUT": 0x2, "INVIS_ENPC": 0x4, "INVIS_EOBJ": 0x8, "INVIS_BNPC": 0x10, "INVIS_OTHER_PC": 0x20,
    "INVIS_PARTY_PC": 0x40, "INVIS_GATHERING_POINT": 0x80, "INVIS_AETHERYTE": 0x100, "INVIS_TREASURE": 0x200,
    "CONDITION_CUTSCENE": 0x400, "HIDE_UI": 0x800, "AUTO_LOC_CAMERA": 0x1000, "HIDE_HOTBAR": 0x2000, "INVINCIBLE": 0x4000,
    "SILENT_ENTER_TERRI_ENV": 0x8000, "SILENT_ENTER_TERRI_BGM": 0x10000, "SILENT_ENTER_TERRI_SE": 0x20000,
    "DISABLE_SKIP": 0x80000, "HIDE_FESTIVAL": 0x200000, "DISABLE_STEALTH": 0x400000, "ROLLBACK_HIDE_UI": 0x800000,
    "LOCK_HUD": 0x1000000, "LOCK_HOTBAR": 0x2000000, "DISABLE_CANCEL_EMOTE": 0x4000000, "INVIS_AOE": 0x8000000,
    "INVIS_PARTY_BUDDY": 0x10000000, "INVIS_ALLIANCE_PC": 0x20000000, "INVIS_ALLIANCE_BUDDY": 0x40000000,
    "INVIS_COMPANION": 0x80000000, "INVIS_WEAPON": 0x100000000, "FIX_STANDOBJECT": 0x200000000,
    "FADE_OUT_AFTER_EMOTE": 0x400000000, "INVIS_HOBJ": 0x1000000000,
}
# composites the client registers (same source); listed for reference, never applied from a 3.3 script
FLAG_COMPOSITES = {"INVIS_ALL": 0xF80003FC, "SILENT_ENTER_TERRI_ALL": 0x38000, "SET_BASE": 0xF8400EFB,
                   "SET_INVIS_BASE": 0xF8400FFF, "SET_EOBJ_BASE": 0xF8400EF3}
MAJORITY_DEFAULT = FLAG_BITS["FADE_OUT"] | FLAG_BITS["CONDITION_CUTSCENE"] | FLAG_BITS["HIDE_UI"]     # 0xC02
CALL = re.compile(r"playQuestScene\s*\(\s*player\s*,\s*getId\(\)\s*,\s*([^,]+?)\s*,\s*([^,()]+?)\s*(?:,|\))")


def _names_of(value: int) -> list[str]:
    return [n for n, b in FLAG_BITS.items() if value & b]


def _parse_flags(expr: str):
    """(value, names, kind) of a script flag expression; kind: 'bits' | 'literal' | 'composite' | 'unknown'."""
    expr = expr.strip()
    if expr in ("NONE", "0"):
        return 0, [], "bits"
    if re.fullmatch(r"0[xX][0-9a-fA-F]+|\d+", expr):
        return int(expr, 0), [], "literal"
    names = [t.strip() for t in expr.split("|")]
    if any(n in FLAG_COMPOSITES for n in names):
        return None, names, "composite"
    if not all(n in FLAG_BITS for n in names):
        return None, names, "unknown"
    value = 0
    for n in names:
        value |= FLAG_BITS[n]
    return value, names, "bits"


def _script_calls() -> dict[int, dict[str, list[str]]]:
    """quest id -> scene expression -> flag expressions of every playQuestScene(player, getId(), scene, flags, ...) call."""
    out: dict[int, dict[str, list[str]]] = {}
    with SAPPHIRE.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            for m in CALL.finditer(r.get("method_source_exact") or ""):
                out.setdefault(int(r["quest_id"]), {}).setdefault(m.group(1), []).append(m.group(2))
    return out


def _resolve_scene(expr: str, quest_id: int) -> int | None:
    if re.fullmatch(r"\d+", expr):
        return int(expr)
    if re.fullmatch(r"0[xX][0-9a-fA-F]+", expr):
        return int(expr, 16)
    p = STORY / f"{quest_id}.json"
    if p.is_file():
        d = (json.loads(p.read_text("utf-8")).get("defines") or {}).get(expr)
        if isinstance(d, dict) and isinstance(d.get("value"), int):
            return d["value"]
    return None


def _reachable(evf, docs, quest: dict, intro_ids: set[int]) -> dict[int, str]:
    """scene -> how a SceneRun reaches it today ('seq N actor A'), by the front's own selection rule."""
    qid = quest["questId"]
    out: dict[int, str] = {}
    for st in quest["steps"]:
        if qid in intro_ids and st["seq"] in (0, 1):
            continue        # intro_tour.route takes these sessions before any SceneRun (OF_QUEST_INTRO=1); without it the quest is not offered
        for n in st.get("targetEnpc", []):
            it = evf.scene_interaction(docs, qid, st, n["enpcBaseId"])
            if it is None:
                continue
            for e in it["playPlan"]:
                out.setdefault(e["scene"], "seq %d actor %d" % (st["seq"], n["enpcBaseId"]))
    return out


def build() -> dict:
    sys.path.insert(0, str(FRONT))
    import os
    os.environ.pop("OF_QUEST_ALLOW_HANDOVER", None)      # reachability with the default switches
    import event_flow as evf      # noqa: E402  (the front's own selection rule; no sockets, no game)
    import scene_flow as sf       # noqa: E402
    docs = sf.SceneDocs(str(SCENES))
    quests = json.loads(PLAYABLE.read_text("utf-8"))["quests"]
    intro_ids = {int(q["questId"]) for q in json.loads(INTRO.read_text("utf-8"))["quests"]} if INTRO.is_file() else set()
    calls = _script_calls()
    rows, info = [], {}
    for q in sorted(quests, key=lambda x: x["questId"]):
        qid = q["questId"]
        doc = docs.get(qid)
        if not doc:
            continue
        scenes: dict[int, dict] = {}
        where: dict[int, list] = {}
        for it in doc["interactions"]:
            for sd in it["scenes"]:
                scenes.setdefault(sd["scene"], sd)
                where.setdefault(sd["scene"], []).append([it["sequence"], it["actor"]["id"], it.get("confidence")])
        script: dict[int, list[str]] = {}
        for sexpr, fexprs in (calls.get(qid) or {}).items():
            n = _resolve_scene(sexpr, qid)
            if n is not None:
                script.setdefault(n, []).extend(fexprs)
        reach = _reachable(evf, docs, q, intro_ids)
        unsupported = evf.unsupported_capabilities(q)
        for scene in sorted(scenes):
            sd = scenes[scene]
            exprs = script.get(scene)
            value = names = None
            if exprs:
                parsed = [_parse_flags(e) for e in exprs]
                kinds = {p[2] for p in parsed}
                if kinds - {"bits"}:
                    source = "ref-literal-or-composite"
                elif len({p[0] for p in parsed}) > 1:
                    source = "ref-conflict"
                else:
                    value, names, source = parsed[0][0], parsed[0][1], "ref-sapphire-3.3"
            elif sd["isCutscene"]:
                value, names, source = MAJORITY_DEFAULT, _names_of(MAJORITY_DEFAULT), "ref-majority-default"
            else:
                continue
            if sd["isCutscene"]:
                cls = "cutscene"
            elif source != "ref-sapphire-3.3" or not (value & FLAG_BITS["CONDITION_CUTSCENE"]):
                if exprs and source == "ref-sapphire-3.3":
                    key = "|".join(names) or "NONE"
                    info[key] = info.get(key, 0) + 1       # information only: HIDE_HOTBAR / NONE / ... on plain scenes, never applied
                    continue
                cls = "other"
            else:
                cls = "other"
            row = {"quest": qid, "scene": scene, "class": cls, "value": value, "valueHex": None if value is None else "0x%X" % value,
                   "names": names if value is not None else None, "scriptFlags": sorted(set(exprs)) if exprs else None,
                   "source": source, "label": "INFERRED", "cutscenes": [c.get("id") for c in sd.get("cutscenes", [])],
                   "hasFade": bool(sd.get("hasFade")), "role": sd.get("role"), "interactions": where[scene],
                   "reachable": scene in reach, "reachableBy": reach.get(scene)}
            if qid in intro_ids and any(w[0] in (0, 1) for w in where[scene]) and scene not in reach:
                row["note"] = "played by intro_tour.py on the flat path (OF_QUEST_INTRO=1); its flag switch is OF_QUEST_INTRO_FADE_FLAGS"
            if unsupported:
                row["questNotOffered"] = unsupported      # capabilities the front does not serve: the quest is not offered at all
            rows.append(row)
    cut = [r for r in rows if r["class"] == "cutscene"]
    oth = [r for r in rows if r["class"] == "other"]

    def applied(r, mode):
        return (r["reachable"] and r["value"] is not None and r["source"] in ("ref-sapphire-3.3", "ref-majority-default")
                and (r["class"] == "cutscene" or (mode >= 2 and r["source"] == "ref-sapphire-3.3")))
    return {
        "schema": 1,
        "switch": "OF_QUEST_SCENE_FLAGS (unset / 0 = off; 1 = class cutscene rows; 2 = also class other rows of source ref-sapphire-3.3). Acts only on the SceneRun path (OF_SCENES_NEW=1).",
        "builtBy": "tools/original-client/quests/build_scene_flags.py",
        "status": "ENGINEERING DATA ONLY: no value here was accepted by the TC 7.3 client. Every `value` and every script-to-scene match is INFERRED (Sapphire global 3.3 scripts, official_tw_7_3_rule false).",
        "labels": {
            "flagBits": "MEASURED-static: TC 7.3 exe copy, work/e26/ref/cutscene.md section 3",
            "value": "INFERRED: local Sapphire 3.3 script flags converted with flagBits, or the reference majority default 0xC02",
            "sceneMatch": "INFERRED: 3.3 scene number assumed to be the TC 7.3 scene of the same number",
            "isCutscene/cutscenes/hasFade/role": "MEASURED-static: data/original-client/quests/scenes (client Lua)",
            "reachable": "MEASURED-static: event_flow.scene_interaction over playable.json steps with default switches",
        },
        "neverApplied": ["reachable false", "source ref-literal-or-composite", "source ref-conflict"],
        "flagBits": FLAG_BITS,
        "flagComposites": FLAG_COMPOSITES,
        "counts": {
            "cutsceneRows": len(cut), "cutsceneQuests": len({r["quest"] for r in cut}),
            "cutsceneReachable": sum(1 for r in cut if r["reachable"]),
            "cutsceneFromScript": sum(1 for r in cut if r["source"] == "ref-sapphire-3.3"),
            "cutsceneMajorityDefault": sum(1 for r in cut if r["source"] == "ref-majority-default"),
            "otherRows": len(oth), "otherReachable": sum(1 for r in oth if r["reachable"]),
            "appliedMode1": sum(1 for r in rows if applied(r, 1)), "appliedMode2": sum(1 for r in rows if applied(r, 2)),
            "notApplicableSource": sum(1 for r in rows if r["source"] in ("ref-literal-or-composite", "ref-conflict")),
        },
        "informationOnly": {"note": "script flags on plain (non-cutscene) TC scenes without CONDITION_CUTSCENE: scene counts per flag set, never applied",
                            "byFlags": dict(sorted(info.items(), key=lambda kv: (-kv[1], kv[0])))},
        "rows": rows,
    }


def dump(doc: dict) -> str:
    head = {k: v for k, v in doc.items() if k != "rows"}
    text = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    lines = ",\n ".join(json.dumps(r, ensure_ascii=False) for r in doc["rows"])
    return text + ',\n "rows": [\n ' + lines + "\n ]\n}\n"


def main() -> int:
    text = dump(build()).replace("\n", "\r\n")
    if "--check" in sys.argv:
        if not OUT.is_file() or OUT.read_bytes().decode("utf-8") != text:
            print("scene-flags.json is NOT up to date (run tools/original-client/quests/build_scene_flags.py)")
            return 1
        print("scene-flags.json up to date")
        return 0
    OUT.write_bytes(text.encode("utf-8"))
    c = json.loads(text)["counts"]
    print("wrote %s: %s" % (OUT.relative_to(PROJECT), c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
