"""E27 lane c5-shb-optional: inventory of the named non-main Shadowbringers (Quest.Expansion == 3) quests against the local TC sheets (read-only).
Usage: python -I -B -X utf8 build_shb_optional.py <repo root> <output root>
Reads: Quest/ScenarioTree/JournalGenre/ENpcResident/TerritoryType/PlaceName sheets (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd),
tools/story/tc-layout.json, data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/msq/scene-map.json,
data/original-client/npcs/*.json, src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities line), git HEAD.
work/codex/shb-base is read as a CLUE only (the 727/157/545 split is re-derived from the sheet and compared).
Writes <out>/data/original-client/quests/e27-shb-optional/{inventory.json,register.json} and <out>/inventory.md."""
import hashlib, json, os, re, subprocess, sys
from collections import defaultdict, Counter
from pathlib import Path

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
DST = os.path.join(OUT, 'data', 'original-client', 'quests', 'e27-shb-optional')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
import _msq_schema as sheets  # noqa: E402
EXD = Path(os.environ.get('E27_TABLES') or Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd')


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
assert not sheets.MISSING_PAGES

named = sorted(i for i, q in quest.items() if q['Expansion'] == 3 and q['Name'])
main = {i for i in named if i in tree and quest[i]['JournalGenre'] in (8, 9, 10)}
OPT = [i for i in named if i not in main]

SM = load(os.path.join(ROOT, 'data', 'story', 'msq', 'scene-map.json'))['quests']
SMQ = load(os.path.join(ROOT, 'data', 'story', 'quests', 'scene-map.json'))['quests']  # all-quest map (5262 quests); the msq map wins when both have the id
# ids owned by lane c5-shb-jobs (single definition set for job + role quests; WAVE5-SUMMARY 0.4): same rule as that lane
JOB_GENRES = set()
for _f in sorted(Path(ROOT, 'data', 'story', 'jobquests').glob('*.json')):
    _j = load(_f)
    if 'classJob' in _j:
        JOB_GENRES |= {g['id'] for g in _j['classJob']['genres']}
ROLE_GENRES = {214, 215, 216, 217}
assert JOB_GENRES, 'data/story/jobquests missing (gitignored local data)'
JOBS_LANE = {i for i in OPT if quest[i]['JournalGenre'] in JOB_GENRES | ROLE_GENRES}
_cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
SERVED = set(re.findall(r'"([^"]+)"', next(l for l in _cs.splitlines() if ' FrontServedCapabilities = ' in l)))
assert SERVED == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}, SERVED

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


def pname(t):
    r = tterr.get(t)
    return (place.get(r['Column5'], {}).get('Column0') or None) if r else None


def category(g, name, rw, steps):
    """Selection groups requested by the lane line. Rule text in STATUS.md; genre names are the TC JournalGenre names."""
    if rw['instanceContentUnlock']:
        return 'duty-unlock'
    if g in ('伊甸',) or '同盟' in name:
        return 'raid-unlock'
    if g.endswith('職能任務：漆黑之章') or g == '職能劇情任務：漆黑之章':
        return 'role'
    if g.endswith('任務') and not g.startswith('支線') and g not in ('劇情任務', '日常任務', '中庸工藝館劇情任務'):
        return 'job-or-new-job'
    if g.startswith('支線任務'):
        return 'side'
    if g == '日常任務':
        return 'daily'
    if rw['unlocks'] or rw['systemReward']:
        return 'feature-unlock'
    return 'other:' + (g or '(no genre)')


inv, terrs = [], {}
for qid in OPT:
    p = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    qs = quest[qid]
    assert p['name'] == qs['Name'], qid
    assert p['requirements']['classJobLevel'] == qs['ClassJobLevel.0'], qid
    assert [x['id'] for x in p['requirements']['previousQuests']] == [qs['PreviousQuest.%d' % j] for j in range(3) if qs['PreviousQuest.%d' % j]], qid
    assert p['issuer']['kind'] != 'ENpcResident' or p['issuer']['name'] == enpc[p['issuer']['id']]['Column0'], qid
    assert p['target']['kind'] != 'ENpcResident' or p['target']['name'] == enpc[p['target']['id']]['Column0'], qid
    g = genre[qs['JournalGenre']]['Column3']
    r = dict(id=qid, name=p['name'], nativeId=p['nativeId'], level=p['requirements']['classJobLevel'], journal=g,
             previous=[x['id'] for x in p['requirements']['previousQuests']], previousJoin=p['requirements']['previousQuestJoinMeaning'],
             hasScenarioTree=qid in tree)

    def place_of(x):
        pl = x.get('placement') or {}
        t = pl.get('territoryId')
        ex = bool(t and npcs(t) and (x['id'], pl.get('levelId')) in npcs(t)[0])
        return dict(id=x['id'], name=x['name'], territory=t, levelRow=pl.get('levelId'), exactInstance=ex)
    r['issuer'], r['receiver'] = place_of(p['issuer']), place_of(p['target'])
    steps = defaultdict(list)
    for t in p['objectives']['todos']:
        steps[t['completesSeq']].append(t)
    stl = []
    for seq in sorted(steps):
        kinds = set()
        for t in steps[seq]:
            roles = {(x['kind'], x['role']) for x in t['targets']}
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
        stl.append(dict(seq=seq, kinds=sorted(kinds), todos=[t['text'] for t in steps[seq]]))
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
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid)) if os.path.isfile(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid)) else None
    sk = set()
    if sc:
        for s in sc['scenes']:
            for x in s['steps']:
                if x['kind'] in ('trade', 'cutscene', 'yes_no_battle', 'equip', 'gimmick', 'spawn', 'move'):
                    sk.add(x['kind'])
    r['cutscenes'] = len(p['cutscenes'])
    r['instanceContent'] = p['content']['instanceContent']
    r['questBattles'] = p['content']['questBattles']
    r['enemies'] = len(p['enemies'])
    r['itemsUsed'] = len(p['itemsUsed'])
    rw = p['rewards']
    r['rewards'] = dict(gil=rw['gil'], items=len(rw['items']), optionalItems=len(rw['optionalItems']), unlocks=rw['unlocks'], systemReward=rw['systemReward'],
                        emote=rw['emote'], action=rw['action'], instanceContentUnlock=rw['instanceContentUnlock'])
    r['category'] = category(g, p['name'], r['rewards'], stl)
    m, src = (SM.get(str(qid)), 'data/story/msq/scene-map.json') if str(qid) in SM else (SMQ.get(str(qid)), 'data/story/quests/scene-map.json')
    r['sceneMap'] = None if m is None else dict(source=src, complete=m['complete'], basis=m['basis'],
                                                 unassignedScenes=m.get('unassignedScenes', []), noUnassignedContent=m.get('noUnassignedContent'))
    r['ownerLane'] = 'c5-shb-jobs' if qid in JOBS_LANE else None
    kinds_flat = {k for s in stl for k in s['kinds']}
    caps = set()
    if 'kill' in kinds_flat:
        caps.add('event-enemies')
    if 'interact-eobj' in kinds_flat or 'area' in kinds_flat:
        caps.add('eobj-interact')
    if any('情感動作' in t for s_ in stl for t in s_['todos']):
        caps.add('emote')
    if r['questBattles']:
        caps.add('quest-battle')
    if r['instanceContent']:
        caps.add('instance-duty')
    if r['cutscenes']:
        caps.add('cutscene')
    if 'trade' in sk or r['itemsUsed']:
        caps.add('hand-over')
    r['capabilities'] = sorted(caps)
    r['closedCapabilities'] = sorted(caps - SERVED)
    inv.append(r)

PLAYABLE = {q['questId'] for q in load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json'))['quests']}
TERR = {t: dict(id=t, placeName=pname(t), npcData=npcs(t) is not None, quests=sorted(terrs[t])) for t in sorted(terrs)}
for r in inv:
    r['unservedTerritories'] = [t for t in r['territories'] if not TERR[t]['npcData']]
    kinds, blockers = [], []
    if r['unservedTerritories']:
        kinds.append('territory-not-served')
        blockers.append('territory without NPC data: ' + ', '.join('%d %s' % (t, TERR[t]['placeName']) for t in r['unservedTerritories']))
    if r['closedCapabilities']:
        kinds.append('unserved-capability')
        blockers.append('closed capability: ' + ', '.join(r['closedCapabilities']))
    if r['questBattles']:
        kinds.append('quest-battle')
    if r['instanceContent']:
        kinds.append('instance-duty')
    if r['ownerLane']:
        kinds.append('owned-by-other-lane')
        blockers.append('defined by lane %s (job / role quest); inventory row only here' % r['ownerLane'])
    sm = r['sceneMap']
    if sm is None:
        kinds.append('scene-dispatch-open')
        blockers.append('no entry in data/story/msq/scene-map.json or data/story/quests/scene-map.json (scene dispatch not determined)')
    elif not sm['complete']:
        kinds.append('scene-dispatch-open')
        blockers.append('%s complete=false' % sm['source'])
    elif sm['unassignedScenes'] and not sm['noUnassignedContent']:
        kinds.append('scene-dispatch-open')
        blockers.append('%s: content scenes %s are not assigned to any step' % (sm['source'], sm['unassignedScenes']))
    elif sm['basis'] in ('inferred-order', 'inferred-name'):
        kinds.append('scene-dispatch-inferred')
        blockers.append('%s basis %s only' % (sm['source'], sm['basis']))
    notp = [x for x in r['previous'] if x not in PLAYABLE]
    if notp:
        kinds.append('prerequisite-not-playable')
        blockers.append('previous quests not in playable.json: %s' % notp)
    if not r['hasScenarioTree']:
        pass
    r['blockerKinds'], r['blockers'] = sorted(set(kinds)), blockers
    r['registrable'] = not blockers

head = git('rev-parse', '--short', 'HEAD')
reg = dict(schema='e27-shb-optional-register/1', lane='c5-shb-optional', head=head, registered=False, enabled=False, live=False,
           note='Inert data. Nothing reads data/original-client/quests/e27-shb-optional. A quest is in quests[] only when every territory has NPC data, no capability outside '
                'the served set is needed, no quest battle or duty is involved, scene-map.json (msq map first, then data/story/quests/scene-map.json) says complete '
                'with a non-inferred basis and no unassigned content scene, every previous quest is in playable.json, and no other lane owns the id.',
           ownedByOtherLanes=dict(lane='c5-shb-jobs', rule='Quest.Expansion 3 and JournalGenre in data/story/jobquests classJob.genres or 214-217', ids=sorted(JOBS_LANE)),
           servedCapabilities=sorted(SERVED), quests=[r['id'] for r in inv if r['registrable']],
           counts=dict(named=len(named), main=len(main), optional=len(OPT), registrable=sum(r['registrable'] for r in inv),
                       byCategory=dict(sorted(Counter(r['category'] for r in inv).items())),
                       byBlockerKinds=dict(sorted(Counter('+'.join(r['blockerKinds']) or 'none' for r in inv).items()))),
           notRegistered=[dict(id=r['id'], name=r['name'], category=r['category'], blockerKinds=r['blockerKinds'], blockers=r['blockers']) for r in inv if not r['registrable']],
           territories=list(TERR.values()))
dump(reg, os.path.join(DST, 'register.json'))
dump(dict(schema='e27-shb-optional-inventory/1', head=head, quests=inv), os.path.join(DST, 'inventory.json'))
print(json.dumps(reg['counts'], ensure_ascii=False, indent=1))
print('territories with data:', [t for t in TERR if TERR[t]['npcData']])

# ---- drafts: quests that need no closed capability, no unserved territory, no quest battle/duty (talk-only) -------------------------------
cands = [r for r in inv if not r['ownerLane'] and not r['unservedTerritories'] and not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']]
for r in cands:
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % r['id']))
    scenes = {}
    for s in sc['scenes']:
        keys = sorted({x['speakerKey'] for x in s['steps'] if x['kind'] in ('talk', 'system_talk') and x.get('speakerKey')})
        kinds = sorted({x['kind'] for x in s['steps'] if x['kind'] in ('cutscene', 'trade', 'yes_no', 'menu', 'quest_offer', 'quest_reward', 'quest_completed', 'spawn', 'system_talk')})
        scenes[str(s['scene'])] = dict(speakerKeys=keys, kinds=kinds)
    speakers = {k: dict(name=v.get('name'), basis=v.get('basis'), candidates=v.get('candidates')) for k, v in sc['speakers'].items()}
    dump(dict(schema='e27-shb-optional-draft/1', registered=False, enabled=False,
              note='Draft only, not a definitions-e25d entry. Scene dispatch (which scene is played for which actor at which sequence) is not determined: see sceneMap '
                   '(data/story/quests/scene-map.json) and e27.blockers; the scripts are multi-scene. Do not load.',
              questId=r['id'], name=r['name'], level=r['level'], journal=r['journal'], previous=r['previous'], previousJoin=r['previousJoin'],
              previousNotPlayable=[x for x in r['previous'] if x not in PLAYABLE], issuer=r['issuer'], receiver=r['receiver'], steps=r['steps'],
              rewards=r['rewards'], scenes=scenes, speakers=speakers,
              sceneMap=r['sceneMap'], e27=dict(blockers=r['blockers'], blockerKinds=r['blockerKinds'])), os.path.join(DST, 'drafts', '%d.json' % r['id']))
print('drafts', [r['id'] for r in cands])
