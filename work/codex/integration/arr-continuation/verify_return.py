"""Offline three-city return regression with synthetic rule replies, no player files or host."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, menu, need
from verify_aftermath_scenes import bridge, entry, talk, obj, ret, require, answer, ops

CRYSTAL = 66492


def objects():
    for seq, base, site, scene, tool, other in (
        (1, 2002327, 4299848, 2, 2000742, 4335308),
        (2, 2002501, 4335308, 4, 2000837, 4299848),
    ):
        b = bridge(145, active=[(CRYSTAL, seq)], level=41)
        talk(b, obj(other), CRYSTAL)
        require(b, [], [], True)
        scenes = []
        for choice in (0, 1, 2000838, 2000837 if seq == 1 else 2000742):
            talk(b, obj(site), CRYSTAL)
            ret(b, CRYSTAL, scene, [choice, 0, 0])
            scenes.append(scene)
            require(b, scenes, [], True)
        for accepted in (False, True):
            talk(b, obj(site), CRYSTAL)
            ret(b, CRYSTAL, scene, [tool, 0, 0])
            scenes.append(scene)
            msg = answer(b, accepted=accepted, reason=None if accepted else "item-missing",
                         entry=entry(CRYSTAL, seq + 1) if accepted else None)
            need(tuple(msg[k] for k in ("questId", "seq", "eobj", "instance", "eventItem"))
                 == (CRYSTAL, seq, base, site, tool), msg)
            require(b, scenes, ["interact"] * (1 + int(accepted)), True)
            need(b.evmirror.active[CRYSTAL]["seq"] == seq + int(accepted), ("item", seq, accepted))


def trade():
    for quest, seq, zone, site, head, item in (
        (66491, 255, 145, 4260892, 2, 3149),
        (66492, 3, 145, 4260892, 6, 0),
        (66492, 255, 145, 4260889, 8, 3628),
        (66495, 255, 138, 4266607, 2, 3411),
        (66497, 3, 138, 4268449, 5, 0),
        (66497, 255, 138, 4266607, 8, 0),
        (66498, 255, 138, 4268612, 6, 0),
    ):
        b = bridge(zone, active=[(quest, seq)], level=42 if quest >= 66496 else 41)
        b.r_quest_update(dict(type="quest-update", entry=entry(quest, seq, counters={"UI8BH": 1})))
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 0, 0])
        answer(b, accepted=False, reason="item-missing")
        require(b, [head], ["hand-over"], True)
        need(b.evmirror.active[quest]["seq"] == seq, ("denied", quest, seq))
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 0, 0])
        answer(b, entry=entry(quest, 255, counters={"UI8BH": 1}))
        ret(b, quest, head + 1, [1, item, 0, 0] if seq == 255 else [0, 0])
        require(b, [head, head, head + 1], ["hand-over"] * 2 + (["complete"] if seq == 255 else []))
        if seq == 255:
            need(ops(b)[-1].get("choice") == item, (quest, "reward"))
        else:
            need(b.evmirror.active[quest]["seq"] == 255, "trade did not advance")


def islands():
    for quest, seq, site, scene in (
        (66496, 1, 4268434, 2), (66496, 1, 4268432, 3), (66496, 1, 4268436, 4),
        (66496, 255, 4266607, 5), (66497, 1, 4268470, 2), (66497, 2, 4266607, 3),
        (66498, 1, 4329171, 2), (66498, 2, 4300024, 3), (66499, 1, 4268615, 2),
        (66499, 1, 4329167, 3), (66499, 1, 4268614, 4), (66499, 255, 4268612, 5),
    ):
        b = bridge(138, active=[(quest, seq)], level=42)
        params = [1, 0, 0, 0] if seq == 255 else [0, 0]
        talk(b, obj(site), quest)
        ret(b, quest, scene, params, status=0x32)
        require(b, [scene], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, scene, params)
        require(b, [scene, scene], ["complete" if seq == 255 else "talk"])
        need(ops(b)[0]["questId"] == quest, ("wrong quest", quest, scene))


def run(env):
    for key, value in (("EOBJ", "0"), ("VARS_COMPLETE", "first"), ("REPORT_TRADE", "0"),
                       ("VARS", "0"), ("VARS_SEED", "off"), ("ALLOW_HANDOVER", "0")):
        with audit.options({**env, "OF_QUEST_" + key: value}):
            need(CRYSTAL not in bridge(145, level=41).evflow.plans.quests, key)
    with audit.options(env):
        for quest, prior, zone, site in ((66489, 66488, 132, 4265780), (66491, 66489, 145, 4260889),
                                         (66492, 66491, 145, 4260892), (66495, 66492, 145, 4260889),
                                         (66496, 66495, 138, 4266607), (66497, 66496, 138, 4266607),
                                         (66498, 66497, 138, 4266607), (66499, 66498, 138, 4268612)):
            b = bridge(zone, completed=[prior], level=42 if quest >= 66496 else 41)
            talk(b, obj(site), quest)
            ret(b, quest, 0, [1, 0, 0])
            require(b, [0], ["accept"])
            answer(b, entry=entry(quest, 255 if quest in (66489, 66491, 66495) else 1))
            ret(b, quest, 1, [0, 0])
            require(b, [0, 1], ["accept"], True)
        b = bridge(145, active=[(66489, 255)], level=41)
        talk(b, obj(4260889), 66489)
        ret(b, 66489, 3, [1, 2812, 0, 0])
        require(b, [3], ["complete"])
        need(ops(b)[-1].get("choice") == 2812, "66489 choice")
        objects()
        trade()
        islands()


if __name__ == "__main__":
    for city in audit.menu.CITIES:
        base = menu.resolve({menu.SELECTOR: city + "-vigil"})
        env = menu.resolve({menu.SELECTOR: city + "-return"})
        need(env[audit.menu.IDS] == base[audit.menu.IDS] + ",66492", (city, "selection"))
        run(env)
        print(city, "PASS return: 8 offers, 2 crystal sites, 7 trades, 12 island scenes, 6 guards, refusals and retries")
