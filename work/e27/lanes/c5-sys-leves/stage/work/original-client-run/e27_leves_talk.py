"""E27 c5-sys-leves (work/e27/lanes/c5-sys-leves/STATUS.md): levemete talk annotation. Default OFF (OF_E27_LEVES=1 enables).

The only leve packet our docs describe is the client's Talk request 766 {u64 target, u32 handler, u32 0} (docs/original-client-event-packets.md
section 3, MEASURED 0xb718ec) carrying a GuildleveAssignment handler 0x6xxxx (section 4, rows 393216..393252). event_flow.py already answers it
with EventStart 721 + EventFinish 177 and no scene (SCENE_UNSAFE_KINDS). This module NEVER changes those packets: when on, it only adds one
note naming the levemete, its gate quests and how many battle leves the sheet lists for it, so a live log shows which levemete was talked to.
Window fill, accept/abandon/retry triggers and the leve director 0x8001 are not documented (OPEN); the rules live in the host
(src/Reimagined.OriginalFront/E27/LeveJournal.cs), not here. Nothing here was run in the client.
"""
import json
import os

SWITCH = 'OF_E27_LEVES'
GLA_TYPE = 0x06
_DOC = None


def on():
    return os.environ.get(SWITCH) == '1'


def _repo():
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        if os.path.exists(os.path.join(d, 'docs', 'MASTER-SPEC-V3.1.md')):
            return d
        n = os.path.dirname(d)
        if n == d:
            return None
        d = n


def load(path=None):
    global _DOC
    if path is None and _DOC is not None:
        return _DOC
    if path is None:
        root = _repo()
        path = os.path.join(root, 'data', 'original-client', 'e27-sys-leves', 'leve-journal.json') if root else None
    if not path or not os.path.exists(path):
        _DOC = {'assignments': {}, 'levemetes': [], 'leves': []}
        return _DOC
    with open(path, encoding='utf-8') as f:
        _DOC = json.load(f)
    return _DOC


def describe(handler, base=None, doc=None):
    """Plain facts for a GuildleveAssignment handler (and the ENpcBase the target resolved to, if any). None for other handler types."""
    if (handler >> 16) != GLA_TYPE:
        return None
    doc = doc or load()
    a = doc['assignments'].get(str(handler))
    mete = next((m for m in doc['levemetes'] if m['enpcBaseId'] == base), None) if base else None
    leves = [lv['id'] for lv in doc['leves'] if lv.get('handler') == handler]
    return {'handler': handler, 'row': handler & 0xFFFF, 'type': a and a['type'], 'gateQuests': a['gateQuests'] if a else None,
            'levemete': mete and mete['name'], 'enpcBaseId': base, 'baseMatchesHandler': bool(mete and handler in mete['handlers']),
            'battleLeves': len(leves)}


def talk_note(handler, base=None, doc=None):
    """Never raises: it runs between EventStart and EventFinish in event_flow.on_talk, outside that function's try block."""
    try:
        return _talk_note(handler, base, doc)
    except Exception as e:   # noqa: BLE001  (a bad data file must not keep the player locked)
        return 'E27 leves: note unavailable for handler %#x (%r)' % (handler, e)


def _talk_note(handler, base=None, doc=None):
    d = describe(handler, base, doc)
    if d is None:
        return 'E27 leves: handler %#x is not a GuildleveAssignment handler' % handler
    return ('E27 leves: levemete talk handler %#x (GuildleveAssignment row %d %s, gate quests %s) base %s %s%s: %d battle leves in sheet; '
            'window/accept packets OPEN, no scene sent' % (handler, d['row'], d['type'], d['gateQuests'], base, d['levemete'],
                                                          '' if d['baseMatchesHandler'] or base is None else ' (base does not carry this handler)',
                                                          d['battleLeves']))
