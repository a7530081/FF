"""Recount the ARR route in an isolated checkout using the reviewed 05 algorithm."""
import argparse
import ast
import re
from functools import lru_cache
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "8faef362e7446e0d8a68e6f803f69e22be2a3428"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
args = parser.parse_args()
checkout = args.checkout.resolve(strict=True)


def blob(path):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT.as_posix()}",
                                    "-C", str(ROOT), "show", f"{BASE}:{path}"])


def read_json(path):
    return json.loads((checkout / path).read_bytes())


# Keep the model predicates consistent with 05; read playable and caps from the supplied checkout.
def served(front, rules):
    front_set = ast.literal_eval(re.search(r"^SUPPORTED_CAPABILITIES = (\{[^}]+\})", front, re.M)[1])
    rules_row = next(line for line in rules.splitlines() if " FrontServedCapabilities = " in line)
    rules_set = set(re.findall(r'"([^"]+)"', rules_row))
    assert front_set == rules_set
    return front_set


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

model = json.loads(blob("work/codex/arr-base/roadmap.json"))
graph = {q["id"]: q for q in model["input_graph"]}
stages = model["route_stations"]
play = {q["questId"]: q for q in read_json("data/original-client/quests/playable.json")["quests"]}
attune = {qid for qid, q in play.items() if "attune" in q.get("capabilities", [])}
caps = served((checkout / "work/original-client-run/event_flow.py").read_text(encoding="utf-8-sig"),
              (checkout / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8-sig"))
current = summarize(caps)
assert 65643 not in play
prior = json.loads(blob("work/codex/arr-base/05-attune-align/route.json"))["layer05"]
result = {"base": BASE, "reference_model": "05-attune-align/route.py",
          "same_as_05": json.loads(json.dumps(current)) == prior, "listed_65643": False,
          "model": current}
print(json.dumps(result, ensure_ascii=False, indent=2))
