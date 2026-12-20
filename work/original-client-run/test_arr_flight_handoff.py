"""Offline desk regression. Scene 0 / [1] remains a hypothesis. No fares or player state."""
import argparse
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "codex/integration/arr-continuation"))
import content_profiles as profiles
from verify_aftermath_scenes import bridge, obj, plays, ret, talk

PASSES = {"uldah": 66064, "gridania": 66043, "limsa": 66082}
DESKS = {130: (4077455, 131101), 132: (1141020, 131103), 128: (4081477, 131105)}
SWITCHES = dict(OF_CITY_FLIGHT="1", OF_CITY_FLIGHT_CONFIRM="1")


def check_data():
    file = HERE.parents[1] / "data/original-client/travel/warps.json"
    rows = json.loads(file.read_bytes())["warps"]
    for zone, (site, first) in DESKS.items():
        routes = [r for r in rows if r["warpRow"] in (first, first+1)]
        assert len(routes) == 2 and {r["destTerritory"] for r in routes} == set(DESKS) - {zone}
        for r in routes:
            assert any(h["territory"] == zone and any(p["instanceId"] == site for p in h["placements"])
                       for h in r["holders"])


def attempt(b, site, row, question=True, reply=(1,), scene=0, status=0, commit=None, flip=False):
    b.c.sent.clear()
    b.link.msgs.clear()
    talk(b, obj(site), row)
    assert plays(b) == ([0] if question else []) and not b.link.msgs, (site, row, b.logs[-3:])
    with patch.dict(os.environ, {"OF_CITY_FLIGHT_CONFIRM": "0"} if flip else {}):
        ret(b, row, scene, list(reply), status)
        ret(b, row, scene, [1])
    expected = [] if commit is None else [dict(type="city-flight", row=row, instance=site, commit=commit)]
    assert b.link.msgs == expected and not b.evflow.open, (site, row, b.link.msgs, b.logs[-3:])
    if question:
        assert sum(name == "EventFinish" for name, *_ in b.c.sent) == 1


def run(city):
    for zone, (site, first) in DESKS.items():
        denied = bridge(zone, active=[(65781, 255)], completed=[66209], level=16)
        b = bridge(zone, completed=[PASSES[city]], level=16)
        for row in (first, first+1):
            attempt(denied, site, row, question=False)
            attempt(b, site, (131103 if zone == 130 else 131101) + (row - first), question=False)
            for reply in ((), (0,), (1, 0)):
                attempt(b, site, row, reply=reply)
            attempt(b, site, row, status=53)
            attempt(b, site, row, scene=2)
            for disabled in ({"OF_CITY_FLIGHT": "0"}, {"OF_TRAVEL": "0"}, {"OF_NO_TRAVEL": "1"}):
                with patch.dict(os.environ, disabled):
                    attempt(b, site, row, question=False)
            with patch.dict(os.environ, OF_CITY_FLIGHT_CONFIRM="0"):
                attempt(b, site, row, commit=False)
            attempt(b, site, row, flip=True, commit=False)
            attempt(b, site, row, commit=True)


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    check_data()
    for city in PASSES:
        for suffix in ("-tamtara-check", "-copperbell-check"):
            name = city + suffix
            env = profiles.resolve({profiles.SELECTOR: name})
            if args.synthetic:
                env.update(SWITCHES)
            assert SWITCHES.items() <= env.items(), name
            with patch.dict(os.environ, env, clear=True):
                run(city)
            print("PASS", name, "synthetic" if args.synthetic else "profile",
                  "6 desk routes: pass required, cancel, disabled, quote, manual request and replay")


if __name__ == "__main__":
    main()
