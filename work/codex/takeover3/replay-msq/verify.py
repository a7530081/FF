"""Full ARR fixture verification against catalogue, story, decoded definitions and lane exports."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare as prep
from prepare import ROOT, Q, read, require


def check_fixture(f, c, q, story, prev):
    i = c["id"]
    require(f["schema"] == "e28-replay-quest/1" and f["replayStatus"] == "OPEN", i)
    require(i == f["questId"] == story["id"] == q["questId"], i)
    require(c["scenarioTreeSortKey"] == story["scenarioTree"]["orderKey"], i)
    require(all(f[k] == c[k] for k in ("name", "order", "patch", "level")), i)
    require(f["prerequisites"]["previous"] == c["previousQuests"] == f["setup"]["grantCompleted"], i)
    require(f["setup"]["startBranch"] == c.get("startBranch"), i)
    for key in ("issuer", "receiver"):
        require(f[key]["npcId"] == c[key]["enpcResident"], (i, key))
    require(f["rewards"] == q["rewards"], i)
    steps = f["steps"]
    seq = [s["seq"] for s in steps]
    require(seq[0] == 0 and seq[-1] == 255 and seq == sorted(set(seq)), (i, seq))
    require(seq == [s["seq"] for s in q["steps"]], i)
    require([s["seqAfter"] for s in steps] == seq[1:] + [None], i)
    actions = {}
    for step, src in zip(steps, q["steps"]):
        k = step["seq"]
        require(step["type"] == src["type"], (i, k))
        for n, act in enumerate(step["actions"]):
            require(n == act["n"], (i, k, n))
            actions[k, n] = act["op"]
            if act["op"] == "kill" and not act.get("name"):
                require(any("no BNpcName" in text for text in f["open"]), i)
            if act.get("sceneLabel") == "OPEN":
                require(not act.get("completesStep"), (i, k, n))
        if not any(r["seq"] == k for r in f["path"]):
            require(any(x.startswith(f"OPEN seq {k}:") for x in f["open"]), (i, k))
    for ref in f["path"]:
        require(actions.get((ref["seq"], ref["n"])) == ref["op"], i)
    require(f["ops"] == sorted(set(actions.values())), i)
    if prev and c["order"] < 146:
        # Keep the first two lanes as a separate oracle, excluding only tracked changes.
        allowed = {66086: ("playableListed", "playableStepsMatch"), 66284: ("playableListed", "definitionSource"),
                   66280: ("definitionSource",), 66282: ("definitionSource", "steps", "path", "ops"),
                   65983: ("steps", "path", "ops")}
        for key, val in prev.items():
            if key == "open":
                require(f[key][:len(val)] == val, (i, key))
            elif key == "steps" and i == 65879:
                before = deepcopy(f[key])
                step = next(s for s in before if s["seq"] == 4)
                require(step.pop("battleEvidence") == story["content"]["questBattles"], i)
                require(before == val, i)
            elif key not in allowed.get(i, ()):
                require(f[key] == val, (i, key))
        if i in (65983, 66282):
            before = deepcopy(f["steps"])
            for s in before:
                if s["type"] == "enter-area":
                    s["actions"] = [a for a in s["actions"] if a["op"] != "enter-area"]
            require(before == prev["steps"], i)
    if c["order"] >= 200:
        require(f["laneEvidence"]["walkability"] == prev["walkability"], i)
        for old, new in zip(prev["steps"], f["laneEvidence"]["steps"], strict=True):
            require(old["complete"] == new["complete"] and old["seq"] == new["seq"], i)
    if i == 70058:
        require(not any(r["seq"] == 6 for r in f["path"]), i)


def same(actual, reference, label):
    # JSON true, 1 and 1.0 are distinct in the fixture contract.
    def canon(obj):
        return json.dumps(obj, sort_keys=True, allow_nan=False)
    require(canon(actual) == canon(reference), f"unexpected data in {label}")


def mutations(data):
    first = data["index.json"]["quests"][0]["file"]
    edits = [(first, key, None) for key in (
        "questId", "name", "order", "issuer", "receiver", "path", "rewards", "setup", "prerequisites",
        "playableListed", "definitionSource", "ops", "lane", "schema")]
    edits.extend([("msq-gap/66053.json", "steps", []), ("msq-3/70058.json", "open", []),
                  ("msq-3/66894.json", "replayStatus", "PASS"), ("msq-3/70057.json", "laneEvidence", {}),
                  ("msq-2/index.json", "count", 0), ("index.json", "quests", [])])
    for name, key, value in edits:
        broken = dict(data[name], **{key: value})
        try:
            same(broken, data[name], name)
        except ValueError:
            continue
        raise ValueError(f"missed mutation {name}/{key}")
    return len(edits)


def inspect_overlays(rows):
    """Supplementary review only. No substitution or registration."""
    choices = {}
    for part, f, c, src, story, prev in rows:
        i = c["id"]
        for step in f["steps"]:
            seq = step["seq"]
            if any(r["seq"] == seq for r in f["path"]):
                continue
            candidates = []
            for path in sorted(Q.glob(f"e27-gap-*/{i}.json")):
                ob = read(path)
                q = ob if "steps" in ob else ob.get("definition")
                if not q:
                    continue
                require((q["questId"], q["name"]) == (i, c["name"]), path.name)
                projected = prep.build_fixture(c, q, path.name, False, story)
                actions = next(s for s in projected["steps"] if s["seq"] == seq)["actions"]
                for a in actions:
                    if a.get("completesStep"):
                        candidates.append((path.parent.name, a["op"], a.get("npcId"), a.get("scenes")))
            choices[(i, seq)] = candidates
    return choices


def reject_bad_chain(f, cat, src, story, prev):
    # Independently exercise the source-level validator on every quest.
    broken = deepcopy(f)
    broken["steps"][0]["seqAfter"] = None
    try:
        check_fixture(broken, cat, src, story, prev)
    except ValueError:
        return
    raise ValueError(f"missed broken first step in {cat['id']}")


def verify(output, overlays=False):
    ref = prep.expected()
    seen = {p.relative_to(output).as_posix() for p in output.rglob("*.json")}
    require(seen == set(ref), f"missing/extra: {sorted(seen.symmetric_difference(ref))}")
    fixtures = {}
    for name, expected in ref.items():
        file = output / name
        require(file.resolve().is_relative_to(output.resolve()), name)
        obj = read(file)
        same(obj, expected, name)
        if "questId" in obj:
            fixtures[obj["questId"]] = obj
    require(len(fixtures) == 298, "duplicate ID")
    gaps, dissent = [], []
    for _, _, cat, src, story, prev in prep.records():
        i = cat["id"]
        row = fixtures[i]
        check_fixture(row, cat, src, story, prev)
        reject_bad_chain(row, cat, src, story, prev)
        for s in row["steps"]:
            if not any(r["seq"] == s["seq"] for r in row["path"]):
                gaps.append((i, s["seq"]))
        if row["playableStepsMatch"] is False:
            dissent.append(i)
    if overlays:
        for key, options in inspect_overlays(prep.records()).items():
            print("OPEN candidate only", key, options)
    print("OPEN no path:", gaps)
    print("OPEN playable differs:", dissent)
    print("PASS", len(fixtures), "fixtures, 5 indexes,", sum(len(f["steps"]) for f in fixtures.values()),
          "steps,", mutations(ref) + len(fixtures), "mutations detected. No live test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("--overlays", action="store_true", help="list offline candidates for uncovered steps")
    args = parser.parse_args()
    location = args.fixtures.resolve()
    require(location.is_relative_to(prep.TMP.resolve()) or
            location == (ROOT / "tests/fixtures/e28-replay").resolve(), "unexpected fixture location")
    verify(location, args.overlays)
