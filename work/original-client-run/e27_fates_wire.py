"""E27 c5-sys-fates front side (work/e27/lanes/c5-sys-fates/STATUS.md). Default OFF: on() reads OF_E27_FATES=1 at call time.

Not imported by anything yet (no hook). It never sends a FATE start/progress/end packet: none is described in our packet docs
(docs/original-client-*-packets.md), so those carriers stay OPEN. The only documented field touching FATEs is ObjectSpawn 786 +0x24
"fate u16" (docs/original-client-event-packets.md:126, offsets MEASURED from 0xa84570 reads); what the client does with it is OPEN and
786 is the EObj spawn, not the BNpc spawn. steps_for() therefore returns [] for every catalogue row until register.json opens one
and a carrier is measured. Stdlib + event_packets only. Nothing here was run in the client.
"""
import json
import os
import struct

SWITCH = 'OF_E27_FATES'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
CATALOG = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-fates', 'fates-2x.json')
REGISTER = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-fates', 'register.json')
OBJECT_SPAWN_FATE_OFFSET = 0x24     # docs/original-client-event-packets.md:126
DOCUMENTED_OPCODES = frozenset({786})   # ObjectSpawn; nothing else FATE-related is documented


def on():
    return os.environ.get(SWITCH, '0') == '1'


def load_catalog(path=CATALOG):
    with open(path, encoding='utf-8') as f:
        return {e['fateId']: e for e in json.load(f)['fates']}


def open_fates(path=REGISTER):
    with open(path, encoding='utf-8') as f:
        reg = json.load(f)
    return set(reg.get('openFates') or []) if reg.get('enabled') else set()


def steps_for(fate_id, catalog, opened):
    """Packets the front would send to show this FATE. Always [] now: off, closed, or no measured carrier."""
    if not on() or fate_id not in catalog or fate_id not in opened or not catalog[fate_id].get('open'):
        return []
    return []   # start/progress/end carrier OPEN (see STATUS.md live measurement M1)


def fate_field_of_object_spawn(payload):
    """Read the documented fate u16 of a 786 ObjectSpawn payload (64 B)."""
    return struct.unpack_from('<H', payload, OBJECT_SPAWN_FATE_OFFSET)[0]
