"""Offline breakout front regression using synthetic inputs and rules replies."""
from pathlib import Path
import struct
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_aftermath_scenes import bf, qbp, bridge, entry, require, ops, talk, obj, ret, answer
from verify_banquet import audit, menu, need


def scenes():
    for seq, (site, head) in enumerate(((4301694, 2), (4301697, 10), (4301701, 16),
                                         (4301704, 22), (4301713, 28)), 1):
        b = bridge(155, active=[(66517, seq)], level=44)
        talk(b, obj(site), 66517)
        ret(b, 66517, head, [0, 0], status=0x32)
        require(b, [head], [], True)
        talk(b, obj(site), 66517)
        ret(b, 66517, head, [0, 0])
        require(b, [head, head], ["interact"])
        need(ops(b)[0]["instance"] == site, ("footprint", seq))
    for quest, seq, site, head, op in (
        (66517, 6, 4274654, 62, "talk"),
        (66518, 1, 4273900, 2, "talk"), (66518, 2, 4301773, 4, "interact"),
        (66518, 255, 4273899, 5, "complete"), (66519, 1, 4273905, 2, "talk"),
        (66519, 255, 4273899, 15, "complete"), (66520, 1, 4264514, 2, "talk"),
        (66520, 255, 4264515, 3, "complete"), (66522, 1, 4301936, 3, "interact"),
        (66522, 2, 4301946, 5, "interact"), (66522, 3, 4277015, 6, "talk"),
        (66522, 255, 4277017, 7, "complete"),
    ):
        b = bridge(155 if quest < 66520 else 156, active=[(quest, seq)], level=44)
        talk(b, obj(site), quest)
        ret(b, quest, head, [0, 0], status=0x32)
        require(b, [head], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 0, 0] if seq == 255 else [0, 0])
        require(b, [head, head], [op])
        if op == "interact":
            msg = ops(b)[0]
            need((msg["eobj"], msg["instance"]) == (2002265 if quest == 66518 else 2002200 + seq, site), msg)
    for quest, zone, seq, site in ((66518, 155, 1, 4301773), (66518, 155, 2, 4301774),
                                   (66522, 156, 1, 4301946), (66522, 155, 2, 4301946)):
        b = bridge(zone, active=[(quest, seq)], level=44)
        talk(b, obj(site), quest)
        require(b, [], [], True)


def prompt():
    for select in (0, 1):
        b = bridge(155, active=[(66519, 2)], level=44)
        talk(b, obj(4274613), 66519)
        require(b, [3], [])
        qbp.on_client_trigger(b, struct.pack("<H2x5IQ", qbp.CMD, 0, 10, 62, 1, 0, 0))
        require(b, [3], ["battle-check"])
        msg = answer(b)
        need((msg["seq"], msg["npc"]) == (2, 1006525), msg)
        ret(b, 66519, 3, [select])
        require(b, [3], ["battle-check"] + ["battle-enter"] * select)


def relay():
    for offset, head in enumerate((6, 2, 8, 4, 10)):
        site = 4300103 + offset
        b = bridge(156, active=[(66537, 1)], level=45)
        for i, choice in enumerate((0, 1, 2000765, 2000766), 1):
            talk(b, obj(site), 66537)
            ret(b, 66537, head, [choice, 0, 0])
            require(b, [head] * i + ([head + 1] if i == 4 else []), [], i != 4)
        ret(b, 66537, head + 1, [0, 0])
        require(b, [head] * 4 + [head + 1], ["interact"])
        msg = ops(b)[0]
        need((msg["eobj"], msg["instance"], msg["eventItem"]) == (2002230 + offset, site, 2000766), msg)


def salute():
    b = bridge(156, active=[(66538, 1)], level=45)
    bf.rgf.on_pos(b, (-502.741, -2.016, -470.709), 1)
    need([m.get("levelRow") for m in ops(b)] == [4324033], "salute range")
    answer(b, entry=entry(66538, 1))
    for count in range(3):
        b = bridge(156, active=[(66538, 1)], level=45)
        b.r_quest_update(dict(type="quest-update", entry=entry(66538, 1, counters={"UI8AL": count})))
        talk(b, obj(4300142), 66538)
        scene = 4 if count == 2 else 3
        ret(b, 66538, scene, [0, 0])
        require(b, [scene], ["interact"] if count == 2 else [])
    b = bridge(156, completed=[66538], level=45, keep_entry=True)
    need(sum(name == "ActorControlSelf" and data == bf.e3.p_acs(41, 23, 1)
             for name, _, data, _ in b.c.sent) == 1, "salute restored once")


def trades():
    for quest, seq, site, head, target in (
        (66537, 255, 4277017, 12, 255), (69407, 2, 4264516, 2, 3),
        (69407, 3, 4880816, 4, 255), (69407, 255, 4264516, 6, 255),
    ):
        b = bridge(156, active=[(quest, seq)], level=45)
        talk(b, obj(site), quest)
        ret(b, quest, head, [0, 0])
        require(b, [head], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 2000766, 1, 0, 0] if quest == 66537 else [1, 0, 0])
        require(b, [head, head], ["hand-over"])
        answer(b, entry=entry(quest, target))
        ret(b, quest, head + 1, [1, 0, 0] if seq == 255 else [0, 0])
        require(b, [head, head, head + 1], ["hand-over"] + (["complete"] if seq == 255 else []))


def run(env):
    with audit.options(env), patch.object(qbp, "TIMERS", False):
        scenes()
        prompt()
        relay()
        salute()
        trades()


if __name__ == "__main__":
    for city in audit.menu.CITIES:
        env = menu.resolve({menu.SELECTOR: city + "-breakout"})
        base = menu.resolve({menu.SELECTOR: city + "-wind"})
        need(env[audit.menu.IDS] == base[audit.menu.IDS] + ",66517,66518,66519,66522,66537,66538,69407",
             (city, "breakout selection"))
        need(env.get("OF_QB62") == "1" and "OF_QB62" not in base, (city, "QB62 boundary"))
        run(env)
        print(city, "PASS breakout: 8 quests, 5 footprints, 12 retries, 4 guards, QB62 prompt, 5 relays, salute and 4 trades")
