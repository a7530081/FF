"""E27 lane c5-ew-jobs: Endwalker (曉月之終途) job quests and the abilities gained in Lv 81-90 (read-only on the repo).
Usage: python -I -B -X utf8 build_ew_jobs.py <repo root> <output root>
Reads: Quest/ClassJobCategory/ENpcResident/TerritoryType/PlaceName sheets (named_tables exd next to the repo: ../FINAL FANTASY XIV TC), tools/story/tc-layout.json,
data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/jobquests/{SGE,RPR}.json, data/territories/served-index.json,
data/original-client/npcs/*.json, data/original-client/quests/playable.json, src/Reimagined.Runs/ClientQuests.cs, data/jobs/generated/**, data/jobs/{spec-rotations,strategies,curated,rotations},
src/**/*.cs (numeric literals only). work/codex is read as a CLUE (xrev-曉月-b review) only.
Writes <out>/data/original-client/quests/e27-ew-jobs/{register.json,inventory.json,inventory.md,<id>.json}
and   <out>/data/original-client/e27-ew-abilities/{index.json,<ABBR>.json}."""
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
QDST = os.path.join(OUT, 'data', 'original-client', 'quests', 'e27-ew-jobs')
ADST = os.path.join(OUT, 'data', 'original-client', 'e27-ew-abilities')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
import _msq_schema as sheets  # noqa: E402
from local_excel import read_sheet  # noqa: E402
EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
SCHEMAS = Path(ROOT) / 'tools' / 'job_audit' / 'schemas'
LO, HI = 81, 90
JOB_GENRES = {191: 'SGE', 192: 'RPR'}
ROLE_GENRES = {219: 'tank', 220: 'healer', 221: 'melee', 222: 'ranged-physical', 223: 'ranged-magic', 224: 'role-story'}


def load(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def dump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, encoding='utf-8', check=True).stdout.strip()


# ============================================================ A. quests ====================================================================
layout = load(os.path.join(ROOT, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
genre = sheets.read(EXD, 'JournalGenre', want={'Column3'})
enpc = sheets.read(EXD, 'ENpcResident', want={'Column0'})
tterr = sheets.read(EXD, 'TerritoryType', want={'Column0', 'Column1', 'Column5'})
place = sheets.read(EXD, 'PlaceName', want={'Column0'})
assert not sheets.MISSING_PAGES

# scope rule (the single rule, stated in STATUS): Quest.Expansion == 4 and JournalGenre in {191 SGE, 192 RPR, 219-224 role}. No per-job job-quest genre has an Expansion-4 row.
SCOPE = sorted(i for i, q in quest.items() if q['Expansion'] == 4 and (q['JournalGenre'] in JOB_GENRES or q['JournalGenre'] in ROLE_GENRES))
assert len(SCOPE) == 46, len(SCOPE)
# MEASURED: every Expansion-4 row outside genres 11/12 whose genre is a class/job quest genre (names ending 任務 that belong to a job). Listed for the record.
other_ex4_genres = sorted({(q['JournalGenre'], genre[q['JournalGenre']]['Column3']) for q in quest.values() if q['Expansion'] == 4 and q['JournalGenre'] not in (11, 12) and q['JournalGenre'] not in JOB_GENRES and q['JournalGenre'] not in ROLE_GENRES and 0 < q['ClassJobLevel.0']})
cc_sheet = read_sheet(EXD, 'ClassJobCategory', SCHEMAS)
JOB_ABBRS = [c['name'] for c in cc_sheet.columns if c['name'] not in ('Name', 'ADV') and not c['name'].startswith('Unknown')]


def cat_jobs(cid):
    r = cc_sheet.rows[cid]
    return [a for a in JOB_ABBRS if r.get(a)]


SM = load(os.path.join(ROOT, 'data', 'story', 'msq', 'scene-map.json'))['quests']
SERVED_INDEX = load(os.path.join(ROOT, 'data', 'territories', 'served-index.json'))['territories']
BYID = {v['territoryId']: dict(bg=k, **v) for k, v in SERVED_INDEX.items()}
_cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
SERVED = set(re.findall(r'"([^"]+)"', next(l for l in _cs.splitlines() if ' FrontServedCapabilities = ' in l)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
from e27_defaults import snapshot
CAPABILITIES, DEFAULT_NPCS = snapshot(ROOT)
if SERVED != CAPABILITIES:
    raise ValueError('Capability drift')
_blk = _cs[_cs.index('CombatCategories = new'):]
_blk = _blk[:_blk.index('};')]
CATEGORY_JOBS_KEYS = set(re.findall(r'\["([^"]+)"\]\s*=', _blk))
PLAYABLE = load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json'))
PLAYABLE_IDS = {q['questId'] for q in PLAYABLE['quests']}
PLAYABLE_KINDS = set()
for _q in PLAYABLE_IDS:
    _p = os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % _q)
    if os.path.isfile(_p):
        PLAYABLE_KINDS |= {x['kind'] for s in load(_p)['scenes'] for x in s['steps']}
JQ = {}
for ab in ('SGE', 'RPR'):
    for c in load(os.path.join(ROOT, 'data', 'story', 'jobquests', ab + '.json'))['chain']:
        JQ[c['id']] = (ab, c)
_np = {}


def npcs(t):
    if t not in _np:
        p = os.path.join(ROOT, 'data', 'original-client', 'npcs', '%d.json' % t)
        if t in DEFAULT_NPCS:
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


inv, terrs = [], {}
for qid in SCOPE:
    p = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid))
    qs = quest[qid]
    assert p['name'] == qs['Name'], qid
    assert p['requirements']['classJobLevel'] == qs['ClassJobLevel.0'], qid
    assert [x['id'] for x in p['requirements']['previousQuests']] == [qs['PreviousQuest.%d' % j] for j in range(3) if qs['PreviousQuest.%d' % j]], qid
    assert p['issuer']['kind'] != 'ENpcResident' or p['issuer']['name'] == enpc[p['issuer']['id']]['Column0'], qid
    assert p['target']['kind'] != 'ENpcResident' or p['target']['name'] == enpc[p['target']['id']]['Column0'], qid
    gid = qs['JournalGenre']
    cat = p['requirements']['classJobCategory']
    r = dict(id=qid, name=p['name'], nativeId=p['nativeId'], level=p['requirements']['classJobLevel'], journal=genre[gid]['Column3'], genreId=gid,
             line=JOB_GENRES.get(gid) or ROLE_GENRES[gid], previous=[x['id'] for x in p['requirements']['previousQuests']],
             previousJoin=p['requirements']['previousQuestJoinMeaning'], questLock=p['requirements']['questLock'], acceptChecks=p['requirements']['acceptChecks'])
    r['classGate'] = dict(categoryId=cat['id'], categoryName=cat['name'], jobsAdmitted=cat_jobs(cat['id']), classJobRequired=p['requirements']['classJobRequired'],
                          categoryEnforcedByAcceptBlock=cat['name'] in CATEGORY_JOBS_KEYS,
                          basis='MEASURED: Quest sheet ClassJobCategory0 / ClassJobRequired and ClassJobCategory sheet job columns; enforcement MEASURED from the key set of ClientQuests.CategoryJobs')

    def place_of(x):
        pl = x.get('placement') or {}
        t = pl.get('territoryId')
        ex = bool(t and npcs(t) and (x['id'], pl.get('levelId')) in npcs(t)[0])
        return dict(id=x['id'], name=x['name'], territory=t, levelRow=pl.get('levelId'), position=pl.get('position'), exactInstance=ex)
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
                    tg.append(dict(kind='BNpcBase', id=x['id'], name=x.get('name') or ''))
            if ('BNpcBase', 'enemy') in roles:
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
    r['territories'] = sorted(t for t in terrs if qid in terrs[t])
    r['questBattles'] = p['content']['questBattles']
    r['instanceContent'] = p['content']['instanceContent']
    r['cutscenes'] = [dict(instruction=c['instruction'], cutsceneId=c['cutsceneId']) for c in p['cutscenes']]
    r['itemsUsed'] = [dict(instruction=i['instruction'], eventItemId=i['eventItemId'], name=i['name']) for i in p['itemsUsed']]
    r['enemies'] = len(p['enemies'])
    r['popRanges'] = len(p['content']['popRanges'])
    r['rewards'] = dict(gil=p['rewards']['gil'], expFactor=p['rewards']['expFactor'], items=p['rewards']['items'], optionalItems=p['rewards']['optionalItems'],
                        unlocks=p['rewards']['unlocks'], systemReward=p['rewards']['systemReward'], emote=p['rewards']['emote'], action=p['rewards']['action'],
                        otherReward=p['rewards']['otherReward'], instanceContentUnlock=p['rewards']['instanceContentUnlock'])
    sk = defaultdict(list)
    for s in sc['scenes']:
        for x in s['steps']:
            sk[x['kind']].append(s['scene'])
    r['scriptKinds'] = {k: sorted(set(v)) for k, v in sorted(sk.items())}
    jq = JQ.get(qid)
    if jq:
        ab, c = jq
        r['jobQuestRow'] = dict(job=ab, unlocks=c['unlocks'], sceneMapComplete=c['scene']['map']['complete'], sceneMapBasis=c['scene']['map'].get('basis'),
                                runnable=c['runnable'], kills=len(c['kills']), source='data/story/jobquests/%s.json (project projection of the same Quest rows)' % ab)
        assert c['name'] == p['name'] and c['level'] == r['level'], qid
    caps = set()
    if 'kill' in {k for s in stl for k in s['kinds']}:
        caps.add('event-enemies')
    if {'interact-eobj', 'area'} & {k for s in stl for k in s['kinds']}:
        caps.add('eobj-interact')
    if any('情感動作' in t['text'] for s_ in stl for t in s_['todos']):
        caps.add('emote')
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
QSET = {r['id'] for r in inv}
OUTSIDE_PREV = sorted({p for r in inv for p in r['previous'] if p not in QSET})


def prereq_reachable(qid, seen=()):
    """MEASURED model: a quest is reachable on the current route only if it is in playable.json (and its previous quests are)."""
    return qid in PLAYABLE_IDS


for r in inv:
    r['unservedTerritories'] = [t for t in r['territories'] if not TERR[t]['npcData']]
    blockers, kinds = [], []
    ext = [p for p in r['previous'] if p not in QSET and p not in PLAYABLE_IDS]
    if ext:
        blockers.append('prerequisite outside this lane and not in playable.json (MEASURED set difference): %s' % ext)
        kinds.append('prerequisite-unreachable')
    inl = [p for p in r['previous'] if p in QSET]
    if inl:
        blockers.append('prerequisite inside this lane (all registered together or none): %s' % inl)
    if not r['classGate']['categoryEnforcedByAcceptBlock'] and r['classGate']['categoryName'] != '所有職業':
        blockers.append('class gate %d %s admits %s; ClientQuests.CategoryJobs has no entry for this category name, so AcceptBlock does not restrict by job (MEASURED ClientQuests.cs)'
                        % (r['classGate']['categoryId'], r['classGate']['categoryName'], ','.join(r['classGate']['jobsAdmitted'])))
        kinds.append('class-gate-unenforced')
    if r['classGate']['classJobRequired']:
        blockers.append('Quest.ClassJobRequired = %d: AcceptBlock has no ClassJobRequired check (MEASURED: only StartClassJobId and CategoryJobs are read)' % r['classGate']['classJobRequired'])
        kinds.append('class-required-unenforced')
    if r.get('jobQuestRow') and r['jobQuestRow']['unlocks'].get('job'):
        blockers.append('quest grants the job %s and soul crystal %s (otherReward); no served capability delivers a job unlock (OPEN)'
                        % (r['jobQuestRow']['unlocks']['job'], (r['jobQuestRow']['unlocks'].get('soulCrystal') or {}).get('name')))
        kinds.append('job-unlock-unserved')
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
    jr = r.get('jobQuestRow')
    if jr:
        if not jr['sceneMapComplete']:
            blockers.append('scene dispatch not complete in data/story/jobquests (scene.map.complete=false)')
            kinds.append('scene-dispatch-open')
        else:
            blockers.append('scene.map complete=true with basis %s (data/story/jobquests); which scene the server plays per interaction is not measured on the client (OPEN)' % jr['sceneMapBasis'])
            kinds.append('scene-dispatch-inferred')
    else:
        blockers.append('no scene-map entry: data/story/msq/scene-map.json covers MSQ only (id absent: %s) and data/story/jobquests holds only SGE/RPR; scene dispatch OPEN' % (str(r['id']) not in SM))
        kinds.append('scene-dispatch-open')
    _sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % r['id']))
    extra = sorted({x['kind'] for s in _sc['scenes'] for x in s['steps']} - PLAYABLE_KINDS)
    r['scriptKindsBeyondServed'] = extra
    if extra:
        blockers.append('client script step kinds that no quest in playable.json uses (MEASURED set difference; whether the server must answer them is OPEN): ' + ', '.join(extra))
        kinds.append('script-kind-unverified')
    sb = [dict(seq=s['seq'], todo=t['text']) for s in r['steps'] if 'standby' in s['kinds'] for t in s['todos']]
    if sb:
        blockers.append('standing-by (ToDo standingBy) steps, server meaning OPEN: %s' % json.dumps(sb, ensure_ascii=False))
        kinds.append('standby-step')
    if any(b.get('kind') == 'BNpcBase' for s in r['steps'] for b in s['targets']):
        blockers.append('kill targets are BNpcBase only; no BNpcName binding or placement evidence (OPEN)')
        kinds.append('kill-binding-open')
    if r['id'] == 70115:
        blockers.append('OPEN join semantics: PreviousQuest = 69643 (防護) + 69649 (治療) + 69655 (近戰), join "all"; the 遠程物理 69661 and 遠程魔法 69667 lines are not in the three slots. '
                        'Read literally no single-role character can satisfy "all"; the real rule is not in the local sheets read here and is not guessed.')
        kinds.append('prerequisite-semantics-open')
    r['blockers'], r['blockerKinds'] = blockers, sorted(set(kinds))
    r['registrable'] = not [k for k in r['blockerKinds']]

registered = [r for r in inv if r['registrable']]
head = sys.argv[3] if len(sys.argv) == 4 else git('rev-parse', '--short', 'HEAD')
if not re.fullmatch('[0-9a-f]{7,40}', head):
    raise ValueError('Invalid git revision')

# draft definitions: every quest of the lane (served-capability-only ones are marked, all stay inert)
for r in inv:
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % r['id']))
    scenes = {}
    for s in sc['scenes']:
        keys = sorted({x['speakerKey'] for x in s['steps'] if x['kind'] == 'talk' and x.get('speakerKey')})
        kd = sorted({x['kind'] for x in s['steps'] if x['kind'] in ('cutscene', 'trade', 'yes_no', 'menu', 'quest_offer', 'quest_accepted', 'quest_reward', 'quest_completed', 'script_function', 'spawn')})
        cuts = sorted({c for x in s['steps'] if x['kind'] == 'cutscene' for c in x.get('cutsceneIds', [])})
        scenes[str(s['scene'])] = dict(speakerKeys=keys, kinds=kd, cutsceneIds=cuts)
    d = dict(schema='e27-c5-ew-jobs-definition-draft/1', registered=False, enabled=False,
             note='Draft only, inert. Not a playable-catalog entry: scene dispatch (which scene the server plays for which actor at which sequence) is not measured on the client. Do not load.',
             questId=r['id'], name=r['name'], nativeId=r['nativeId'], level=r['level'], journal=r['journal'], line=r['line'], previous=r['previous'], previousJoin=r['previousJoin'],
             classGate=r['classGate'], issuer=r['issuer'], receiver=r['receiver'], steps=r['steps'], capabilities=r['capabilities'], cutscenes=r['cutscenes'],
             itemsUsed=r['itemsUsed'], questBattles=r['questBattles'], instanceContent=r['instanceContent'], rewards=r['rewards'], scenes=scenes,
             jobQuestRow=r.get('jobQuestRow'), e27=dict(blockers=r['blockers'], blockerKinds=r['blockerKinds'], onlyServedCapabilities=not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']))
    dump(d, os.path.join(QDST, '%d.json' % r['id']))

# ============================================================ B. abilities =================================================================
act = read_sheet(EXD, 'Action', SCHEMAS)
trt = read_sheet(EXD, 'Trait', SCHEMAS)
gidx = load(os.path.join(ROOT, 'data', 'jobs', 'generated', 'index.json'))
JOBS = {j['abbr']: j for j in gidx['jobs']}
CATEGORY = {}


def ints_with_keys(o, key=None, acc=None):
    acc = {} if acc is None else acc
    if isinstance(o, dict):
        for k, v in o.items():
            ints_with_keys(v, k, acc)
    elif isinstance(o, list):
        for v in o:
            ints_with_keys(v, key, acc)
    elif isinstance(o, int) and not isinstance(o, bool):
        acc.setdefault(o, set()).add(key)
    return acc


EVIDENCE = {}
for ab in JOBS:
    ev = {}
    for tag, kind, name in (('specRotation', 'spec-rotations', ab.lower() + '.json'), ('strategy', 'strategies', ab.lower() + '.json'), ('curatedCatalog', 'curated', ab.lower() + '.json'),
                            ('curatedKit', 'curated', ab.lower() + '.kit.json'), ('research', 'rotations', ab.lower() + '.json')):
        p = os.path.join(ROOT, 'data', 'jobs', kind, name)
        ev[tag] = (('data/jobs/%s/%s' % (kind, name)), ints_with_keys(load(p))) if os.path.isfile(p) else (None, {})
    EVIDENCE[ab] = ev
CODE = defaultdict(set)
for dp, dn, fn in os.walk(os.path.join(ROOT, 'src')):
    dn[:] = [d for d in dn if d not in ('bin', 'obj')]
    for f in fn:
        if f.endswith('.cs'):
            rel = os.path.relpath(os.path.join(dp, f), ROOT).replace('\\', '/')
            for m in re.finditer(r'(?<![0-9A-Za-z_.])([0-9]{3,6})(?![0-9A-Za-z_.])', open(os.path.join(dp, f), encoding='utf-8-sig').read()):
                CODE[int(m.group(1))].add(rel)


def impl(ab, aid):
    ev = EVIDENCE[ab]
    hit = {t: sorted(k for k in v[1][aid] if k) for t, v in ev.items() if aid in v[1]}
    files = {t: ev[t][0] for t in hit}
    if 'specRotation' in hit or 'strategy' in hit:
        state = 'rotation-data'
    elif 'curatedCatalog' in hit or 'curatedKit' in hit:
        state = 'curated-only'
    elif 'research' in hit:
        state = 'research-only'
    else:
        state = 'absent'
    return dict(state=state, files=files, keysAtHit=hit, codeLiteralFiles=sorted(CODE.get(aid, [])),
                basis='MEASURED: the action id occurs as a JSON number in the listed file(s) / as a numeric literal in the listed .cs files; presence is not proof the engine plays it (no engine run in this lane)')


def sheet_action(aid):
    r = act.rows[aid]
    return r


unl_exp = {}
for ab, j in JOBS.items():
    q = j.get('unlockQuestId')
    unl_exp[ab] = quest[q]['Expansion'] if q in quest else None
jobs_out, covered = [], set()
for ab, j in JOBS.items():
    ga = load(os.path.join(ROOT, 'data', 'jobs', 'generated', j['files']['actions']))
    gt = load(os.path.join(ROOT, 'data', 'jobs', 'generated', j['files']['traits']))
    rows = []
    for a in ga['actions']:
        u = a['sheet']['unlockLevel']
        if not (u and LO <= u <= HI):
            continue
        s = a['sheet']
        sr = sheet_action(a['id'])
        assert sr['Name'] == a['name'] and sr['ClassJobLevel'] == u, a['id']
        brs = []
        for b in (a.get('parsed') or {}).get('levelBrackets', []):
            if b['toLevel'] >= u and b['fromLevel'] <= HI:
                brs.append(dict(fromLevel=b['fromLevel'], toLevel=b['toLevel'], values={k: v['value'] for k, v in b['values'].items()}, confidence={k: v['confidence'] for k, v in b['values'].items()}))
        rows.append(dict(id=a['id'], nameTc=a['name'], level=u, ownedByThisJob=a['owner']['ownedByThisJob'], ownedByBaseClass=a['owner']['ownedByBaseClass'],
                         sheetClassJob=sr['ClassJob'], sheetClassJobCategory=sr['ClassJobCategory'], isPlayerAction=sr['IsPlayerAction'], isRoleAction=sr['IsRoleAction'], isPvP=sr['IsPvP'],
                         actionCategory=s['actionCategory'], gcd=s['gcd'], castSeconds=s['castSeconds'], recastSeconds=s['recastSeconds'], maxCharges=s['maxCharges'],
                         cooldownGroup=s['cooldownGroup'], primaryCost=dict(type=s['primaryCost']['type'], value=s['primaryCost']['value']) if s['primaryCost'] else None,
                         secondaryCost=dict(type=s['secondaryCost']['type'], value=s['secondaryCost']['value']) if s['secondaryCost'] else None,
                         comboPredecessor=s.get('comboPredecessor'), potencyByBracket=brs,
                         potencyBasis='parsed from the TC Action description text (data/jobs/generated); the installed client is the 7.x kit, so these are NOT the Endwalker-era (6.x) numbers; null/empty = not parsed',
                         implementation=impl(ab, a['id'])))
        covered.add(a['id'])
    trows = []
    for t in gt['traits']:
        lv = t['sheet']['level']
        if lv and LO <= lv <= HI:
            sr = trt.rows[t['id']]
            assert sr['Name'] == t['name'] and sr['Level'] == lv, t['id']
            trows.append(dict(id=t['id'], nameTc=t['name'], level=lv, classJobId=t['sheet']['classJobId'], quest=t['sheet']['quest'], value=t['sheet']['value'],
                              mentionsActionIds=sorted({i for m in t['parsed']['mentionsActions'] for i in m['actionIds']})))
    rows.sort(key=lambda x: (x['level'], x['id']))
    trows.sort(key=lambda x: (x['level'], x['id']))
    if rows or trows:
        jr = dict(schema='e27-ew-abilities-job/1', job=dict(id=j['id'], abbr=ab, name=j['name'], role=j['role'], startingLevel=j['startingLevel'], unlockQuestId=j['unlockQuestId'],
                                                           unlockQuestExpansion=unl_exp[ab], introducedAfterEndwalker=unl_exp[ab] == 5),
                  levelRange=[LO, HI], source='data/jobs/generated/%s (TC Action/Trait sheets; every row re-checked against the sheet by the builder and by check_ew_jobs.py)' % ab.lower(),
                  actions=rows, traits=trows)
        dump(jr, os.path.join(ADST, '%s.json' % ab))
        jobs_out.append(dict(abbr=ab, id=j['id'], role=j['role'], actions=len(rows), traits=len(trows), introducedAfterEndwalker=unl_exp[ab] == 5,
                             byState={s: sum(1 for x in rows if x['implementation']['state'] == s) for s in ('rotation-data', 'curated-only', 'research-only', 'absent')}))
# every non-PvP player Action row with ClassJobLevel 81-90 in the sheet: all must be in a job table except the gatherer rows (ClassJob 16-18)
sheet_set = {i: r for i, r in act.rows.items() if LO <= r['ClassJobLevel'] <= HI and r['IsPlayerAction'] and not r['IsPvP']}
missing = sorted(set(sheet_set) - covered)
out_scope = [dict(id=i, nameTc=sheet_set[i]['Name'], level=sheet_set[i]['ClassJobLevel'], sheetClassJob=sheet_set[i]['ClassJob'], reason='gatherer ClassJob 16-18 (not a combat job; no data/jobs/generated file)') for i in missing]
assert all(o['sheetClassJob'] in (16, 17, 18) for o in out_scope), out_scope
tsheet = {i: r for i, r in trt.rows.items() if LO <= r['Level'] <= HI and r['ClassJob'] in {j['id'] for j in JOBS.values()}}
tmiss = sorted(i for i in tsheet if not any(i in {t['id'] for t in load(os.path.join(ADST, '%s.json' % a))['traits']} for a in [x['abbr'] for x in jobs_out]))
index = dict(schema='e27-ew-abilities-index/1', head=head, levelRange=[LO, HI],
             rule='Rows = data/jobs/generated actions whose Action.ClassJobLevel (unlockLevel) is 81-90, every combat job in generated/index.json; plus Trait rows Level 81-90 of those jobs. '
                  'Lv70-80 kits of 賢者/奪魂者 (new jobs of this expansion) are NOT in this table (owner/integrator decision, see STATUS).',
             jobs=jobs_out, totals=dict(actions=sum(j['actions'] for j in jobs_out), traits=sum(j['traits'] for j in jobs_out)),
             sheetPlayerActionRows=len(sheet_set), outOfScopeGatherers=out_scope, traitsMissing=tmiss,
             implementationStates=dict(zip(('rotation-data', 'curated-only', 'research-only', 'absent'),
                                           ('id is a number in data/jobs/spec-rotations/<job>.json or strategies/<job>.json (engine input data)',
                                            'only in data/jobs/curated/<job>[.kit].json',
                                            'only in data/jobs/rotations/<job>.json (research, not engine input)',
                                            'in none of them')),),
             )
assert not tmiss, tmiss
dump(index, os.path.join(ADST, 'index.json'))

# ============================================================ C. register / inventory ======================================================
reg = dict(schema='e27-c5-ew-jobs-register/1', lane='c5-ew-jobs', head=head, registered=False, enabled=False, live=False,
           note='Inert data. Nothing reads data/original-client/quests/e27-ew-jobs. quests[] lists only quests with every served capability, every territory served, a complete scene dispatch, '
                'a reachable prerequisite chain and an enforced class gate. Empty = nothing is safe to register.',
           scope=dict(rule='Quest.Expansion = 4 and JournalGenre in 191 賢者任務, 192 奪魂者任務, 219-224 職能(劇情)任務：曉月之章', count=len(SCOPE), ids=SCOPE),
           servedCapabilities=sorted(SERVED), categoryJobsKeys=sorted(CATEGORY_JOBS_KEYS), playableScriptKinds=sorted(PLAYABLE_KINDS),
           quests=[r['id'] for r in registered],
           onlyServedCapabilityDrafts=[r['id'] for r in inv if not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']],
           prerequisitesOutside=OUTSIDE_PREV,
           notRegistered=[dict(id=r['id'], name=r['name'], blockerKinds=r['blockerKinds']) for r in inv if not r['registrable']],
           territories=[dict(TERR[t], quests=sorted(terrs[t])) for t in sorted(terrs)])
dump(reg, os.path.join(QDST, 'register.json'))
dump(dict(schema='e27-c5-ew-jobs-inventory/1', head=head, quests=inv), os.path.join(QDST, 'inventory.json'))
L = ['| id | TC name | Lv | line | previous (join) | class gate (category -> jobs) | issuer -> receiver | steps | capabilities (closed) | QB / duty | blocker kinds |', '|---|---|---|---|---|---|---|---|---|---|---|']
for r in inv:
    g = r['classGate']
    L.append('| %d | %s | %d | %s | %s (%s) | %d %s -> %s%s | %s -> %s | %s | %s (%s) | %s | %s |' % (
        r['id'], r['name'], r['level'], r['line'], ','.join(map(str, r['previous'])) or '-', r['previousJoin'], g['categoryId'], g['categoryName'], ','.join(g['jobsAdmitted']),
        '; required job %d' % g['classJobRequired'] if g['classJobRequired'] else '', r['issuer']['name'], r['receiver']['name'],
        ' '.join('%d:%s' % (s['seq'], '+'.join(s['kinds']) or '?') for s in r['steps']), ','.join(r['capabilities']) or '-', ','.join(r['closedCapabilities']) or 'none',
        '; '.join(['QB %s' % q['questBattleId'] for q in r['questBattles']] + ['IC %s' % i['instanceContentId'] for i in r['instanceContent']]) or '-', ','.join(r['blockerKinds']) or 'none'))
open(os.path.join(QDST, 'inventory.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
print('quests', len(inv), 'registered', [r['id'] for r in registered], 'servedOnly', reg['onlyServedCapabilityDrafts'], 'ability rows', index['totals'], 'outOfScope', len(out_scope))
