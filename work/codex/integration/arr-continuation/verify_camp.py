"""Offline city camp interactions with synthetic rule responses only."""
import argparse
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, menu, need
from verify_aftermath_scenes import bridge, entry, talk, obj, ret, require, answer, ops, qbp


def guards(env):
    for key, value, excluded in (
        ("QB86", "0", (66503,)), ("QB_BIND", "strict", (66503,)), ("DUTY", "0", (66503,)),
        ("QB_PROMPT", "0", (66503,)), ("QUEST_BATTLE", "prompt", (66503,)),
        ("QUEST_EOBJ", "0", (66503, 69406)), ("QUEST_REPORT_TRADE", "0", (66503, 69406)),
        ("QUEST_VARS_SEED", "off", (66503, 69406)), ("QUEST_EVENT_ENEMIES", "0", (69406,)),
    ):
        with audit.options({**env, "OF_" + key: value}):
            plans = bridge(138, level=43).evflow.plans.quests
            need(not set(excluded).intersection(plans), ("guard", key))


def battle():
    for seq, site in ((2, 4300218), (3, 4300228), (4, 4300218)):
        b = bridge(138, active=[(66503, seq)], level=42)
        talk(b, obj(site), 66503)
        require(b, [], [], True)
    b = bridge(138, active=[(66503, 3)], level=42)
    scenes, actions = [], []
    # Denied check and close, voluntary cancel, denied entry, finally retry.
    for ok, select, refuse in ((False, 0, False), (True, 0, False), (True, 1, True), (True, 1, False)):
        talk(b, obj(4300218), 66503)
        scenes.append(9)
        require(b, scenes, actions)
        qbp.on_client_trigger(b, struct.pack("<H2x5IQ", qbp.CMD, 0, 10, 86, 1, 0, 0))
        actions.append("battle-check")
        require(b, scenes, actions)
        answer(b, accepted=ok, reason=None if ok else "refused")
        ret(b, 66503, 9, [select, 0, 0])
        if select:
            actions.append("battle-enter")
            if refuse:
                answer(b, accepted=False, reason="refused")
        require(b, scenes, actions, closed=not select or refuse)
        need(b.evmirror.active[66503]["seq"] == 3, "premature progression")
    for msg in ops(b):
        need(tuple(msg[k] for k in ("questId", "seq", "questBattleId", "eobj", "instance"))
             == (66503, 3, 86, 2002189, 4300218), msg)


def guardian():
    b = bridge(148, active=[(69406, 2)], level=43)
    for count, choice in enumerate((0, 1, 2003020, 2003019, 2003019), 1):
        talk(b, obj(4300667), 69406)
        ret(b, 69406, 3, [choice, 0, 0])
        if count == 4:
            answer(b, accepted=False, reason="item-missing")
        require(b, [3] * count, ["interact"] * max(0, count - 3), closed=count < 5)
        need(b.evmirror.active[69406]["seq"] == 2, "guardian progression")
    for msg in ops(b):
        need((msg["instance"], msg["eventItem"]) == (4300667, 2003019), msg)


def interactions():
    for quest, prior, zone, site in ((66503, 66499, 138, 4268612), (69406, 66503, 138, 4266607),
                                      (66511, 69406, 133, 4265786)):
        b = bridge(zone, completed=[prior], level=42 if quest == 66503 else 43)
        talk(b, obj(site), quest)
        ret(b, quest, 0, [1, 0, 0])
        require(b, [0], ["accept"])
        answer(b, entry=entry(quest, 255 if quest == 66511 else 1))
        ret(b, quest, 1, [0, 0])
        require(b, [0, 1], ["accept"], True)
    for quest, seq, site, scene in ((66503, 1, 4266612, 2), (66503, 2, 4373298, 3),
                                     (66503, 4, 4373298, 15), (66503, 5, 4268612, 16),
                                     (69406, 1, 4265786, 2)):
        b = bridge(138 if quest == 66503 else 133, active=[(quest, seq)], level=43)
        talk(b, obj(site), quest)
        ret(b, quest, scene, [0, 0])
        require(b, [scene], ["talk"])
    for quest, zone, site, head, item in ((66503, 138, 4266607, 17, 0), (69406, 133, 4265786, 7, 0),
                                         (66511, 132, 4265780, 2, 3868)):
        b = bridge(zone, active=[(quest, 255)], level=43)
        talk(b, obj(site), quest)
        ret(b, quest, head, [0, 0, 0])
        require(b, [head], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 0, 0])
        answer(b, accepted=False, reason="item-missing")
        require(b, [head, head], ["hand-over"], True)
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 0, 0])
        answer(b, entry=entry(quest, 255))
        ret(b, quest, head + 1, [1, item, 0, 0])
        require(b, [head, head, head, head + 1], ["hand-over", "hand-over", "complete"])
        need(ops(b)[-1]["choice"] == item, ("reward", quest))


def run(env):
    guards(env)
    with audit.options(env):
        interactions()
        battle()
        guardian()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    for city in audit.menu.CITIES:
        base = menu.resolve({menu.SELECTOR: city + "-return"})
        if args.synthetic:
            env = {**base, audit.menu.IDS: base[audit.menu.IDS] + ",66503,69406", "OF_QB86": "1"}
        else:
            env = menu.resolve({menu.SELECTOR: city + "-campfire"})
        need(env[audit.menu.IDS] == base[audit.menu.IDS] + ",66503,69406" and env["OF_QB86"] == "1",
             (city, "selection"))
        run(env)
        print(city, "synthetic" if args.synthetic else "selector", "PASS camp: 3 offers, 5 talks, 3 trades, QB86 retries, guardian item, 9 guards")
