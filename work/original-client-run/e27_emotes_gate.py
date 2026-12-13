"""E27 c5-sys-emotes front helper (default off: OF_E27_EMOTES=1, read per call).
Diagnostic only: describes a client CT 500 emote (TC name, whether the sheet says it needs an unlock, whether it is a quest use-emote id,
whether the target is the 'no target' sentinel). It sends nothing and changes no packet and no rules message: the existing echo (ACS 290) and
the E26 OF_QUEST_EMOTE credit path stay the only behaviour. Unlock gating and cancel are NOT implemented (no documented packet; see STATUS.md)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client', 'e27-sys-emotes', 'emotes.json'))
NO_TARGET = 0xE0000000   # MEASURED once (work/e26/ref/eobj-area.md section 4): CT500 +0x18 u64 with no target
_cache = {}


def on():
    return os.environ.get('OF_E27_EMOTES') == '1'


def catalogue():
    if 'c' not in _cache:
        with open(DATA, encoding='utf-8') as f:
            _cache['c'] = json.load(f)['emotes']
    return _cache['c']


def describe(emote, tgt):
    """-> dict for the log line. Raises PermissionError when the switch is off (no silent use)."""
    if not on():
        raise PermissionError('OF_E27_EMOTES')
    row = catalogue().get(str(emote))
    return {'emote': emote, 'known': row is not None, 'name': row['name'] if row else None,
            'needsUnlock': bool(row and row['unlockLink']), 'hasCancel': bool(row and row['hasCancel']),
            'noTarget': (tgt or 0) in (0, NO_TARGET)}


def log_line(emote, tgt):
    d = describe(emote, tgt)
    return 'E27 emote %d %s known=%s needsUnlock=%s noTarget=%s' % (emote, d['name'], d['known'], d['needsUnlock'], d['noTarget'])
