"""Check 65900's synthetic request fixture against both trial files. No front or server runs."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parents[3] / 'data/original-client/quests/trial'


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON key')
    return obj


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def check(value, expected, label):
    # Reject bool masquerading as 1, floating IDs and additional fields in the fixture.
    if json.dumps(value, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError(f'65900 {label}: expected {expected!r}, got {value!r}')


def expected_ops(q, doc):
    check([q['questId'], doc['questId'], q['requirements']['previous']], [65900,65900,[65899]], 'identity')
    check([s['seq'] for s in q['steps']], [0,1,2,3,255], 'step order')
    check([m['sequence'] for m in doc['interactions']], [0,1,2,3,255], 'interaction order')
    check([(e['seq'],e['eventEnemy']['levelRow'],e['bnpcBaseId']) for e in q['trial']['eventEnemies']],
          [(2,5589283,363),(2,5589284,372),(2,5589285,364),(2,5589286,2844)], 'ambush')
    check([(t['qty'],t['counter']) for t in q['steps'][2]['todos']], [(4,None)], 'kill count')
    chains = {0:[0,1], 1:[3], 2:[4], 3:[11], 255:[12]}
    ops = {}
    for step, row in zip(q['steps'], doc['interactions']):
        seq = step['seq']
        interaction, = step['interactions']
        obj = seq == 3
        target, = step['targetEobj' if obj else 'targetEnpc']
        actor = target['eobjId' if obj else 'enpcBaseId']
        site = target['levelRow']
        check([target['territoryId'], interaction['placement']['territoryId'], interaction['placement']['levelRow']],
              [145,145,site], f'seq {seq} placement')
        check([interaction['actorId'], row['actor']['id']], [actor,actor], f'seq {seq} actor')
        check([interaction['completesStep'], row['completesStep']], [seq != 2]*2, f'seq {seq} progression')
        check(interaction['playPlan'], row['playPlan'], f'seq {seq} plan')
        for key in ('playPlan','scenes'):
            check([x['scene'] for x in row[key]], chains[seq], f'seq {seq} {key}')
        op = dict(type='quest-op', questId=q['questId'], seq=seq, instance=site, scene=chains[seq][-1],
                  op={0:'accept',3:'interact',255:'complete'}.get(seq,'talk'), npc=0 if obj else actor, result=1)
        if seq == 0:
            tail = row['playPlan'][1]
            gate = tail['when']
            check([tail['playAfter'],gate['returnIndex'],gate['op'],gate['value']], [0,0,'==',1], 'offer')
            op.update(previousScene=tail['playAfter'],raw=[gate['value']])
        elif obj:
            check([actor,site,step['eventActionId'],step['eventAction']['CastTime']], [2005112,5581446,12,5], 'wait')
            op.update(eobj=actor,eventAction=step['eventActionId'])
        elif seq == 255:
            check([row['scenes'][-1]['role'],q['rewards']['optionalItems']], ['reward',[]], 'report')
            op.update(raw=[1,0],choice=-1)
        ops[str(seq)] = op
    return ops


if __name__ == '__main__':
    expected = expected_ops(read(TRIAL/'65900.json'), read(TRIAL/'scenes/65900.json'))
    check(read(HERE/'market-ops.json'), expected, 'synthetic requests')
    print('PASS 65900 static fixture: 5 requests, 4 distinct placements. Front integration and fade recovery OPEN.')
