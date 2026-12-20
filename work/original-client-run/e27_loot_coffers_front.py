"""E27 lane c5-sys-loot-coffers: keep a duty chest standing when the rules refused its item for lack of room.

Default off. The bridge must call hold_chest on the refused coffer result before its generic refusal return.
Enable OF_E27_LOOT_COFFERS=1 on the bridge and the rules host together so a retry uses the original reward.

A failed grant leaves the clicked chest marked opened. Re-arm only a capacity refusal so a new click can
request the item again. Other refusals still stop at the bridge's generic return. Success uses the normal
inventory and fade paths. This hook never grants items, schedules timers, or creates another chest.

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
    """Return True for a retryable refusal. An existing opened chest may be clicked again."""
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
