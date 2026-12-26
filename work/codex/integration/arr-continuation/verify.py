"""Offline only. Verify the front, prerequisite DAG, profile limits and optionally QuestRules."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
import continuation as menu

DATA = menu.ROOT / "data/original-client"
SOURCE = DATA / "quests"
OUT = menu.ROOT / "work/e27/suite/arr-continuation"
DOTNET = menu.ROOT / "work/engine_route/dotnet/dotnet.exe"
DLL = OUT / "bin/ArrContinuation/release/ArrContinuation.dll"
JOBS = {
    "uldah": ((1, "GLA", 66104), (2, "PGL", 66105), (7, "THM", 66106)),
    "gridania": ((4, "LNC", 65621), (5, "ARC", 65659), (6, "CNJ", 65660)),
    "limsa": ((3, "MRD", 65644), (26, "ACN", 65645)),
}
TOWNS = {"uldah": 130, "gridania": 132, "limsa": 128}
RESCUES = (66216, 66217, 66218)
INTRO = {v[2] for rows in JOBS.values() for v in rows}


def need(ok, location):
    if not ok:
        raise ValueError(location)


def expect_failure(fn):
    try:
        fn()
    except ValueError:
        return 1
    raise ValueError("Unexpected acceptance")


def read(path):
    need(path.resolve() == path and path.is_relative_to(menu.ROOT), path.name)
    return json.loads(path.read_bytes())


@contextmanager
def options(settings):
    # Mutations stay in this single-purpose test process. Do not copy unrelated options to output.
    previous = {key: os.environ[key] for key in os.environ if key.startswith("OF_")}
    try:
        for key in previous:
            del os.environ[key]
        os.environ.update(settings)
        yield
    finally:
        for key in list(os.environ):
            if key.startswith("OF_"):
                del os.environ[key]
        os.environ.update(previous)


def exists(key):
    path = DATA / key
    return path.resolve() == path and path.is_relative_to(DATA) and path.is_file()


def check_profile(name):
    request = {menu.SELECTOR: name}
    original = request.copy()
    overlay = menu.resolve(request)
    need(request == original and overlay[menu.SELECTOR] == name, "mutated request")
    need(overlay["OF_QUEST_LOCK_INTERIM"] == "0", "skill-lock bypass")
    ids = list(map(int, overlay[menu.IDS].split(",")))
    need(len(ids) == len(set(ids)) and not {66347, 70057, 69409, 70058}.intersection(ids), "duplicate or blocked ID")
    need(not any(token in name for name in overlay for token in ("PREGRANT", "_TEST", "DEBUG", "BYPASS", "CHEAT")), "test aid")
    menu.validate(overlay, expected_profile=name, exists=exists)
    stacked = {**request, menu.local_services.SELECTOR: "systems"}
    merged = {**stacked, **menu.resolve(stacked), **menu.local_services.resolve(stacked)}
    menu.validate(merged, expected_profile=name, exists=exists)
    # A changed selector, a missing gate, any hard-coded completion, mistyped alternatives,
    # altered scene mode and simultaneous independent trials cannot be silently accepted.
    bad = 0
    for key in overlay:
        partial = {k: v for k, v in overlay.items() if k != key}
        bad += expect_failure(lambda: menu.validate(partial, expected_profile=name))
    for key, value in (("OF_QUEST_LOCK_INTERIM", "1"), ("OF_PREGRANT", "1"),
                       ("OF_QUEST_VARS_COMPLETE", "first"), ("OF_DUTY_COMBAT", "0"),
                       ("OF_QB_BIND", "strict"), ("OF_QB_WIRE", "seq=early"),
                       ("OF_QUEST_RANGE_FALLBACK", "0"), ("OF_JOB_EVENT_TRIAL", "66622"),
                       ("OF_NO_TRAVEL", "1"), ("OF_TEST_WARP", "1"),
                       ("OF_LOCAL_SERVICES", "all"), (menu.SELECTOR.lower(), name),
                       ("OF_EXPANSION_QUEST_TRIAL", "67125"), ("OF_UNLOCK_ROUTE_TRIAL", "66235")):
        bad += expect_failure(lambda: menu.resolve({**request, key: value}))
    bad += expect_failure(lambda: menu.resolve(overlay))
    bad += expect_failure(lambda: menu.validate({**overlay, menu.IDS: overlay[menu.IDS] + ",70057"}))
    bad += expect_failure(lambda: menu.validate({**merged, "OF_MOB_SKILLS": "0"}))
    required, absent = menu.dependencies(name)
    present = set(required)
    for _, qid, cfc, zone in menu.arr_profile._DUTIES:
        present.update((f"quests/trial/{qid}.json", f"quests/trial/scenes/{qid}.json",
                        f"duties/cfc-{cfc}.json", f"spawns/encounters/{zone}.json"))
    menu.validate(overlay, expected_profile=name, exists=present.__contains__)
    for key in required + absent:
        altered = present ^ {key}
        bad += expect_failure(lambda: menu.validate(overlay, expected_profile=name, exists=altered.__contains__))
    return overlay, bad


def routes(name, chain):
    city, step = name.split("-", 1)
    terminal = next(target for stage, target, *_ in menu.STEPS if stage == step)
    ix = {row["id"]: row["order"] for row in chain}
    for job, code, intro in JOBS[city]:
        for rescue in RESCUES if ix[terminal[0]] >= ix[66216] else (None,):
            end = terminal[rescue - 66216] if len(terminal) == 3 else terminal[0]
            seq = []
            for row in chain[:ix[end] + 1]:
                q = row["id"]
                if row["branch"] not in {city, "shared"} or q in INTRO and q != intro:
                    continue
                if q == 66209 and city != "uldah" or q == 66210 and city == "uldah":
                    continue
                if 66216 <= q <= 66221 and q not in {rescue, rescue + 3}:
                    continue
                seq.append(q)
            need(seq[-1] == end and len(set(seq)) == len(seq), (name, "unexpected path"))
            yield job, code, seq
            if 66322 in seq:
                i, j = seq.index(66322), seq.index(66323)
                alternate = seq.copy()
                alternate[i], alternate[j] = alternate[j], alternate[i]
                yield job, code, alternate


def build_front(city):
    # Same paths and install order as bridge_front._events_build(), without a connection.
    import event_flow as ev
    import quest_trial
    import station_flow
    plans = ev.QuestPlans.load(str(SOURCE / "playable.json"))
    selected = quest_trial.ids()
    added = quest_trial.apply(plans)
    need(sorted(added) == sorted(selected), (city, "missing front IDs", sorted(set(selected) - set(added))))
    if station_flow.any_on():
        station_flow.apply(plans, ev.served_capabilities())
    docs = quest_trial.scene_docs(ev.sf.SceneDocs(str(SOURCE / "scenes")))
    npcs = ev.NpcTable.load(ev.NpcTable.runtime_path(str(DATA), TOWNS[city]))
    flow = ev.EventFlow(npcs, plans, ev.QuestMirror(), scene_docs=docs)
    need(flow.plans is plans and plans.scene_docs is docs, "front activation")
    return plans


def check_sources(name, paths, plans):
    """Check effective fallback locations in addition to file existence."""
    required, _ = menu.dependencies(name)
    all_ids = {i for *_, route in paths for i in route}
    scenes = {int(Path(p).stem) for p in required if p.startswith("quests/scenes/")}
    need(scenes == all_ids, (name, "scene scope mismatch", scenes ^ all_ids))
    # The source file and projected scene set can differ. Exercise the public
    # scene resolver; key hand-ins are patched by the existing runtime.
    need(plans.scene_docs.get(65808) == read(SOURCE / "trial/scenes/65808.json"), "camp exchange source")
    for qid in (66336, 66345, 66346):
        if qid in all_ids:
            need(plans.scene_docs.get(qid) == read(SOURCE / f"scenes/{qid}.json"), (qid, "ordinary fallback"))
    for qid, qb in menu._BATTLES:
        if qid in all_ids:
            rows = read(DATA / f"quest-battles/instance-qb{qb}.json")["battles"]
            need(len(rows) == 1 and (rows[0]["questId"], rows[0]["questBattleId"]) == (qid, qb),
                 (qid, qb, "incorrect battle mapping"))
    for qid, cfc, _ in menu._DUTIES:
        if qid in all_ids:
            steps = plans.get(qid)["steps"]
            need([s["dutyClearCfcId"] for s in steps if s.get("dutyClearCfcId")] == [cfc], (qid, cfc, "duty"))
    if name.endswith("-coast"):
        common = {int(p.split("/")[-1].split(".")[0]) for p in required
                  if p.startswith("quests/trial/scenes/")}
        from_chain = {row["id"] for row in read(menu.ROOT / "data/story/msq/chain.json")["quests"][82:144]}
        need(len(from_chain) == 62 and from_chain <= all_ids, "shared path incomplete")
        demand = {i for _, _, rows, _ in menu.STEPS for i in rows} - menu._SCENE_FALLBACK
        need(common & from_chain == demand | {65808}, "unexpected overlapping scene source")


def check_path(plans, job, seq, table):
    import event_flow as ev
    completed = []
    yes = no = 0

    def available(qid, level, past):
        mirror = ev.QuestMirror()
        mirror.apply_sync(dict(active=[], completed=past, attuned=[], level=level, jobId=job))
        return ev._available(plans, mirror, qid)

    for i in seq:
        q = plans.get(i)
        need(q and plans.scene_docs.get(i), (i, "missing definition or scenes"))
        req = q["requirements"]
        row = table[i]
        need(req["previous"] == row["prev"] and req["previousJoin"] == row["prevJoin"], (i, "dependency drift"))
        level = q["level"]
        need(level == row["level"], (i, "front level drift", level, row["level"]))
        need(available(i, level, completed), (i, job, "blocked", ev.unsupported_capabilities(q)))
        yes += 1
        if level > 1:
            need(not available(i, level - 1, completed), (i, "under-level"))
            no += 1
        for before in set(req["previous"]).intersection(completed):
            need(not available(i, level, [p for p in completed if p != before]), (i, "missing", before))
            no += 1
        completed.append(i)
        need(not available(i, level, completed), (i, "duplicate"))
        no += 1
        if i in RESCUES:
            for other in RESCUES:
                if i != other:
                    need(not available(other, 50, completed), (other, "second company"))
                    no += 1
    if seq[-1] == 66346:
        need(not available(66347, 50, completed) and
             ev.unsupported_capabilities(plans.get(66347)) == ["quest-battle"], "recheck QB59")
        no += 1
    return yes, no


def dotnet_env(settings):
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC", "PROCESSOR_ARCHITECTURE",
          "NUMBER_OF_PROCESSORS", "PATH", "USERPROFILE", "LOCALAPPDATA", "APPDATA",
          "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData", "ALLUSERSPROFILE") if key in os.environ}
    env.update(settings, TMP=str(OUT), TEMP=str(OUT), DOTNET_ROOT=str(DOTNET.parent),
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(OUT / "dotnet-home"), DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1", DOTNET_NOLOGO="1",
               DOTNET_MULTILEVEL_LOOKUP="0", DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_DbgEnableMiniDump="0",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", DOTNET_CLI_UI_LANGUAGE="en-US",
               NUGET_PACKAGES=str(menu.ROOT / "work/engine_route/nuget"))
    return env


def build_rules():
    need(OUT.resolve() == OUT and DOTNET.resolve() == DOTNET and DOTNET.is_file(), "unavailable local compiler")
    OUT.mkdir(parents=True, exist_ok=True)
    env = dotnet_env({})
    command = [DOTNET, "build", menu.HERE / "ArrContinuation.csproj", "-c", "Release", "--artifacts-path", OUT,
               "--source", env["NUGET_PACKAGES"], "--disable-build-servers", "-p:NuGetAudit=false",
               "-p:UseSharedCompilation=false", "-m:1", "-v:q"]
    subprocess.run(command, env=env, cwd=menu.ROOT, stdin=subprocess.DEVNULL, check=True, timeout=240)


def check_rules(overlay, paths, yes, no):
    need(DLL.resolve() == DLL and DLL.is_file(), "private rules check is not built")
    # Use the same independent MSQ reference as check_path. Equal totals alone
    # cannot catch changed levels or a prerequisite swapped for another ancestor.
    chain = read(menu.ROOT / "data/story/msq/chain.json")["quests"]
    expected = {r["id"]: {k: r[k] for k in ("id", "level", "prev", "prevJoin")} for r in chain}
    data = json.dumps([dict(job=code, quests=[expected[i] for i in ids]) for _, code, ids in paths])
    completed = subprocess.run([DOTNET, DLL], env=dotnet_env(overlay), cwd=menu.ROOT, input=data, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    need(completed.returncode == 0, (overlay[menu.SELECTOR], completed.stderr[-250:]))
    result = json.loads(completed.stdout)
    # The isolated rules library cannot certify 66347: only the offer probe above
    # checks that the unserved quest-battle capability keeps this quest invisible.
    front_only = len(paths) if paths[0][2][-1] == 66346 else 0
    need(result == dict(paths=len(paths), accepted=yes, rejected=no - front_only), (result, yes, no))
    return result


def source_parity(chain, table):
    # Compare selected trials to the existing replay. Do not execute the replay.
    limsa = (menu.ROOT / "work/codex/takeover3/arr-limsa/Program.cs.inc").read_text(encoding="utf-8-sig")
    replay = [int(q) for line in re.findall(r"int\[\] (?:rescue|toto|next|manor|coast)Trials=\[(.*?)\];", limsa)
              for q in re.findall(r"\d{5}", line)]
    available = {q["questId"] for q in read(SOURCE / "playable.json")["quests"]}
    need(len(replay) == len(set(replay)) == 71, "review changed trial assignments")
    by_stage = [i for _, _, ids, _ in menu.STEPS for i in ids]
    stop = table[66346]["order"] + 1
    need(replay[:len(by_stage)] == by_stage and len(by_stage) == 32, "selected trials and replay differ")
    need(set(by_stage) == {q["id"] for q in chain[84:stop]} - available, "trial closure upstream")
    need(set(replay) == {q["id"] for q in chain[84:213]} - available, "trial closure downstream")
    need(table[66347]["prev"] == [66346] and table[70057]["prev"] == [66058], "review forward boundary")
    coverage = read(menu.HERE.parent / "story-coverage/counts.json")
    need(coverage["ids"]["frontier"] == [70057], "review changed source availability")
    return replay[len(by_stage):]


def downstream(blocked, table):
    # This local-only diagnostic checks readiness one definition at a time, never
    # awards a missing quest and never puts the result in the user-facing selector.
    import event_flow as ev
    test = menu.resolve({menu.SELECTOR: "limsa-coast"})
    test[menu.IDS] += "," + ",".join(map(str, blocked))
    test.update(menu._flags("DUTY_BRAY_TRIAL DUTY_TITAN_TRIAL DUTY_VIGIL_TRIAL DUTY_GARUDA_TRIAL "
                            "QB60 QB61 QB62 QB63 QB64 QB65 QB86 WORKSHOP_TRIAL"))
    with options(test):
        plans = build_front("limsa")
        for i in blocked:
            q = plans.get(i)
            need(q and plans.scene_docs.get(i), (i, "downstream source missing"))
            need(q["requirements"]["previous"] == table[i]["prev"], (i, "downstream parent"))
        need(ev.unsupported_capabilities(plans.get(66347)) == ["quest-battle"], "recheck missing binding")
        need(not plans.get(70057), "review missing 70057")
        report = next(st for st in plans.get(66056)["steps"] if st["seq"] == 255)
        need(report.get("scenesBlocked") and ev.scene_interaction(plans.scene_docs, 66056, report) is None,
             "review 66056 stage 255")
        with options(dict(test, OF_SPARK_REPORT="1")):
            need(ev.scene_interaction(plans.scene_docs, 66056, report) is not None, "missing 66056 candidate")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rules", action="store_true", help="Build only the private rule probe from local sources and run it")
    parser.add_argument("--core", action="store_true", help="Check only each city's last selectable stage")
    args = parser.parse_args()
    if args.rules:
        build_rules()
    chain = read(menu.ROOT / "data/story/msq/chain.json")["quests"][:218]
    table = {row["id"]: row for row in chain}
    need(len(table) == 218 and all(r["order"] == n for n, r in enumerate(chain)), "2.0 index changed")
    blocked = source_parity(chain, table)
    need(menu.resolve({}) == {} and menu.resolve({"OF_DUTY": "1"}) == {}, "nonempty default")
    need(not set(menu.PROFILES).intersection(menu.arr_profile.PROFILES), "city profile shadowed")
    bad = sum(expect_failure(lambda: menu.resolve({menu.SELECTOR: n})) for n in
              ("limsa-council", "limsa-66347", "all", "limsa-COAST", "unknown", "limsa-coast,uldah-coast"))
    profs = menu.CORE if args.core else menu.PROFILES
    totals = dict(profiles=0, paths=0, accepted=0, rejected=0, profileRejections=0)
    rules = dict(paths=0, accepted=0, rejected=0)
    for name in profs:
        overlay, failures = check_profile(name)
        bad += failures
        paths = list(routes(name, chain))
        with options(overlay):
            plans = build_front(name.split("-", 1)[0])
            check_sources(name, paths, plans)
            counts = [check_path(plans, job, seq, table) for job, _, seq in paths]
            yes, no = map(sum, zip(*counts))
            used = {i for *_, seq in paths for i in seq}
            need(set(map(int, overlay[menu.IDS].split(","))) <= used, (name, "unreachable selection"))
        if args.rules:
            results = check_rules(overlay, paths, yes, no)
            for key in rules:
                rules[key] += results[key]
        totals["profiles"] += 1
        totals["paths"] += len(paths)
        totals["accepted"] += yes
        totals["rejected"] += no
        print(name, len(paths), yes, no, flush=True)
    totals["profileRejections"] = bad
    downstream(blocked, table)
    print("FRONT", json.dumps(totals))
    if args.rules:
        print("RULES", json.dumps(rules))
    print("OPEN 66347 QB59 | 66056 scene 255 | 70057 route | downstream trial IDs", len(blocked))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
