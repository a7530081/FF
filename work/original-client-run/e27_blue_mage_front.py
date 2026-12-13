"""E27 c5-sys-blue-mage front helper (work/e27/lanes/c5-sys-blue-mage/STATUS.md). Default OFF (OF_E27_BLUE_MAGE=1), inert: nothing imports it.

The rules live in the host (src/Reimagined.OriginalFront/E27/BlueMageBook.cs); this file only turns learned spell Action rows into the
Action.UnlockLink bits the client tests (spells.json `unlockLink`, 102..461) and hands them to the EXISTING PlayerSetup writer: zone_c.py
p_player_setup sets c['unlock_links'] at 0x363 (92 B, LSB first; docs/original-client-travel-packets.md:140, zone_c.py:155-160). It never writes
the PlayerSetup bytes itself, so there is one writer of 0x363.

OPEN (not done here, see STATUS.md): in-session learning notice (ACS 41 {link, 1} is recorded only in docs/original-client-play.md:1555,1867
for link 340, not in a packet doc, and not for a Blue Mage link); whether the spellbook (AOZNotebook) lists a spell from the bit alone; the
packet that carries the 24 active spells (client side ActionManager blue-mage slots are a ClientStructs REFERENCE only).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-blue-mage')
SWITCH = 'OF_E27_BLUE_MAGE'
UNLOCK_OFFSET = 0x363
UNLOCK_BYTES = 92
_CAT = None


def on():
    return os.environ.get(SWITCH) == '1'


def catalogue(path=None):
    global _CAT
    if path is not None or _CAT is None:
        with open(path or os.path.join(DATA, 'spells.json'), encoding='utf-8') as f:
            _CAT = {int(s['action']): s for s in json.load(f)['spells']}
    return _CAT


def links_for(learned_actions, cat=None):
    """Learned spell Action rows -> sorted UnlockLink ids. A non-catalogue id raises ValueError (never guessed)."""
    cat = cat or catalogue()
    out = set()
    for a in learned_actions:
        s = cat.get(int(a))
        if s is None:
            raise ValueError('not a Blue Mage spell Action row: %r' % (a,))
        link = int(s['unlockLink'])
        if not 0 < link < UNLOCK_BYTES * 8:
            raise ValueError('UnlockLink %d outside PlayerSetup 0x363' % link)
        out.add(link)
    return sorted(out)


def merge_unlock_links(c, learned_actions, cat=None):
    """Return a copy of the zone_c login config `c` whose 'unlock_links' also holds the learned spells' links (existing ones kept,
    zone_c's default (1, 4) kept when the key is absent). Unchanged copy when the switch is off."""
    c = dict(c)
    if not on():
        return c
    base = tuple(c.get('unlock_links', (1, 4)))
    c['unlock_links'] = tuple(sorted(set(base) | set(links_for(learned_actions, cat))))
    return c
