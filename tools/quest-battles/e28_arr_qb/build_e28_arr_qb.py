"""Lane enc-arr-qb generator: encounter scripts for the 2.x solo quest battles (QB2..QB101 + QB87/88).

Writes ONLY to --out (required). Reads read-only:
  --bindings  blk-qb-enemies enemy-bindings.json (lane patch content; rows keyed (questBattleId, levelRow, param))
  data/original-client/quest-battles/<id>.json   (project QB files: quest, objective)
  data/original-client/monster-skills.json       (per-BNpcName action join, INFERRED community T3)
  data/original-client/monster-hp-v3.json        (maxHpByLevel, observation_cluster field table)
  TC sheets under E27_EXD (QuestBattle, Level, Action, Omen, BNpcName,
      TerritoryType, PlaceName) via work/quest-data/common.py and tools/job_audit/local_excel.py
  work/world-evidence-pack tables: sapphire_legacy_layouts (REF 3.3 raw spawn fields by Level row = layout instance id),
      mappy_actor_observations (REF HP observations), stats_instance_item_edges_community / stats_duty_chest_boss_reward_details_community
      (coffer search), v4-arr-field QuestBattle_Action_Candidates CSV (param classification), Sapphire src/scripts/instances/questbattles/*.cpp
      (REF scripted triggers)
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e28_arr_qb/build_e28_arr_qb.py --out <dir>
     (--bindings defaults to the blk-qb-enemies file in the main tree; the lane run used the patch content in a scratch copy)
"""
import argparse, collections, csv, glob, gzip, hashlib, json, math, os, re, sys
from pathlib import Path

ROOT = Path(os.environ.get('E28_ARR_QB_ROOT') or Path(__file__).resolve().parents[3]).resolve()
sys.path.insert(0, str(ROOT / 'work/quest-data'))
sys.path.insert(0, str(ROOT / 'tools/job_audit'))
import common as C  # noqa: E402
import local_excel as L  # noqa: E402

EXD = Path(os.environ.get('E27_EXD') or ROOT.parent / 'FINAL FANTASY XIV TC/素材提取/named_tables/exd')
C.EXD = EXD
PACK = ROOT / 'work/world-evidence-pack'
TABLES = PACK / 'FFXIV_TW_7_3_World_Evidence/tables'
SAPQB = PACK / 'v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/instances/questbattles'
CANDCSV = PACK / 'v4-arr-field/FFXIV_TW_7_3_QuestBattle_Action_Candidates_2026-12-06.csv'
TOOL = 'e28-arr-qb-encounters/2026-12-12.1'
ARENA = {87: 368, 88: 369}   # blk-qb-enemies qb8788Arena (INFERRED)
ACTION_SKIP = ('ACTION_TIMELINE', 'PLAYER', 'SCRIPT_TRIGGER', 'GIMMICK_TRIGGER', 'GOAL_TRIGER', 'TORIGGER', 'TRIGGER', 'LCUT', 'LOC_', 'EVENT_ACTION', 'PC_ACTION')

LABELS = {
    'MEASURED': 'read from an installed TC sheet (row given) or a project/lane data file (path given)',
    'REF': 'reference-tier source (Sapphire 3.3 layout/script, AkuTrack, Mappy, community join); not TC 7.3 evidence',
    'INFERRED': 'derived by the rule written next to the value',
    'OPEN': 'no local or web evidence; needs the client or a better source',
    '改編': 'adapted project rule, not original behaviour',
    'web-sourced, to verify': 'identification from a public web page; never adopted unless local data agrees',
}


def J(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def jl(name):
    with gzip.open(TABLES / name, 'rt', encoding='utf-8') as f:
        for line in f:
            yield json.loads(line)


def shape_of(ct, er, xm, omen, rng):
    """Same CastType mapping as work/e25a/tools/build_mob_skills.py shape_of (project rule, INFERRED)."""
    if ct == 1:
        return dict(shape='single', radius=max(3.0, float(rng if rng and rng > 0 else 3)), origin='target')
    if ct == 2:
        return dict(shape='circle', radius=float(er), origin='target' if (rng or 0) > 0 else 'self')
    if ct in (3, 13):
        m = re.search(r'fan(\d{3})', omen or '')
        return dict(shape='cone', radius=float(er), angle=float(m.group(1)) if m else 90.0,
                    angleSource='omen path' if m else 'default 90 (INFERRED)', origin='self')
    if ct == 4:
        return dict(shape='line', radius=float(er), width=float(xm or 2), origin='self')
    if ct == 5:
        return dict(shape='circle', radius=float(er), origin='self')
    return dict(shape='unmapped', castType=ct, note='CastType not in the project shape map (OPEN)')


def structured(cond):
    """Readable trigger kind for a Sapphire condition (REF); director-var guards are dropped."""
    if not cond:
        return dict(kind='OPEN')
    m = re.search(r'[Hh]p\w*\s*<=\s*(\d+)', cond)
    if m:
        return dict(kind='bossHpPercentAtOrBelow', value=int(m.group(1)))
    if 'getCountEnemyBNpc' in cond:
        return dict(kind='allEnemiesDefeated')
    return dict(kind='OPEN', raw=cond)


def parse_sapphire():
    """Scripted spawns/triggers of the Sapphire QB scripts that contain logic (REF). Key: QuestBattle id."""
    out = {}
    for f in sorted(SAPQB.glob('*.cpp')):
        text = f.read_text(encoding='utf-8', errors='replace').split('\n')
        qb = None
        consts = {}
        for ln in text:
            m = re.search(r'QuestBattleScript\(\s*(\d+)\s*\)', ln)
            if m:
                qb = int(m.group(1))
            m = re.search(r'constexpr auto (\w+) = (\d+);', ln)
            if m:
                consts[m.group(1)] = int(m.group(2))
        if qb is None or not any('createBNpcFromLayoutId' in ln for ln in text):
            continue
        func, cond, events, comments = None, None, [], []
        for i, ln in enumerate(text, 1):
            m = re.search(r'void (on\w+)\(', ln)
            if m:
                func, cond = m.group(1), None
            m = re.search(r'if\s*\((.*)\)\s*$', ln.strip())
            if m and func == 'onUpdate':
                c = m.group(1).strip()
                if re.search(r'[Hh]p\w*\s*<=\s*\d+', c) or 'getCountEnemyBNpc' in c:
                    cond = (c, i)
                elif re.search(r'^\w+ == 0$', c) and cond and 'getCountEnemyBNpc' in cond[0]:
                    cond = (cond[0].split(' [nested')[0] + ' [nested guard: %s]' % c, i)   # sibling guards under the kill check
            if func == 'onUpdate' and ln.strip().startswith('//') and 'hp' in ln.lower():
                comments.append(dict(line=i, text=ln.strip()[2:].strip()))
            m = re.search(r'createBNpcFromLayoutId\(\s*(\w+)\s*,\s*(\d+)[^,]*,\s*Common::BNpcType::(\w+)', ln)
            if m:
                events.append(dict(line=i, function=func, param=m.group(1), levelRow=consts.get(m.group(1)), hpLiteral=int(m.group(2)),
                                   hpLiteralNote='Sapphire hard-coded HP; comments in these scripts say "find real val"/"feels low"; never used as HP',
                                   bnpcType=m.group(3), trigger=None if func != 'onUpdate' else (cond[0] if cond else None),
                                   triggerLine=None if func != 'onUpdate' or not cond else cond[1]))
            if 'instance.success()' in ln:
                events.append(dict(line=i, function=func, success=True, trigger=cond[0] if cond else None, triggerLine=cond[1] if cond else None))
        out[qb] = dict(file=str(f.relative_to(ROOT)).replace('\\', '/'), sha256=sha(f), events=events, comments=comments)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bindings', default=str(ROOT / 'data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json'))
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out) / 'data/original-client/encounters/e28-arr-qb'
    out.mkdir(parents=True, exist_ok=True)
    B = J(a.bindings)
    bsha = sha(a.bindings)
    rows = B['rows']
    qbs = sorted({r['questBattleId'] for r in rows})

    # ---- sheets
    qbs_sheet = C.rd('QuestBattle')
    tts = C.rd('TerritoryType')
    level_ids = {r['levelRow'] for r in rows if r.get('levelRow')}
    levels = C.S.read(C.EXD, 'Level', C.SCHEMAS['Level'], rows=level_ids)
    names_all = C.S.read(C.EXD, 'BNpcName', None)
    params = {}
    act_ids = set()
    for q in qbs:
        row = qbs_sheet.get(q) or {}
        ps = []
        for i in range(220):
            s = row.get('QuestBattleParams[%d].ScriptInstruction' % i)
            if not s:
                continue
            ps.append(dict(slot=i, symbol=s, value=row.get('QuestBattleParams[%d].ScriptValue' % i)))
        params[q] = ps
        for p in ps:
            if 'ACTION' in p['symbol'] and isinstance(p['value'], int) and 0 < p['value'] < 100000:
                act_ids.add(p['value'])
    MS = J(ROOT / 'data/original-client/monster-skills.json')
    for m in MS['mobs'].values():
        for x in m['actions']:
            act_ids.add(x['actionId'])
    act_ids |= {7, 870}
    actions = L.read_sheet(EXD, 'Action', ROOT / 'tools/job_audit/schemas', row_ids=act_ids).rows
    omen_ids = {r.get('Omen') for r in actions.values() if r.get('Omen')}
    omens = L.read_sheet(EXD, 'Omen', None, row_ids=omen_ids | {0}).rows
    pn_ids = {tts[t].get('PlaceName') for t in {r['battleTerritoryTypeId'] for r in rows} | set(ARENA.values()) if t in tts}
    places = C.S.read(C.EXD, 'PlaceName', None, rows=pn_ids)
    HP3 = J(ROOT / 'data/original-client/monster-hp-v3.json')
    hp_by_level = {x['level']: x['maxHp'] for x in HP3['maxHpByLevel']}
    cand = {}
    with open(CANDCSV, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            cand[(int(r['quest_battle_id']), int(r['slot']))] = r

    # ---- REF tables
    sap = {}
    for r in jl('sapphire_legacy_layouts.jsonl.gz'):
        if r.get('layout_instance_id') in level_ids:
            sap[r['layout_instance_id']] = r
    terr = {r['battleTerritoryTypeId'] for r in rows}
    mappy = collections.defaultdict(list)
    for r in jl('mappy_actor_observations.jsonl.gz'):
        if r.get('territory_id') in terr:
            mappy[(r['territory_id'], r.get('bnpc_base_id'), r.get('bnpc_name_id'))].append(r)
    coffer_hits = collections.Counter()
    coffer_scan = {}
    for t in ('stats_instance_item_edges_community.jsonl.gz', 'stats_duty_chest_boss_reward_details_community.jsonl.gz'):
        n = 0
        for r in jl(t):
            n += 1
            for k, v in r.items():
                if 'territor' in k.lower():
                    try:
                        vv = int(v)
                    except (TypeError, ValueError):
                        continue
                    if vv in terr:
                        coffer_hits[(t, vv)] += 1
        coffer_scan[t] = n
    SAP = parse_sapphire()

    def act(aid, source, owner, label):
        r = actions.get(aid)
        if not r:
            return dict(actionId=aid, tcName=None, source=source, ownerEvidence=owner, label=label, sheet='no TC Action row (OPEN)')
        ct = r.get('CastType', 0)
        omen = (omens.get(r.get('Omen')) or {}).get('Column0') if r.get('Omen') else None
        return dict(actionId=aid, tcName=r.get('Name') or None, castSeconds=round((r.get('Cast100ms') or 0) / 10, 1),
                    recastSeconds=round((r.get('Recast100ms') or 0) / 10, 1), castType=ct, range=r.get('Range'),
                    effectRange=r.get('EffectRange'), xAxisModifier=r.get('XAxisModifier'), omenId=r.get('Omen') or None, omenPath=omen,
                    **shape_of(ct, r.get('EffectRange') or 0, r.get('XAxisModifier') or 0, omen, r.get('Range')),
                    canTargetHostile=bool(r.get('CanTargetHostile')), canTargetSelf=bool(r.get('CanTargetSelf')),
                    canTargetParty=bool(r.get('CanTargetParty')),
                    sheetLabel='MEASURED (TC Action row %d + Omen sheet; target flags MEASURED); shape INFERRED by the build_mob_skills.py CastType rule' % aid,
                    source=source, ownerEvidence=owner, label=label)

    summary = dict(battles=0, ambientGroups=0, ambientPoints=0, unbound=0, helpers=0, duplicateLevelRows=0, bosses=0,
                   bossesWithRefTimeline=0, bossesFallback=0, bossHpRef=0, bossHpOpen=0, abilitiesMonsterSkills=0, abilitiesDefAction=0,
                   levelFromSapphire=0, levelFromSync=0, aggroFromSapphire=0, aggroAdapted=0, passiveBySenseRule=0, sapphireScripted=[])
    index = []
    for q in qbs:
        qrows = [r for r in rows if r['questBattleId'] == q]
        proj_p = ROOT / ('data/original-client/quest-battles/%d.json' % q)
        proj = J(proj_p) if proj_p.exists() else None
        sheet = qbs_sheet.get(q) or {}
        tt = qrows[0]['battleTerritoryTypeId'] if q not in ARENA else ARENA[q]
        t = tts.get(tt) or {}
        bg = (t.get('Bg') or '').rsplit('/', 1)[-1] or None
        pnid = t.get('PlaceName')
        sync = sheet.get('LevelSync')
        enemies = [r for r in qrows if r['role'] == 'enemy']
        ambient, unbound, helpers, dup = collections.OrderedDict(), [], [], []
        used_rows = set()
        lvl_note = collections.Counter()
        for r in enemies:
            lv = levels.get(r['levelRow']) or {}
            key = 'param=%s levelRow=%d' % (r['param'], r['levelRow'])
            nm = (names_all.get(r.get('bnpcNameId') or -1) or {}).get('Column0')
            base = dict(param=r['param'], levelRow=r['levelRow'], bnpcBaseId=r['bnpcBaseId'], wave=r['wave'],
                        position=r['position'], status=r['status'], nameplateCheck=r['nameplateCheck'])
            if r.get('helperLike'):
                helpers.append(dict(base, bnpcNameId=r.get('bnpcNameId'), name=r.get('name'),
                                    rule='helperLike in blk-qb-enemies: excluded from ambient[] and from kill counts (no source makes it a target)'))
                continue
            if r['status'] != 'bound' or not nm or nm != r.get('name'):
                unbound.append(dict(base, candidateNameId=r.get('candidateNameId') or r.get('bnpcNameId'), candidateName=r.get('candidateName') or r.get('name'),
                                    rule='status %s in blk-qb-enemies (or TC text mismatch): never placed; kept for the binding work' % r['status']))
                continue
            if r['levelRow'] in used_rows:
                dup.append(dict(base, bnpcNameId=r['bnpcNameId'], name=nm,
                                rule='same Level row as an earlier param: the loader id m<territory>.<instanceId> would collide; the wave plan below references it'))
                continue
            used_rows.add(r['levelRow'])
            s = sap.get(r['levelRow'])
            if s and isinstance(s.get('level_raw'), int) and s['level_raw'] > 0:
                level, lsrc = s['level_raw'], 'REF Sapphire 3.3 layout level_raw (layout %d)' % r['levelRow']
                summary['levelFromSapphire'] += 1
            else:
                level, lsrc = sync or 1, '改編: QuestBattle.LevelSync %s (no Sapphire level for this Level row)' % sync
                summary['levelFromSync'] += 1
            if s:
                aggro = dict(activeType=(s.get('raw_base_info') or {}).get('activeType', 0), sense=s.get('sense_type_raw') or [0, 0],
                             senseRange=s.get('sense_range_raw') or [0, 0], senseRangeRate=s.get('sense_range_rate_raw') or 0.0,
                             senseTerritoryRange=s.get('sense_territory_range_raw') or 0)
                asrc = 'REF Sapphire 3.3 raw sense fields (kept as is)'
                summary['aggroFromSapphire'] += 1
                pop, wander = s.get('pop_interval_seconds_in_sapphire') or 0, s.get('wandering_range_raw') or 0
            else:
                aggro = dict(activeType=0, sense=[1, 0], senseRange=[60, 0], senseRangeRate=0.0, senseTerritoryRange=0)
                asrc = '改編: no Sapphire row; vision 60 m so the placement engages when its wave is released'
                summary['aggroAdapted'] += 1
                pop, wander = 0, 0
            first = next((x for x in aggro['sense'] if x in (1, 2)), 0)
            passive = aggro['activeType'] == 1 or first == 0
            if passive:
                summary['passiveBySenseRule'] += 1
            gk = '%d.qb%d.%d.%d' % (tt, q, r['bnpcNameId'], r['bnpcBaseId'])
            g = ambient.setdefault(gk, dict(groupKey=gk,
                                           bnpcBase=dict(value=r['bnpcBaseId'], source='tc_sheet:Level.Object', tier='client_sheet', rowInTcSheet=True),
                                           bnpcName=dict(id=dict(value=r['bnpcNameId'], source='blk-qb-enemies (%s)' % r['matchLevel'], tier='REF-observation + client_sheet'),
                                                         tcName=dict(value=nm, source='tc_sheet:BNpcName', tier='client_sheet')),
                                           levelRange=dict(value=None, source='see points[].level', tier='mixed'),
                                           count=0, layers=['QuestBattle %d' % q], points=[],
                                           hp=dict(value=None, source='see x_encounter', tier='OPEN',
                                                   note='no HP observation row is shaped for the loader here; HP per placement is in x_encounter (loader falls back to its level rule)'),
                                           x_qb=dict(questBattleId=q, evidenceTier=r['evidenceTier'], nameplateCheck='OPEN')))
            g['points'].append(dict(instanceId=r['levelRow'], position=r['position'], rotationRad=round(lv.get('Yaw', 0.0), 4), level=level,
                                    levelSource=lsrc, layer='QuestBattle %d %s' % (q, r['param']), param=r['param'], wave=r['wave'],
                                    wanderingRangeRaw=wander, popIntervalRaw=pop, aggroRaw=aggro, aggroSource=asrc,
                                    loaderAggroReading='passive (loader maps only sense 1/2)' if passive else ('vision' if first == 1 else 'hearing'),
                                    sourceRow='TC Level %d' % r['levelRow']))
            g['count'] += 1
            lvl_note[level] += 1
        for g in ambient.values():
            ls = [p['level'] for p in g['points']]
            g['levelRange']['value'] = [min(ls), max(ls)]
        # ---- waves / packs
        waves = collections.OrderedDict()
        for g in ambient.values():
            for p in g['points']:
                waves.setdefault(str(p['wave']), []).append(dict(spawnId='m%d.%d' % (tt, p['instanceId']), param=p['param'], levelRow=p['instanceId'],
                                                                   bnpcNameId=g['bnpcName']['id']['value'], name=g['bnpcName']['tcName']['value'],
                                                                   position=p['position'], level=p['level']))
        for d in dup:
            waves.setdefault(str(d['wave']), []).append(dict(spawnId='m%d.%d' % (tt, d['levelRow']), param=d['param'], levelRow=d['levelRow'],
                                                              bnpcNameId=d['bnpcNameId'], name=d['name'], position=d['position'], reuseOfLevelRow=True))

        def wkey(k):
            return (2, 0, k) if k == 'boss' else ((0, int(k), '') if k.isdigit() else (1, 0, k))
        order = sorted(waves, key=wkey)
        sp = SAP.get(q)
        sap_by_row = {}
        if sp:
            for e in sp['events']:
                if e.get('levelRow'):
                    sap_by_row[e['levelRow']] = e
        sap_boss_rows = {e['levelRow'] for e in (sp or {}).get('events', []) if e.get('param') and 'BOSS' in e['param'] and e.get('bnpcType') == 'Enemy'}
        nonhelper = [r for r in enemies if not r.get('helperLike')]
        boss_rows, boss_rule = [], {}
        for r in nonhelper:
            if r['wave'] == 'boss' or 'BOSS' in r['param'].upper():
                boss_rows.append(r); boss_rule[id(r)] = 'INFERRED: TC param name contains BOSS / blk-qb-enemies wave boss'
            elif r['levelRow'] in sap_boss_rows:
                boss_rows.append(r); boss_rule[id(r)] = 'REF: the Sapphire script names this Level row INIT_POP_BOSS'
        if not boss_rows and len(nonhelper) == 1:
            boss_rows = nonhelper; boss_rule[id(nonhelper[0])] = 'INFERRED: the only non-helper enemy of the battle'
        boss_rows_pre = boss_rows
        trash, wave_plan = [], []
        allm = [m for k in order for m in waves[k]]
        if sp and any(sap_by_row.get(m['levelRow']) for m in allm):
            # REF: regroup by the Sapphire spawn site (duty start first, then onUpdate conditions in script line order)
            grp = collections.OrderedDict()
            def site(m):
                e = sap_by_row.get(m['levelRow'])
                if not e:
                    return (9, 0, 'notSpawnedBySapphire')
                return (0, e['line'], 'onDutyCommence') if e['function'] == 'onDutyCommence' else (1, e['triggerLine'] or e['line'], e['trigger'])
            for m in sorted(allm, key=site):
                grp.setdefault(site(m), []).append(m)
            waves = collections.OrderedDict()
            sites = {}
            for s_, mem in grp.items():
                k = 'sapphire.%s' % ('start' if s_[0] == 0 else ('L%d' % s_[1] if s_[0] == 1 else 'unspawned'))
                waves.setdefault(k, []).extend(mem)
                sites[k] = s_
            order = list(waves)
        else:
            sites = {}
        for i, k in enumerate(order, 1):
            mem = waves[k]
            cen = [round(sum(m['position'][j] for m in mem) / len(mem), 3) for j in range(3)]
            s_ = sites.get(k)
            if s_ and s_[0] == 0:
                trig, tev = 'duty start', 'REF Sapphire %s:%d (onDutyCommence)' % (sp['file'], s_[1])
            elif s_ and s_[0] == 1:
                trig, tev = 'when %s' % s_[2], 'REF Sapphire %s:%d (onUpdate condition)' % (sp['file'], s_[1])
            elif s_:
                trig, tev = 'OPEN', 'OPEN: these Level rows are QuestBattle params but the Sapphire script never spawns them'
            else:
                trig = 'duty start' if i == 1 else 'previous wave defeated'
                tev = '改編 (wave key from blk-qb-enemies `wave`, i.e. the param naming; original order and triggers OPEN)'
            if s_ and s_[0] == 0:
                ts = dict(kind='dutyStart')
            elif s_ and s_[0] == 1:
                ts = structured(s_[2])
                if ts['kind'] == 'allEnemiesDefeated':
                    ts['afterWave'] = i - 1
                trig = {'bossHpPercentAtOrBelow': 'boss HP <= %s%%' % ts.get('value'), 'allEnemiesDefeated': 'all spawned enemies defeated (after wave %s)' % ts.get('afterWave')}.get(ts['kind'], trig)
            elif s_:
                ts = dict(kind='OPEN')
            else:
                ts = dict(kind='dutyStart') if i == 1 else dict(kind='previousWaveDefeated', afterWave=i - 1)
            wave_plan.append(dict(order=i, waveKey=k, trigger=trig, triggerStructured=ts, triggerRaw=s_[2] if s_ and s_[0] == 1 else None,
                                  triggerEvidence=tev, members=[m['spawnId'] for m in mem]))
            mem = [m for m in mem if m['levelRow'] not in {b['levelRow'] for b in boss_rows_pre}]
            if mem:
                cen = [round(sum(m['position'][j] for m in mem) / len(mem), 3) for j in range(3)]
                trash.append(dict(packId='qb%d.wave.%s' % (q, k), waveKey=k, centroid=cen,
                                  radiusM=round(max(math.dist(cen, m['position']) for m in mem), 2), members=mem,
                                  evidence='positions MEASURED (TC Level rows); grouping ' + ('REF Sapphire spawn site' if sites else 'by param wave key INFERRED')))
        # ---- bosses
        def_actions = []
        for p in params[q]:
            s = p['symbol']
            if 'ACTION' not in s or not isinstance(p['value'], int) or p['value'] <= 0 or p['value'] not in actions:
                continue
            c = cand.get((q, p['slot']))
            cls = c['lexical_classification'] if c else 'not in the v4 candidate CSV'
            arow = actions[p['value']]
            player_row = (arow.get('ClassJob') not in (None, -1)) or bool(arow.get('IsPlayerAction'))
            nameless = not arow.get('Name')
            skip = any(x in s for x in ACTION_SKIP) or (c and c['pc_action_name_is_player_scope_candidate_not_enemy_skill'] == 'True') or player_row or nameless
            def_actions.append(dict(slot=p['slot'], symbol=s, actionId=p['value'], tcName=actions[p['value']].get('Name') or None,
                                    classification=cls, usableAsEnemyAbility=not skip, actionClassJob=arow.get('ClassJob'), excludedBecause=None if not skip else ('empty TC Action name (cannot be shown)' if nameless else 'player/class Action row (ClassJob %s): probably an ally or player action, INFERRED' % arow.get('ClassJob') if player_row else 'script/cutscene/trigger symbol or player-scope CSV flag'),
                                    label='MEASURED (TC QuestBattle %d param slot %d) + Action row; owner/schedule/probability OPEN in every local source' % (q, p['slot'])))
        bosses = []
        for r in boss_rows:
            if r.get('helperLike'):
                continue
            nm = (names_all.get(r.get('bnpcNameId') or -1) or {}).get('Column0')
            bound = r['status'] == 'bound' and nm and nm == r.get('name')
            pt = next((p for g in ambient.values() for p in g['points'] if p['instanceId'] == r['levelRow']), None)
            level = pt['level'] if pt else (sync or None)
            obs = mappy.get((tt, r['bnpcBaseId'], r.get('bnpcNameId'))) if bound else None
            if obs:
                hpv = sorted({o.get('max_hp_observed_raw') for o in obs if o.get('max_hp_observed_raw')})
                hp = dict(value=hpv[-1] if hpv else None, distinctObserved=hpv, rows=len(obs), source='mappy_actor_observations (REF-observation, international, build unknown)',
                          evidence='REF')
                summary['bossHpRef'] += 1
            else:
                fb = hp_by_level.get(level) if level else None
                hp = dict(value=None, evidence='OPEN',
                          checked=['mappy_actor_observations.jsonl.gz (territory %d, base %d, name %s): 0 rows' % (tt, r['bnpcBaseId'], r.get('bnpcNameId')),
                                   'stats_monster_hp_observations_community.jsonl.gz: same Mappy snapshot, 0 rows for QB territories',
                                   'Sapphire script hpLiteral values: comments say "find real val" -> not an HP source'],
                          fallback=dict(value=fb, rule='改編 fallback: data/original-client/monster-hp-v3.json maxHpByLevel[%s] (field observation_cluster table, rank x1); boss rank OPEN' % level))
                summary['bossHpOpen'] += 1
            abil = []
            for x in (MS['mobs'].get(str(r.get('bnpcNameId'))) or {}).get('actions', []) if bound else []:
                if x.get('bases') and r['bnpcBaseId'] not in x['bases']:
                    continue
                abil.append(act(x['actionId'], 'data/original-client/monster-skills.json mobs[%s]' % r['bnpcNameId'],
                                'INFERRED (community join by BNpcName: %s)' % (x.get('label') or '')[:160], 'INFERRED'))
                summary['abilitiesMonsterSkills'] += 1
            single_boss = len([b for b in boss_rows if not b.get('helperLike')]) == 1
            for d in def_actions:
                if d['usableAsEnemyAbility'] and single_boss:
                    abil.append(act(d['actionId'], 'TC QuestBattle %d param %s (slot %d)' % (q, d['symbol'], d['slot']),
                                    'OPEN (param names no owner); attached to the only boss as 改編', '改編'))
                    summary['abilitiesDefAction'] += 1
            tl = []
            if sp:
                for e in sp['events']:
                    if e.get('function') == 'onUpdate' and e.get('param') and 'Hp' in (e.get('trigger') or ''):
                        tl.append(dict(kind='spawnAdds', when=structured(e['trigger']), whenRaw=e['trigger'], param=e['param'], levelRow=e['levelRow'], evidence='REF',
                                       source='%s:%d (condition line %s)' % (sp['file'], e['line'], e['triggerLine'])))
                for c in sp['comments']:
                    tl.append(dict(kind='scriptComment', text=c['text'], evidence='REF (comment only; the script does not execute it)',
                                   source='%s:%d' % (sp['file'], c['line'])))
            auto = next((x for x in abil if x.get('castSeconds') == 0 and x.get('castType') == 1 and x.get('recastSeconds') == 0), None)
            hostile = [x['actionId'] for x in abil if x.get('canTargetHostile') or (x.get('castType') not in (None, 0, 1) and (x.get('effectRange') or 0) > 0)]
            fallback = dict(label='改編 fallback', rule='auto-attack on the current target + the hostile-targetable listed abilities whenever their TC recast allows (no original order)',
                            usesActionIds=hostile,
                            notUsed=[dict(actionId=x['actionId'], tcName=x.get('tcName'), why='not hostile-targetable and no area (CanTargetHostile false, CastType 1 or EffectRange 0; MEASURED): buff/summon/self, schedule OPEN') for x in abil if x['actionId'] not in hostile],
                            autoAttack=auto['actionId'] if auto else None,
                            autoAttackRule=('listed ability %d (0 cast, 0 recast)' % auto['actionId']) if auto else
                            '改編: the server\'s generic monster strike (FieldMonsterRules.OriginalFrontStrikeV2 when hp-v3 is on); no original id')
            if tl and any(x['kind'] == 'spawnAdds' for x in tl):
                summary['bossesWithRefTimeline'] += 1
            else:
                summary['bossesFallback'] += 1
            bosses.append(dict(param=r['param'], bossRule=boss_rule.get(id(r)), levelRow=r['levelRow'], spawnId='m%d.%d' % (tt, r['levelRow']), bnpcBaseId=r['bnpcBaseId'],
                               bnpcNameId=r.get('bnpcNameId') if bound else None, tcName=nm if bound else None, bindingStatus=r['status'],
                               candidateName=None if bound else (r.get('candidateName') or r.get('name')), nameplateCheck='OPEN',
                               position=r['position'], level=level, levelSource=pt['levelSource'] if pt else '改編: LevelSync',
                               hp=hp, abilities=abil,
                               abilitiesNote='ability list = community join by BNpcName (INFERRED) + DEF_ACTION params (MEASURED param, owner OPEN); empty means nothing local',
                               timeline=tl, timelineEvidence='REF (Sapphire scripted triggers)' if tl else 'OPEN (no local timeline: Btl Lua declarations cover QB152+ only; BossMod/cactbot have no ARR quest-battle module)',
                               fallback=fallback))
            summary['bosses'] += 1
        attached = {a['actionId'] for b in bosses for a in b['abilities']}
        summary['actionParamsUsableUnattached'] = summary.get('actionParamsUsableUnattached', 0) + sum(1 for d in def_actions if d['usableAsEnemyAbility'] and d['actionId'] not in attached)
        adds = []
        if sp:
            for e in sp['events']:
                if e.get('function') == 'onUpdate' and e.get('param') and e.get('trigger') and 'Hp' in e['trigger']:
                    adds.append(dict(param=e['param'], levelRow=e['levelRow'], when=structured(e['trigger']), whenRaw=e['trigger'], bnpcType=e['bnpcType'],
                                     spawnId='m%d.%d' % (tt, e['levelRow']) if e.get('levelRow') else None,
                                     source='%s:%d' % (sp['file'], e['line']), evidence='REF'))
            summary['sapphireScripted'].append(q)
        win_ref = next((e for e in (sp or {}).get('events', []) if e.get('success')), None)
        objective = (proj or {}).get('objective')
        coffer_checked = ['%s (%d rows scanned): %d rows for territory %d' % (k, n, coffer_hits.get((k, tt), 0), tt) for k, n in coffer_scan.items()]
        coffer_checked.append('TC QuestBattle row %d: columns are params, Quest, TimeLimit, LevelSync, QuestBattleScene (no treasure column)' % q)
        coffer_checked.append('data/original-client/quest-battles/%d.json: no coffer field' % q)
        doc = dict(
            schemaVersion=1, tool=TOOL, generated='2026-12-12', lane='enc-arr-qb',
            territory=dict(territoryType=tt, bg=bg, placeNameId=pnid, placeName=(places.get(pnid) or {}).get('Column0'),
                           source='MEASURED (TC TerritoryType %d + PlaceName)' % tt + ('; arena INFERRED (blk-qb-enemies qb8788Arena)' if q in ARENA else '')),
            status='encounter-script candidate data; default-off; nothing reads this folder; runtime_ready=false; not verified in the client',
            labels=LABELS,
            sources=dict(bindings=dict(path='data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json', sha256=bsha),
                         projectQuestBattle=('data/original-client/quest-battles/%d.json' % q) if proj else None,
                         sheets='named_tables/exd',
                         sapphireLayouts='work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/sapphire_legacy_layouts.jsonl.gz',
                         monsterSkills='data/original-client/monster-skills.json', hpTable='data/original-client/monster-hp-v3.json',
                         sapphireScript=sp['file'] if sp else None),
            ambient=list(ambient.values()),
            separate=dict(unboundEnemies=unbound, helpers=helpers, duplicateLevelRows=dup,
                          allies=[dict(param=r['param'], levelRow=r['levelRow'], role=r['role'], bnpcBaseId=r.get('bnpcBaseId'), status=r['status'],
                                       bnpcNameId=r.get('bnpcNameId'), name=r.get('name'), position=r.get('position'))
                                  for r in qrows if r['role'] != 'enemy']),
            x_encounter=dict(
                questBattleId=q,
                quest=(proj or {}).get('quest') or dict(sheetQuestLink=sheet.get('Quest'), note='no project file; QuestBattle.Quest may be an ArrayEventHandler (polymorphic)'),
                levelSync=dict(value=sync, source='MEASURED TC QuestBattle %d LevelSync' % q),
                timeLimit=dict(value=sheet.get('TimeLimit'), unit='minutes (INFERRED)', source='MEASURED TC QuestBattle %d TimeLimit' % q),
                loaderNotes=['FieldWorld.OriginalSpawns spawns every ambient point at once; the wavePlan needs a wave gate (HOOKS.md)',
                             'the loader respawns placements (Math.Max(5, popIntervalRaw)); quest-battle enemies must not respawn (HOOKS.md)',
                             'aggro: the loader maps only sense 1/2; points marked loaderAggroReading=passive stay passive unless the wave gate aggroes them'],
                wavePlan=wave_plan, trashPacks=trash, bosses=bosses,
                adds=adds, addsEvidence='REF Sapphire scripted HP-threshold spawns' if adds else 'OPEN (no local source names adds or their triggers)',
                actionParams=def_actions,
                winCondition=dict(original=('REF: %s:%d instance.success() when all spawned enemies are defeated (after the last scripted spawn)' % (sp['file'], win_ref['line'])) if win_ref else 'OPEN',
                                  originalStructured=dict(kind='allEnemiesDefeated', afterLastScriptedSpawn=True) if win_ref else dict(kind='OPEN'),
                                  adapted='改編: every ambient enemy of every wave defeated (boss wave last); zero spawned enemies never counts as a win; helpers and unbound rows excluded',
                                  objectiveText=objective, defeat='改編: player KO or time limit -> fail; the quest log does not change'),
                lootCoffers=dict(rows=[], evidence='OPEN: no coffer row found locally (quest-battle rewards come from the Quest row, INFERRED)', checked=coffer_checked),
                counts=dict(ambientGroups=len(ambient), ambientPoints=sum(g['count'] for g in ambient.values()), unbound=len(unbound),
                            helpers=len(helpers), duplicateLevelRows=len(dup), bosses=len(bosses), waves=len(wave_plan))))
        summary['battles'] += 1
        summary['ambientGroups'] += len(ambient)
        summary['ambientPoints'] += sum(g['count'] for g in ambient.values())
        summary['unbound'] += len(unbound)
        summary['helpers'] += len(helpers)
        summary['duplicateLevelRows'] += len(dup)
        fn = out / ('qb-%d.json' % q)
        with open(fn, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write('\n')
        index.append(dict(questBattleId=q, file='qb-%d.json' % q, territoryType=tt, bg=bg, ambientPoints=doc['x_encounter']['counts']['ambientPoints'],
                          bosses=[b['tcName'] or ('(unbound) ' + str(b['candidateName'])) for b in bosses], sapphireScripted=bool(sp)))
    shared = collections.Counter(i['territoryType'] for i in index)
    idx = dict(schema='e28-arr-qb-encounter-index/1', tool=TOOL, lane='enc-arr-qb', summary=summary, battles=index,
               territoriesSharedByBattles={str(k): v for k, v in shared.items() if v > 1},
               sapphireScriptsWithLogic={str(k): v['file'] for k, v in SAP.items()})
    with open(out / 'index.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
