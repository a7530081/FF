"""Compare the existing CFC 57 opt-in route on both sides. No listener or player save."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, build_front, menu, need, trace


def main():
    chain = audit.read(audit.menu.ROOT / "data/story/msq/chain.json")["quests"]
    table = {row["id"]: row for row in chain}
    after, _ = trace(chain)
    audit.build_rules()
    for systems in (False, True):
        for city in audit.menu.CITIES:
            profile = city + "-titan"
            request = {menu.SELECTOR: profile}
            if systems:
                request[menu.local_services.SELECTOR] = "systems"
            env = {**request, **menu.resolve(request), **menu.local_services.resolve(request)}
            for key in ("DUTY", "DUTY_COMBAT", "DUTY_TITAN_TRIAL", "QUEST_EOBJ", "SCENES_NEW"):
                need(env.get("OF_" + key) == "1", (profile, key))
            paths = [(job, code, prior + [66347, *after, 66393])
                     for job, code, prior in audit.routes(city + "-coast", chain)]
            with audit.options(env):
                plans = build_front(city, systems, titan=True)
                counts = [audit.check_path(plans, job, seq, table) for job, _, seq in paths]
            yes, no = map(sum, zip(*counts))
            print(profile, "systems", systems, audit.check_rules(env, paths, yes, no), flush=True)


if __name__ == "__main__":
    main()
