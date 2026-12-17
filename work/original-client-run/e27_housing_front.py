"""E27 wire-housing, front side (switch OF_HOUSING=1, default off; work/e27/lanes/wire-housing). ENGINEERING CHECK ONLY: nothing here
was accepted by the client.

on_client   a client Talk 766 (docs/original-client-event-packets.md section 3: u64 target, u32 handler, u32 0) whose handler is one of the
            housing Warp rows below: one measurement line and one {"type": "housing-warp", "warpRow", "handler", "target", "targetType"}
            to the rules host (src/Reimagined.OriginalFront/E27/HousingHost.cs decides; it refuses every OPEN case and moves the character
            only for a ward warp with a known destination point). The client's event is answered by the existing code exactly as with the
            switch off (an unrouted Warp handler is started and finished at once); this module never sends a client packet.
            Sent only where the row can apply: the enter-house door (Warp 131148) in a housing area, the exit-house door (131149) in a
            house interior, a ward warp in its ENpc holder's territory. Anything else: nothing sent, nothing logged (every talk passes here).

MEASURED-static (TC sheets TerritoryType / Warp / WarpLogic / WarpCondition, data/original-client/travel/warps.json; re-checked by
e27_housing_check_data.py): the rows and territories below. INFERRED: that the click arrives as Talk 766 naming the Warp row as handler.
OPEN: which plot a door belongs to, interior zone-in, ward instance, the question window (the decoded scripts have no scenes).

No import-time side effects; the switch is read on every call.
"""
import struct

SWITCH = 'OF_HOUSING'
C_TALK = 766
MESSAGE = 'housing-warp'
WARP_ENTER_HOUSE = 131148      # Warp row = handler 0x2004C, WarpLogic WarpHousingEnterHouse, Question 要進入這間房屋嗎？
WARP_EXIT_HOUSE = 131149       # Warp row = handler 0x2004D, WarpLogic WarpHousingExitHouse, Question 要離開這間房屋嗎？
AREAS = {339: '海霧村', 340: '薰衣草苗圃', 341: '高腳孤丘', 641: '白銀鄉', 979: '穹頂皓天'}        # TerritoryIntendedUse 13
INTERIORS = frozenset((282, 283, 284, 342, 343, 344, 345, 346, 347, 384, 385, 386, 423, 424, 425, 573, 574, 575, 608, 609, 610,
                       649, 650, 651, 652, 653, 654, 655, 980, 981, 982, 983, 984, 985, 999, 1249, 1250, 1251))    # TerritoryIntendedUse 14
# Warp row -> (holder ENpc base id, holder name, holder territory, destination territory)
WARD_WARPS = {
    131160: (1000868, '雷雷納斯', 129, 339),
    131150: (1005656, '船夫', 148, 340),
    131162: (1007999, '艾芙莉・斯帕羅', 131, 341),
    131395: (1031682, '托梅林', 418, 979),
}


def on(env=None):
    import os
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def classify(territory, handler):
    """(warpRow, note) when this Talk handler is a housing warp that can apply in `territory`, else (None, reason)."""
    territory, handler = int(territory), int(handler)
    if handler == WARP_ENTER_HOUSE:
        return (handler, 'enter-house door in %s %d' % (AREAS[territory], territory)) if territory in AREAS else (None, 'enter-house door outside a housing area')
    if handler == WARP_EXIT_HOUSE:
        return (handler, 'exit-house door in interior %d' % territory) if territory in INTERIORS else (None, 'exit-house door outside a house interior')
    w = WARD_WARPS.get(handler)
    if w is None:
        return None, 'not a housing warp'
    if w[2] != territory:
        return None, 'ward warp %d belongs to territory %d' % (handler, w[2])
    return handler, 'ward warp ENpc %d %s -> %d %s' % (w[0], w[1], w[3], AREAS[w[3]])


def matches_holder(row, target):
    """The Mist ferry is only offered by this placement, not every instance of its base NPC."""
    return row != 131160 or target == ((1 << 32) | 2470161)


def message(target, handler, warp_row):
    return dict(type=MESSAGE, warpRow=int(warp_row), handler=int(handler), target=int(target), targetType=(int(target) >> 32) & 0xFF)


def on_client(bridge, op, payload):
    """Hook of bridge _events_client (before the event flow answers). Never raises, never answers the client."""
    try:
        if op != C_TALK or not on() or len(payload) < 12:
            return
        if not getattr(bridge, 'in_world', False) or getattr(bridge, 'zoning', False) or getattr(bridge, 'link', None) is None:
            return
        target, handler = struct.unpack_from('<QI', payload, 0)
        territory = int(bridge.a.territory)
        row, note = classify(territory, handler)
        if row is None or not matches_holder(row, target):
            return
        m = message(target, handler, row)
        bridge.L('HOUSING talk target %#x type %d handler %#x in territory %d: %s; sent %s (INFERRED click form, code only)'
                 % (target & 0xFFFFFFFF, m['targetType'], handler, territory, note, MESSAGE))
        bridge.link.send(**m)
    except Exception as e:      # a hook must never break the event answer
        try:
            bridge.L('HOUSING hook error %r (ignored)' % (e,))
        except Exception:
            pass
