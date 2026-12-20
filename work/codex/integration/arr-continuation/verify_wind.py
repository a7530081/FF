"""Wind route front verification. Simulated replies, no client, service or player save."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_banquet import audit, menu, need
from verify_aftermath_scenes import answer, bridge, entry, evf, obj, ops, require, ret, talk

GARUDA = 66055
CID = 4265780


def settings(city, synthetic):
    base = menu.resolve({menu.SELECTOR: city + "-return"})
    ids = audit.menu.IDS
    if synthetic:
        return {**base, ids: base[ids] + ",66503,69406,66055",
                "OF_QB86": "1", "OF_DUTY_GARUDA_TRIAL": "1", "OF_SPARK_REPORT": "1"}
    actual = menu.resolve({menu.SELECTOR: city + "-wind"})
    need(actual[ids] == base[ids] + ",66503,69406,66055", (city, "missing Garuda"))
    need(all(actual.get(k) == "1" for k in ("OF_DUTY_GARUDA_TRIAL", "OF_SPARK_REPORT")), (city, "gates"))
    return actual


def flights(b):
    return [m["name"] for m in b.link.msgs if m.get("type") == "command" and m["name"].startswith("trial move ")]


def departure():
    b = bridge(132, completed=[66511], level=44)
    talk(b, obj(CID), GARUDA)
    ret(b, GARUDA, 0, [0, 17, 19])
    require(b, [0], [], True)
    need(not flights(b), "declined departure")
    for accepted, seq, status in ((False, 1, 0), (True, 2, 0), (True, 1, 53), (True, 1, 0)):
        b = bridge(132, completed=[66511], level=44)
        talk(b, obj(CID), GARUDA)
        ret(b, GARUDA, 0, [1, 0, 0])
        require(b, [0], ["accept"])
        answer(b, accepted=accepted, entry=entry(GARUDA, seq) if accepted else None)
        valid = accepted and seq == 1
        require(b, [0, 1] if valid else [0], ["accept"])
        need(not flights(b), "premature departure")
        if valid:
            need(b.evflow.using_cutscene_hold(), "missing hold")
            ret(b, GARUDA, 1, [11, 13], status=status)
            ret(b, GARUDA, 1, [11, 13])
            answer(b, entry=entry(GARUDA, 1))
        need(not b.evflow.open and not b.evflow.using_cutscene_hold(), "departure hold")
        need(flights(b) == (["trial move 66055"] if valid and not status else []), "flight once")
        if status:
            for choice in (0, 1):
                talk(b, obj(CID), GARUDA)
                ret(b, GARUDA, 4, [choice, 23, 25])
                need(flights(b) == ["trial move 66055"] * choice, "retry")
            require(b, [0, 1, 4, 4], ["accept"], True)


def duty():
    for seq, zone, site, scene, action in (
            (1, 331, 4332319, 3, ["talk"]), (2, 331, 4332319, 6, []), (255, 130, 4277023, 8, ["complete"])):
        b = bridge(zone, active=[(GARUDA, seq)], level=44)
        talk(b, obj(site), GARUDA)
        ret(b, GARUDA, scene, [1, 0, 0] if seq == 255 else [0, 0])
        require(b, [scene], action)
        if seq == 2:
            need(b.evmirror.active[GARUDA]["seq"] == 2, "scene alone cannot grant duty credit")
    for zone, seq in ((331, 3), (130, 2), (130, 255)):
        b = bridge(zone, active=[(GARUDA, seq)], level=44, keep_entry=True)
        require(b, [], [])
    for status in (0x32, 0):
        b = bridge(130, active=[(GARUDA, 3)], level=44, keep_entry=True)
        require(b, [7], [])
        need(b.evflow.garuda_arrival() is None, "duplicate arrival")
        ret(b, GARUDA, 7, [0, 0], status=status)
        require(b, [7], [] if status else ["room-arrival"])
        if not status:
            need(ops(b)[0]["questId"] == GARUDA, "wrong arrival")
            answer(b, entry=entry(GARUDA, 255))
        need(not b.evflow.open and b.evmirror.active[GARUDA]["seq"] == (3 if status else 255), "landing")


def reports():
    for quest, prior, zone, site in ((66056, 66055, 130, 4277023), (66514, 66056, 212, 4309241),
                                     (66516, 66514, 155, 4260908)):
        b = bridge(zone, completed=[prior], level=44)
        talk(b, obj(site), quest)
        ret(b, quest, 0, [1, 0, 0])
        require(b, [0], ["accept"])
        answer(b, entry=entry(quest, 1 if quest == 66516 else 255))
        ret(b, quest, 1, [0, 0])
        require(b, [0, 1], ["accept"], True)
    b = bridge(155, active=[(66516, 1)], level=44)
    for ok in (0, 1):
        talk(b, obj(4273882), 66516)
        ret(b, 66516, 2, [1, 2000842, 1, 0, 0] if ok else [0, 0])
        require(b, [2] * (ok + 1), ["hand-over"] if ok else [])
    answer(b, entry=entry(66516, 255))
    ret(b, 66516, 3, [0, 0])
    require(b, [2, 2, 3], ["hand-over"], True)
    for quest, zone, site, head, item, tail in (
            (66056, 212, 4326395, 3, 27644, 4), (66514, 155, 4260908, 2, 3649, 3),
            (66516, 155, 4273884, 4, 3431, None)):
        b = bridge(zone, active=[(quest, 255)], level=44)
        talk(b, obj(site), quest)
        ret(b, quest, head, [0, 0, 0])
        require(b, [head], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, item, 0, 0])
        require(b, [head, head], ["complete"])
        need(ops(b)[0]["choice"] == item, (quest, "reward"))
        answer(b, cleared=True, completeFlag=True)
        if tail:
            ret(b, quest, tail, [0, 0])
        require(b, [head, head] + ([tail] if tail else []), ["complete"], True)
        if quest == 66056:
            need([m["name"] for m in b.link.msgs if m.get("type") == "command"] == ["scene on", "scene off"]
                 and not any(m.get("type") == "travel-op" for m in b.link.msgs), "extra warp")


def guards(env):
    for key in ("DUTY", "DUTY_GARUDA_TRIAL", "DUTY_COMBAT", "SCENES_NEW", "SPARK_REPORT"):
        spark = key == "SPARK_REPORT"
        with audit.options({**env, "OF_" + key: "0"}):
            b = bridge(130 if spark else 132, completed=[GARUDA if spark else 66511], level=44)
            need(not evf._available(b.evflow.plans, b.evmirror, 66056 if spark else GARUDA), key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true", help="preview with local overlay on return")
    args = parser.parse_args()
    for city in audit.menu.CITIES:
        env = settings(city, args.synthetic)
        with audit.options(env):
            departure()
            duty()
            reports()
        print(city, "PASS", "synthetic" if args.synthetic else "wind", "CFC58 departure, retry, arrival, follow-ups")
    guards(env)
    print("PASS 5 conflicting settings")
