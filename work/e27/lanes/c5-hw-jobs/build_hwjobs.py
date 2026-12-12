"""c5-hw-jobs lane builder (PATCH LANE, read-only on the repo).

Usage: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/c5-hw-jobs/build_hwjobs.py <stage dir OUTSIDE the repo>

Writes (to <stage>):
  data/original-client/quests/e27-hw-jobs/<questId>.json   draft definitions (do-not-load shape), one per held combat-job quest
  data/original-client/quests/e27-hw-jobs/register.json
  data/original-client/e27-hw-abilities/<JOB>.json, index.json
The two checkers (check_hw_jobs.py, check_hw_abilities.py) and the self tests are copied from the lane folder by make_patch.py.

Reads: Quest sheet (tools/story/tc-layout.json hash-pinned layout), Action sheet (tools/job_audit/local_excel.py), data/story/jobquests/*.json,
data/jobs/generated/<job>/{actions,traits}.json, data/jobs/catalog-manifest.json + catalog files, data/jobs/curated/<job>.kit.json,
src/Reimagined.Runs/ClientQuests.cs, work/original-client-run/event_flow.py, data/territories/served-index.json, other lane patches (ownership only).
work/codex is a CLUE only (id-set comparison); nothing under work/codex is run.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LANE = 'c5-hw-jobs'
OUT = Path(sys.argv[1]).resolve()
assert ROOT not in OUT.parents and OUT != ROOT, 'stage dir must be outside the repo'
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
sys.path.insert(0, str(ROOT / 'tools' / 'story'))
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
import _msq_schema as sheets  # noqa: E402
from local_excel import read_sheet  # noqa: E402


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
    return subprocess.run(['git', '-C', str(ROOT)] + list(a), capture_output=True, encoding='utf-8', check=True).stdout.strip()


HEAD = git('rev-parse', 'HEAD')
QDIR = OUT / 'data' / 'original-client' / 'quests' / 'e27-hw-jobs'
ADIR = OUT / 'data' / 'original-client' / 'e27-hw-abilities'

# ---------------------------------------------------------------- 0. served capabilities, job ids, category table (MEASURED from source text)
cs = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8-sig')
cs_lines = cs.splitlines()
served_line = next(i for i, l in enumerate(cs_lines) if ' FrontServedCapabilities = ' in l)
SERVED = sorted(re.findall(r'"([^"]+)"', cs_lines[served_line]))
py = (ROOT / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
m = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', py, re.M)
assert sorted(re.findall(r"'([^']+)'", m.group(1))) == SERVED, 'front and rules served sets differ'
cj_start = next(i for i, l in enumerate(cs_lines) if 'ClassJobIds = new Dictionary<string, int>' in l)
CLASSJOB_IDS = {k: int(v) for k, v in re.findall(r'\["([A-Z]{3})"\]\s*=\s*(\d+)', '\n'.join(cs_lines[cj_start:cj_start + 4]))}
cat_start = next(i for i, l in enumerate(cs_lines) if 'CategoryJobs = new Dictionary<string, string[]>' in l)
CATEGORY_JOBS = {}
for l in cs_lines[cat_start:cat_start + 12]:
    for k, v in re.findall(r'\["([^"]+)"\]\s*=\s*\[([^\]]*)\]', l):
        CATEGORY_JOBS[k] = re.findall(r'"([A-Z]{3})"', v)
CATEGORY_ABBRS = sorted({a for v in CATEGORY_JOBS.values() for a in v})
MAX_LEVEL_LIST = int(re.search(r'^MAX_LEVEL = (\d+)', (ROOT / 'work/e25d/tools/build_playable_e25d.py').read_text(encoding='utf-8'), re.M).group(1))
SRC = {'servedLine': served_line + 1, 'classJobIdsLine': cj_start + 1, 'categoryJobsLine': cat_start + 1}

# ---------------------------------------------------------------- 1. Quest sheet (hash-pinned layout)
layout = jl(ROOT / 'tools/story/tc-layout.json')['sheets']['Quest']
QUEST_EXH_SHA = hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest()
assert QUEST_EXH_SHA == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
QUEST = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
assert not sheets.MISSING_PAGES
GENRE = sheets.read(EXD, 'JournalGenre', want={'Column3'})

# ---------------------------------------------------------------- 2. the Heavensward job chains
CRAFT_GATHER = {'CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL', 'MIN', 'BTN', 'FSH'}
LIMITED = {'BLU'}
CHAINS = {}
for f in sorted(glob.glob(str(ROOT / 'data/story/jobquests/*.json'))):
    if f.endswith('index.json'):
        continue
    d = jl(f)
    CHAINS[d['classJob']['abbr']] = d
HW = OrderedDict()           # id -> {'jobs': [abbr], 'chain': entry}
for ab, d in CHAINS.items():
    for c in d['chain']:
        if QUEST[c['id']]['Expansion'] == 1:
            e = HW.setdefault(c['id'], {'jobs': [], 'chain': c})
            e['jobs'].append(ab)
HW_ALL = sorted(HW)
assert len(HW_ALL) == 166, len(HW_ALL)

# the three lead-in quests (direct previous of the first Lv50 job quest; not members of data/story/jobquests chains)
LEADINS = {}
for ab, first in (('MCH', 67232), ('DRK', 67589), ('AST', 67548)):
    prev = [p['id'] for p in next(c for c in CHAINS[ab]['chain'] if c['id'] == first)['previousQuests']]
    assert len(prev) == 1 and prev[0] not in HW, (ab, prev)
    LEADINS[prev[0]] = ab
for q in LEADINS:
    assert QUEST[q]['Expansion'] == 1, q

# ---------------------------------------------------------------- 3. what other lanes / the repo already own (ownership scan only)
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
    for p in glob.glob(str(lane_root / lane / '**' / 'e27-*' / '*.json'), recursive=True):
        n = Path(p).stem
        if n.isdigit():
            owned_by[int(n)].add(lane)
playable_ids = {q['questId'] for q in jl(ROOT / 'data/original-client/quests/playable.json')['quests']}
def_ids = {q['questId'] for q in jl(ROOT / 'data/original-client/quests/definitions-e25d.json')['quests']}
SIBLINGS = sorted(l for l in os.listdir(lane_root) if (lane_root / l).is_dir() and re.match(r'^(c5-hw|c5-sys-blue|x-hw)', l))

# ---------------------------------------------------------------- 4. classification and the definition files
SERVED_INDEX = jl(ROOT / 'data/territories/served-index.json')['territories']
SERVED_TERR = {v['territoryId'] for v in SERVED_INDEX.values()}
QB_FILES = {int(Path(p).stem) for p in glob.glob(str(ROOT / 'data/original-client/quest-battles/*.json')) if Path(p).stem.isdigit()}
CFC_FILES = {int(Path(p).stem.split('-')[1]) for p in glob.glob(str(ROOT / 'data/original-client/duties/cfc-*.json'))}


def tgt(t):
    r = {'id': t['id'], 'kind': t['kind'], 'role': t['role'], 'name': t.get('name', '')}
    if t['kind'] == 'BNpcBase':
        r['layoutInstanceId'] = t.get('layoutInstanceId')
        r['bnpcNameCandidates'] = [{'bnpcNameId': c['bnpcNameId'], 'name': c['name'], 'territoryId': c['territoryId']} for c in t.get('bnpcNameCandidates', [])]
        r['bnpcNameBasis'] = t.get('bnpcNameBasis')
    return r


def derive(c):
    """capabilities the quest needs (conservative reading of the step-type mapping in work/e25d/tools/build_playable_e25d.py:222-262), with refs."""
    need = defaultdict(list)
    for td in c['objectives']['todos']:
        for t in td['targets']:
            ref = 'todo %d' % td['index']
            if t['kind'] == 'BNpcBase' or t['role'] in ('enemy-group', 'enemy-target'):
                need['event-enemies'].append(ref)
            if t['kind'] == 'EObj':
                need['eobj-interact'].append(ref)
            if t['role'] == 'content-result':
                need['instance-duty'].append(ref)
    for s in c['objectives']['sequences']:
        for l in s['listeners']:
            ref = 'seq %d' % s['seq']
            if l['kind'] == 'BNpcBase':
                need['event-enemies'].append(ref)
            if l['kind'] == 'EObj' and l['role'] == 'target':
                need['eobj-interact'].append(ref)
    if c['questBattles']:
        need['quest-battle'].append('questBattles')
    if c['instances']:
        need['instance-duty'].append('instances')
    ev = [p['instruction'] for p in c['questParams'] if p['instruction'].startswith('EVENT_ACTION')]
    if ev:
        need['event-action-undecoded'].append(','.join(ev))
    if c['itemsUsed']:
        need['event-item-undecoded'].append('itemsUsed')
    if c['cutscenes'] or c['scene']['cutsceneCalls']:
        need['cutscene'].append('cutscenes')
    return {k: sorted(set(v)) for k, v in need.items()}


# codes that are data-authoring steps only (decode the step types / rerun the e25d builder / measure the scene order); '要改' = served-only AND nothing else
DATA_STEP_CODES = {'level-above-list-cap', 'scene-map-order-only', 'scene-map-unassigned', 'enemy-name-reference-only'}


def blockers_for(c, jobs):
    B = []

    def add(code, detail, label, refs=None):
        B.append({'code': code, 'detail': detail, 'label': label, **({'refs': refs} if refs else {})})
    need = derive(c)
    unserved = sorted(set(need) - set(SERVED))
    for cap in unserved:
        add('capability-not-served', 'capability %s is needed and is not in FrontServedCapabilities / SUPPORTED_CAPABILITIES %s' % (cap, SERVED),
            'MEASURED ClientQuests.cs:%d + event_flow.py:376 (served set); INFERRED need (data/story/jobquests objectives, e25d step-type mapping)', need[cap])
    terr = {c['issuer']['territoryId'], c['target']['territoryId']}
    for td in c['objectives']['todos']:
        for ld in td['levelDetails']:
            terr.add(ld['territoryId'])
    unsv = sorted(t for t in terr if t not in SERVED_TERR)
    if unsv:
        add('territory-not-served', 'territories without served NPC/placement data: %s' % unsv, 'MEASURED data/territories/served-index.json', unsv)
    mp = c['scene']['map']
    bases = sorted({str(s['basis']) for s in mp.get('steps', [])})
    if not mp['complete']:
        add('scene-map-incomplete', 'scene map complete=false (basis %s); scene dispatch not determined' % bases, 'MEASURED data/story/jobquests scene.map')
    elif any(b in ('inferred-order', 'order-dp') for b in bases):
        add('scene-map-order-only', 'scene map complete only by order (%s); the client may disagree' % bases, 'MEASURED scene.map steps[].basis; INFERRED alignment')
    if mp.get('unassignedScenes'):
        add('scene-map-unassigned', 'unassigned scenes %s' % mp['unassignedScenes'], 'MEASURED scene.map.unassignedScenes')
    names_open = sorted({t['id'] for td in c['objectives']['todos'] for t in td['targets'] if t['kind'] == 'BNpcBase' and not t.get('bnpcNameCandidates')})
    if names_open:
        add('enemy-name-unbound', 'BNpcBase %s have no BNpcName candidate (quest LGB layer not captured); names stay OPEN' % names_open,
            'MEASURED data/story/jobquests bnpcNameBasis; OPEN', names_open)
    named = sorted({t['id'] for td in c['objectives']['todos'] for t in td['targets'] if t['kind'] == 'BNpcBase' and t.get('bnpcNameCandidates')})
    if named:
        add('enemy-name-reference-only', 'BNpcBase %s have a reference-derived BNpcName candidate; placement not confirmed' % named, 'INFERRED (bnpcNameBasis, reference-derived)', named)
    for qb in c['questBattles']:
        qid = qb['questBattleId']
        add('quest-battle', 'quest battle %d (%s): entry placement / waves / win-lose not in a measured source; layout file %s' % (
            qid, qb.get('territoryNames'), 'present (reference candidate)' if qid in QB_FILES else 'absent in data/original-client/quest-battles'), 'MEASURED quest-battles dir; OPEN', [qid])
    for ins in c['instances']:
        add('instance-duty', 'instance %s: the quest step needs the duty cleared; duty file %s' % (json.dumps(ins, ensure_ascii=False)[:160], 'see c5-hw-duties'),
            'MEASURED data/story/jobquests instances; OPEN')
    if c['itemsUsed']:
        add('event-items-unresolved', 'event items used: %s' % json.dumps(c['itemsUsed'], ensure_ascii=False)[:200], 'MEASURED data/story/jobquests itemsUsed; names/rules OPEN')
    if need.get('event-action-undecoded'):
        add('event-action-undecoded', 'EVENT_ACTION params %s: the step type (interact / emote / use-action) is not decoded for this quest' % need['event-action-undecoded'], 'MEASURED questParams; OPEN')
    miss_job = sorted(a for a in jobs if a not in CLASSJOB_IDS)
    if miss_job:
        add('job-not-modelled', 'ClassJobIds has no %s (ARR numbering up to NIN 30); AcceptBlock cannot test the job and the job cannot be selected' % miss_job,
            'MEASURED ClientQuests.cs:%d' % SRC['classJobIdsLine'])
    nocat = sorted(a for a in jobs if a not in CATEGORY_ABBRS)
    if nocat:
        add('category-unrestricted', 'no CategoryJobs entry admits %s: an unknown quest category does not restrict, so any job could accept' % nocat,
            'MEASURED ClientQuests.cs:%d' % SRC['categoryJobsLine'])
    if c['level'] > MAX_LEVEL_LIST:
        add('level-above-list-cap', 'Lv%d is above the playable-list builder cap MAX_LEVEL=%d' % (c['level'], MAX_LEVEL_LIST), 'MEASURED work/e25d/tools/build_playable_e25d.py:80; character cap OPEN')
    if c['unlocks'].get('job'):
        add('job-grant-not-modelled', 'the quest grants a job (%s); no rule reads Quest.ClassJobUnlock for HW jobs' % json.dumps(c['unlocks']['job'], ensure_ascii=False)[:120], 'MEASURED jobquests unlocks.job')
    add('no-e25d-definition', 'no definitions-e25d object / scenes/<id>.json exists for this quest (the e25d builder covers ARR); step types are not decoded here, so a playable-entry shape would invent them',
        'MEASURED definitions-e25d.json (absent)')
    return B, need, unserved


def prev_rows(c, mine, owned):
    rows = []
    for p in c['previousQuests']:
        pid = p['id']
        where = ('this-lane' if pid in mine else 'other-lane:' + ','.join(sorted(owned[pid])) if pid in owned else
                 'playable' if pid in playable_ids else 'outside-lane')
        rows.append({'id': pid, 'name': p['name'], 'isMsq': p['isMsq'], 'where': where})
    return rows


# ---- which ids get a definition file
owned_elsewhere = {i: sorted(owned_by[i]) for i in HW_ALL if i in owned_by}
excluded_craft = [i for i in HW_ALL if set(HW[i]['jobs']) <= CRAFT_GATHER]
excluded_limited = [i for i in HW_ALL if set(HW[i]['jobs']) <= LIMITED]
assert not set(excluded_craft) & set(excluded_limited)
already_in_repo = [i for i in HW_ALL if i in playable_ids or i in def_ids]
DEFS = [i for i in HW_ALL if i not in owned_elsewhere and i not in excluded_craft and i not in excluded_limited and i not in already_in_repo]
MINE = set(DEFS)

registered, held_rows = [], []
for i in DEFS:
    e = HW[i]
    c = e['chain']
    sh = QUEST[i]
    assert sh['Name'] == c['name'], (i, sh['Name'], c['name'])
    assert sh['ClassJobLevel.0'] == c['level'], i
    B, need, unserved = blockers_for(c, e['jobs'])
    served_only = not unserved
    residual = sorted({b['code'] for b in B} - {'no-e25d-definition'})
    structural = sorted(set(residual) - DATA_STEP_CODES)    # blockers that need rule/model work, not just data authoring
    d = {
        'schema': 'e27-hw-job-quest/1', 'lane': LANE,
        'registered': False, 'enabled': False,
        'note': 'DRAFT inventory. Not in the definitions-e25d / playable-entry schema and not loadable as a catalog (flags above). Do not load.',
        'questId': i, 'name': sh['Name'], 'nativeId': c['nativeId'], 'level': c['level'], 'expansion': 1,
        'jobs': e['jobs'], 'genre': {'id': sh['JournalGenre'], 'name': c['genre']}, 'chain': {'phase': c['phase'], 'kind': c['kind'], 'order': c['order']},
        'sheet': {'Name': sh['Name'], 'ClassJobLevel.0': sh['ClassJobLevel.0'], 'Expansion': sh['Expansion'], 'JournalGenre': sh['JournalGenre'],
                  'PreviousQuest': [sh[k] for k in ('PreviousQuest.0', 'PreviousQuest.1', 'PreviousQuest.2') if sh[k]], 'PreviousQuestJoin': sh['PreviousQuestJoin'],
                  'label': 'MEASURED Quest sheet (layout hash %s...)' % QUEST_EXH_SHA[:12]},
        'previous': {'join': c['previousQuestJoin'], 'quests': prev_rows(c, MINE, owned_by)},
        'issuer': c['issuer'], 'target': c['target'],
        'reward': c['reward'], 'unlocks': c['unlocks'],
        'objectives': {
            'todos': [{'index': td['index'], 'completesSeq': td['completesSeq'], 'qty': td['qty'], 'text': td['text'],
                       'targets': [tgt(t) for t in td['targets']],
                       'territories': sorted({ld['territoryId'] for ld in td['levelDetails']})} for td in c['objectives']['todos']],
            'sequences': [{'seq': s['seq'], 'listeners': [{'id': l['id'], 'kind': l['kind'], 'role': l['role'], 'name': l.get('name', ''), 'todoIndex': l['todoIndex']}
                                                          for l in s['listeners']]} for s in c['objectives']['sequences']],
            'label': 'MEASURED data/story/jobquests objectives (project reader of the Quest sheet + Lua)'},
        'questBattles': c['questBattles'], 'instances': c['instances'], 'cutscenes': c['cutscenes'], 'itemsUsed': c['itemsUsed'],
        'questParams': c['questParams'],
        'scene': {'script': c['scene']['script'], 'scenes': c['scene']['scenes'], 'cutsceneCalls': c['scene']['cutsceneCalls'],
                  'mapComplete': c['scene']['map']['complete'], 'mapBasis': c['scene']['map']['basis'],
                  'accept': c['scene']['map']['accept'], 'turnIn': c['scene']['map']['turnIn'],
                  'steps': [{k: s[k] for k in ('todoIndex', 'kind', 'id', 'name', 'scenes', 'basis')} for s in c['scene']['map']['steps']],
                  'unassignedScenes': c['scene']['map']['unassignedScenes']},
        'runnableMirror': c['runnable'],
        'e27': {
            'decision': '要改' if served_only and not structural else '先留',
            'capabilitiesNeeded': sorted(need), 'capabilitiesUnserved': unserved, 'servedAtBuild': SERVED,
            'servedOnly': served_only, 'residualBlockerCodes': residual, 'structuralBlockerCodes': structural,
            'switch': 'inert: no loader, playable.json row or OF_* flag reads this folder',
            'blockers': B,
            'sources': ['data/story/jobquests/%s.json' % '+'.join(sorted(set(e['jobs']))), 'data/story/quests/quests/%d.json' % i, 'data/story/scenes/%d.json' % i,
                        'Quest sheet (named_tables/exd/Quest.exh)'],
        },
    }
    dump(d, QDIR / ('%d.json' % i))
    held_rows.append({'questId': i, 'name': sh['Name'], 'level': c['level'], 'jobs': e['jobs'], 'decision': d['e27']['decision'],
                      'capabilitiesUnserved': unserved, 'blockerCodes': sorted({b['code'] for b in B})})

# lead-in quests: sheet-only drafts
LEAD_ROWS = []
for q, ab in sorted(LEADINS.items()):
    sh = QUEST[q]
    qp = ROOT / ('data/story/quests/quests/%d.json' % q)
    rec = jl(qp) if qp.exists() else None
    d = {'schema': 'e27-hw-job-quest/1', 'lane': LANE, 'registered': False, 'enabled': False,
         'note': 'DRAFT lead-in: sheet fields only (the quest is not a member of any data/story/jobquests chain). Do not load.',
         'questId': q, 'name': sh['Name'], 'level': sh['ClassJobLevel.0'], 'expansion': 1, 'jobs': [ab], 'leadInOf': {'abbr': ab},
         'genre': {'id': sh['JournalGenre'], 'name': GENRE[sh['JournalGenre']]['Column3'] if sh['JournalGenre'] in GENRE else None},
         'sheet': {'Name': sh['Name'], 'ClassJobLevel.0': sh['ClassJobLevel.0'], 'Expansion': sh['Expansion'], 'JournalGenre': sh['JournalGenre'],
                   'PreviousQuest': [sh[k] for k in ('PreviousQuest.0', 'PreviousQuest.1', 'PreviousQuest.2') if sh[k]], 'PreviousQuestJoin': sh['PreviousQuestJoin'],
                   'label': 'MEASURED Quest sheet'},
         'storyRecordPresent': bool(rec),
         'e27': {'decision': '先留', 'blockers': [
             {'code': 'job-not-modelled', 'detail': '%s is not in ClassJobIds' % ab, 'label': 'MEASURED ClientQuests.cs:%d' % SRC['classJobIdsLine']},
             {'code': 'step-detail-not-read', 'detail': 'objectives / scene map of this lead-in were not read in this lane (not in data/story/jobquests chains)', 'label': 'OPEN'},
             {'code': 'no-e25d-definition', 'detail': 'no definitions-e25d object', 'label': 'MEASURED'}]}}
    dump(d, QDIR / ('%d.json' % q))
    LEAD_ROWS.append({'questId': q, 'name': sh['Name'], 'level': sh['ClassJobLevel.0'], 'leadInOf': ab, 'previous': d['sheet']['PreviousQuest']})

# ---- Codex clue comparison (id sets only)
codex_jobs = jl(ROOT / 'work/codex/hw-base/routes/jobs.json')
codex_hw = {q['id'] for q in codex_jobs if q.get('expansion') == 1}
codex_scope = jl(ROOT / 'work/codex/expansion-handoff/job-quests/scope.json')
codex_new = {s['quest'] for s in codex_scope if s['job'] in ('MCH', 'DRK', 'AST') and s.get('sheetExpansion') == 1}
mine_new = {i for i in HW_ALL if set(HW[i]['jobs']) & {'MCH', 'DRK', 'AST'}} | set(LEADINS)
codex_cmp = {
    'hw-base/routes/jobs.json expansion==1 ids': len(codex_hw), 'ours (Quest.Expansion==1 in data/story/jobquests chains)': len(HW_ALL),
    'only-in-codex': sorted(codex_hw - set(HW_ALL)), 'only-in-ours': sorted(set(HW_ALL) - codex_hw),
    'job-quests/scope.json MCH/DRK/AST sheetExpansion==1 ids': len(codex_new), 'ours MCH/DRK/AST + lead-ins': len(mine_new),
    'scope-only-in-codex': sorted(codex_new - mine_new), 'scope-only-in-ours': sorted(mine_new - codex_new),
    'label': 'CLUE comparison only; no value taken from work/codex'}

# ---- register.json
by_job = defaultdict(list)
for i in HW_ALL:
    for ab in HW[i]['jobs']:
        by_job[ab].append(i)
reg = {
    'schema': 'e27-hw-jobs-register/1', 'lane': LANE, 'head': HEAD,
    'switch': 'none: data only; nothing reads this folder (checker proves it)',
    'servedCapabilities': SERVED, 'register': [],
    'dataStepCodes': sorted(DATA_STEP_CODES),
    'registerNote': 'EMPTY on purpose. No quest in this lane can be registered: every definition lacks an e25d playable-entry object (steps/interactions are not decoded for HW), and the new-job quests also lack the job model. '
                    'servedOnlyCandidates lists the quests whose derived capabilities and territories are all served; their remaining blockers are in residualBlockerCodes.',
    'counts': {'hwJobQuestsInChains': len(HW_ALL), 'definitionFiles': len(DEFS), 'leadInFiles': len(LEAD_ROWS),
               'ownedElsewhere': len(owned_elsewhere), 'alreadyInRepo': len(already_in_repo), 'craftGatherHeld': len(excluded_craft), 'limitedJobHeld': len(excluded_limited)},
    'servedOnlyCandidates': [{'questId': r['questId'], 'name': r['name'], 'level': r['level'], 'jobs': r['jobs'], 'decision': r['decision'],
                              'residualBlockerCodes': sorted(set(r['blockerCodes']) - {'no-e25d-definition'})} for r in held_rows if not r['capabilitiesUnserved']],
    'held': held_rows, 'leadIns': LEAD_ROWS,
    'alreadyInRepo': [{'questId': i, 'name': QUEST[i]['Name'], 'level': QUEST[i]['ClassJobLevel.0'], 'jobs': HW[i]['jobs'], 'inPlayable': i in playable_ids,
                       'inDefinitionsE25d': i in def_ids} for i in already_in_repo],
    'ownedElsewhere': [{'questId': i, 'name': QUEST[i]['Name'], 'level': QUEST[i]['ClassJobLevel.0'], 'jobs': HW[i]['jobs'], 'lanes': l} for i, l in sorted(owned_elsewhere.items())],
    'heldNoDefinition': {
        'craftGather': {'reason': 'crafter/gatherer quests (no producer model: ClassJobIds and CategoryJobs have none of the 11 jobs; WAVE2-SUMMARY section 0 item 3 says register none)',
                        'quests': [{'questId': i, 'name': QUEST[i]['Name'], 'level': QUEST[i]['ClassJobLevel.0'], 'jobs': HW[i]['jobs']} for i in excluded_craft]},
        'limitedJob': {'reason': 'BLU is a limited job (project: pending, work/lane-blu; sibling lane c5-sys-blue-mage); the Quest sheet Expansion of its rows is not the job introduction version',
                       'quests': [{'questId': i, 'name': QUEST[i]['Name'], 'level': QUEST[i]['ClassJobLevel.0'], 'jobs': HW[i]['jobs']} for i in excluded_limited]}},
    'siblingLanesChecked': SIBLINGS,
    'codexComparison': codex_cmp,
    'byJob': {ab: sorted(v) for ab, v in sorted(by_job.items())},
}
dump(reg, QDIR / 'register.json')

# ---------------------------------------------------------------- 5. abilities
ACTION_NEEDED = {}
JOBS_HW = ['PLD', 'MNK', 'WAR', 'DRG', 'BRD', 'WHM', 'BLM', 'SMN', 'SCH', 'NIN', 'MCH', 'DRK', 'AST']
NEW_JOBS = {'MCH', 'DRK', 'AST'}
gen = {ab: jl(ROOT / ('data/jobs/generated/%s/actions.json' % ab.lower())) for ab in JOBS_HW}
gtr = {ab: jl(ROOT / ('data/jobs/generated/%s/traits.json' % ab.lower())) for ab in JOBS_HW}
manifest = jl(ROOT / 'data/jobs/catalog-manifest.json')
CATALOG = defaultdict(list)       # action id -> [(file, abilityId)]
for f in manifest['files']:
    for a in jl(ROOT / 'data/jobs' / f).get('abilities', []):
        for aid in a.get('sourceActionIds') or []:
            CATALOG[aid].append({'file': 'data/jobs/' + f, 'abilityId': a['id'], 'jobIds': a.get('jobIds', [])})
KIT = {}
for ab in JOBS_HW:
    p = ROOT / ('data/jobs/curated/%s.kit.json' % ab.lower())
    KIT[ab] = jl(p) if p.exists() else None
DISP = {}
for ab in JOBS_HW:
    p = ROOT / ('data/jobs/curated/%s.json' % ab.lower())
    DISP[ab] = {d['actionId']: d['disposition'] for d in jl(p)['dispositions']} if p.exists() else None

want = set()
for ab in JOBS_HW:
    for a in gen[ab]['actions']:
        want.add(a['id'])
SHEET = read_sheet(EXD, 'Action', ROOT / 'tools/job_audit/schemas', row_ids=want)
ACTION_EXH_SHA = hashlib.sha256(open(EXD / 'Action.exh', 'rb').read()).hexdigest()
ALL_Q = set(HW_ALL) | set(LEADINS)


def bracket_at(a, lvl):
    for b in a['parsed']['levelBrackets']:
        if b['fromLevel'] <= lvl <= b['toLevel']:
            vals = {k: v['value'] for k, v in b['values'].items() if isinstance(v, dict) and 'value' in v}
            conf = sorted({v.get('confidence') for v in b['values'].values() if isinstance(v, dict)})
            return {'fromLevel': b['fromLevel'], 'toLevel': b['toLevel'], 'values': vals, 'confidence': conf}
    return None


def quest_where(qid):
    if not qid:
        return None
    if qid in MINE:
        return 'this-lane'
    if qid in LEADINS:
        return 'this-lane-leadin'
    if qid in owned_by:
        return 'other-lane:' + ','.join(sorted(owned_by[qid]))
    if qid in set(excluded_craft) | set(excluded_limited):
        return 'held-no-definition'
    return 'outside-hw-lane'


mismatch = Counter()
index_jobs = []
for ab in JOBS_HW:
    g = gen[ab]
    jid = g['job']['id']
    new = ab in NEW_JOBS
    lo, hi = (1, 60) if new else (51, 60)
    rows = []
    for a in g['actions']:
        s = a['sheet']
        lvl = s['unlockLevel']
        if a['flags']['limitBreakTier'] or lvl < lo or lvl > hi or lvl == 0:
            continue
        raw = SHEET.rows[a['id']]
        # cross-check generated vs sheet
        pairs = [('Name', raw['Name'], a['name']), ('ClassJobLevel', raw['ClassJobLevel'], lvl), ('Cast100ms', raw['Cast100ms'], round(s['castSeconds'] * 10)),
                 ('Recast100ms', raw['Recast100ms'], round(s['recastSeconds'] * 10)), ('UnlockLink', raw['UnlockLink'], s['unlockLink'] or 0),
                 ('ClassJob', raw['ClassJob'], a['owner']['classJobId'])]
        for k, x, y in pairs:
            if x != y:
                mismatch[k] += 1
        ctype, cval = raw['PrimaryCostType'], raw['PrimaryCostValue']
        gcd = raw['CooldownGroup'] == 58 or raw['AdditionalCooldownGroup'] == 58
        if gcd != s['gcd']:
            mismatch['gcd'] += 1
        kit_b = [b['abilityId'] for b in (KIT[ab] or {}).get('levelBindings', []) if b['actionId'] == a['id']]
        cat = [c for c in CATALOG.get(a['id'], []) if ab in c['jobIds']]
        cat_all = CATALOG.get(a['id'], [])
        if new:
            bracket = 'start-kit' if lvl < g['job']['startingLevel'] else 'new-job-%d-%d' % (g['job']['startingLevel'], 50) if lvl <= 50 else 'hw-51-60'
        else:
            bracket = 'hw-51-60'
        ql = raw['UnlockLink']
        row = {
            'level': lvl, 'actionId': a['id'], 'name': raw['Name'], 'bracket': bracket,
            'owner': a['owner']['abbr'], 'roleAction': a['flags']['roleAction'], 'playerAction': a['flags']['isPlayerAction'],
            'category': s['actionCategory']['name'], 'gcd': gcd,
            'castSeconds': raw['Cast100ms'] / 10.0, 'recastSeconds': raw['Recast100ms'] / 10.0, 'cooldownGroup': raw['CooldownGroup'], 'maxCharges': raw['MaxCharges'],
            'cost': {'type': ctype, 'rawValue': cval, **({'mp': cval * 100} if ctype == 3 else {}),
                     'note': 'MP = rawValue x 100 (type 3, MEASURED comment tools/job_audit/check_kit_action_sheet.py); other types uninterpreted'},
            'range': raw['Range'], 'comboPredecessor': (s['comboPredecessor'] or {}).get('name'),
            'potencyAtUnlockBracket': bracket_at(a, lvl), 'potencyAtLv60Bracket': bracket_at(a, 60),
            'potencyLabel': 'parsed from the 7.3 TC description text at the named level bracket (not a sheet column)',
            'unlockQuest': ({'id': ql, 'name': QUEST[ql]['Name'] if ql in QUEST else None, 'where': quest_where(ql)} if ql else None),
            'combat': {
                'implemented': bool(cat or kit_b),
                'catalogAbilities': [{'abilityId': c['abilityId'], 'file': c['file']} for c in cat],
                'catalogOtherJobs': [{'abilityId': c['abilityId'], 'file': c['file'], 'jobIds': c['jobIds']} for c in cat_all if c not in cat],
                'kitLevelBindings': kit_b,
                'kitFile': ('data/jobs/curated/%s.kit.json' % ab.lower()) if KIT[ab] else None,
                'curatedDisposition': (DISP[ab] or {}).get(a['id']) if DISP[ab] is not None else None,
                'rule': 'implemented = the action id is a sourceActionIds entry of a catalog ability whose jobIds contain this job (data/jobs/catalog-manifest.json files) or an actionId of this job kit levelBindings'},
        }
        rows.append(row)
    rows.sort(key=lambda r: (r['level'], r['actionId']))
    ids_ = {r['actionId'] for r in rows}
    traits = []
    for t in gtr[ab]['traits']:
        sh = t['sheet']
        if lo <= sh['level'] <= hi and sh['level'] > 0 and sh['classJobId'] in (jid, g['job']['parentId']):
            traits.append({'level': sh['level'], 'traitId': t['id'], 'name': t['name'], 'classJobId': sh['classJobId'], 'unlockQuest': sh['quest'],
                           'implemented': 'not-assessed', 'note': 'trait effects are modifiers; whether a Combat modifier exists was not assessed (only actions)'})
    traits.sort(key=lambda r: (r['level'], r['traitId']))
    doc = {
        'schema': 'e27-hw-abilities/1', 'lane': LANE, 'head': HEAD,
        'job': {k: g['job'][k] for k in ('id', 'abbr', 'name', 'nameEnglish', 'role', 'parentId', 'parentAbbr', 'startingLevel', 'unlockQuestId')},
        'range': {'fromLevel': lo, 'toLevel': hi, 'basis': ('new in Heavensward: every row up to Lv60 (start-kit rows are below the job start level %d)' % g['job']['startingLevel']) if new else
                  'existing job: levels 51-60 (Heavensward cap raise; Lv50 and below belong to the ARR range)'},
        'sources': ['Action sheet %s (named_tables/exd/Action.exh sha256 %s)' % ('re-read per row', ACTION_EXH_SHA), 'data/jobs/generated/%s/actions.json (flags, potency brackets)' % ab.lower(),
                    'data/jobs/generated/%s/traits.json' % ab.lower(), 'data/jobs/catalog-manifest.json + catalog files', 'data/jobs/curated/%s.kit.json' % ab.lower()],
        'rows': rows, 'traits': traits,
        'counts': {'rows': len(rows), 'playerActions': sum(1 for r in rows if r['playerAction']), 'implemented': sum(1 for r in rows if r['combat']['implemented']),
                   'hw51to60': sum(1 for r in rows if r['level'] >= 51), 'questGranted': sum(1 for r in rows if r['unlockQuest']), 'traits': len(traits)},
        'labels': {'MEASURED': 'level, cast, recast, cost, range, UnlockLink, ClassJob, name: Action sheet row; quest names: Quest sheet',
                   'INFERRED': 'gcd (CooldownGroup/AdditionalCooldownGroup 58), bracket classes',
                   'parsed': 'potency values: description text parse of the 7.3 TC text',
                   'OPEN': 'Combat balance of any value; trait modifier implementation'},
    }
    dump(doc, ADIR / ('%s.json' % ab))
    index_jobs.append({'abbr': ab, 'id': jid, 'new': new, 'range': [lo, hi], **doc['counts']})

dump({'schema': 'e27-hw-abilities-index/1', 'lane': LANE, 'head': HEAD, 'actionExhSha256': ACTION_EXH_SHA, 'actionSheetAdaptation': SHEET.adaptation,
      'generatedVsSheetMismatches': dict(mismatch), 'jobs': index_jobs,
      'totals': {k: sum(j[k] for j in index_jobs) for k in ('rows', 'implemented', 'hw51to60', 'questGranted', 'traits')},
      'note': 'rows = actions with Action.ClassJobLevel in range for the job (limit breaks excluded). The table lists what the TC 7.3 sheet gives at that level; it does not say the original 3.0 build did.'},
     ADIR / 'index.json')
print('quests: hw %d, definitions %d, lead-ins %d, ownedElsewhere %d, craft/gather %d, limited %d; servedOnly %d' % (
    len(HW_ALL), len(DEFS), len(LEAD_ROWS), len(owned_elsewhere), len(excluded_craft), len(excluded_limited), len(reg['servedOnlyCandidates'])))
print('abilities:', json.dumps(index_jobs, ensure_ascii=False), 'mismatch', dict(mismatch))
print('codex cmp:', json.dumps({k: v for k, v in codex_cmp.items() if 'only' in k or 'ids' in k}, ensure_ascii=False))
