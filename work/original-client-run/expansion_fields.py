"""Reviewed field objectives for 67121/67128. Only the rules host can report kills."""
import hashlib
import math
import os

SUPPLY, PATROL = 67121, 67128
SOURCES = {
    SUPPLY: ('bc0fd77e6d9e3bd595525266f7595068040a06ceebdd64a8b49f6481cf031f81',
             '8e75699bd41ae55cf77d66f87eb9b6ca117b1517a2ccdc0c1827946e279309d6'),
    PATROL: ('c7dffe789962d310f7f8c5bdd23d9d2aaca46082997a0e5117fc78d65e191d51',
             'dfc7c11255849ef2ab153bc725d8f8aa9d369a36f9510ec7f2a2ab1b2b746704'),
}
CLOSED = {SUPPLY: ['event-enemies'], PATROL: ['eobj-interact', 'event-enemies']}
# EObj -> exact layout, scene, bit of the host's activated-site mask.
SITES = {2005409: (5857517, 5, 1), 2005410: (5857520, 11, 2), 2005411: (5857522, 17, 4)}
ZERO = (0,)*6
SUPPLY_RAW = (1, 2001572, 3, 0)


def enabled(qid):
    if os.environ.get('OF_QUEST_VARS') != '1':
        return False
    if qid == SUPPLY:
        return (os.environ.get('OF_QUEST_VARS_SEED') != 'off'
                and all(os.environ.get(k) == '1' for k in
                        ('OF_HW_SUPPLY_397', 'OF_QUEST_ITEM_RECEIPTS', 'OF_QUEST_ALLOW_HANDOVER')))
    return (qid == PATROL and os.environ.get('OF_QUEST_VARS_COMPLETE') != 'first'
            and all(os.environ.get(k) == '1' for k in
                    ('OF_HW_PATROL_401', 'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EVENT_ENEMIES')))


def verify(qid, xdef, scenes, msq, script):
    if (hashlib.sha256(b'\0'.join((xdef, scenes, msq))).hexdigest(),
            hashlib.sha256(script).hexdigest()) != SOURCES[qid]:
        raise ValueError('unreviewed field objective')


def review_stage(route, st, doc, raw):
    """Keep only the three validated interactions. XDEF's second and third targets
    each list all three Level rows, so match the object's own row instead of taking the first."""
    rows = route['steps'][2:-1]
    if st['seq'] != 2 or st['type'] != 'kill' or any(i['completesStep'] for i in st['interactions']):
        raise ValueError('invalid field stage')
    if route['questId'] == SUPPLY:
        kill, = st['kills']
        row, = rows
        if (row != dict(seq=2, op='field-kill', territory=397, base=4803, nameId=3471,
                        quantity=3, item=2001572, scenes=[], playPlan=[], cutscenes=[])
                or kill['bnpcBaseId'] != row['base'] or kill['listenerConditionValues'] != [row['nameId']]
                or kill['qty'] != row['quantity'] or raw['defines']['ITEM0']['value'] != row['item']):
            raise ValueError('invalid supply objective')
        st['interactions'] = []
        return []
    selected = []
    for index, (base, row, target) in enumerate(zip(SITES, rows, st['targetEobj'], strict=True)):
        instance, scene, _ = SITES[base]
        level, = [p for p in target['levelRows'] if p['eobjObject'] == base]
        it, = [a for a in doc['interactions'] if a['sequence'] == 2 and a['actor']['id'] == base]
        sd, = it['scenes']
        if (row['seq'] != 2 or row['op'] != 'interact-eobj' or row['territory'] != 401
                or row['eobj'] != base or 'npc' in row or row['instance'] != instance
                or row['scenes'] != [scene] or row['cutscenes'] or row['playPlan'] != it['playPlan']
                or target['eobjId'] != base or level['levelRow'] != instance or level['territoryId'] != 401
                or level['position'] != row['position'] or level['levelType'] != 45
                or it['trigger'] != 'interact-eobj' or it['actor']['define'] != f'EOBJECT{index}'
                or raw['defines'][it['actor']['define']]['value'] != base or it['completesStep']
                or sd['scene'] != scene or sd['role'] != ('system-message' if scene == 17 else 'other')
                or sd['returns'] != [dict(cond=None, args='[]')]):
            raise ValueError('invalid patrol placement')
        selected.append(it)
    st['interactions'] = [it for it in st['interactions'] if it['trigger'] == 'interact-eobj']
    return selected


def _patrol(mask, first, second):
    # AL is the third (message-only) site. AH counts cleared sites, never clicks.
    third = int(bool(mask & 4))
    done = (first == 2) + (second == 2) + third
    if done == 3:
        return 255, 7, ZERO
    return 2, mask, (done * 16 + third, first + second * 16, 0, 0, 0, 0)


def state(qid, entry):
    """Reject inconsistent or missing flags both on re-entry and before applying an update."""
    if not isinstance(entry, dict):
        return None
    slot, seq, values = entry.get('slot'), entry.get('seq'), entry.get('vars')
    if (type(slot) is not int or not 0 <= slot < 30 or type(seq) is not int
            or not isinstance(values, list) or len(values) != 6
            or any(type(v) is not int or not 0 <= v <= 255 for v in values)):
        return None
    mask = entry.get('patrolMask', 0 if qid == SUPPLY or seq == 1 else None)
    if type(mask) is not int or not 0 <= mask <= 7:
        return None
    actual = seq, mask, tuple(values)
    if seq == 1:
        expected = 1, 0, ZERO
    elif qid == SUPPLY:
        count = values[1] >> 4
        if count > 3:
            return None
        expected = 255 if count == 3 else 2, 0, (0, count * 16, 0, 0, 0, 0)
    elif seq == 255:
        expected = 255, 7, ZERO
    else:
        first, second = values[1] & 15, values[1] >> 4
        if first > (2 if mask & 1 else 0) or second > (2 if mask & 2 else 0):
            return None
        expected = _patrol(mask, first, second)
    return actual if actual == expected else None


def transition(qid, before, entry, obj=None):
    """An interaction changes just its bit. A separate unsolicited host update changes one kill."""
    prev, new = state(qid, before), state(qid, entry)
    if not prev or not new or prev[0] != 2 or entry['slot'] != before['slot']:
        return False
    _, mask, values = prev
    if qid == SUPPLY:
        return obj is None and new[2][1] == values[1] + 16
    first, second = values[1] & 15, values[1] >> 4
    if obj is not None:
        bit = SITES[obj][2]
        return not (mask & bit) and new == _patrol(mask | bit, first, second)
    return ((mask & 1 and first < 2 and new == _patrol(mask, first + 1, second))
            or (mask & 2 and second < 2 and new == _patrol(mask, first, second + 1)))


def host_update(flow, msg, qid):
    e = msg['entry']
    route = flow.plans.expansion_quests.routes[qid]
    return (set(msg) == {'type', 'entry'} and type(e.get('quest')) is int
            and flow.table.territory == route['steps'][2]['territory']
            and qid not in flow.mirror.completed and set(route['previous']).issubset(flow.mirror.completed)
            and transition(qid, flow.mirror.active.get(qid), e))


def station_entry(plans):
    routes = getattr(plans, 'expansion_quests', None)
    if routes is None or PATROL not in routes or not enabled(PATROL):
        return None
    return dict(eventObjects=[dict(seq=2, eobjBaseId=base, placements=[dict(instanceId=site[0], territoryId=401)])
                              for base, site in SITES.items()])


def visible_site(flow, base):
    """An activated patrol point stays retired even while the pair of enemies is still alive."""
    from expansion_quests import ids
    routes = getattr(flow.plans, 'expansion_quests', None)
    progress = state(PATROL, flow.mirror.active.get(PATROL))
    if (routes is None or PATROL not in routes or PATROL not in ids() or flow.table.territory != 401
            or base not in SITES or not progress or progress[0] != 2 or progress[1] & SITES[base][2]
            or 67127 not in flow.mirror.completed or PATROL in flow.mirror.completed):
        return None
    row = next(r for r in routes.routes[PATROL]['steps'] if r.get('eobj') == base)
    points = [o for o in flow.table.doc.get('eobjs', ()) if o.get('instanceId') == row['instance']]
    if len(points) != 1 or points[0].get('eobjBaseId') != base or points[0].get('layer') != 'QST_HeaVna113':
        return None
    position = points[0].get('position')
    if (not isinstance(position, list) or len(position) != 3
            or any(type(v) not in (float, int) or not math.isfinite(v) for v in position)
            or math.dist(position, row['position']) >= .02):
        return None
    return row


def object_site(flow, session):
    """Accept the exact layout target or its currently registered actor, never a raw base ID."""
    base, instance = session.ctx.get('eobj'), session.ctx.get('eobjInstance')
    row = visible_site(flow, base)
    if not row or instance != row['instance']:
        return None
    if session.target != (1 << 32) | instance:
        actor = flow.table.spawned.get(session.target)
        if (session.target in (base, instance) or flow.table.entity_of.get(('eobj', instance)) != session.target
                or not actor or actor[0] != 'eobj' or actor[1].get('instanceId') != instance
                or actor[1].get('eobjBaseId') != base):
            return None
    return row
