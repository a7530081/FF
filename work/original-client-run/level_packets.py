# Level-scaled PlayerStats, EXP/level-up packet sequence and the THM progression table for the TC 7.3 original client.
#
# Pure functions, Python 3.12 stdlib only. The table lives in data/original-client/thm-progression.json; it is generated
# from the installed TC sheets (read-only) with:   python -B level_packets.py --regen
# (regeneration imports tools/job_audit/local_excel.py lazily; normal use only reads the JSON).
#
# Provenance labels: MEASURED = read from the exe copy work/original-client-study/ffxiv_dx11.exe (RVAs below) or the
# local TC sheets; REFERENCE = public server emulators (Sapphire 620aed1, AGPL-3.0; Kawari d6b7f9b, AGPL-3.0) read for
# behaviour only, code written independently; INFERRED = ours; implementation_choice = a deliberate choice of ours.
#
# Key exe facts (MEASURED, details in the JSON "evidence" block and the stage report):
# - PlayerStats (337) handler 0xa72d60: for every BaseParam row r, idx = BaseParam[r] byte @0x44 (PacketIndex);
#   if idx != -1 then PlayerState(0x2940648).Attribute[r] (+0x198 + 4r, setter 0x9e7f40) = payload u32[idx].
#   Then payload u32[30..35] -> PlayerState +0x180..+0x194 (setter 0x9e7f00, ids 1..6).
# - Client cast time 0x895180 (normal branch 0x895a04..0x895ac8): ParamGrow row = actor level byte +0x1cb (0x8974d0 ->
#   0x7f4010); speed = ActionCategory 2 (spell) ? Attribute[46 SpellSpeed] : 3 (weaponskill) ? Attribute[45 SkillSpeed]
#   : ParamGrow+8; t = Cast100ms*100 * (1000 + 130*(ParamGrow+8 - speed)/ParamGrow+0xc)/1000 * Attribute[47 Haste]/100.
#   ParamGrow+8 = BaseSpeed (EXDSchema), +0xc = LevelModifier. With speed == BaseSpeed[level] the factor is exactly 1000.
# - UpdateClassInfo (126) handler 0xa725f0 -> 0xa724f0 (see update_class_info).
# - ActorControl (921) and ActorControlSelf (522) both reach 0xa73d80; category switch table 0xa811a4.
import json, math, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TABLE_PATH = os.path.join(ROOT, 'data', 'original-client', 'thm-progression.json')

# Packet names as in zone_c.OPS (opcode, payload size): PlayerStats (337, 144), UpdateClassInfo (126, 16),
# ActorControlSelf (522, 32). No new opcodes are needed.
PKT_PLAYER_STATS = 'PlayerStats'
PKT_UPDATE_CLASS_INFO = 'UpdateClassInfo'
PKT_ACS = 'ActorControlSelf'

# ActorControl categories. Names/numbers REFERENCE Sapphire src/common/Network/CommonActorControl.h @620aed1;
# handler behaviour MEASURED in the 0xa811a4 switch.
AC_GAIN_EXP_MSG = 7        # case 0xa741a6: LogMessage 588 (own class) / 589 (other class) with p1 class, p2 exp
AC_CLASSJOB_UPDATE = 9     # case 0xa742ae -> 0x196cd30: local: class level[p1] = p2; actor level byte +0x1cb if class == p1
AC_LEVEL_UP_EFFECT = 10    # case 0xa742cf: p4 != 0 -> PlayerState level and actor +0x1cb = p4; for lv in p3+1..p2: 0x196cda0
AC_UPDATE_UI_EXP = 43      # case 0xa7426b: local: exp[p1] = p2, PlayerState +0x2d4 = p3 (alternative to UpdateClassInfo)

# PlayerStats u32 index -> BaseParam row (MEASURED: BaseParam column @0x44 of the local TC sheet; same order as Kawari).
PACKET_INDEX = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7, 7: 8, 8: 9, 9: 10, 10: 11, 11: 14, 12: 19, 13: 20, 14: 21, 15: 22,
                16: 23, 17: 24, 18: 27, 19: 33, 20: 34, 21: 36, 22: 44, 23: 45, 24: 46, 25: 47, 26: 70, 27: 71, 28: 72, 29: 73}
IDX = {'STR': 0, 'DEX': 1, 'VIT': 2, 'INT': 3, 'MND': 4, 'PIE': 5, 'HP': 6, 'MP': 7, 'TP': 8, 'GP': 9, 'CP': 10, 'Delay': 11,
       'Tenacity': 12, 'AttackPower': 13, 'Defense': 14, 'DirectHit': 15, 'Evasion': 16, 'MagicDefense': 17,
       'CriticalHit': 18, 'AttackMagicPotency': 19, 'HealingMagicPotency': 20, 'ElementalBonus': 21,
       'Determination': 22, 'SkillSpeed': 23, 'SpellSpeed': 24, 'Haste': 25}

_TABLE = None
# E21 original-front-player-stats-v1: the rules host's stat pipeline result (`stats` message: level, class, values incl. gear/food).
# Used by stat_values when its level and class match; HP/MP still come from the caller. Empty = the level-only values below.
STAT_OVERRIDE = {}


def table():
    global _TABLE
    if _TABLE is None:
        with open(TABLE_PATH, encoding='utf-8') as f:
            _TABLE = json.load(f)
    return _TABLE


def _level_row(level):
    t = table()
    lo, hi = t['levelRange']
    if not lo <= level <= hi:
        raise ValueError(f'level {level} outside {lo}..{hi}')
    return t['levels'][level - lo]


def exp_to_next(level):
    """ParamGrow.ExpToNext (column 0, int32 @0) for this level: EXP needed to go from level to level+1 (MEASURED sheet)."""
    return _level_row(level)['expToNext']


def add_exp(level, exp, gained, max_level=50):
    """Apply gained EXP. Returns (new_level, new_exp). At max_level the EXP is held at 0 (implementation_choice;
    Sapphire also reports 0 there)."""
    exp += max(0, int(gained))
    while level < max_level and exp >= exp_to_next(level):
        exp -= exp_to_next(level)
        level += 1
    if level >= max_level:
        level, exp = max_level, 0
    return level, exp


def base_attributes(level, class_job=7, tribe=None):
    """Main attributes STR, DEX, VIT, INT, MND, PIE (ungeared).
    floor(MAIN[level] * ClassJob.Modifier<Attr> / 100) + Tribe.<Attr>  (REFERENCE Sapphire Player::calculateStats @620aed1;
    MAIN from Sapphire CalcStats levelTable, whose SUB/DIV columns equal the local ParamGrow BaseSpeed/LevelModifier for
    1..50). tribe=None adds no racial bonus (implementation_choice); pass the character's Tribe row id to add it."""
    t = table()
    main = _level_row(level)['main']
    if class_job in (31, 32, 33) and os.environ.get('OF_HW_JOBS') == '1':
        import hw_job_view
        mods = hw_job_view.classes()[class_job]['modifiers']
    else:
        mods = t['classJobs'][str(class_job)]['modifiers']
    bonus = t['tribes'][str(tribe)] if tribe is not None else {}
    return {a: math.floor(main * mods[a] / 100) + bonus.get(a, 0) for a in ('STR', 'DEX', 'VIT', 'INT', 'MND', 'PIE')}


def stat_values(level, hp, mp, class_job=7, tribe=None):
    """Named PlayerStats values (dict name -> value). See player_stats for the provenance of each field."""
    row = _level_row(level)
    v = dict.fromkeys(IDX, 0)
    v.update(base_attributes(level, class_job, tribe))
    v['HP'], v['MP'] = int(hp), int(mp)                  # owned by the rules host
    sub = row['baseSpeed']
    for k in ('SkillSpeed', 'SpellSpeed', 'CriticalHit', 'DirectHit', 'Tenacity'):
        v[k] = sub                                         # ParamGrow BaseSpeed (+8): the client's own reference value
    v['Determination'] = row['main']                       # REFERENCE Sapphire: determination = MAIN (not SUB)
    v['AttackPower'] = v['STR']                            # REFERENCE Sapphire (STR unless ROG/ARC/MCH); INFERRED for THM
    v['AttackMagicPotency'] = v['MND'] if class_job == 33 else v['INT']                     # REFERENCE Sapphire
    v['HealingMagicPotency'] = v['MND']                    # REFERENCE Sapphire
    v['Haste'] = 100                                       # REFERENCE Sapphire; MEASURED 0 makes every cast instant
    o = STAT_OVERRIDE
    if o and o.get('level') == level and o.get('classJob') in (None, class_job):
        for name, val in (o.get('values') or {}).items():
            # speeds stay at BaseSpeed: the client derives its own cast time from them and the rules' GCD does not read gear speed (gap)
            if name in IDX and name not in ('HP', 'MP', 'Haste', 'SkillSpeed', 'SpellSpeed'):
                v[name] = int(val)
    return v


def player_stats(level, hp, mp, class_job=7, tribe=None):
    """PlayerStats (opcode 337) payload, 144 bytes = 36 x u32.
    Indices 0..29 follow BaseParam.PacketIndex (MEASURED). Indices 30..35 (-> PlayerState +0x180, meaning not verified)
    stay 0 as before. Gear, Delay, Defense, Magic Defense, Elemental Bonus, TP/GP/CP are 0 (gear not modelled)."""
    v = stat_values(level, hp, mp, class_job, tribe)
    arr = [0] * 36
    for name, i in IDX.items():
        arr[i] = int(v[name]) & 0xFFFFFFFF
    return struct.pack('<36I', *arr)


def update_class_info(class_id, level, exp, synced=None, field_0c=0):
    """UpdateClassInfo (opcode 126) payload, 16 bytes. MEASURED handler 0xa724f0, PlayerState 0x2940648:
      u8  @0  class id     -> current ClassJob (+0x7e, 0x9e2090); differs from before -> notify flag 1
      u16 @2  level        -> current level (+0x88, 0x9e7810); differs -> flag 2 -> refresh 0xa50f70
      u16 @4  class level  -> levels[ClassJob.ExpArrayIndex] (+0x8a + 2i, 0x9e7830)   (THM ExpArrayIndex 5)
      u16 @6  synced level -> +0x15c (0x9e2890); 0 = none. Nonzero and below the class level prints LogMessage 618
              (level synced) and sets +0x15e; nonzero -> 0 prints 619 (sync lifted). Default = level, as zone_c does at login.
      u32 @8  exp          -> exp[ExpArrayIndex] (+0xd0 + 4i, 0x9e7c80)
      u32 @12 unknown      -> PlayerState +0x2d4 (also written by ActorControl 43 p3); 0 here.
    Byte @1 is not read. Finally 0xb60ef0 -> 0xb69f70(flags) notifies the UI."""
    if synced is None:
        synced = level
    return struct.pack('<BxHHHII', class_id, level, level, synced, exp, field_0c)


def actor_control_self(cat, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0):
    """ActorControlSelf (522) payload, 32 bytes: u16 cat, pad, p1..p6 u32, pad (same layout as e3_exp.p_acs)."""
    return struct.pack('<HxxIIIIIII', cat, p1, p2, p3, p4, p5, p6, 0)


def exp_gain_packets(class_id, level, exp, gained):
    """EXP gained without a level change: log line + new EXP value."""
    return [(PKT_ACS, actor_control_self(AC_GAIN_EXP_MSG, class_id, gained, 0)),
            (PKT_UPDATE_CLASS_INFO, update_class_info(class_id, level, exp))]


def levelup_packets(class_id, old_level, new_level, exp, hp, mp, gained_exp=0, tribe=None):
    """Packets the front sends (in order) after the rules host credits EXP. exp = EXP within new_level.
    1. ActorControlSelf 7 GainExpMsg (p1 class, p2 gained, p3 0) if gained_exp: LogMessage 588.
       p3 is only passed when p2 != 0; the TC 588 SeString appends "(+<param 4>%)" when that parameter is nonzero,
       so p3 is an EXP bonus percent (INFERRED from the sheet bytes); 0 = no bonus suffix. The 588 text's outer
       condition (anti-addiction 防沉迷 variants) tests a different value, not p3.
    2. UpdateClassInfo: level, class level and synced level = new level, exp. It must come BEFORE step 3: category 10
       re-applies the synced level at 0x196cf16; a stale synced level below the new class level would print
       "level synced" (LogMessage 618) and set the sync flag.
    3. ActorControlSelf 10 LevelUpEffect (p1 class, p2 new, p3 old, p4 new) if new_level > old_level: per level
       LogMessage 590 + effect 0x74 (0x8128b0), and the actor level byte +0x1cb. UpdateClassInfo never writes +0x1cb,
       and the client takes its cast-time ParamGrow row from it, so this step is required, not cosmetic.
    4. PlayerStats for the new level (sub-stats = new BaseSpeed, so the cast factor stays 1000)."""
    out = []
    if gained_exp:
        out.append((PKT_ACS, actor_control_self(AC_GAIN_EXP_MSG, class_id, gained_exp, 0)))
    out.append((PKT_UPDATE_CLASS_INFO, update_class_info(class_id, new_level, exp)))
    if new_level > old_level:
        out.append((PKT_ACS, actor_control_self(AC_LEVEL_UP_EFFECT, class_id, new_level, old_level, new_level)))
    if new_level != old_level:
        out.append((PKT_PLAYER_STATS, player_stats(new_level, hp, mp, class_id, tribe)))
    return out


def client_cast_ms(cast100ms, level, spell_speed=None, haste=100, category=2):
    """The client's cast time in ms for our PlayerStats (mirror of 0x895a6d..0x895ac8, integer arithmetic)."""
    row = _level_row(level)
    sub, div = row['baseSpeed'], row['levelModifier']
    speed = sub if spell_speed is None else spell_speed
    f = 1000 + int(130 * (sub - speed) / div)              # idiv truncates toward zero
    f = max(f, 0)
    return int(int(f * cast100ms * 100 / 1000) * haste / 100)


def thm_actions_by_level(max_level=50, include_role=True):
    """THM-usable actions (Action sheet) sorted by ClassJobLevel, then id."""
    acts = [dict(a) for a in table()['actions'] if a['level'] <= max_level and (include_role or not a['isRoleAction'])]
    return sorted(acts, key=lambda a: (a['level'], a['actionId']))


# lane-jobs: per-class progression tables (data/original-client/progression/<CLASS>.json, generated by
# work/lane-jobs/gen_progression.py; same row shape as the thm-progression.json "actions", plus owner/usableBy/rulesImplemented).
PROGRESSION_DIR = os.path.join(ROOT, 'data', 'original-client', 'progression')
CLASS_OF_JOB = {'PLD': 'GLA', 'MNK': 'PGL', 'WAR': 'MRD', 'DRG': 'LNC', 'BRD': 'ARC', 'WHM': 'CNJ', 'BLM': 'THM', 'SMN': 'ACN',
                'SCH': 'ACN', 'NIN': 'ROG'}
_CLASS_TABLES = {}


def class_progression(abbr):
    """Parsed progression file of a class or job abbreviation (e.g. 'GLA' or 'PLD')."""
    cls = CLASS_OF_JOB.get(abbr, abbr)
    if cls not in _CLASS_TABLES:
        with open(os.path.join(PROGRESSION_DIR, cls + '.json'), encoding='utf-8') as f:
            _CLASS_TABLES[cls] = json.load(f)
    return _CLASS_TABLES[cls]


def actions_by_level(abbr, max_level=50, include_role=True):
    """Actions visible to the class or job abbreviation (Action sheet rows), sorted by level then id. Generalises
    thm_actions_by_level: for 'THM' the class-owned rows equal that function's rows."""
    acts = [a for a in class_progression(abbr)['actions'] if abbr in a['usableBy'] and a['level'] <= max_level
            and (include_role or not a['isRoleAction'])]
    return sorted(acts, key=lambda a: (a['level'], a['actionId']))


# ---------------------------------------------------------------- table generation (local sheets, read-only)
# Sapphire CalcStats levelTable @620aed1 (REFERENCE): MAIN, SUB, DIV for levels 1..50. SUB/DIV are cross-checked against
# the local ParamGrow at generation time; MAIN is accepted only if all 50 rows match.
_SAPPHIRE_MAIN = [20, 21, 22, 24, 26, 27, 29, 31, 33, 35, 36, 38, 41, 44, 46, 49, 52, 54, 57, 60, 63, 67, 71, 74, 78, 81,
                  85, 89, 92, 97, 101, 106, 110, 115, 119, 124, 128, 134, 139, 144, 150, 155, 161, 166, 171, 177, 183,
                  189, 196, 202]
_SAPPHIRE_SUB = [56, 57, 60, 62, 65, 68, 70, 73, 76, 78, 82, 85, 89, 93, 96, 100, 104, 109, 113, 116, 122, 127, 133, 138,
                 144, 150, 155, 162, 168, 173, 181, 188, 194, 202, 209, 215, 223, 229, 236, 244, 253, 263, 272, 283, 292,
                 302, 311, 322, 331, 341]
_EXD = 'D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'


def _regen():
    from pathlib import Path
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
    from local_excel import read_sheet
    exd = Path(_EXD)
    schemas = Path(ROOT) / 'tools' / 'job_audit' / 'schemas'
    pg = read_sheet(exd, 'ParamGrow')                      # no local schema: columns named by EXDSchema order (below)
    pg_names = ['ExpToNext', 'MpModifier', 'BaseSpeed', 'LevelModifier', 'HuntingLogExpReward', 'MonsterNoteSeals',
                'ScaledQuestXP', 'HpModifier', 'ItemLevelSync', 'ProperDungeon', 'ProperGuildOrder', 'CraftingLevel',
                'AdditionalActions', 'ApplyAction', 'QuestExpModifier']
    pg_cols = [dict(c, schemaName=n) for c, n in zip(pg.columns, pg_names)]
    levels = []
    for lv in range(1, 51):
        r = list(pg.rows[lv].values())
        row = {'level': lv, 'expToNext': r[0], 'baseSpeed': r[2], 'levelModifier': r[3], 'main': _SAPPHIRE_MAIN[lv - 1]}
        if not (r[2] == r[3] == _SAPPHIRE_SUB[lv - 1]):
            raise SystemExit(f'Sapphire SUB/DIV disagree with local ParamGrow at level {lv}: {r[2]}/{r[3]}')
        levels.append(row)
    cj = read_sheet(exd, 'ClassJob', row_ids={1, 2, 3, 4, 5, 6, 7, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30})   # charamake: every creatable class and its job
    by_off = lambda row, off: [row[c['name']] for c in cj.columns if c['offset'] == off][0]
    cjs = {}
    for rid, row in cj.rows.items():
        cjs[str(rid)] = {'abbreviation': by_off(row, 4),
                         'modifiers': {'HP': by_off(row, 56), 'MP': by_off(row, 58), 'STR': by_off(row, 60),
                                       'VIT': by_off(row, 62), 'DEX': by_off(row, 64), 'INT': by_off(row, 66),
                                       'MND': by_off(row, 68), 'PIE': by_off(row, 70)},
                         'classJobCategory': by_off(row, 90), 'startingLevel': by_off(row, 101),
                         'expArrayIndex': by_off(row, 104)}
    tr = read_sheet(exd, 'Tribe')
    tribe_off = {'STR': 10, 'VIT': 11, 'DEX': 12, 'INT': 13, 'MND': 14, 'PIE': 15}
    tribes = {str(rid): {a: [row[c['name']] for c in tr.columns if c['offset'] == o][0] for a, o in tribe_off.items()}
              for rid, row in sorted(tr.rows.items()) if rid}
    cc = read_sheet(exd, 'ClassJobCategory', schemas)
    thm_cats = sorted(r for r, v in cc.rows.items() if v.get('THM'))
    act = read_sheet(exd, 'Action', schemas)
    actions = []
    for rid, r in sorted(act.rows.items()):
        if r['IsPvP'] or not r['IsPlayerAction'] or r['ClassJobCategory'] not in thm_cats:
            continue
        if not (1 <= r['ClassJobLevel'] <= 50) or not (r['ClassJob'] == 7 or r['IsRoleAction']):
            continue
        actions.append({'actionId': rid, 'name': r['Name'], 'level': r['ClassJobLevel'], 'cast100ms': r['Cast100ms'],
                        'recast100ms': r['Recast100ms'], 'cooldownGroup': r['CooldownGroup'], 'classJob': r['ClassJob'],
                        'classJobCategory': r['ClassJobCategory'], 'actionCategory': r['ActionCategory'],
                        'isRoleAction': r['IsRoleAction'], 'unlockLink': r['UnlockLink'],
                        'primaryCostType': r['PrimaryCostType'], 'primaryCostValue': r['PrimaryCostValue']})
    fp = lambda s: [{'file': os.path.basename(x['path']), 'bytes': x['bytes'], 'sha256': x['sha256']} for x in s.sources]
    out = {
        'schema': 'thm-progression/1',
        'generatedBy': 'work/original-client-run/level_packets.py --regen (local TC sheets read-only via tools/job_audit/local_excel.py)',
        'levelRange': [1, 50],
        'sources': {
            'sheetsRoot': 'FINAL FANTASY XIV TC/素材提取/named_tables/exd (installed TC export, read-only)',
            'ParamGrow': fp(pg), 'ClassJob': fp(cj), 'Tribe': fp(tr), 'ClassJobCategory': fp(cc), 'Action': fp(act),
            'actionSchema': 'tools/job_audit/schemas/Action.yml (' + (act.adaptation or 'no adaptation') + ')',
            'exe': 'work/original-client-study/ffxiv_dx11.exe (TC 7.3 copy, sha256 D0A0673B...)',
            'reference': [
                {'repo': 'https://github.com/SapphireServer/Sapphire', 'commit': '620aed104d06943b229c1dd2d18e60fd5088d76d',
                 'license': 'AGPL-3.0', 'files': ['src/world/Math/CalcStats.cpp (levelTable MAIN)',
                                                  'src/world/Actor/Player.cpp (calculateStats)',
                                                  'src/world/Manager/PlayerMgr.cpp (onGainExp, onLevelChanged)',
                                                  'src/world/Network/Util/PacketUtil.cpp (sendStatusUpdate, sendBaseParams)',
                                                  'src/common/Network/CommonActorControl.h (categories)'],
                 'use': 'behaviour only; code written independently'},
                {'repo': 'https://github.com/xivdev/EXDSchema', 'commit': 'branch latest (fetched 2026-12-06)',
                 'files': ['ParamGrow.yml'], 'use': 'ParamGrow column names'},
                {'repo': 'https://github.com/redstrate/Kawari', 'commit': 'd6b7f9b72edcf7acac3075f6df2243f71d08f4b3',
                 'license': 'AGPL-3.0', 'files': ['src/ipc/zone/server/player_stats.rs', 'update_class_info.rs'],
                 'use': 'PlayerStats field order (agrees with BaseParam.PacketIndex)'}]},
        'columns': {
            'ParamGrow': [{'col': c['sourceColumn'], 'offset': c['offset'], 'type': c['type'], 'name': c['schemaName']}
                          for c in pg_cols],
            'ParamGrowUse': 'expToNext = ExpToNext (col0 @0); baseSpeed = BaseSpeed (col2 @8, the client cast-time "sub", '
                            'MEASURED read 0x895a6d); levelModifier = LevelModifier (col3 @0xc, the divisor, MEASURED read '
                            '0x895a80). Equal for 1..50, they diverge from 51 (342/366).',
            'ClassJob': 'raw offsets: modifiers HP@56 MP@58 STR@60 VIT@62 DEX@64 INT@66 MND@68 PIE@70 (u16); '
                        'ClassJobCategory@90, StartingLevel@101 (exe reads +0x65 in 0x196cdf8), ExpArrayIndex@104 '
                        '(exe reads +0x68 in 0x9e7859). Names by value check (PLD 140/100/100/110/95/60/100, BLM INT 115).',
            'Tribe': 'STR@10 VIT@11 DEX@12 INT@13 MND@14 PIE@15 (i8), names from tools/territory/npcs/schemas_src/Tribe.yml',
            'Action': 'Cast100ms @0x14 (col37; read by the client cast-time function 0x895268), Recast100ms @0x16 (col39), '
                      'CooldownGroup @0x2e (col40), ClassJobLevel @0x27 (col12; level gate 0x8a0adf/0x8a0b1b), '
                      'ClassJob @0x37 (col10), ClassJobCategory @0x33 (col49), UnlockLink @4 (col48; gate 0x8aac70), '
                      'IsRoleAction bit @0x3b, IsPvP bit @0x3d, IsPlayerAction bit @0x3e.'},
        'tiers': {
            'expToNext/baseSpeed/levelModifier': 'MEASURED (local ParamGrow)',
            'main': 'REFERENCE (Sapphire levelTable MAIN; its SUB/DIV checked equal to local ParamGrow 1..50)',
            'attribute formula': 'REFERENCE (Sapphire calculateStats): floor(MAIN*ClassJob modifier/100) + Tribe bonus',
            'sub-stats at BaseSpeed, Det = MAIN, AMP = INT, HMP = MND, AttackPower = STR, Haste 100': 'REFERENCE (Sapphire); '
                'Tenacity/DirectHit at BaseSpeed INFERRED (Sapphire does not set them)',
            'tribe bonus': 'implementation_choice: applied only when the caller passes the character Tribe row',
            'classJobs/tribes/actions': 'MEASURED (local sheets)'},
        'playerStatsIndex': {str(i): b for i, b in PACKET_INDEX.items()},
        'levels': levels,
        'classJobs': cjs,
        'tribes': tribes,
        'thmClassJobCategories': thm_cats,
        'actions': actions,
    }
    os.makedirs(os.path.dirname(TABLE_PATH), exist_ok=True)
    with open(TABLE_PATH, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('wrote', TABLE_PATH, len(levels), 'levels', len(actions), 'actions')


# ---------------------------------------------------------------- E19 world task 3/4: client unlock gates (Trait.Quest, MountSpeed)
# Client check 0xa4c340 (work/lane-quest-wire/findings.md section 3, MEASURED-STATIC): an id < 0x10000 is an UnlockLink bit (PlayerSetup 0x363, 92 B,
# LSB first; ACS 41 {link, 1} in session), otherwise a quest id tested in the complete list (503 at login, 419 in session). Trait.Quest goes through the
# same check (0x9e7f60). The local TC Trait sheet has 54 rows with a Quest and none below 0x10000 (read 2026-12-08), so trait gates are 503 bits only.
UNLOCK_GATES_PATH = os.path.join(ROOT, 'data', 'original-client', 'travel', 'unlock-gates.json')
_GATES = None


def unlock_gates(path=None):
    global _GATES
    if path is not None or _GATES is None:
        with open(path or UNLOCK_GATES_PATH, encoding='utf-8') as f:
            d = json.load(f)
        if path is not None:
            return d
        _GATES = d
    return _GATES


def trait_quests(class_jobs, level, gates=None):
    """Trait.Quest ids (>= 0x10000) of the given ClassJob rows whose Trait.Level <= level (改編: the trait is granted by level; the quest is marked
    complete in the 503 packet only so the client's trait gate 0x9e7f60 shows it)."""
    cj = {int(c) for c in class_jobs if c}
    return sorted({t['quest'] for t in (gates or unlock_gates())['traits'] if t['classJob'] in cj and t['level'] <= int(level) and t['quest'] >= 0x10000})


def mount_speed_gate(territory, gates=None):
    """TerritoryType.MountSpeed (u8 @+0x38) -> MountSpeed row {quest, link}; None for row 0 / unknown. Both non-zero conditions must hold
    (agent 0xa54980/0xa54c10, MEASURED-STATIC). A 'quest' value below 0x10000 is itself an UnlockLink (same check 0xa4c340)."""
    g = gates or unlock_gates()
    row = g['territoryMountSpeed'].get(str(int(territory)), 0)
    r = g['mountSpeed'].get(str(row)) if row else None
    return dict(r, row=row) if r else None


def build_unlock_gates(out=UNLOCK_GATES_PATH):
    from pathlib import Path
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
    from local_excel import read_sheet
    exd = Path(_EXD)
    tr = read_sheet(exd, 'Trait', Path(ROOT) / 'tools' / 'job_audit' / 'schemas')
    traits = [{'traitId': rid, 'name': r['Name'], 'classJob': r['ClassJob'], 'level': r['Level'], 'quest': r['Quest']}
              for rid, r in sorted(tr.rows.items()) if r['Quest']]
    ms = read_sheet(exd, 'MountSpeed', None)
    mcol = {c['sourceColumn']: c['name'] for c in ms.columns}
    mount_speed = {str(rid): {'quest': r[mcol[0]], 'link': r[mcol[1]], 'column2': r[mcol[2]]} for rid, r in sorted(ms.rows.items()) if rid}
    tt = read_sheet(exd, 'TerritoryType', None)
    tcol = {c['sourceColumn']: c['name'] for c in tt.columns}
    terr = {str(rid): r[tcol[33]] for rid, r in sorted(tt.rows.items()) if r[tcol[33]]}
    doc = {'schema': 'original-client unlock gates v1',
           'builder': 'work/original-client-run/level_packets.py --unlock-gates (local TC sheets read-only via tools/job_audit/local_excel.py)',
           'sources': {'Trait': tr.sources, 'MountSpeed': ms.sources, 'TerritoryType': tt.sources,
                       'traitSchema': 'tools/job_audit/schemas/Trait.yml (Quest = source column 6, ClassJob 3, Level 5)',
                       'mountSpeedColumns': 'source column 0 u32 = Quest (or UnlockLink when < 0x10000), 1 u32 = UnlockLink, 2 u8 = unknown (NOT a speed: '
                                            'values 1..102; never sent as ACS 928 p1)',
                       'territoryColumn': 'TerritoryType source column 33 = MountSpeed (u8 @+0x38; INFERRED name, physical position, e19 findings)'},
           'clientCheck': 'id < 0x10000 -> UnlockLink bit (PlayerSetup 0x363 / ACS 41); else quest-complete bit (503 / 419). MEASURED-STATIC 0xa4c340',
           'traits': traits, 'mountSpeed': mount_speed, 'territoryMountSpeed': terr}
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
    print('wrote', out, len(traits), 'trait quests', len(mount_speed), 'MountSpeed rows', len(terr), 'territories')


if __name__ == '__main__':
    if '--regen' in sys.argv:
        _regen()
    elif '--unlock-gates' in sys.argv:
        build_unlock_gates()
    else:
        for a in thm_actions_by_level(30):
            print(a['level'], a['actionId'], a['cast100ms'], a['recast100ms'], a['cooldownGroup'], a['unlockLink'])
