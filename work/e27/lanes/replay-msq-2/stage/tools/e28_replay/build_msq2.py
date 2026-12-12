"""Build per-quest replay fixtures for the middle third of the 2.0 main story.

Data only. Reads (read-only): data/original-client/catalogue/msq.json,
data/original-client/quests/definitions-e25d.json and optional overlay folders
(<id>.json quest objects in the same schema; later overlays win).
Writes: <out>/<questId>.json and <out>/index.json.
Usage: python -I -B -X utf8 build_msq2.py --root <repo> --out <dir> [--overlay DIR ...]
"""
import argparse, json, os, sys

SCHEMA = 'e28-replay-quest/1'
LIVE = {  # work/e28/live3.md, MEASURED-live
    69393: 'work/e28/live3.md "Addendum: emote at NPC 69393": emote 11 at 1000576 credited (op 994 only on the first emote), '
           'emotes 2/3 credited by the front from CT 500 alone, report at 伊達 not offered by the client (cause OPEN)',
}


def load(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def label_scene(conf):
    # structure = scene found from the script's own accept/complete structure; the rest are order/join based
    return 'MEASURED-script' if conf == 'structure' else 'INFERRED'


def npc_ref(t):
    return {'npcId': t.get('enpcBaseId'), 'name': t.get('name'), 'territoryId': t.get('territoryId'),
            'position': t.get('position'), 'placement': t.get('evidence')}


def is_eobj(i):
    return i is not None and 2000000 <= i < 2100000


def interaction_op(it):
    trig = it['trigger']
    if it.get('handsOverItems'):
        op = 'handover'
    elif trig == 'talk-issuer':
        op = 'talk-issuer'
    elif trig == 'use-emote':
        op = 'emote'
    elif trig == 'interact-eobj' or is_eobj(it['actorId']):
        op = 'interact-eobj'
    elif trig == 'enter-territory':
        op = 'enter-territory'
    elif it['actorId'] in (5010000, 5020000):
        op = 'range-listener'
    else:
        op = 'talk'
    a = {'op': op, ('eobjId' if op == 'interact-eobj' else 'npcId'): it['actorId'], 'name': it.get('actorName'),
         'scenes': [p['scene'] for p in it['playPlan']], 'headScene': it['headScene'],
         'completesStep': bool(it['completesStep']), 'hasCutscene': bool(it['hasCutscene']),
         'sceneBinding': it['confidence'], 'sceneLabel': label_scene(it['confidence'])}
    if op == 'enter-territory':
        a['territoryId'] = it.get('territoryTypeId')
        a.pop('npcId', None)
    if op == 'emote':
        a['target'] = {('eobjId' if is_eobj(it['actorId']) else 'npcId'): it['actorId'], 'name': it.get('actorName')}
        a.pop('eobjId', None); a.pop('npcId', None)
    if op == 'handover':
        a['items'] = [{'eventItemId': t['eventItemId'], 'name': t['name'], 'define': t.get('define')}
                      for t in it['tradeItems']]
    if it.get('startsQuestBattle') is not None:
        a['startsQuestBattle'] = it['startsQuestBattle']
    return a


def build_step(q, s, nxt):
    acts = []
    typ = s['type']
    eobj = {e['eobjId']: e for e in s.get('targetEobj', [])}
    for it in s['interactions']:
        a = interaction_op(it)
        if a['op'] == 'interact-eobj':
            e = eobj.get(a['eobjId'])
            if e:
                a['placement'] = {'territoryId': e['territoryId'], 'position': e['position'], 'radius': e['radius'],
                                  'evidence': e['evidence']}
        prev = [x for x in acts if x['op'] == a['op'] and x.get('npcId', x.get('eobjId')) == a.get('npcId', a.get('eobjId'))
                and x.get('target') == a.get('target')]
        if prev:  # same actor listed again: the client's repeat / second scene of one actor
            prev[0]['repeatHeadScenes'] = prev[0].get('repeatHeadScenes', []) + [a['headScene']]
            prev[0]['scenes'] = sorted(set(prev[0]['scenes'] + a['scenes']))
            prev[0]['completesStep'] = prev[0]['completesStep'] or a['completesStep']
        else:
            acts.append(a)
    for a in acts:
        if a['op'] == 'emote':
            a['emoteId'] = (s.get('emoteIds') or [None])[0]
            a['emoteIds'] = s.get('emoteIds')
    if typ == 'use-emote' and not any(a['op'] == 'emote' for a in acts):
        seen = set()
        for t in s['targetEnpc']:
            if t['enpcBaseId'] in seen:
                continue
            seen.add(t['enpcBaseId'])
            for e in s.get('emoteIds') or []:
                acts.append({'op': 'emote', 'emoteId': e, 'target': npc_ref(t), 'completesStep': True,
                             'sceneLabel': 'MEASURED-script' if s.get('emoteIds') else 'OPEN'})
    if typ == 'kill':
        groups = {}
        for k in s['kills']:
            g = groups.setdefault((k['bnpcNameId'], json.dumps(k.get('eventEnemy', {}).get('placement'), sort_keys=True)), [k, 0])
            g[1] += 1
        total = sum(t['qty'] for t in s['todos'] if t.get('qty'))
        for k, n in groups.values():
            ee = (k.get('eventEnemy') or {}).get('placement')
            acts.append({'op': 'kill', 'bnpcNameId': k['bnpcNameId'], 'name': k['name'],
                         'bnpcBaseId': k.get('bnpcBaseId'), 'nameEvidence': k.get('nameEvidence'),
                         'listedCount': n, 'todoQty': total or None, 'eventEnemyPlacement': ee,
                         'spawnTerritories': k.get('spawnTerritories'), 'completesStep': False})
    if typ == 'quest-battle' and s.get('questBattleId') is not None:
        acts.append({'op': 'quest-battle', 'questBattleId': s['questBattleId'], 'completesStep': True})
    if typ in ('wait-at-location', 'investigate') and s.get('areaRows'):
        for ar in s['areaRows']:
            for r in ar['rows']:
                acts.append({'op': 'enter-area', 'todoIndex': ar['todoIndex'], 'territoryId': r['territoryId'],
                             'position': r['position'], 'radius': r['radius'], 'levelId': r['levelId'],
                             'object': r.get('object'), 'completesStep': False})
    if typ == 'use-action-at-location':
        acts.append({'op': 'use-action', 'actionIds': s.get('actionIds'), 'completesStep': False})
    for i, a in enumerate(acts):
        a['n'] = i
    return {'seq': s['seq'], 'type': typ, 'journalText': s.get('journalText'),
            'todos': [{'index': t['index'], 'text': t['text'], 'qty': t['qty']} for t in s['todos']],
            'actions': acts, 'seqAfter': nxt,
            'dutyClearCfcId': s.get('dutyClearCfcId')}


def build_fixture(cat, q, src, playable):
    steps = q['steps']
    out_steps = []
    for i, s in enumerate(steps):
        nxt = steps[i + 1]['seq'] if i + 1 < len(steps) else None  # None = quest completes
        out_steps.append(build_step(q, s, nxt))
    insts = list(q.get('instances') or [])
    for s in out_steps:
        if s['type'] in ('instance-entry', 'quest-battle') and not any(a['op'] in ('duty', 'quest-battle') for a in s['actions']):
            for d in insts:
                s['actions'].append({'op': 'duty', 'cfcId': d['cfcId'], 'name': d['name'], 'territoryId': d['territoryId'],
                                     'levelRequired': d['levelRequired'], 'completesStep': True,
                                     'label': 'INFERRED (instance row of the quest; step-to-duty pairing by type)'})
                s['actions'][-1]['n'] = len(s['actions']) - 1
    have_qb = {a['questBattleId'] for s in out_steps for a in s['actions'] if a['op'] == 'quest-battle'}
    for b in q.get('questBattles', []):
        if b['questBattleId'] in have_qb:
            continue
        after = (b.get('placementCandidate') or {}).get('afterSeq')
        for s in out_steps:
            if s['seq'] == after:
                s['actions'].append({'op': 'quest-battle', 'questBattleId': b['questBattleId'], 'completesStep': False,
                                     'label': 'INFERRED (placementCandidate afterSeq %s; not verified)' % after})
                s['actions'][-1]['n'] = len(s['actions']) - 1
    gates = list(q.get('gates') or [])
    for s in out_steps:
        if s['type'] in ('instance-entry', 'quest-battle') and not any(a['op'] in ('duty', 'quest-battle') for a in s['actions']):
            gates.append('step seq %s is %s but the definition lists no instance row or battle id: OPEN' % (s['seq'], s['type']))
        if s['type'] in ('use-emote',) and not any(a['op'] == 'emote' for a in s['actions']):
            gates.append('step seq %s is use-emote without an emote id: OPEN' % s['seq'])
    f = {'schema': SCHEMA, 'lane': 'replay-msq-2', 'questId': q['questId'], 'name': q['name'], 'level': q['level'],
         'order': cat['order'], 'patch': cat['patch'], 'definitionSource': src, 'playableListed': playable,
         'engineeringOnly': 'derived from decoded scripts and sheets; nothing here was played unless liveEvidence says so',
         'prerequisites': {'previous': q['requirements']['previous'], 'join': q['requirements']['previousJoin'],
                           'categoryName': q['requirements']['categoryName'],
                           'startClassJobId': q['requirements']['startClassJobId'], 'level': q['level']},
         'issuer': npc_ref(q['issuer']), 'receiver': npc_ref(q['receiver']),
         'steps': out_steps,
         'path': [{'seq': s['seq'], 'n': a['n'], 'op': a['op']} for s in out_steps for a in s['actions']
                  if a.get('completesStep') or a['op'] in ('kill', 'quest-battle', 'duty', 'emote', 'enter-area', 'enter-territory')],
         'pathNote': 'conservative walk: every action that completes a step, plus every kill/emote/enter-area/quest-battle/duty '
                     'action, in step order; ambient talks are left out; a step with several completing actions is walked '
                     'all-of (its ToDo list names each one)',
         'rewards': q['rewards'],
         'questBattles': [b['questBattleId'] for b in q.get('questBattles', [])],
         'duties': [{'cfcId': d['cfcId'], 'name': d['name'], 'territoryId': d['territoryId'],
                     'levelRequired': d['levelRequired']} for d in q.get('instances', [])],
         'capabilities': q.get('capabilities', []), 'gates': gates,
         'open': [g for g in gates]}
    if q['questId'] in LIVE:
        f['liveEvidence'] = LIVE[q['questId']]
    kinds = [a['op'] for s in out_steps for a in s['actions']]
    for k in ('e27', 'e27b'):
        if isinstance(q.get(k), dict):
            f['open'] += [('%s: %s' % (k, x)) for x in q[k].get('open', [])]
            f['overlayEvidence'] = {k: q[k].get('label') or q[k].get('evidence') or q[k].get('status')}
    f['ops'] = sorted(set(kinds))
    return f


def middle(msq):
    """first third = n//3 quests, the remaining quests are split in two halves; middle = second part."""
    a = [q for q in msq['quests'] if q['patch'] == '2.0']
    lo = len(a) // 3
    return a[lo:lo + (len(a) - lo) // 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--overlay', action='append', default=[])
    a = ap.parse_args()
    msq = load(os.path.join(a.root, 'data/original-client/catalogue/msq.json'))
    mid = middle(msq)
    base = {q['questId']: (q, 'data/original-client/quests/definitions-e25d.json')
            for q in load(os.path.join(a.root, 'data/original-client/quests/definitions-e25d.json'))['quests']}
    for ov in a.overlay:
        for fn in sorted(os.listdir(ov)):
            if fn.endswith('.json') and fn[:-5].isdigit():
                q = load(os.path.join(ov, fn))
                if 'steps' in q and q.get('questId') == int(fn[:-5]):
                    base[q['questId']] = (q, 'overlay:' + os.path.basename(os.path.normpath(ov)) + '/' + fn)
    pl = {q['questId'] for q in load(os.path.join(a.root, 'data/original-client/quests/playable.json'))['quests']}
    os.makedirs(a.out, exist_ok=True)
    index = []
    for c in mid:
        if c['id'] not in base:
            f = {'schema': SCHEMA, 'lane': 'replay-msq-2', 'questId': c['id'], 'name': c['name'], 'level': c['level'],
                 'order': c['order'], 'status': 'no-definition', 'open': ['no definition in any source']}
        else:
            q, src = base[c['id']]
            f = build_fixture(c, q, src, c['id'] in pl)
            f['status'] = 'steps-listed'
        with open(os.path.join(a.out, '%d.json' % c['id']), 'w', encoding='utf8', newline='\n') as fh:
            json.dump(f, fh, ensure_ascii=False, indent=1, sort_keys=False)
            fh.write('\n')
        index.append({'questId': c['id'], 'order': c['order'], 'name': c['name'], 'level': c['level'],
                      'status': f['status'], 'source': f.get('definitionSource'), 'ops': f.get('ops', []),
                      'steps': len(f.get('steps', [])), 'gates': len(f.get('gates', []))})
    idx = {'schema': 'e28-replay-index/1', 'lane': 'replay-msq-2',
           'selection': 'catalogue msq.json quests with patch == "2.0" in catalogue order (n=%d); '
                        'first third = n//3, middle = next (n-n//3)//2, last = the rest' % len([q for q in msq['quests'] if q['patch'] == '2.0']),
           'orderFirst': mid[0]['order'], 'orderLast': mid[-1]['order'], 'count': len(index), 'quests': index}
    with open(os.path.join(a.out, 'index.json'), 'w', encoding='utf8', newline='\n') as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('wrote', len(index), 'fixtures', mid[0]['order'], '-', mid[-1]['order'])


if __name__ == '__main__':
    main()
