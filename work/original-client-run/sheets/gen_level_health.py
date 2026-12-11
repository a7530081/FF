# E8 (docs/original-client-play.md E8 item 2): data/original-client/level-health.json, the level-scaled max HP the OriginalFront
# host gives field actors (player and recruited companions). Reads the installed TC ClassJob sheet READ-ONLY (HP modifier, raw
# offset 56, the same column level_packets.py reads for THM/BLM). Run: venv python -B sheets/gen_level_health.py
#
# Formula (implementation_choice "original-front-level-hp-v1", NOT a game formula): the project has no level-scaled HP rule
# (CombatWorld.AddActor gives 1000 + gear to everyone) and no verified client formula exists locally (ParamGrow HpModifier @26
# equals the level for 1..49, so the emulator formula that uses it cannot be checked). Anchor: an actor of level L survives
# HITS_TO_DOWN hits of the project's own field monster baseline of the same level (FieldMonsterRules.Damage, field-level-
# baseline-v1: 12 + 6.625 (L-1)), times the TC ClassJob HP modifier / 100 (MEASURED sheet). The rules' floor is 1000 + gear
# (CombatWorld.AddActor; the host only adds a bonus), so levels whose value is below 1000 stay at 1000 (recorded per row).
import json, os, sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
OUT = os.path.join(ROOT, 'data', 'original-client', 'level-health.json')
HITS_TO_DOWN = 10
JOBS = {'GLA': 1, 'PGL': 2, 'MRD': 3, 'LNC': 4, 'ARC': 5, 'CNJ': 6, 'THM': 7, 'PLD': 19, 'MNK': 20, 'WAR': 21, 'DRG': 22,
        'BRD': 23, 'WHM': 24, 'BLM': 25, 'ACN': 26, 'ROG': 29}


def damage(level):
    return round(12 + 6.625 * (max(1, level) - 1))


def main():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
    from local_excel import read_sheet
    cj = read_sheet(EXD, 'ClassJob', row_ids=set(JOBS.values()))
    by_off = lambda row, off: [row[c['name']] for c in cj.columns if c['offset'] == off][0]
    mods = {job: int(by_off(cj.rows[cid], 56)) for job, cid in JOBS.items()}
    table = {job: [max(1000, round(HITS_TO_DOWN * damage(lv) * mods[job] / 100)) for lv in range(1, 51)] for job in JOBS}
    doc = {
        'schema': 'original-client-level-health-v1',
        'rule': 'original-front-level-hp-v1',
        'tier': 'implementation_choice',
        'formula': 'maxHp(L, job) = max(1000, round(%d * (12 + 6.625*(L-1)) * ClassJob[job].HpModifier / 100))' % HITS_TO_DOWN,
        'inputs': {'ClassJob.HpModifier': 'MEASURED installed TC ClassJob sheet, raw offset 56 (u16), read-only',
                   'monsterDamage': 'project field-level-baseline-v1 (FieldMonsterRules.Damage), implementation_choice'},
        'floor': 'CombatWorld.AddActor gives 1000 + gear; the host can only add, so values below 1000 are 1000',
        'mpMax': '10000 at every level (rules ActorState.MaxMana; TC 7.x ParamGrow MpModifier column = 10000 for 1..50, MEASURED)',
        'classJobHpModifier': mods,
        'levels': '1..50',
        'maxHp': table,
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('wrote', OUT, mods, {j: (table[j][23], table[j][34]) for j in ('THM', 'MRD', 'CNJ', 'ARC')})


if __name__ == '__main__':
    main()
