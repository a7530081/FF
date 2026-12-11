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
BASE = "c62ae1760c82ea606bfab278c74213632d634958"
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
before = {q["questId"]: q for q in json.loads(blob("data/original-client/quests/playable.json"))["quests"]}
# Layer 07 binds QB35 but makes no changes to capability labels or prerequisites.
prior_allowed = {i for i, q in before.items() if set(q["capabilities"]) <= caps}
now_allowed = {i for i, q in play.items() if set(q["capabilities"]) <= caps}
changed = sorted(i for i in before if before[i]["capabilities"] != play[i]["capabilities"])
# Replace a historical gap only when the per-quest correction is present in the built data.
if changed == [67636]:
    q = play[67636]
    step, = [s for s in q["steps"] if s["seq"] == 1]
    assert step["type"] == "talk" and not step["targetEobj"] and "eobj-interact" not in q["capabilities"]
    graph[67636]["missing"].remove("eobj")
current = summarize(caps)
prior = json.loads(blob("work/codex/arr-base/07-quest-battle/route.json"))["model"]
blocked = [q for q in graph.values() if "eobj" in q["missing"]]
result = {"base": BASE, "before": prior, "after": current,
          "added_to_cap_filter": sorted(now_allowed - prior_allowed),
          "removed_from_cap_filter": sorted(prior_allowed - now_allowed),
          "capability_labels_changed": changed,
          "listed_ids_unchanged": set(play) == set(before),
          "missing_prerequisites_of_67636": sorted(set(play[67636]["requirements"]["previous"]) - set(play)),
          "remaining_eobj_blockers": len(blocked),
          "eobj_as_only_gap": sorted(q["id"] for q in blocked if q["missing"] == ["eobj"]),
          "condition": "Continuous route model checks known prerequisites and capabilities; no live or full character eligibility claim."}
print(json.dumps(result, ensure_ascii=False, indent=2))
