"""c5-dt-jobs lane builder (PATCH LANE, read-only on the repo).
Usage: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_dtjobs.py <repo root> <stage dir OUTSIDE the repo>

Writes <stage>/data/original-client/quests/e27-dt-jobs/{<questId>.json,register.json}
       <stage>/data/original-client/e27-dt-abilities/{<JOB>.json,index.json}
Reads (all read-only): Quest/ClassJobCategory/Action/ENpcResident/TerritoryType/PlaceName sheets under named_tables/exd, tools/story/tc-layout.json,
data/story/quests/quests/<id>.json, data/story/jobquests/{VPR,PCT}.json, data/story/msq/scene-map.json, data/territories/served-index.json,
data/original-client/npcs/*.json, data/jobs/generated/<job>/{actions,traits}.json, data/jobs/catalog-manifest.json (+files), data/jobs/curated/*,
git HEAD:src/Reimagined.Runs/ClientQuests.cs, git HEAD:work/original-client-run/event_flow.py, other lane patches (ownership only).
work/codex is a CLUE only (id-set comparison, nothing run, no value taken)."""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
assert ROOT not in OUT.parents and OUT != ROOT, 'stage dir must be outside the repo'
LANE = 'c5-dt-jobs'
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
import _msq_schema as sheets  # noqa: E402
from local_excel import read_sheet  # noqa: E402

EXPANSION = 5
# JournalGenre rows of Expansion 5 that are combat-job content: 193/194 = the two new jobs, 225-229 = role quests (Lv90-100), 230 = role story
JOB_GENRES = {193: 'VPR job quests', 194: 'PCT job quests', 225: 'tank role quests', 226: 'healer role quests', 227: 'melee role quests',
              228: 'phys ranged role quests', 229: 'magic ranged role quests', 230: 'role story quests'}


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(obj, p):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def git(*a):
    return subprocess.run(['git', '-C', str(ROOT)] + list(a), capture_output=True, encoding='utf-8', check=True).stdout


HEAD = git('rev-parse', 'HEAD').strip()
QDIR = OUT / 'data' / 'original-client' / 'quests' / 'e27-dt-jobs'
ADIR = OUT / 'data' / 'original-client' / 'e27-dt-abilities'

# ---------------------------------------------------------------- 0. repo facts at HEAD (MEASURED from source text)
cs = git('show', 'HEAD:src/Reimagined.Runs/ClientQuests.cs')
cl = cs.splitlines()
sline = next(i for i, l in enumerate(cl) if ' FrontServedCapabilities = ' in l)
SERVED = sorted(re.findall(r'"([^"]+)"', cl[sline]))
py = git('show', 'HEAD:work/original-client-run/event_flow.py')
m = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M)
assert sorted(re.findall(r"'([^']+)'", m.group(1))) == SERVED, 'front and rules served sets differ'
cj0 = next(i for i, l in enumerate(cl) if 'ClassJobIds = new Dictionary<string, int>' in l)
CLASSJOB_IDS = {k: int(v) for k, v in re.findall(r'\["([A-Z]{3})"\]\s*=\s*(\d+)', '\n'.join(cl[cj0:cj0 + 4]))}
cat0 = next(i for i, l in enumerate(cl) if 'CategoryJobs = new Dictionary<string, string[]>' in l)
CATEGORY_NAMES = set()
for l in cl[cat0:cat0 + 8]:
    CATEGORY_NAMES.update(re.findall(r'\["([^"]+)"\]\s*=\s*\[', l))
MAXLV = int(re.search(r'^MAX_LEVEL = (\d+)', git('show', 'HEAD:work/e25d/tools/build_playable_e25d.py'), re.M).group(1))
SRC = {'servedLine': sline + 1, 'classJobIdsLine': cj0 + 1, 'categoryJobsLine': cat0 + 1}
DUTIES_HEAD = {d['cfc'] for d in json.loads(git('show', 'HEAD:data/original-client/duties/index.json'))['duties']}

# ---------------------------------------------------------------- 1. sheets
layout = jl(ROOT / 'tools/story/tc-layout.json')['sheets']['Quest']
QUEST_EXH_SHA = hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest()
assert QUEST_EXH_SHA == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
QUEST = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
GENRE = sheets.read(EXD, 'JournalGenre', want={'Column3'})
ENPC = sheets.read(EXD, 'ENpcResident', want={'Column0'})
TTERR = sheets.read(EXD, 'TerritoryType', want={'Column0', 'Column1', 'Column5'})
PLACE = sheets.read(EXD, 'PlaceName', want={'Column0'})
assert not sheets.MISSING_PAGES
CJC = read_sheet(EXD, 'ClassJobCategory', ROOT / 'tools/job_audit/schemas')
JOB_ABBRS = ['PLD', 'WAR', 'DRK', 'GNB', 'MNK', 'DRG', 'NIN', 'SAM', 'RPR', 'VPR', 'BRD', 'MCH', 'DNC', 'BLM', 'SMN', 'RDM', 'PCT', 'WHM', 'SCH', 'AST', 'SGE']


def cat_jobs(cid):
    r = CJC.rows.get(cid)
    return sorted(k for k, v in r.items() if v is True and k != 'Name') if r else None


IDS = sorted(i for i, q in QUEST.items() if q['Expansion'] == EXPANSION and q['JournalGenre'] in JOB_GENRES)
assert len(IDS) == 47, len(IDS)

# ---------------------------------------------------------------- 2. repo / other-lane state (ownership scan)
owned_by = defaultdict(set)
lane_root = ROOT / 'work/e27/lanes'
pat = re.compile(r'^\+\+\+ b/data/original-client/quests/(e27-[A-Za-z0-9_-]+)/(\d+)\.json')
for lane in sorted(os.listdir(lane_root)):
    if lane == LANE or not (lane_root / lane).is_dir():
        continue
    for p in glob.glob(str(lane_root / lane / '**' / '*.patch'), recursive=True):
        with open(p, encoding='utf-8', errors='replace') as f:
            for line in f:
                mm = pat.match(line)
                if mm:
                    owned_by[int(mm.group(2))].add(lane)
playable_ids = {q['questId'] for q in jl(ROOT / 'data/original-client/quests/playable.json')['quests']}
def_ids = {q['questId'] for q in jl(ROOT / 'data/original-client/quests/definitions-e25d.json')['quests']}
SM = jl(ROOT / 'data/story/msq/scene-map.json')['quests']
SERVED_INDEX = jl(ROOT / 'data/territories/served-index.json')['territories']
SERVED_TERR = {v['territoryId']: k for k, v in SERVED_INDEX.items()}
CHAIN = {}
for ab in ('VPR', 'PCT'):
    d = jl(ROOT / ('data/story/jobquests/%s.json' % ab))
    for c in d['chain']:
        CHAIN[c['id']] = (ab, d, c)
_np = {}


def npcs(t):
    if t not in _np:
        p = ROOT / ('data/original-client/npcs/%d.json' % t)
        if p.is_file():
            d = jl(p)
            _np[t] = {(n['enpcBaseId'], n['instanceId']) for n in d.get('npcs', [])}
        else:
            _np[t] = None
    return _np[t]


def terr_row(t):
    r = TTERR[t]
    return {'id': t, 'bg': r['Column0'], 'placeName': PLACE.get(r['Column5'], {}).get('Column0') or None, 'npcData': npcs(t) is not None,
            'authorityServes': SERVED_TERR.get(t)}


# ---------------------------------------------------------------- 3. per-quest records
terrs = defaultdict(set)
records = {}
for qid in IDS:
    p = jl(ROOT / ('data/story/quests/quests/%d.json' % qid))
    sc = jl(ROOT / ('data/story/scenes/%d.json' % qid))
    qs = QUEST[qid]
    # MEASURED cross-checks story record vs Quest sheet
    assert p['name'] == qs['Name'] and p['requirements']['classJobLevel'] == qs['ClassJobLevel.0'], qid
    assert [x['id'] for x in p['requirements']['previousQuests']] == [qs['PreviousQuest.%d' % j] for j in range(3) if qs['PreviousQuest.%d' % j]], qid
    assert p['journal']['genreId'] == qs['JournalGenre'], qid
    for x in (p['issuer'], p['target']):
        assert x['kind'] != 'ENpcResident' or x['name'] == ENPC[x['id']]['Column0'], (qid, x['id'])
    req = p['requirements']
    cat = req['classJobCategory']

    def place_of(x):
        pl = x.get('placement') or {}
        t = pl.get('territoryId')
        ex = bool(t and npcs(t) and (x['id'], pl.get('levelId')) in npcs(t))
        return {'id': x['id'], 'kind': x['kind'], 'name': x['name'], 'territory': t, 'levelRow': pl.get('levelId'), 'position': pl.get('position'), 'exactInstance': ex}
    steps = defaultdict(list)
    for t in p['objectives']['todos']:
        steps[t['completesSeq']].append(t)
    stl, kinds_all = [], set()
    for seq in sorted(steps):
        kinds, tg = set(), []
        for t in steps[seq]:
            roles = {(x['kind'], x['role']) for x in t['targets']}
            for x in t['targets']:
                pls = [d for d in t['levelDetails'] if d and d.get('object') == x['id']]
                if x['kind'] == 'ENpcResident' and x['role'] == 'target':
                    tg.append({'kind': 'ENpc', 'id': x['id'], 'name': x['name'],
                               'placements': [{'territory': d['territoryId'], 'levelRow': d['levelId'], 'position': d['position'],
                                               'exactInstance': bool(npcs(d['territoryId']) and (x['id'], d['levelId']) in npcs(d['territoryId']))} for d in pls]})
                elif x['kind'] == 'EObj' and x['role'] != 'area-target':
                    tg.append({'kind': 'EObj', 'id': x['id'], 'name': x['name'], 'placements': [{'territory': d['territoryId'], 'levelRow': d['levelId']} for d in pls]})
                elif x['kind'] == 'BNpcBase':
                    tg.append({'kind': 'BNpcBase', 'id': x['id'], 'name': x.get('name') or '',
                               'bnpcNameCandidates': [{'bnpcNameId': c['bnpcNameId'], 'name': c['name']} for c in x.get('bnpcNameCandidates', [])]})
            if any(k == 'BNpcBase' for k, _ in roles):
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
                    terrs[d['territoryId']].add(qid)
        kinds_all |= kinds
        stl.append({'seq': seq, 'kinds': sorted(kinds), 'todos': [{'index': t['index'], 'text': t['text'], 'qty': t['qty']} for t in steps[seq]], 'targets': tg})
    for x in (p['issuer'], p['target']):
        if (x.get('placement') or {}).get('territoryId'):
            terrs[x['placement']['territoryId']].add(qid)
    for t in p['territories']:
        terrs[t['id']].add(qid)
    for t in p['content']['territoryParams']:
        terrs[t['territoryId']].add(qid)
    for pr in p['content']['popRanges']:
        t = (pr.get('levelRow') or {}).get('territoryId')
        if t:
            terrs[t].add(qid)
    sk = defaultdict(set)
    for s in sc['scenes']:
        for x in s['steps']:
            sk[x['kind']].add(s['scene'])
    skinds = {k: sorted(v) for k, v in sorted(sk.items()) if k in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick',
                                                                  'log_message', 'system_talk', 'script_function', 'move', 'spawn', 'despawn')}
    caps = set()
    if 'kill' in kinds_all:
        caps.add('event-enemies')
    if 'interact-eobj' in kinds_all or 'area' in kinds_all:
        caps.add('eobj-interact')
    if any('情感動作' in t['text'] for s_ in stl for t in s_['todos']):
        caps.add('emote')
    if p['content']['questBattles']:
        caps.add('quest-battle')
    if p['content']['instanceContent']:
        caps.add('instance-duty')
    if p['cutscenes']:
        caps.add('cutscene')
    if 'trade' in skinds:
        caps.add('hand-over')
    if p['itemsUsed']:
        caps.add('event-item-undecoded')
    # scene map: job quests have the jobquests chain map (MEASURED data/story/jobquests); role quests are not in data/story/msq/scene-map.json
    ch = CHAIN.get(qid)
    smap, smap_src = None, None
    mp = None
    if ch:
        mp = ch[2]['scene']['map']
        smap_src = 'data/story/jobquests/%s.json chain scene.map' % ch[0]
    elif str(qid) in SM:
        mp = SM[str(qid)]
        smap_src = 'data/story/msq/scene-map.json'
    if mp:
        smap = {'complete': mp['complete'], 'basis': mp['basis'], 'acceptScenes': mp['accept']['scenes'], 'turnInScene': mp['turnIn']['scene'],
                'unassignedScenes': mp['unassignedScenes'], 'steps': [{k: s[k] for k in ('todoIndex', 'kind', 'id', 'name', 'scenes', 'basis')} for s in mp['steps']]}
    gate = []
    if ch:
        for q_ in ch[2]['questParams']:
            if q_['instruction'].startswith('QST_COMP_CHK'):
                gate.append({'instruction': q_['instruction'], 'questId': q_['value'], 'name': QUEST[q_['value']]['Name'] if q_['value'] in QUEST else None})
    jobs_adm = cat_jobs(cat['id']) if cat else None
    records[qid] = dict(
        id=qid, name=p['name'], nativeId=p['nativeId'], level=qs['ClassJobLevel.0'], genre={'id': qs['JournalGenre'], 'name': GENRE[qs['JournalGenre']]['Column3'], 'lane': JOB_GENRES[qs['JournalGenre']]},
        previous=[x['id'] for x in req['previousQuests']], previousJoin=req['previousQuestJoinMeaning'], previousNames={str(x['id']): x['name'] for x in req['previousQuests']},
        category={'id': cat['id'], 'name': cat['name'], 'jobs': jobs_adm} if cat else None, completionGate=gate,
        issuer=place_of(p['issuer']), receiver=place_of(p['target']), steps=stl,
        scriptActors=[{'id': a['id'], 'name': a['name']} for a in p['scriptActors']], scriptKinds=skinds,
        cutscenes=[{'instruction': c['instruction'], 'cutsceneId': c['cutsceneId']} for c in p['cutscenes']],
        instanceContent=[dict(i, servedAtHead=i.get('cfcId') in DUTIES_HEAD) for i in p['content']['instanceContent']], questBattles=p['content']['questBattles'],
        enemies=len(p['enemies']), itemsUsed=[{'instruction': i['instruction'], 'eventItemId': i['eventItemId'], 'name': i['name']} for i in p['itemsUsed']],
        rewards={k: p['rewards'][k] for k in ('gil', 'expFactor', 'items', 'optionalItems', 'unlocks', 'systemReward', 'emote', 'action', 'instanceContentUnlock')},
        grantsJob=(ch[2]['unlocks'].get('job') if ch else None), sceneMap=smap, sceneMapSource=smap_src, capabilities=sorted(caps), closedCapabilities=sorted(caps - set(SERVED)),
        placeName=(p.get('placeName') or {}).get('name'))

TERR = {t: terr_row(t) for t in sorted(terrs)}
for qid in IDS:
    r = records[qid]
    r['territories'] = sorted(t for t in terrs if qid in terrs[t])
    r['unservedTerritories'] = [t for t in r['territories'] if not TERR[t]['npcData']]
    B = []

    def add(code, text, label):
        B.append({'code': code, 'detail': text, 'label': label})
    if r['unservedTerritories']:
        add('territory-not-served', 'territory without NPC data in data/original-client/npcs: ' + ', '.join('%d %s' % (t, TERR[t]['placeName']) for t in r['unservedTerritories']),
            'MEASURED data/original-client/npcs/*.json file set')
    if r['closedCapabilities']:
        add('capability-not-served', 'capability not in FrontServedCapabilities %s: %s' % (SERVED, ','.join(r['closedCapabilities'])),
            'MEASURED ClientQuests.cs:%d (HEAD) + event_flow.py SUPPORTED_CAPABILITIES; INFERRED need (story record steps/script kinds)' % SRC['servedLine'])
    for qb in r['questBattles']:
        add('quest-battle', 'quest battle %s: entry placement / waves / win-lose not measured' % json.dumps(qb, ensure_ascii=False), 'MEASURED story record; OPEN')
    for ic in r['instanceContent']:
        add('instance-duty', 'instance content %s' % json.dumps(ic, ensure_ascii=False), 'MEASURED story record; %s' % ('served at HEAD' if ic['servedAtHead'] else 'duty not served at HEAD'))
    bad = [(s['seq'], t['name'], pl['territory']) for s in r['steps'] for t in s['targets'] if t['kind'] == 'ENpc' for pl in t['placements'] if not pl['exactInstance']]
    if not r['unservedTerritories'] and bad:
        add('placement-not-exact', 'target placements without exact base+instance in NPC data: %s' % bad, 'MEASURED data/original-client/npcs')
    for s in r['steps']:
        for t in s['targets']:
            if t['kind'] == 'BNpcBase':
                add('enemy-name-unbound' if not t['bnpcNameCandidates'] else 'enemy-name-reference-only',
                    'BNpcBase %d: %s' % (t['id'], 'no BNpcName candidate; name stays OPEN' if not t['bnpcNameCandidates'] else 'BNpcName candidate from reference only, placement unconfirmed'),
                    'MEASURED story record bnpcNameCandidates; OPEN')
    sm = r['sceneMap']
    if sm is None:
        add('scene-map-not-built', 'no scene map for this quest (not in data/story/msq/scene-map.json, not a jobquests chain member); scene dispatch OPEN', 'MEASURED scene-map.json key absent')
    elif not sm['complete']:
        add('scene-dispatch-open', 'scene map complete=false (%s); unassigned scenes %s' % (r['sceneMapSource'], sm['unassignedScenes']), 'MEASURED %s' % r['sceneMapSource'])
    elif sm['basis'] in ('inferred-order', 'order-dp'):
        add('scene-dispatch-inferred', 'scene map complete only by order (%s)' % sm['basis'], 'MEASURED %s; INFERRED alignment' % r['sceneMapSource'])
    if r['category'] and r['category']['name'] not in CATEGORY_NAMES:
        add('category-unrestricted', 'ClassJobCategory %d "%s" (jobs %s) is not a CategoryJobs key: QuestRules.AcceptBlock does not restrict by it' % (
            r['category']['id'], r['category']['name'], r['category']['jobs']), 'MEASURED ClientQuests.cs:%d (HEAD) + ClassJobCategory sheet' % SRC['categoryJobsLine'])
    if r['grantsJob']:
        add('job-grant-not-modelled', 'the quest grants job %s; ClassJobIds has no such job' % r['grantsJob'],
            'MEASURED ClientQuests.cs:%d (HEAD) ClassJobIds ends at NIN=30; data/story/jobquests unlocks.job' % SRC['classJobIdsLine'])
    if r['category'] and r['category']['jobs']:
        miss = sorted(a for a in r['category']['jobs'] if a not in CLASSJOB_IDS)
        if miss:
            add('job-not-modelled', 'ClassJobIds lacks %s (rules cannot test the job)' % miss, 'MEASURED ClientQuests.cs:%d (HEAD)' % SRC['classJobIdsLine'])
    if r['level'] > MAXLV:
        add('level-above-list-cap', 'Lv%d is above playable-list builder cap MAX_LEVEL=%d; character level cap OPEN' % (r['level'], MAXLV), 'MEASURED work/e25d/tools/build_playable_e25d.py (HEAD)')
    if r['completionGate']:
        add('completion-gate-outside-sheet', 'script checks completed quests %s while the Quest sheet PreviousQuest list is %s: the rules would admit the quest without them' % (
            [(g['questId'], g['name']) for g in r['completionGate']], r['previous']), 'MEASURED jobquests questParams QST_COMP_CHK_*; Quest sheet PreviousQuest')
    add('no-e25d-definition', 'no definitions-e25d object / scene dispatch exists; step types are not decoded, a playable-entry shape would invent them', 'MEASURED definitions-e25d.json (absent)')
    r['blockers'] = B
    r['blockerCodes'] = sorted({b['code'] for b in B})
    served_only = not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']
    r['servedCapabilitiesOnly'] = served_only
    r['decision'] = '要改' if served_only else '先留'
    r['owner'] = sorted(owned_by.get(qid, []))
    r['inRepo'] = {'playable': qid in playable_ids, 'definitionsE25d': qid in def_ids}

for qid in IDS:
    r = records[qid]
    d = {'schema': 'e27-dt-job-quest/1', 'lane': LANE, 'registered': False, 'enabled': False,
         'note': 'DRAFT inventory. Not in the definitions-e25d / playable-entry schema and not loadable as a catalog (flags above). Do not load.',
         'sheet': {'Name': QUEST[qid]['Name'], 'ClassJobLevel.0': QUEST[qid]['ClassJobLevel.0'], 'Expansion': QUEST[qid]['Expansion'], 'JournalGenre': QUEST[qid]['JournalGenre'],
                   'PreviousQuest': [QUEST[qid]['PreviousQuest.%d' % j] for j in range(3) if QUEST[qid]['PreviousQuest.%d' % j]], 'PreviousQuestJoin': QUEST[qid]['PreviousQuestJoin'],
                   'label': 'MEASURED Quest sheet (tc-layout.json, Quest.exh sha256 %s...)' % QUEST_EXH_SHA[:12]},
         **{k: r[k] for k in ('id', 'name', 'nativeId', 'level', 'genre', 'previous', 'previousJoin', 'previousNames', 'category', 'completionGate', 'issuer', 'receiver', 'steps', 'scriptActors',
                              'scriptKinds', 'cutscenes', 'instanceContent', 'questBattles', 'itemsUsed', 'rewards', 'grantsJob', 'sceneMap', 'sceneMapSource', 'territories', 'placeName')},
         'e27': {'decision': r['decision'], 'capabilities': r['capabilities'], 'closedCapabilities': r['closedCapabilities'], 'servedAtBuild': SERVED,
                 'servedCapabilitiesOnly': r['servedCapabilitiesOnly'], 'blockerCodes': r['blockerCodes'], 'blockers': r['blockers'],
                 'switch': 'inert: no loader, playable.json row or OF_* flag reads this folder', 'ownedByOtherLane': r['owner'], 'inRepo': r['inRepo']}}
    dump(d, QDIR / ('%d.json' % qid))

# ---- codex clue comparison (id sets only)
cj = jl(ROOT / 'work/codex/dt-base/routes/job-quests.json')
cn = jl(ROOT / 'work/codex/dt-base/routes/new-jobs.json')
mine_jobq = {i for i in IDS if records[i]['genre']['id'] in (193, 194)}
clue = {'codex job-quests.json ids': len(cj), 'ours genre 193/194 ids': len(mine_jobq),
        'only-in-codex': sorted({x['id'] for x in cj} - mine_jobq), 'only-in-ours': sorted(mine_jobq - {x['id'] for x in cj}),
        'name-mismatches': sorted(x['id'] for x in cj if x['id'] in QUEST and QUEST[x['id']]['Name'] != x['name']),
        'new-jobs.json abbrs': [x['abbr'] for x in cn], 'ours not in the Codex job-quest list (role quests)': len(set(IDS) - mine_jobq),
        'label': 'CLUE comparison only; no value taken from work/codex'}

reg = {'schema': 'e27-dt-jobs-register/1', 'lane': LANE, 'head': HEAD, 'registered': False, 'enabled': False, 'live': False,
       'switch': 'none: data only; nothing reads this folder (checker proves it)', 'servedCapabilities': SERVED, 'quests': [],
       'registerNote': 'EMPTY on purpose: every quest still has no-e25d-definition (steps/scene dispatch undecoded), unserved territories or capabilities. '
                       'servedOnlyCandidates are the quests whose derived capabilities are all served; their remaining blockers are in blockerCodes.',
       'counts': {'questsInLane': len(IDS), 'servedCapabilitiesOnly': sum(1 for r in records.values() if r['servedCapabilitiesOnly']),
                  'byGenre': dict(Counter(str(r['genre']['id']) for r in records.values()))},
       'servedOnlyCandidates': [{'id': i, 'name': records[i]['name'], 'level': records[i]['level'], 'blockerCodes': [c for c in records[i]['blockerCodes'] if c != 'no-e25d-definition']}
                                for i in IDS if records[i]['servedCapabilitiesOnly']],
       'held': [{'id': i, 'name': records[i]['name'], 'level': records[i]['level'], 'genre': records[i]['genre']['id'], 'decision': records[i]['decision'],
                 'closedCapabilities': records[i]['closedCapabilities'], 'blockerCodes': records[i]['blockerCodes']} for i in IDS],
       'ownedByOtherLane': {str(i): sorted(owned_by[i]) for i in IDS if i in owned_by},
       'inRepo': {str(i): records[i]['inRepo'] for i in IDS if records[i]['inRepo']['playable'] or records[i]['inRepo']['definitionsE25d']},
       'territories': [dict(TERR[t], quests=sorted(terrs[t])) for t in sorted(terrs)],
       'codexClue': clue,
       'outOfScopeSameExpansion': {'genre 90 幻影武器 (5 quests)': 'relic weapon content; belongs to an item/relic lane, not a job-quest chain',
                                   'genres 35/37 劇情任務 + 36/38 日常任務': 'not read in this lane (not job-specific by genre name); OPEN'}}
dump(reg, QDIR / 'register.json')

# ---------------------------------------------------------------- 4. abilities
gen = {ab: jl(ROOT / ('data/jobs/generated/%s/actions.json' % ab.lower())) for ab in JOB_ABBRS}
gtr = {ab: jl(ROOT / ('data/jobs/generated/%s/traits.json' % ab.lower())) for ab in JOB_ABBRS}
manifest = jl(ROOT / 'data/jobs/catalog-manifest.json')
CATALOG = defaultdict(list)
for f in manifest['files']:
    for a in jl(ROOT / 'data/jobs' / f).get('abilities', []):
        for aid in a.get('sourceActionIds') or []:
            CATALOG[aid].append({'file': 'data/jobs/' + f, 'abilityId': a['id'], 'jobIds': a.get('jobIds', [])})
AUTO = jl(ROOT / 'data/jobs/curated/auto-rotation-models.json')['models']
KIT = {ab: (ROOT / ('data/jobs/curated/%s.kit.json' % ab.lower())).is_file() for ab in JOB_ABBRS}
want = {a['id'] for ab in JOB_ABBRS for a in gen[ab]['actions']}
SHEET = read_sheet(EXD, 'Action', ROOT / 'tools/job_audit/schemas', row_ids=want)
ACTION_EXH_SHA = hashlib.sha256(open(EXD / 'Action.exh', 'rb').read()).hexdigest()
NEW = {'VPR', 'PCT'}


def bracket_at(a, lvl):
    for b in a['parsed']['levelBrackets']:
        if b['fromLevel'] <= lvl <= b['toLevel']:
            vals = {k: v['value'] for k, v in b['values'].items() if isinstance(v, dict) and 'value' in v}
            return {'fromLevel': b['fromLevel'], 'toLevel': b['toLevel'], 'values': vals}
    return None


mismatch = Counter()
index_jobs = []
for ab in JOB_ABBRS:
    g = gen[ab]
    jid = g['job']['id']
    lo, hi = (1, 100) if ab in NEW else (91, 100)
    rows = []
    for a in g['actions']:
        s = a['sheet']
        lvl = s['unlockLevel']
        if a['flags']['limitBreakTier'] or lvl < lo or lvl > hi or lvl == 0:
            continue
        raw = SHEET.rows[a['id']]
        for k, x, y in (('Name', raw['Name'], a['name']), ('ClassJobLevel', raw['ClassJobLevel'], lvl), ('Cast100ms', raw['Cast100ms'], round(s['castSeconds'] * 10)),
                        ('Recast100ms', raw['Recast100ms'], round(s['recastSeconds'] * 10)), ('UnlockLink', raw['UnlockLink'], s['unlockLink'] or 0),
                        ('ClassJob', raw['ClassJob'], a['owner']['classJobId'])):
            if x != y:
                mismatch[k] += 1
        ctype, cval = raw['PrimaryCostType'], raw['PrimaryCostValue']
        gcd = raw['CooldownGroup'] == 58 or raw['AdditionalCooldownGroup'] == 58
        if gcd != s['gcd']:
            mismatch['gcd'] += 1
        cat = [c for c in CATALOG.get(a['id'], []) if jid in c['jobIds'] or c['file'].endswith('job-quests.json')]
        ql = raw['UnlockLink']
        rows.append({
            'level': lvl, 'bracket': ('start-kit (below job start level %d, granted with the job)' % g['job']['startingLevel']) if lvl < g['job']['startingLevel'] else ('dt-80-100' if ab in NEW else 'dt-91-100'), 'actionId': a['id'], 'name': raw['Name'], 'owner': a['owner']['abbr'], 'roleAction': a['flags']['roleAction'], 'playerAction': a['flags']['isPlayerAction'],
            'category': s['actionCategory']['name'], 'gcd': gcd, 'castSeconds': raw['Cast100ms'] / 10.0, 'recastSeconds': raw['Recast100ms'] / 10.0,
            'cooldownGroup': raw['CooldownGroup'], 'maxCharges': raw['MaxCharges'],
            'cost': {'type': ctype, 'rawValue': cval, **({'mp': cval * 100} if ctype == 3 else {}), 'note': 'MP = rawValue x 100 for type 3 (MEASURED comment tools/job_audit/check_kit_action_sheet.py); other types uninterpreted'},
            'range': raw['Range'], 'comboPredecessor': (s['comboPredecessor'] or {}).get('name'),
            'potencyAtUnlockLevel': bracket_at(a, lvl), 'potencyAtLv100': bracket_at(a, 100),
            'potencyLabel': 'parsed from the TC description text at the named level bracket (not a sheet column)',
            'unlockQuest': ({'id': ql, 'name': QUEST[ql]['Name'] if ql in QUEST else None, 'where': 'this-lane' if ql in records else 'outside-lane'} if ql else None),
            'combat': {'implemented': bool(cat), 'catalogAbilities': [{'abilityId': c['abilityId'], 'file': c['file']} for c in cat],
                       'curatedKitFile': ('data/jobs/curated/%s.kit.json' % ab.lower()) if KIT[ab] else None,
                       'rule': 'implemented = the action id is a sourceActionIds entry of a catalog ability (data/jobs/catalog-manifest.json files) listing this ClassJob id'}})
    rows.sort(key=lambda r: (r['level'], r['actionId']))
    traits = [{'level': t['sheet']['level'], 'traitId': t['id'], 'name': t['name'], 'classJobId': t['sheet']['classJobId'], 'unlockQuest': t['sheet']['quest'],
               'implemented': 'not-assessed'} for t in gtr[ab]['traits'] if lo <= t['sheet']['level'] <= hi and t['sheet']['classJobId'] == jid]
    traits.sort(key=lambda r: (r['level'], r['traitId']))
    doc = {'schema': 'e27-dt-abilities/1', 'lane': LANE, 'head': HEAD,
           'job': {k: g['job'][k] for k in ('id', 'abbr', 'name', 'nameEnglish', 'role', 'startingLevel', 'unlockQuestId')},
           'range': {'fromLevel': lo, 'toLevel': hi, 'basis': 'new in Dawntrail: every non-limit-break row with Action.ClassJobLevel 1-100 (rows below the job start level 80 are the start kit granted with the job)' if ab in NEW else 'existing job: levels 91-100 (Dawntrail cap raise; Lv90 and below belong to earlier expansions)'},
           'autoRotationModel': AUTO.get(ab), 'rows': rows, 'traits': traits,
           'counts': {'rows': len(rows), 'playerActions': sum(1 for r in rows if r['playerAction']), 'implemented': sum(1 for r in rows if r['combat']['implemented']),
                      'roleActions': sum(1 for r in rows if r['roleAction']), 'questGranted': sum(1 for r in rows if r['unlockQuest']), 'traits': len(traits)},
           'labels': {'MEASURED': 'level, cast, recast, cost, range, UnlockLink, ClassJob, name: Action sheet row (Action.exh sha256 %s)' % ACTION_EXH_SHA,
                      'INFERRED': 'gcd (CooldownGroup/AdditionalCooldownGroup 58)', 'parsed': 'potency: TC description text parse',
                      'OPEN': 'balance of any value; trait modifier implementation; auto rotation model for this job'}}
    dump(doc, ADIR / ('%s.json' % ab))
    index_jobs.append({'abbr': ab, 'id': jid, 'new': ab in NEW, 'range': [lo, hi], 'autoRotationModel': AUTO.get(ab), **doc['counts']})
dump({'schema': 'e27-dt-abilities-index/1', 'lane': LANE, 'head': HEAD, 'actionExhSha256': ACTION_EXH_SHA, 'actionSheetAdaptation': SHEET.adaptation,
      'generatedVsSheetMismatches': dict(mismatch), 'jobs': index_jobs,
      'totals': {k: sum(j[k] for j in index_jobs) for k in ('rows', 'implemented', 'roleActions', 'questGranted', 'traits')}}, ADIR / 'index.json')
print('quests', len(IDS), 'servedOnly', [i for i in IDS if records[i]['servedCapabilitiesOnly']], 'owners', {i: sorted(v) for i, v in owned_by.items() if i in records})
print('abilities', json.dumps([(j['abbr'], j['rows'], j['implemented'], j['traits']) for j in index_jobs], ensure_ascii=False), 'mismatch', dict(mismatch))
