"""E27 wire-mounts-minions: front entry point for the mounts system pack (lane work/e27/lanes/wire-mounts-minions). Default OFF.

Inert unless OF_E27_MOUNTS_MINIONS=1 (read at every call) AND the integrator added the two one-line hooks of the lane HOOKS.md to
bridge_front.py (import + r_travel_result). Pure functions only: no sockets, no files. Packets come from travel_packets / travel_flow /
flight_front builders (nothing duplicated). Rules side: src/Reimagined.OriginalFront/E27/E27MountsMinionsHost.cs (same switch).
ENGINEERING CHECK ONLY: nothing here was accepted by a running client.

What it adds: an accepted or refused travel-result for op 'water' whose `released` lists recruited AI members (the E27 host fills it when the
character starts swimming while mounted on the ground) gets the dismount steps for those members. Today travel_flow.result_steps and
flight_front.pillion_result_steps send nothing for op 'water' (MEASURED travel_flow.py result_steps op list; flight_front.py
pillion_result_steps op list), so a passenger / own-mount member would stay visually mounted.
  - a member in the OF_PILLION seat table: flight_front.pillion_alight (REFERENCE-unverified, same as its dismount path); seat removed
  - anyone else: travel_flow.alight_steps = AC 930 sourced from the member (call MEASURED for the rider, args REFERENCE; from an NPC
    member UNMEASURED, travel_flow U-P2)
The rider gets nothing here: whether the client dismounts itself on CT 608 or expects AC 930 / a Conditions packet is OPEN.
Dismount needs no front hook: the host appends own-mount members to `released`, which result_steps already turns into AC 930.
Minions are not touched (CT 102/103 -> AC 270 stays the OF_STORE path in bridge_front; a water release never sends AC 270).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import travel_flow as tfl  # noqa: E402

SWITCH = 'OF_E27_MOUNTS_MINIONS'
TAG = 'mounts-minions'


def enabled(env=None):
    return (os.environ if env is None else env).get(SWITCH) == '1'


def water_result_steps(result, owner_actor, actor_ids, seats=None, pillion=None, env=None):
    """Steps for one travel-result of op 'water'. [] when the switch is off, the op is not water, or nobody was released.
    actor_ids: companion id -> actor id (bridge_front._travel_actor_ids). seats: the OF_PILLION seat dict (updated in place).
    pillion: the flight_front module when OF_PILLION is on, else None."""
    if not enabled(env) or result.get('op') != 'water':
        return []
    steps = []
    seats = seats if seats is not None else {}
    for cid in result.get('released') or []:
        if cid not in actor_ids:
            continue
        if pillion is not None and cid in seats:
            seat0 = seats.pop(cid)
            steps += [tfl.Step(n, o, p, src) for n, o, p, src in pillion.pillion_alight(owner_actor, actor_ids[cid], seat0)]
        else:
            steps += tfl.alight_steps(actor_ids[cid])
    return steps


def describe(result):
    """One log line for the bridge (what the E27 host reported)."""
    return 'E27 %s %s released=%s ownMounts=%s accepted=%s' % (TAG, result.get('op'), result.get('released'), result.get('releasedCompanionMounts'),
                                                            result.get('accepted'))
