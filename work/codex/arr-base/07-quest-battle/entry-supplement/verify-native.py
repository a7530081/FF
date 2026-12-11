"""Audit seven entry leads and QB53 layouts against pinned project data and local TC rows."""
import argparse
from collections import Counter
import gzip

import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASE = "27f4109f342eaa089a96ca742d7f300c3d245f8e"
GIT = ["git", "-c", f"safe.directory={ROOT.as_posix()}", "-C", str(ROOT)]
EXD = ROOT.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"
sys.path.insert(0, str(ROOT / "tools/story"))
import _msq_schema as sheets

SCHEMAS = {
    "Quest": ROOT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
    "QuestBattle": ROOT / "state/test-work/story-schemas/QuestBattle.yml",
    "Level": ROOT / "tools/engine_route/town_schemas/Level.yml",
}
# These are search keys from the handoff. Each must match independent native and decoded inputs.
LEADS = [(65592, 55, 5, 2000978, 10), (65612, 3, 2, 2000709, 11), (65662, 90, 6, 1010213, 13),
         (65886, 40, 4, 2001470, 13), (65975, 10, 2, 1000448, 7), (66103, 34, 4, 1003890, 8),
         (70127, 5063, 1, 1006454, 2)]
LEGACY = "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/sapphire_legacy_layouts.jsonl.gz"


def project(path):
    raw = subprocess.check_output([*GIT, "show", f"{BASE}:{path}"])
    return json.loads(raw)


def read(name, ids, columns=None):
    sheets.MISSING_PAGES.clear()
    rows = sheets.read(EXD, name, SCHEMAS.get(name), rows=ids, want=columns)
    if sheets.MISSING_PAGES:
        raise ValueError(f"Incomplete local export: {sheets.MISSING_PAGES}")
    return rows


def pairs(row, prefix, count, key, value):
    return {row[f"{prefix}[{i}].{key}"]: row[f"{prefix}[{i}].{value}"] for i in range(count)
            if row[f"{prefix}[{i}].{key}"]}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def entry_evidence(quests, battles):
    output = []
    for quest, candidate, seq, actor, scene in LEADS:
        native = quests[quest]
        rows = []
        for i in range(64):
            slot = f"QuestListenerParams[{i}]."
            if native[slot + "Listener"] == actor and native[slot + "ActorSpawnSeq"] == seq:
                rows.append({"index": i, "actor_despawn_seq": native[slot + "ActorDespawnSeq"],
                             "condition_type": native[slot + "ConditionType"], "condition_value": native[slot + "ConditionValue"]})
        require(bool(rows), f"{quest}: candidate missing from TC Quest listeners")
        defines = pairs(native, "QuestParams", 50, "ScriptInstruction", "ScriptArg")
        source = project(f"data/story/scenes/{quest}.json")
        prompts = []
        for part in source["scenes"]:
            for step in part["steps"]:
                if step.get("kind") == "yes_no_battle":
                    symbol = step["args"][0]["define"]
                    require(source["defines"][symbol]["value"] == defines[symbol], f"{quest}: define mismatch")
                    prompts.append({"scene": part["scene"], "instruction": step["i"], "define": symbol,
                                    "qb": defines[symbol], "extra_args": step["args"][1:]})
        prompt, = [p for p in prompts if p["scene"] == scene]
        require(prompt["qb"] == (2 if quest == 65612 else candidate), f"{quest}: prompt identity changed")
        catalog = project(f"data/original-client/quests/scenes/{quest}.json")
        mapped = [{"seq": inter["sequence"], "actor": inter["actor"]["id"], "confidence": inter["confidence"],
                   "published_qb": step["startsQuestBattle"]["questBattleId"]}
                  for inter in catalog["interactions"] for step in inter["scenes"]
                  if step["scene"] == scene and step.get("startsQuestBattle")]
        battle = project(f"data/original-client/quest-battles/{candidate}.json")
        require(battle["entry"].get("confidence") == "none" and battle["entry"].get("actor") is None, f"{candidate}: existing entry now needs review")
        output.append({"quest": quest, "candidate_battle": candidate, "native_qb_row_exists": candidate in battles,
                       "actor": actor, "actor_spawn_seq": seq, "native_quest_listener_slots": rows,
                       "native_declared_battles": {k: v for k, v in defines.items() if re.fullmatch(r"QUESTBATTLE\d+", k)},
                       "prompt_scene_under_review": scene, "decoded_prompt_calls": prompts,
                       "published_mapped_interactions": mapped, "published_as_unused": scene in [r["scene"] for r in catalog["unusedScenes"]],
                       "trigger_status": "OPEN", "proven_actor_to_scene": False})
    return output


def indexed_prompt_scope():
    rows = project("data/original-client/quest-battles/index.json")["battles"]
    ids = sorted({r["questId"] for r in rows})
    inputs = "".join(f"{BASE}:data/story/scenes/{q}.json\n" for q in ids).encode()
    blobs = subprocess.check_output([*GIT, "cat-file", "--batch"], input=inputs)
    pos = 0
    counts = Counter()
    seconds = []
    for q in ids:
        end = blobs.index(b"\n", pos)
        _, kind, length = blobs[pos:end].split()
        require(kind == b"blob", str(q))
        pos = end + 1
        doc = json.loads(blobs[pos:pos + int(length)])
        pos += int(length) + 1
        require(doc["questId"] == q, str(q))
        for sc in doc["scenes"]:
            symbols = [step["args"][0]["define"] for step in sc["steps"] if step.get("kind") == "yes_no_battle"]
            if symbols:
                require(len(set(symbols)) == 1, f"{q}: multi-target prompt")
                counts.update(symbols)
                if symbols[0] != "QUESTBATTLE0":
                    seconds.append([q, sc["scene"], symbols[0]])
    require(pos == len(blobs) and len(ids) == 99 and counts == {"QUESTBATTLE0":108, "QUESTBATTLE1":3}, "Prompt scope changed")
    require(seconds == [[65592,10,"QUESTBATTLE1"], [65975,7,"QUESTBATTLE1"], [66103,8,"QUESTBATTLE1"]], "Second-prompt set changed")
    return {"index_rows": len(rows), "distinct_quests": len(ids), "call_counts": dict(counts), "second_calls": seconds}


def layout_evidence(battle):
    params = pairs(battle, "QuestBattleParams", 220, "ScriptInstruction", "ScriptValue")
    selected = {v: k for k, v in params.items() if re.fullmatch(r"INIT_(?:P_)?POP_\w+", k)}
    require(len(selected) == 18, "QB53 parameter count changed")
    controls = {v for k, v in params.items() if k.startswith("INIT_ENPC_POP_")}
    levels = read("Level", set(selected) | controls, {"Type", "Territory", "Object"})
    require(not set(selected) & set(levels), "TC Level gained placement evidence")
    require(len(controls) == 4 and all(levels[i]["Type"] == 8 and levels[i]["Territory"] == 288 for i in controls), "Level control failed")
    refs = {}
    with gzip.open(ROOT / LEGACY, "rt", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            ref = json.loads(line)
            idx = ref["layout_instance_id"]
            if idx in selected and ref["territory_id"] == 288 and ref["group_name"] == "QB_CLSARC_300_001":
                require(idx not in refs, "Ambiguous legacy layout match")
                refs[idx] = (line_no, ref)
    require(set(refs) == set(selected), f"only {len(refs)} reference matches")
    names = read("BNpcName", {r["bnpc_name_id"] for _, r in refs.values() if r["bnpc_name_id"]}, {"Column0"})
    bases = read("BNpcBase", {r["bnpc_base_id"] for _, r in refs.values()}, set())
    rows = []
    for idx, param in sorted(selected.items()):
        line_no, ref = refs[idx]
        nid = ref["bnpc_name_id"]
        text = names[nid]["Column0"] if nid else None
        require(ref["bnpc_base_id"] in bases and (not nid or text == ref["name_tw"]), "TC identity check failed")
        rows.append({"param": param, "script_value": idx, "legacy_line": line_no, "legacy_base": ref["bnpc_base_id"],
                     "legacy_name_id": nid, "tc_name_lookup": text, "legacy_level": ref["level_raw"],
                     "legacy_position": [ref["world_x"], ref["world_y"], ref["world_z"]],
                     "candidate_role": "allied" if param.startswith("INIT_P_POP_") else "enemy"})
    return {"quest": 65997, "battle": 53, "native_parameter_count": len(params), "native_level_matches": 0,
            "positive_tc_level_controls": sorted(controls), "legacy_file": LEGACY, "legacy_territory": 288,
            "legacy_group": "QB_CLSARC_300_001", "role_counts": dict(Counter(r["candidate_role"] for r in rows)),
            "nonzero_names_matching_tc": sum(bool(r["legacy_name_id"]) for r in rows),
            "placement_tier": "INFERRED: historical layout only. No native TC Level row for these 18 parameter values.",
            "runtime_waves_added": 0, "placements": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write evidence.json next to this script")
    args = parser.parse_args()
    quest_rows = read("Quest", {r[0] for r in LEADS})
    battle_rows = read("QuestBattle", {53, *(r[1] for r in LEADS)})
    evidence = {"base": BASE, "entry_candidates": entry_evidence(quest_rows, battle_rows),
                "indexed_prompt_scope": indexed_prompt_scope(), "qb53": layout_evidence(battle_rows[53])}
    require(sum(r["native_qb_row_exists"] for r in evidence["entry_candidates"]) == 6, "unexpected QuestBattle table coverage")
    path = HERE / "evidence.json"
    if args.write:
        path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    elif json.loads(path.read_bytes()) != evidence:
        raise ValueError("Stored and regenerated evidence differ")
    print("7 native listener candidates; 18 legacy references; 0 verified dispatches")


if __name__ == "__main__":
    main()
