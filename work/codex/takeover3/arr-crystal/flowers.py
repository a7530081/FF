"""Offline 65906 host fixtures. The scene map is corrected in memory only."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
QUESTS = ROOT / 'data/original-client/quests'
OUTPUT = HERE.parent / 'arr-city-rules/flowers-ops.json'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'work/original-client-run'))
from scene_flow import SceneRun


def require(ok, label):
    if not ok:
        raise ValueError('65906: ' + label)


def build():
    lua = json.loads((ROOT / 'data/story/scenes/65906.json').read_bytes())
    doc = json.loads((QUESTS / 'scenes/65906.json').read_bytes())
    q, = (q for q in json.loads((QUESTS / 'playable.json').read_bytes())['quests']
          if q['questId'] == 65906)
    require(lua['questId'] == doc['questId'] == q['questId'], 'identity')
    hook = lua['hooks']['getNpcTradeItemInfo']['steps']
    require(len(hook) == 3 and hook[-1]['args'] == [], 'hook fallback')
    scenes = {row['scene']: row['steps'] for row in lua['scenes']}
    ops = {}
    for seq, npc, site, head, item in [(2,1001304,4374262,4,2001546),(3,1010929,5580361,6,2001547)]:
        trade = hook[seq-2]
        actor, key = f'ACTOR{seq}', f'ITEM{seq-2}'
        condition = ''.join(f'not (p2 == SEQ_{i}) and ' for i in range(seq))
        require(trade['method'] == 'return' and
                trade['condition'] == condition + f'p2 == SEQ_{seq} and p3 == {actor}' and
                trade['args'] == [{'expr':'{1={1='+key+', 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]'}],
                f'hook {seq}')
        require(lua['defines'][actor]['value'] == npc and lua['defines'][key]['value'] == item, 'defines')
        step, = (s for s in q['steps'] if s['seq'] == seq)
        target, = step['targetEnpc']
        rule, = step['interactions']
        row, = (r for r in doc['interactions'] if r['sequence'] == seq)
        require(step['type'] == 'deliver-item' and target['levelRow'] == site and
                target['enpcBaseId'] == row['actor']['id'] == rule['actorId'] == npc and
                row['playPlan'] == rule['playPlan'] and row['completesStep'], 'placement and plan')
        require([(s['scene'],s['role']) for s in row['scenes']] ==
                [(head,'item-hand-over'),(head+1,'talk')], 'roles')
        first, last = row['playPlan']
        gate = last['when']
        require((first['scene'],last['scene'],last['playAfter'],gate['returnIndex'],gate['op'],gate['value'])
                == (head,head+1,head,0,'==',1), 'follow-up')
        call, = (s for s in scenes[head] if s['method'] == 'NpcTrade')
        require(call['args'] == [{'define':'NPC_TRADE_INVENTORY_MODE_EVENT'},None,None,1] and
                [(s['args'],s.get('condition')) for s in scenes[head] if s['method'] == 'return'] ==
                [([{'result':call['id']}],f"ret#{call['id']} == 1"),([],None)], 'trade return')
        # The seq 2 map also lists the flowers received after trading. Only send the hook input.
        items = [dict(eventItemId=item, count=1)]
        for answer in ([], [0], [1]):
            run = SceneRun(q['questId'], dict(row, tradeItems=items), q['questId'], site, npc=npc)
            require(not run.start().rules and run.cur == head, 'start')
            returned = run.on_return(head, answer)
            if answer != [1]:
                require(run.done and not returned.rules, 'cancel')
                continue
            op, = returned.rules
            require(op == dict(type='quest-op', questId=65906, op='hand-over', seq=seq,
                               npc=npc, items=items, raw=[1]) and run.cur == head+1, 'confirmed')
            require(not run.on_return(head+1, []).rules and run.done, 'finish once')
            ops[str(seq)] = dict(op, instance=site, previousScene=head, scene=head+1, result=1, eventItem=item)
    return ops


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    expected = json.dumps(build(), indent=2) + '\n'
    if args.write:
        OUTPUT.write_bytes(expected.encode())
    if args.write or args.check:
        require(OUTPUT.read_text(encoding='utf-8') == expected, 'stale flowers-ops.json')
    print('PASS 65906 synthetic hand-overs and cancellations. Live unverified.')
