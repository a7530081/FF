"""Offline Highlands offers and front-side source guards. No player state or service."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, build_front, menu, need, trace

ROUTE = (66054, 66419, 66420, 66422, 66423, 66425, 66426, 66433, 66446, 66447)
TRIALS = (66054, 66422, 66425, 66426, 66446, 66447)
OVERRIDES = set(TRIALS) - {66446}
ENEMIES = {
    66054: [(1988, 4296987)],
    66422: [(1989, 4289901), (1989, 4289905)],
    66425: [(1989, 4290078), (1989, 4290079), (1989, 4290080)],
    66446: [(1991, 4293113)],
}


def sources(plans):
    prior = 66414
    for qid in ROUTE:
        quest = plans.get(qid)
        req = quest["requirements"]
        need(req["previous"] == [prior] and req["previousJoin"] == "all", (qid, "prerequisite"))
        prior = qid
        file = f"{qid}.json"
        need((audit.SOURCE / "trial" / file).is_file() == (qid in TRIALS), (qid, "trial source"))
        override = audit.SOURCE / "trial/scenes" / file
        need(override.is_file() == (qid in OVERRIDES), (qid, "unexpected scene override"))
        scene = override if qid in OVERRIDES else audit.SOURCE / "scenes" / file
        doc = plans.scene_docs.get(qid)
        need(doc == audit.read(scene) and doc["questId"] == qid and doc["nativeId"] == quest["nativeId"]
             and doc["interactions"], (qid, "wrong scene"))
        actual = [(k["bnpcNameId"], k["eventEnemy"]["levelRow"])
                  for step in quest["steps"] for k in step.get("kills", [])]
        need(actual == ENEMIES.get(qid, []), (qid, "event enemy"))
    end = plans.scene_docs.get(66054)["interactions"]
    need(any(row["sequence"] == 255 and any(s["scene"] == 7 for s in row["scenes"]) for row in end),
         "66054 missing concluding scene")
    crates = next(s for s in plans.get(66447)["steps"] if s["seq"] == 3)
    need(crates["todos"][0]["counterMax"] == 3 and
         {(i["actorId"], i["headScene"]) for i in crates["interactions"] if i["headScene"] in (10, 12, 14)}
         == {(2002139, 10), (2002141, 12), (2002140, 14)}, "66447 crates")
    need(plans.get(66448) is None, "unexpected QB60")


def reject(env):
    import event_flow as ev
    import quest_trial
    for key, value, excluded in (
        ("REPORT_TRADE", "0", {66054, 66425, 66447}),
        ("VARS_SEED", "off", {66054, 66425, 66426, 66447}),
        ("EVENT_ENEMIES", "0", {66054, 66422, 66425, 66446}),
        ("VARS_COMPLETE", "first", {66425, 66446, 66447}),
        ("EOBJ", "0", {66054, 66425, 66447}),
    ):
        with audit.options({**env, "OF_QUEST_" + key: value,
                            "OF_QUEST_TRIAL": ",".join(map(str, TRIALS))}):
            fresh = ev.QuestPlans.load(str(audit.SOURCE / "playable.json"))
            result = set(quest_trial.apply(fresh))
            need(result == set(TRIALS) - excluded, (key, result))
            need(all(fresh.get(qid) is None for qid in excluded), ("leaked", key))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true", help="append trials to titan in this process only")
    args = parser.parse_args()
    chain = audit.read(audit.menu.ROOT / "data/story/msq/chain.json")["quests"]
    table = {q["id"]: q for q in chain}
    after, _ = trace(chain)
    segment = [q["id"] for q in chain if 161 <= q["order"] <= 175]
    need(segment == [66393, 66053, 69403, 66412, 66414, *ROUTE], "route drift")
    for city in audit.menu.CITIES:
        titan = menu.resolve({menu.SELECTOR: city + "-titan"})
        expected = titan[audit.menu.IDS] + "," + ",".join(map(str, (66053, 66412, *TRIALS)))
        if args.synthetic:
            env = {**titan, audit.menu.IDS: expected}
        else:
            env = menu.resolve({menu.SELECTOR: city + "-highlands"})
            need(env[audit.menu.IDS] == expected, (city, "selection"))
        with audit.options(env):
            plans = build_front(city, False, titan=True)
            sources(plans)
            reject(env)
            counts = [audit.check_path(plans, job, prior + [66347, *after, *segment], table)
                      for job, _, prior in audit.routes(city + "-coast", chain)]
            need(len(counts) == 6 * len(audit.JOBS[city]), "missing job path")
            print(city, "synthetic" if args.synthetic else "highlands", len(counts), *map(sum, zip(*counts)),
                  "PASS 10 sources, 5 switch guards")


if __name__ == "__main__":
    main()
