"""E27 lane c5-shb-jobs builder (read-only on the repo): Shadowbringers job quests (Quest.Expansion == 3 in a job genre) and the abilities
each job gains in the Shadowbringers level range, from local data only.

Usage: python -I -B -X utf8 build_c5_shb_jobs.py <repo root> <output root>
Writes <out>/data/original-client/quests/e27-shb-jobs/{<id>.json, register.json, inventory.json}
       <out>/data/original-client/e27-shb-abilities/{<ABBR>.json, index.json}
       <out>/inventory.md, <out>/abilities.md (tables pasted into STATUS.md; not part of the patch)
Reads: Quest/ENpcResident/TerritoryType/PlaceName/ClassJob/Action/Trait/ActionCategory sheets (read-only TC export), tools/story/tc-layout.json,
data/story/jobquests/*.json, data/story/quests/quests/<id>.json, data/jobs/generated/<abbr>/{actions,traits}.json, data/jobs/curated/*,
data/jobs/spec-rotations/*, data/original-client/quests/playable.json, data/original-client/npcs/*.json, data/territories/served-index.json,
src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities, ClassJobIds), git HEAD.
Codex material (work/codex/*) is a clue only: it is not read for any value written here."""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
QDST = os.path.join(OUT, 'data', 'original-client', 'quests', 'e27-shb-jobs')
ADST = os.path.join(OUT, 'data', 'original-client', 'e27-shb-abilities')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
import _msq_schema as sheets  # noqa: E402
from local_excel import read_sheet  # noqa: E402

EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
SCH = Path(ROOT) / 'tools' / 'job_audit' / 'schemas'
EXPANSION = 3          # Quest.Expansion value of the Shadowbringers rows (MEASURED: GNB/DNC chains and the 15 capstones all carry 3)
LV_LO, LV_HI = 71, 80  # ability range of the expansion for jobs that already exist (the previous cap is 70)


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


# ---- sheets -------------------------------------------------------------------------------------------------------------------------------
layout = load(os.path.join(ROOT, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
enpc = sheets.read(EXD, 'ENpcResident', want={'Column0'})
tterr = sheets.read(EXD, 'TerritoryType', want={'Column0', 'Column1', 'Column5'})
place = sheets.read(EXD, 'PlaceName', want={'Column0'})
QBSHEET = sheets.read(EXD, 'QuestBattle', want={'Column0'})   # Column0 = linked Quest id (MEASURED: row 194 -> 68802)
assert not sheets.MISSING_PAGES
CJ = read_sheet(EXD, 'ClassJob', SCH).rows           # Column0 name, Column1 abbreviation, Column5 soul crystal item, Column6 unlock quest
ACT = read_sheet(EXD, 'Action', SCH).rows
TRAIT = read_sheet(EXD, 'Trait', SCH).rows
ACAT = read_sheet(EXD, 'ActionCategory', SCH).rows
ABBR2ID = {r['Column1']: i for i, r in CJ.items() if r['Column1']}
PLAYER_ACTION_NAMES = {}
for _i, _a in ACT.items():
    if _a['Name'] and _a['IsPlayerAction'] and len(_a['Name']) >= 2:
        PLAYER_ACTION_NAMES.setdefault(_a['Name'], set()).add(_i)

SERVED_INDEX = load(os.path.join(ROOT, 'data', 'territories', 'served-index.json'))['territories']
BYID = {v['territoryId']: dict(bg=k, **v) for k, v in SERVED_INDEX.items()}
_cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
SERVED = set(re.findall(r'"([^"]+)"', next(l for l in _cs.splitlines() if ' FrontServedCapabilities = ' in l)))
assert SERVED == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}, SERVED
_m = re.search(r'ClassJobIds = new Dictionary<string, int>\s*\{(.*?)\};', _cs, re.S)
CLASSJOBIDS = {k: int(v) for k, v in re.findall(r'\["([A-Z]+)"\]\s*=\s*(\d+)', _m.group(1))}
PLAYABLE = {q['questId']: q for q in load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json'))['quests']}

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
    return dict(id=t, bg=r['Column0'], placeNameId=r['Column5'], placeName=place.get(r['Column5'], {}).get('Column0') or None,
                npcData=npcs(t) is not None, authorityServed=a.get('served'), authorityCanonicalRow=bool(a))


def reachable(qid, memo=None):
    """Mirror of QuestCatalog.Reachable on playable.json (aliases ignored): listed, every capability served, previous quests reachable."""
    memo = {} if memo is None else memo
    if qid in memo:
        return memo[qid]
    memo[qid] = False
    q = PLAYABLE.get(qid)
    if q is None or set(q.get('capabilities') or []) - SERVED:
        return False
    prev = (q.get('requirements') or {}).get('previous') or []
    join = (q.get('requirements') or {}).get('previousJoin') or 'all'
    ok = not prev or (any(reachable(p, memo) for p in prev) if join == 'any' else all(reachable(p, memo) for p in prev))
    memo[qid] = ok
    return ok


# ---- 1. quests -----------------------------------------------------------------------------------------------------------------------------
chains = {}
for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'story', 'jobquests', '*.json'))):
    if f.endswith('index.json'):
        continue
    d = load(f)
    chains[d['classJob']['abbr']] = d
SCENEMAP = load(os.path.join(ROOT, 'data', 'story', 'quests', 'scene-map.json'))['quests']
ENEMYB = load(os.path.join(ROOT, 'data', 'story', 'quests', 'enemy-bindings.json'))['quests']
JGENRE = sheets.read(EXD, 'JournalGenre', want={'Column3'})
ROLE_GENRES = {214: 'ROLE-TANK', 215: 'ROLE-HEALER', 216: 'ROLE-MELEE', 217: 'ROLE-CASTER'}   # Quest.JournalGenre of the Shadowbringers role quests (MEASURED)
SEL = []   # (job key, chain entry or None)
for ab, d in sorted(chains.items()):
    for c in d['chain']:
        if quest[c['id']]['Expansion'] == EXPANSION:
            SEL.append((ab, c))
for qid_, q_ in sorted(quest.items()):
    if q_['Expansion'] == EXPANSION and q_['JournalGenre'] in ROLE_GENRES:
        SEL.append((ROLE_GENRES[q_['JournalGenre']], None))
SEL = [(ab, c if c is not None else {'id': None}) for ab, c in SEL]
_roles = sorted(i for i, q_ in quest.items() if q_['Expansion'] == EXPANSION and q_['JournalGenre'] in ROLE_GENRES)
_ri = iter(_roles)
SEL = [(ab, c if c['id'] is not None else {'id': next(_ri), 'role': True}) for ab, c in SEL]
SEL.sort(key=lambda x: (x[0].startswith('ROLE'), x[0] not in ('GNB', 'DNC'), x[0], x[1].get('order', 0), x[1]['id']))
assert len({c['id'] for _, c in SEL}) == len(SEL)


def synth_entry(qid, p):
    """Role quests have no data/story/jobquests chain: the same fields from the per-quest projection."""
    prevs = [dict(id=x['id'], name=x['name'], inChain=False, isMsq=False) for x in p['requirements']['previousQuests']]
    return dict(id=qid, name=p['name'], level=p['requirements']['classJobLevel'], genre=JGENRE[quest[qid]['JournalGenre']]['Column3'], order=None, phase='role',
                previousQuests=prevs, questBattles=p['content']['questBattles'], cutscenes=p['cutscenes'], unlocks=dict(actions=[], traits=[], job=None, source='Quest reward column only'),
                runnable=None)


inv, terrs, outside = [], {}, {}
for ab, c in SEL:
    qid = c['id']
    p = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    if c.get('role'):
        c = synth_entry(qid, p)
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid))
    qs = quest[qid]
    assert c['name'] == qs['Name'] == p['name'], qid
    assert c['level'] == qs['ClassJobLevel.0'] == p['requirements']['classJobLevel'], qid
    prev = [qs['PreviousQuest.%d' % j] for j in range(3) if qs['PreviousQuest.%d' % j]]
    assert [x['id'] for x in p['requirements']['previousQuests']] == prev == [x['id'] for x in c['previousQuests']], qid

    def place_of(x):
        pl = x.get('placement') or {}
        t = pl.get('territoryId')
        ex = bool(t and npcs(t) and (x['id'], pl.get('levelId')) in npcs(t)[0])
        return dict(id=x['id'], name=x['name'], territory=t, levelRow=pl.get('levelId'), position=pl.get('position'), exactInstance=ex)

    r = dict(job=ab, jobId=ABBR2ID.get(ab), id=qid, name=qs['Name'], nativeId=p['nativeId'], level=qs['ClassJobLevel.0'], journal=c['genre'], order=c['order'], phase=c['phase'],
             previous=prev, previousJoin=p['requirements']['previousQuestJoinMeaning'],
             classJobCategory=p['requirements']['classJobCategory'], classJobRequired=p['requirements']['classJobRequired'])
    r['issuer'], r['receiver'] = place_of(p['issuer']), place_of(p['target'])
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
                    tg.append(dict(kind='BNpcBase', id=x['id'], name=x.get('name') or '', bnpcNameCandidates=x.get('bnpcNameCandidates', []),
                                   bnpcNameBasis=x.get('bnpcNameBasis'), layoutInstanceId=x.get('layoutInstanceId')))
            if ('BNpcBase', 'enemy') in roles or any(x['role'] == 'enemy-group' for x in t['targets']):
                kinds.add('kill')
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
    for qb in c['questBattles']:
        for t in qb.get('territoryIds', []):
            terrs.setdefault(t, set()).add(qid)
    r['territories'] = sorted(t for t in terrs if qid in terrs[t])
    kinds_flat = {k for s in stl for k in s['kinds']}
    sk = defaultdict(list)
    for s in sc['scenes']:
        for x in s['steps']:
            sk[x['kind']].append(s['scene'])
    r['scriptKinds'] = {k: sorted(set(v)) for k, v in sorted(sk.items())
                        if k in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'spawn', 'despawn')}
    r['cutscenes'] = [dict(instruction=x['instruction'], cutsceneId=x['cutsceneId']) for x in c['cutscenes']]
    r['instanceContent'] = p['content']['instanceContent']
    r['questBattles'] = [dict(x, sheetRow=(dict(linkedQuest=QBSHEET[x['questBattleId']]['Column0']) if x['questBattleId'] in QBSHEET else None)) for x in c['questBattles']]
    eb = (ENEMYB.get(str(qid)) or {}).get('enemies', {})
    r['kills'] = [dict(instruction=k, todo=(e.get('todo') or {}).get('index'), todoText=(e.get('todo') or {}).get('text'), layoutInstanceId=e.get('layoutInstanceId'),
                       bnpcBaseId=e.get('bnpcBaseId'), bnpcNameId=e.get('bnpcNameId'), status=e.get('status'), reason=e.get('reason'),
                       territory=(e.get('territory') or {}).get('id'), position=e.get('position'), nameCandidates=e.get('candidates'), candidateKind=e.get('candidateKind'))
                  for k, e in sorted(eb.items())]
    r['enemyLayouts'] = p['enemies']
    r['itemsUsed'] = [dict(instruction=i['instruction'], eventItemId=i['eventItemId'], name=i['name']) for i in p['itemsUsed']]
    r['eventActionParams'] = [q for q in p['questParams'] if q['instruction'].startswith('EVENTACTION')]
    r['rewards'] = dict(gil=p['rewards']['gil'], expFactor=p['rewards']['expFactor'], items=p['rewards']['items'], optionalItems=p['rewards']['optionalItems'],
                        action=p['rewards']['action'], emote=p['rewards']['emote'], otherReward=p['rewards']['otherReward'], systemReward=p['rewards']['systemReward'],
                        instanceContentUnlock=p['rewards']['instanceContentUnlock'], generalActions=p['rewards']['generalActions'])
    r['unlocks'] = c['unlocks'] if not c.get('phase') == 'role' else dict(actions=[], traits=[], job=None, rewardUnlocks=p['rewards']['unlocks'], rewardAction=p['rewards']['action'])
    r['unlockParams'] = p['unlockParams']
    m = SCENEMAP[str(qid)]
    if 'scene' in c:
        assert {k: c['scene']['map'].get(k) for k in ('complete', 'basis')} == {k: m.get(k) for k in ('complete', 'basis')}, qid
    r['sceneMap'] = dict(complete=m['complete'], basis=m['basis'], acceptScenes=m['accept']['scenes'], turnInScene=m['turnIn']['scene'], unassignedScenes=m['unassignedScenes'],
                         steps=[dict(todoIndex=s['todoIndex'], kind=s['kind'], id=s['id'], name=s['name'], scenes=s['scenes'], basis=s['basis']) for s in m['steps']])
    r['runnableMirror'] = (dict(ok=c['runnable']['ok'], category=c['runnable']['category'], reason=c['runnable']['reason'], basis=c['runnable']['basis'])
                           if c.get('runnable') else None)
    caps = set()
    if 'kill' in kinds_flat or r['kills'] or p['enemies']:
        caps.add('event-enemies')
    if 'interact-eobj' in kinds_flat or 'area' in kinds_flat:
        caps.add('eobj-interact')
    if any('情感動作' in t['text'] for s_ in stl for t in s_['todos']):
        caps.add('emote')
    if r['questBattles']:
        caps.add('quest-battle')
    if r['instanceContent']:
        caps.add('instance-duty')
    texts = [(s_['seq'], t['index'], t['text']) for s_ in stl for t in s_['todos']]
    uses = []
    for seq_, ti_, tx_ in texts:
        i_ = tx_.find('使用')
        if i_ >= 0:
            rest = tx_[i_ + 2:].lstrip('「『')
            hit = sorted({n_ for n_ in PLAYER_ACTION_NAMES if rest.startswith(n_)}, key=len, reverse=True)[:1]
            if hit:
                uses.append(dict(seq=seq_, todoIndex=ti_, text=tx_, actionName=hit[0], actionIds=sorted(PLAYER_ACTION_NAMES[hit[0]])))
    if uses:
        caps.add('use-action')      # INFERRED from the ToDo text: "...使用<action name>" with a player Action row of that exact name
    if any('聊天頻道' in tx_ for _, _, tx_ in texts):
        caps.add('chat-phrase')     # INFERRED from the ToDo text (type a phrase in a chat channel)
    r['actionUse'] = uses
    if r['cutscenes']:
        caps.add('cutscene')
    if 'trade' in sk:
        caps.add('hand-over')
    if r['itemsUsed']:
        caps.add('event-item')
    if r['eventActionParams']:
        caps.add('event-action')
    r['capabilities'] = sorted(caps)
    r['closedCapabilities'] = sorted(caps - SERVED)
    inv.append(r)
    for pq in c['previousQuests']:
        o = outside.setdefault(pq['id'], dict(id=pq['id'], name=quest[pq['id']]['Name'], level=quest[pq['id']]['ClassJobLevel.0'], expansion=quest[pq['id']]['Expansion'],
                                              inShbJobSet=False, inJobChain=pq['inChain'], isMsq=pq['isMsq'], neededBy=[]))
        o['neededBy'].append(qid)
for k in [k for k, o in outside.items() if k in {r['id'] for r in inv}]:
    del outside[k]
for o in outside.values():
    o['inShbJobSet'] = o['id'] in {r['id'] for r in inv}
    o['inPlayableJson'] = o['id'] in PLAYABLE
    o['reachable'] = reachable(o['id'])
    o['sheetPrevious'] = [quest[o['id']]['PreviousQuest.%d' % j] for j in range(3) if quest[o['id']]['PreviousQuest.%d' % j]]

TERR = {t: terr_row(t) for t in sorted(terrs)}
shb_ids = {r['id'] for r in inv}
for r in inv:
    r['unservedTerritories'] = [t for t in r['territories'] if not TERR[t]['npcData']]
    blockers, kinds = [], []
    if not r['job'].startswith('ROLE') and r['job'] not in CLASSJOBIDS:
        blockers.append('class/job %s is not in ClientQuests.ClassJobIds (the host has no ClassJob id for it, so the quest category cannot be checked or the job granted)' % r['job'])
        kinds.append('job-not-modelled')
    if r['job'].startswith('ROLE'):
        blockers.append('role quest: ClassJobCategory %s must be matched by the host (CategoryJobs has no role-category rows for this expansion)' % json.dumps(r['classJobCategory'], ensure_ascii=False))
        kinds.append('role-category-open')
    if r['unservedTerritories']:
        blockers.append('territory without NPC data in data/original-client/npcs: ' + ', '.join('%d %s' % (t, TERR[t]['placeName']) for t in r['unservedTerritories']))
        kinds.append('territory-not-served')
    if r['closedCapabilities']:
        blockers.append('closed capability: ' + ', '.join(r['closedCapabilities']))
        kinds.append('unserved-capability')
    for qb in r['questBattles']:
        blockers.append('quest battle %s' % json.dumps(qb, ensure_ascii=False))
        if qb['sheetRow'] is None:
            blockers.append('quest battle id %d has NO row in the QuestBattle sheet (id unresolved, OPEN; not invented)' % qb['questBattleId'])
        elif qb['sheetRow']['linkedQuest'] != r['id']:
            blockers.append('quest battle id %d links to quest %s in the sheet, not %d' % (qb['questBattleId'], qb['sheetRow']['linkedQuest'], r['id']))
    for ic in r['instanceContent']:
        blockers.append('instance content %s' % json.dumps(ic, ensure_ascii=False))
    bad = [(s['seq'], t['name'], pl['territory']) for s in r['steps'] for t in s['targets'] if t['kind'] == 'ENpc' for pl in t['placements'] if not pl['exactInstance']]
    if not r['unservedTerritories'] and bad:
        blockers.append('target placements without an exact base+instance in the NPC data: %s' % bad)
        kinds.append('placement-not-exact')
    sm = r['sceneMap']
    if not sm['complete']:
        un = [(s['name'], s['todoIndex']) for s in sm['steps'] if not s['scenes']]
        blockers.append('scene dispatch not determined (scene map complete=false; steps with no scene: %s; %d unassigned scenes)' % (un, len(sm['unassignedScenes'])))
        kinds.append('scene-dispatch-open')
    elif sm['basis'] == 'inferred-order':
        blockers.append('scene dispatch only inferred-order')
        kinds.append('scene-dispatch-inferred')
    unnamed = [(s['seq'], t['id']) for s in r['steps'] for t in s['targets'] if t['kind'] == 'BNpcBase' and not t['bnpcNameCandidates']]
    if unnamed:
        blockers.append('kill target(s) BNpcBase without a BNpcName binding (seq, base): %s' % unnamed)
        kinds.append('enemy-name-open')
    badprev = [pq for pq in r['previous'] if not reachable(pq) and pq not in shb_ids]
    if badprev:
        blockers.append('prerequisite(s) outside this lane not reachable on this route (not in playable.json or not fully served): %s' % badprev)
        kinds.append('prerequisite-unreachable')
    inlane = [pq for pq in r['previous'] if pq in shb_ids]
    if inlane:
        blockers.append('prerequisite(s) inside this lane (reachable only if they register first): %s' % inlane)
        kinds.append('prerequisite-in-lane')
    if r['id'] in (70309, 70310, 70311, 70312, 70313, 70314):
        blockers.append('Blue Mage limited job: Quest.Expansion=3 on this row is not the release version of the job; spell learning belongs to lane c5-sys-blue-mage')
        kinds.append('limited-job')
    r['blockers'], r['blockerKinds'] = blockers, sorted(set(kinds))
    r['registrable'] = not blockers
    # "conditional": capabilities, territories, names and job model are clean; only prerequisites and an inferred-order scene map remain
    own = {'unserved-capability', 'territory-not-served', 'placement-not-exact', 'scene-dispatch-open', 'enemy-name-open', 'limited-job', 'job-not-modelled', 'role-category-open'}
    r['conditional'] = (not r['registrable']) and not (set(r['blockerKinds']) & own) and not r['questBattles'] and not r['instanceContent']

# Codex clues (work/codex/expansion-handoff/*): cross-checked, never a value source. A clue is kept only with its local verification result.
CODEX = os.path.join(ROOT, 'work', 'codex', 'expansion-handoff')


def codex(name, key):
    p = os.path.join(CODEX, name, 'evidence.json')
    return load(p) if os.path.isfile(p) else None


_ob, _it, _bt, _em = codex('job-objectives', 0), codex('job-item-steps', 0), codex('job-battle-steps', 0), codex('job-emote-locations', 0)
for r in inv:
    cl = []
    qid = r['id']
    texts = ' '.join(t['text'] for s_ in r['steps'] for t in s_['todos'])
    for x in (_ob or []):
        if x['quest'] == qid:
            cl.append(dict(source='job-objectives', kind='action-target', seq=x['sequence'], actionId=x['action'], actionName=x['actionName'],
                           localActionName=ACT.get(x['action'], {}).get('Name'), nameInToDoText=x['actionName'] in texts,
                           verifiedLocally=ACT.get(x['action'], {}).get('Name') == x['actionName'] and x['actionName'] in texts))
    for x in (_it or {}).get('stages', []):
        if x['quest'] == qid:
            used = {i['eventItemId'] for i in r['itemsUsed']}
            tg = [dict(id=n['target'], codexSymbol=n['symbol'], name=(enpc.get(n['target']) or {}).get('Column0'), items=n['items']) for n in x['nodes']]
            cl.append(dict(source='job-item-steps', kind='item-' + x['mode'], seq=x['seq'], todo=x['todo'], targets=tg,
                           itemsInQuestScript=all(it_[0] in used for n in x['nodes'] for it_ in n['items']),
                           verifiedLocally=all(t_['name'] for t_ in tg) and all(it_[0] in used for n in x['nodes'] for it_ in n['items'])))
    for x in (_bt or {}).get('stages', []):
        if x['quest'] == qid:
            mine_qb = [q for q in r['questBattles'] if q['questBattleId'] == x['content']]
            cl.append(dict(source='job-battle-steps', kind='quest-battle-step', seq=x['sequence'], codexScene=x['scene'], questBattleId=x['content'],
                           targets=[dict(id=t_, name=(enpc.get(t_) or {}).get('Column0')) for t_ in x['targets']],
                           verifiedLocally=bool(mine_qb) and mine_qb[0]['sheetRow'] is not None and mine_qb[0]['sheetRow']['linkedQuest'] == qid))
    for k_ in ('eligible', 'open'):
        for x in (_em or {}).get(k_, []):
            if x['quest'] == qid:
                eobjs = {t_['id'] for s_ in r['steps'] for t_ in s_['targets'] if t_['kind'] == 'EObj'}
                cl.append(dict(source='job-emote-locations', kind='eobj-listener-' + k_, seq=x['seq'], text=x['text'], eobjIds=[n['target'] for n in x['nodes']],
                               eobjInQuestTargets=[n['target'] in eobjs for n in x['nodes']], note='the Codex file name says emote; the listener rows are EObj look-around / wait areas'))
    r['codexClues'] = cl

FIXABLE = {'job-not-modelled', 'role-category-open', 'scene-dispatch-inferred', 'scene-dispatch-open', 'prerequisite-in-lane', 'prerequisite-unreachable'}
head = git('rev-parse', 'HEAD')
for r in inv:
    d = dict(schema='e27-shb-jobs-definition/1', registered=False, enabled=False,
             note='Draft/inventory only. Not a playable-catalog entry and not in the definitions-e25d schema: scene dispatch (which scene plays for which actor at which sequence) is '
                  'not in the client scripts. Nothing reads this folder. Do not load.',
             questId=r['id'], job=r['job'], jobId=r['jobId'], name=r['name'], nativeId=r['nativeId'], level=r['level'], journal=r['journal'],
             requirements=dict(previous=r['previous'], previousJoin=r['previousJoin'], classJobCategory=r['classJobCategory'], classJobRequired=r['classJobRequired']),
             issuer=r['issuer'], receiver=r['receiver'], steps=r['steps'], territories=r['territories'], capabilities=r['capabilities'],
             questBattles=r['questBattles'], instanceContent=r['instanceContent'], kills=r['kills'], enemyLayouts=r['enemyLayouts'], cutscenes=r['cutscenes'],
             itemsUsed=r['itemsUsed'], eventActionParams=r['eventActionParams'], scriptKinds=r['scriptKinds'], rewards=r['rewards'], unlocks=r['unlocks'],
             unlockParams=r['unlockParams'], sceneMap=r['sceneMap'], runnableMirror=r['runnableMirror'],
             actionUse=r['actionUse'], e27=dict(codexClues=r['codexClues'], closedCapabilities=r['closedCapabilities'], blockers=r['blockers'], blockerKinds=r['blockerKinds'], conditional=r['conditional'],
                      evidence='MEASURED: names, levels, previous quests re-read from the Quest sheet by the builder; steps/targets/placements/rewards from data/story projections of '
                               'the client scripts; capabilities INFERRED from those projections (same rule as lane x-hw-3); scene dispatch OPEN where complete=false',
                      sources=['data/story/jobquests/%s.json' % r['job'], 'data/story/quests/quests/%d.json' % r['id'], 'data/story/scenes/%d.json' % r['id']]))
    dump(d, os.path.join(QDST, '%d.json' % r['id']))

registered = [r for r in inv if r['registrable']]
reg = dict(
    schema='e27-shb-jobs-register/1', lane='c5-shb-jobs', head=head, registered=False, enabled=False, live=False,
    note='Inert data. Nothing reads data/original-client/quests/e27-shb-jobs. A quest is listed in register[] only when its job is modelled, every territory has NPC data, every '
         'capability is served, the scene map is complete with a non-inferred basis, every kill target has a BNpcName binding and every prerequisite is reachable.',
    servedCapabilities=sorted(SERVED), classJobIdsInHost=CLASSJOBIDS,
    register=[r['id'] for r in registered],
    capabilityClean=[dict(id=r['id'], job=r['job'], name=r['name'], blockerKinds=r['blockerKinds']) for r in inv if not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']],
    conditional=[dict(id=r['id'], job=r['job'], name=r['name'], blockerKinds=r['blockerKinds']) for r in inv if r['conditional']],
    needsChange=[r['id'] for r in inv if not r['registrable'] and set(r['blockerKinds']) <= FIXABLE],
    held=[r['id'] for r in inv if not r['registrable'] and not set(r['blockerKinds']) <= FIXABLE],
    notRegistered=[dict(id=r['id'], job=r['job'], name=r['name'], level=r['level'], blockerKinds=r['blockerKinds'], blockers=r['blockers']) for r in inv if not r['registrable']],
    prerequisitesOutsideLane=sorted(outside.values(), key=lambda o: o['id']),
    territories=[dict(TERR[t], quests=sorted(terrs[t])) for t in sorted(terrs)],
)
dump(reg, os.path.join(QDST, 'register.json'))
dump(dict(schema='e27-shb-jobs-inventory/1', head=head, count=len(inv), ids=[r['id'] for r in inv],
          quests=[{k: r[k] for k in ('id', 'job', 'name', 'level', 'journal', 'previous', 'capabilities', 'closedCapabilities', 'territories', 'unservedTerritories', 'blockerKinds', 'registrable', 'conditional')} for r in inv]), os.path.join(QDST, 'inventory.json'))

# ---- 2. abilities --------------------------------------------------------------------------------------------------------------------------
JOBS = sorted({ab for ab, _ in SEL if ab != 'BLU' and not ab.startswith('ROLE')})
NEWJOBS = {'GNB', 'DNC'}     # introduced in this expansion: the whole kit is new, startable at ClassJob start level
cat_gcd = {i: r['Column0'] for i, r in ACAT.items()}
COST_NOTE = ('Action.PrimaryCostType/Value raw. Type 3 = MP: MP = value x 100 (tools/job_audit/check_kit_action_sheet.py header, client cost function MEASURED there); '
             'every other type is kept as the raw id (not decoded here).')


KIT_ALL, SPEC_ALL = {}, {}
for _f in sorted(glob.glob(os.path.join(ROOT, 'data', 'jobs', 'curated', '*.kit.json'))):
    _ab = os.path.basename(_f).split('.')[0].upper()
    for _b in load(_f).get('levelBindings', []):
        if isinstance(_b.get('actionId'), int):
            KIT_ALL.setdefault(_b['actionId'], set()).add(_ab)
for _f in sorted(glob.glob(os.path.join(ROOT, 'data', 'jobs', 'spec-rotations', '*.json'))):
    _ab = os.path.basename(_f).split('.')[0].upper()
    _ids = set()

    def _walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('action'), int):
                _ids.add(o['action'])
            for v in o.values():
                _walk(v)
        elif isinstance(o, list):
            for v in o:
                _walk(v)
    _walk(load(_f))
    for _i in _ids:
        SPEC_ALL.setdefault(_i, set()).add(_ab)


def bindings(abbr):
    low = abbr.lower()
    kit, spec, disp, rot = set(), set(), {}, set()
    p = os.path.join(ROOT, 'data', 'jobs', 'curated', low + '.kit.json')
    if os.path.isfile(p):
        kit = {b['actionId'] for b in load(p).get('levelBindings', []) if isinstance(b.get('actionId'), int)}
    p = os.path.join(ROOT, 'data', 'jobs', 'spec-rotations', low + '.json')
    if os.path.isfile(p):
        def walk(o):
            if isinstance(o, dict):
                if isinstance(o.get('action'), int):
                    spec.add(o['action'])
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(load(p))
    p = os.path.join(ROOT, 'data', 'jobs', 'curated', low + '.json')
    if os.path.isfile(p):
        for x in load(p).get('dispositions', []):
            disp[x['actionId']] = x['disposition']
    p = os.path.join(ROOT, 'data', 'jobs', 'rotations', low + '.json')
    if os.path.isfile(p):
        rot = set(int(x) for x in re.findall(r'"(?:actionId|action)"\s*:\s*(\d+)', open(p, encoding='utf-8').read()))
    return kit, spec, disp, rot


def potency_of(gen, level):
    out = []
    for b in (gen or {}).get('parsed', {}).get('levelBrackets', []):
        v = b.get('values') or {}
        out.append(dict(fromLevel=b['fromLevel'], toLevel=b['toLevel'], values={k: x for k, x in v.items()}))
    return out


abil_index = []
md = ['| job | lv | id | name | cat | GCD | cast s | recast s | cost (type:value) | potency (TC 7.3 parsed tooltip, at unlock bracket) | unlock quest | kit | spec | disposition |',
      '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
shb_quest_by_id = {r['id']: r for r in inv}
for ab in JOBS:
    jid = ABBR2ID[ab]
    gen = {a['id']: a for a in load(os.path.join(ROOT, 'data', 'jobs', 'generated', ab.lower(), 'actions.json'))['actions']}
    gtr = {t['id']: t for t in load(os.path.join(ROOT, 'data', 'jobs', 'generated', ab.lower(), 'traits.json'))['traits']}
    kit, spec, disp, rot = bindings(ab)
    lo, hi = (1, LV_HI) if ab in NEWJOBS else (LV_LO, LV_HI)
    rows = []

    def make_row(aid, a, g):
        pb = potency_of(g, a['ClassJobLevel'])
        uq = a['UnlockLink'] or None
        # engine status, data driven: binding in the curated kit, or referenced by a spec-rotation, or only a disposition row
        others = sorted((KIT_ALL.get(aid, set()) | SPEC_ALL.get(aid, set())) - {ab})
        status = 'implemented' if (aid in kit or aid in spec) else ('shared-binding' if others else ('disposition-only' if aid in disp else 'none'))
        return dict(
            level=a['ClassJobLevel'], actionId=aid, name=a['Name'], isPlayerAction=bool(a['IsPlayerAction']), sheetClassJob=a['ClassJob'],
            category=dict(id=a['ActionCategory'], name=cat_gcd.get(a['ActionCategory'])),
            gcd=a['ActionCategory'] in (2, 3), castSeconds=a['Cast100ms'] / 10, extraCastSeconds=a['ExtraCastTime100ms'] / 10, recastSeconds=a['Recast100ms'] / 10,
            cooldownGroup=a['CooldownGroup'], maxCharges=a['MaxCharges'],
            primaryCost=dict(type=a['PrimaryCostType'], value=a['PrimaryCostValue']), secondaryCost=dict(type=a['SecondaryCostType'], value=a['SecondaryCostValue']),
            rangeRaw=a['Range'], effectRangeRaw=a['EffectRange'], comboFrom=a['ActionCombo'] or None, unlockQuest=uq,
            unlockQuestName=(quest[uq]['Name'] if uq in quest else None), unlockQuestInShbSet=uq in shb_quest_by_id,
            potencyBrackets=pb, icon=a['Icon'],
            combat=dict(status=status, kitBinding=aid in kit, specRotation=aid in spec, boundByOtherJobs=others, curatedDisposition=disp.get(aid), inRotationData=aid in rot))

    seen = set()
    for aid, a in sorted(ACT.items()):
        if a['ClassJob'] != jid or not a['Name'] or not a['IsPlayerAction'] or not (lo <= a['ClassJobLevel'] <= hi):
            continue
        seen.add(aid)
        rows.append(make_row(aid, a, gen.get(aid)))
    # transform / follow-up / replacement rows (Action.ClassJob 0 or -1, not player actions) that the generated catalog attaches to this job
    related = []
    for aid, g in sorted(gen.items()):
        a = ACT.get(aid)
        if aid in seen or a is None or not a['Name'] or not (lo <= a['ClassJobLevel'] <= hi) or a['ClassJob'] not in (0, -1, jid):
            continue
        related.append(make_row(aid, a, g))
    trs = []
    for tid, t in sorted(TRAIT.items()):
        if t['ClassJob'] != jid or not t['Name'] or not (lo <= t['Level'] <= hi):
            continue
        trs.append(dict(level=t['Level'], traitId=tid, name=t['Name'], unlockQuest=t['Quest'] or None, unlockQuestName=(quest[t['Quest']]['Name'] if t['Quest'] in quest else None),
                        description=(gtr.get(tid) or {}).get('description')))
    doc = dict(schema='e27-shb-abilities/1', job=dict(abbr=ab, id=jid, name=CJ[jid]['Column0'], nameEnglish=CJ[jid]['Column4'], soulCrystalItem=CJ[jid]['Column5'] or None,
                                                    unlockQuest=CJ[jid]['Column6'] or None, introducedInExpansion=(ab in NEWJOBS)),
               levelRange=dict(from_=lo, to=hi, rule=('job introduced in this expansion: every action it has at <= 80' if ab in NEWJOBS
                                                      else 'Action.ClassJobLevel 71-80 (previous cap 70); sheet is TC 7.3, so levels of actions moved or added by later expansions are not separated')),
               costNote=COST_NOTE, source=dict(sheets=['Action', 'Trait', 'ActionCategory', 'ClassJob', 'Quest'], generated='data/jobs/generated/%s/{actions,traits}.json' % ab.lower(),
                                               engine=['data/jobs/curated/%s.kit.json' % ab.lower(), 'data/jobs/spec-rotations/%s.json' % ab.lower(), 'data/jobs/curated/%s.json' % ab.lower()]),
               engineJob=dict(curatedKit=os.path.isfile(os.path.join(ROOT, 'data', 'jobs', 'curated', ab.lower() + '.kit.json')),
                              specRotations=os.path.isfile(os.path.join(ROOT, 'data', 'jobs', 'spec-rotations', ab.lower() + '.json'))),
               potencyLabel='potencyBrackets: parsed from the TC 7.3 tooltip text in data/jobs/generated (not a sheet column); empty values = the tooltip has no plain potency',
               actions=rows, relatedActions=related, relatedNote='rows that data/jobs/generated attaches to this job, whose sheet level is in range and whose Action.ClassJob is 0 (transform / follow-up / replacement rows, IsPlayerAction false) or -1 (shared role-type actions such as 鐵壁 or 內丹); see sheetClassJob per row', traits=trs)
    dump(doc, os.path.join(ADST, '%s.json' % ab))
    abil_index.append(dict(abbr=ab, id=jid, name=CJ[jid]['Column0'], actions=len(rows), relatedActions=len(related), traits=len(trs), implemented=sum(1 for x in rows if x['combat']['status'] == 'implemented'),
                           sharedBinding=sum(1 for x in rows if x['combat']['status'] == 'shared-binding'), dispositionOnly=sum(1 for x in rows if x['combat']['status'] == 'disposition-only'), none=sum(1 for x in rows if x['combat']['status'] == 'none'),
                           curatedKit=doc['engineJob']['curatedKit'], specRotations=doc['engineJob']['specRotations']))
    for x in rows:
        pt = ''
        for b in x['potencyBrackets']:
            if b['fromLevel'] <= x['level'] <= b['toLevel'] and 'potency' in b['values']:
                pt = str(b['values']['potency']['value'])
        md.append('| %s | %d | %d | %s | %s | %s | %g | %g | %d:%d | %s | %s | %s | %s | %s |' % (
            ab, x['level'], x['actionId'], x['name'], x['category']['name'], 'Y' if x['gcd'] else '-', x['castSeconds'], x['recastSeconds'],
            x['primaryCost']['type'], x['primaryCost']['value'], pt or '-', x['unlockQuest'] or '-', 'Y' if x['combat']['kitBinding'] else '-',
            'Y' if x['combat']['specRotation'] else '-', x['combat']['curatedDisposition'] or '-'))
dump(dict(schema='e27-shb-abilities-index/1', head=head, levelRange=[LV_LO, LV_HI], newJobs=sorted(NEWJOBS), jobs=abil_index,
          blu='Blue Mage spells are owned by lane c5-sys-blue-mage (AozAction); no BLU table here',
          codexClue='work/codex/shb-base/abilities holds the ten MSQ capability layers (scene-order, eobj, ...), not job skills; there is no Codex skill table to reconcile'),
     os.path.join(ADST, 'index.json'))

# ---- 3. markdown tables ----------------------------------------------------------------------------------------------------------------------
L = ['| job | id | TC name | Lv | previous | issuer -> receiver | territories (* = no NPC data) | steps | capabilities (closed) | QB / duty | scene map | blocker kinds |',
     '|---|---|---|---|---|---|---|---|---|---|---|---|']
for r in inv:
    sm = r['sceneMap']
    dq = ['QB %s' % q.get('questBattleId') for q in r['questBattles']] + ['IC %s' % (i.get('instanceContentId', i) if isinstance(i, dict) else i) for i in r['instanceContent']]
    L.append('| %s | %d | %s | %d | %s | %s -> %s | %s | %s | %s (%s) | %s | %s/%s | %s |' % (
        r['job'], r['id'], r['name'], r['level'], ','.join(map(str, r['previous'])), r['issuer']['name'], r['receiver']['name'],
        ','.join('%d%s' % (t, '' if TERR[t]['npcData'] else '*') for t in r['territories']),
        ' '.join('%d:%s' % (s['seq'], '+'.join(s['kinds']) or '?') for s in r['steps']), ','.join(r['capabilities']) or '-', ','.join(r['closedCapabilities']) or 'none',
        '; '.join(dq) or '-', 'complete' if sm['complete'] else 'open', sm['basis'] or '-', ','.join(r['blockerKinds']) or 'none'))
open(os.path.join(OUT, 'inventory.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
open(os.path.join(OUT, 'abilities.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
print('quests', len(inv), 'registered', [r['id'] for r in registered], 'conditional', [r['id'] for r in inv if r['conditional']])
print('abilities', [(j['abbr'], j['actions'], j['traits'], j['implemented']) for j in abil_index])
