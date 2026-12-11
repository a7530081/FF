"""E21 (owner instruction 2026-12-08, research lane answers): original-scale player HP and field damage.

Writes
  data/original-client/level-health.json   rule original-front-player-hp-v2 (player / companion max HP by job and level 1..50)
  data/original-client/monster-hp-v3.json  rule original-front-monster-hp-v4 (observed monster HP x F; attacker output k(L))

Inputs
  work/lane-research/levelmods-akhmorning.csv  T3 Level modifiers 1..50 (MAIN, LevelHP); '?' values used as given
  work/lane-research/answers.md               T3 formula HP = floor(LevelHP*JobHP/100) + floor((VIT-MAIN)*K); K Lv50 11.2 / tank 15.5 (xiv-gear-planner)
  TC ClassJob sheet (read-only): HP mod @56, VIT @62, STR @60, DEX @64, INT @66, MND @68 (T1)
  data/original-client/items/items.json        TC Item DamagePhys/Mag, LevelEquip, ClassJobCategory (T1) for the at-level weapon
  data/original-client/monster-hp-v3.json      E20 table: baseObserved (Mappy modes, observation_cluster), kitFactor, c, g

Choices (labelled in the output):
  - LevelHP at Lv50: csv 1700 (continuous with Lv49 1632); xiv-gear-planner 7.x says 1400. Disagreement recorded.
  - K below 50 is not published: K(L) = K50 * LevelHP(L) / LevelHP(50) (INFERRED shape: HP per VIT point grows with level HP).
  - Naked VIT = floor(MAIN * ClassJob VIT / 100), tribe 0 (Midlander/Wildwood/... VIT +0); gear VIT not counted.
  - Original damage per potency k(L) (T3 structure, Allagan Studies): fATK = floor(75*(AP-MAIN)/MAIN)+100, AP = floor(MAIN*JobMain/100)
    (+ the weapon's main stat), fWD = floor(MAIN*JobAttr/1000) + WD of the best class weapon with LevelEquip <= L; JobAttr 115
    (UNVERIFIED, research), DET/TNC baseline, no trait, no crit/DH. k(L) = fATK/100 * fWD/100 (damage per potency point).
  - Monster HP = round(baseObserved(L) * kitFactor(L) * F(L)) per rank; F(L) (改編, owner 10-20 s target) = c * k(L) / g(L), the factor
    that keeps the E20 at-level kill times (MEASURED 10-20 s). F = 1 would be the original magnitude; that kill time is reported
    (E20 time / F(L)). F < 1 at high levels means k(L) is an underestimate there (no gear main stat, no trait).
Run: python -B work/e21/gen_original_scale.py [--write]
"""
import csv, json, math, os, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
JOBS = {'GLA': 1, 'PGL': 2, 'MRD': 3, 'LNC': 4, 'ARC': 5, 'CNJ': 6, 'THM': 7, 'PLD': 19, 'MNK': 20, 'WAR': 21, 'DRG': 22,
        'BRD': 23, 'WHM': 24, 'BLM': 25, 'ACN': 26, 'SMN': 27, 'SCH': 28, 'ROG': 29, 'NIN': 30}
TANKS = {'GLA', 'MRD', 'PLD', 'WAR'}
MAIN_COL = {'STR': 60, 'DEX': 64, 'INT': 66, 'MND': 68}
MAIN_OF = {'GLA': 'STR', 'PGL': 'STR', 'MRD': 'STR', 'LNC': 'STR', 'PLD': 'STR', 'MNK': 'STR', 'WAR': 'STR', 'DRG': 'STR',
           'ARC': 'DEX', 'BRD': 'DEX', 'ROG': 'DEX', 'NIN': 'DEX', 'THM': 'INT', 'BLM': 'INT', 'ACN': 'INT', 'SMN': 'INT',
           'CNJ': 'MND', 'WHM': 'MND', 'SCH': 'MND'}
BASEPARAM_MAIN = {'STR': 1, 'DEX': 2, 'INT': 4, 'MND': 5}
K50 = {'tank': 15.5, 'other': 11.2}
JOB_ATTR = 115
PLANNER_HP50 = 1400
# xiv-gear-planner xivconstants.ts (T3, 7.x): Lv90 row; validated by the owner's official-guide screenshot (T2) above
REFERENCE_LEVELS = {'90': {'main': 390, 'sub': 400, 'div': 1900, 'levelHp': 3000, 'kTank': 34.6, 'kOther': 24.3,
                           'source': 'xiv-gear-planner xivconstants.ts (T3); test vector: official guide screenshot Lv90 WHM HP 3538 VIT 406 (T2)'},
                    '50': {'main': 202, 'sub': 341, 'div': 341, 'levelHp': 1400, 'kTank': 15.5, 'kOther': 11.2, 'source': 'xiv-gear-planner xivconstants.ts (T3)'}}


def levelmods():
    rows = {}
    with open(ROOT / 'work/lane-research/levelmods-akhmorning.csv', encoding='utf-8') as f:
        for r in csv.reader(l for l in f if not l.startswith('#')):
            if r[0] == 'LV':
                continue
            rows[int(r[0])] = {'MAIN': int(r[2]), 'SUB': int(r[3]), 'DIV': int(r[4]), 'csvHP': int(r[5].rstrip('?')), 'uncertain': r[5].endswith('?')}
    # E21 owner screenshot (official guide, Lv90 WHM HP 3538, VIT 406) reproduces the xiv-gear-planner 7.x family exactly:
    # floor(3000*105/100) + floor((406-390)*24.3) = 3538. That family says LevelHP(50) = 1400; akhmorning's own Lv50 row says 1700,
    # so the csv HP column disagrees with the validated family at the one level both give. Its shape (1..49) is kept and rescaled so
    # Lv50 = 1400 (INFERRED: csv shape, planner anchor). MAIN/SUB/DIV agree with the planner (Lv50 202/341/341) and ParamGrow (T1).
    for L, r in rows.items():
        r['HP'] = round(r['csvHP'] * PLANNER_HP50 / rows[50]['csvHP'])
    return rows


def classjob():
    sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
    from local_excel import read_sheet
    cj = read_sheet(EXD, 'ClassJob', row_ids=set(JOBS.values()))
    off = lambda row, o: int([row[c['name']] for c in cj.columns if c['offset'] == o][0])
    return {j: {'hp': off(cj.rows[i], 56), 'vit': off(cj.rows[i], 62), 'main': off(cj.rows[i], MAIN_COL[MAIN_OF[j]])} for j, i in JOBS.items()}


def weapons():
    d = json.load(open(ROOT / 'data/original-client/items/items.json', encoding='utf-8'))
    cats = {int(k): set(v['jobs']) for k, v in d['classJobCategories'].items()}
    out = {}
    for r in d['rows']:
        if r.get('slots') != [0] or 'cjc' not in r or not (r.get('phys') or r.get('mag')):
            continue
        for j in cats.get(r['cjc'], ()):
            if j in JOBS:
                out.setdefault(j, []).append(r)
    return out


def main():
    lm = levelmods(); cj = classjob(); wp = weapons()
    hp50 = lm[50]['HP']
    table, kTable, wdUsed = {}, {}, {}
    for j, m in cj.items():
        role = 'tank' if j in TANKS else 'other'
        hp, ks, wds = [], [], []
        for L in range(1, 51):
            main_ = lm[L]['MAIN']; K = K50[role] * lm[L]['HP'] / hp50
            vit = math.floor(main_ * m['vit'] / 100)
            hp.append(max(1, math.floor(lm[L]['HP'] * m['hp'] / 100) + math.floor((vit - main_) * K)))
            # planner Lv50 K (11.2 / 15.5) is exact at L = 50 by construction
            mag = MAIN_OF[j] in ('INT', 'MND')
            cand = [w for w in wp.get(j, []) if w.get('lvEquip', 1) <= L]
            best = max(cand, key=lambda w: (w.get('mag') if mag else w.get('phys')) or 0) if cand else None
            wd = ((best.get('mag') if mag else best.get('phys')) or 0) if best else 0
            wmain = sum(v for p, v in (best.get('params') or []) if p == BASEPARAM_MAIN[MAIN_OF[j]]) if best else 0
            ap = math.floor(main_ * m['main'] / 100) + wmain
            # E24 (coordinator after work/lane-dmg-research/findings.txt; xiv-gear-planner xivmath.ts wdMulti / xivconstants.ts T3):
            # fWD uses the job's own ClassJob modifier for its main stat (T1 sheet; THM 105, BLM 115, GLA 95, ...), not a constant 115;
            # fATK slope 75, tank 56 at Lv50 (planner); tank slope below 50 has no source: 75 kept (INFERRED)
            slope = 56 if (j in TANKS and L >= 50) else 75
            fatk = math.floor(slope * (ap - main_) / main_) + 100
            fwd = math.floor(main_ * m['main'] / 1000) + wd
            ks.append(round(fatk / 100 * fwd / 100, 4)); wds.append(wd)
        ks = [max(ks[:i + 1]) for i in range(len(ks))]   # floor steps: a level-up never lowers damage per potency
        table[j] = hp; kTable[j] = ks; wdUsed[j] = wds

    v3p = ROOT / 'data/original-client/monster-hp-v3.json'
    v3 = json.load(open(v3p, encoding='utf-8'))
    c = v3['c']; rows = v3['maxHpByLevel']
    kRef = kTable['THM']
    fs = [c * kRef[i] / rows[i].get('e20g', rows[i]['g']) for i in range(50)]
    F = round(statistics.median(fs), 2)
    prev = 0
    for i, r in enumerate(rows):
        r.setdefault('e20MaxHp', r['maxHp']); r.setdefault('e20g', r['g'])
        r['e20F'] = round(fs[i], 3)
        r['F'] = 1.0      # E21 owner 2026-12-08: "既然有觀測到的數值那就使用吧" - observed HP directly, no 改編 factor
        # 2026-12-08 owner clarification: observed HP as is; the E20 interim kit(L) (1.1 / 1.3 flat-pace factor) is dropped, kept as e20Kit
        r.setdefault('e20Kit', r['kitFactor']); r['kitFactor'] = 1.0
        r['maxHp'] = prev = max(prev, int(round(r['baseObserved'])) or 1)
        r['g'] = kRef[min(i, 49)]
        r['originalMaxHp'] = int(round(r['baseObserved']))
    v3['rule'] = 'original-front-monster-hp-v5'
    v3['tier'] = 'monster HP: observation_cluster (Mappy modes) as is (kit 1, F = 1); attacker output: T3 formula (INFERRED inputs) x player stat pipeline'
    v3['formula'] = ('maxHp(Lm,rank) = round(baseObserved(Lm) * rank); damage by an actor against an enemy with a Level = '
                     'potency damage * g(actor level), g(L) = k_THM(L) original damage per potency (gen_original_scale.py)')
    v3['F'] = 1.0
    v3['Fby'] = {'rule': 'original-front-kill-time-factor-v2', 'tier': 'none: F = 1 (owner 2026-12-08: use the observed HP); e20F keeps the old 改編 factor',
                 'derivation': 'e20F(L) = c_E20 * k(L) / g_E20(L) = the factor that kept the E20 kill times; kill time at F = 1 = E20 time / e20F',
                 'perLevel': [1.0] * len(fs), 'e20PerLevel': [round(x, 2) for x in fs],
                 'originalKillTime': {str(l): round(15 / fs[l - 1], 1) for l in (1, 5, 10, 15, 20, 30, 40, 44, 50)},
                 'originalKillTimeNote': 'seconds at F = 1 for a 15 s E20 kill (observed HP, formula damage, naked + best weapon, no trait); estimate, not measured'}
    v3['e20'] = {'c': c, 'note': 'e20MaxHp/e20g columns keep the E20 values'}
    v3['incomingDamage']['scale'] = 'E21: x actor HealthScale (real HP / 1000 + gear) - original-front-player-hp-v2'
    health = {
        'schema': 'original-client-level-health-v3', 'rule': 'original-front-player-hp-v3',
        'tier': 'T3 formula (validated by the T2 Lv90 screenshot) + T1 ClassJob/Level inputs; LevelHP 1..49 and K below 50 INFERRED; naked, tribe VIT 0',
        'formula': 'maxHp = floor(LevelHP(L) * ClassJob.HP / 100) + floor((floor(MAIN(L) * ClassJob.VIT / 100) - MAIN(L)) * K(L)), '
                   'K(L) = K50 * LevelHP(L) / LevelHP(50), K50 11.2 (15.5 tank)',
        'inputs': {'LevelHP/MAIN': 'work/lane-research/levelmods-akhmorning.csv (T3 akhmorning 7.0; ? values as given)',
                   'K50': 'xiv-gear-planner xivconstants.ts (T3, 7.x)', 'LevelHP anchor': 'xiv-gear-planner Lv50 1400 (validated family, T2 Lv90 screenshot)', 'ClassJob': 'TC sheet @56 HP, @62 VIT (T1)'},
        'disagreement': ('LevelHP(50): akhmorning 1700 vs xiv-gear-planner 1400. The owner\'s official-guide screenshot (Lv90 WHM, HP 3538, VIT 406) '
                         'reproduces the planner family exactly (floor(3000*105/100)+floor((406-390)*24.3)); the planner is used and the akhmorning '
                         'HP column 1..49 is rescaled by 1400/1700 (shape kept). Sources checked: akhmorning levelmods 7.0, xiv-gear-planner '
                         'xivconstants.ts, Allagan 5.0 doc, consolegameswiki Stats/Vitality, local ParamGrow (Col7 is not player HP).'),
        'gearVit': 'maxHp here is naked (tribe 0); the player stat pipeline (PlayerStatPipeline.cs) adds tribe, gear and food VIT',
        'levelHp': [lm[L]['HP'] for L in range(1, 51)],
        'levelHpCsv': [lm[L]['csvHP'] for L in range(1, 51)],
        'levelSub': [lm[L]['SUB'] for L in range(1, 51)],
        'levelDiv': [lm[L]['DIV'] for L in range(1, 51)],
        'referenceLevels': REFERENCE_LEVELS,
        'mpMax': '10000 at every level (ParamGrow MpModifier T1; T3 5.0 fixed MP)',
        'classJobHpModifier': {j: m['hp'] for j, m in cj.items()},
        'classJobVitModifier': {j: m['vit'] for j, m in cj.items()},
        'levels': '1..50', 'maxHp': table,
        'levelMain': [lm[L]['MAIN'] for L in range(1, 51)],
        'hpPerVit': {r: [round(K50[r] * lm[L]['HP'] / hp50, 4) for L in range(1, 51)] for r in K50},
        'tanks': sorted(TANKS),
        'originalDamagePerPotency': {'formula': 'fATK/100 * fWD/100 (see gen_original_scale.py); E24: fWD JobMod = ClassJob main-stat modifier per job (T1), tank fATK slope 56 at Lv50 (T3)', 'jobAttr': JOB_ATTR, 'jobAttrBy': 'classjob-main-modifier', 'k': kTable, 'weaponDamage': wdUsed},
    }
    t = REFERENCE_LEVELS['90']; whm = math.floor(t['levelHp'] * 105 / 100) + math.floor((406 - t['main']) * t['kOther'])
    assert whm == 3538, whm
    print('Lv90 WHM screenshot vector', whm)
    print('HP THM', [table['THM'][l - 1] for l in (1, 6, 10, 20, 30, 44, 50)], 'GLA', [table['GLA'][l - 1] for l in (1, 6, 10, 20, 30, 44, 50)])
    print('k THM', [kRef[l - 1] for l in (1, 6, 10, 20, 30, 44, 50)], 'F per level', [round(fs[l - 1], 1) for l in (1, 6, 10, 20, 30, 44, 50)], 'F', F)
    print('monster HP new', [rows[l - 1]['maxHp'] for l in (1, 6, 10, 20, 30, 44, 50)], 'Stone(140) at L', [round(140 * kRef[l - 1]) for l in (1, 6, 10, 20, 30, 44, 50)])
    if '--write' in sys.argv:
        json.dump(health, open(ROOT / 'data/original-client/level-health.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(v3, open(v3p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('written')


if __name__ == '__main__':
    main()
