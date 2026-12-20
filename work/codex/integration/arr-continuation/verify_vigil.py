"""Offline front interactions with simulated rule replies. No listeners or player saves."""
import argparse
from pathlib import Path
import struct
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, menu, need
from verify_aftermath_scenes import answer, bf, bridge, entry, obj, ops, plays, qbp, ret, talk

TRIALS = (66448, 66463, 66475, 66476, 66477, 66488)
GATES = ("OF_QB60", "OF_QB61", "OF_DUTY_VIGIL_TRIAL")
BATTLES = ((60, 66448, 38, 3, 4261528, 1006416, 4),
           (61, 66477, 40, 1, 4262315, 1006469, 2))


def settings(city, synthetic):
    base = menu.resolve({menu.SELECTOR: city + "-highlands"})
    expected = base[audit.menu.IDS] + "," + ",".join(map(str, TRIALS))
    if synthetic:
        return {**base, audit.menu.IDS: expected, **dict.fromkeys(GATES, "1")}
    request = {menu.SELECTOR: city + "-vigil"}
    actual = menu.resolve(request)
    need(actual[audit.menu.IDS] == expected, (city, "selection"))
    need(all(actual.get(k) == "1" for k in GATES), (city, "gates"))
    return actual


def guards(env):
    for key, value, excluded in (
        ("QB60", "0", [66448]), ("QB61", "0", [66477]),
        ("QB_BIND", "strict", [66448, 66477]), ("DUTY", "0", [66448, 66477, 66488]),
        ("QB_PROMPT", "0", [66448, 66477]), ("QUEST_BATTLE", "prompt", [66448, 66477]),
        ("DUTY_COMBAT", "0", [66488]), ("DUTY_VIGIL_TRIAL", "0", [66488]),
        ("QUEST_VARS_COMPLETE", "first", [66463]), ("QUEST_EMOTE", "0", [66476]),
        ("QUEST_RANGE", "0", [66475])):
        with audit.options({**env, "OF_" + key: value}):
            front = bridge(155, level=41)
            need(not set(excluded).intersection(front.evflow.plans.quests), ("unexpected trial", key))


def prompts():
    for qb, quest, level, seq, site, npc, scene in BATTLES:
        need(qbp.quest_served(quest), ("not served", qb))
        for selection in (0, 1):
            b = bridge(155, active=[(quest, seq)], level=level)
            talk(b, obj(site), quest)
            need(plays(b) == [scene] and not ops(b), (qb, "prompt"))
            qbp.on_client_trigger(b, struct.pack("<H2x5IQ", qbp.CMD, 0, 10, qb, 1, 0, 0))
            need([(m["op"], m["seq"], m["npc"]) for m in ops(b)] ==
                 [("battle-check", seq, npc)], (qb, "check", ops(b)))
            answer(b)
            ret(b, quest, scene, [selection])
            need([m["op"] for m in ops(b)] == ["battle-check"] + ["battle-enter"] * selection,
                 (qb, selection, ops(b)))
    for quest, site, scene in ((66448, 4261335, 19), (66477, 4261630, 10)):
        b = bridge(155, active=[(quest, 255)], level=41)
        talk(b, obj(site), quest)
        ret(b, quest, scene, [1, 0, 0])
        need(plays(b) == [scene] and [m["op"] for m in ops(b)] == ["complete"], (quest, "report"))


def rosary():
    b = bridge(155, active=[(66448, 3)], level=38)
    state = b.duty_director = bf.qbf.state_for(b, dict(_qb=60, territory=301, _duty=343))
    pickup = dict(phase="pickup", questBattleId=60, battle="trial-60", layout=4285063,
                  eobj=2002279, position=[458.884, 304.806, -279.591])
    b.r_quest_battle_state(dict(pickup, layout=4285064))
    need(not getattr(state, "rosary", None), "wrong placement")
    for _ in range(2):
        b.r_quest_battle_state(pickup)
    need(sum(msg[0] == "ObjectSpawn" for msg in b.c.sent) == 1, "duplicate rosary")
    need(b._duty_event(766, struct.pack("<QII", state.rosary[0], state.handler, 0)), "pickup")
    need(b.link.msgs[-1] == dict(type="quest-battle-op", ctx=0, op="rosary", battle="trial-60",
                                 eobj=2002279, layout=4285063), "wrong pickup request")
    b.r_quest_battle_state(dict(phase="won", questBattleId=60))
    need(state.rosary is None and state.completed, "stale pickup")


def vigil():
    for seq, site, scene in ((1, 4261568, 2), (2, 4265658, 3), (3, 4265658, 6), (255, 4265777, 8)):
        b = bridge(132 if seq == 255 else 155, active=[(66488, seq)], level=41)
        talk(b, obj(site), 66488)
        need(plays(b) == [scene], ("Vigil scene", seq))
        ret(b, 66488, scene, [1, 0, 0] if seq == 255 else [0, 0])
        expected = [] if seq == 3 else ["complete" if seq == 255 else "talk"]
        need([m["op"] for m in ops(b)] == expected, ("Vigil action", seq))
    for zone, seq in ((155, 4), (132, 3), (132, 255)):
        b = bridge(zone, active=[(66488, seq)], level=41, keep_entry=True)
        need(not plays(b) and not ops(b), ("Vigil premature", zone, seq))
    for status in (0x32, 0):
        b = bridge(132, active=[(66488, 4)], level=41, keep_entry=True)
        need(plays(b) == [7] and not ops(b) and b.evflow.vigil_arrival() is None, "arrival")
        ret(b, 66488, 7, [0, 0], status=status)
        need([(m["op"], m["questId"]) for m in ops(b)] == ([] if status else [("room-arrival", 66488)]),
             ("Vigil arrival", status))
        if not status:
            answer(b, entry=entry(66488, 255))
        need(not b.evflow.open and b.evmirror.active[66488]["seq"] == (4 if status else 255), "close")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true", help="local preview using the highlands profile")
    args = parser.parse_args()
    with patch.object(qbp, "TIMERS", False):
        for city in audit.menu.CITIES:
            env = settings(city, args.synthetic)
            with audit.options(env):
                front = bridge(155, level=41)
                need(set(TRIALS) <= set(front.evflow.plans.quests), (city, "missing trials"))
                prompts()
                rosary()
                vigil()
            print("PASS", city, "synthetic" if args.synthetic else "vigil", "QB60/61 and CFC11 front")
        guards(env)
        print("PASS 11 conflicting settings")


if __name__ == "__main__":
    main()
