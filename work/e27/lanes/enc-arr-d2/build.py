"""enc-arr-d2 builder: per-encounter data for cfc 1 (1039), 6 (1040), 12 (1303), 57 (1046).
Reads (read-only): TC sheets (Action/BNpcName/BNpcBase/Omen), spawns/encounters/<t>.json, world-evidence-pack tables.
Writes <out>/data/original-client/encounters/e28-arr-d2/*.json.   Hand-authored: boss order, roles, Titan phase anchors only.
Run: python -I -B -X utf8 build.py --repo D:/Download/remake --out <scratch>"""
import argparse, gzip, json, os, re, sys
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument('--repo', required=True); ap.add_argument('--out', required=True)
a = ap.parse_args(); REPO = Path(a.repo); OUT = Path(a.out) / 'data/original-client/encounters/e28-arr-d2'
sys.path.insert(0, str(REPO / 'tools/job_audit'))
from local_excel import read_sheet
TABLES = Path(os.environ.get('E27_EXD', 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'))
PACK = REPO / 'work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/'
SCHEMA = REPO / 'tools/job_audit/schemas'
MS = json.load(open(REPO / 'data/original-client/monster-skills.json', encoding='utf8'))['mobs']

def pack(n):
    with gzip.open(PACK / (n + '.jsonl.gz'), 'rt', encoding='utf8') as f:
        for l in f: yield json.loads(l)

# ---------------------------------------------------------------- hand-authored skeleton (order/roles only)
# nameIds are BNpcName rows; bases are credit candidates (INFERRED); every text is read from the sheet below.
DUTIES = {
 1: dict(territory=1039, bg='f1r1', ic=1, bosses=[
    dict(key='coeurl1', role='boss', nameId=442, base=270, ns=None, note='first of two 豹尾花 fights; the layout has one boss-layer group of 2 points (2 fights), which point belongs to which fight is OPEN'),
    dict(key='coeurl2', role='boss', nameId=442, base=270, ns=None, adds=[dict(nameId=441, base=271, label='two 守衛鞭 at below half health (web-sourced, to verify)')], note='second 豹尾花 fight'),
    dict(key='graffias', role='final', nameId=444, base=259, ns='D05Totorak.D053Graffias', adds=[dict(nameId=443, base=260), dict(nameId=440, base=266), dict(nameId=437, base=572)])]),
 6: dict(territory=1040, bg='f1d2', ic=6, bosses=[
    dict(key='claviger', role='boss', nameId=423, base=272, ns='D06Haukke.D061ManorClaviger'),
    dict(key='steward', role='boss', nameId=427, base=274, ns='D06Haukke.D062ManorSteward', adds=[dict(nameId=426, base=273)]),
    dict(key='amandine', role='final', nameId=422, base=14504, ns='D06Haukke.D063LadyAmandine', adds=[dict(nameId=428, base=14505), dict(nameId=424, base=14506)])]),
 12: dict(territory=1303, bg='w1r1', ic=12, bosses=[
    dict(key='princess', role='boss', nameId=1585, base=18683, ns='D09CuttersCry.D091MyrmidonPrincess', adds=[dict(nameId=1586, base=18684), dict(nameId=1587, base=18685), dict(nameId=1588, base=18686)]),
    dict(key='worm', role='boss', nameId=1589, base=18687, ns='D09CuttersCry.D092GiantTunnelWorm'),
    dict(key='chimera', role='final', nameId=1590, base=18688, ns='D09CuttersCry.D093Chimera', adds=[dict(nameId=1848, base=18689)])]),
 57: dict(territory=1046, bg='s1fa', ic=20002, bosses=[
    dict(key='titan', role='final', nameId=1801, base=246, ns='Trial.T02TitanN', adds=[dict(nameId=1802, base=1507), dict(nameId=1804, base=1444)])]),
}
CFC_NAME_COLUMN = {1: 1, 6: 6, 12: 12, 57: 57}
# helpers that carry a boss name but must never raise boss-down (ModelChara 480 helpers / phantom bases)
REJECT = {1: {444: [], 442: []}, 6: {422: [255]}, 12: {1590: [9020, 1612], 1589: [9020, 1334, 1610, 1611], 1585: [9020, 1606]}, 57: {1801: [434]}}
LEGACY_NOTE_12 = 'legacy pre-7.3 module (bossmod_original, ids 529/531/1101.. and Sapphire 3.3 bases 1334/1612/1606): superseded, kept only as a record'
# Titan: cactbot label -> action id (cactbot hex id -> decimal, same ids as BossMod T02TitanN, MEASURED equal in TC sheet names)
TITAN_LABEL = {'Rock Buster': 641, 'Tumult': 642, 'Tumult x2': 642, 'Geocrush': 651, 'Landslide': 650, 'Rock Throw': 645, 'Earthen Fury': 652, 'Weight Of The Land': 644}
TITAN_ANCHORS = [(0, 'phase1', 'combat start'), (200, 'phase2', 'Geocrush cast start (StartsUsing 28B)'), (400, 'phase3', 'Geocrush cast start (StartsUsing 28B)'), (600, 'phase4', 'Earthen Fury cast start (StartsUsing 28C)')]

# ---------------------------------------------------------------- sheets
action_ids = set()
links = {}   # (ns tail, action) -> (source_key, symbol, caster, path:line)
for r in pack('bossmod_all_actor_action_links'):
    ns = r['namespace']
    for d in DUTIES.values():
        for b in d['bosses']:
            if b['ns'] and ns.endswith(b['ns'].split('.')[0] + '.' + b['ns'].split('.')[1]) or (b['ns'] and ns.endswith(b['ns'])):
                key = (b['key'], r['action_id'])
                src = (r['source_key'], r['source_action_symbol'], r['caster_symbol'], '%s:%d' % (r['source_path'], r['source_line']), r['source_commit'][:10])
                cur = links.get(key)
                if cur is None or (cur[0] != 'bossmodreborn' and r['source_key'] == 'bossmodreborn'): links[key] = src
                action_ids.add(r['action_id'])
# Titan Reborn namespace is the full 'BossMod.RealmReborn.Trial.T02TitanN' (already handled by endswith)
sheet_act = read_sheet(TABLES, 'Action', SCHEMA, row_ids=action_ids)
names = read_sheet(TABLES, 'BNpcName', source_columns={0})
allbases = {b['base'] for d in DUTIES.values() for b in d['bosses']} | {x['base'] for d in DUTIES.values() for b in d['bosses'] for x in b.get('adds', [])}
for rej in REJECT.values():
    for v in rej.values(): allbases |= set(v)
bases = read_sheet(TABLES, 'BNpcBase', row_ids=allbases)
omen_ids = {r.get('Omen') for r in sheet_act.rows.values() if r.get('Omen')}
omen = read_sheet(TABLES, 'Omen', None, row_ids=omen_ids | {0}).rows if omen_ids else {}

def base_facts(b):
    r = bases.rows.get(b)
    return None if not r else dict(modelChara=r.get('Column3'), rank=r.get('Column10'))

def shape_of(ct, er, xm, rng, omen_path):
    if ct == 1: return dict(shape='single', radius=float(max(3, rng if rng and rng > 0 else 3)), origin='target')
    if ct == 2: return dict(shape='circle', radius=float(er), origin='target' if (rng or 0) > 0 else 'self')
    if ct in (3, 13):
        m = re.search(r'fan(\d{3})', omen_path or '')
        return dict(shape='cone', radius=float(er), angle=float(m.group(1)) if m else 90.0, angleSource='omen path' if m else 'default 90 (INFERRED)', origin='self')
    if ct == 4: return dict(shape='line', radius=float(er), width=float(xm or 2), origin='self')
    if ct == 5: return dict(shape='circle', radius=float(er), origin='self', hitboxAdd=True)
    if ct == 10: return dict(shape='donut', radius=float(er), origin='self', note='inner radius not in the sheet row; OPEN')
    if ct == 6: return dict(shape='arena-wide', radius=float(er), origin='self', note='CastType 6 special / unavoidable (INFERRED meaning)')
    return dict(shape='unknown', radius=float(er or 0), origin='self')

def ability(bk, aid, sourceNote, superseded=False):
    r = sheet_act.rows.get(aid)
    lk = links.get((bk, aid))
    if not r: return dict(actionId=aid, name=None, rowInSheet=False, evidence='OPEN: no TC Action row')
    ct = r.get('CastType', 0)
    op = (omen.get(r.get('Omen')) or {}).get('Column0') if r.get('Omen') else None
    d = dict(actionId=aid, name=r.get('Name') or '', sourceSymbol=lk[1] if lk else None, caster=lk[2] if lk else None,
             castSeconds=round((r.get('Cast100ms') or 0) / 10, 1), recastSeconds=round((r.get('Recast100ms') or 0) / 10, 1),
             castType=ct, rangeRaw=r.get('Range'), effectRange=r.get('EffectRange'), xAxisModifier=r.get('XAxisModifier'), omenPath=op,
             isAuto=aid in (870, 871, 872) or (r.get('Name') == '' and lk is not None and lk[1].startswith('AutoAttack')),
             evidence=dict(sheetValues='MEASURED-static (TC Action sheet row; Cast100ms/Recast100ms/CastType/Range/EffectRange/XAxisModifier/Omen)',
                           membership='INFERRED: ' + (('%s %s %s (commit %s)' % (lk[0], lk[3], lk[1], lk[4])) if lk else 'none'),
                           shape='INFERRED (CastType mapping as build_mob_skills.py)'))
    d.update(shape_of(ct, r.get('EffectRange'), r.get('XAxisModifier'), r.get('Range'), op))
    if r.get('Name') == '': d['nameNote'] = 'TC sheet name is empty; BossMod symbol kept as sourceSymbol only'
    if superseded: d['status'] = 'superseded'
    return d

# ---------------------------------------------------------------- placements
def enc(t): return json.load(open(REPO / ('data/original-client/spawns/encounters/%d.json' % t), encoding='utf8'))

def group_for(e, nameId, base):
    for g in e['ambient']:
        if g['bnpcName']['id']['value'] == nameId and (base is None or g['bnpcBase']['value'] == base): return g
    return None

def place_ref(e, t, nameId, base):
    g = group_for(e, nameId, base)
    out = dict(file='data/original-client/spawns/encounters/%d.json' % t)
    if g:
        out.update(group=g['groupKey'], layers=g['layers'], count=g['count'], instanceIds=[p['instanceId'] for p in g['points']], tier='legacy_layout_candidate (Sapphire 3.3), INFERRED for 7.3')
    obs = [c for c in e['candidateClusters'] if c['bnpcName']['id']['value'] == nameId and (base is None or c['bnpcBase']['value'] == base)]
    if obs: out['observedClusters'] = [dict(groupKey=c['groupKey'], centroids=[k['centroid'] for k in c['clusters']], tier='observation_cluster') for c in obs]
    if not g and not obs: out['placement'] = 'OPEN: no placement of this (name, base) in the dataset'
    return out

def tcname(nid):
    return (names.rows.get(nid) or {}).get('Column0')

# ---------------------------------------------------------------- loot / reward
chest = {}
for r in pack('stats_duty_chest_boss_reward_details_community'):
    for d in DUTIES.values():
        if r['territory_id'] == str(d['territory']): chest.setdefault(d['territory'], []).append(r)
rewp = {}
for r in pack('stats_instance_reward_parameters_tw'):
    for d in DUTIES.values():
        if r['instance_content_id'] == str(d['ic']): rewp[d['territory']] = r

def loot(t):
    rows = chest.get(t, [])
    fights, mapc = {}, {}
    for r in rows:
        it = dict(itemId=int(r['item_id']), itemNameTc=r['item_name_tw'], source='Garland Tools duty reward details via evidence pack (community, global edition; rates/quantities absent)')
        if r['reward_context'] == 'fight_chest':
            k = int(r['fight_index']); fights.setdefault(k, dict(fightIndex=k, bossNamesEn=json.loads(r['boss_names_en']), items=[]))['items'].append(it)
        else:
            k = int(r['treasure_index'] or -1); mapc.setdefault(k, dict(treasureIndex=k, mapXY=[r['map_x_raw'], r['map_y_raw']], items=[]))['items'].append(it)
    p = rewp.get(t, {})
    return dict(bossCoffers=[fights[k] for k in sorted(fights)], mapCoffers=[mapc[k] for k in sorted(mapc)],
                bossCofferNote='fightIndex order vs boss order is INFERRED (Garland fight order); the item pools are community data, not TC-verified; per-item probability OPEN',
                rewardParameters=dict(finalBossExp=int(p.get('final_boss_exp_raw', 0)), bossExp=json.loads(p.get('boss_exp_raw', '[]')), clearExp=int(p.get('instance_clear_exp_raw', 0)),
                                     clearGil=int(p.get('instance_clear_gil_raw', 0)), label='pack row of the TC InstanceContent sheet (MEASURED-static value, column meaning INFERRED)'))

# ---------------------------------------------------------------- Titan timeline
def titan_timeline():
    rows = [r for r in pack('cactbot_timeline_entries') if 1046 in (r['territory_type_ids'] or [])]
    rows.sort(key=lambda r: r['source_line'])
    phases = []
    for anchor, key, why in TITAN_ANCHORS:
        nxt = [x[0] for x in TITAN_ANCHORS if x[0] > anchor]
        hi = nxt[0] if nxt else 10 ** 9
        ev = []
        for r in rows:
            c = r['timeline_clock_seconds']
            lab = r['label']
            if not (anchor <= c < hi) or lab in ('Start', '--sync--') or lab not in TITAN_LABEL and lab != 'Enrage': continue
            # the first Geocrush label (t=anchor+3) is the cast resolving; offsets are relative to the anchor
            ev.append(dict(offsetSeconds=round(c - anchor, 1), label=lab, actionId=TITAN_LABEL.get(lab), cactbotLine=r['source_line'], times=2 if lab == 'Tumult x2' else 1))
        jumps = [(r['jump_target_time'], r['timeline_clock_seconds']) for r in rows if anchor <= r['timeline_clock_seconds'] < hi and r.get('jump_target_time') is not None]
        loop = None
        if jumps:
            tgt, frm = jumps[-1]
            loop = dict(fromOffsetSeconds=round(frm - anchor, 1), toOffsetSeconds=round(tgt - anchor, 1), label='cactbot jump: repeat the block between the two offsets')
        phases.append(dict(phase=key, anchorClockSeconds=anchor, anchorMeaning=why, events=ev, loop=loop))
    return phases

# ---------------------------------------------------------------- build
os.makedirs(OUT, exist_ok=True)
index = dict(schemaVersion=1, tool='enc-arr-d2/2026-12-12.1', registered=False, enabled=False, files=[])
LEG = {12: (['princess', 'worm', 'chimera'])}
for cfc, d in DUTIES.items():
    t = d['territory']; e = enc(t)
    boss_ids = {b['nameId'] for b in d['bosses']} | {x['nameId'] for b in d['bosses'] for x in b.get('adds', [])}
    out = dict(schemaVersion=1, tool='enc-arr-d2/2026-12-12.1', cfc=cfc, territoryType=t, bg=d['bg'], registered=False, enabled=False,
               status='candidate-data; engineering only; nothing seen in the client; inert (nothing reads this folder)',
               placementSource='data/original-client/spawns/encounters/%d.json (schema original-client-spawns-arr/2026-12-06.1)' % t,
               bosses=[], trash=[], winCondition=None, loot=loot(t), open=[])
    for bi, b in enumerate(d['bosses']):
        bk = b['key']
        aids = sorted({aid for (k, aid) in links if k == bk})
        legacy_ids = sorted({aid for (k, aid) in links if k == bk and links[(k, aid)][0] == 'bossmod_original' and not any(l[0] == 'bossmodreborn' for kk, l in links.items() if kk == (k, aid))})
        abil = [ability(bk, aid, '', superseded=False) for aid in aids if aid not in legacy_ids]
        sup = [ability(bk, aid, '', superseded=True) for aid in legacy_ids]
        # old-module ids that are not in the Reborn set are superseded only for cfc 12; elsewhere they are the same ids
        main = [x for x in abil]
        rej = REJECT.get(cfc, {}).get(b['nameId'], [])
        boss = dict(order=bi + 1, key=bk, role=b['role'], bnpcName=b['nameId'], tcName=tcname(b['nameId']), nameSource='tc_sheet:BNpcName column 0 (MEASURED-static)',
                    creditBases=[b['base']], creditBasesTier='INFERRED', creditBaseSheet=base_facts(b['base']),
                    rejectedForDeathCredit=[dict(base=x, sheet=base_facts(x)) for x in rej],
                    placement=place_ref(e, t, b['nameId'], None if cfc == 12 else b['base']),
                    hp=dict(value=None, label='OPEN', note='no HP observation for this territory/name in the pack (hp tables cover field maps only) and no Kawari planmap drop-in for f1r1/f1d2/w1r1/s1fa; never derived. Server falls back to its level-scaled boss HP (implementation_choice, not set here).'),
                    abilities=main, supersededAbilities=sup,
                    adds=[dict(bnpcName=x['nameId'], tcName=tcname(x['nameId']), base=x['base'], baseSheet=base_facts(x['base']), mayRaiseBossDown=False,
                               placement=place_ref(e, t, x['nameId'], None if cfc == 12 else x['base']), trigger=x.get('label', 'OPEN: trigger/threshold not evidenced locally')) for x in b.get('adds', [])],
                    timeline=dict(mode='fallback', label='改編 fallback', rule='auto-attack (id 870/872 row if listed, else generic) + every listed non-auto ability on its sheet recast, floor 10 s between skills (implementation_choice, mirrors MonsterSkillTable.MinimumSkillRecast)', order='OPEN: no local timeline; BossMod modules carry components only (state order is not runtime order)'),
                    note=b.get('note'))
        if cfc == 57:
            boss['timeline'] = dict(mode='phased', label='INFERRED: cactbot titan-nm.txt (global edition, UNVERIFIED for 7.3); anchors are sync clocks, not combat time; each phase is entered on its anchor cast',
                                    phases=titan_timeline(),
                                    phaseTriggers=dict(phase2='web-sourced, to verify: about 80% HP (consolegameswiki The Navel)', phase3='web-sourced, to verify: about 50% HP; heart (泰坦的核心) phase, kill it before the enrage', phase4='after the heart dies (Earthen Fury cast)'),
                                    enrage=dict(offsetSeconds=73.6, fromPhase='phase3', label='INFERRED cactbot label "Enrage" 473.6 minus anchor 400'))
        if cfc == 1:
            boss['thresholdNote'] = 'OPEN: Graffias add/tail thresholds conflict (docs/totorak-reference.md: 70/40 vs 80/50 vs 50%). web-sourced, to verify (consolegameswiki): 50% HP, 4 Comesmite adds, tail targetable, tail break = Vulnerability Up 60 s.'
        out['bosses'].append(boss)
    if cfc == 1:
        out['bosses'][0]['abilities'] = []; out['bosses'][1]['abilities'] = []
        for bb in out['bosses'][:2]:
            bb['abilityNote'] = 'OPEN: no local action evidence for 442 (not in mob-action-join, no BossMod module). web-sourced, to verify (consolegameswiki Toto-Rak): Acid Mist poisons nearby players. No Action id; fight uses auto-attack only (改編 fallback).'
        out['bosses'][1]['adds'][0]['trigger'] = 'web-sourced, to verify: second 豹尾花 fight summons two 守衛鞭'
    # trash = every ambient group that is not a boss/add name
    for g in e['ambient']:
        nid = g['bnpcName']['id']['value']
        if nid in boss_ids and any(nid in {b['nameId']} or nid in {x['nameId'] for x in b.get('adds', [])} for b in d['bosses']):
            if g['layers'] == ['LVD_BNPC_boss_01'] or g['layers'] == ['LVD_BNPC_BossBattle'] or nid in {b['nameId'] for b in d['bosses']}: continue
        out['trash'].append(dict(group=g['groupKey'], bnpcName=nid, tcName=tcname(nid), bnpcBase=g['bnpcBase']['value'], baseSheet=base_facts(g['bnpcBase']['value']),
                                 level=g['levelRange']['value'], count=g['count'], layers=g['layers'], instanceIds=[p['instanceId'] for p in g['points']],
                                 monsterSkillsRow=str(nid) in MS, tier='legacy_layout_candidate (Sapphire 3.3), INFERRED for 7.3'))
    final = [b for b in out['bosses'] if b['role'] == 'final'][0]
    out['winCondition'] = dict(clear='boss-down of every creditBases entry of the bosses with role final (here: %s)' % final['tcName'], midBosses=[b['tcName'] for b in out['bosses'] if b['role'] != 'final'],
                               deathToClearTrigger='OPEN (no local source; see blk-duty-bosses / duty-1..3)', registered=False)
    out['open'] = ['arrival PopRange', 'HP of every boss (no source)', 'death-to-clear trigger and clear banner', 'chest distribution and returned reward', 'which boss-layer point belongs to which fight']
    if cfc == 12:
        out['versionFinding'] = dict(rule='7.3 Cutter\'s Cry uses the BossmodReborn ids (Action rows 44226-44245 exist in the TC sheet; AkuTrack saw bases 18683-18689). The old module ids and Sapphire bases are superseded.', legacy=LEGACY_NOTE_12,
                                     legacyBasesInSpawnFile=[1334, 1610, 1611, 1612, 1606, 1607, 1608, 1609], web='consolegameswiki Cutter\'s Cry: boss page marked outdated as of 7.3; Princess adds spawn on a timer (4 Soldiers, then 1 Guard, then 1 Marshal) -- web-sourced, to verify')
        out['bosses'][0]['addSchedule'] = dict(label='web-sourced, to verify', sequence=['4x 靈蟻禁軍士兵', '1x 靈蟻禁軍護衛', '1x 靈蟻禁軍元帥', 'later: 2x 士兵 or 1x 護衛'], trigger='timer (not HP)', interval='OPEN')
    if cfc == 6:
        out['open'].append('the Haukke boss 2 pair (小丑 must die first, web-sourced) and Amandine sentry/handmaiden order (web-sourced)')
    json.dump(out, open(OUT / ('enc-%d.json' % cfc), 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=1, sort_keys=False); open(OUT / ('enc-%d.json' % cfc), 'a', newline='\n').write('\n')
    index['files'].append('enc-%d.json' % cfc)
json.dump(index, open(OUT / 'index.json', 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=1); open(OUT / 'index.json', 'a', newline='\n').write('\n')
print('built', index['files'])
