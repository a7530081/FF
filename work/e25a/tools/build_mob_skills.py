"""E25-A monster skills runtime data (owner request "monster skills actually implemented").

Input : work/e24/mob-action-join.json (E24 join; TC Action sheet values MEASURED-static, mob<->action evidence INFERRED community T3)
        work/e25a/research/sastasha.json/.md (boss confirmation; BossMod/Sapphire/Kawari REF) -> SASTASHA overrides below
Output: data/original-client/monster-skills.json (read by src/Reimagined.Server/MonsterSkills.cs)

Rules (labels in the output):
- only evidence confidence high/medium; mobs keyed by BNpcName id; optional per-BNpcBase restriction (applies_to_bases).
- shape from TC CastType (1 single, 2 circle at target (range>0) or self, 3/13 cone (angle from Omen path fanNNN, else 90 INFERRED),
  4 line (length EffectRange, width XAxisModifier), 5 circle around self + hitbox). Other CastTypes are skipped (none in the join).
- damage = percent of the target's max HP (work/lane-mobdata/monster-damage-reference.md; implementation_choice): the join's
  proposed midpoint when present, else by type (field auto/instant 5.5, telegraphed 20; status-only casts 0).
- statuses from the wiki effect text ("Inflicts 15s <poison>") mapped to TC Status rows by name (MEASURED-static names,
  mapping INFERRED); monster self-buffs are not modelled (recorded per action as selfStatusOpen).
- auto-attack: CastType 1, cast 0, recast 0 (TC 攻擊 870/871/872) -> isAuto; such rows replace the generic auto id 7.
Run: work/original-client-study/venv/Scripts/python.exe -I -B work/e25a/tools/build_mob_skills.py
"""
import json, re, sys
ROOT = 'D:/Download/remake/'
join = json.load(open(ROOT + 'work/e24/mob-action-join.json', encoding='utf-8'))

# wiki status name -> TC Status row (names read from the TC Status sheet 2026-12-09: 1 石化 2 眩暈 3 睡眠 7 沉默 9 減速 14 加重 15 失明 17 麻痺 18 中毒 28 命中率降低)
STATUS = {'petrification': (1, '石化'), 'stun': (2, '眩暈'), 'sleep': (3, '睡眠'), 'silence': (7, '沉默'), 'slow': (9, '減速'),
          'heavy': (14, '加重'), 'blind': (15, '失明'), 'paralysis': (17, '麻痺'), 'poison': (18, '中毒'), 'accuracy down': (28, '命中率降低')}
SELF = {'haste', 'enfire', 'vulnerability down', 'enaero', 'evasion up', 'blaze spikes', 'physical damage up', 'featherfoot', 'ice spikes',
        "hawk's eye", 'straight shot ready', 'raging strikes', 'stoneskin', 'damage up', 'fight or flight', 'rampart'}
DEFAULT_STATUS_S = {2: 4, 3: 10, 1: 10, 7: 6, 9: 12, 14: 10, 15: 12, 17: 12, 18: 15, 28: 12}   # used only when the wiki gives no duration (implementation_choice)

# Sastasha overrides from work/e25a/research/sastasha.md (REF lines there). hitbox = BossMod radius - TC EffectRange.
SASTASHA = {
    351: dict(hitbox=3.15, firstUse=16.0, pct=20.0, pctBasis='Sapphire player.json potency 100 (REF) -> telegraphed band 15-25 midpoint',
              statusDefault=(17, '麻痺', 15)),
    556: dict(hitbox=2.0, pct=20.0, pctBasis='telegraphed band midpoint; silence per BossMod comment (id INFERRED 7)', addStatus=(7, '沉默', 6)),
    1000: dict(addStatus=(28, '命中率降低', 12), pct=5.5, pctBasis='instant single hit band; accuracy down per BossMod comment (TC 28 by name, INFERRED)'),
    835: dict(pct=10.0, knockback=10.0, pctBasis='instant self circle r8 (TC CastType 2), wiki 10y knockback; band choice 10'),
}
BOSS_EXTRA = {  # actions the sources list for Sastasha bosses but the join lacks (or lacks per base); REF sastasha.md
    1382: [dict(action_id=9, tc_name='先鋒劍', bases=[416], cast=0.0, recast=2.5, ct=1, er=0, xm=0, omen=None, range_raw=3, pct=5.5,
                src='BossMod D012CaptainMadison.cs:15 (REF)'),
           dict(action_id=1000, tc_name='揚沙', bases=[416], cast=0.0, recast=20.0, ct=1, er=0, xm=0, omen=None, range_raw=3, pct=5.5,
                src='BossMod D012CaptainMadison.cs:16 (REF)')],
    1206: [dict(action_id=722, tc_name='精準刺', bases=[417], cast=0.0, recast=6.0, ct=1, er=0, xm=0, omen=None, range_raw=3, pct=5.5, src='BossMod D013 (REF)'),
           dict(action_id=834, tc_name='跳衝刺', bases=[417], cast=0.0, recast=20.0, ct=1, er=0, xm=0, omen=None, range_raw=3, pct=8.0, src='BossMod D013 (REF)'),
           dict(action_id=556, tc_name='水力球', bases=[417], cast=3.5, recast=30.0, ct=3, er=6, xm=0, omen='gl_fan090_1bf', range_raw=0, pct=20.0,
                src='BossMod D013 AOEShapeCone(8,45deg) (REF)')],
}


def shape_of(ct, er, xm, omen, range_raw):
    if ct == 1:
        return dict(shape='single', radius=max(3.0, float(range_raw if range_raw and range_raw > 0 else 3)), origin='target')
    if ct == 2:
        return dict(shape='circle', radius=float(er), origin='target' if (range_raw or 0) > 0 else 'self')
    if ct in (3, 13):
        m = re.search(r'fan(\d{3})', omen or '')
        return dict(shape='cone', radius=float(er), angle=float(m.group(1)) if m else 90.0, angleSource='omen path' if m else 'default 90 (INFERRED)',
                    origin='self', hitboxAdd=True)
    if ct == 4:
        return dict(shape='line', radius=float(er), width=float(xm or 2), origin='self', hitboxAdd=True)
    if ct == 5:
        return dict(shape='circle', radius=float(er), origin='self', hitboxAdd=True)
    return None


def statuses_of(effect):
    out, selfs, open_ = [], [], []
    for secs, name in re.findall(r'(?:(\d+)s )?<([a-z \']+)>', effect or ''):
        if name in STATUS:
            sid, tc = STATUS[name]
            out.append(dict(id=sid, name=tc, seconds=float(secs) if secs else float(DEFAULT_STATUS_S[sid]),
                            secondsSource='wiki effect text (T3)' if secs else 'implementation_choice default'))
        elif name in SELF:
            selfs.append(name)
        elif name not in ('none', 'piercing', 'slashing', 'blunt', 'magic', 'fire', 'water', 'wind', 'earth', 'ice', 'lightning', 'circle', 'cone', 'line'):
            open_.append(name)
    return out, selfs, open_


mobs, counts = {}, dict(mobs=0, actions=0, skipped_low=0, skipped_shape=0, autos=0, telegraphed=0, statuses=0)
for key, m in sorted(join['mobs'].items(), key=lambda kv: int(kv[0])):
    acts = []
    for a in m['actions']:
        conf = {e.get('confidence') for e in a['evidence']}
        if not conf & {'high', 'medium'}:
            counts['skipped_low'] += 1; continue
        s = a['sheet']
        sh = shape_of(s['cast_type_raw'], s['effect_range'] or 0, s['x_axis_modifier'] or 0, s.get('omen_path'), s.get('range_raw'))
        if sh is None:
            counts['skipped_shape'] += 1; continue
        w = a.get('wiki') or {}
        sts, selfs, opn = statuses_of(w.get('effect'))
        pd = [p for p in a.get('proposed_damage') or [] if p.get('pct_of_max_hp') is not None]
        pct = pd[0]['pct_of_max_hp'] if pd else None
        is_auto = s['cast_type_raw'] == 1 and (s['cast_sec'] or 0) == 0 and (s['recast_sec'] or 0) == 0 and not sts
        typ = 'auto' if is_auto else a['proposed_type']
        if pct is None:
            pct = 0.0 if (sts or selfs) and not w.get('damageType') else (20.0 if (s['cast_sec'] or 0) > 0 else 5.5)
            pct_basis = 'status-only (no damage type in wiki): 0' if pct == 0 else 'type band midpoint (monster-damage-reference.md)'
        else:
            pct_basis = pd[0].get('basis', '')
        row = dict(actionId=a['action_id'], name=a['tc_name'], type=typ, isAuto=is_auto, castSeconds=float(s['cast_sec'] or 0),
                   recastSeconds=float(s['recast_sec'] or 0), rangeRaw=s.get('range_raw'), castType=s['cast_type_raw'],
                   effectRange=s['effect_range'], xAxisModifier=s['x_axis_modifier'], omenId=s.get('omen_id'), omenPath=s.get('omen_path'),
                   **sh, pctMaxHp=float(pct), pctLabel='implementation_choice', pctBasis=pct_basis, statuses=sts,
                   selfStatusOpen=selfs, statusOpen=opn, knockback=float((re.search(r'(\d+)y knockback', w.get('effect') or '') or [0, 0])[1]),
                   bases=a.get('applies_to_bases'), confidence=sorted(c for c in conf if c),
                   label='MEASURED-static sheet values; mob<->action INFERRED (' + '; '.join(sorted({e['source'][:60] for e in a['evidence']})) + ')',
                   conditions=a.get('conditions') or [])
        ov = SASTASHA.get(a['action_id']) if 'sastasha' in m.get('scopes', []) else None
        if ov:
            row['hitbox'] = ov.get('hitbox', row.get('hitbox'))
            if 'firstUse' in ov: row['firstUseSeconds'] = ov['firstUse']
            if 'pct' in ov: row['pctMaxHp'] = ov['pct']; row['pctBasis'] = ov['pctBasis']
            if 'knockback' in ov: row['knockback'] = ov['knockback']
            if 'addStatus' in ov and not any(x['id'] == ov['addStatus'][0] for x in row['statuses']):
                i, n, sec = ov['addStatus']; row['statuses'].append(dict(id=i, name=n, seconds=float(sec), secondsSource='implementation_choice (REF BossMod comment, id by name INFERRED)'))
            row['label'] += '; Sastasha override work/e25a/research/sastasha.md'
        acts.append(row)
    for x in BOSS_EXTRA.get(int(key), []):
        if any(r['actionId'] == x['action_id'] and (r['bases'] or []) == x['bases'] for r in acts):
            continue
        acts = [r for r in acts if not (r['actionId'] == x['action_id'])]
        sh = shape_of(x['ct'], x['er'], x['xm'], x['omen'], x['range_raw'])
        row = dict(actionId=x['action_id'], name=x['tc_name'], type='aoe-telegraph' if x['cast'] > 0 else 'instant', isAuto=False,
                   castSeconds=x['cast'], recastSeconds=x['recast'], rangeRaw=x['range_raw'], castType=x['ct'], effectRange=x['er'],
                   xAxisModifier=x['xm'], omenId=None, omenPath=x['omen'], **sh, pctMaxHp=x['pct'], pctLabel='implementation_choice',
                   pctBasis='band midpoint', statuses=[], selfStatusOpen=[], statusOpen=[], knockback=0.0, bases=x['bases'],
                   confidence=['medium'], label='TC Action sheet (MEASURED-static via sastasha.md); use ' + x['src'], conditions=[])
        ov = SASTASHA.get(x['action_id'])
        if ov:
            row['hitbox'] = ov.get('hitbox')
            if 'addStatus' in ov:
                i, n, sec = ov['addStatus']; row['statuses'].append(dict(id=i, name=n, seconds=float(sec), secondsSource='implementation_choice'))
        acts.append(row)
    if not acts:
        continue
    for r in acts:
        counts['actions'] += 1; counts['autos'] += r['isAuto']; counts['telegraphed'] += r['castSeconds'] > 0; counts['statuses'] += len(r['statuses'])
    counts['mobs'] += 1
    mobs[key] = dict(bnpcNameId=int(key), name=m['name_tc'], actions=acts)

doc = dict(schema='original-client-monster-skills-v1', rule='original-front-monster-skills-v1 (implementation_choice)',
           builder='work/e25a/tools/build_mob_skills.py', source='work/e24/mob-action-join.json (E24), work/e25a/research/sastasha.md',
           labels=join['legend'], damageReference='work/lane-mobdata/monster-damage-reference.md (percent of target max HP; implementation_choice)',
           counts=counts, mobs=mobs)
json.dump(doc, open(ROOT + 'data/original-client/monster-skills.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(counts))
