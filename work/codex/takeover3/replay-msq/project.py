"""Pure projection from replay-msq-1/build_msq1.py. No lane code is executed at generation time."""
import json

SCHEMA = 'e28-replay-quest/1'
LIVE = {  # work/e28/live3.md, MEASURED-live
    69393: 'work/e28/live3.md "Addendum: emote at NPC 69393": emote 11 at 1000576 credited (op 994 only on the first emote), '
           'emotes 2/3 credited by the front from CT 500 alone, report at 伊達 not offered by the client (cause OPEN)',
}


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
         'scenes': [p['scene'] for p in (it['playPlan'] or [])], 'headScene': it['headScene'],
         'completesStep': bool(it['completesStep']), 'hasCutscene': bool(it['hasCutscene']),
         'sceneBinding': it['confidence'], 'sceneLabel': label_scene(it['confidence'])}
    if it['playPlan'] is None:
        a['sceneLabel'] = 'OPEN'
        a['sceneCandidates'] = it.get('sceneCandidates')
        a['completesStep'] = False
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
    if typ in ('wait-at-location', 'investigate', 'enter-area') and s.get('areaRows'):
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


def slim(steps):
    # playable.json drops areaRows/targetEobj; compare everything else
    return json.dumps([{k: v for k, v in s.items() if k not in ('areaRows', 'targetEobj')} for s in (steps or [])], sort_keys=True)


def build_fixture(cat, q, src, playable, story=None, play_q=None):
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
    for t in ((story or {}).get('objectives') or {}).get('todos', []):
        for tg in t['targets']:
            if tg['kind'] != 'Aetheryte':
                continue
            tgt = [s for s in out_steps if any(x['index'] == t['index'] for x in s['todos'])]
            if not tgt:
                continue
            ae = [x for x in story['content']['aetherytes'] if x['aetheryteId'] == tg['id']]
            tgt[0]['actions'].append({'op': 'attune-aetheryte', 'aetheryteId': tg['id'], 'territoryId': ae[0]['territoryId'] if ae else None,
                                      'todoIndex': t['index'], 'text': t['text'], 'completesStep': False,
                                      'label': 'data/story/msq/quests/%d.json objectives.todos target kind Aetheryte (local sheet); attune result shape MEASURED-live for id 9 in 66105 (replay-real-host R5)' % q['questId']})
            tgt[0]['actions'][-1]['n'] = len(tgt[0]['actions']) - 1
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
        for a_ in s['actions']:
            if a_['op'] == 'kill' and not a_.get('name'):
                gates.append('step seq %s kill target has no BNpcName in the definition (nameEvidence %s, BNpcBase %s, event-enemy Level row): OPEN, name not invented' % (s['seq'], a_.get('nameEvidence'), a_.get('bnpcBaseId')))
        if s['type'] in ('use-emote',) and not any(a['op'] == 'emote' for a in s['actions']):
            gates.append('step seq %s is use-emote without an emote id: OPEN' % s['seq'])
    f = {'schema': SCHEMA, 'lane': 'replay-msq-1', 'questId': q['questId'], 'name': q['name'], 'level': q['level'],
         'order': cat['order'], 'patch': cat['patch'], 'definitionSource': src, 'playableListed': playable,
         'engineeringOnly': 'derived from decoded scripts and sheets; nothing here was played unless liveEvidence says so',
         'prerequisites': {'previous': q['requirements']['previous'], 'join': q['requirements']['previousJoin'],
                           'categoryName': q['requirements']['categoryName'],
                           'startClassJobId': q['requirements']['startClassJobId'], 'level': q['level']},
         'issuer': npc_ref(q['issuer']), 'receiver': npc_ref(q['receiver']),
         'steps': out_steps,
         'path': [{'seq': s['seq'], 'n': a['n'], 'op': a['op']} for s in out_steps for a in s['actions']
                  if a.get('completesStep') or a['op'] in ('kill', 'quest-battle', 'duty', 'emote', 'enter-area', 'enter-territory', 'attune-aetheryte')],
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
    for k in ('e27', 'e27b'):
        if isinstance(q.get(k), dict):
            f['open'] += [('%s: %s' % (k, x)) for x in q[k].get('open', [])]
            f['overlayEvidence'] = {k: q[k].get('label') or q[k].get('evidence') or q[k].get('status')}
    kinds = [a['op'] for s in out_steps for a in s['actions']]
    f['ops'] = sorted(set(kinds))
    req = q['requirements']
    f['setup'] = {'startBranch': cat.get('startBranch'), 'startClassJobId': req['startClassJobId'], 'categoryName': req['categoryName'],
                  'grantCompleted': req['previous'], 'previousJoin': req['previousJoin'], 'level': q['level'],
                  'questHandlerId': '0x%x' % (0x10000 | (q['questId'] & 0xffff)),
                  'startTerritoryId': q['issuer'].get('territoryId'),
                  'label': 'questHandlerId = 0x10000 | (questId & 0xffff): MEASURED for 66130 = 0x10252 and 66105 = 0x10239 (replay-real-host live_replay_data.py, log3); other ids INFERRED by the same rule. '
                           'Talk/event object ids are spawn instance ids the walker reads from the zone spawn messages (live: NPC 1003987 = object 0x3c9267); they are not in this file.'}
    f['playableStepsMatch'] = (None if play_q is None else
                               slim(play_q.get('steps')) == slim(q.get('steps')))
    return f
