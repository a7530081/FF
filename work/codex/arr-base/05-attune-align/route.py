"""Recompute layer 05 from immutable project data. No game or server import."""
import argparse
import ast
import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "d86be35176e597a04b7242ca8226a2ba806575a6"


def source(path):
    return subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "-C", str(ROOT), "show", f"{BASE}:{path}"]
    ).decode("utf-8-sig")


def read(path):
    return json.loads(source(path))


def served(front, rules):
    front_set = ast.literal_eval(re.search(r"^SUPPORTED_CAPABILITIES = (\{[^}]+\})", front, re.M)[1])
    rules_row = next(line for line in rules.splitlines() if " FrontServedCapabilities = " in line)
    rules_set = set(re.findall(r'"([^"]+)"', rules_row))
    assert front_set == rules_set
    return front_set


model = read("work/codex/arr-base/roadmap.json")
play = {q["questId"]: q for q in read("data/original-client/quests/playable.json")["quests"]}
graph = {q["id"]: q for q in model["input_graph"]}
stages = model["route_stations"]
before = served(source("work/original-client-run/event_flow.py"), source("src/Reimagined.Runs/ClientQuests.cs"))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--checkout", type=Path, default=HERE / "local", help="Patched isolated checkout")
local = parser.parse_args().checkout.resolve(strict=True)


def summarize(caps):
    listed = {qid for qid, q in play.items() if set(q.get("capabilities", [])) <= caps}
    cities = {}
    for city, variants in {
        "uldah": {"GLA": 66104, "PGL": 66105, "THM": 66106},
        "gridania": {"LNC": 65621, "ARC": 65659, "CNJ": 65660},
        "limsa": {"MRD": 65644, "ACN": 65645},
    }.items():
        def available(qid, done):
            if qid not in listed:
                return False
            q = graph[qid]
            missing = set(q["missing"])
            if qid in attune and "attune" in caps:
                missing.discard("data")
            req = q["requires"]
            return not missing and (not req or (
                any(p in done for p in req) if q.get("previous_join") == "any" else all(p in done for p in req)
            ))

        for job, variant in variants.items():
            @lru_cache(None)
            def walk(idx, sequence):
                if idx == len(stages[city]):
                    return sequence, []
                done = set(sequence)
                while True:
                    additions = {i for i in listed - done if i in graph and graph[i]["kind"] != "main" and available(i, done)}
                    if not additions:
                        break
                    done.update(additions)
                station = stages[city][idx]
                ids = [variant] if station["key"] == "20:" + city else station["quests"]
                branches = [walk(idx + 1, sequence + (i,)) for i in ids if available(i, done)]
                return max(branches, key=lambda b: len(b[0])) if branches else (sequence, ids)
            finished, blocked = walk(0, ())
            cities.setdefault(city, {})[job] = {"length": len(finished), "completed": finished, "blocked_at": blocked}
    return {"listed": len(play), "cap_candidates": len(listed), "cities": cities}


attune = {}
for qid, q in play.items():
    if "attune" not in q.get("capabilities", []):
        continue
    step, = [s for s in q["steps"] if s["type"] == "attune-aetheryte"]
    attune[qid] = {
        "seq": step["seq"], "objectives": [t["text"] for t in step["todos"]],
        "target_npcs": [n["enpcBaseId"] for n in step["targetEnpc"]],
        "mapped_scenes": [s["scene"] for s in step["scenes"]],
        "completing_interaction_actors": [i["actorId"] for i in step["interactions"] if i["completesStep"]],
    }

actual = served((local / "work/original-client-run/event_flow.py").read_text(encoding="utf-8-sig"),
                (local / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8-sig"))
result = {
    "base": BASE, "before": summarize(before), "layer05": summarize(actual),
    "if_only_constants_changed": summarize(before | {"attune"}),
    "conditional_model": "Only capability, listed data, known prerequisites, and historical gap categories. No live confirmation, levels, guild, or zone service simulation.",
    "seven_steps": attune,
}
(HERE / "route.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

