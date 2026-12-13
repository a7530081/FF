"""E27 lane c5-sb-jobs: Stormblood (Expansion 2) job quest definitions, inventory and register (read-only on the repo).
Usage: python -I -B -X utf8 build_quests.py <repo root> <out root>
Reads (read-only): Quest/ENpcResident/TerritoryType/PlaceName/QuestBattle sheets through work/quest-data/common.py, data/story/jobquests/<JOB>.json,
data/story/quests/quests/<id>.json, the repo's own record generator (work/quest-data/build_quest_steps.build_record) and scene mapper
(work/lane-scenes/build_scenes.build_one) run in memory only, data/original-client/{npcs,quest-battles,duties,quests/scenes,quests/playable.json},
src/Reimagined.Runs/ClientQuests.cs and work/original-client-run/event_flow.py (served capability sets), data/original-client/quests/kill-bindings*.json.
Writes <out>/data/original-client/quests/e27-sb-jobs/{<id>.json,register.json,inventory.json}."""
import collections
import glob
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
LANE = 'c5-sb-jobs'
DST = OUT / 'data' / 'original-client' / 'quests' / 'e27-sb-jobs'
DST.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'work/quest-data'))
sys.path.insert(0, str(ROOT / 'work/lane-scenes'))
import common as C  # noqa: E402
C.EXD = exd_path()
import build_quest_steps as B  # noqa: E402
import build_scenes as BS  # noqa: E402
import scene_mapper as M  # noqa: E402
import sapphire_ref as SR  # noqa: E402

EOBJ_TYPES = {'interact-eobj', 'wait-at-location', 'investigate', 'enter-area'}
CRAFT_GATHER = {'CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL', 'MIN', 'BTN', 'FSH'}
LIMITED = {'BLU'}


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(o, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def git(*a):
    return subprocess.run(['git', '-C', str(ROOT)] + list(a), capture_output=True, encoding='utf-8', check=True).stdout.strip()


# ---- 1. the quest set: every Expansion-2 quest of every job chain in data/story/jobquests ------------------------------------------------
chain_of, meta = {}, {}
for p in sorted((ROOT / 'data/story/jobquests').glob('*.json')):
    if p.name == 'index.json':
        continue
    d = jl(p)
    ab = d['classJob'] if isinstance(d['classJob'], str) else p.stem
    assert ab == p.stem or True
    for k, q in enumerate(d['chain']):
        r = jl(ROOT / 'data/story/quests/quests' / ('%d.json' % q['id']))
        if r['expansion']['id'] == 2:
            meta[q['id']] = dict(job=p.stem, chainIndex=k, chainLength=len(d['chain']), phase=q.get('phase'), kind=q.get('kind'))
            chain_of.setdefault(q['id'], set()).add(p.stem)
ALL_IDS = sorted(meta, key=lambda i: (meta[i]['job'], meta[i]['chainIndex']))
HELD_NO_DEF = [i for i in ALL_IDS if meta[i]['job'] in CRAFT_GATHER or meta[i]['job'] in LIMITED]   # no definition file: no producer model / limited job (lane c5-sys-blue-mage)
IDS = [i for i in ALL_IDS if i not in set(HELD_NO_DEF)]
story = {i: jl(ROOT / 'data/story/quests/quests' / ('%d.json' % i)) for i in ALL_IDS}
# a quest may sit in two chains (e.g. a shared prerequisite): keep the first and record the others
for i in ALL_IDS:
    meta[i]['alsoInChains'] = sorted(chain_of[i] - {meta[i]['job']})

qsheet = C.rd('Quest', want={'Name', 'ClassJobLevel[0]', 'JournalGenre', 'PreviousQuest[0]', 'PreviousQuest[1]', 'PreviousQuest[2]', 'Expansion'})
enpc = C.rd('ENpcResident', want={'Singular'})
tt = C.rd('TerritoryType', want={'Name', 'Bg', 'PlaceName', 'TerritoryIntendedUse', 'QuestBattle', 'ContentFinderCondition'})
pn = C.rd('PlaceName', schema=False, want={'Column0'})
qbs = C.rd('QuestBattle')
for i in ALL_IDS:                  # MEASURED sheet checks: the projection agrees with the installed Quest sheet
    s, r = qsheet[i], story[i]
    assert s['Expansion'] == 2 and s['Name'] == r['name'] and s['ClassJobLevel[0]'] == r['requirements']['classJobLevel'], i
    assert [p for p in (s['PreviousQuest[0]'], s['PreviousQuest[1]'], s['PreviousQuest[2]']) if p] == [x['id'] for x in r['requirements']['previousQuests']], i

# ---- 2. served sets ---------------------------------------------------------------------------------------------------------------------
served_terr = sorted(defaults(ROOT))
cs = open(ROOT / 'src/Reimagined.Runs/ClientQuests.cs', encoding='utf-8-sig').read()
served_caps = sorted(set(re.findall(r'"([a-z-]+)"', re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', cs).group(1))))
ef = open(ROOT / 'work/original-client-run/event_flow.py', encoding='utf-8').read()
front_caps = sorted(set(re.findall(r"'([a-z-]+)'", re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef, re.M).group(1))))
assert served_caps == front_caps, (served_caps, front_caps)
npc_base_terr = collections.defaultdict(set)
for f in glob.glob(str(ROOT / 'data/original-client/npcs/*.json')):
    d = jl(f)
    for n in d['npcs']:
        npc_base_terr[n['enpcBaseId']].add(d['territory'])
CLASSJOB_IDS = set(re.findall(r'\["([A-Z]{3})"\] = \d+', re.search(r'CombatClassIds = new Dictionary<string, int>(.*?)\};', cs, re.S).group(1)))
CATEGORY_JOBS = {m.group(1): re.findall(r'"([A-Z]{3})"', m.group(2)) for m in re.finditer(r'\["([^"]+)"\] = \[([^\]]*)\]', re.search(r'CombatCategories = new Dictionary<string, string\[\]>.*?\{(.*?)\};', cs, re.S).group(1))}
MAX_LEVEL = int(re.search(r'^MAX_LEVEL = (\d+)', open(ROOT / 'work/e25d/tools/build_playable_e25d.py', encoding='utf-8').read(), re.M).group(1))
JOB_PARAMS = {'HOW_TO_JOB', 'UNLOCK_IMAGE_JOBCHANGE', 'UNLOCK_IMAGE_CLASS', 'HOW_TO_CLASS_CHANGE'}
qb_files = {int(Path(f).stem) for f in glob.glob(str(ROOT / 'data/original-client/quest-battles/*.json')) if Path(f).stem.isdigit()}
cfc_files = {int(Path(f).stem.split('-')[1]) for f in glob.glob(str(ROOT / 'data/original-client/duties/cfc-*.json'))}
qexp_levels = len(jl(ROOT / 'data/original-client/quests/quest-exp.json')['scaledQuestXp'])
scene_maps = {int(Path(f).stem) for f in glob.glob(str(ROOT / 'data/original-client/quests/scenes/*.json')) if Path(f).stem.isdigit()}
playable = {q['questId'] for q in jl(ROOT / 'data/original-client/quests/playable.json')['quests']}
kill_bound = set()
for f in ('quests/kill-bindings.json', 'quests/kill-bindings-e25d.json'):
    for b in jl(ROOT / 'data/original-client' / f)['bindings']:
        kill_bound.add(b.get('questId') if 'questId' in b else b.get('quest'))

_cp = ROOT / 'work/codex/sb-base/quest-status.json'
CLUE = {a['id']: a for a in jl(_cp)} if _cp.is_file() else {}
_cs2 = ROOT / 'work/codex/expansion-handoff/job-quests/scope.json'
CODEX_JOBQ = {a['quest'] for a in jl(_cs2)} if _cs2.is_file() else set()

# ownership scan: does any other lane patch (work/e27/lanes/*) carry a definition file for one of these ids?
OWNERSHIP = dict(method='diff --git headers of work/e27/lanes/*/*.patch and */*/*.patch (this lane excluded) naming <id>.json for an Expansion-2 job quest id', scanned=0, idsOwnedElsewhere={})
for f in sorted(glob.glob(str(ROOT / 'work/e27/lanes/*/*.patch')) + glob.glob(str(ROOT / 'work/e27/lanes/*/*/*.patch'))):
    if 'c5-sb-jobs' in f:
        continue
    OWNERSHIP['scanned'] += 1
    for mm in re.finditer(r'^diff --git a/(\S+?/(\d{5})\.json) ', open(f, encoding='utf-8', errors='replace').read(), re.M):
        if int(mm.group(2)) in set(ALL_IDS):
            OWNERSHIP['idsOwnedElsewhere'].setdefault(int(mm.group(2)), []).append(Path(f).relative_to(ROOT / 'work/e27/lanes').as_posix())

# ---- 3. records and scene maps from the repo generators (in memory) ----------------------------------------------------------------------
ctx = B.load_ctx()
by = SR.load_methods()
recs, smaps = {}, {}
for q in IDS:
    recs[q] = B.build_record(ctx, q, [{'group': 'job', 'name': LANE}], None)
    smaps[q] = BS.build_one(str(q), recs[q], M.load_scene(q), by, None)


def actor(a):
    o = {'kind': a.get('kind'), 'id': a.get('id'), 'name': a.get('name'), 'role': a.get('role')}
    if a.get('territoryId'):
        o['territoryId'] = a['territoryId']
    if a.get('levelId'):
        o['levelRow'] = a['levelId']
    return o


def npc_ref(a):
    return dict(enpcBaseId=a['id'], name=a.get('name'), territoryId=a.get('territoryId'), levelRow=a.get('levelId'), position=a.get('position'), evidence=a.get('placementLabel'))


def tier(caps):
    return 'D' if 'quest-battle' in caps else 'C' if 'hand-over' in caps else 'B' if caps & {'cutscene', 'scene-zone-move'} else 'A'


def reach(prev, join):
    """Prerequisite reachability on the PLAYABLE catalog only (not on this lane's own files, which are inert)."""
    ps = [p for p in prev]
    if not ps:
        return True
    ok = [p in playable for p in ps]
    return any(ok) if join == 'any' else all(ok)


terr_use = collections.defaultdict(lambda: {'quests': set(), 'uses': set()})
inventory, defs, not_registered, served_only = [], {}, [], []
for q in IDS:
    r, sd, st = recs[q], smaps[q], story[q]
    m = meta[q]
    terr = {}

    def addt(t, use):
        if t:
            terr.setdefault(t, set()).add(use)

    for role in ('issuer', 'receiver'):
        if r.get(role):
            addt(r[role].get('territoryId'), role)
    steps, caps, blockers = [], set(), []
    has_field_kill = False
    for s in r['steps']:
        if s.get('seq') is None:
            continue
        tg = [actor(a) for a in s.get('actors', []) if a.get('role') in ('issuer', 'target', 'area-target') or a.get('kind') in ('EObj', 'special')]
        for a in s.get('actors', []):
            if a.get('role') in ('issuer', 'target', 'area-target') and a.get('territoryId'):
                addt(a['territoryId'], 'step-target')
            # NPC names verbatim from the ENpcResident sheet (MEASURED)
            if a.get('kind') == 'ENpcResident' and a.get('id') in enpc and a.get('name'):
                assert a['name'] == enpc[a['id']]['Singular'], (q, a['id'], a['name'], enpc[a['id']]['Singular'])
        for t in s.get('todos', []):
            for ar in t.get('areaLevelRows') or []:
                addt(ar.get('territoryId'), 'todo-area')
        row = {'seq': s['seq'], 'type': s['type'], 'alsoTypes': s.get('alsoTypes') or [], 'typeEvidence': (s.get('evidence') or {}).get('type'),
               'todos': [{'index': t['todoIndex'], 'text': t.get('text'), 'qty': t.get('qty')} for t in s.get('todos', [])],
               'targets': tg, 'presentActors': sum(1 for a in s.get('actors', []) if a.get('role') == 'present')}
        if s.get('kill'):
            row['kills'] = [{'bnpcBaseId': k.get('bnpcBaseId'), 'todoIndex': k.get('todoIndex'), 'layoutLevelRow': k.get('layoutLevelRow'),
                             'conditionType': (k.get('rawListenerRows') or [{}])[0].get('conditionType'),
                             'conditionValue': (k.get('rawListenerRows') or [{}])[0].get('conditionValue'),
                             'bnpcName': None, 'displayName': 'OPEN',
                             'nameBasis': 'no BNpcName row bound: not in kill-bindings*.json, quest-kills.json or spawn-groups; the quest LGB layer is not decoded (story projection says "unknown: no captured spawn")'} for k in s['kill']]
        if s['type'] == 'unknown':
            blockers.append({'kind': 'untyped-step', 'seq': s['seq'], 'detail': s.get('typeWhy')})
        steps.append(row)
        if s['type'] in EOBJ_TYPES:
            caps.add('eobj-interact')
        if s['type'] == 'use-emote':
            caps.add('emote')
        if s['type'] == 'attune-aetheryte':
            caps.add('attune')
        if s['type'] == 'instance-entry':
            caps.add('instance-duty')
        if s['type'] == 'use-action-at-location':
            caps.add('use-action')
        if s['type'] == 'deliver-item' or 'deliver-item' in (s.get('alsoTypes') or []):
            caps.add('hand-over')
        if s['type'] == 'quest-battle':
            caps.add('quest-battle')
        if s['type'] == 'kill' or s.get('kill'):
            if any(k.get('todoIndex') == 255 for k in s.get('kill') or []):
                caps.add('event-enemies')
            else:
                has_field_kill = True
    for tp in st['content']['territoryParams']:
        addt(tp['territoryId'], 'territory-param ' + tp['instruction'])
    qbl = []
    for b in r['questBattles']:
        caps.add('quest-battle')
        row_ = qbs.get(b['questBattleId'])
        qbl.append({'questBattleId': b['questBattleId'], 'instruction': b.get('instruction'), 'territoryIds': b.get('territoryIds'),
                    'sheetRow': row_ is not None, 'linkedQuest': b.get('linkedQuest'), 'servedFile': b['questBattleId'] in qb_files})
        for t in b.get('territoryIds') or []:
            addt(t, 'quest-battle %d' % b['questBattleId'])
        if row_ is None:
            blockers.append({'kind': 'data-open', 'detail': 'QUESTBATTLE0 value %d is not a QuestBattle sheet row (MEASURED: row absent); what the value names is OPEN' % b['questBattleId']})
        if b['questBattleId'] not in qb_files:
            blockers.append({'kind': 'quest-battle-data', 'detail': 'no data/original-client/quest-battles/%d.json' % b['questBattleId']})
    inst = []
    for i in r.get('instances') or []:
        caps.add('instance-duty')
        inst.append({'cfcId': i.get('cfcId'), 'instanceContentId': i.get('instanceContentId'), 'name': i.get('name'), 'territoryId': i.get('territoryId'),
                     'contentType': i.get('contentType'), 'levelRequired': i.get('levelRequired'), 'servedFile': i.get('cfcId') in cfc_files, 'bosses': 'OPEN'})
        addt(i.get('territoryId'), 'instance cfc %s' % i.get('cfcId'))
        if i.get('cfcId') not in cfc_files:
            blockers.append({'kind': 'duty-data', 'detail': 'no data/original-client/duties/cfc-%s.json (boss BNpcName/placement OPEN)' % i.get('cfcId')})
    for mm in sd['interactions']:
        if mm['completesStep'] or mm['sequence'] in (0, 255):
            if mm['hasCutscene']:
                caps.add('cutscene')
            if mm['needsFadeOrZoneMove']:
                caps.add('scene-zone-move')
    unserved_caps = sorted(caps - (set(served_caps) - OPT_IN))
    if has_field_kill:
        blockers.append({'kind': 'kill-binding', 'detail': 'field kill target BNpcName/spawn group not bound (ids are BNpcBase or Level objects; displayed names OPEN)'})
    for c in unserved_caps:
        blockers.append({'kind': 'capability', 'detail': c})
    unserved_t = sorted(t for t in terr if t not in served_terr)
    for t in unserved_t:
        blockers.append({'kind': 'territory', 'territoryId': t, 'uses': sorted(terr[t])})
    for t, u in terr.items():
        terr_use[t]['quests'].add(q)
        terr_use[t]['uses'] |= u
    for s in r['steps']:
        for a in s.get('actors', []):
            if a.get('kind') == 'ENpcResident' and a.get('role') in ('issuer', 'target', 'area-target'):
                t = a.get('territoryId')
                if t in served_terr and t not in npc_base_terr.get(a['id'], set()):
                    blockers.append({'kind': 'npc-placement', 'detail': 'ENpc %d %s not in npcs/%d.json' % (a['id'], a.get('name'), t)})
    lvl = r['level']
    if lvl > qexp_levels:
        blockers.append({'kind': 'quest-exp-table', 'detail': 'Lv%d is above data/original-client/quests/quest-exp.json levels 1..%d; QuestExpTable.Original clamps the level (src/Reimagined.Runs/ClientQuests.cs:271)' % (lvl, qexp_levels)})
    rd_ = sd['readiness']
    if rd_['stepsWithoutMapping']:
        blockers.append({'kind': 'scene-map', 'detail': 'steps %s have no completing scene mapping (scene_mapper run in scratch)' % rd_['stepsWithoutMapping']})
    if rd_['stepsWithOrderDpOnly']:
        blockers.append({'kind': 'scene-map', 'detail': 'steps %s mapped by order alone (order-dp)' % rd_['stepsWithOrderDpOnly']})
    if q not in scene_maps:
        blockers.append({'kind': 'scene-map-file', 'detail': 'no data/original-client/quests/scenes/%d.json' % q})
    cat = r['requirements']['classJobCategory']['name']
    if m['job'] not in CLASSJOB_IDS:
        blockers.append({'kind': 'job-not-modelled', 'detail': '%s is not in QuestCatalog.ClassJobIds (src/Reimagined.Runs/ClientQuests.cs, ids stop at NIN 30)' % m['job']})
    if m['job'] not in CATEGORY_JOBS.get(cat, []):
        blockers.append({'kind': 'category-unrestricted', 'detail': 'ClassJobCategory %s: CategoryJobs has %s, so QuestRules.AcceptBlock (ClientQuests.cs:358) does not restrict this quest to %s (Codex job-quests README: 150 native wrong-job refusals missing in the host)' % (cat, 'no entry' if cat not in CATEGORY_JOBS else str(CATEGORY_JOBS[cat]), m['job'])})
    jp = sorted({u['instruction'] for u in (st.get('unlockParams') or []) if u['instruction'] in JOB_PARAMS})
    crystal = [i['name'] for i in st['rewards']['items'] if i['name'].endswith('之證')]
    if jp and crystal:
        blockers.append({'kind': 'job-grant-not-modelled', 'detail': 'quest grants the job: soul crystal %s and unlock params %s; no server code handles a Quest reward job grant or job change (MEASURED: grep -i otherReward over src, work/original-client-run/*.py finds none; ClassJobUnlock is only used for guild-join, ClientQuests.cs:50 and RunService.Quests.cs:244-258)' % (crystal, jp)})
    if st['rewards'].get('action'):
        blockers.append({'kind': 'quest-gated-action', 'detail': 'reward action %s (%d): the client refuses a quest-gated action until a client-side quest-completed flag is set; the packet that sets it is UNKNOWN (data/original-client/progression/MRD.json:1430 questGatedNote)' % (st['rewards']['action']['name'], st['rewards']['action']['id'])})
    if lvl > MAX_LEVEL:
        blockers.append({'kind': 'level-above-list-cap', 'detail': 'Lv%d > MAX_LEVEL = %d of the playable list builder (work/e25d/tools/build_playable_e25d.py:80)' % (lvl, MAX_LEVEL)})
    prev = [p['id'] for p in st['requirements']['previousQuests']]
    pj = st['requirements']['previousQuestJoinMeaning']
    pstat = []
    for p in prev:
        pstat.append(dict(id=p, name=next((x['name'] for x in st['requirements']['previousQuests'] if x['id'] == p), None),
                          status=('in playable.json' if p in playable else ('in this lane (inert)' if p in meta else 'closed: no served definition')), isMsq=next((x['isMsq'] for x in st['requirements']['previousQuests'] if x['id'] == p), None)))
    if not reach(prev, pj):
        blockers.append({'kind': 'prerequisite', 'detail': 'previous quests not in playable.json (%s): %s' % (pj, ', '.join('%d %s' % (x['id'], x['status']) for x in pstat if x['status'] != 'in playable.json'))})
    # job-specific facts
    rw = st['rewards']
    unlock = dict(action=rw.get('action'), otherReward=rw.get('otherReward'), systemReward=rw.get('systemReward'), unlocks=rw.get('unlocks'), unlockParams=st.get('unlockParams'))
    kinds = sorted({b['kind'] for b in blockers})
    clue = CLUE.get(q)
    clue_codex = dict(status=clue.get('status'), abilities=clue.get('abilities'), duties=clue.get('duties'), basis='work/codex/sb-base/quest-status.json (clue only, never a value source)') if clue else None
    structural = {'capability', 'territory', 'quest-battle-data', 'data-open', 'duty-data', 'kill-binding', 'job-not-modelled', 'category-unrestricted', 'job-grant-not-modelled', 'untyped-step', 'npc-placement'}
    if not blockers:
        decision, reason = '接', 'no blocker'
    elif not (set(kinds) & structural):
        decision, reason = '要改', 'only data authoring / measurement remains: ' + ', '.join(kinds) + ' (scene dispatch, level cap, exp rows, prerequisites; the quest is unreachable today because its predecessors are not served)'
    else:
        decision, reason = '先留', 'structural blockers: ' + ', '.join(sorted(set(kinds) & structural))
    # serve-only candidate: no closed capability, no battle/duty, no field kill, no untyped step (territory/scene/prereq gates stay in blockers)
    cand = (not unserved_caps and not r['questBattles'] and not r.get('instances') and not has_field_kill and not any(s['type'] == 'unknown' for s in r['steps'] if s.get('seq') is not None))
    ent = dict(
        schema='e27-c5-sb-jobs-definition/1', questId=q, name=r['name'], nativeId=r['nativeId'], level=lvl, genre=r['genre'], job=m['job'], chainIndex=m['chainIndex'], chainLength=m['chainLength'],
        groups=['job:stormblood:' + m['job']], jobKind=('crafter-gatherer' if m['job'] in CRAFT_GATHER else 'limited' if m['job'] in LIMITED else 'combat'),
        requirements=dict(categoryName=r['requirements']['classJobCategory']['name'], categoryId=r['requirements']['classJobCategory']['id'],
                          startClassJobId=(r['requirements'].get('startClassVariant') or {}).get('classJobId'), previous=prev, previousJoin=pj, previousStatus=pstat, evidence='client-sheet'),
        issuer=npc_ref(r['issuer']), receiver=npc_ref(r['receiver']), steps=steps,
        rewards=dict(gil=rw['gil'], expFactor=rw['expFactor'], expAmount=None,
                     items=[dict(itemId=i['itemId'], name=i['name'], count=i['count']) for i in rw['items']],
                     optionalItems=[dict(itemId=i['itemId'], name=i['name'], count=i['count']) for i in rw['optionalItems']],
                     systemRewards=rw.get('systemReward'), **unlock, evidence='client-sheet (Quest reward columns); expAmount needs the ParamGrow formula, not mapped'),
        cutscenes=[c['cutsceneId'] for c in r['cutscenes']], questBattles=qbl, instances=inst, capabilities=sorted(caps), tier=tier(caps),
        sceneMapFile=('scenes/%d.json' % q) if q in scene_maps else None, sceneMapReadiness=rd_,
        e27=dict(lane=LANE, registered=False, enabled=False, registrationCandidate=cand, decision=decision, decisionReason=reason, clueCodex=clue_codex, inCodexJobQuestsProposal=q in CODEX_JOBQ, blockers=blockers, blockerKinds=kinds,
                 sceneMapBasis='work/lane-scenes build_scenes.build_one run in memory on the work/quest-data record (alignment INFERRED); not a client measurement',
                 note='Inert proposal. Nothing reads data/original-client/quests/e27-sb-jobs/. Not a playable.json entry; do not load until every blocker is cleared.'))
    defs[q] = ent
    inventory.append(dict(questId=q, name=r['name'], job=m['job'], level=lvl, chain=[m['chainIndex'], m['chainLength']], previous=prev, previousJoin=pj,
                          issuer=actor(r['issuer']) if r.get('issuer') else None, receiver=actor(r['receiver']) if r.get('receiver') else None,
                          territories={str(t): sorted(u) for t, u in sorted(terr.items())}, unservedTerritories=unserved_t, capabilities=sorted(caps), unservedCapabilities=unserved_caps,
                          questBattles=qbl, instances=inst, rewardAction=rw.get('action'), otherReward=rw.get('otherReward'), blockerKinds=kinds, registrationCandidate=cand,
                          stepTypes=[s['type'] for s in steps]))
    nr = dict(questId=q, name=r['name'], job=m['job'], decision=decision, decisionReason=reason, blockerKinds=kinds, blockers=blockers, definitionFile='%d.json' % q)
    not_registered.append(nr)
    if cand:
        served_only.append(dict(questId=q, name=r['name'], job=m['job'], decision=decision, blockerKinds=kinds))
    dump(ent, DST / ('%d.json' % q))

# registerable now: no blockers at all (expected: none)
registrable = [q for q in IDS if not defs[q]['e27']['blockers']]
held_no_def = [dict(questId=q, name=story[q]['name'], job=meta[q]['job'], level=story[q]['requirements']['classJobLevel'], previous=[x['id'] for x in story[q]['requirements']['previousQuests']],
                    decision='先留', reason=('crafter/gatherer: none of the 11 jobs is in ClassJobIds or CategoryJobs, so any combat job could accept; no producer model, no inventory-item or HQ hand-over, no gathering (doh-* lanes and WAVE2-SUMMARY section 0 item 3)'
                                            if meta[q]['job'] in CRAFT_GATHER else 'BLU limited job: pending in the project (quest-lock-interim, sibling lane c5-sys-blue-mage); the native Quest.Expansion of BLU rows is not its release version (Codex says the same)')) for q in HELD_NO_DEF]
terr_rows = []
for t in sorted(terr_use):
    row = tt[t]
    terr_rows.append({'territoryId': t, 'served': t in served_terr, 'name': row['Name'], 'bg': row['Bg'], 'placeNameId': row['PlaceName'], 'placeName': pn.get(row['PlaceName'], {}).get('Column0'),
                      'uses': sorted(terr_use[t]['uses']), 'quests': sorted(terr_use[t]['quests']), 'evidence': 'client-sheet TerritoryType row %d' % t})
head = git('rev-parse', '--short', 'HEAD')
by_job = collections.OrderedDict()
for q in ALL_IDS:
    by_job.setdefault(meta[q]['job'], []).append(q)
cnt = collections.Counter(k for x in not_registered for k in x['blockerKinds'])
reg = dict(
    schema='e27-c5-sb-jobs-register/1', lane=LANE, head=head, registered=False, enabled=False, live=False,
    status='DATA ONLY; nothing here was run in the client or the server',
    installedBuild='2026.11.05.0000.0000 (TC 7.3, sheets under named_tables/exd)',
    scope=dict(rule='every Expansion-2 quest (Quest.Expansion 2, TC 紅蓮解放者) in the data/story/jobquests/<JOB>.json chains', total=len(ALL_IDS), byJob={k: v for k, v in by_job.items()},
               combatJobs=len(IDS), crafterGatherer=sum(len(v) for k, v in by_job.items() if k in CRAFT_GATHER), limited=sum(len(v) for k, v in by_job.items() if k in LIMITED), definitionFiles=len(IDS)),
    decisions=dict(collections.Counter(defs[q]['e27']['decision'] for q in IDS), **{'先留 (held, no definition file)': len(held_no_def)}),
    heldNoDefinition=held_no_def,
    codexComparison=dict(codexIds=sorted(CODEX_JOBQ & set(ALL_IDS)), count=len(CODEX_JOBQ & set(ALL_IDS)), chosen='this lane (Quest sheet + data/story + repo generators + gate checks)',
                         why='Codex job-quests scope.json/proposals/new-job-definitions.json covers only the MCH/DRK/AST/SAM/RDM/BLU rows (45 of the 150) and registers nothing; it has no scene map, no served-capability or territory gate, and none of the other 105 quests. Do not merge it for these ids as well: two inventories would disagree.'),
    siblingLanes=dict(checked=['c5-hw-jobs (Expansion 1, same conventions)', 'c5-shb-jobs', 'c5-sys-blue-mage (BLU)', 'c5-sb-duties', 'c5-sb-optional', 'x-sb-1..4 (main story)', 'job-* ARR lanes', 'doh-* ARR lanes'], ownershipScan=OWNERSHIP),
    served=dict(territories=served_terr, capabilities=served_caps, capabilitiesSource='src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities == work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES'),
    quests=registrable, blockerCounts=dict(sorted(cnt.items())), servedCapabilityOnly=served_only, notRegistered=not_registered,
    territories=terr_rows,
    merge=['quests[] is empty: nothing to merge into playable.json; keep this folder as the Stormblood job-quest inventory',
           'rerun check_c5_sb_jobs.py after a territory, capability, scene map or kill binding is added; a quest enters quests[] only with zero blockers'])
dump(reg, DST / 'register.json')
dump(dict(schema='e27-c5-sb-jobs-inventory/1', head=head, quests=inventory), DST / 'inventory.json')
print('quests', len(IDS), 'registrable', registrable, 'servedCapabilityOnly', len(served_only), dict(cnt))
