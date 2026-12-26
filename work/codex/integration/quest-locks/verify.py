"""Explain real skill gates using only supplied tables. Never offer quests or grant rewards."""
from __future__ import annotations

import argparse
import csv
import io
import json
from collections import Counter, defaultdict
import os
import subprocess
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE / ".artifacts"


def probe():
    dotnet = ROOT / "work/engine_route/dotnet/dotnet.exe"
    feed = ROOT / "work/engine_route/nuget"
    scratch = OUT / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("OF_")}
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(OUT / "cli"),
               DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", NUGET_PACKAGES=str(OUT / "packages"),
               NUGET_HTTP_CACHE_PATH=str(OUT / "http"), TEMP=str(scratch), TMP=str(scratch))
    for command in (["build", HERE / "QuestLocks.csproj", "--artifacts-path", OUT,
                     "--configuration", "Release", "--source", feed, "--disable-build-servers",
                     "-p:NuGetAudit=false", "-p:UseSharedCompilation=false", "-m:1", "--verbosity", "quiet"],
                    [OUT / "bin/QuestLocks/release/QuestLocks.dll"]):
        subprocess.run([dotnet, *command], cwd=HERE, env=env, stdin=subprocess.DEVNULL, check=True, timeout=300)

QUESTS = ROOT / "data/original-client/quests"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def indexed(rows, key):
    table = {}
    for row in rows:
        q = int(row[key])
        check(q not in table, f"duplicate quest {q}")
        table[q] = row
    return table


def join(seq):
    return " ".join(map(str, sorted(set(seq))))


def alternatives(plans):
    """Keep only incomparable work sets. The same ancestor counts once across branches."""
    plans = set(plans)
    return {p for p in plans if not any(q < p for q in plans)}


def required(chains, mode):
    if not chains:
        return {frozenset()}
    if mode == "any":
        return alternatives(set().union(*chains))
    check(mode == "all", f"bad composition {mode}")
    return alternatives(frozenset().union(*p) for p in product(*chains))


class Dependencies:
    """One work item per blocked class quest. Non-class prerequisites stop traversal."""
    def __init__(self, definitions, aliases, active, rows):
        self.definitions = definitions
        self.aliases = aliases
        self.active = active
        self.rows = rows
        self.known = {}
        self.memo = {}
        self.external = set()

    def source(self, q):
        if q in self.known:
            return self.known[q]
        if q in self.definitions:
            x = self.definitions[q]
            if not any(g.startswith("class:") for g in x["groups"]):
                return None
            fields = x["requirements"]
            label = "ARR"
        else:
            sources = [(sub, QUESTS / sub / f"{q}.json") for sub in ("e27-hw-jobs", "e27-sb-jobs")]
            candidates = [(sub, path) for sub, path in sources if path.is_file()]
            if not candidates:
                return None
            check(len(candidates) == 1, f"ambiguous expansion source {q}")
            sub, path = candidates[0]
            x = read(path)
            check(x["questId"] == q, f"wrong record for {q}")
            if sub == "e27-hw-jobs":
                check(x["registered"] is False and x["enabled"] is False, f"re-assess activation {q}")
                fields = {"previous": [p["id"] for p in x["previous"]["quests"]],
                          "previousJoin": x["previous"]["join"]}
                check(sorted(fields["previous"]) == sorted(x["sheet"]["PreviousQuest"]),
                      f"HW precedent differs from local source {q}")
                label = "HW"
            else:
                check(x["e27"]["registered"] is False and x["e27"]["enabled"] is False, f"re-assess activation {q}")
                fields = x["requirements"]
                label = "SB"
        check(fields["previousJoin"] in {"all", "any"}, f"unsupported predecessor rule {q}")
        self.known[q] = label, x, fields
        return self.known[q]

    def work(self, q, visiting=frozenset()):
        if q in self.active:
            return {frozenset()}
        if q in self.memo:
            return self.memo[q]
        if q in visiting:
            return set()  # a circular edge cannot be an entry
        info = self.source(q)
        if not info:
            self.external.add(q)
            return {frozenset([q])}
        _, _, fields = info
        chains = []
        for p in fields["previous"]:
            choices = (p, *self.aliases.get(p, []))
            chain = set().union(*(self.work(a, visiting | {q}) for a in choices))
            chains.append(alternatives(chain))
        inherited = required(chains, fields["previousJoin"])
        # A loaded, served quest can be blocked entirely by its prerequisites.
        r = self.rows.get(q)
        own = set() if r and r["registered"] and not r["unserved"] else {q}
        work = {plan | own for plan in inherited}
        if work:
            self.memo[q] = work
        return work


def negative_checks():
    check(required([{frozenset([1])}, {frozenset([1, 2])}], "any") == {frozenset([1])}, "any")
    check(required([{frozenset([1])}, {frozenset([1, 2])}], "all") == {frozenset([1, 2])}, "all")
    check(not required([{frozenset([1])}, set()], "all"), "no witness")
    check(required([set(), {frozenset([2])}], "any") == {frozenset([2])}, "valid alternate")
    def node(prev, mode="all"):
        return {"groups": ["class:test"], "requirements": {"previous": prev, "previousJoin": mode}}
    defs = {1: node([2]), 2: node([1]), 3: node([1, 4], "any"), 4: node([5]), 5: node([])}
    served = {i: {"registered": True, "unserved": []} for i in [1, 2, 3, 4, 5]}
    trial = Dependencies(defs, {}, {5}, served)
    check(not trial.work(1), "cycle")
    check(trial.work(3) == {frozenset()}, "cycle must not poison a valid branch")
    trial = Dependencies(defs, {2: [5]}, {5}, served)
    check(trial.work(1) == {frozenset()}, "valid alias")
    trial = Dependencies(defs, {}, {5}, {**served, 4: {"registered": True, "unserved": ["quest-battle"]}})
    check(trial.work(3) == {frozenset([4])}, "listed but unserved")
    trial = Dependencies(defs, {}, {5}, {**served, 4: {"registered": False, "unserved": []}})
    check(trial.work(3) == {frozenset([4])}, "parseable but unregistered")


def compare_candidates(result, original, live, selected):
    # Runtime review of alternative rows remains separate from the e25d baseline.
    family = {
        65991: "ACN-SMN-SCH", 65855: "MRD-WAR", 66611: "THM-BLM",
        66617: "CNJ-WHM", 66629: "ACN-SMN-SCH"
    }
    candidates = indexed(result["candidates"], "id")
    check(set(candidates) == set(family) | {65993}, "alternate source set")
    check(not set(result["reconsidered"]) & selected, "a held row now changes a route")
    events = {}
    for i, abbr in family.items():
        source = indexed(read(QUESTS / f"class-{abbr}.json")["quests"], "questId")[i]
        alt = "e27-gap-data-4" if i == 65991 else "e27-blk-msq-missing"
        snapshot = read(QUESTS / alt / f"{i}.json")
        check(source["questId"] == snapshot["questId"] == i, f"stale candidate {i}")
        # conditionType 3 also names non-enemy objects. Do not compare unrelated listeners.
        listeners = [s["conditionValue"] for s in source["listenerParamsRaw"]
                     if s["conditionType"] == 3 and 0 < s["listener"] < 1000000]
        def event_ids(definition):
            return [k["eventEnemy"]["levelRow"] for s in definition["steps"]
                    for k in s["kills"] if k.get("eventEnemy")]
        side = event_ids(snapshot)
        machine = candidates[i]["events"]
        check(list(dict.fromkeys(side)) == machine, f"unexpected parsed event rows {i}")
        check(all(k["eventEnemy"]["placement"]["levelId"] == k["eventEnemy"]["levelRow"]
                  for s in snapshot["steps"] for k in s["kills"] if k.get("eventEnemy")), f"placement drift {i}")
        events[i] = dict(original=event_ids(original[i]), listeners=listeners, held=side,
                         parsed=machine, missing=sorted(set(listeners) - set(machine)))
    check(events[65991]["original"] == [4260926, 4260926] and
          events[65991]["listeners"] == events[65991]["held"] == [4260926, 4260927], "ACN placement changed")
    check({i: v["missing"] for i, v in events.items() if v["missing"]} == {66617: [4306641]},
          "listener comparison needs review")
    proof = read(ROOT / "work/codex/arr-base/round2-fixes/jobs/advance/verified.json")
    rules = indexed(proof["rules"], "Id")
    check([r["Targets"] for r in rules[65991]["Goals"] if r["Kind"] == "event-death"] == [[4260926]],
          "old proof no longer differs")
    check(66090 in proof["result"]["open"], "PGL unresolved step changed")
    for i in [65991,65992,65993,66639,66090,66091,66234,66094]:
        q = live.get(i, original[i])
        check(rules[i]["Prior"] == q["requirements"]["previous"] and
              rules[i]["Any"] == (q["requirements"]["previousJoin"] == "any"), f"prior conflict {i}")
    for i, owner in [(30,66094),(50,65993),(72,66608),(76,66620),(83,66633)]:
        battle = read(QUESTS.parent / f"quest-battles/{i}.json")
        check(battle["questBattleId"] == i and battle["quest"]["id"] == owner, f"battle owner {i}")
        check(owner not in map(int, result["bindings"]), f"binding appeared {i}")
    scenes = {}
    for i in (65992,65993,66639,66094):
        script = read(ROOT / f"data/story/scenes/{i}.json")
        check(script["questId"] == i, "wrong scene file")
        methods = {s["scene"]: [a.get("method") for a in s["steps"]] for s in script["scenes"]}
        scenes[i] = {name: sorted(k for k, ops in methods.items() if name in ops)
                     for name in ("YesNoQuestBattle", "QuestReward", "QuestCompleted")}
    check(scenes[65992]["YesNoQuestBattle"] == scenes[65993]["YesNoQuestBattle"] == [4] and
          scenes[66094]["YesNoQuestBattle"] == [14], "battle scene drift")
    check(scenes[66639]["QuestReward"] == scenes[66639]["QuestCompleted"] == [3], "report drift")
    return dict(alternativeEventRows=events, relevantScenes=scenes,
                unservedAfterReplacement={q: r["unserved"] for q,r in candidates.items()})


def as_csv(lines):
    buf = io.StringIO()
    table = csv.DictWriter(buf, fieldnames=list(lines[0]), lineterminator="\n")
    table.writeheader()
    table.writerows(lines)
    return buf.getvalue()


def event_compare(defs, audit, selected):
    """Never infer a position or an event kill from a counter-only step."""
    tables = {}
    lines, mismatches, counters = [], [], []
    for q in sorted(selected & set(defs)):
        src = defs[q]
        groups = [g[6:] for g in src["groups"] if g.startswith("class:")]
        check(len(groups) == 1, f"unclear class file {q}")
        family = groups[0]
        if family not in tables:
            tables[family] = indexed(read(QUESTS / f"class-{family}.json")["quests"], "questId")
        cls = tables[family][q]
        expected = [(s["actorSpawnSeq"], s["conditionValue"]) for s in cls["listenerParamsRaw"]
                    if s["conditionType"] == 3 and 0 < s["listener"] < 1000000]
        events = [(s["seq"], k["eventEnemy"]["levelRow"]) for s in src["steps"]
                  for k in s["kills"] if k.get("eventEnemy")]
        if not events:
            if expected:
                check(any(k.get("counter") for s in src["steps"] for k in s["kills"]), f"unclassified {q}")
                counters.append(q)
            continue
        parsed = [(z["seq"], z["level"]) for z in audit.get(q, {}).get("events", [])]
        if q in audit:
            check(parsed == list(dict.fromkeys(events)), f"parser behaviour changed {q}")
        if set(events) != set(expected):
            mismatches.append(q)
        def display(values):
            return " ".join(f"{seq}/{level}" for seq, level in values)
        lines.append(dict(quest_id=q, family=family, expected_listener_candidates=display(expected),
                          event_rows=display(events), parsed=display(parsed) if q in audit else "rejected",
                          listener_only=display(sorted(set(expected) - set(events))),
                          event_only=display(sorted(set(events) - set(expected))),
                          exact_set=int(set(events) == set(expected))))
    matched = [r["quest_id"] for r in lines if r["exact_set"]]
    check({66622,66623} <= set(matched) and {66592,66616} <= set(mismatches), "event sample drift")
    check(defs[66623]["requirements"]["previous"] == [66622] and
          defs[66622]["requirements"]["previous"] == [66621], "BRD link changed")
    for i in [66622,66623]:
        check(audit[i]["unserved"] == ["event-enemies"] and not defs[i]["gates"] and
              [x["type"] for x in defs[i]["steps"]] == ["accept","kill","report"],
              f"simple event sample changed {i}")
    return as_csv(lines), dict(matched=matched, mismatch=mismatches, counterOnly=counters)

def collect(result):
    source = read(QUESTS / "playable.json")
    live = indexed(source["quests"], "questId")
    definitions = indexed(read(QUESTS / "definitions-e25d.json")["quests"], "questId")
    aliases = {int(k): v for k, v in source["aliases"].items()}
    gates = HERE.parent / "job-coverage/gates.csv"
    with gates.open(encoding="utf-8-sig", newline="") as fp:
        raw = indexed(csv.DictReader(fp), "quest_id")
    selected = {i for i, g in raw.items() if int(g["combined_gate"])}
    default = {i for i, g in raw.items() if int(g["default_gate"])}
    actions = defaultdict(set)
    for skill in result["skills"]:
        actions[skill["quest"]].update(skill["actions"])
    check(default <= selected and set(actions) | set(result["traits"]) == selected, "skill sources changed")
    check({q for q,r in raw.items() if int(r["reachable"])} == set(raw) & set(result["reachable"]),
          "job-coverage and production quest reachability differ")
    check({q for q,r in raw.items() if int(r["formally_loaded"])} == set(raw) & set(live), "registered set changed")
    audit = indexed(result["rows"], "id")
    rejected = {int(k): v for k,v in result["rejected"].items()}
    reviewed = set(result["reviewAccepted"])
    check(reviewed.isdisjoint(rejected) and reviewed | set(rejected) == set(definitions), "missing review rows")
    check(set(audit) == set(live) | reviewed, "bad review union")
    check({i for i,r in audit.items() if r["registered"]} == set(live), "registration drift")
    effective = definitions | live
    for i,r in audit.items():
        req = effective[i]["requirements"]
        check(r["prior"] == req["previous"] and r["join"] == req["previousJoin"], f"predecessor drift {i}")
    deps = Dependencies(effective, aliases, set(result["active"]), audit)
    totals, caps, starts = Counter(), Counter(), Counter()
    lines = []
    for q in sorted(selected):
        origin, x, req = deps.source(q)
        r = audit.get(q)
        if origin == "HW":
            reason = "inventory"
            missing = x["e27"]["capabilitiesUnserved"]
        elif origin == "SB":
            reason = "proposal"
            missing = x["capabilities"]
        elif r is None:
            reason = rejected[q]
            missing = []
        else:
            missing = r["unserved"]
            reason = "capability" if missing else "prerequisite"
            caps.update(missing)
        totals[reason] += 1
        plans = deps.work(q)
        check(bool(plans) and all(plans), f"unresolved cycle or opened route {q}")
        options = {s - deps.external for s in plans}
        best = min(map(len, options))
        pending = sorted(join(s) for s in options if len(s) == best)
        outside = set().union(*(p & deps.external for p in plans if len(p - deps.external) == best))
        all_ids = set().union(*options)
        starts.update(i for i in all_ids if deps.work(i) == {frozenset([i])})
        lines.append(dict(quest_id=q, default_gate=int(q in default), source=origin, registered=int(q in live),
                          source_actions=join(actions[q]), direct_join=req["previousJoin"],
                          direct_previous=join(req["previous"]), obstacle=reason, capability_hints=join(missing),
                          min_class_changes=best, shortest_sets=" | ".join(pending), external_stops=join(outside)))
    extra = {q for q, row in raw.items() if q in live and int(row["action_count"]) and q not in selected}
    bindings = {int(k): v for k,v in result["bindings"].items()}
    listed = sorted(set(live) & selected)
    check(not set(listed) & set(bindings), "battle binding changed")
    check(not selected & (set(result["reachable"]) | set(result["active"])), "live reachability changed")
    check(not any(audit[q]["possible"] for q in set(audit) & selected), "review route needs reassessment")
    check(actions[66639] == {25803} and actions[66094] == {25761, 36940}, "action mapping changed")
    check(listed == [66094, 66608, 66620, 66633, 66639] and extra == {65750,65752,66595}, "listed gates changed")
    check(set(rejected) & selected == {65855,66611,66617,66629}, "rejected list changed")
    check(deps.work(66639) == {frozenset([65991,65992]), frozenset([65991,65993])}, "ACN alternatives")
    check(deps.work(66094) == {frozenset([66090,66091,66094]), frozenset([66090,66234,66094])},
          "PGL alternatives")
    summary = dict(default=len(default), combined=len(selected), registered=listed,
                   listedOutsideProfile=sorted(extra), parserAccepted=len(reviewed), parserRejected=len(rejected),
                   blockedByReason=dict(totals), unservedOverlap=dict(caps), classRoots=dict(starts),
                   externalStops=sorted(deps.external), reachableWithGenericFlags=sorted(selected & set(result["active"])),
                   reachableInReview=sorted(q for q in selected & set(audit) if audit[q]["possible"]))
    summary.update(compare_candidates(result, definitions, live, selected))
    event_rows, summary["eventChecks"] = event_compare(effective, audit, selected)
    return {"blocks.csv": as_csv(lines), "events.csv": event_rows,
            "review.json": json.dumps(summary, indent=2, sort_keys=True) + "\n"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="rewrite only the reviewed counts and blockers")
    args = parser.parse_args()
    negative_checks()
    probe()
    outputs = collect(read(OUT / "review.json"))
    for name, text in outputs.items():
        target = HERE / name
        if args.refresh:
            target.write_text(text, encoding="utf-8", newline="\n")
        else:
            check(target.read_text(encoding="utf-8") == text, f"evidence changed: {name}")
    print("PASS reachability, alternatives, aliases, unserved steps and skill mappings")


if __name__ == "__main__":
    main()
