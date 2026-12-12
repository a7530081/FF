"""E28 lane xdef-hw-3: full quest definitions for Heavensward main story slice 3 of 4 (read-only on the repo).
Usage: python -I -B -X utf8 build_xdef_hw3.py <repo root> <npc root: a tree holding data/original-client/npcs (blk-npcs-hw applied)> <out root>
Writes <out>/data/original-client/quests/e28-xdef-hw-3/{<id>.json,register.json}.
Sources (all local): Quest/ScenarioTree/BNpcName/Emote sheets (TC named_tables), data/story/quests/quests/<id>.json, data/story/scenes/<id>.json,
data/story/msq/{scene-map,enemy-bindings,quest-battle-survey}.json, npcs tables, AkuTrack battle_npc observations (work/world-evidence-pack, REF-observation)."""
import gzip, hashlib, json, math, os, re, subprocess, sys
from collections import defaultdict, Counter
from pathlib import Path

ROOT, NPCROOT, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
LANE = 'e28-xdef-hw-3'
DST = os.path.join(OUT, 'data', 'original-client', 'quests', LANE)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'story'))
import _msq_schema as sheets  # noqa: E402
EXD = Path(os.path.dirname(ROOT)) / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'
SLICE_NO, SLICES = 3, 4
SCHEMA = 'e28-xdef-quest/1'
SERVED = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene'}


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def cond_parts(c):
    """sequence and actor define named by a decoded hook condition (negated groups removed)"""
    c = re.sub(r'not \([^()]*\)', '', c or '')
    sq = re.findall(r'== SEQ_(\w+)', c)
    ac = re.findall(r'== ACTOR(\d+)', c)[-1:]   # the positive test is the last one; negated earlier branches may keep nested parentheses
    seq = None if not sq else (255 if sq[-1] == 'FINISH' else int(sq[-1]) if sq[-1].isdigit() else None)
    return seq, ['ACTOR' + a for a in ac]


C5_DUTIES = {}
_c5 = os.path.join(ROOT, 'work', 'e27', 'lanes', 'c5-hw-duties', 'c5-hw-duties.patch')
if os.path.isfile(_c5):
    for _l in open(_c5, encoding='utf-8'):
        _m = re.match(r'diff --git a/(data/original-client/duties/e27-hw/cfc-(\d+)\.json) ', _l)
        if _m:
            C5_DUTIES[int(_m.group(2))] = _m.group(1)


# ---- slice from the sheets (same rule as lane x-hw-3) ------------------------------------------------------------------------------------
layout = load(os.path.join(ROOT, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
assert hashlib.sha256(open(EXD / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256']
physical = {(k, o): n for n, k, o, _ in sheets.named_columns(EXD, 'Quest', None)[1]}
col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
sheets.MISSING_PAGES.clear()
quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(EXD, 'Quest', want=set(col)).items()}
tree = sheets.read(EXD, 'ScenarioTree', want={'Column0', 'Column6'})
bnname = sheets.read(EXD, 'BNpcName', want={'Column0'})
emote = sheets.read(EXD, 'Emote', want={'Column0'})
src = [i for i in tree if i in quest and quest[i]['Expansion'] == 1 and quest[i]['JournalGenre'] in (3, 4, 5)]
src.sort(key=lambda i: (tree[i]['Column6'], i))
N = len(src)
base, extra = divmod(N, SLICES)
sizes = [base + (1 if k < extra else 0) for k in range(SLICES)]
start = sum(sizes[:SLICE_NO - 1])
SLICE = src[start:start + sizes[SLICE_NO - 1]]
POS = {q: start + k + 1 for k, q in enumerate(SLICE)}
assert len(SLICE) == 34 and SLICE[0] == 67182 and SLICE[-1] == 67768, (len(SLICE), SLICE[0], SLICE[-1])

SM = load(os.path.join(ROOT, 'data', 'story', 'msq', 'scene-map.json'))['quests']
EB = load(os.path.join(ROOT, 'data', 'story', 'msq', 'enemy-bindings.json'))['quests']
QBS = {b['questBattleId']: b for b in load(os.path.join(ROOT, 'data', 'story', 'msq', 'quest-battle-survey.json'))['battles']}
_cs = open(os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
SERVED_HEAD = set(re.findall(r'"([^"]+)"', next(l for l in _cs.splitlines() if ' FrontServedCapabilities = ' in l)))
SERVED = SERVED_HEAD   # read at build time from HEAD ClientQuests.cs (the writer may extend it)

# ---- NPC placement tables (main tree first, then the blk-npcs-hw tree) -----------------------------------------------------------------
NPC = {}


def npc_table(t):
    if t in NPC:
        return NPC[t]
    for rt in (ROOT, NPCROOT):
        p = os.path.join(rt, 'data', 'original-client', 'npcs', '%d.json' % t)
        if os.path.isfile(p):
            d = load(p)
            NPC[t] = dict(src='data/original-client/npcs/%d.json' % t, fromTree='main' if rt == ROOT else 'blk-npcs-hw',
                          byInst={n['instanceId']: n for n in d['npcs']}, byBase={}, eobj={e['instanceId']: e for e in d.get('eobjs', [])})
            for n in d['npcs']:
                NPC[t]['byBase'].setdefault(n['enpcBaseId'], []).append(n)
            return NPC[t]
    NPC[t] = None
    return None


def place_npc(eid, terr, level_id, name):
    out = dict(enpcBaseId=eid, name=name, territoryId=terr, levelRow=level_id)
    tb = npc_table(terr)
    if tb is None:
        out.update(npcTable=None, exactInstance=None, note='no NPC table for TerritoryType %s (data/original-client/npcs/%s.json absent in the main tree and in blk-npcs-hw)' % (terr, terr))
        return out
    out['npcTable'] = tb['src']
    out['npcTableFrom'] = tb['fromTree']
    row = tb['byInst'].get(level_id)
    if row and row['enpcBaseId'] == eid:
        out.update(exactInstance=True, instanceId=row['instanceId'], position=row['position'], spawnPolicy=row['spawn']['policy'],
                   spawnQuestIds=row['spawn'].get('questIds'), layer=row.get('layer'))
    else:
        same = tb['byBase'].get(eid, [])
        out.update(exactInstance=False, otherInstancesInTable=[dict(instanceId=n['instanceId'], position=n['position'], spawnPolicy=n['spawn']['policy']) for n in same][:6],
                   note='Level row %s has no (enpcBaseId, instanceId) row in the table' % level_id)
    return out


def eobj_rows(eid, terr):
    tb = npc_table(terr)
    if tb is None:
        return None
    return [dict(instanceId=i, position=e['position'], questUses=e.get('questUses')) for i, e in tb['eobj'].items() if e['eobjBaseId'] == eid][:8]


def place_eobj(eid, terr, level_id):
    tb = npc_table(terr)
    if tb is None:
        return dict(eobjId=eid, territoryId=terr, levelRow=level_id, npcTable=None, exactInstance=None)
    e = tb['eobj'].get(level_id)
    if e and e['eobjBaseId'] == eid:
        return dict(eobjId=eid, territoryId=terr, levelRow=level_id, npcTable=tb['src'], exactInstance=True, position=e['position'], layer=e.get('layer'), questUses=e.get('questUses'))
    return dict(eobjId=eid, territoryId=terr, levelRow=level_id, npcTable=tb['src'], exactInstance=False)


# ---- AkuTrack observations for BNpcName binding of event enemies -------------------------------------------------------------------------
OBS = defaultdict(list)
_ob = os.path.join(ROOT, 'work', 'world-evidence-pack', 'v5-objects', 'aku_track_observations', 'catalogue', 'battle_npc_observations.jsonl.gz')
_terrs = set()
for qid in SLICE:
    for e in EB.get(str(qid), {}).get('enemies', {}).values():
        _terrs.add(e['territory']['id'])
for l in gzip.open(_ob, 'rt', encoding='utf-8'):
    d = json.loads(l)
    if d['zone_id'] in _terrs:
        OBS[(d['zone_id'], int(d['base_id']))].append(d)


def bind_enemy(t, base, pos):
    """AkuTrack observations give a CANDIDATE only: for 67696 the script names (GetBattleNpcNameId) differ from the nearest observation, so an
    observation at the Level row does not prove the quest enemy's name."""
    obs = OBS.get((t, base), [])
    ds = sorted((math.dist(pos, [o['x'], o['y'], o['z']]), o['nid']) for o in obs)
    nids = sorted({o['nid'] for o in obs})
    r = dict(territoryId=t, bnpcBaseId=base, observations=len(obs), observedNameIds=nids, nearest=[dict(distance=round(d, 3), nameId=n) for d, n in ds[:2]], bnpcNameId=None)
    if ds and ds[0][0] <= 5.0 and not any(n != ds[0][1] and d <= ds[0][0] + 1 for d, n in ds):
        n = ds[0][1]
        r.update(status='candidate', matchRule='position: nearest same-base AkuTrack observation <= 5 m from the Level row, no other NameId within +1 m', candidateNameId=n, candidateName=bnname[n]['Column0'] or None)
    elif ds and len(nids) == 1:
        r.update(status='candidate', matchRule='territory-base: every observation of the base in the territory has one NameId, none within 5 m of the Level row', candidateNameId=nids[0], candidateName=bnname[nids[0]]['Column0'] or None)
    else:
        r.update(status='unbound')
    if r['status'] == 'candidate':
        r['missing'] = 'BNpcName is a candidate from international-client observations (REF, TW_7_3_verified=false), not a script or sheet binding; nameplate check OPEN'
    else:
        r['missing'] = ('no observation of BNpcBase %d in TerritoryType %d (AkuTrack battle_npc_observations); BNpcBase has no NameId column locally and the script has no GetBattleNpcNameId' % (base, t)) if not obs else 'observations of base %d in %d disagree or lie too far (NameIds %s)' % (base, t, nids)
    r['nameplateCheck'] = 'OPEN'
    r['source'] = 'work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz; name text from the TC BNpcName sheet'
    return r


# ---- scene analysis ----------------------------------------------------------------------------------------------------------------------
def scene_info(s, sc):
    keys, kinds, cuts, texts, nums, prompts, trade, tkeys = [], set(), [], 0, [], [], [], []
    for x in s['steps']:
        k = x['kind']
        if k == 'talk':
            if x.get('speakerKey') and x['speakerKey'] not in keys:
                keys.append(x['speakerKey'])
            texts += 1
            tkeys.append(x.get('textKey', ''))
            m = re.search(r'_(\d{3})$', x.get('textKey', ''))
            if m:
                nums.append(int(m.group(1)))
        if k in ('cutscene', 'quest_offer', 'quest_accepted', 'quest_reward', 'quest_completed', 'yes_no', 'yes_no_battle', 'menu', 'trade', 'system_talk', 'log_message',
                 'screen_image', 'staff_roll'):
            kinds.add(k)
        if k == 'cutscene':
            cuts += x.get('cutsceneIds', [])
        if k in ('yes_no', 'menu', 'system_talk') and x.get('text'):
            prompts.append(dict(kind=k, text=x['text'], options=x.get('texts', [])[1:] if k != 'system_talk' else None))
        if k == 'trade':
            trade.append(x['method'])
    names = []
    for kk in keys:
        sp = sc['speakers'].get(kk)
        names.append(dict(key=kk, name=(sp or {}).get('name'), candidates=(sp or {}).get('candidates'), basis=(sp or {}).get('basis')))
    has_cam = any(x['kind'] in ('camera', 'position') for x in s['steps'])
    content = bool(texts or kinds or has_cam)
    return dict(scene=s['scene'], speakers=names, kinds=sorted(kinds), cutsceneIds=cuts, textLines=texts, textKeyNumbers=[min(nums), max(nums)] if nums else None,
                prompts=prompts, tradeCalls=trade, hasCameraEvent=has_cam, content=content, textKeys=tkeys)


def build(qid):
    p = load(os.path.join(ROOT, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    sc = load(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % qid))
    qs = quest[qid]
    assert p['name'] == qs['Name'] and p['requirements']['classJobLevel'] == qs['ClassJobLevel.0']
    sm = SM[str(qid)]
    eb = EB.get(str(qid), {}).get('enemies', {})
    open_data = []
    defines = sc['defines']
    sinfo = {s['scene']: scene_info(s, sc) for s in sc['scenes']}
    hooks = sc.get('hooks', {})
    script_bnpc_names = {}
    for hs in hooks.get('GetBattleNpcNameId', {}).get('steps', []):
        if hs.get('kind') == 'return' and hs.get('args') and isinstance(hs['args'][0], dict) and hs['args'][0].get('define', '').startswith('BNPCNAME'):
            m = (re.findall(r'GetLayoutId\(\) == (ENEMY\d+)', hs.get('condition', '')) or [None])[-1]
            sq = cond_parts(hs.get('condition'))[0]
            if m and m in defines:
                script_bnpc_names[defines[m]['value']] = dict(define=hs['args'][0]['define'], nameId=defines[hs['args'][0]['define']]['value'], seq=sq)
    say_events = []
    for hs in hooks.get('IsAcceptSayEvent', {}).get('steps', []):
        if hs.get('method') == 'CompareString' and hs.get('text'):
            sq, acs = cond_parts(hs.get('condition'))
            say_events.append(dict(phrase=hs['text'], seq=sq, actors=[dict(define=a, enpcBaseId=defines.get(a, {}).get('value'), name=defines.get(a, {}).get('name')) for a in acs], match='CompareString include',
                                   source='hooks.IsAcceptSayEvent'))
    trade_events = []
    for hs in hooks.get('getNpcTradeItemInfo', {}).get('steps', []):
        if hs.get('kind') == 'return' and hs.get('args') and isinstance(hs['args'][0], dict) and 'expr' in hs['args'][0]:
            sq, acs = cond_parts(hs.get('condition'))
            its = []
            for m in re.finditer(r'\{1=(\w+), 2=(\d+)', hs['args'][0]['expr']):
                v = defines.get(m.group(1), {}).get('value') if not m.group(1).isdigit() else int(m.group(1))
                its.append(dict(define=m.group(1), eventItemId=v, count=int(m.group(2))))
            trade_events.append(dict(seq=sq, actors=[dict(define=a, enpcBaseId=defines.get(a, {}).get('value')) for a in acs], items=its, source='hooks.getNpcTradeItemInfo'))
    warp_scenes = sorted(n for n, sc_ in ((x['scene'], x) for x in sc['scenes']) if any(re.search(r'WARP', json.dumps(st.get('args', []))) or (st.get('define') or '').endswith('WARP') for st in sc_['steps']))
    accept_scenes = list(sm['accept']['scenes'])
    turn_scene = sm['turnIn']['scene']
    todos = p['objectives']['todos']
    by_seq = defaultdict(list)
    for t in todos:
        by_seq[t['completesSeq']].append(t)
    ev_actions = {k: v.get('value') for k, v in defines.items() if k.startswith('EVENT_ACTION_')}
    steps = []
    caps = set()
    ic_list = p['content']['instanceContent']
    qb_list = p['content']['questBattles']
    iss = p['issuer']
    ipl = iss.get('placement') or {}
    issuer = place_npc(iss['id'], ipl.get('territoryId'), ipl.get('levelId'), iss['name']) if ipl else dict(enpcBaseId=iss['id'], name=iss['name'])
    steps.append(dict(seq=0, type='accept', todos=[], targetEnpc=[issuer], targetEobj=[], areaRows=[], kills=[], standingBy=[], special=[], scenes=[]))
    for seq in sorted(by_seq, key=lambda s: (s == 255, s)):
        ts = by_seq[seq]
        tgt_enpc, tgt_eobj, kills, specials, stand = [], [], [], [], []
        for t in ts:
            for x in t['targets']:
                lv = next((d for d in t['levelDetails'] if d and (d.get('object') == x['id'])), None)
                if x['kind'] == 'ENpcResident' and x['role'] in ('target', 'area-target'):
                    if lv:
                        pl = place_npc(x['id'], lv['territoryId'], lv['levelId'], x['name'])
                    else:
                        # area-target: the ToDo Level row is the type 51 area; the NPC itself stands where the table has a row of this base gated to this quest
                        ar = next((d for d in t['levelDetails'] if d and d['levelType'] == 51), None)
                        tb = npc_table(ar['territoryId']) if ar else None
                        rows = [n for n in (tb['byBase'].get(x['id'], []) if tb else []) if qid in (n['spawn'].get('questIds') or []) or any(h.get('kind') == 'Quest' and h.get('handlerId') == qid for h in n.get('handlers', []))]
                        pl = dict(enpcBaseId=x['id'], name=x['name'], territoryId=ar['territoryId'] if ar else None, levelRow=ar['levelId'] if ar else None, levelRowKind='area',
                                  npcTable=tb['src'] if tb else None, npcTableFrom=tb['fromTree'] if tb else None,
                                  tableRows=[dict(instanceId=n['instanceId'], position=n['position'], spawnPolicy=n['spawn']['policy']) for n in rows],
                                  exactInstance=(len(rows) == 1) if tb else None,
                                  note='area-target: placement = the table row(s) of this base in the area territory that are quest-gated or have a Quest handler for this quest; the Level row is the area marker')
                        if not tb:
                            pl['note'] += '; NO NPC table for this territory'
                    pl['role'] = x['role']
                    pl['todoIndex'] = t['index']
                    if lv:
                        pl['radius'] = lv['radius']
                        pl['levelType'] = lv['levelType']
                    elif pl.get('levelRow'):
                        pl['radius'] = ar['radius']
                        pl['levelType'] = 51
                    tgt_enpc.append(pl)
                elif x['kind'] == 'EObj':
                    lvs = [d for d in t['levelDetails'] if d and d.get('object') == x['id']] or [d for d in t['levelDetails'] if d]
                    for d in (lvs if x['role'] == 'target' else lvs[:1]):
                        e = place_eobj(x['id'], d['territoryId'], d['levelId']) if x['role'] == 'target' else dict(eobjId=x['id'], territoryId=d['territoryId'], levelRow=d['levelId'], exactInstance=None, note='area marker (Level type 51): the Level row is the marker; tableRows = rows of this EObj base in the territory table', tableRows=eobj_rows(x['id'], d['territoryId']))
                        e.update(name=x['name'], role=x['role'], todoIndex=t['index'], levelType=d['levelType'], radius=d['radius'], levelPosition=d['position'])
                        if e not in tgt_eobj:
                            tgt_eobj.append(e)
                elif x['kind'] == 'special':
                    specials.append(dict(id=x['id'], role=x['role'], todoIndex=t['index'], name=x['name']))
            for sb in t['standingBy']:
                stand.append(dict(todoIndex=t['index'], value=sb))
        areas, seen = [], set()
        for t in ts:
            for d in t['levelDetails']:
                if d and d['levelType'] == 51 and (d['levelId'], t['index']) not in seen:
                    seen.add((d['levelId'], t['index']))
                    areas.append(dict(todoIndex=t['index'], levelRow=d['levelId'], territoryId=d['territoryId'], position=d['position'], radius=d['radius'], levelType=51))
        enemies = [x for t in ts for x in t['targets'] if x['kind'] == 'BNpcBase']
        text = ' / '.join(t['text'] for t in ts)
        sp_ids = {s['id'] for s in specials}
        extra = {}
        if enemies:
            typ = 'kill'
            caps.add('event-enemies')
            for x in enemies:
                e = next((v for v in eb.values() if v['layoutInstanceId'] == x['layoutInstanceId']), None)
                if not e:
                    kills.append(dict(layoutInstanceId=x['layoutInstanceId'], bnpcBaseId=x['id'], binding=dict(status='unbound', missing='no enemy-bindings row')))
                    continue
                b = bind_enemy(e['territory']['id'], e['bNpcBaseId'], e['position'])
                hook_names = script_bnpc_names.get(e['layoutInstanceId'])
                if hook_names:
                    nid = hook_names['nameId']
                    b2 = dict(status='bound-script', bnpcNameId=nid, name=bnname[nid]['Column0'] or None, nameplateCheck='OPEN',
                              rule='script hook GetBattleNpcNameId returns define %s = BNpcName %d for layout instance %s at sequence %s' % (hook_names['define'], nid, e['layoutInstanceId'], hook_names['seq']),
                              source='data/story/scenes/%d.json hooks.GetBattleNpcNameId + defines' % qid, observationCandidate=dict(candidateNameId=b.get('candidateNameId'), candidateName=b.get('candidateName'), matchRule=b.get('matchRule'), nearest=b['nearest']),
                              territoryId=b['territoryId'], bnpcBaseId=b['bnpcBaseId'])
                    if b.get('candidateNameId') not in (None, nid):
                        b2['conflict'] = 'AkuTrack observation candidate %s (%s) differs from the script name; the script wins' % (b.get('candidateNameId'), b.get('candidateName'))
                    b = b2
                kills.append(dict(slot=e['instruction'], levelRow=e['layoutInstanceId'], territoryId=e['territory']['id'], position=e['position'], radius=e['radius'],
                                  todoIndex=e['todo']['index'], bnpcBaseId=e['bNpcBaseId'], placementEvidence='local-sheet Level row (Type 9, Object = BNpcBase)', binding=b,
                                  textCandidates=[dict(name=c.get('name'), rule=c.get('rule'), nameIds=c.get('bnpcNameIds')) for c in e.get('candidates', [])] or None))
            extra['killQty'] = sum(t['qty'] for t in ts if any(x['kind'] == 'BNpcBase' for x in t['targets']))
            extra['killQtySource'] = 'sheet ToDoQty of the ToDo that holds the enemy slots (its text names the start NPC)'
            if any(t['role'] == 'area-target' for t in tgt_enpc):
                extra['startTrigger'] = 'area-target ENpc inside the Level type 51 area starts the encounter'
        elif 5010000 in sp_ids:
            typ = 'instance-entry' if ic_list else 'quest-battle'
            caps.add('instance-duty' if ic_list else 'quest-battle')
        elif 5020000 in sp_ids and (ic_list or qb_list) and not tgt_enpc:
            typ = 'instance-result' if ic_list else 'quest-battle-result'
        elif 5020000 in sp_ids and not tgt_enpc:
            typ = 'enter-area'
            caps.add('eobj-interact')
        elif 5000000 in sp_ids:
            typ = 'kill'
        elif any('情感動作' in t['text'] for t in ts):
            typ = 'use-emote'
            caps.add('emote')
        elif tgt_eobj and not [t for t in tgt_enpc if t['role'] == 'target']:
            roles = {e['role'] for e in tgt_eobj}
            if 'target' in roles:
                typ = 'investigate' if '調查' in text else ('wait-at-location' if '等待' in text else 'interact-eobj')
            else:
                typ = 'wait-at-location' if '等待' in text else 'enter-area'
            caps.add('eobj-interact')
        elif tgt_enpc:
            typ = 'report' if seq == 255 else 'talk'
            if areas:
                caps.add('eobj-interact')
        elif areas:
            typ = 'enter-area'
            caps.add('eobj-interact')
        else:
            typ = 'unknown'
        if typ in ('talk', 'report') and tgt_eobj:
            extra['alsoEobj'] = True
            caps.add('eobj-interact')
        step = dict(seq=seq, type=typ, todos=[dict(index=t['index'], text=t['text'], qty=t['qty'], countableNum=t['countableNum']) for t in ts],
                    targetEnpc=tgt_enpc, targetEobj=tgt_eobj, areaRows=areas, kills=kills, standingBy=stand, special=specials, scenes=[], **extra)
        if typ == 'use-emote':
            ids = [k for k, v in emote.items() if v['Column0'] == '行禮'] if '行禮' in text else []
            step['emote'] = dict(todoText=text, scriptEmoteId=None, sheetCandidates=[dict(emoteRow=i, name=emote[i]['Column0']) for i in ids],
                                 basis='INFERRED: the decoded script carries no emote id (its defines hold only ACTION_TIMELINE_EMOTE_* animations); the Emote sheet row whose Name equals the quoted emote name of the ToDo is a candidate')
            open_data.append('emote id: not in the decoded script; Emote sheet candidate row(s) %s from the ToDo name only' % ids)
        if ev_actions and typ in ('investigate', 'interact-eobj', 'wait-at-location'):
            step['eventActions'] = ev_actions
        steps.append(step)
    for st in steps:
        for ev in say_events:
            if ev['seq'] == st['seq']:
                st.setdefault('sayEvents', []).append(ev)
                caps.add('say-phrase')
        for ev in trade_events:
            if ev['seq'] == st['seq']:
                st.setdefault('tradeItems', []).append(ev)
                if st['type'] in ('talk', 'report'):
                    st['type'] = 'deliver-item'
    if warp_scenes:
        caps.add('scene-zone-move')
    # duties and quest battles
    ent = [s for s in steps if s['type'] == 'instance-entry']
    duties = []
    for ic in ic_list:
        d = dict(ic)
        pth = os.path.join(ROOT, 'data', 'original-client', 'duties', 'cfc-%d.json' % ic['cfcId'])
        d['dutyDataFile'] = 'data/original-client/duties/cfc-%d.json' % ic['cfcId'] if os.path.isfile(pth) else C5_DUTIES.get(ic['cfcId'])
        d['dutyDataFrom'] = 'main tree' if os.path.isfile(pth) else ('lane c5-hw-duties patch (not merged)' if ic['cfcId'] in C5_DUTIES else None)
        match = [s for s in ent if any(a['territoryId'] == ic['territoryId'] for a in s['areaRows'])]
        if match:
            d['stepBinding'] = 'MEASURED: the entry ToDo Level row (type 51) lies in TerritoryType %d' % ic['territoryId']
        elif len(ic_list) == len(ent):
            match = [ent[ic_list.index(ic)]]
            d['stepBinding'] = 'INFERRED: order of INSTANCEDUNGEON# params = order of instance-entry steps'
        d['entrySeq'] = match[0]['seq'] if match else None
        if match:
            match[0]['duty'] = dict(instanceContentId=ic['instanceContentId'], cfcId=ic['cfcId'], name=ic['name'], territoryId=ic['territoryId'])
        duties.append(d)
    qbs = []
    for qb in qb_list:
        sv = QBS.get(qb['questBattleId'], {})
        qbs.append(dict(qb, objectiveTexts=sv.get('objectiveTexts'), cutscenes=sv.get('cutscenes'), territoryTypeId=sv.get('territoryTypeId'), territoryName=sv.get('territoryName'),
                        otherParamCount=len(sv.get('otherParams', [])), localData=dict(questBattleIndex=os.path.isfile(os.path.join(ROOT, 'data', 'original-client', 'quest-battles', '%d.json' % qb['questBattleId'])), surveyRow=bool(sv)),
                        missing=sv.get('missing')))
        for s in steps:
            if s['type'] in ('quest-battle', 'quest-battle-result'):
                s['questBattle'] = dict(questBattleId=qb['questBattleId'])
    items = dict(eventItemsUsed=[dict(instruction=i['instruction'], eventItemId=i['eventItemId'], name=i['name']) for i in p['itemsUsed']],
                 reward=dict(gil=p['rewards']['gil'], expFactor=p['rewards']['expFactor'], items=p['rewards']['items'], optionalItems=p['rewards']['optionalItems'],
                             otherReward=p['rewards']['otherReward'], emote=p['rewards']['emote'], action=p['rewards']['action'], unlocks=p['rewards']['unlocks'],
                             systemReward=p['rewards']['systemReward'], instanceContentUnlock=p['rewards']['instanceContentUnlock']))
    if ic_list:
        caps.add('instance-duty')
    if qb_list:
        caps.add('quest-battle')
    if any(i['tradeCalls'] for i in sinfo.values()):
        caps.add('hand-over')
    if p['cutscenes']:
        caps.add('cutscene')
    # ---- scene dispatch ----
    assigned = {}
    for s in accept_scenes:
        assigned[s] = dict(role='accept', seq=0, basis='structure: QuestOffer/QuestAccepted calls (scene-map accept)', confidence='structure')
    assigned[turn_scene] = dict(role='turn-in', seq=255, basis='structure: QuestReward call (scene-map turnIn)', confidence='structure')
    for n, i in sinfo.items():
        if 'quest_completed' in i['kinds'] and n not in assigned:
            assigned[n] = dict(role='turn-in-followup', seq=255, basis='structure: the QuestCompleted call is in scene %d, not in the QuestReward scene %d; plays after it' % (n, turn_scene), confidence='structure')
    step_by_todo = {t['index']: st for st in steps for t in st['todos']}
    for ms in sm['steps']:
        st = step_by_todo.get(ms['todoIndex'])
        if st is None or not ms['scenes']:
            continue
        conf = {'structure': 'structure', 'speaker-join': 'speaker-join', 'inferred-order': 'scene-map-inferred-order'}.get(ms['basis'], 'scene-map-' + str(ms['basis']))
        for n in ms['scenes']:
            if n not in assigned:
                assigned[n] = dict(role='step', seq=st['seq'], actor=dict(id=ms['id'], name=ms['name'], kind=ms['kind']), basis='scene-map: %s' % ms['basis'], confidence=conf, todoIndex=ms['todoIndex'])
    unjoined = defaultdict(list)
    for n, i in sinfo.items():
        if n in assigned or not i['content']:
            continue
        for sp in i['speakers']:
            if not sp['name']:
                unjoined[sp['key']].append(n)
    bare = [ms for ms in sm['steps'] if ms['kind'] == 'ENpcResident' and not ms['scenes']]
    if len(unjoined) == 1 and len(bare) == 1:
        key, ns = next(iter(unjoined.items()))
        ms = bare[0]
        st = step_by_todo[ms['todoIndex']]
        for n in ns:
            if all((not sp['name']) and sp['key'] == key for sp in sinfo[n]['speakers']):
                assigned[n] = dict(role='step', seq=st['seq'], actor=dict(id=ms['id'], name=ms['name'], kind=ms['kind']),
                                   basis='INFERRED by elimination: speaker key %s has no name join and %s is the only ENpc target without a scene' % (key, ms['name']),
                                   confidence='inferred-elimination', todoIndex=ms['todoIndex'])
    qbsteps = [s for s in steps if s['type'] == 'quest-battle']
    for n, i in sinfo.items():
        if n in assigned:
            continue
        if 'yes_no_battle' in i['kinds'] and len(qbsteps) == 1:
            assigned[n] = dict(role='step', seq=qbsteps[0]['seq'], actor=dict(kind='quest-battle-prompt'),
                               basis='structure: YesNoQuestBattle(QUESTBATTLE#) call in this scene; the quest has one quest-battle step', confidence='structure')
        elif 'yes_no_battle' in i['kinds']:
            assigned[n] = dict(role='qb-prompt', seq=-1, actor=dict(kind='quest-battle-prompt'),
                               basis='structure: YesNoQuestBattle(QUESTBATTLE#) call in this scene; entry prompt of the quest battle (the step that holds the clicked NPC is not fixed by the script)', confidence='structure')
        elif 'yes_no' in i['kinds'] and 'screen_image' in i['kinds'] and len(ent) == 1:
            assigned[n] = dict(role='step', seq=ent[0]['seq'], actor=dict(kind='duty-prompt'),
                               basis='INFERRED: YesNo + ScreenImage(UNLOCK_*) scene and the quest has exactly one instance-entry step', confidence='inferred-structure')
    nums_sorted = sorted(sinfo)
    # R-listener / R-text-order (INFERRED): listeners of each sequence (sheet), dialogue text numbers grow with the story
    lis = defaultdict(set)
    for sq in p['objectives']['sequences']:
        for l in sq['listeners']:
            if l.get('name'):
                lis[l['name']].add(sq['seq'])
    all_seqs = sorted({st['seq'] for st in steps}, key=lambda x: (x == 255, x))
    sk = lambda x: 1000 if x == 255 else x
    holders = defaultdict(list)
    for n, i in sinfo.items():
        for k in set(i['textKeys']):
            holders[k].append(n)
    repeat = {n for n, i in sinfo.items() if i['textKeys'] and all(min(holders[k]) < n for k in set(i['textKeys']))}
    cand_info = {}
    changed = True
    while changed:
        changed = False   # hints only: the text-number premise is contradicted by structure/speaker-join assignments (see textOrderViolations), so nothing is assigned from it
        bounds = [(sinfo[m]['textKeyNumbers'], assigned[m]['seq']) for m in assigned if m not in repeat and sinfo[m]['textKeyNumbers'] and assigned[m]['role'] != 'turn-in-followup']
        for n in nums_sorted:
            i = sinfo[n]
            if n in assigned or not i['content'] or not i['textKeyNumbers'] or n in repeat:
                continue
            a, b = i['textKeyNumbers']
            lo = max([sk(sq) for (r, sq) in bounds if r[1] < a] or [0])
            hi = min([sk(sq) for (r, sq) in bounds if r[0] > b] or [1000])
            cands = {sq for sq in all_seqs if lo <= sk(sq) <= hi}
            names = set()
            for sp in i['speakers']:
                names |= {sp['name']} if sp['name'] else set(sp.get('candidates') or [])
            via = 'text-order'
            if names and any(nm in lis for nm in names):
                ls = set()
                for nm in names:
                    ls |= lis.get(nm, set())
                if cands & ls:
                    cands = cands & ls
                    via = 'listener+text-order'
            cand_info[n] = dict(seqs=sorted(cands, key=sk), via=via)
    nums_sorted = sorted(sinfo)
    unassigned = []
    for n in nums_sorted:
        if n in assigned:
            continue
        i = sinfo[n]
        if not i['content']:
            unassigned.append(dict(scene=n, reason='empty', datum='no dialogue, cutscene, prompt, trade, log or camera event in the script: nothing to play'))
            continue
        cand = [dict(scene=m, seq=assigned[m]['seq']) for m in nums_sorted if m in assigned and assigned[m]['role'] == 'step' and abs(m - n) <= 2][:4]
        kinds = i['kinds']
        if i['speakers'] and any(sp['name'] for sp in i['speakers']):
            miss = 'speaker(s) %s are joined to NPC name(s) that are no interaction target of any step; the server dispatch of scene %d (which actor at which sequence) is not in the script' % ([sp['name'] for sp in i['speakers']], n)
        elif i['speakers']:
            miss = 'speaker key(s) %s have no name join and several candidates; the server dispatch of scene %d is not in the script' % ([sp['key'] for sp in i['speakers']], n)
        elif 'cutscene' in kinds:
            miss = 'cutscene scene %d (cutscene ids %s): after which step/sequence the server plays it is not in the script and its neighbours do not agree' % (n, i['cutsceneIds'])
        elif 'log_message' in kinds:
            miss = 'log-message scene %d: its trigger (an event-object or enemy event) is not bound to a scene number in the script' % n
        else:
            miss = 'scene %d (%s): trigger not in the script' % (n, ','.join(kinds) or 'camera/position event')
        if n in repeat:
            miss = 'repeat/idle talk: every text key of scene %d is already held by a lower scene (%s); in which sequence it plays is server dispatch' % (n, sorted({m for k in set(i['textKeys']) for m in holders[k] if m < n}))
        unassigned.append(dict(scene=n, reason='dispatch-unknown', datum=miss, candidateSeqs=(cand_info.get(n) or {}).get('seqs'), candidateBasis=(cand_info.get(n) or {}).get('via'), nearAssigned=cand))
    for st in steps:
        st['scenes'] = [dict(scene=n, **{k: v for k, v in a.items() if k != 'seq'}) for n, a in sorted(assigned.items()) if a['seq'] == st['seq'] and a['role'] in ('step', 'accept')]
    turn = [dict(scene=n, **{k: v for k, v in a.items() if k != 'seq'}) for n, a in sorted(assigned.items()) if a['role'] in ('turn-in', 'turn-in-followup')]
    # candidate interaction table: who can be clicked in each sequence (sheet listeners) and which scenes have that NPC as speaker (candidate only, never a play plan)
    seq_listeners = {sq['seq']: sq['listeners'] for sq in p['objectives']['sequences']}
    reserved = set(accept_scenes) | {turn_scene}
    for st in steps:
        if st['seq'] == 0:
            continue
        rows = []
        for l in seq_listeners.get(st['seq'], []):
            if l['kind'] != 'ENpcResident' or not l.get('name') or l['role'] == 'enemy':
                continue
            cs = []
            for n, i in sorted(sinfo.items()):
                if not i['content'] or n in reserved:
                    continue
                joined = [sp for sp in i['speakers'] if sp['name'] == l['name']]
                loose = [sp for sp in i['speakers'] if not sp['name'] and l['name'] in (sp.get('candidates') or [])]
                if joined or loose:
                    cs.append(dict(scene=n, textKeyNumbers=i['textKeyNumbers'], match='name-join' if joined else 'unjoined-key-candidate', speakerKeys=[sp['key'] for sp in i['speakers']],
                                   assignedHere=any(x['scene'] == n for x in st['scenes'])))
            rows.append(dict(actorId=l['id'], name=l['name'], role=l['role'], todoIndex=l['todoIndex'], candidateScenes=cs))
        st['interactions'] = rows
    open_steps = []
    for st in steps:
        if st['seq'] == 0 or st['seq'] == 255:
            continue
        needs = st['type'] in ('talk', 'interact-eobj', 'investigate', 'wait-at-location', 'instance-entry', 'quest-battle', 'use-emote')
        if needs and not st['scenes']:
            open_steps.append(st['seq'])
    infer = sorted(n for n, a in assigned.items() if a['confidence'].startswith('inferred') or a['confidence'] == 'scene-map-inferred-order')
    content_unassigned = [u['scene'] for u in unassigned if u['reason'] != 'empty']
    # text numbers must not fall as the sequence advances (non-repeat scenes, every basis)
    seqscenes = [(sinfo[n]['textKeyNumbers'], sk(a['seq']), a['seq'], n, a['confidence']) for n, a in assigned.items() if a['seq'] >= 0 and n not in repeat and sinfo[n]['textKeyNumbers'] and a['role'] != 'turn-in-followup']
    violations = []
    for x in seqscenes:
        for y in seqscenes:
            if x[1] < y[1] and x[0][0] > y[0][1]:
                violations.append(dict(laterTextInEarlierSeq=dict(scene=x[3], seq=x[2], basis=x[4], text=x[0]), earlierTextInLaterSeq=dict(scene=y[3], seq=y[2], basis=y[4], text=y[0])))
    firm = ('structure', 'speaker-join')
    firm_viol = [v for v in violations if v['laterTextInEarlierSeq']['basis'] in firm and v['earlierTextInLaterSeq']['basis'] in firm]
    violations = violations[:6]
    dstat = 'open' if open_steps else ('inferred' if infer or content_unassigned else 'determined')
    for s in open_steps:
        st = next(x for x in steps if x['seq'] == s)
        open_data.append('scene dispatch: step seq %d (%s) has no scene assigned by structure, speaker-join or a stated rule' % (s, st['type']))
    minor = []
    for u in unassigned:
        if u['reason'] == 'empty':
            continue
        txt = 'scene %d unassigned: %s' % (u['scene'], u['datum'])
        if u['datum'].startswith('repeat/idle talk') or u['datum'].startswith('log-message scene'):
            minor.append(txt)
        else:
            open_data.append(txt)
    # sibling rule: a slot whose base has a position-bound sibling in the same territory and a single observed NameId takes that NameId
    allk = [k for st in steps for k in st['kills']]
    for k in allk:
        b = k.get('binding') or {}
        if b.get('status') in ('candidate', 'unbound') and b.get('observations'):
            sib = [x for x in allk if x is not k and x['bnpcBaseId'] == k['bnpcBaseId'] and x['territoryId'] == k['territoryId'] and x['binding'].get('status') == 'bound-data-level']
            if sib and len(b['observedNameIds']) == 1 and sib[0]['binding']['bnpcNameId'] == b['observedNameIds'][0]:
                b.update(status='bound-data-level', bnpcNameId=sib[0]['binding']['bnpcNameId'], name=sib[0]['binding']['name'],
                         rule='sibling: same BNpcBase in the same territory, one observed NameId, and slot %s is position-bound to it' % sib[0]['slot'])
                b.pop('missing', None)
                b.pop('candidateNameId', None)
                b.pop('candidateName', None)
    tt = lambda st: st['targetEnpc'] + st['targetEobj']
    terr_no_table = sorted({t['territoryId'] for st in steps for t in tt(st) if t.get('territoryId') and 'npcTable' in t and t['npcTable'] is None})
    for t in terr_no_table:
        open_data.append('NPC/EObj placement table for TerritoryType %d is absent (placement by quest Level row only; no table cross-check)' % t)
    for st in steps:
        for t in st['targetEnpc']:
            if t.get('exactInstance') is False:
                open_data.append('ENpc %s (seq %d): Level row %s has no matching row in the TerritoryType %s table' % (t['name'], st['seq'], t['levelRow'], t['territoryId']))
        for k in st['kills']:
            b = k.get('binding') or {}
            if b.get('status') != 'bound-data-level':
                open_data.append('kill slot %s (BNpcBase %s, Level row %s): BNpcName not bound - %s' % (k.get('slot'), k.get('bnpcBaseId'), k.get('levelRow'), b.get('missing') or b.get('status')))
    for qb in qbs:
        open_data.append('quest battle %d: %s' % (qb['questBattleId'], '; '.join(qb.get('missing') or ['no local QuestBattle data'])))
    for d in duties:
        if not d['dutyDataFile']:
            open_data.append('duty cfc %d %s: no cfc-%d.json in data/original-client/duties, in the c5-hw-duties patch or in any lane patch (grep of work/e27/lanes/*/*.patch); referenced by id only' % (d['cfcId'], d['name'], d['cfcId']))
    if 'hand-over' in caps:
        open_data.append('hand-over: %d event item(s) %s; HEAD ClientQuests.cs advances a deliver-item step on the first trade (multi-item hand-over is not served)' % (len(items['eventItemsUsed']), [i['eventItemId'] for i in items['eventItemsUsed']]) if len(items['eventItemsUsed']) > 1 else 'hand-over: trade scene present; item hand-over rule per HEAD ClientQuests.cs')
    if dstat != 'determined':
        open_data.append('scene dispatch not determined: which scene plays per (actor, sequence) is server dispatch; %d scene(s) are inferred, %d content scene(s) unassigned, %d step(s) without a scene (live measurement needed)' % (len(infer), len(content_unassigned), len(open_steps)))
    if warp_scenes:
        open_data.append('scene-zone-move: scene(s) %s hold an event-area warp (WARP define); the warp target territory/position is not in the script' % warp_scenes)
    if say_events:
        open_data.append('say-phrase: the player must say %s in chat (IsAcceptSayEvent); the front serves no say-phrase capability' % sorted({e['phrase'] for e in say_events}))
    caps_l = sorted(caps)
    rcv = p['target']
    out = dict(
        schema=SCHEMA, questId=qid, name=p['name'], nativeId=p['nativeId'], position=POS[qid], of=len(src), level=p['requirements']['classJobLevel'],
        journal=dict(genreId=p['journal']['genreId'], genre=p['journal']['genre'], category=p['journal']['category']), orderKey=p['scenarioTree']['orderKey'],
        requirements=dict(previous=[x['id'] for x in p['requirements']['previousQuests']], previousJoin=p['requirements']['previousQuestJoinMeaning'],
                          classJobCategory=p['requirements']['classJobCategory'], grandCompany=p['requirements']['grandCompany'], acceptChecks=p['requirements']['acceptChecks'],
                          startClassVariant=p['requirements']['startClassVariant']),
        issuer=issuer,
        receiver=place_npc(rcv['id'], rcv['placement']['territoryId'], rcv['placement']['levelId'], rcv['name']) if rcv.get('placement') else dict(enpcBaseId=rcv['id'], name=rcv['name']),
        steps=steps, turnIn=dict(rewardScene=turn_scene, scenes=turn),
        questBattleEntryScenes=[dict(scene=n, basis=a['basis']) for n, a in sorted(assigned.items()) if a['role'] == 'qb-prompt'],
        scenes={str(n): sinfo[n] for n in nums_sorted}, unassignedScenes=unassigned,
        sceneDispatch=dict(status=dstat, mapComplete=sm['complete'], mapBasis=sm['basis'], textOrderViolations=violations, textOrderViolationsBetweenFirmScenes=len(firm_viol), warpScenes=warp_scenes, inferredScenes=infer, unassignedContentScenes=content_unassigned, openSteps=open_steps,
                           note='which scene the server plays when is not carried by the script; rules used: structure (QuestOffer/Accepted/Reward/Completed calls, define receivers), speaker-join, scene-map inferred-order, elimination, adjacency; every scene carries its basis'),
        cutscenes=[dict(instruction=c['instruction'], cutsceneId=c['cutsceneId'], path=c['path']) for c in p['cutscenes']],
        items=items, instanceContent=duties, questBattles=qbs, unlockParams=p['unlockParams'],
        eventObjectsDeclared=[dict(id=e['id'], name=e.get('name')) for e in p['scriptEventObjects']],
        popRanges=[dict(instruction=r['instruction'], levelRow=r['id'], territoryId=r['levelRow']['territoryId'], position=r['levelRow']['position']) for r in p['content']['popRanges']],
        capabilities=caps_l, closedCapabilities=sorted(set(caps_l) - SERVED),
        territories=sorted({t['territoryId'] for st in steps for t in tt(st) if t.get('territoryId')} | {t['id'] for t in p['territories']} | {x['territoryId'] for x in p['content']['territoryParams']}),
        open=open_data, openMinor=minor, definitionComplete=not open_data,
        sources=dict(quest='data/story/quests/quests/%d.json' % qid, scenes='data/story/scenes/%d.json' % qid, sceneMap='data/story/msq/scene-map.json', enemyBindings='data/story/msq/enemy-bindings.json',
                     npcTables='data/original-client/npcs/<territory>.json (main tree or the blk-npcs-hw patch)', observations='work/world-evidence-pack AkuTrack battle_npc_observations (REF)'),
        evidence=dict(measured='Quest/ScenarioTree/BNpcName/Emote sheets, decoded script, Level rows', client='nothing was run in the client'))
    return out


defs = {q: build(q) for q in SLICE}
for q, d in defs.items():
    dump(d, os.path.join(DST, '%d.json' % q))
head = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'], capture_output=True, encoding='utf-8').stdout.strip()
reg = dict(schema='e28-xdef-register/1', lane='xdef-hw-3', head=head, registered=False, enabled=False, live=False,
           note='Inert data. complete = no open datum and dispatch determined; dispatchOnlyOpen = the only open datum is the server scene dispatch (needs live measurement). open = blocking missing data; openMinor = repeat/idle-talk and log-message scenes whose dispatch is unknown (do not block the quest line). Nothing reads data/original-client/quests/e28-xdef-hw-3. definitionComplete = no open datum in the quest file; dispatch "determined" = every scene placed by structure or speaker-join, "inferred" = at least one scene by a stated inference rule or still unassigned, "open" = a step without any scene.',
           slice=dict(of=SLICES, number=SLICE_NO, sizes=sizes, total=N, firstPosition=POS[SLICE[0]], lastPosition=POS[SLICE[-1]], ids=SLICE, previousSliceLast=src[start - 1], nextQuest=src[start + len(SLICE)],
                      order='Quest rows with Expansion=1 and JournalGenre 3/4/5 that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id)'),
           servedCapabilities=sorted(SERVED),
           quests=[dict(id=q, name=d['name'], position=d['position'], level=d['level'], previous=d['requirements']['previous'], capabilities=d['capabilities'], closedCapabilities=d['closedCapabilities'],
                        dispatch=d['sceneDispatch']['status'], definitionComplete=d['definitionComplete'], openCount=len(d['open']), openMinorCount=len(d['openMinor']), file='%d.json' % q) for q, d in defs.items()],
           complete=[q for q, d in defs.items() if d['definitionComplete']],
           dispatchOnlyOpen=[q for q, d in defs.items() if d['sceneDispatch']['status'] != 'determined' and all(o.startswith('scene dispatch not determined') for o in d['open'])],
           open=[dict(id=q, name=d['name'], open=d['open']) for q, d in defs.items() if not d['definitionComplete']],
           sliceProblems=dict(q67150='position 35, slice 1 (x-hw-1); not in this slice', q67181='position 70, slice 2 (x-hw-2 FINAL slice fix); not in this slice; it is the previous quest of 67182', q68498='Red Lotus (x-sb-4); not Heavensward'))
dump(reg, os.path.join(DST, 'register.json'))
print('built', len(defs), 'complete', len(reg['complete']))
print(Counter(d['sceneDispatch']['status'] for d in defs.values()))
