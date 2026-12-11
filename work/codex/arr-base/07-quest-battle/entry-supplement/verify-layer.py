"""Replay scoped scene generation and verify that unresolved battle prompts cannot dispatch."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]


def read(path):
    return json.loads(path.read_bytes())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def require(condition, why):
    if not condition:
        raise ValueError(why)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    tree = args.checkout.resolve(strict=True)
    require(tree.is_relative_to(HERE) and (tree / ".git").is_dir(), "Use a private 07c checkout")
    scenes_dir = tree / "data/original-client/quests/scenes"
    build = tree / "work/lane-scenes"
    # Explicit local imports: the historical mapper contains a hard-coded secondary search path.
    load("sapphire_ref", build / "sapphire_ref.py")
    load("scene_mapper", build / "scene_mapper.py")
    producer = load("build_scenes", build / "build_scenes.py")
    front = tree / "work/original-client-run"
    load("event_packets", front / "event_packets.py")
    flow = load("scene_flow", front / "scene_flow.py")
    # The old battle builder runs a bulk rebuild at import time; evaluate only its actual lookup function.
    qb_builder = build / "build_quest_battles.py"
    parsed = ast.parse(qb_builder.read_bytes())
    entry, = [n for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name == "entry_of"]
    ns = {"SCN": scenes_dir, "json": json}
    exec(compile(ast.Module(body=[entry], type_ignores=[]), str(qb_builder), "exec"), ns)
    lookup = ns["entry_of"]
    overlay_path = tree / "work/e25c/tools/scene_event_order.py"
    overlay_fn, = [n for n in ast.parse(overlay_path.read_bytes()).body if isinstance(n, ast.FunctionDef) and n.name == "scene_doc"]
    overlay_ns = {"SM": sys.modules["scene_mapper"]}
    exec(compile(ast.Module(body=[overlay_fn], type_ignores=[]), str(overlay_path), "exec"), overlay_ns)
    expected = read(HERE / "evidence.json")
    record_path = ROOT / "work/quest-data/cache/records.json"
    records = read(record_path)
    plans = {r["questId"]: r for r in read(tree/"data/original-client/quests/playable.json")["quests"]}
    results = []
    for candidate in expected["entry_candidates"]:
        q = candidate["quest"]
        n = candidate["prompt_scene_under_review"]
        source = read(tree / f"data/story/scenes/{q}.json")
        installed = read(scenes_dir / f"{q}.json")
        # Preserve the later E25c annotations on top of the original lane generator.
        rel = f"data/original-client/quests/scenes/{q}.json"
        prior = json.loads(subprocess.check_output(["git", "-C", str(tree), "show", ":" + rel]))
        require(producer.apply_prompt_evidence(prior, q, source, records[str(q)]["defines"]), f"{q}: missing delta")
        require(prior == installed, f"{q}: changed fields outside verified prompt annotations")
        require(not producer.apply_prompt_evidence(prior, q, source, records[str(q)]["defines"]), f"{q}: not idempotent")
        rebuilt = producer.build_one(str(q), records[str(q)], source, {}, plans.get(q))
        def project_prompts(doc):
            return ([(it["sequence"], it["actor"]["id"], s["scene"], s.get("promptEvidence"), s.get("startsQuestBattle"))
                     for it in doc["interactions"] for s in it["scenes"] if s["scene"] == n],
                    [s for s in doc["unusedScenes"] if s["scene"] == n])
        require(project_prompts(rebuilt) == project_prompts(installed), f"{q}: lane renderer differs")
        refined = overlay_ns["scene_doc"](SimpleNamespace(q=q, lua=source, vals=records[str(q)]["defines"]), n)
        require(refined["startsQuestBattle"] is None and refined["promptEvidence"]["entryTriggerStatus"] == "unverified",
                f"{q}: E25c unit renderer lost unverified status")
        interact = [it for it in installed["interactions"] if any(s["scene"] == n for s in it["scenes"])]
        prompts = [s["promptEvidence"] for it in interact for s in it["scenes"] if s["scene"] == n]
        prompts += [s["promptEvidence"] for s in installed["unusedScenes"] if s["scene"] == n]
        prompt, = prompts
        call, = [r for r in candidate["decoded_prompt_calls"] if r["scene"] == n]
        require((prompt["define"], prompt["questBattleId"]) == (call["define"], call["qb"]), str(q))
        require(prompt["entryTriggerStatus"] == "unverified" and lookup(q, candidate["candidate_battle"]) is None, str(q))
        if interact:
            it, = interact
            run = flow.SceneRun(q, it, q, 1, npc=it["actor"]["id"])
            steps = [run.start()]
            for _ in range(len(it["playPlan"]) + 1):
                if run.done:
                    break
                steps.append(run.on_return(run.cur, [1]))
            notes = [note for step in steps for note in step.notes]
            require(run.done and any("trigger unverified" in note for note in notes), str(q))
            played = [flow.ep.decode_event_play(p)["scene"] for step in steps for name, _, p in step.packets if name == "EventPlay"]
            require(n not in played and sum(name == "EventFinish" for step in steps for name, _, _ in step.packets) == 1, str(q))
            require(not any(op.get("op") == "battle-enter" for step in steps for op in step.rules), str(q))
        results.append({"quest": q, "scene": n, "record_kind": "withheld" if interact else "unused",
                        "define": call["define"], "battle": call["qb"]})
    # Negative control: first scene in each of the four dual-prompt quests keeps its old disposition.
    controls = {}
    for quest, battle in ((65592, 8), (65612, 2), (65975, 9), (66103, 33)):
        ent = lookup(quest, battle)
        require(ent is not None, f"{quest}: lost first battle lookup")
        controls[quest] = {"qb": battle, "prompt": ent["promptScene"]}
    mixed = {"scene": 8, "steps": [{"kind": "yes_no_battle", "args": [{"define": s}]} for s in ("QUESTBATTLE0", "QUESTBATTLE1")]}
    unclear = producer.prompt_binding(1, mixed, {"QUESTBATTLE0": 1, "QUESTBATTLE1": 2})
    require(unclear.get("questBattleId") is None and unclear["entryTriggerStatus"] == "unverified", "Ambiguous prompt")
    unknown = producer.prompt_binding(1, {"scene":1, "steps":[{"kind":"yes_no_battle","args":[]}]}, {})
    require(unknown.get("questBattleId") is None and unknown["entryTriggerStatus"]=="unverified", "Unresolved prompt")
    battle53 = read(tree / "data/original-client/quest-battles/53.json")
    require(not battle53["enemies"]["layout"] and not battle53["adaptedProposal"]["waves"], "QB53 not dormant")
    report = {"records_sha256": hashlib.sha256(record_path.read_bytes()).hexdigest(),
              "regenerated_quests": len(results), "cases": results, "other_prompt_controls": controls,
              "ambiguous_or_missing_define_held": True, "qb53_runtime_enemy_rows": 0, "qb53_runtime_waves": 0}
    (tree / "07c-checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("7 generated maps checked, 4 withheld mapped prompts, 3 unused, 4 existing first-prompt controls")


if __name__ == "__main__":
    main()
