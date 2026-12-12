"""E27 lane x-shb-1: build the lane data for Shadowbringers main story slice 1 of 4 (read-only on the repo).
Usage: python -I -B -X utf8 build_xshb1.py <repo root> <output root>
Reads: Quest/ScenarioTree/ENpcResident sheets (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd), tools/story/tc-layout.json,
data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/msq/scene-map.json, data/territories/served-index.json,
data/original-client/npcs/*.json, src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities line), git HEAD hash.
work/codex/shb-base (routes/main.json, quest-status.json) is used as a CLUE only (order cross-check, ability labels; never as a value source).
Writes <out>/data/original-client/quests/e27-x-shb-1/{inventory.json,register.json,<id>.json} and <out>/inventory.md, <out>/territories.md."""
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
LANE = 'e27-x-shb-1'
DST = os.path.join(OUT, 'data', 'original-client', 'quests', LANE)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
import _msq_schema as sheets  # noqa: E402
EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
SLICE_NO, SLICES = 1, 4


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, encoding='utf-8', check=True).stdout.strip()


# ---- 1. order and slice straight from the sheets ----------------------------------------------------------------------------------------
layout = load(os.path.join(ROOT, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
tree = sheets.read(EXD, 'ScenarioTree', want={'Column0', 'Column6'})
genre = sheets.read(EXD, 'JournalGenre', want={'Column3'})
enpc = sheets.read(EXD, 'ENpcResident', want={'Column0'})
tterr = sheets.read(EXD, 'TerritoryType', want={'Column0', 'Column1', 'Column5'})
place = sheets.read(EXD, 'PlaceName', want={'Column0'})
cfc = sheets.read(EXD, 'ContentFinderCondition', want={'Column1', 'Column3', 'Column43'})
qbs = sheets.read(EXD, 'QuestBattle', want={'Column0'})
assert not sheets.MISSING_PAGES
src = [i for i in tree if i in quest and quest[i]['Expansion'] == 3 and quest[i]['JournalGenre'] in (8, 9, 10)]
src.sort(key=lambda i: (tree[i]['Column6'], i))
N = len(src)
base, extra = divmod(N, SLICES)
sizes = [base + (1 if k < extra else 0) for k in range(SLICES)]
start = sum(sizes[:SLICE_NO - 1])
SLICE = src[start:start + sizes[SLICE_NO - 1]]
POS = {q: start + k + 1 for k, q in enumerate(SLICE)}   # 1-based position in the 157-quest order
PREV_SLICE_LAST = src[start - 1] if start else None   # slice 1: the chain enters from the previous expansion (PreviousQuest of the first quest)

SM = load(os.path.join(ROOT, 'data', 'story', 'msq', 'scene-map.json'))['quests']
SERVED_INDEX = load(os.path.join(ROOT, 'data', 'territories', 'served-index.json'))['territories']
BYID = {}
for k, v in SERVED_INDEX.items():
    BYID[v['territoryId']] = dict(bg=k, **v)
_cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
SERVED = set(re.findall(r'"([^"]+)"', next(l for l in _cs.splitlines() if ' FrontServedCapabilities = ' in l)))
assert SERVED == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}, SERVED
_cp = os.path.join(ROOT, 'work', 'codex', 'shb-base', 'quest-status.json')
CLUE = {a['id']: a for a in load(_cp)} if os.path.isfile(_cp) else {}
_cr = os.path.join(ROOT, 'work', 'codex', 'shb-base', 'routes', 'main.json')
CODEX_ORDER_SAME = ([x['id'] for x in load(_cr)] == src) if os.path.isfile(_cr) else None
_cd = os.path.join(ROOT, 'work', 'codex', 'shb-base')
CODEX_FOLDERS = sorted(d for d in os.listdir(_cd) if re.match(r'\d{5}-', d)) if os.path.isdir(_cd) else []
ORDER_INDEX = {q: k for k, q in enumerate(src)}

_np = {}


def npcs(t):
    if t not in _np:
        p = os.path.join(ROOT, 'data', 'original-client', 'npcs', '%d.json' % t)
        if os.path.isfile(p):
            d = load(p)
            _np[t] = ({(n['enpcBaseId'], n['instanceId']) for n in d.get('npcs', [])}, {(n['eobjBaseId'], n['instanceId']) for n in d.get('eobjs', [])})
        else:
            _np[t] = None
    return _np[t]


def terr_row(t):
    r = tterr[t]
    a = BYID.get(t) or {}
    return dict(id=t, bg=r['Column0'], bgPath=r['Column1'], placeNameId=r['Column5'], placeName=place.get(r['Column5'], {}).get('Column0') or None,
                npcData=npcs(t) is not None, authorityServed=a.get('served'), authorityCanonicalRow=bool(a))


# ---- 2. per quest inventory -------------------------------------------------------------------------------------------------------------
inv, terrs = [], {}
for qid in SLICE:
    p = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid))
    qs = quest[qid]
    # direct checks against the sheet (MEASURED)
    assert p['name'] == qs['Name'], qid
    assert p['requirements']['classJobLevel'] == qs['ClassJobLevel.0'], qid
    assert [x['id'] for x in p['requirements']['previousQuests']] == [qs['PreviousQuest.%d' % j] for j in range(3) if qs['PreviousQuest.%d' % j]], qid
    assert p['scenarioTree']['orderKey'] == tree[qid]['Column6'], qid
    assert p['issuer']['kind'] != 'ENpcResident' or p['issuer']['name'] == enpc[p['issuer']['id']]['Column0'], qid
    assert p['target']['kind'] != 'ENpcResident' or p['target']['name'] == enpc[p['target']['id']]['Column0'], qid
    r = dict(position=POS[qid], id=qid, name=p['name'], nativeId=p['nativeId'], level=p['requirements']['classJobLevel'], journal=genre[qs['JournalGenre']]['Column3'],
             orderKey=tree[qid]['Column6'], previous=[x['id'] for x in p['requirements']['previousQuests']], previousJoin=p['requirements']['previousQuestJoinMeaning'])

    def place_of(x):
        pl = x.get('placement') or {}
        t = pl.get('territoryId')
        ex = bool(t and npcs(t) and (x['id'], pl.get('levelId')) in npcs(t)[0])
        return dict(id=x['id'], name=x['name'], territory=t, levelRow=pl.get('levelId'), position=pl.get('position'), exactInstance=ex)
    r['issuer'], r['receiver'] = place_of(p['issuer']), place_of(p['target'])
    r['previousJoinSheet'] = qs['PreviousQuestJoin']
    r['previousOutsideExpansion'] = [x for x in r['previous'] if x not in ORDER_INDEX]
    assert all(ORDER_INDEX[x] < ORDER_INDEX[qid] for x in r['previous'] if x in ORDER_INDEX), qid
    r['previousIsImmediatelyBefore'] = r['previous'] == [src[ORDER_INDEX[qid] - 1]] if ORDER_INDEX[qid] else False
    steps = defaultdict(list)
    for t in p['objectives']['todos']:
        steps[t['completesSeq']].append(t)
    stl = []
    for seq in sorted(steps):
        kinds, tg = set(), []
        for t in steps[seq]:
            roles = {(x['kind'], x['role']) for x in t['targets']}
            for x in t['targets']:
                pls = [d for d in t['levelDetails'] if d and d.get('object') == x['id']]
                if x['kind'] == 'ENpcResident' and x['role'] == 'target':
                    tg.append(dict(kind='ENpc', id=x['id'], name=x['name'],
                                   placements=[dict(territory=d['territoryId'], levelRow=d['levelId'], position=d['position'],
                                                    exactInstance=bool(npcs(d['territoryId']) and (x['id'], d['levelId']) in npcs(d['territoryId'])[0])) for d in pls]))
                elif x['kind'] == 'EObj' and x['role'] != 'area-target':
                    tg.append(dict(kind='EObj', id=x['id'], name=x['name'], placements=[dict(territory=d['territoryId'], levelRow=d['levelId']) for d in pls]))
                elif x['kind'] == 'BNpcBase':
                    tg.append(dict(kind='BNpcBase', id=x['id'], role=x['role'], bnpcName=x.get('bnpcName'), bnpcNameBasis=x.get('bnpcNameBasis'),
                                   bnpcNameCandidateCount=len(x.get('bnpcNameCandidates') or []),
                                   nameStatus='OPEN: base id only, no BNpcName bound (never read a BNpcBase id as a BNpcName)'))
            if ('BNpcBase', 'enemy') in roles:
                kinds.add('kill')
            if ('BNpcBase', 'enemy-target') in roles:
                kinds.add('enemy-target')   # BNpcBase listener on the ToDo itself (capture / attune / gather from an enemy): event-enemies, OPEN
            if any(k == 'EObj' and rl != 'area-target' for k, rl in roles):
                kinds.add('interact-eobj')
            if any(rl == 'area-target' for k, rl in roles) or any(d and d.get('levelType') == 51 for d in t['levelDetails']):
                kinds.add('area')
            if any(k == 'ENpcResident' and rl == 'target' for k, rl in roles):
                kinds.add('talk')
            if t['standingBy']:
                kinds.add('standby')
            for d in t['levelDetails']:
                if d and d.get('territoryId'):
                    terrs.setdefault(d['territoryId'], set()).add(qid)
        stl.append(dict(seq=seq, kinds=sorted(kinds), todos=[dict(index=t['index'], text=t['text'], qty=t['qty']) for t in steps[seq]], targets=tg))
    r['steps'] = stl
    for x in (p['issuer'], p['target']):
        if (x.get('placement') or {}).get('territoryId'):
            terrs.setdefault(x['placement']['territoryId'], set()).add(qid)
    for t in p['territories']:
        terrs.setdefault(t['id'], set()).add(qid)
    for t in p['content']['territoryParams']:
        terrs.setdefault(t['territoryId'], set()).add(qid)
    for pr in p['content']['popRanges']:
        t = (pr.get('levelRow') or {}).get('territoryId')
        if t:
            terrs.setdefault(t, set()).add(qid)
    r['territories'] = sorted(t for t in terrs if qid in terrs[t])
    r['scriptActors'] = [dict(id=a['id'], name=a['name']) for a in p['scriptActors']]
    kinds_flat = {k for s in stl for k in s['kinds']}
    sk = defaultdict(list)
    for s in sc['scenes']:
        for x in s['steps']:
            if x['kind'] in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'log_message',
                             'system_talk', 'set', 'script_function', 'move', 'spawn', 'despawn'):
                sk[x['kind']].append(s['scene'])
    r['scriptKinds'] = {k: sorted(set(v)) for k, v in sorted(sk.items())}
    r['cutscenes'] = [dict(instruction=c['instruction'], cutsceneId=c['cutsceneId']) for c in p['cutscenes']]
    r['instanceContent'] = p['content']['instanceContent']
    r['questBattles'] = p['content']['questBattles']
    for ic in r['instanceContent']:
        row = cfc[ic['cfcId']]
        assert (row['Column43'], row['Column1'], row['Column3']) == (ic['name'], ic['territoryId'], ic['instanceContentId']), (qid, ic)
        ic['dutyDataFile'] = os.path.isfile(os.path.join(ROOT, 'data', 'original-client', 'duties', 'cfc-%d.json' % ic['cfcId']))
        ic['bossName'] = 'OPEN (no BNpcName bound; InstanceContent boss column not trusted, xrev-漆黑-a C1/C2)'
    for qb in r['questBattles']:
        assert qbs[qb['questBattleId']]['Column0'] == qid, (qid, qb)
        qb['questBattleDataFile'] = os.path.isfile(os.path.join(ROOT, 'data', 'original-client', 'quest-battles', '%d.json' % qb['questBattleId']))
    r['enemies'] = len(p['enemies'])
    r['eobjDeclared'] = [dict(id=e['id'], name=e.get('name')) for e in p['scriptEventObjects']]
    r['itemsUsed'] = [dict(instruction=i['instruction'], eventItemId=i['eventItemId'], name=i['name']) for i in p['itemsUsed']]
    r['popRanges'] = len(p['content']['popRanges'])
    r['rewards'] = dict(gil=p['rewards']['gil'], expFactor=p['rewards']['expFactor'], items=p['rewards']['items'], optionalItems=p['rewards']['optionalItems'],
                        unlocks=p['rewards']['unlocks'], systemReward=p['rewards']['systemReward'], emote=p['rewards']['emote'], action=p['rewards']['action'],
                        instanceContentUnlock=p['rewards']['instanceContentUnlock'])
    m = SM.get(str(qid))
    r['sceneMap'] = dict(complete=m['complete'], basis=m['basis'], acceptScenes=m['accept']['scenes'], turnInScene=m['turnIn']['scene'],
                         unassignedScenes=m['unassignedScenes'],
                         steps=[dict(todoIndex=s['todoIndex'], kind=s['kind'], id=s['id'], name=s['name'], scenes=s['scenes'], basis=s['basis']) for s in m['steps']])
    c = CLUE.get(qid)
    r['clueCodex'] = dict(status=c.get('status'), abilities=c.get('abilities'), duties=c.get('duties'),
                          folders=['work/codex/shb-base/' + d for d in CODEX_FOLDERS if d.startswith('%d-' % qid)]) if c else None
    caps = set()
    if 'kill' in kinds_flat or 'enemy-target' in kinds_flat:
        caps.add('event-enemies')
    if 'interact-eobj' in kinds_flat or 'area' in kinds_flat:
        caps.add('eobj-interact')
    if any('情感動作' in t['text'] for s_ in stl for t in s_['todos']):
        caps.add('emote')       # ToDo text names an emote objective (client sheet text); emote is not a served capability
    if r['questBattles']:
        caps.add('quest-battle')
    if r['instanceContent']:
        caps.add('instance-duty')
    if r['cutscenes']:
        caps.add('cutscene')
    if 'trade' in sk:
        caps.add('hand-over')
    r['capabilities'] = sorted(caps)
    r['closedCapabilities'] = sorted(caps - SERVED)
    inv.append(r)

TERR = {t: terr_row(t) for t in sorted(terrs)}
for r in inv:
    r['unservedTerritories'] = [t for t in r['territories'] if not TERR[t]['npcData']]
    blockers, kinds = [], []
    if r['unservedTerritories']:
        blockers.append('territory without NPC data in data/original-client/npcs: ' + ', '.join('%d %s' % (t, TERR[t]['placeName']) for t in r['unservedTerritories']))
        kinds.append('territory-not-served')
    if r['closedCapabilities']:
        blockers.append('closed capability: ' + ', '.join(r['closedCapabilities']))
        kinds.append('unserved-capability')
    for qb in r['questBattles']:
        blockers.append('quest battle %s' % json.dumps(qb, ensure_ascii=False))
    for ic in r['instanceContent']:
        blockers.append('instance content %s' % json.dumps(ic, ensure_ascii=False))
    bad = [(s['seq'], t['name'], pl['territory']) for s in r['steps'] for t in s['targets'] if t['kind'] == 'ENpc' for pl in t['placements'] if not pl['exactInstance']]
    if not r['unservedTerritories'] and bad:
        blockers.append('target placements without an exact base+instance in the NPC data: %s' % bad)
        kinds.append('placement-not-exact')
    if not r['sceneMap']['complete']:
        un = [(s['name'], s['todoIndex']) for s in r['sceneMap']['steps'] if not s['scenes']]
        blockers.append('scene dispatch not determined by data/story/msq/scene-map.json (complete=false; steps with no scene: %s; %d unassigned scenes)' % (un, len(r['sceneMap']['unassignedScenes'])))
        kinds.append('scene-dispatch-open')
    elif r['sceneMap']['basis'] == 'inferred-order':
        blockers.append('scene dispatch only inferred-order in scene-map.json')
        kinds.append('scene-dispatch-inferred')
    r['blockers'], r['blockerKinds'] = blockers, sorted(set(kinds))
    r['registrable'] = not blockers

# ---- 3. candidate definition drafts: only-served-capability quests (served territories, no QB/duty, closed caps none) ---------------------------
cands = [r for r in inv if not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']]   # capability-clean; territory/dispatch stay blockers
registered = [r for r in inv if r['registrable']]


def draft(r):
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % r['id']))
    scenes = {}
    for s in sc['scenes']:
        keys = sorted({x['speakerKey'] for x in s['steps'] if x['kind'] == 'talk' and x.get('speakerKey')})
        kinds = sorted({x['kind'] for x in s['steps'] if x['kind'] in ('cutscene', 'trade', 'yes_no', 'menu', 'quest_offer', 'quest_accepted', 'quest_reward', 'quest_completed', 'script_function', 'spawn')})
        cuts = sorted({c for x in s['steps'] if x['kind'] == 'cutscene' for c in x.get('cutsceneIds', [])})
        scenes[str(s['scene'])] = dict(speakerKeys=keys, kinds=kinds, cutsceneIds=cuts)
    speakers = {k: dict(name=v.get('name'), basis=v.get('basis'), candidates=v.get('candidates')) for k, v in sc['speakers'].items()}
    return dict(
        schema='e27-x-shb-1-definition-draft/1', registered=False, enabled=False,
        territories=r['territories'], unservedTerritories=r['unservedTerritories'],
        note='Draft only (needs only served capabilities). Not a playable-catalog entry and not in the definitions-e25d schema. Blocked by e27.blockers: '
             'territories without NPC data, and (except where scene-map.json is complete with a non-inferred basis) scene dispatch, which is not in the client scripts. Do not load.',
        questId=r['id'], name=r['name'], nativeId=r['nativeId'], level=r['level'], journal=r['journal'], previous=r['previous'], previousJoin=r['previousJoin'],
        issuer=r['issuer'], receiver=r['receiver'], steps=r['steps'], capabilities=r['capabilities'], cutscenes=r['cutscenes'], itemsUsed=r['itemsUsed'],
        rewards=r['rewards'], sceneMap=r['sceneMap'], scenes=scenes, speakers=speakers, scriptKinds=r['scriptKinds'],
        e27=dict(blockers=r['blockers'], blockerKinds=r['blockerKinds']))


drafts = {r['id']: draft(r) for r in cands}
for qid, d in drafts.items():
    dump(d, os.path.join(DST, '%d.json' % qid))

head = git('rev-parse', '--short', 'HEAD')
reg = dict(
    schema='e27-x-shb-1-register/1', lane='x-shb-1', head=head, registered=False, enabled=False, live=False,
    note='Inert data. Nothing reads data/original-client/quests/e27-x-shb-1. A quest is listed in quests[] only when every territory has NPC data, every capability is served and '
         'scene-map.json says complete=true with a non-inferred basis.',
    slice=dict(of=SLICES, number=SLICE_NO, sizes=sizes, total=N, firstPosition=POS[SLICE[0]], lastPosition=POS[SLICE[-1]], ids=SLICE, previousSliceLast=PREV_SLICE_LAST,
               enteredFrom=quest[SLICE[0]]['PreviousQuest.0'], nextSliceFirst=src[start + len(SLICE)] if start + len(SLICE) < N else None,
               codexRouteOrderIdentical=CODEX_ORDER_SAME,
               branches=[dict(id=r['id'], previous=r['previous'], joinSheet=r['previousJoinSheet']) for r in inv if not r['previousIsImmediatelyBefore']],
               order='Quest rows with Expansion=3 and JournalGenre 8/9/10 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id)'),
    servedCapabilities=sorted(SERVED),
    quests=[r['id'] for r in registered],
    draftsOnly=[r['id'] for r in cands],
    onlyTerritoryBlocked=[dict(id=r['id'], name=r['name'], territories=r['unservedTerritories']) for r in inv if r['blockerKinds'] == ['territory-not-served']],
    notRegistered=[dict(id=r['id'], name=r['name'], blockerKinds=r['blockerKinds'], blockers=r['blockers']) for r in inv if not r['registrable']],
    territories=[dict(TERR[t], quests=sorted(terrs[t])) for t in sorted(terrs)],
)
dump(reg, os.path.join(DST, 'register.json'))
dump(dict(schema='e27-x-shb-1-inventory/1', head=head, slice=dict(ids=SLICE, sizes=sizes, total=N), quests=inv), os.path.join(DST, 'inventory.json'))

# ---- 4. markdown tables (pasted into STATUS.md) ------------------------------------------------------------------------------------------
L = ['| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |',
     '|---|---|---|---|---|---|---|---|---|---|---|---|']
for r in inv:
    tg = []
    for s in r['steps']:
        for t in s['targets']:
            tg.append(t['name'] if t['kind'] == 'ENpc' else '%s(%s %d)' % (t.get('name') or '', t['kind'], t['id']))
    sm = r['sceneMap']
    dq = ['QB %s' % (q.get('questBattleId', q) if isinstance(q, dict) else q) for q in r['questBattles']] + \
         ['IC %s' % (i.get('instanceContentId', i) if isinstance(i, dict) else i) for i in r['instanceContent']]
    L.append('| %d | %d | %s | %d | %s | %s -> %s; %s | %s | %s | %s (%s) | %s | %s/%s | %s |' % (
        r['position'], r['id'], r['name'], r['level'], ','.join(map(str, r['previous'])), r['issuer']['name'], r['receiver']['name'], ' / '.join(tg) or '-',
        ','.join('%d%s' % (t, '' if TERR[t]['npcData'] else '*') for t in r['territories']),
        ' '.join('%d:%s' % (s['seq'], '+'.join(s['kinds']) or '?') for s in r['steps']),
        ','.join(r['capabilities']) or '-', ','.join(r['closedCapabilities']) or 'none', '; '.join(dq) or '-',
        'complete' if sm['complete'] else 'open', sm['basis'] or '-', ','.join(r['blockerKinds']) or 'none'))
open(os.path.join(OUT, 'inventory.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
T = ['| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |', '|---|---|---|---|---|---|']
for t in sorted(terrs):
    x = TERR[t]
    T.append('| %d | %s | %s | %s | %s | %s |' % (t, x['bg'], x['placeName'], 'yes' if x['npcData'] else 'NO', x['authorityServed'], ','.join(map(str, sorted(terrs[t])))))
open(os.path.join(OUT, 'territories.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(T) + '\n')
print('slice', len(SLICE), 'registered', [r['id'] for r in registered], 'drafts', [r['id'] for r in cands])
