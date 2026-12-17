"""Check completed synthetic duty replays. Use python -B tools/suite/check_duty_route.py matrix.log.

Run the optional suite with tools/suite/run.py fast --parallel-offline --only ArrDutyContinuous.
The check reads one log, never character saves. Ticks are simulation time, not host runtime.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

import check_arr_continuous


# In story order. 1039 and 1040 deliberately use the pre-rework comparison switch.
# Each tuple is territory, instance content, placement, base, name, HP, required resolutions.
DUTIES = (
    (1045, 56, 4126276, 207, 1185, 12800, ()),
    (1039, 1, 3446839, 259, 444, 10948, (701,)),
    (1040, 6, 3632938, 255, 422, 13204, ()),
    (1041, 8, 3977791, 428, 1279, 31845, ()),
    (1046, 20002, 4039257, 246, 1801, 26070, ()),
    (1042, 11, 4001014, 1455, 1680, 47684, (1022, 1023, 1025, 1026)),
    (1047, 20003, 4246177, 239, 1644, 47300, (667, 662, 660)),
)
SHAPES = {701: "line", 1022: "cone", 1023: "circle", 1025: "circle", 1026: "line",
          659: "cone", 667: "circle", 662: "circle", 660: "cone"}

HP = re.compile(
    r"DUTY-HP job=(MRD|ACN) zone=(\d+) site=(\d+) max=(\d+) remaining=0 ticks=([1-9]\d*) "
    r"wipes=0 player=(\d+) holds=\d+ dodgeTicks=\d+ downs=(\d+) raises=(\d+) casts=(\d+) "
    r"actions=((?:\d+(?:,\d+)*)?)"
)
CAST = re.compile(r"DUTY-CAST zone=(\d+) tick=(\d+) action=(\d+) shape=(\w+) blocks=(\d+)(?: .*)?")
KILL = re.compile(r"IC(\d+) isolated party defeat (\d+)/(\d+)/(\d+) tick=(\d+)")


def battles(text):
    # Only the buffered stdout is route-ordered. WAVE-WALK arrives on stderr and
    # may belong to a different worker, so validate it separately.
    records = defaultdict(list)
    route, landed, pending = [], [], None
    walks = 0
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("WAVE-WALK "):
            if [p for p in line.split() if p.startswith("relocated=")] != ["relocated=0"]:
                raise ValueError(f"line {n}: missing or nonzero wave relocation check")
            walks += 1
        elif line.startswith("DUTY-CAST "):
            cast = CAST.fullmatch(line)
            if not cast or pending is not None or len(route) >= len(DUTIES):
                raise ValueError(f"line {n}: unexpected cast record")
            zone, tick, action, shape, blocks = cast.groups()
            zone, tick, action, blocks = map(int, (zone, tick, action, blocks))
            duty = DUTIES[len(route)]
            if (zone != duty[0] or shape != SHAPES.get(action)
                    or (action not in duty[-1] and not (zone == 1047 and action == 659))
                    or blocks != (4 if action == 667 else 0) or (landed and tick <= landed[-1][0])):
                raise ValueError(f"line {n}: inconsistent cast in {zone} for action {action}")
            landed.append((tick, action))
        elif line.startswith("DUTY-HP "):
            report = HP.fullmatch(line)
            if not report or pending is not None or len(route) >= len(DUTIES):
                raise ValueError(f"line {n}: bad or extra HP result, defeat missing, wipe or boss alive")
            job, zone, site, hp, ticks, player, downs, raises, casts, ids = report.groups()
            zone, site, hp, ticks, player, downs, raises, casts = map(
                int, (zone, site, hp, ticks, player, downs, raises, casts))
            t, _, placement, _, _, expected, required = DUTIES[len(route)]
            if (zone, site, hp) != (t, placement, expected):
                raise ValueError(f"line {n}: expected {t}/{placement} with {expected} HP")
            if downs < raises or (not player and downs == raises):
                raise ValueError(f"line {n}: invalid player life counters in {zone}")
            actions = list(map(int, ids.split(","))) if ids else []
            resolved = [a for _, a in landed]
            # Basic attacks are in the distinct summary only. The interruptible
            # front cone may or may not resolve, depending on the party.
            if ([a for a in actions if a not in (7, 870)] != list(dict.fromkeys(resolved))
                    or len(actions) != len(set(actions)) or not set(required) <= set(resolved)
                    or casts < len(resolved) + len(set(actions) & {7, 870})):
                raise ValueError(f"line {n}: casts do not match resolved actions in {zone}")
            if zone == 1047:
                chain = [a for a in resolved if a in (667, 662, 660)]
                if chain[:4] != [667, 667, 662, 660] or any(a != 660 for a in chain[4:]):
                    raise ValueError(f"line {n}: incomplete or out-of-order shelter and transition")
            pending = (job, zone, ticks, downs, raises)
        elif line.startswith("IC") and " isolated party defeat " in line:
            kill = KILL.fullmatch(line)
            if not kill or pending is None:
                raise ValueError(f"line {n}: missing HP result or invalid defeat")
            content, site, base, name, tick = map(int, kill.groups())
            if ((content, site, base, name) != DUTIES[len(route)][1:5] or tick < pending[2]
                    or (landed and landed[-1][0] > tick)):
                raise ValueError(f"line {n}: wrong defeat identity or clock in {pending[1]}")
            route.append(pending)
            landed, pending = [], None
        elif line.startswith("PASS route-complete "):
            label = line.removeprefix("PASS route-complete ")
            if (len(route) != len(DUTIES) or pending or landed
                    or any(not label.startswith(job + " ") for job, *_ in route)):
                raise ValueError(f"{label}: incomplete or mismatched duty results")
            for job, zone, ticks, downs, raises in route:
                records[zone, job].append((ticks, downs, raises))
            route = []
    if pending or landed or route:
        raise ValueError("trailing duty records")
    if len(records) != 2 * len(DUTIES) or any(len(rows) != 6 for rows in records.values()):
        raise ValueError("expected six routes per job and duty")

    summary = []
    for (zone, job), rows in sorted(records.items()):
        ticks, downs, raises = zip(*rows)
        downed = sum(d > 0 for d in downs)
        summary.append(dict(zone=zone, job=job, fights=len(rows), min_ticks=min(ticks), max_ticks=max(ticks),
                            downs=sum(downs), raises=sum(raises), fights_downed=downed,
                            downed_fight_pct=round(100 * downed / len(rows), 2)))
    return dict(battles=sum(s["fights"] for s in summary), wave_walks=walks, per_job=summary)


def verify(text):
    summary = check_arr_continuous.verify(text)
    summary.update(battles(text))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="completed matrix.log or logs/ArrDutyContinuous.log")
    args = parser.parse_args()
    try:
        summary = verify(args.log.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
