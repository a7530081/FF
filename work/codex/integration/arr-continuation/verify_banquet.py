"""Audit the three contest extensions in the actual front, without starting services.

Run with the project's Python -I -S -B. The prior-completion sets in verify.check_path
are temporary offer predicates. This never writes a journal, reports a victory or
calls the old route's dialogue-only contest. Replayed field and duty evidence for
this segment can be traced to takeover3/arr-city-rules/Program.cs.inc CheckCoast,
CheckEgg, CheckDesert, CheckBray and the vineyard/feast routines. The next duty
66393 uses an inferred placement and is intentionally not selected.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as audit
import content_profiles as menu

need = audit.need


def trace(chain):
    after = [qid for qid, source in menu.BANQUET]
    start = next(i for i, q in enumerate(chain) if q["id"] == 66347)
    actual = [q["id"] for q in chain[start:start + len(after) + 2]]
    need(actual == [66347, *after, 66393] and after[-1] == 66392, "changed main route")
    need(len(set(after)) == len(after) == 16, "unexpected segment")
    trial = [qid for qid, source in menu.BANQUET if source != "base"]
    replay = audit.menu.ROOT / "work/codex/takeover3/arr-limsa/Program.cs.inc"
    need(replay.resolve() == replay, "redirected replay source")
    text = replay.read_text(encoding="utf-8-sig")
    for label, expected in (("coastIds", after), ("coastTrials", trial)):
        row = re.search(r"int\[\] " + label + r"=\[([^\]]+)\];", text)
        need(row is not None, "missing original replay selection")
        ids = [int(s) for s in re.findall(r"\d{5}", row[1])]
        need(ids[ids.index(66348):ids.index(66393)] == expected, "source selection drift")
    return after, trial


def build_front(city, systems, titan=False):
    # Same order as bridge_front._events_build. The systems profile also adds
    # the independently checked artisan routes, which must not count as MSQ.
    import artisan_routes
    import event_flow as ev
    import quest_trial
    import station_flow

    plans = ev.QuestPlans.load(str(audit.SOURCE / "playable.json"))
    other = set(artisan_routes.ALLOWED) if systems else set()
    ids = set(quest_trial.ids())
    need(not ids.intersection(other), "artisan quests duplicated in ARR")
    added = quest_trial.apply(plans)
    need(len(added) == len(set(added)) and set(added) == ids | other, "front did not attach exact request")
    if station_flow.any_on():
        station_flow.apply(plans, ev.served_capabilities())
    docs = quest_trial.scene_docs(ev.sf.SceneDocs(str(audit.SOURCE / "scenes")))
    npcs = ev.NpcTable.load(ev.NpcTable.runtime_path(str(audit.DATA), audit.TOWNS[city]))
    flow = ev.EventFlow(npcs, plans, ev.QuestMirror(), scene_docs=docs)
    need(flow.plans is plans and plans.scene_docs is docs, "missing stage overlays")
    if titan:
        need(docs.get(66393) == audit.read(audit.SOURCE / "scenes/66393.json"), "Titan scene")
        need([(s["seq"], s["dutyClearCfcId"]) for s in plans.get(66393)["steps"]
              if s.get("dutyClearCfcId")] == [(2, 57)], "Titan duty stage")
    else:
        need(plans.get(66393) is None, "unreviewed Titan activation")
    for qid, source in menu.BANQUET:
        folder = "trial/scenes" if source == "trial-scene" else "scenes"
        need(docs.get(qid) == audit.read(audit.SOURCE / folder / f"{qid}.json"), (qid, "wrong scene"))
    duty = [(step["seq"], step["dutyClearCfcId"]) for step in plans.get(66368)["steps"]
            if step.get("dutyClearCfcId")]
    need(duty == [(3, 8)], "Brayflox completion stage mismatch")
    return plans


def check(city, systems, chain, table, after, trial):
    name = city + "-banquet"
    request = {menu.SELECTOR: name}
    if systems:
        request[menu.local_services.SELECTOR] = "systems"
    delta = menu.resolve(request)
    env = {**request, **delta, **menu.local_services.resolve(request)}
    selected = list(map(int, env[audit.menu.IDS].split(",")))
    original = menu.resolve({menu.SELECTOR: city + "-contest"})
    before = list(map(int, original[audit.menu.IDS].split(",")))
    need(selected == before + trial and len(selected) == len(set(selected)), "wrong trial list")
    need(env["OF_QUEST_LOCK_INTERIM"] == "0" and env["OF_QB59_CONTEST"] == "1"
         and env["OF_DUTY_COMBAT"] == "1" and env["OF_DUTY_BRAY_TRIAL"] == "1", "missing gate")
    with audit.options(env):
        plans = build_front(city, systems)
        paths = accepted = refused = 0
        for job, _, prior in audit.routes(city + "-coast", chain):
            yes, no = audit.check_path(plans, job, prior + [66347, *after], table)
            paths += 1
            accepted += yes
            refused += no
    return dict(profile=name, systems=systems, selected=len(selected), paths=paths,
                accepted=accepted, refused=refused)


def main():
    chain = audit.read(audit.menu.ROOT / "data/story/msq/chain.json")["quests"]
    table = {row["id"]: row for row in chain}
    after, trial = trace(chain)
    results = [check(city, services, chain, table, after, trial)
               for services in (False, True) for city in audit.menu.CITIES]
    for row in results:
        need(row["paths"] == 6 * len(audit.JOBS[row["profile"].split("-")[0]]), "missing route")
    print(json.dumps(dict(scope="offers-only", prerequisite=66347, segment=menu.BANQUET,
                          firstExcluded=66393, profiles=results), indent=2))


if __name__ == "__main__":
    main()
