"""Join spawned BNpcName ids to evidenced monster actions + TC Action sheet facts.

Run:  work/original-client-study/venv/Scripts/python.exe -B work/e24/tools/mobjoin/build_join.py
Reads only (never executes pack scripts): data/, work/lane-mobdata, work/world-evidence-pack tables, TC sheets.
Writes: work/e24/mob-action-join.json, work/e24/mob-action-join.md
Labels: MEASURED-static (read from a local file/sheet), INFERRED (derived / community source), OPEN (no evidence).
"""
import sys, json, glob, gzip, re, collections
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding='utf-8')
import actsheet, local_excel as L

ROOT = Path('D:/Download/remake')
J = lambda p: json.load(open(p, encoding='utf-8'))
PACK = ROOT / 'work/world-evidence-pack'
TABLES = PACK / 'FFXIV_TW_7_3_World_Evidence/tables'
SAP = PACK / 'v2/research_completion/rewards_scripts/sources/Sapphire/data/encounterTimelines/dungeons/sastasha'
KAW = PACK / 'v2/research_completion/combat_stats/repositories/redstrate__Kawari/source/resources/timelines'


def norm(s):
    s = re.sub(r'\(.*?\)', '', s or '')
    return re.sub(r'[^a-z0-9]', '', s.lower())


def jl(name):
    with gzip.open(TABLES / name, 'rt', encoding='utf-8') as f:
        for l in f:
            yield json.loads(l)


# ---------------------------------------------------------------- spawn set (data/ only)
mobs = {}


def mob(nid, tc):
    m = mobs.setdefault(int(nid), dict(bnpcNameId=int(nid), name_tc=tc, name_source='tc_sheet:BNpcName via spawn file tcName (MEASURED-static)',
                                       placements=[]))
    if tc and not m['name_tc']:
        m['name_tc'] = tc
    return m


for p in sorted(glob.glob(str(ROOT / 'data/original-client/spawns/*.json'))):
    if Path(p).name.startswith('_'):
        continue
    j = J(p)
    t = j['territory']
    for g in j['ambient']:
        m = mob(g['bnpcName']['id']['value'], g['bnpcName']['tcName']['value'])
        m['placements'].append(dict(scope='field', territoryType=t['territoryType'], place_tc=t['placeName'],
                                    bnpcBase=g['bnpcBase']['value'], count=g['count'], levelRange=g['levelRange']['value'],
                                    groupKey=g['groupKey'], source=Path(p).relative_to(ROOT).as_posix()))
# Sastasha: duty file monsterGroups (the project's dungeon spawn data) cross-checked against encounters/1036.json
cfc4 = J(ROOT / 'data/original-client/duties/cfc-4.json')
enc1036 = J(ROOT / 'data/original-client/spawns/encounters/1036.json')
inst_by_base = collections.defaultdict(list)
for g in enc1036['ambient']:
    inst_by_base[g['bnpcBase']['value']] += [pt['instanceId'] for pt in g['points']]
for g in cfc4['monsterGroups']:
    pl = g['placement']
    base = int(g['groupKey'].split('.')[-1])
    m = mob(pl['bnpcNameId'], pl['tcName'])
    m['placements'].append(dict(scope='sastasha', territoryType=1036, place_tc=cfc4['duty']['placeName'], bnpcBase=base,
                                count=pl['count'], levelRange=pl['level'], groupKey=g['groupKey'],
                                instanceIds=[pt['instanceId'] for pt in pl['points']],
                                source='data/original-client/duties/cfc-4.json monsterGroups'))
assert sum(g['count'] for g in enc1036['ambient']) == sum(g['placement']['count'] for g in cfc4['monsterGroups'])
sastasha_nameless = enc1036['separate']['ambientWithoutBnpcNameBinding']

# ---------------------------------------------------------------- lookups
fa = J(ROOT / 'work/lane-mobdata/fandom/mob-action-ids.json')['byBNpcNameId']
ge = J(ROOT / 'work/lane-mobdata/ge/mob-actions.json')['byBNpcNameId']
ea_rows = J(ROOT / 'work/lane-mobdata/fandom/enemy-actions.json')['rows']
mobs_arr = {r['bnpcNameId']: r for r in J(ROOT / 'work/lane-mobdata/mobs-arr.json')['rows']}
gar = {x['i']: x['n'] for x in J(ROOT / 'work/lane-mobdata/raw/garland-actions/browse.json')['browse'] if x.get('n')}
ea_by_id = collections.defaultdict(list)
ea_by_user = collections.defaultdict(list)
for r in ea_rows:
    ea_by_id[r['actionId']].append(r)
    for u in r['users'] or []:
        ea_by_user[norm(u)].append(r)

for nid, m in mobs.items():
    en = (fa.get(str(nid)) or {}).get('enName') or (ge.get(str(nid)) or {}).get('enName') or (mobs_arr.get(nid) or {}).get('enName')
    m['name_en'] = en
    m['name_en_source'] = 'lane-mobdata (fandom/GE/Garland); reference only, display uses name_tc'
spawned_ids = set(mobs)
_bn = L.read_sheet(actsheet.R, 'BNpcName', None, row_ids=set(mobs), source_columns={0}).rows
name_mismatch = [(i, m['name_tc'], (_bn.get(i) or {}).get('Column0')) for i, m in mobs.items() if (_bn.get(i) or {}).get('Column0') != m['name_tc']]
assert not name_mismatch, name_mismatch[:5]
NAME_CHECK = 'name_tc equals BNpcName.Column0 (installed TC sheet) for all %d ids' % len(mobs)

# bossmod rows keyed by BNpcName id (pack table; community BossMod, not official)
bossmod = collections.defaultdict(list)
for r in jl('prior_bossmod_explicit_caster_actions.jsonl.gz'):
    if r.get('bnpc_name_id') in spawned_ids:
        bossmod[r['bnpc_name_id']].append(r)

# Sapphire Sastasha timelines
import sap_tl
sap = {}
for f in sorted(glob.glob(str(SAP / '*.json'))):
    sap[Path(f).stem] = sap_tl.summarize(f)

# Kawari timelines keyed by BNpcBase (file suffix = spawn.common.base_id)
kaw = {}
for f in glob.glob(str(KAW / '*.json')):
    stem = Path(f).stem
    if stem == 'Default':
        continue
    kaw[int(stem.rsplit('_', 1)[1])] = (Path(f).name, J(f))

# ---------------------------------------------------------------- collect action ids per mob
class Ev(dict):
    pass


per_mob = {nid: collections.OrderedDict() for nid in mobs}      # nid -> actionId -> record
unadopted = {nid: [] for nid in mobs}
events = {nid: [] for nid in mobs}
conflicts = []


def add(nid, aid, ev, bases=None):
    rec = per_mob[nid].setdefault(aid, dict(action_id=aid, evidence=[], bases=None, conditions=[]))
    rec['evidence'].append(ev)
    if bases is not None:
        rec['bases'] = sorted(set((rec['bases'] or []) + list(bases)))
    return rec


link_mods = collections.defaultdict(set)
for r in jl('bossmod_all_actor_action_links.jsonl.gz'):
    link_mods[r['action_id']].add(r['namespace'].replace('BossMod.', ''))

# 1) fandom (+GE) resolved ids
for nid in mobs:
    ent = fa.get(str(nid))
    if not ent:
        continue
    gm = (ge.get(str(nid)) or {})
    ge_by_name = {a['name']: a for a in (gm.get('actions') or [])}
    for a in ent['actions']:
        g = ge_by_name.get(a['geActionName'], {})
        info = dict(ge_name=a['geActionName'], ge_desc=g.get('desc'), ge_mechanic=g.get('mechanic'), ge_stats=g.get('stats'),
                    ge_status=g.get('status'))
        if a.get('source') == 'ge-page-localActionId' and a.get('actionId') is not None:
            unadopted[nid].append(dict(reason='resolution = GE localActionId only (a BLU player spell id, not an enemy action id; no wiki user row for this mob)',
                                       candidates=a.get('candidates'), action_id=a['actionId'], **info))
            continue
        if a.get('actionId') is None or a['confidence'] not in ('high', 'medium'):
            unadopted[nid].append(dict(reason='fandom resolution ' + a['confidence'] + ('' if a.get('actionId') is None else ' (low)'),
                                       candidates=a.get('candidates'), action_id=a.get('actionId'), **info))
            continue
        ev = dict(source='fandom-wiki(T3) enemy-actions + GE name join -> id', label='INFERRED', confidence=a['confidence'],
                  resolution=a['source'], **info)
        rec = add(nid, a['actionId'], ev)
        if a.get('conflictWithPrior'):
            rec['_conflict'] = dict(prior_id=a['priorActionId'], prior_source=a['priorSource'], prior_is_blu_player_id=bool(a.get('priorIsBluPlayerSpellId')),
                                    ge_name=a['geActionName'], chosen=a['actionId'])
        if a.get('warn'):
            ev['warn'] = a['warn']

# 2) bossmod via pack table (all spawned ids) ; Sastasha boss detail from cfc-4 bossMod comments
cfc4_mech = {}   # (nameId, actionId) -> list of (caster, base, comment, castSec...)
for b in cfc4['bosses']:
    bm = b['bossMod']
    for mech in bm['mechanics']:
        actor = bm['actors'][mech['caster']]
        mm = re.search(r'NameID (\d+)', actor['comment'])
        nid = int(mm.group(1)) if mm else b['bnpcNameId']
        cfc4_mech.setdefault((nid, mech['tcAction']['actionId']), []).append(
            dict(caster=mech['caster'], base=actor['base'], comment=mech['bossModComment'], module=bm['bossModNamespaces'][0].split('.')[-1],
                 url=mech['evidenceUrl']))
for (nid, aid), lst in cfc4_mech.items():
    if nid not in mobs:
        continue
    bases = sorted({x['base'] for x in lst})
    ev = dict(source='BossMod (community, Global; pack bossmod links + cfc-4.json bosses[].bossMod)', label='INFERRED', confidence='medium',
              details=[dict(caster=x['caster'], base=x['base'], bossmod_comment=x['comment'], module=x['module'], url=x['url']) for x in lst])
    rec = add(nid, aid, ev, bases)
    for x in lst:
        rec['conditions'].append('BossMod %s (base %d): %s' % (x['caster'], x['base'], x['comment']))
for nid, rows in bossmod.items():
    for r in rows:
        aid = r['action_id']
        if (nid, aid) in cfc4_mech:
            # the pack's primary_actor_oid is the MODULE's primary actor, not the caster: only the "...Second" module (oid 416)
            # adds its base, and only for actions whose cfc-4 caster is 'Boss' (the module's primary actor)
            rec = per_mob[nid][aid]
            if str(r.get('source_module_class', '')).endswith('Second') and any(x['caster'] == 'Boss' for x in cfc4_mech[(nid, aid)]):
                rec['bases'] = sorted(set((rec['bases'] or []) + [r['primary_actor_oid_candidate']]))
            continue
        if any(k[1] == aid and k[0] != nid for k in cfc4_mech):
            continue    # pack lists adds' casts (Baleen Guard) under the boss module name id; cfc-4 binds the caster to its own name id
        if aid in per_mob[nid] and any(e['source'].startswith('BossMod') for e in per_mob[nid][aid]['evidence']):
            continue
        add(nid, aid, dict(source='BossMod (community) pack prior_bossmod_explicit_caster_actions', label='INFERRED', confidence='medium',
                           namespace=r.get('namespace'), symbol=r.get('source_action_symbol'), caster_oid=r.get('primary_actor_oid_candidate'),
                           note='caster_bnpc_base_identity_verified=false in pack'))
# Chopper/Madison/Denn: the 870 row for non-Boss casters is listed by pack under the module's boss nameId only

# 3) Sapphire Sastasha timelines (castAction schedule, hp triggers, spawns) keyed by layoutId -> base
layout_to_base = {}
for base, ids in inst_by_base.items():
    for i in ids:
        layout_to_base[i] = base
LAYOUT_NOTE = {}
for stem, items in sap.items():
    for it in items:
        lid = it.get('layoutId')
        base = layout_to_base.get(lid)
        it['_base'] = base
nameid_of_base = {}
for nid, m in mobs.items():
    for pl in m['placements']:
        nameid_of_base[pl['bnpcBase']] = nid
sap_bindings = []
for stem, items in sap.items():
    for it in items:
        base = it['_base']
        nid = nameid_of_base.get(base)
        sap_bindings.append(dict(file=stem + '.json', actor=it['actor'], layoutId=it.get('layoutId'), bnpcBase=base, bnpcNameId=nid))
        if nid is None:
            continue
        if it.get('kind') == 'schedule' and it.get('type') == 'castAction':
            aid = it['data']['actionId']
            rec = add(nid, aid, dict(source='Sapphire encounterTimelines/dungeons/sastasha/%s.json (community emulator timeline)' % stem,
                                     label='INFERRED', confidence='medium', actor=it['actor'], layoutId=it['layoutId'],
                                     phase=it['phase'], start_ms=it['start'], target_type=it['data'].get('targetType'),
                                     loop='%s x%s' % tuple(it['loop'])), [base])
            rec['conditions'].append('Sapphire: %s phase, castAction at +%.1f s after combat state 1 (loop %s)' % (it['phase'], it['start'] / 1000, '/'.join(map(str, it['loop']))))
        elif it.get('kind') == 'trigger' and it['cond'] == 'hpPctBetween':
            events[nid].append(dict(type='hp-trigger', condition='hp between %s%% and %s%%' % (it['param']['hpMin'], it['param']['hpMax']),
                                    effect='phase -> %s' % it['to'], bases=[base], source='Sapphire %s.json' % stem, label='INFERRED'))
        elif it.get('kind') == 'onEnter' and it.get('type') == 'bNpcSpawn':
            events[nid].append(dict(type='add-summon', condition='on entering phase "%s" (Madison hp<=50%%)' % it['phase'],
                                    spawn=it['data']['spawnActor'], bases=[base], source='Sapphire Madison2.json (bNpcSpawn)', label='INFERRED'))
        elif it.get('kind') == 'onEnter' and it.get('type') == 'logMessage':
            events[nid].append(dict(type='log-message', condition='phase "%s"' % it['phase'], text=it.get('desc'),
                                    message_id=it['data']['messageId'], bases=[base], source='Sapphire Madison2.json', label='INFERRED'))
        elif it.get('kind') == 'schedule' and it.get('type') == 'idle':
            events[nid].append(dict(type='disengage', condition='phase "%s" (Madison hp<=50%%)' % it['phase'], text=it.get('desc'),
                                    bases=[base], source='Sapphire Madison.json', label='INFERRED'))
# state evidence notes (BossMod state builders), Sastasha only
state_notes = collections.defaultdict(set)
for n in ('prior_encounter_state_evidence.jsonl.gz',):
    for r in jl(n):
        if r.get('territory_type_id') == 1036 and r.get('bnpc_name_id') in mobs:
            state_notes[r['bnpc_name_id']].add('%s %s%s' % (r['call_name'], r.get('call_type_argument') or '', ' [%s]' % list(r['argument_expressions'].values())[0] if r.get('argument_expressions') else ''))
for r in jl('bossmod_all_state_evidence.jsonl.gz'):
    if 'D01Sastasha' in (r.get('namespace') or '') and r.get('state_builder_call', '').startswith('ActivateOnEnter<TrashSpawning'):
        state_notes[1206].add('BossmodReborn: ' + r['state_builder_call'] + ' (Denn module spawns trash)')

# 4) Kawari timelines by BNpcBase
for nid, m in mobs.items():
    for pl in m['placements']:
        base = pl['bnpcBase']
        if base not in kaw:
            continue
        fn, tl = kaw[base]
        for tp in tl.get('timepoints', []):
            d = tp['data']
            if d['type'] == 'action':
                rec = add(nid, d['action_id'], dict(source='Kawari resources/timelines/%s (community emulator)' % fn, label='INFERRED', confidence='medium',
                                                     base=base, time=tp['time'], always_plays=tl['timeline_always_plays']), [base])
                rec['conditions'].append('Kawari timeline: cast at t=%s s of the actor timeline (timeline_always_plays=%s)' % (tp['time'], tl['timeline_always_plays']))
            else:
                events[nid].append(dict(type='timeline-' + d['type'], time=tp['time'], data={k: v for k, v in d.items() if k != 'type'}, comment=tp.get('comment'),
                                        bases=[base], source='Kawari ' + fn, label='INFERRED'))
        if tl.get('autoattack_action_id') not in (0, 870, None):     # 870 is the emulator default (Default.json): not per-mob evidence
            rec = add(nid, tl['autoattack_action_id'], dict(source='Kawari %s autoattack_action_id (non-default)' % fn, label='INFERRED', confidence='medium',
                                                             base=base), [base])
            rec['conditions'].append('auto-attack action of this base per Kawari timeline')
        elif tl.get('autoattack_action_id') == 870:
            events[nid].append(dict(type='note', text='Kawari %s sets autoattack 870 = emulator default, not counted as per-mob evidence' % fn, bases=[base], label='INFERRED'))
        for oc in tl.get('on_death', []) or []:
            events[nid].append(dict(type='timeline-on-death', data=oc, bases=[base], source='Kawari ' + fn, label='INFERRED'))

# 5) unadopted English-name candidates for mobs with no adopted action
for nid, m in mobs.items():
    if per_mob[nid]:
        continue
    en = norm(m.get('name_en'))
    cands = []
    for r in ea_by_user.get(en, []) if en else []:
        cands.append(dict(action_id=r['actionId'], wiki_name=r['name'], tc_name=r['tcActionName'], cast=r['castTime'], aoe=r['aoe'], effect=r['effect']))
    if cands:
        unadopted[nid].append(dict(reason='English-name-only wiki match (enemy names are not unique across content); not adopted', candidates_by_name=cands[:40],
                                   label='INFERRED/low'))

# ---------------------------------------------------------------- TC Action sheet
all_ids = {aid for nid in per_mob for aid in per_mob[nid]}
for nid in per_mob:
    for aid, rec in per_mob[nid].items():
        c = rec.get('_conflict')
        if c and c['prior_id']:
            all_ids.add(c['prior_id'])
sheet = L.read_sheet(actsheet.R, 'Action', actsheet.Path(str(ROOT / 'tools/job_audit/schemas')), row_ids=all_ids)
omens = L.read_sheet(actsheet.R, 'Omen', None, row_ids={r.get('Omen') for r in sheet.rows.values() if r.get('Omen')} | {r.get('OmenAlt') for r in sheet.rows.values() if r.get('OmenAlt')} | {0}).rows
omen_path = lambda i: (omens.get(i) or {}).get('Column0') if i else None
try:
    stat = L.read_sheet(actsheet.R, 'Status', None, row_ids={r['StatusGainSelf'] for r in sheet.rows.values() if r.get('StatusGainSelf')}, source_columns={0}).rows
except Exception as e:      # noqa
    stat = {}

SHAPE = {0: 'none', 1: 'single-target', 2: 'circle (centred on target/self; radius EffectRange)', 3: 'cone (EffectRange length)', 4: 'line (length EffectRange, width XAxisModifier)',
         5: 'circle around self (EffectRange + hitbox)', 6: 'large circle/unavoidable or special', 7: 'ground-targeted circle', 8: 'line (dash/charge)', 10: 'donut', 11: 'cross',
         12: 'rectangle/line', 13: 'cone (wide/angled)'}


def sheet_facts(aid):
    r = sheet.rows.get(aid)
    if not r:
        return None
    ct = r.get('CastType', 0)
    f = dict(tc_name=r.get('Name') or None, cast_sec=round((r.get('Cast100ms') or 0) / 10, 1), recast_sec=round((r.get('Recast100ms') or 0) / 10, 1),
             range_raw=r.get('Range'), range_note='Range -1 = melee/auto range (raw -1 kept); 0 = self-target' if r.get('Range') in (-1, 0) else None,
             effect_range=r.get('EffectRange'), x_axis_modifier=r.get('XAxisModifier'), cast_type_raw=ct, cast_type_shape=SHAPE.get(ct, 'unknown'),
             omen_id=r.get('Omen') or None, omen_alt_id=r.get('OmenAlt') or None, omen_path=omen_path(r.get('Omen')), omen_alt_path=omen_path(r.get('OmenAlt')),
             action_category=r.get('ActionCategory'), attack_type=r.get('AttackType'), aspect=r.get('Aspect'),
             is_player_action=bool(r.get('IsPlayerAction')), class_job_raw=r.get('ClassJob'),
             status_gain_self=({'id': r['StatusGainSelf'], 'tc_name': (stat.get(r['StatusGainSelf']) or {}).get('Column0')} if r.get('StatusGainSelf') else None),
             label_values='MEASURED-static (TC Action.exh/exd + Omen sheet)', label_shape='INFERRED (CastType x wiki aoeShape crosstab, see md)')
    return f


def wiki_row(aid, en):
    rows = ea_by_id.get(aid, [])
    for r in rows:
        if en and norm(en) in {norm(u) for u in r['users'] or []}:
            return r
    return rows[0] if rows else None


def classify(f, wiki, ge_desc):
    ct, cast, er, omen = f['cast_type_raw'], f['cast_sec'], f['effect_range'] or 0, f['omen_id']
    eff = ((wiki or {}).get('effect') or '') + ' ' + (ge_desc or '')
    statuses = (wiki or {}).get('statuses') or []
    if re.search(r'summon', eff, re.I):
        return 'add-summon'
    if ct in (0, 1) and wiki and statuses and not wiki.get('damageType') and not re.search(r'damage', wiki.get('effect') or '', re.I):
        return 'status'
    if ct == 1 or ct == 0:
        return 'auto'
    if ct in (3, 13):
        return 'cone'
    if ct in (4, 8, 12):
        return 'line'
    unavoid = bool(wiki and (wiki.get('aoeShape') and 'unavoidable' in wiki['aoeShape']))
    if er >= 25 or unavoid:
        return 'raidwide'
    return 'aoe-telegraph' if (cast > 0 or omen) else 'aoe-instant'


def damage(ptype, f, scope):
    cast = f['cast_sec']
    borrowed = ' (Sastasha: band BORROWED from the field band; doc has no per-hit dungeon band; sanity: trash pack total about 10-15%/s of tank HP, raidwide 20-40%, tankbuster 30-50%)' if scope == 'sastasha' else ''
    lab = 'implementation_choice' + (' (borrowed band)' if scope == 'sastasha' else '')
    if ptype in ('status', 'add-summon'):
        return dict(scope=scope, pct_of_max_hp=None, label='implementation_choice/OPEN', basis='no damage band in reference doc for status/summon actions')
    if ptype == 'auto' and cast == 0:
        return dict(scope=scope, pct_of_max_hp=5.5, band=[3, 8], label=lab, basis='reference doc: same-level mob auto-attack 3-8% per hit, midpoint' + borrowed)
    if ptype in ('auto', 'cone', 'line', 'aoe-telegraph') and cast > 0:
        return dict(scope=scope, pct_of_max_hp=20, band=[15, 25], label=lab, basis='reference doc: dodgeable cast (orange telegraph) 15-25%, midpoint' + borrowed)
    return dict(scope=scope, pct_of_max_hp=None, label='implementation_choice/OPEN',
                basis='%s with cast %.1fs: doc band covers dodgeable casts (15-25%%) and plain autos only; raidwide/instant AoE not banded' % (ptype, cast))


# ---------------------------------------------------------------- conflict cross-check
def resolve_conflict(nid, aid, c):
    out = _resolve(nid, aid, c)
    out.setdefault('adopted_id', aid)
    return out


def _resolve(nid, aid, c):
    f_w, f_p = sheet_facts(aid), (sheet_facts(c['prior_id']) if c['prior_id'] else None)
    out = dict(mob=nid, name_tc=mobs[nid]['name_tc'], ge_action=c['ge_name'], wiki_id=aid, wiki_tc_name=(f_w or {}).get('tc_name'),
               prior_id=c['prior_id'], prior_source=c['prior_source'], prior_tc_name=(f_p or {}).get('tc_name'),
               wiki_garland_en=gar.get(aid), prior_garland_en=gar.get(c['prior_id']))
    if c['prior_is_blu_player_id'] or (f_p or {}).get('is_player_action'):
        out['outcome'] = 'prior-rejected-player-action'
        out['why'] = 'prior id %s is a player action id (BLU player spell id flag=%s) (Action row IsPlayerAction=%s, ClassJob raw=%s) - a player action, not an enemy action; prior came from GE localActionId' % (
            c['prior_id'], c['prior_is_blu_player_id'], (f_p or {}).get('is_player_action'), (f_p or {}).get('class_job_raw'))
        out['label'] = 'MEASURED-static (prior row is a player action)' if (f_p or {}).get('is_player_action') else 'INFERRED'
        return out
    in_bossmod = {r['action_id'] for r in bossmod.get(nid, [])}
    out['bossmod_modules_by_action_id'] = dict(wiki=sorted(link_mods.get(aid, ())), prior=sorted(link_mods.get(c['prior_id'], ())))
    nm = norm(c['ge_name'])
    w_ok, p_ok = norm(gar.get(aid)) == nm, norm(gar.get(c['prior_id'])) == nm
    out['in_bossmod_ids'] = sorted(in_bossmod)
    keys = ('cast_sec', 'effect_range', 'cast_type_raw', 'omen_id', 'range_raw')
    out['sheet_values'] = dict(wiki={k: (f_w or {}).get(k) for k in keys}, prior={k: (f_p or {}).get(k) for k in keys})
    if aid in in_bossmod and c['prior_id'] not in in_bossmod:
        out['outcome'], out['why'], out['label'] = 'wiki-confirmed', 'pack BossMod links contain the wiki id for this name id, not the prior', 'INFERRED'
    elif c['prior_id'] in in_bossmod and aid not in in_bossmod:
        out['outcome'], out['why'], out['label'] = 'prior-confirmed', 'pack BossMod links contain the prior id, not the wiki id', 'INFERRED'
    elif w_ok and not p_ok:
        out['outcome'], out['why'], out['label'] = 'wiki-name-confirmed', 'Garland EN name of wiki id equals the GE action name; prior id EN name differs (%s); pack BossMod silent' % gar.get(c['prior_id']), 'INFERRED'
    elif p_ok and not w_ok:
        out['outcome'], out['why'], out['label'] = 'prior-name-confirmed', 'Garland EN name of the prior id equals the GE action name; wiki id name differs (%s); pack BossMod silent' % gar.get(aid), 'INFERRED'
    elif link_mods.get(aid) and not link_mods.get(c['prior_id']):
        out['outcome'] = 'wiki-supported-by-bossmod-other-content'
        out['why'] = 'wiki id is used by BossMod module(s) %s (other content: confirms it is an enemy action id used by ARR-era enemies); prior id appears in no BossMod module; pack BossMod has no row for this name id' % sorted(link_mods[aid])[:3]
        out['label'] = 'INFERRED'
    elif link_mods.get(c['prior_id']) and not link_mods.get(aid):
        out['outcome'] = 'prior-supported-by-bossmod-other-content'
        out['why'] = 'prior id is used by BossMod module(s) %s; wiki id appears in none; pack BossMod has no row for this name id' % sorted(link_mods[c['prior_id']])[:3]
        out['label'] = 'OPEN'
    elif f_w and f_p and all(f_w[k] == f_p[k] for k in ('cast_sec', 'effect_range', 'cast_type_raw', 'omen_id', 'range_raw', 'x_axis_modifier')) and f_w['tc_name'] == f_p['tc_name']:
        out['outcome'] = 'same-name-same-sheet-values'
        out['why'] = 'both ids are TC rows with the same name and identical cast/range/effect-range/CastType/Omen values; pack BossMod silent; the choice does not change the values the server needs (which id the client animates may differ: OPEN)'
        out['label'] = 'INFERRED'
    else:
        out['outcome'], out['why'], out['label'] = 'pack-silent', 'pack BossMod links have neither id and EN names do not discriminate (both match or neither)', 'OPEN'
    out['adopted_id'] = aid
    if f_w and f_p and (f_w['cast_sec'] > 0 or f_w['omen_id']) and f_p['cast_sec'] == 0 and not f_p['omen_id']:
        out['observation'] = 'sheet: wiki id is the telegraphed cast (cast %.1fs, omen %s); prior id is a 0-cast row with no omen (likely a variant/effect row, INFERRED). Adopted the wiki id (the one with the cast the client shows).' % (f_w['cast_sec'], f_w['omen_id'])
    return out


# ---------------------------------------------------------------- assemble
type_count = collections.Counter()
for nid, m in sorted(mobs.items()):
    m['placement_count_total'] = sum(p['count'] for p in m['placements'])
    m['scopes'] = sorted({p['scope'] for p in m['placements']})
    m['territories'] = sorted({(p['territoryType'], p['place_tc']) for p in m['placements']})
    m['territories'] = [dict(territoryType=a, place_tc=b) for a, b in m['territories']]
    acts = []
    for aid, rec in per_mob[nid].items():
        f = sheet_facts(aid)
        wiki = wiki_row(aid, m.get('name_en'))
        ge_desc = next((e.get('ge_desc') for e in rec['evidence'] if e.get('ge_desc')), None)
        out = dict(action_id=aid, tc_name=(f or {}).get('tc_name'), sheet=f, evidence=rec['evidence'], conditions=rec['conditions'] or [],
                   applies_to_bases=rec['bases'])
        if f is None:
            out['name_state'] = 'no TC Action row for this id'
            out['proposed_type'] = None
            acts.append(out)
            continue
        if not f['tc_name']:
            out['name_state'] = 'TC Action row present, Name empty (cannot show a name)'
        if wiki:
            out['wiki'] = dict(effect=wiki['effect'], statuses=wiki['statuses'], damageType=wiki['damageType'], aoe=wiki['aoe'], cast=wiki['castTime'],
                               recast=wiki['recast'], interruptible=wiki['interruptible'], castHidden=wiki['castHidden'], blueMageLearnable=wiki['blueMageLearnable'],
                               label='INFERRED (wiki T3 row matched by action id%s)' % ('; users include this mob' if wiki and norm(m.get('name_en')) in {norm(u) for u in wiki['users'] or []} else '; users do NOT include this mob name'))
            out['conditions'] += [] if not wiki['interruptible'] else ['interruptible cast (wiki)']
        for ev in rec['evidence']:
            if ev.get('ge_mechanic'):
                out['conditions'].append('GE mechanic: ' + ev['ge_mechanic'])
        ptype = classify(f, wiki, ge_desc)
        out['proposed_type'] = ptype
        out['proposed_type_label'] = 'INFERRED (rule: CastType/cast/EffectRange/wiki effect text; tankbuster never proposed: no source marks a tank-only hit)'
        status_only = bool(wiki and wiki['statuses'] and not wiki['damageType'] and not re.search(r'damage', wiki.get('effect') or '', re.I))
        out['wiki_status_only'] = status_only
        out['proposed_damage'] = [(dict(scope=s, pct_of_max_hp=None, label='implementation_choice/OPEN', basis='wiki row has statuses and no damage type: no damage proposed') if status_only
                                   else dict(damage(ptype, f, s), label_note='implementation_choice')) for s in m['scopes']]
        type_count[ptype] += 1
        if rec.get('_conflict'):
            cr = resolve_conflict(nid, aid, rec['_conflict'])
            out['conflictWithPrior'] = cr
            conflicts.append(cr)
        acts.append(out)
    m['actions'] = acts
    m['events'] = events[nid]
    m['module_state_notes'] = sorted(state_notes.get(nid, []))
    m['unadopted_actions'] = unadopted[nid]
    m['evidence_status'] = 'evidenced' if acts else 'none'
    g = []
    if not acts:
        g.append('no evidenced action id for this name id in any allowed source (OPEN)')
    if any(u.get('reason', '').startswith('fandom resolution') for u in unadopted[nid]):
        g.append('GE-listed actions not resolved to an id with confidence high/medium (see unadopted_actions)')
    m['gaps'] = g

# Sastasha specific bindings and gaps
sast_gaps = []
for g in sastasha_nameless:
    pass
sast_gaps.append('%d placement points of BNpcBase 1436 have BNpcName id 0 / no TC text (instanceIds %s): no name, no actions' % (
    len(sastasha_nameless), [x['instanceId'] for x in sastasha_nameless]))
madison_bases = {b: [pl for pl in mobs[1382]['placements'] if pl['bnpcBase'] == b] for b in (413, 416, 2281)}
sast_bindings = dict(
    layoutId_to_bnpcBase={str(k): v for k, v in layout_to_base.items() if k in {3988325, 4035056, 4035011, 3978771, 3978770, 3978761, 4064938, 4064937}},
    sapphire_files=sap_bindings and sorted({(b['file'], b['actor'], b['layoutId'], b['bnpcBase'], b['bnpcNameId']) for b in sap_bindings}, key=str),
    note='Sapphire layoutId == LGB instanceId of the placement point; bases bound by data/original-client/spawns/encounters/1036.json points[].instanceId')

# ---------------------------------------------------------------- counts
in_scope = {nid for nid, m in mobs.items()}
cnt = dict(
    spawned_name_ids=len(mobs), field_name_ids=sum(1 for m in mobs.values() if 'field' in m['scopes']), sastasha_name_ids=sum(1 for m in mobs.values() if 'sastasha' in m['scopes']),
    with_evidenced_action=sum(1 for m in mobs.values() if m['actions']), without=sum(1 for m in mobs.values() if not m['actions']),
    field_only_with=sum(1 for m in mobs.values() if m['scopes'] == ['field'] and m['actions']),
    field_only_without=sum(1 for m in mobs.values() if m['scopes'] == ['field'] and not m['actions']),
    sastasha_with=sum(1 for m in mobs.values() if 'sastasha' in m['scopes'] and m['actions']),
    sastasha_without=sum(1 for m in mobs.values() if 'sastasha' in m['scopes'] and not m['actions']),
    action_rows=sum(len(m['actions']) for m in mobs.values()),
    distinct_action_ids=len({a['action_id'] for m in mobs.values() for a in m['actions']}),
    conflicts_spawned=len(conflicts), conflicts_by_outcome=dict(collections.Counter(c['outcome'] for c in conflicts)),
    proposed_type=dict(type_count),
    placement_points_total=sum(m['placement_count_total'] for m in mobs.values()),
    unadopted_mobs_with_name_candidates=sum(1 for m in mobs.values() if not m['actions'] and any('candidates_by_name' in u for u in m['unadopted_actions'])),
    mobs_with_unresolved_ge_actions=sum(1 for m in mobs.values() if any(u.get('reason', '').startswith('fandom resolution') for u in m['unadopted_actions'])),
    unresolved_ge_action_rows=sum(1 for m in mobs.values() for u in m['unadopted_actions'] if u.get('reason', '').startswith('fandom resolution')),
)

# ---------------------------------------------------------------- assertions
for m in mobs.values():
    for a in m['actions']:
        assert a['sheet'] is not None, (m['bnpcNameId'], a['action_id'])
        assert a['tc_name'] or a.get('name_state'), (m['bnpcNameId'], a['action_id'])
        for e in a['evidence']:
            assert e.get('confidence', 'medium') in ('high', 'medium'), e
    assert m['name_tc'], m['bnpcNameId']
# autos only from Default must not count
assert not any(e.get('source', '').endswith('Default.json') for m in mobs.values() for a in m['actions'] for e in a['evidence'])

OUT = dict(schema='e24/mob-action-join/1', generated='2026-12-08', builder='work/e24/tools/mobjoin/build_join.py',
           legend={'MEASURED-static': 'read directly from a local file or the installed TC sheets',
                   'INFERRED': 'derived or from community sources (fandom wiki T3, Gamer Escape, BossMod, Sapphire, Kawari); ids/timing not verified in the TC client',
                   'OPEN': 'no evidence', 'implementation_choice': 'project choice (damage percentages from work/lane-mobdata/monster-damage-reference.md)'},
           scope=dict(field='data/original-client/spawns/*.json ambient[] (17 ARR field zones; the server loads ambient[] only: src/Reimagined.Server/FieldWorld.OriginalSpawns.cs)',
                      sastasha='data/original-client/duties/cfc-4.json monsterGroups (CFC 4, territory 1036), cross-checked with spawns/encounters/1036.json',
                      excluded='FATE, quest, guard, dummy, candidateClusters sections and the other 28 encounter files'),
           castTypeShapeMap={str(k): v for k, v in SHAPE.items()},
           sastasha=dict(bindings=sast_bindings, gaps=sast_gaps, madison_bases={str(k): sum(p['count'] for p in v) for k, v in madison_bases.items()}),
           counts=cnt, name_check=NAME_CHECK, conflicts=conflicts,
           mobs={str(k): v for k, v in sorted(mobs.items())})
json.dump(OUT, open(ROOT / 'work/e24/mob-action-join.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(dict(counts=cnt), sys.stdout, ensure_ascii=False, indent=1)
print()
