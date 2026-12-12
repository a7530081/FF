"""x-hw-4 inventory: per-quest facts for slice 4 (read-only). Usage: python -I -B -X utf8 inventory.py <repo root> <order.json> <out json>"""
import json, os, sys
from collections import defaultdict
ROOT = os.path.abspath(sys.argv[1]); ORDER = json.load(open(sys.argv[2], encoding='utf-8')); OUT = sys.argv[3]
def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)
SERVED = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}
npcdir = os.path.join(ROOT, 'data', 'original-client', 'npcs')
_np = {}
def npcs(t):
    if t not in _np:
        p = os.path.join(npcdir, '%d.json' % t)
        if os.path.isfile(p):
            d = load(p); _np[t] = ({(n['enpcBaseId'], n['instanceId']) for n in d.get('npcs', [])}, {(n['eobjBaseId'], n['instanceId']) for n in d.get('eobjs', [])})
        else:
            _np[t] = None
    return _np[t]
SM = load(os.path.join(ROOT, 'data', 'story', 'msq', 'scene-map.json'))['quests']
AB = {a['id']: a for a in load(os.path.join(ROOT, 'work', 'codex', 'hw-base', 'abilities', 'quests.json'))}  # CLUE only
out = []
for st, qid in enumerate(ORDER['slice'], start=ORDER['total'] - len(ORDER['slice']) + 1):
    q = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid))
    r = dict(station=st, id=qid, name=q['name'], level=q['requirements']['classJobLevel'], genre=q['journal']['genre'], orderKey=q['scenarioTree']['orderKey'],
             previous=[p['id'] for p in q['requirements']['previousQuests']], join=q['requirements']['previousQuestJoinMeaning'],
             issuer=dict(id=q['issuer']['id'], name=q['issuer']['name'], territory=(q['issuer'].get('placement') or {}).get('territoryId'), level=(q['issuer'].get('placement') or {}).get('levelId')),
             receiver=dict(id=q['target']['id'], name=q['target']['name'], territory=(q['target'].get('placement') or {}).get('territoryId'), level=(q['target'].get('placement') or {}).get('levelId')),
             rewards=dict(gil=q['rewards']['gil'], items=q['rewards']['items'], optionalItems=q['rewards']['optionalItems'], unlocks=q['rewards']['unlocks'], systemReward=q['rewards']['systemReward'], emote=q['rewards']['emote'], action=q['rewards']['action'], instanceContentUnlock=q['rewards']['instanceContentUnlock']))
    # territories: ids with names, and served flag
    terr = {}
    for t in q['territories']:
        terr[t['id']] = t['name']
    steps = defaultdict(list)
    for t in q['objectives']['todos']:
        steps[t['completesSeq']].append(t)
        for d in t['levelDetails']:
            if d and d.get('territoryId'):
                terr.setdefault(d['territoryId'], d.get('territoryName'))
    for p in (q['issuer'].get('placement'), q['target'].get('placement')):
        if p and p.get('territoryId'):
            terr.setdefault(p['territoryId'], p.get('territoryName'))
    r['territories'] = {str(t): dict(name=n, served=npcs(t) is not None) for t, n in sorted(terr.items())}
    stl = []
    for seq in sorted(steps, key=lambda s: (s is None, s)):
        kinds, tg = set(), []
        for t in steps[seq]:
            roles = {(x['kind'], x['role']) for x in t['targets']}
            for x in t['targets']:
                if x['kind'] == 'ENpcResident' and x['role'] == 'target':
                    pl = [d for d in t['levelDetails'] if d and d.get('object') == x['id']]
                    ok = [bool(npcs(d['territoryId']) and (x['id'], d['levelId']) in npcs(d['territoryId'])[0]) for d in pl]
                    tg.append(dict(kind='ENpc', id=x['id'], name=x['name'], placements=[(d['territoryId'], d['levelId']) for d in pl], exact=ok))
                elif x['kind'] == 'EObj' and x['role'] != 'area-target':
                    tg.append(dict(kind='EObj', id=x['id'], name=x['name']))
                elif x['kind'] == 'BNpcBase':
                    tg.append(dict(kind='BNpcBase', id=x['id'], name=x.get('name') or ''))
            if ('BNpcBase', 'enemy') in roles: kinds.add('kill')
            if any(k == 'EObj' and rl != 'area-target' for k, rl in roles): kinds.add('interact-eobj')
            if any(rl == 'area-target' for k, rl in roles) or any(d and d.get('levelType') == 51 for d in t['levelDetails']): kinds.add('area')
            if any(k == 'ENpcResident' and rl == 'target' for k, rl in roles): kinds.add('talk')
            if any(rl == 'standing-by' for k, rl in roles) or t['standingBy']: kinds.add('standby')
        stl.append(dict(seq=seq, kinds=sorted(kinds), todos=[dict(i=t['index'], text=t['text'], qty=t['qty']) for t in steps[seq]], targets=tg))
    r['steps'] = stl
    kinds_flat = {k for s in stl for k in s['kinds']}
    # script facts
    sk = defaultdict(list)
    for s in sc['scenes']:
        for x in s['steps']:
            if x['kind'] in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'log_message', 'system_talk', 'set', 'script_function'):
                sk[x['kind']].append(s['scene'])
    r['scriptKinds'] = {k: sorted(set(v)) for k, v in sk.items()}
    r['cutscenes'] = [dict(instruction=c['instruction'], cutsceneId=c['cutsceneId'], path=c['path']) for c in q['cutscenes']]
    r['instanceContent'] = q['content']['instanceContent']; r['questBattles'] = q['content']['questBattles']
    r['enemies'] = len(q['enemies']); r['eobjDeclared'] = [e['id'] for e in q['scriptEventObjects']]
    m = SM.get(str(qid))
    r['sceneMap'] = dict(complete=m['complete'], basis=m['basis'], unassigned=len(m['unassignedScenes']), noUnassignedContent=m['noUnassignedContent'], steps=[dict(todo=s['todoIndex'], kind=s['kind'], id=s['id'], scenes=s['scenes'], basis=s['basis']) for s in m['steps']]) if m else None
    a = AB.get(qid)
    r['codexDeclared'] = a['declaredOrObserved'] if a else None
    caps = set()
    if 'kill' in kinds_flat: caps.add('event-enemies')
    if 'interact-eobj' in kinds_flat or 'area' in kinds_flat: caps.add('eobj-interact')
    if r['questBattles']: caps.add('quest-battle')
    if r['instanceContent']: caps.add('instance-duty')
    if r['cutscenes']: caps.add('cutscene')
    if 'trade' in sk: caps.add('hand-over')
    r['capabilities'] = sorted(caps)
    r['closed'] = sorted(caps - SERVED)
    out.append(r)
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in out:
    print(r['station'], r['id'], r['name'], 'L%d' % r['level'], 'T', {t: (v['name'], v['served']) for t, v in r['territories'].items()}, '| kinds', [(s['seq'], s['kinds']) for s in r['steps']], '| caps', r['capabilities'], 'closed', r['closed'], '| sm', (r['sceneMap'] or {}).get('complete'), (r['sceneMap'] or {}).get('basis'), '| sk', {k: v for k, v in r['scriptKinds'].items() if k in ('trade','menu','yes_no','yes_no_battle','equip','staff_roll','gimmick','screen_image')})
