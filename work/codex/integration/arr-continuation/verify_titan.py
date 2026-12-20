"""Compare post-banquet front and rules offers. No listener or player save."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, build_front, menu, need, trace


def main():
    parser = argparse.ArgumentParser()
    phases = ("titan", "aftermath", "highlands", "vigil", "return")
    modes = parser.add_mutually_exclusive_group()
    for mode in (*phases, "all"):
        modes.add_argument("--" + mode, action="store_const", const=mode, dest="phase")
    phase = parser.parse_args().phase or "titan"
    chain = audit.read(audit.menu.ROOT / "data/story/msq/chain.json")["quests"]
    table = {row["id"]: row for row in chain}
    after, _ = trace(chain)
    audit.build_rules()
    for name in (phases if phase == "all" else [phase]):
        check_phase(name, chain, table, after)


def check_phase(phase, chain, table, after):
    extra = [66053, 69403, 66412, 66414] if phase != "titan" else []
    if phase in ("highlands", "vigil", "return"):
        extra.extend([66054, 66419, 66420, 66422, 66423, 66425, 66426, 66433, 66446, 66447])
    if phase in ("vigil", "return"):
        extra.extend([66448, 69404, 66460, 66463, 69405, 66474, 66475, 66476, 66477, 66488])
    if phase == "return":
        extra.extend([66489, 66491, 66492, 66495, 66496, 66497, 66498, 66499])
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
            paths = [(job, code, prior + [66347, *after, 66393, *extra])
                     for job, code, prior in audit.routes(city + "-coast", chain)]
            with audit.options(env):
                plans = build_front(city, systems, titan=True)
                if extra:
                    for qid in extra:
                        scene = "trial/scenes" if qid in (66412, 66054, 66422, 66425, 66426, 66447, 66448, 66475, 66476, 66477, 66488, 66492) else "scenes"
                        need(plans.scene_docs.get(qid) == audit.read(audit.SOURCE / scene / f"{qid}.json"),
                             (qid, "wrong scene"))
                else:
                    need(plans.get(66053) is None and plans.get(66412) is None, "aftermath leaked")
                counts = [audit.check_path(plans, job, seq, table) for job, _, seq in paths]
            yes, no = map(sum, zip(*counts))
            print(profile, "systems", systems, audit.check_rules(env, paths, yes, no), flush=True)


if __name__ == "__main__":
    main()
