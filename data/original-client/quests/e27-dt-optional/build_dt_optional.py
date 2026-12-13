"""E27 lane c5-dt-optional: inventory of the named non-main Dawntrail (Quest.Expansion == 5) quests against the local TC sheets (read-only).
Usage: python -I -B -X utf8 build_dt_optional.py <repo root> <output root>
Reads: Quest/ScenarioTree/JournalGenre/ENpcResident/TerritoryType/PlaceName sheets (FINAL FANTASY XIV TC/素材提取/named_tables/exd),
tools/story/tc-layout.json, data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/msq/scene-map.json,
data/original-client/npcs/*.json, src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities line), git HEAD.
work/codex/dt-base is read as a CLUE only (the 727/157/545 split is re-derived from the sheet and compared).
Writes <out>/data/original-client/quests/e27-dt-optional/{inventory.json,register.json,definitions/<id>.json}.
FINAL (2026-12-12): the 47 role/new-job quests are owned by c5-dt-jobs (ownedBy) and get no definition file here; set E27_DT_JOBS_PATCH=<jobs patch>
to assert that the jobs lane's id set is exactly that set."""
import hashlib, json, os, re, subprocess, sys
from collections import defaultdict, Counter
from pathlib import Path

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
DST = os.path.join(OUT, 'data', 'original-client', 'quests', 'e27-dt-optional')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
import _msq_schema as sheets  # noqa: E402
EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'


if Path(DST).exists() or any((Path(OUT) / f).exists() for f in ('inventory.md', 'territories.md')):
    raise SystemExit('Refusing to overwrite an existing output; use an empty staging folder')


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

named = sorted(i for i, q in quest.items() if q['Expansion'] == 5 and q['Name'])
main = {i for i in named if i in tree and quest[i]['JournalGenre'] in (13, 14)}
OPT = [i for i in named if i not in main]

SM = load(os.path.join(ROOT, 'data', 'story', 'msq', 'scene-map.json'))['quests']
head = git('rev-parse', '--short', 'HEAD')
from e27_defaults import snapshot
SERVED, VISIBLE = snapshot(ROOT)

_np = {}


def npcs(t):
    if t not in _np:
        p = os.path.join(ROOT, 'data', 'original-client', 'npcs', '%d.json' % t)
        if t in VISIBLE and os.path.isfile(p):
            d = load(p)
            _np[t] = ({(n['enpcBaseId'], n['instanceId']) for n in d.get('npcs', [])}, {(n['eobjBaseId'], n['instanceId']) for n in d.get('eobjs', [])})
        else:
            _np[t] = None
    return _np[t]


def pname(t):
    r = tterr.get(t)
    return (place.get(r['Column5'], {}).get('Column0') or None) if r else None


def category(g, name, rw, steps):
    """Selection groups requested by the lane line. Rule text in STATUS.md; genre names are the TC JournalGenre names (MEASURED, JournalGenre.Column3)."""
    if rw['instanceContentUnlock']:
        return 'duty-unlock'
    if g == '阿卡狄亞登天鬥技場':
        return 'raid-unlock-arcadion'
    if g == '瓦納·迪爾的回響':
        return 'alliance-echoes-of-vanadiel'
    if g == '蜃景幻界新月島':
        return 'feature-occult-crescent'
    if g == '幻影武器':
        return 'feature-phantom-weapon'
    if g.startswith('希爾迪布蘭德歸來'):
        return 'hildibrand'
    if '職能' in g and '任務' in g:
        return 'role'
    if name.startswith('\ue0be') and g == '劇情任務':
        return 'tourism-company-chain'
    if g in ('五金店任務', '筆記工坊任務', '鮮榨果藝任務', '奇珍異寶任務', '隨心釣任務', '萬貨街劇情任務'):
        return 'crafter-gatherer-guild'
    if g in ('毒蛇劍士任務', '繪靈法師任務'):
        return 'new-job'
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
    r['unlocksFeature'] = bool(rw['unlocks'] or rw['systemReward'] or rw['emote'] or rw['action'] or rw['instanceContentUnlock'])
    m = SM.get(str(qid))
    r['sceneMap'] = None if m is None else dict(complete=m['complete'], basis=m['basis'])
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

# Ownership (WAVE5 section 0.4: "jobs lane wins; the optional lane's same-id files are not integrated"). c5-dt-jobs covers exactly JournalGenre
# 193/194 (new-job) and 225-230 (role) of Expansion 5, i.e. this lane's categories 'role' and 'new-job'. Those quests stay in the inventory
# (counts, territories) with ownedBy set, but get no definition file and are not counted as this lane's decisions.
JOBS_LANE = 'c5-dt-jobs'
OWNED = {r['id'] for r in inv if r['category'] in ('role', 'new-job')}
_jobs_patch = os.environ.get('E27_DT_JOBS_PATCH')
if _jobs_patch:
    _ids = {int(m) for m in re.findall(r'^\+\+\+ b/data/original-client/quests/e27-dt-jobs/(\d+)\.json', open(_jobs_patch, encoding='utf-8').read(), re.M)}
    assert _ids == OWNED, ('jobs lane id set differs', sorted(_ids ^ OWNED))
for r in inv:
    r['ownedBy'] = JOBS_LANE if r['id'] in OWNED else None

TERR = {t: dict(id=t, placeName=pname(t), npcData=npcs(t) is not None, quests=sorted(terrs[t])) for t in sorted(terrs)}
for r in inv:
    r['unservedTerritories'] = [t for t in r['territories'] if not TERR[t]['npcData']]
    kinds, blockers = [], []
    if r['unservedTerritories']:
        kinds.append('territory-not-served')
        blockers.append('territory without default runtime NPC coverage: ' + ', '.join('%d %s' % (t, TERR[t]['placeName']) for t in r['unservedTerritories']))
    if r['closedCapabilities']:
        kinds.append('unserved-capability')
        blockers.append('closed capability: ' + ', '.join(r['closedCapabilities']))
    if r['questBattles']:
        kinds.append('quest-battle')
        blockers.append('OPEN: individual quest battle entry and clear not verified')
    if r['instanceContent']:
        kinds.append('instance-duty')
        blockers.append('OPEN: individual duty entry and clear not verified')
    if r['sceneMap'] is None:
        kinds.append('scene-dispatch-open')
        blockers.append('no entry in data/story/msq/scene-map.json (scene dispatch not determined)')
    elif not r['sceneMap']['complete']:
        kinds.append('scene-dispatch-open')
        blockers.append('scene-map.json complete=false')
    elif r['sceneMap']['basis'] == 'inferred-order':
        kinds.append('scene-dispatch-inferred')
        blockers.append('scene-map.json basis inferred-order only')
    if not r['hasScenarioTree']:
        pass
    r['blockerKinds'], r['blockers'] = sorted(set(kinds)), blockers
    r['registrable'] = not blockers

reg = dict(schema='e27-dt-optional-register/1', lane='c5-dt-optional', head=head, registered=False, enabled=False, live=False,
           note='Inert data. Nothing reads data/original-client/quests/e27-dt-optional. A quest is in quests[] only when every territory has default runtime NPC coverage, no capability outside '
                'the served set is needed, no quest battle or duty is involved and scene-map.json says complete with a non-inferred basis.',
           servedCapabilities=sorted(SERVED), quests=[r['id'] for r in inv if r['registrable'] and not r['ownedBy']],
           ownedByOtherLane={JOBS_LANE: sorted(OWNED)},
           counts=dict(named=len(named), main=len(main), optional=len(OPT), ownedByOtherLane=len(OWNED), definitionsHere=len(OPT) - len(OWNED),
                       registrable=sum(r['registrable'] for r in inv if not r['ownedBy']),
                       capFreeHere=sorted(r['id'] for r in inv if not r['ownedBy'] and not (r['unservedTerritories'] or r['closedCapabilities'] or r['questBattles'] or r['instanceContent'])),
                       byCategory=dict(sorted(Counter(r['category'] for r in inv).items())),
                       byBlockerKinds=dict(sorted(Counter('+'.join(r['blockerKinds']) or 'none' for r in inv).items()))),
           notRegistered=[dict(id=r['id'], name=r['name'], category=r['category'], ownedBy=r['ownedBy'], blockerKinds=r['blockerKinds'], blockers=r['blockers']) for r in inv if not r['registrable'] or r['ownedBy']],
           territories=list(TERR.values()))
dump(reg, os.path.join(DST, 'register.json'))
dump(dict(schema='e27-dt-optional-inventory/1', head=head, quests=inv), os.path.join(DST, 'inventory.json'))
print(json.dumps(reg['counts'], ensure_ascii=False, indent=1))
print('territories with data:', [t for t in TERR if TERR[t]['npcData']])

# ---- per-quest definition files: one inert file for EVERY optional quest (record + blockers); scene/speaker detail only where no capability/territory/duty blocker --------
PLAYABLE = {q['questId'] for q in load(os.path.join(ROOT, 'data', 'original-client', 'quests', 'playable.json'))['quests']}
CODEX = load(os.path.join(ROOT, 'work', 'codex', 'dt-base', 'optional-quests', 'inventory.json'))
codex_new = {int(k) for k in CODEX['new']}
codex_excl = {int(k): v for k, v in CODEX['excluded'].items()}
cands = []
for r in inv:
    if r['ownedBy']:
        continue  # defined by c5-dt-jobs (data/original-client/quests/e27-dt-jobs/<id>.json); no second definition here
    free = not r['unservedTerritories'] and not r['closedCapabilities'] and not r['questBattles'] and not r['instanceContent']
    d = dict(schema='e27-dt-optional-definition/1', registered=False, enabled=False, live=False,
             note='Inert definition record. Not a definitions-e25d entry and not read by any code. Scene dispatch (which scene plays for which actor at which sequence) is not determined '
                  'unless scene-map.json says complete with a non-inferred basis; never load as playable while blockers is non-empty.',
             questId=r['id'], name=r['name'], category=r['category'], level=r['level'], journal=r['journal'], previous=r['previous'], previousJoin=r['previousJoin'],
             previousNotPlayable=[x for x in r['previous'] if x not in PLAYABLE], issuer=r['issuer'], receiver=r['receiver'], steps=r['steps'],
             territories=r['territories'], rewards=r['rewards'], capabilities=r['capabilities'], closedCapabilities=r['closedCapabilities'],
             questBattles=r['questBattles'], instanceContent=r['instanceContent'],
             ownedElsewhere=('codex job-quests patch (clue, not in repo)' if r['id'] in codex_excl else None),
             e27=dict(blockers=r['blockers'], blockerKinds=r['blockerKinds'], registrable=r['registrable'], capFree=free))
    if free:
        sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % r['id']))
        scenes = {}
        for s_ in sc['scenes']:
            keys = sorted({x['speakerKey'] for x in s_['steps'] if x['kind'] in ('talk', 'system_talk') and x.get('speakerKey')})
            kinds = sorted({x['kind'] for x in s_['steps'] if x['kind'] in ('cutscene', 'trade', 'yes_no', 'menu', 'quest_offer', 'quest_reward', 'quest_completed', 'spawn', 'system_talk')})
            scenes[str(s_['scene'])] = dict(speakerKeys=keys, kinds=kinds)
        d['scenes'] = scenes
        d['speakers'] = {k: dict(name=v.get('name'), basis=v.get('basis'), candidates=v.get('candidates')) for k, v in sc['speakers'].items()}
        cands.append(r['id'])
    dump(d, os.path.join(DST, 'definitions', '%d.json' % r['id']))
print('capFree definitions (with scenes)', cands)
print('codex new set equals optional minus codex-excluded:', codex_new == {r['id'] for r in inv} - set(codex_excl), len(codex_new), len(codex_excl & {r['id']: 1 for r in inv}.keys()) if False else sum(1 for r in inv if r['id'] in codex_excl))

reg = load(os.path.join(DST, 'register.json'))
reg['codexClue'] = dict(source='work/codex/dt-base/optional-quests/inventory.json', usedAsValueSource=False, newCount=len(codex_new), excludedCount=len(codex_excl),
                        excludedMineAreJobQuests=sorted(r['id'] for r in inv if r['id'] in codex_excl),
                        newEqualsOptionalMinusExcluded=(codex_new == {r['id'] for r in inv} - set(codex_excl)))
reg['openOutsideQuestSheet'] = [
    dict(topic='custom deliveries (顧客委託 / SatisfactionNpc)', state='OPEN', reason='No Satisfaction* sheet in named_tables/exd (ls | grep -i satisf: empty) and no Quest row is a delivery; nothing to define'),
    dict(topic='alliance-raid / dungeon unlock chains by instanceContentUnlock', state='MEASURED', reason='%d optional quests carry rewards.instanceContentUnlock' % sum(1 for r in inv if r['rewards']['instanceContentUnlock'])),
]
reg['featureUnlockQuests'] = [r['id'] for r in inv if r['unlocksFeature']]
dump(reg, os.path.join(DST, 'register.json'))
print('featureUnlockQuests', len(reg['featureUnlockQuests']))
