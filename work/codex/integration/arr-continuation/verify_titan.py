"""Compare post-banquet front and rules offers. No listener or player save."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, build_front, menu, need, trace


# Independent of preset expansion. Each row adds the listed quests, trial files and flags.
STAGES = {
    "titan": ([], [66393], ["DUTY_TITAN_TRIAL"]),
    "aftermath": ([66053, 69403, 66412, 66414], [66053, 66412], []),
    "highlands": ([66054, 66419, 66420, 66422, 66423, 66425, 66426, 66433, 66446, 66447],
                  [66054, 66422, 66425, 66426, 66446, 66447], []),
    "vigil": ([66448, 69404, 66460, 66463, 69405, 66474, 66475, 66476, 66477, 66488],
              [66448, 66463, 66475, 66476, 66477, 66488], ["QB60", "QB61", "DUTY_VIGIL_TRIAL"]),
    "return": ([66489, 66491, 66492, 66495, 66496, 66497, 66498, 66499], [66492], []),
    "campfire": ([66503, 69406, 66511], [66503, 69406], ["QB86"]),
    "wind": ([66055, 66056, 66514, 66516], [66055], ["DUTY_GARUDA_TRIAL", "SPARK_REPORT"]),
    "breakout": ([66517, 66518, 66519, 66520, 66522, 66537, 66538, 69407],
                 [66517, 66518, 66519, 66522, 66537, 66538, 69407], ["QB62"]),
    "council": ([66540, 66541, 66057, 66058], [66540, 66541, 66057, 66058],
                ["QB63", "QB64", "QB65", "WORKSHOP_TRIAL"]),
}
TRIAL_SCENES = {66412, 66054, 66422, 66425, 66426, 66447, 66448, 66475, 66476, 66477, 66488,
                66492, 66503, 69406, 66055, 66519, 66540, 66541, 66057, 66058}
BATTLES = {66503: (3, 86), 66519: (2, 62), 66540: (2, 63), 66541: (10, 64), 66057: (5, 65)}


def main():
    parser = argparse.ArgumentParser()
    phases = tuple(STAGES)
    modes = parser.add_mutually_exclusive_group()
    for mode in (*phases, "all"):
        modes.add_argument("--" + mode, action="store_const", const=mode, dest="phase")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    phase = args.phase or "titan"
    chain = audit.read(audit.menu.ROOT / "data/story/msq/chain.json")["quests"]
    table = {row["id"]: row for row in chain}
    after, _ = trace(chain)
    audit.build_rules()
    names = phases if phase == "all" else [phase]
    if args.workers == 1 or len(names) == 1:
        for name in names:
            check_phase(name, chain, table, after)
    else:
        # Each front resolver changes process-wide environment and imported modules.
        # Build once above and isolate the scenarios in separate workers.
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            pending = [pool.submit(check_phase, name, chain, table, after) for name in names]
            for result in pending:
                result.result()


def check_phase(phase, chain, table, after):
    selected = tuple(STAGES)[:tuple(STAGES).index(phase) + 1]
    extra = [qid for stage in selected for qid in STAGES[stage][0]]
    trials = [qid for stage in selected for qid in STAGES[stage][1]]
    if extra:
        i = next(i for i, q in enumerate(chain) if q["id"] == 66393)
        need([q["id"] for q in chain[i + 1:i + 1 + len(extra)]] == extra, "changed aftermath route")
    for systems in (False, True):
        for city in audit.menu.CITIES:
            profile = city + "-" + phase
            request = {menu.SELECTOR: profile}
            if systems:
                request[menu.local_services.SELECTOR] = "systems"
            env = {**request, **menu.resolve(request), **menu.local_services.resolve(request)}
            for key in ("DUTY", "DUTY_COMBAT", "DUTY_TITAN_TRIAL", "QUEST_EOBJ", "SCENES_NEW"):
                need(env.get("OF_" + key) == "1", (profile, key))
            base = menu.resolve({menu.SELECTOR: city + "-banquet"})[audit.menu.IDS]
            need(env[audit.menu.IDS] == base + "," + ",".join(map(str, trials)), (profile, "trial IDs"))
            for stage, (_, _, gates) in STAGES.items():
                for key in gates:
                    need((env.get("OF_" + key) == "1") == (stage in selected), (profile, key))
            paths = [(job, code, prior + [66347, *after, 66393, *extra])
                     for job, code, prior in audit.routes(city + "-coast", chain)]
            with audit.options(env):
                plans = build_front(city, systems, titan=True)
                if extra:
                    for qid in extra:
                        scene = "trial/scenes" if qid in TRIAL_SCENES else "scenes"
                        if qid in BATTLES or qid == 66055:
                            field = "questBattleId" if qid in BATTLES else "dutyClearCfcId"
                            actual = [(s["seq"], s[field]) for s in plans.get(qid)["steps"] if s.get(field)]
                            need(actual == [BATTLES.get(qid, (2, 58))], (qid, field, actual))
                        need(plans.scene_docs.get(qid) == audit.read(audit.SOURCE / scene / f"{qid}.json"),
                             (qid, "wrong scene"))
                else:
                    need(plans.get(66053) is None and plans.get(66412) is None, "aftermath leaked")
                counts = [audit.check_path(plans, job, seq, table) for job, _, seq in paths]
            yes, no = map(sum, zip(*counts))
            print(profile, "systems", systems, audit.check_rules(env, paths, yes, no), flush=True)


if __name__ == "__main__":
    main()
