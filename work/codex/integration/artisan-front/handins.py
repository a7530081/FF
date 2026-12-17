"""Offline cross-check of proposed hand-ins. Never imported by the front or registered as a route."""
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CLIENT = ROOT / 'data/original-client'
ZONES = (128, 129, 131, 132, 133)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def scenes(story, method):
    return [s for s in story['scenes'] if any(a.get('method') == method for a in s['steps'])]


def result_width(scene):
    result, = [s['args'] for s in scene['steps'] if s.get('method') == 'return' and s.get('args')]
    index = result[0]['result']
    assert result[1:] == [{'expr': f'ret#{index}[{n}]'} for n in range(1, len(result))]
    return len(result)


def single(story, method):
    scene, = scenes(story, method)
    return scene['scene']


def link(tables, qid, npc, role, level):
    (z, a, h), = [(z, a, h) for z, rows in tables.items() for a in rows if a['enpcBaseId'] == npc
                  for h in a.get('handlers', []) if h.get('questId') == qid]
    assert (a['levelRow']['territory'], a['levelRow']['row']) == (z, a['instanceId'])
    assert a['levelRow']['match'] == 'instanceId'
    assert (h['role'], h['kind'], h['handlerId'], h['level']) == (role, 'Quest', qid, level)
    assert a['spawn']['policy'] == ('quest-gated' if role == 'involved' else 'standing')
    return str(a['instanceId'])


def review(q, tables):
    qid = q['quest']
    story = read(ROOT / f'data/story/scenes/{qid}.json')
    assert story['questId'] == qid
    requirement, = q['requirements']
    item, qty = requirement['item'], requirement['count']
    defs = {k: v['value'] for k, v in story['defines'].items() if k in ('RITEM0', 'ACTOR0', 'ACTOR1')}
    assert defs['RITEM0'] == item and defs['ACTOR0'] == q['issuer']
    same = q['target'] == q['issuer']
    issuer = link(tables, qid, q['issuer'], 'issuer+target' if same else 'issuer', q['level'])
    target = issuer
    if not same:
        assert defs['ACTOR1'] == q['target']
        target = link(tables, qid, q['target'], 'target', q['level'])
    multiple = qid == 66149
    if multiple:
        involved = link(tables, qid, defs['ACTOR1'], 'involved', q['level'])
        steps = read(CLIENT / 'quests/e27-doh-GSM/66149.json')['sequences']
        assert [(s['seq'], s['listeners'][0]['id']) for s in steps] == [
            (1, defs['ACTOR0']), (2, defs['ACTOR1']), (255, defs['ACTOR0'])]
        target = f'{issuer} → {involved} → {issuer}'
    todo = [s for s in story['hooks']['GetTodoArgs']['steps'] if 'RITEM0' in str(s.get('args'))]
    assert len(todo) == (2 if multiple else 1)
    for check in todo:
        expr, count = check['args']
        assert count == qty and 'GetNumOfItems(RITEM0, ' + requirement['filter'] + ',' in expr['expr']
    offer = single(story, 'QuestOffer')
    accept = single(story, 'QuestAccepted')
    reward, = scenes(story, 'QuestReward')
    assert single(story, 'QuestCompleted') == reward['scene'] and result_width(reward) == 2
    assert [k['scene'] for k in scenes(story, 'CancelNpcTrade')] == ([] if multiple else [reward['scene']])
    trades = scenes(story, 'NpcTrade')
    assert len(trades) == (2 if multiple else 1)
    hook = story['hooks'].get('GetNpcTradeItemInfo', {})
    calls = [s for s in hook.get('steps', []) if s.get('args')]
    assert len(calls) == (len(trades) if hook else 0)
    assert [s['scene'] for s in scenes(story, 'SetNpcTradeItem')] == (
        [s['scene'] for s in trades] if hook else [])
    for n, trade in enumerate(trades):
        args, = [x['args'] for x in trade['steps'] if x.get('method') == 'NpcTrade']
        assert args[:3] == [{'define': 'NPC_TRADE_INVENTORY_MODE_NORMAL'}, None, None]
        if hook:
            slots, = args[3:]
            assert slots in (1, 3) and qty % slots == 0
            assert (requirement['filter'] == 'NUM_OF_ITEMS_FILTER_NQ_AND_HQ') == (slots == 3)
            key = ('ACTOR' + str(n)) if multiple else ('ACTOR0' if same else 'ACTOR1')
            stage = f'SEQ_{n+1}' if multiple else 'SEQ_FINISH'
            assert calls[n]['condition'].endswith(f'p2 == {stage} and p3 == {key}')
            expected = ', '.join('%d={1=RITEM0, 2=%d, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}' %
                                 (k, qty // slots) for k in range(1, slots+1))
            assert calls[n]['args'] == [{'expr': '{' + expected + '}[p1]'}]
            assert result_width(trade) == 1
            kind = 'multi' if multiple else f'slots-{slots}'
        else:
            assert args[3:] == [{'define': 'RITEM0'}, qty, False]
            assert requirement['filter'] == 'NUM_OF_ITEMS_FILTER_NQ_OR_HQ'
            assert result_width(trade) == 4
            kind = 'direct'
    columns = [q['class'], q['level'], qid, issuer, target, f'{item} × {qty}',
               f'{offer}/{accept}', ', '.join(str(s['scene']) for s in trades),
               reward['scene'], kind, len(q['reward']['optionalItems'])]
    return kind, '| ' + ' | '.join(map(str, columns)) + ' |'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def projection():
    """Two reviewed interaction sites per single-step hand-in, never the multi-stage exception."""
    source = read(CLIENT / 'systems/doh-stage1/stage1.json')
    zones = {z: read(CLIENT / f'npcs/{z}.json')['npcs'] for z in ZONES}
    rows = []
    for q in source['quests']:
        if q['kind'] != 'item-hand-over':
            continue
        kind, _ = review(q, zones)
        if kind == 'multi':
            assert q['quest'] == 66149
            continue
        qid = q['quest']
        story = read(ROOT / f'data/story/scenes/{qid}.json')
        accepted = list(dict.fromkeys([single(story, 'QuestOffer'), single(story, 'QuestAccepted')]))
        exchanged = [single(story, 'NpcTrade'), single(story, 'QuestReward')]
        assert accepted in ([0], [0, 1]) and exchanged in ([1, 2], [1, 100], [2, 3])
        assert accepted[-1] < exchanged[0]
        steps = []
        for seq, which, op, events in ((0, 'issuer', 'artisan-offer', accepted),
                                       (255, 'target', 'artisan-select', exchanged)):
            role = 'issuer+target' if q['issuer'] == q['target'] else which
            npc = q[which]
            instance = int(link(zones, qid, npc, role, q['level']))
            (z, actor), = [(z, a) for z, actors in zones.items() for a in actors
                           if a['enpcBaseId'] == npc and a['instanceId'] == instance]
            assert len(actor['position']) == 3
            steps.append(dict(seq=seq, op=op, npc=npc, instance=instance, territory=z,
                              position=actor['position'], scenes=events, role=role))
        rows.append({'questId': qid, 'class': q['class'], 'kind': q['kind'], 'nativeId': story['nativeId'],
                     'stageHash': digest(q), 'sceneHash': digest(story), 'steps': steps, 'tradeKind': kind})
    assert len(rows) == len({r['questId'] for r in rows}) == 32
    return dict(schema=1, quests=rows)


def table():
    source = read(CLIENT / 'systems/doh-stage1/stage1.json')
    zones = {z: read(CLIENT / f'npcs/{z}.json')['npcs'] for z in ZONES}
    candidates = [q for q in source['quests'] if q['kind'] == 'item-hand-over']
    assert len({(q['class'], q['level']) for q in candidates}) == len(candidates) == 33
    assert {q['level'] for q in candidates} == {1, 5, 10}
    rows = [review(q, zones) for q in candidates]
    assert Counter(k for k, _ in rows) == {'direct': 11, 'slots-1': 15, 'slots-3': 6, 'multi': 1}
    return '\n'.join(row for _, row in rows)


if __name__ == '__main__':
    expected = (HERE / 'handins.md').read_text(encoding='utf-8').split('<!-- rows -->\n')[1].strip()
    if '\n'.join(expected.splitlines()[2:]) != table():
        raise SystemExit('Hand-in evidence changed. Review before using.')
    manifest = (HERE / 'handin-plans.json').read_bytes().replace(b'\r\n', b'\n')
    if projection() != json.loads(manifest):
        raise SystemExit('Hand-in sites or sources changed. Review before using.')
    print('PASS 33 offline proposals. Lua shapes: 11 direct, 15 single slot, 6 triple slot, 1 multi-stage.')
    print('PASS 32 single-stage site pairs', hashlib.sha256(manifest).hexdigest())
