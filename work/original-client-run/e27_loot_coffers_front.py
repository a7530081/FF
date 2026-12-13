"""E27 lane c5-sys-loot-coffers: keep a duty chest standing when the rules refused its item for lack of room.

Default off. Nothing here runs unless OF_E27_LOOT_COFFERS=1 and the one-line hook of HOOKS.md (F1) is in bridge_front._director_on_result.
Only useful together with the host hooks H1-H3 of HOOKS.md (the rules host must not spend the coffer on a refused grant); with the
host unchanged the next click would draw from the next coffer row, so enable both together.

Why (MEASURED offline, scratch repro in STATUS.md): a refused coffer grant comes back as duty-result {op coffer, action award,
accepted false, reason bag-full}; the existing branch `elif op == 'coffer' and act == 'award'` (bridge_front.py) does not read
`accepted`, so it marks the chest faded and schedules 926 after 6 s although nothing reached the bag (on-screen result OPEN).

What this does: for a refused coffer result whose reason is a room problem (RETRYABLE), it re-arms the standing chest (opened False,
not faded) so a second client click (op 383) is accepted by `_duty_treasure_click`, and tells the caller to skip the fade (also when
no chest stands, the test-aid path: then the existing branch would spawn a chest and fade it although nothing was granted).
Every other result (accepted, unique-already-owned, already-opened, unknown reasons) returns False: the existing branch runs unchanged.

OPEN (live, one owner click each): whether the client sends op 383 again for a chest that already got 940 OpenTreasure (lid open);
which TC LogMessage row the original prints for a full bag at a coffer (candidates only, not sent: 460, 1081, 1240, 1288, 1473).
"""
import os

SWITCH = 'OF_E27_LOOT_COFFERS'
RETRYABLE = ('bag-full', 'stack-full')   # reasons of InventoryRules.Add (src/Reimagined.Runs/ClientInventory.cs) that free space can fix


def enabled(env=None):
    return (os.environ if env is None else env).get(SWITCH) == '1'


def standing_chest(st):
    """The chest the player opened and that has not faded (duty_director.DutyDirector.treasures); None when there is none."""
    live = [e for e, t in st.treasures.items() if not t.get('faded') and t.get('opened')]
    return live[0] if live else None


def hold_chest(bridge, st, m, env=None):
    """F1 hook body. True = the caller returns at once (no 926, chest re-armed); False = fall through to the existing branch."""
    if not enabled(env) or st is None or m.get('op') != 'coffer' or m.get('accepted', True):
        return False
    reason = m.get('reason')
    if reason not in RETRYABLE:
        return False
    ent = standing_chest(st)
    if ent is not None:
        st.treasures[ent]['opened'] = False
    log = getattr(bridge, 'L', None)
    if log is not None:   # no standing chest = the `duty coffer <n>` test aid: still no chest spawn and no 926 for a refusal
        log('E27 loot-coffers: coffer refused (%s), %s (no 926)' % (reason, 'chest %#x kept standing for another click' % ent if ent is not None else 'no opened chest'))
    return True
