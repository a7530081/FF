# Lane job-WAR builder. Read-only on the repo; writes ONLY to --stage (a scratch dir outside the repo).
# usage: python -I -B -X utf8 build_lane.py --repo D:/Download/remake --stage <scratch>/stage
import json, re, sys, argparse, pathlib

ap = argparse.ArgumentParser(); ap.add_argument('--repo', required=True); ap.add_argument('--stage', required=True)
a = ap.parse_args()
R = pathlib.Path(a.repo); S = pathlib.Path(a.stage)
Q = R / 'data/original-client/quests'
def J(p): return json.load(open(p, encoding='utf8'))

CHAIN = [65853, 65854, 65855, 66585, 66586, 66587, 66588, 66589, 66590, 66121, 66655]
PREREQ_EXTERNAL = [66049]            # already in playable.json (not WAR specific); 66219/66220/66221 are its any-of prerequisites
defs = {q['questId']: q for q in J(Q / 'definitions-e25d.json')['quests']}
cls = {q['questId']: q for q in J(Q / 'class-MRD-WAR.json')['quests']}
pl = {q['questId']: q for q in J(Q / 'playable.json')['quests']}
blocked = {b['questId']: b for b in J(Q / 'playable-blocked-e25d.json')['blocked']}
ready = {q['questId']: q for q in J(Q / 'data-ready-e25d.json')['quests']}
kb = {}
for b in J(Q / 'kill-bindings-e25d.json')['bindings']: kb.setdefault(b['questId'], []).append(b)
rt = {}
for r in J(Q / 'range-triggers.json')['rows']: rt.setdefault(r['questId'], []).append(r)
prog = J(R / 'data/original-client/progression/MRD.json')
gated = {g['unlockLink']: g for g in prog['clientGates']['questGated']}
cs = (R / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}', cs)
SERVED = sorted(re.findall(r'"([^"]+)"', m.group(1)))
qb_files = {}
for n in (26, 27, 28, 66, 67):
    qb_files[n] = J(R / f'data/original-client/quest-battles/{n}.json')

def qb_summary(n):
    d = qb_files[n]; en = d['enemies']; lay = en.get('layout', []) if isinstance(en, dict) else []
    names = {}
    for e in lay:
        nm = (e.get('nameCandidate') or {}).get('displayNameTC'); k = (e.get('wave'), nm, e.get('bnpcBaseId'))
        names[k] = names.get(k, 0) + 1
    return {
        'questBattleId': n, 'territoryTypeIds': d['territory']['territoryTypeIds'],
        'timeLimit': d['sheet']['timeLimit'], 'timeLimitUnit': d['sheet']['timeLimitUnit'], 'levelSync': d['sheet']['levelSync'],
        'entry': {'actor': d['entry']['actor'], 'scenes': d['entry']['scenes'], 'confidence': d['entry']['confidence']},
        'enemyLayoutReference': [{'wave': k[0], 'displayNameTC': k[1], 'bnpcBaseId': k[2], 'count': v} for k, v in names.items()],
        'enemyNameLabel': 'REFERENCE only (Sapphire legacy layout; not bound as placement evidence)',
        'winLose': d['winLose'], 'enemyActions': 'none in any local source (owner/schedule/probability UNKNOWN)',
        'label': 'MEASURED data/original-client/quest-battles/%d.json (sheet, layout); INFERRED entry alignment; win/lose are 改編 proposal' % n}

def unfilled_eobj(q):
    out = []
    for s in q['steps']:
        for e in s.get('targetEobj', []):
            if e.get('evidence') == 'unknown' or e.get('position') is None:
                out.append({'seq': s['seq'], 'eobjId': e['eobjId'], 'name': e.get('name'), 'placement': 'none in definition (evidence unknown)'})
    return out

def build(qid):
    d = json.loads(json.dumps(defs[qid])); c = cls[qid]
    caps = sorted(d.get('capabilities') or [])
    missing = sorted(set(caps) - set(SERVED))
    # reward repair: definitions-e25d.json rewards drop action / otherReward / unlockParams that class-MRD-WAR.json (client-sheet) carries
    cr = c['rewards']
    rew = d['rewards']; repaired = []
    for k in ('action', 'otherReward', 'unlocks', 'emote', 'generalActions', 'instanceContentUnlock', 'gcTypeReward'):
        if cr.get(k) not in (None, [], {}) and k not in rew:
            rew[k] = cr[k]; repaired.append(k)
    if c.get('unlockParams'): rew['unlockParams'] = c['unlockParams']; repaired.append('unlockParams')
    for k in ('items', 'optionalItems'):
        if [(i['itemId'], i['count']) for i in cr.get(k, [])] != [(i['itemId'], i['count']) for i in rew.get(k, [])]:
            raise SystemExit('reward item mismatch %s %s' % (qid, k))
    bl = []
    for cap in missing: bl.append({'kind': 'capability', 'id': 'cap:' + cap, 'text': 'capability %s is not in FrontServedCapabilities %s' % (cap, SERVED), 'label': 'MEASURED ClientQuests.cs:105'})
    for g in d.get('gates', []): bl.append({'kind': 'gate', 'id': 'gate', 'text': g, 'label': 'MEASURED definitions-e25d.json gates'})
    ue = unfilled_eobj(d)
    if ue: bl.append({'kind': 'eobj-placement', 'id': 'eobj-placement', 'text': 'EObj target(s) without placement/territory in the definition: ' + ', '.join(str(e['eobjId']) for e in ue), 'items': ue, 'label': 'MEASURED definition targetEobj evidence=unknown (placement lookup is OPEN, not searched in this lane)'})
    act = rew.get('action')
    if act:
        g = gated.get(qid)
        bl.append({'kind': 'reward-action', 'id': 'reward-action', 'text': 'quest grants action %s %s; client refuses it until a quest-completed flag is set client-side, the packet that sets it is UNKNOWN' % (act['id'], act['name']), 'label': 'MEASURED progression/MRD.json clientGates.questGated%s' % (' (agrees)' if g and g['actionId'] == act['id'] else ' (MISSING)')})
    if rew.get('optionalItems'): bl.append({'kind': 'reward-choice', 'id': 'reward-choice', 'text': 'optional reward set (choose one, %d candidates): choice window not served' % len(rew['optionalItems']), 'label': 'OPEN (no reward-choice capability in ClientQuests.cs / event_flow.py)'})
    if rew.get('otherReward'): bl.append({'kind': 'job-unlock', 'id': 'job-unlock', 'text': 'otherReward %s (%s) + unlockParams UNLOCK_IMAGE_JOBCHANGE; no server handler for Quest.OtherReward / job change found (grep src, work/original-client-run)' % (rew['otherReward']['id'], rew['otherReward']['name']), 'label': 'MEASURED client-sheet reward; INFERRED absence of handler'})
    if d.get('instances'): bl.append({'kind': 'instance', 'id': 'instance-duty', 'text': 'duty steps (instance-entry) in territory %s' % ', '.join('%s(%s)' % (i['name'], i['cfcId']) for i in d['instances']), 'label': 'MEASURED definition instances'})
    qbs = [qb_summary(b['questBattleId']) for b in d.get('questBattles', [])]
    if qbs: bl.append({'kind': 'quest-battle', 'id': 'quest-battle', 'text': 'quest battle %s: entry only by order alone, enemy names reference-only, no win/lose or enemy-action source (改編 proposal)' % ','.join(str(b['questBattleId']) for b in qbs), 'label': 'MEASURED quest-battles/*.json'})
    d['e27JobWar'] = {
        'schema': 'e27-job-WAR-definition/1', 'closed': True,
        'note': 'Disabled lane proposal. Same step shape as definitions-e25d.json; never load as a playable catalog. Closed because blockers[] is non-empty.',
        'basedOn': 'data/original-client/quests/definitions-e25d.json (questId %d) + class-MRD-WAR.json rewards' % qid,
        'jobPhase': [m['phase'] for m in c['memberships'] if m['group'] == 'class'][0],
        'capabilitiesNeeded': caps, 'capabilitiesServedNow': sorted(set(caps) & set(SERVED)), 'capabilitiesMissing': missing,
        'rewardFieldsRepairedFromClassJson': repaired,
        'blockers': bl,
        'questBattleSummaries': qbs,
        'dataReady': ready.get(qid, {}).get('eventEnemyGroups'),
        'killBindings': [{k: b[k] for k in ('seq', 'bnpcBaseId', 'bnpcNameId', 'name', 'tier', 'label')} for b in kb.get(qid, [])],
        'rangeTriggerRows': [{k: r.get(k) for k in ('seq', 'levelRow', 'territory', 'centre', 'levelRadius', 'shape', 'gateClass', 'serverEffect')} for r in rt.get(qid, [])],
        'inPlayableJson': qid in pl, 'inBlockedE25d': qid in blocked,
    }
    return d

out = S / 'data/original-client/quests/e27-job-WAR'; out.mkdir(parents=True, exist_ok=True)
inv = []
for qid in CHAIN:
    d = build(qid)
    (out / f'{qid}.json').write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    e = d['e27JobWar']; c = cls[qid]
    inv.append({'questId': qid, 'name': d['name'], 'nativeId': d['nativeId'], 'level': d['level'], 'phase': e['jobPhase'],
                'previous': d['requirements']['previous'], 'previousJoin': d['requirements']['previousJoin'],
                'issuer': {k: d['issuer'][k] for k in ('enpcBaseId', 'name', 'territoryId')}, 'receiver': {k: d['receiver'][k] for k in ('enpcBaseId', 'name', 'territoryId')},
                'steps': [{'seq': s['seq'], 'type': s['type'], 'todos': [t['text'] for t in s['todos']], 'npcs': [n['name'] for n in s.get('targetEnpc', [])],
                           'kills': [k.get('name') for k in s['kills']], 'eobj': [(x['eobjId'], x.get('name')) for x in s.get('targetEobj', [])]} for s in d['steps']],
                'questBattles': [b['questBattleId'] for b in e['questBattleSummaries']],
                'rewards': {'gil': d['rewards']['gil'], 'items': d['rewards']['items'], 'optionalItems': d['rewards']['optionalItems'], 'action': d['rewards'].get('action'), 'otherReward': d['rewards'].get('otherReward'), 'unlockParams': d['rewards'].get('unlockParams', []), 'expFactor': d['rewards']['expFactor'], 'expAmount': None},
                'capabilitiesNeeded': e['capabilitiesNeeded'], 'capabilitiesMissing': e['capabilitiesMissing'], 'blockerKinds': sorted({b['id'] for b in e['blockers']}), 'blockerCount': len(e['blockers']), 'file': f'{qid}.json'})

ext = []
for qid in PREREQ_EXTERNAL + [66219, 66220, 66221]:
    p = pl[qid]
    ext.append({'questId': qid, 'name': p['name'], 'level': p['level'], 'previous': p['requirements']['previous'], 'previousJoin': p['requirements']['previousJoin'], 'inPlayableJson': True, 'capabilities': p.get('capabilities', []), 'note': 'prerequisite outside the WAR chain; already registered, no file written here'})
(out / 'inventory.json').write_text(json.dumps({
    'schema': 'e27-job-WAR-inventory/1', 'lane': 'job-WAR', 
    'servedCapabilities': SERVED, 'chainOrder': CHAIN, 'externalPrerequisites': ext, 'quests': inv,
    'jobActionsFromQuests': [{'questId': k, 'actionId': v['actionId'], 'name': v['name'], 'level': v['level']} for k, v in sorted(gated.items())],
    'labels': {'MEASURED': 'file/sheet row read', 'INFERRED': 'derived', 'OPEN': 'unknown'}}, ensure_ascii=False, indent=1) + '\n', encoding='utf8')

# register.json: inert until the integrator merges. playableAdds is empty because every chain quest needs a capability the front does not serve.
need = {}
for q in inv:
    for c in q['capabilitiesMissing']: need.setdefault(c, []).append(q['questId'])
only_served = [q['questId'] for q in inv if not q['capabilitiesMissing'] and q['blockerCount'] == 0]
(out / 'register.json').write_text(json.dumps({
    'schema': 'e27-lane-register/1', 'lane': 'job-WAR', 'enabled': False,
    'note': 'Inert. playableAdds lists quests whose definition file may be merged into playable.json once every listed blocker is cleared; today it is empty by measurement.',
    'definitionDir': 'data/original-client/quests/e27-job-WAR', 'playableAdds': only_served,
    'onlyServedCapabilitiesNow': only_served,
    'waitingForCapability': {k: sorted(v) for k, v in sorted(need.items())},
    'allClosed': [q['questId'] for q in inv if q['blockerCount'] > 0],
    'needsNoCapabilityButHasBlockers': [q['questId'] for q in inv if not q['capabilitiesMissing'] and q['blockerCount'] > 0]}, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
print('wrote', len(CHAIN), 'defs; served', SERVED, 'only_served', only_served, 'need', {k: len(v) for k, v in need.items()})
