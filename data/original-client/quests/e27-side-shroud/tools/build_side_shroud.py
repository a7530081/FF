"""side-shroud lane builder: 2.0 side quests issued in the Black Shroud regions and Gridania -> per-quest definition files,
register.json (default off) and inventory.json.  Read-only on every source.
  python -I -B -X utf8 build_side_shroud.py --out-root <dir> [--overlaps <overlaps.json>]
  (writes <dir>/data/original-client/quests/e27-side-shroud/)
Labels in every output: MEASURED (sheet row / file) / INFERRED / OPEN."""
import sys, json, re, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _sheets import *   # REPO, table, HEADERS

LANE = 'side-shroud'
SCHEMA = 'e27-side-quest/1'
# Issuer territories (TerritoryType ids; names verbatim from data/story/quests-index.json = local PlaceName).  183 is the second 格里達尼亞新街 row
# the Quest sheet uses for some issuers (MEASURED: index issuer.territoryName of 65575).  204 = 神勇隊司令室 (issuer of 66544/66545).
TERRITORIES = {132: '格里達尼亞新街', 133: '格里達尼亞舊街', 183: '格里達尼亞新街', 148: '黑衣森林中央林區', 152: '黑衣森林東部林區',
               153: '黑衣森林南部林區', 154: '黑衣森林北部林區', 204: '神勇隊司令室'}
MAX_LEVEL = 50
SERVED = ['guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup']

def arg(name, default):
    return Path(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default
if __name__ != "__main__" or "--out-root" not in sys.argv:
    raise SystemExit("run only with --out-root <empty scratch directory>")
out_root = arg('--out-root', None).resolve()
if out_root.exists() and any(out_root.iterdir()):
    raise SystemExit("output must be an empty scratch directory")
OUT = out_root / 'data/original-client/quests/e27-side-shroud'
OUT.mkdir(parents=True, exist_ok=True)
overlap_file = arg('--overlaps', HERE / 'overlaps.json' if (HERE / 'overlaps.json').exists() else HERE.parent / 'overlaps.json')
overlaps = json.load(open(overlap_file, encoding='utf-8'))['mentions'] if overlap_file.exists() else {}

def W(path, text):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)

def J(p):
    return json.load(open(REPO / p, encoding='utf-8'))

index = J('data/story/quests-index.json')['quests']
by_id = {q['id']: q for q in index}
playable = {q['questId']: q for q in J('data/original-client/quests/playable.json')['quests']}
qexp = J('data/original-client/quests/quest-exp.json')
kb_all = J('data/original-client/quests/kill-bindings.json')['bindings'] + J('data/original-client/quests/kill-bindings-e25d.json')['bindings']
kills_by = collections.defaultdict(list)
for b in kb_all:
    kills_by[(b['questId'], b['bnpcBaseId'])].append(b)

# ENpc placement: enpcBaseId -> territories whose npcs/<T>.json (or npc-placements-e25d) list it
npc_terr = collections.defaultdict(set)
for f in sorted((REPO / 'data/original-client/npcs').glob('*.json')):
    d = json.load(open(f, encoding='utf-8'))
    for n in d.get('npcs', []):
        npc_terr[n['enpcBaseId']].add(d['territory'])
for n in J('data/original-client/quests/npc-placements-e25d.json')['placements']:
    npc_terr[n['enpcBaseId']].add(n['territory'])

# spawn datasets (ambient groups per territory, tier legacy_layout_candidate / observation_cluster): a group is NOT placement evidence
SPAWN_T = (148, 152, 153, 154, 132, 133)
spawn_by = collections.defaultdict(list)
spawn_files = []
for t in SPAWN_T:
    f = REPO / f'data/original-client/spawns/{t}.json'
    if not f.exists():
        continue
    spawn_files.append(f'data/original-client/spawns/{t}.json')
    sd = json.load(open(f, encoding='utf-8'))
    for key in ('ambient', 'candidateClusters'):
        for g in sd.get(key, []):
            nm = g.get('bnpcName', {}).get('id', {}).get('value')
            spawn_by[(g['bnpcBase']['value'], nm)].append({'territory': t, 'list': key, 'groupKey': g['groupKey'], 'tier': g['bnpcBase'].get('tier'),
                                                           'count': g.get('count', g.get('rows'))})

# ---------------------------------------------------------------- inventory
def in_scope(q):
    i = q['issuer']
    return bool(q['expansion'] == '新生艾奧傑亞' and q['section'] == '支線任務' and i and i.get('territoryId') in TERRITORIES and q['level'] <= MAX_LEVEL)
scope = sorted((q for q in index if in_scope(q)), key=lambda q: q['id'])
ids = [q['id'] for q in scope]
idset = set(ids)
other = [q for q in index if q['expansion'] == '新生艾奧傑亞' and q['section'] != '支線任務' and q['issuer'] and q['issuer'].get('territoryId') in TERRITORIES and q['level'] <= MAX_LEVEL]

# ---------------------------------------------------------------- sheets (direct read)
QKEYS = (['Name', 'GilReward', 'CurrencyReward', 'CurrencyRewardCount', 'ExpFactor', 'ItemRewardType', 'TomestoneReward',
          'ReputationReward', 'EmoteReward', 'ActionReward', 'GCTypeReward', 'InstanceContentUnlock', 'ClassJobLevel[0]',
          'SystemReward[0]', 'SystemReward[1]', 'GeneralActionReward[0]', 'GeneralActionReward[1]', 'OtherReward']
        + [f'Reward[{i}]' for i in range(7)] + [f'ItemCountReward[{i}]' for i in range(7)]
        + [f'OptionalItemReward[{i}]' for i in range(5)] + [f'OptionalItemCountReward[{i}]' for i in range(5)] + [f'OptionalItemIsHQReward[{i}]' for i in range(5)])
quest_sheet = table('Quest', QKEYS, idset)
qdef = {q: J(f'data/story/quests/quests/{q}.json') for q in ids}
need_items = set()
for r in quest_sheet.values():
    for i in range(7): need_items.add(r[f'Reward[{i}]'])
    for i in range(5): need_items.add(r[f'OptionalItemReward[{i}]'])
    need_items.add(r['CurrencyReward'])
need_items.discard(0)
item_name = {k: v['Name'] for k, v in table('Item', ['Name'], need_items).items()}
need_names = {b['bnpcNameId'] for (qid, base), bs in kills_by.items() if qid in idset for b in bs if b.get('bnpcNameId')}
need_names |= {c['bnpcNameId'] for q in ids for e in qdef[q]['enemies'] for c in e.get('bnpcNameCandidates', [])}
eb_file = J('data/story/quests/enemy-bindings.json')['quests']
bnpc_name = {k: v['Singular'] for k, v in table('BNpcName', ['Singular'], need_names).items()}

def exp_amount(factor, level):
    i = min(max(level, 1), len(qexp['scaledQuestXp'])) - 1
    return factor * qexp['scaledQuestXp'][i] * qexp['questExpModifier'][i] // 100

# ---------------------------------------------------------------- per quest
GET_RE = re.compile(r'得到|取得|獲得|入手|蒐集|收集')
def scene_summary(q):
    p = REPO / f'data/story/scenes/{q}.json'
    if not p.exists():
        return None
    s = json.load(open(p, encoding='utf-8'))
    methods = collections.Counter(st['method'] for sc in s['scenes'] for st in sc['steps'])
    return {'source': f'data/story/scenes/{q}.json (client-lua-static)', 'scenes': len(s['scenes']), 'npcTrade': methods.get('NpcTrade', 0),
            'playCutScene': methods.get('PlayCutScene', 0), 'staged': methods.get('PlayCamera', 0) + methods.get('CreateCharacter', 0) > 0,
            'yesNo': methods.get('YesNo', 0), 'inventory': methods.get('Inventory', 0), 'howTo': methods.get('HowTo', 0)}

def build(q):
    ix = by_id[q]; d = qdef[q]; sh = quest_sheet[q]; rq = d['requirements']
    params = {}
    for p in d['questParams']:
        params.setdefault(re.sub(r'\d+', 'N', p['instruction']), []).append(p['value'])
    pnames = set(params)
    todos = d['objectives']['todos']
    sc = scene_summary(q)
    steps = []
    kinds = set()
    for t in todos:
        tg = t['targets']
        tk = {(x['kind'], x['role']) for x in tg}
        txt = t['text']
        if any(k == 'BNpcBase' for k, _ in tk):
            kind = 'kill-drop-event-item' if GET_RE.search(txt) and d['itemsUsed'] else 'kill'
        elif any(k == 'EObj' for k, _ in tk):
            kind = 'eobj-interact'
        elif any(k == 'special' for k, _ in tk):
            kind = 'content-result'
        elif any(r == 'area-target' for _, r in tk):
            kind = 'location'
        elif '報告' in txt:
            kind = 'report'
        elif '交給' in txt or '查看' in txt:
            kind = 'hand-over'
        else:
            kind = 'talk'
        kinds.add(kind)
        steps.append({'todoIndex': t['index'], 'completesSeq': t['completesSeq'], 'qty': t['qty'], 'kind': kind, 'text': txt,
                      'targets': [{'kind': x['kind'], 'role': x['role'], 'id': x['id'], 'name': x['name'] or None} for x in tg],
                      'position': ({'territory': t['levelDetails'][0]['territoryName'], 'xyz': t['levelDetails'][0]['position']} if t['levelDetails'] else None)})
    enemies = []
    for e in d['enemies']:
        base = e['bnpcBaseId']
        rows = []
        for b in kills_by.get((q, base), []):
            nm = bnpc_name.get(b['bnpcNameId'])
            rows.append({'seq': b['seq'], 'bnpcNameId': b['bnpcNameId'], 'nameTC': nm, 'nameMatchesBinding': nm == b.get('name'), 'tier': b['tier'],
                         'evidence': b.get('evidence'), 'territories': b.get('territories')})
        status = 'open'
        if rows and all(r['nameMatchesBinding'] for r in rows):
            status = 'reference' if all(r['tier'].startswith('reference') for r in rows) else 'bound'
        elif rows:
            status = 'name-mismatch'
        cands = [{'bnpcNameId': c['bnpcNameId'], 'name': c['name'], 'nameSheetTC': bnpc_name.get(c['bnpcNameId']), 'matchesSheet': bnpc_name.get(c['bnpcNameId']) == c['name'],
                  'captureCount': c.get('count'), 'territory': c.get('territoryId')} for c in e.get('bnpcNameCandidates', [])]
        sp = [g for c in cands for g in spawn_by.get((base, c['bnpcNameId']), [])]
        readiness = 'spawn-group+single-candidate' if sp and len(cands) == 1 else ('spawn-group+several-candidates' if sp else ('candidate-only' if cands else 'none'))
        ebe = eb_file.get(str(q), {}).get('enemies', {}).get(e['instruction'])
        enemies.append({'param': e['instruction'], 'bnpcBaseId': base, 'candidateKind': ('none' if not cands else 'single' if len(cands) == 1 else 'ambiguous'),
                        'questCandidates': cands,
                        'enemyBindingsFile': ({'status': ebe['status'], 'candidateKind': ebe.get('candidateKind'), 'territories': ebe.get('territory', {}).get('candidates')} if ebe else None),
                        'spawnGroups': sp, 'spawnDatasetsChecked': spawn_files, 'readiness': readiness,
                        'candidateBasis': 'candidates are spawn-capture names for the BNpcBase (reference-derived, placement not confirmed): NOT a binding',
                        'bindings': rows, 'status': status})
    actors = {}
    for x in [d['issuer']] + [x for t in todos for x in t['targets'] if x['kind'] == 'ENpcResident']:
        actors[x['id']] = {'id': x['id'], 'name': x['name'], 'placedInTerritories': sorted(npc_terr.get(x['id'], [])), 'placed': bool(npc_terr.get(x['id']))}
    prev = []
    for p in rq['previousQuests']:
        pid = p['id']
        prev.append({'id': pid, 'name': p.get('name') or (by_id.get(pid) or {}).get('name'), 'genre': (by_id.get(pid) or {}).get('genre'),
                     'where': 'lane' if pid in idset else ('playable.json' if pid in playable else 'other')})
    trade = bool(sc and sc['npcTrade'])
    cutscene = bool(d['cutscenes']) or bool(sc and sc['playCutScene'])
    rw = d['rewards']
    blockers = []
    def B(code, text, ev='MEASURED'):
        blockers.append({'code': code, 'text': text, 'evidence': ev})
    if 'eobj-interact' in kinds or d['scriptEventObjects']:
        B('B-EOBJ', 'EObj interaction step (EOBJECT params %s, EVENT_ACTION_SEARCH %s): eobj-interact is a rules step type but not among the front served capabilities %s'
          % (params.get('EOBJECTN', []), params.get('EVENT_ACTION_SEARCH', 'none'), SERVED), 'MEASURED questParams + ClientQuests.cs:140')
    if 'kill-drop-event-item' in kinds:
        B('B-EVENTITEM-DROP', 'an event item is obtained from a defeated enemy (ToDo "%s"); no served capability grants an event item from a kill' % [s['text'] for s in steps if s['kind'] == 'kill-drop-event-item'][0], 'MEASURED ToDo text')
    if d['itemsUsed'] and not trade and not kinds & {'eobj-interact', 'kill-drop-event-item'} and not d['scriptEventObjects']:
        B('B-EVENTITEM', 'event item(s) %s used without an NpcTrade scene: how it is granted/used is OPEN' % [i['name'] for i in d['itemsUsed']], 'MEASURED questParams ITEM')
    for en in enemies:
        if en['status'] == 'open':
            B('B-KILL-UNBOUND', 'kill target %s (BNpcBase %d) has no BNpcName binding in kill-bindings(-e25d).json; candidates (%s): %s; spawn dataset: %s'
              % (en['param'], en['bnpcBaseId'], en['candidateKind'], [c['name'] for c in en['questCandidates']] or 'none', en['readiness']))
        elif en['status'] == 'name-mismatch':
            B('B-KILL-NAME', 'binding name differs from the BNpcName sheet row for %s' % en['param'])
    if 'content-result' in kinds or d['content']['instanceContent'] or 'INSTANCEDUNGEONN' in pnames or d['content']['questBattles']:
        B('B-INSTANCE', 'duty / instance content step (content %s, INSTANCEDUNGEON %s)' % (d['content']['instanceContent'], params.get('INSTANCEDUNGEONN')))
    leve = sorted(pnames & {'LEVE', 'GL_ASSIGNMENT', 'UNLOCK_IMAGE_LEVE', 'HOWTO_ID_LEVEN'})
    if leve:
        B('B-LEVE', 'leve system unlock side effect %s; owned by c5-sys-leves / open-levequest' % leve)
    side = []
    if rw['emote']: side.append('emote')
    if rw['action']: side.append('action')
    if rw['generalActions']: side.append('general action')
    if rw['systemReward']: side.append('system reward')
    if rw['instanceContentUnlock']: side.append('instance unlock')
    if rw['gcTypeReward']: side.append('grand company reward')
    if rw['unlocks']: side.append('unlock')
    unl = sorted({u['instruction'] for u in d['unlockParams'] if u['instruction'].startswith('UNLOCK')})
    if unl: side.append('client unlock param ' + ','.join(unl))
    if sh['CurrencyReward'] or sh['TomestoneReward'] or sh['ReputationReward']: side.append('currency/tomestone/reputation')
    if side:
        B('B-UNLOCK', 'reward side effect not served by the quest rules: ' + ', '.join(side), 'MEASURED Quest sheet / story data')
    if ix['genre'] == '黃道武器':
        B('B-RELIC-SYSTEM', 'journal genre 黃道武器 (Zodiac weapon chain): progress depends on the relic weapon / book items, which no served capability or item system provides (dependence INFERRED from the genre; steps themselves are MEASURED)', 'INFERRED genre-based')
    if pnames & {'SEQ_N_ACTORN_EMOTEOK', 'SEQ_N_ACTORN_EMOTENO'}:
        B('B-EMOTE-STEP', 'a step requires an emote to an NPC (EMOTEOK listener)', 'MEASURED questParams')
    if pnames & {'EVENTRANGEN', 'POPRANGEN'} or 'location' in kinds:
        B('B-LOCATION', 'area / range step: ToDo targets are found inside a Level type 51 circle or an event/pop range (EVENTRANGE %s, POPRANGE %s); not a served step type' % (params.get('EVENTRANGEN'), params.get('POPRANGEN')), 'MEASURED questParams')
    if rq['grandCompany']:
        B('B-GC', 'grand company requirement %s' % rq['grandCompany'])
    if rq['questLock']:
        B('B-QUESTLOCK', 'quest lock %s' % rq['questLock'])
    if rq['classJobCategory1'] and rq['classJobCategory1'].get('id') not in (0, 1):
        B('B-CLASSCAT1', 'second class category %s' % rq['classJobCategory1'])
    for a in actors.values():
        if not a['placed']:
            B('B-PLACEMENT', 'ENpc %s (%s) is in no data/original-client/npcs/<T>.json placement' % (a['id'], a['name']))
        elif (q, a['id']) in {(66101, 1010464), (66748, 1005879)}:
            # New NPC data closes the missing-row gap only. Keep the original hold until live verification.
            B('B-PLACEMENT', 'ENpc %s listed in %s; visibility and quest interaction not verified'
              % (a['id'], a['placedInTerritories']), 'OPEN')
    if sc is None:
        B('B-NOSCENE', 'no data/story/scenes/%d.json' % q)
    caps = []
    if trade: caps.append('hand-over')
    if cutscene: caps.append('cutscene')
    unserved = [c for c in caps if c not in SERVED]
    cls = ix['classJob']
    rewards = {
        'gil': sh['GilReward'], 'expFactor': sh['ExpFactor'], 'expAmount': exp_amount(sh['ExpFactor'], sh['ClassJobLevel[0]']),
        'expAmountBasis': 'INFERRED floor(ExpFactor*ScaledQuestXP[L]*QuestExpModifier[L]/100), L=ClassJobLevel[0]; columns MEASURED in data/original-client/quests/quest-exp.json, formula shape = ClientQuests.cs:272',
        'items': [{'itemId': sh[f'Reward[{i}]'], 'name': item_name.get(sh[f'Reward[{i}]']), 'count': sh[f'ItemCountReward[{i}]']} for i in range(7) if sh[f'Reward[{i}]']],
        'optionalItems': [{'itemId': sh[f'OptionalItemReward[{i}]'], 'name': item_name.get(sh[f'OptionalItemReward[{i}]']), 'count': sh[f'OptionalItemCountReward[{i}]'],
                           'hq': bool(sh[f'OptionalItemIsHQReward[{i}]'])} for i in range(5) if sh[f'OptionalItemReward[{i}]']],
        'itemRewardType': sh['ItemRewardType'], 'itemRewardTypeNote': 'raw sheet value; meaning (fixed vs choose-one) is OPEN',
        'currency': ({'itemId': sh['CurrencyReward'], 'name': item_name.get(sh['CurrencyReward']), 'count': sh['CurrencyRewardCount']} if sh['CurrencyReward'] else None),
        'tomestone': sh['TomestoneReward'] or None, 'reputation': sh['ReputationReward'] or None,
        'emote': sh['EmoteReward'] or None, 'action': sh['ActionReward'] or None, 'instanceContentUnlock': sh['InstanceContentUnlock'] or None,
        'gcTypeReward': sh['GCTypeReward'] or None, 'systemReward': [x for x in (sh['SystemReward[0]'], sh['SystemReward[1]']) if x],
        'generalActions': [x for x in (sh['GeneralActionReward[0]'], sh['GeneralActionReward[1]']) if x], 'otherReward': sh['OtherReward'] or None,
        'evidence': 'MEASURED local Quest sheet row %d (direct read); item names Item sheet' % q}
    rewards['crossCheckStoryFile'] = {
        'gil': rw['gil'] == sh['GilReward'], 'expFactor': rw['expFactor'] == sh['ExpFactor'],
        'items': [(i['itemId'], i['count']) for i in rw['items']] == [(i['itemId'], i['count']) for i in rewards['items']],
        'optionalItems': [(i['itemId'], i['count']) for i in rw['optionalItems']] == [(i['itemId'], i['count']) for i in rewards['optionalItems']]}
    hub = TERRITORIES[ix['issuer']['territoryId']]
    return {
        'schema': SCHEMA, 'lane': LANE, 'questId': q, 'nativeId': d['nativeId'], 'name': d['name'],
        'nameEvidence': 'MEASURED TC Quest sheet row %d' % q, 'nameMatchesSheet': sh['Name'] == d['name'],
        'level': sh['ClassJobLevel[0]'], 'genre': ix['genre'], 'journalCategory': ix['category'], 'questPlaceName': d['placeName'],
        'hub': {'territoryId': ix['issuer']['territoryId'], 'name': hub, 'issuer': ix['issuer']['name'], 'issuerId': ix['issuer']['id']},
        'requirements': {'previous': prev, 'previousJoin': rq['previousQuestJoinMeaning'], 'questLock': rq['questLock'], 'classCategory': cls['category'],
                         'classCategoryNote': ('name not in ClientQuests.CategoryJobs: the rules do not restrict it (INFERRED)' if cls['category'] != '所有職業' else None),
                         'classJobRequired': rq['classJobRequired'], 'grandCompany': rq['grandCompany'], 'startClassVariant': rq['startClassVariant'],
                         'evidence': 'MEASURED data/story/quests/quests/%d.json (local Quest sheet)' % q},
        'issuer': {'id': d['issuer']['id'], 'name': d['issuer']['name'], 'levelRow': d['issuer']['placement']['levelId'],
                   'territoryId': d['issuer']['placement']['territoryId'], 'position': d['issuer']['placement']['position']},
        'actors': sorted(actors.values(), key=lambda a: a['id']),
        'steps': steps, 'enemies': enemies,
        'eventItems': [{'param': i['instruction'], 'eventItemId': i['eventItemId'], 'name': i['name']} for i in d['itemsUsed']],
        'eventObjects': d['scriptEventObjects'],
        'scenes': sc, 'rewards': rewards, 'unlockParams': d['unlockParams'],
        'journal': [j['text'] for j in d['text']['journal']],
        'capabilities': caps, 'unservedCapabilities': unserved, 'stepKinds': sorted(kinds),
        'blockers': blockers, 'selfServed': not blockers,
        'otherLaneMentions': overlaps.get(str(q), []),
        'presentationHints': sorted({u['instruction'] for u in d['unlockParams'] if not u['instruction'].startswith('UNLOCK')}),
        'status': 'DATA ONLY; nothing played in the client'}

defs = {q: build(q) for q in ids}

# --- chain readiness (transitive over previous quests)
memo = {}
def ready(q, stack=()):
    if q in memo: return memo[q]
    if q in stack: return False
    if q not in defs:
        memo[q] = q in playable
        return memo[q]
    v = defs[q]
    ok = v['selfServed'] or q in playable
    pr = v['requirements']['previous']
    if pr and q not in playable:
        rs = [ready(p['id'], stack + (q,)) for p in pr]
        ok = ok and (any(rs) if v['requirements']['previousJoin'] == 'any' else all(rs))
    memo[q] = ok
    return ok
for q in ids:
    v = defs[q]
    v['chainReady'] = ready(q)
    v['dependsOnOutside'] = [p['id'] for p in v['requirements']['previous'] if p['where'] == 'other']
    v['dependsInLane'] = [p['id'] for p in v['requirements']['previous'] if p['where'] == 'lane']
    v['alreadyPlayable'] = q in playable
    W(OUT / f'{q}.json', json.dumps(v, ensure_ascii=False, indent=1) + '\n')

# --- register.json (default off; data only)
GATES = ['G1 scene->step mapping: quest scenes are mapped by structure/order only (INFERRED); the scene mapper was not run for these quests',
         'G2 kill targets: a "reference" tier binding is a legacy-layout/pack candidate, not placement evidence; the spawn dataset must supply the group before the front offers the kill',
         'G3 hand-over needs OF_QUEST_ALLOW_HANDOVER=1 on host and front; event-item counter seeding for the trade window is OPEN (wp-handover-eobj.md)',
         'G4 ENpc spawn gating follows npcs/<T>.json spawn.questIds (not interpreted here)']
reg_q = []
for q in ids:
    v = defs[q]
    if v['alreadyPlayable'] or not v['selfServed']:
        continue
    reg_q.append({'questId': q, 'name': v['name'], 'level': v['level'], 'hub': v['hub']['name'], 'issuer': v['hub']['issuer'], 'file': f'{q}.json',
                  'stepKinds': v['stepKinds'], 'capabilities': v['capabilities'],
                  'killTiers': sorted({r['tier'].split(' ')[0] for e in v['enemies'] for r in e['bindings']}),
                  'previous': [p['id'] for p in v['requirements']['previous']], 'previousJoin': v['requirements']['previousJoin'],
                  'chainReady': v['chainReady'], 'dependsOnOutside': v['dependsOnOutside'],
                  'rewards': {'gil': v['rewards']['gil'], 'expFactor': v['rewards']['expFactor'], 'expAmount': v['rewards']['expAmount'],
                              'items': len(v['rewards']['items']), 'optionalItems': len(v['rewards']['optionalItems'])},
                  'registerNow': False})
reg = {'schema': 'e27-side-register/1', 'lane': LANE, 'defaultOff': True,
       'note': 'Inert review snapshot. No quests registered. Proposed entries still require independent blocker and live checks.',
       'servedCapabilities': SERVED, 'gates': GATES, 'quests': [],
       'blocked': [{'questId': q, 'name': defs[q]['name'], 'codes': sorted({b['code'] for b in defs[q]['blockers']})}
                   for q in ids if defs[q]['blockers'] and not defs[q]['alreadyPlayable']],
       'alreadyPlayable': [q for q in ids if defs[q]['alreadyPlayable']],
       'enabled': False, 'registered': False, 'register': [], 'proposedRegister': reg_q}
if sorted(q['questId'] for q in reg_q) != [65537, 65560, 65562, 65563, 65568, 65570, 65574, 65585, 65708, 65730, 65911, 66256, 66308, 66325, 66330, 66332, 66338, 66443, 66445, 66505, 66508, 66548, 66676, 67092]:
    raise ValueError("proposal scope changed")
W(OUT / 'register.json', json.dumps(reg, ensure_ascii=False, indent=1) + '\n')

# --- inventory.json
hub_groups = collections.OrderedDict()
for q in sorted(ids, key=lambda x: (defs[x]['hub']['name'], defs[x]['hub']['issuer'], x)):
    h = defs[q]['hub']['name']
    g = hub_groups.setdefault(h, {'territoryIds': sorted({defs[x]['hub']['territoryId'] for x in ids if defs[x]['hub']['name'] == h}), 'quests': []})
    g['quests'].append({'questId': q, 'name': defs[q]['name'], 'level': defs[q]['level'], 'issuer': defs[q]['hub']['issuer'], 'genre': defs[q]['genre'],
                        'stepKinds': defs[q]['stepKinds'], 'selfServed': defs[q]['selfServed'], 'chainReady': defs[q]['chainReady'],
                        'alreadyPlayable': defs[q]['alreadyPlayable'], 'blockerCodes': sorted({b['code'] for b in defs[q]['blockers']})})
out_scope = collections.OrderedDict()
for q in sorted(other, key=lambda x: x['id']):
    k = '%s / %s' % (q['genre'] or '(no genre: guild/class join)', q['section'] or '-')
    out_scope.setdefault(k, []).append({'questId': q['id'], 'name': q['name'], 'level': q['level'], 'territory': q['issuer']['territoryName']})
inv = {'schema': 'e27-side-inventory/1', 'lane': LANE,
       'selection': {'rule': 'data/story/quests-index.json (local Quest sheet): expansion 新生艾奧傑亞, section 支線任務 (so not main scenario, not class/job, not festival/tribe/GC), issuer territory in %s, ClassJobLevel[0] <= %d' % (sorted(TERRITORIES), MAX_LEVEL),
                     'territories': {str(k): v for k, v in TERRITORIES.items()}, 'evidence': 'MEASURED'},
       'counts': {'inScope': len(ids), 'selfServed': sum(1 for q in ids if defs[q]['selfServed']), 'chainReady': sum(1 for q in ids if defs[q]['chainReady']),
                  'alreadyPlayable': sum(1 for q in ids if defs[q]['alreadyPlayable']), 'withBlockers': sum(1 for q in ids if defs[q]['blockers']),
                  'registered': 0, 'outOfLane': len(other), 'proposed': len(reg_q)},
       'blockerCodeCounts': dict(collections.Counter(b['code'] for q in ids for b in defs[q]['blockers']).most_common()),
       'hubs': hub_groups,
       'outOfLane': {'note': 'same territories, level <= 50, not section 支線任務: seasonal events, beast tribe dailies, grand company, guild/class joins, chronicle. Not defined here (other lanes own them); listed for completeness.', 'groups': out_scope},
       'headers': dict(HEADERS)}
W(OUT / 'inventory.json', json.dumps(inv, ensure_ascii=False, indent=1) + '\n')
print('in scope', len(ids), 'selfServed', inv['counts']['selfServed'], 'chainReady', inv['counts']['chainReady'], 'registered', 0, 'proposed', len(reg_q), 'alreadyPlayable', inv['counts']['alreadyPlayable'])
print(inv['blockerCodeCounts'])
