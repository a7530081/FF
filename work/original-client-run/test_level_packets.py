# Self-test for level_packets.py (engineering checks only: sizes, field placement, sheet values, ordering rules derived
# from the exe analysis). It does NOT prove the TC client accepts or displays anything.   python -B test_level_packets.py
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import level_packets as lp

N = [0, 0]


def check(name, cond, detail=''):
    N[1] += 1
    if cond:
        N[0] += 1
    else:
        print('FAIL', name, detail)


def u32s(b):
    return struct.unpack('<36I', b)


# ---------------------------------------------------------------- table
t = lp.table()
check('table: 50 levels', len(t['levels']) == 50 and t['levelRange'] == [1, 50])
check('ParamGrow ExpToNext Lv1..5 = 300,450,630,970,1440', [lp.exp_to_next(l) for l in range(1, 6)] == [300, 450, 630, 970, 1440])
check('ExpToNext Lv30 = 68400, Lv49 = 259000, Lv50 = 421000',
      (lp.exp_to_next(30), lp.exp_to_next(49), lp.exp_to_next(50)) == (68400, 259000, 421000))
check('BaseSpeed == LevelModifier for 1..50, 56 at Lv1, 341 at Lv50',
      all(r['baseSpeed'] == r['levelModifier'] for r in t['levels']) and t['levels'][0]['baseSpeed'] == 56 and t['levels'][49]['baseSpeed'] == 341)
check('EXP curve strictly increasing', all(t['levels'][i]['expToNext'] < t['levels'][i + 1]['expToNext'] for i in range(49)))
check('THM ClassJob modifiers from sheet', t['classJobs']['7']['modifiers'] == {'HP': 100, 'MP': 100, 'STR': 40, 'VIT': 95, 'DEX': 95,
                                                                                 'INT': 105, 'MND': 70, 'PIE': 100})
check('THM ExpArrayIndex 5 (zone_c exp_index), StartingLevel 1', t['classJobs']['7']['expArrayIndex'] == 5 and t['classJobs']['7']['startingLevel'] == 1)
check('Midlander tribe bonus STR+2 DEX-1 INT+3 MND-1', t['tribes']['1'] == {'STR': 2, 'VIT': 0, 'DEX': -1, 'INT': 3, 'MND': -1, 'PIE': 0})
check('JSON records sources with sha256', all(s.get('sha256') for k in ('ParamGrow', 'ClassJob', 'Action') for s in t['sources'][k]))

# ---------------------------------------------------------------- PlayerStats
for lv in (1, 2, 15, 30, 50):
    b = lp.player_stats(lv, 1234, 10000)
    v = u32s(b)
    sub = t['levels'][lv - 1]['baseSpeed']
    check(f'PlayerStats Lv{lv}: 144 bytes', len(b) == 144)
    check(f'PlayerStats Lv{lv}: SpS/SkS/Crit(18)/DH/Ten = BaseSpeed, Haste 100',
          (v[24], v[23], v[18], v[15], v[12], v[25]) == (sub, sub, sub, sub, sub, 100), str(v[:26]))
    check(f'PlayerStats Lv{lv}: hp/mp passed through', (v[6], v[7]) == (1234, 10000))
    check(f'PlayerStats Lv{lv}: index 20 = Healing Magic Potency = MND, 19 = INT', v[20] == v[4] and v[19] == v[3])
    check(f'PlayerStats Lv{lv}: indices 30..35 untouched (0)', v[30:36] == (0,) * 6)
    check(f'client cast factor exactly 1000 at Lv{lv}: Blizzard 2000 ms, Fire II 3000 ms',
          lp.client_cast_ms(20, lv, v[24], v[25]) == 2000 and lp.client_cast_ms(30, lv, v[24], v[25]) == 3000)
v1 = u32s(lp.player_stats(1, 100, 10000))
check('Lv1 attributes floor(20*mod/100): STR 8 DEX 19 VIT 19 INT 21 MND 14 PIE 20, Det 20', v1[:6] == (8, 19, 19, 21, 14, 20) and v1[22] == 20, str(v1[:6]))
v50 = u32s(lp.player_stats(50, 100, 10000, tribe=1))
check('Lv50 Midlander INT floor(202*1.05)+3 = 215', v50[3] == 215)
check('BaseParam mapping: index 18 -> row 27 (Critical Hit), 20 -> row 34, 24 -> 46 SpellSpeed, 25 -> 47 Haste',
      (lp.PACKET_INDEX[18], lp.PACKET_INDEX[20], lp.PACKET_INDEX[24], lp.PACKET_INDEX[25]) == (27, 34, 46, 47)
      and t['playerStatsIndex']['18'] == 27)
check('stale actor level would shorten casts (why category 10 is required): Lv2 stats at Lv1 row < 2000 ms',
      lp.client_cast_ms(20, 1, u32s(lp.player_stats(2, 1, 1))[24]) < 2000)

# ---------------------------------------------------------------- UpdateClassInfo
u = lp.update_class_info(7, 12, 345)
check('UpdateClassInfo 16 bytes, fields @0/@2/@4/@6/@8/@12', len(u) == 16 and struct.unpack('<BxHHHII', u) == (7, 12, 12, 12, 345, 0))
check('UpdateClassInfo synced override', struct.unpack_from('<H', lp.update_class_info(7, 12, 0, synced=0), 6)[0] == 0)
try:
    import zone_c as zc
    check('UpdateClassInfo equals zone_c login builder for exp 0', lp.update_class_info(7, 1, 0) == zc.p_update_class_info(7, 1))
    check('packet names exist in zone_c.OPS with matching sizes',
          zc.OPS['PlayerStats'][:2] == (337, 144) and zc.OPS['UpdateClassInfo'][:2] == (126, 16) and zc.OPS['ActorControlSelf'][:2] == (522, 32))
    import e3_exp as e3
    check('actor_control_self equals e3_exp.p_acs', lp.actor_control_self(10, 7, 3, 2, 3) == e3.p_acs(10, 7, 3, 2, 3))
except ImportError as e:
    check('zone_c / e3_exp importable', False, str(e))

# ---------------------------------------------------------------- EXP / level-up sequence
check('add_exp: 0 + 299 at Lv1 stays Lv1', lp.add_exp(1, 0, 299) == (1, 299))
check('add_exp: 0 + 300 at Lv1 -> Lv2 exp 0', lp.add_exp(1, 0, 300) == (2, 0))
check('add_exp: multi-level 300+450+10', lp.add_exp(1, 0, 760) == (3, 10))
check('add_exp: capped at max level with exp 0', lp.add_exp(49, 0, 10 ** 7) == (50, 0))

seq = lp.levelup_packets(7, 1, 3, 10, 500, 10000, gained_exp=760)
names = [n for n, _ in seq]
check('level-up order: GainExpMsg, UpdateClassInfo, LevelUpEffect, PlayerStats',
      names == ['ActorControlSelf', 'UpdateClassInfo', 'ActorControlSelf', 'PlayerStats'], str(names))
c0 = struct.unpack('<HxxIIIIIII', seq[0][1])
check('GainExpMsg = category 7, p1 class, p2 gained, p3 0', c0[:4] == (7, 7, 760, 0))
check('UpdateClassInfo before category 10 carries new level in @2/@4/@6 and exp',
      struct.unpack('<BxHHHII', seq[1][1]) == (7, 3, 3, 3, 10, 0))
c2 = struct.unpack('<HxxIIIIIII', seq[2][1])
check('LevelUpEffect = category 10 (p1 class, p2 new, p3 old, p4 new)', c2[:5] == (10, 7, 3, 1, 3))
check('PlayerStats for the new level', seq[3][1] == lp.player_stats(3, 500, 10000))
check('all payload sizes match zone_c OPS sizes', all(len(p) == {'ActorControlSelf': 32, 'UpdateClassInfo': 16, 'PlayerStats': 144}[n] for n, p in seq))
seq2 = lp.levelup_packets(7, 5, 5, 99, 1, 1)
check('no level change and no gain: only UpdateClassInfo', [n for n, _ in seq2] == ['UpdateClassInfo'])
check('exp_gain_packets: GainExpMsg + UpdateClassInfo', [n for n, _ in lp.exp_gain_packets(7, 4, 50, 50)] == ['ActorControlSelf', 'UpdateClassInfo'])

# ---------------------------------------------------------------- actions
acts = lp.thm_actions_by_level(30)
by = {a['actionId']: a for a in acts}
check('Blizzard 142 Lv1 cast 20 recast 25 group 58', (by[142]['level'], by[142]['cast100ms'], by[142]['recast100ms'], by[142]['cooldownGroup']) == (1, 20, 25, 58))
check('Fire 141 Lv2, Transpose 149 Lv4 recast 50 group 2, Thunder 144 Lv6 instant',
      by[141]['level'] == 2 and (by[149]['level'], by[149]['recast100ms'], by[149]['cooldownGroup']) == (4, 50, 2) and (by[144]['level'], by[144]['cast100ms']) == (6, 0))
check('Fire II 147 Lv18 cast 30, Blizzard II 25793 Lv12, Thunder II 7447 Lv26', by[147]['level'] == 18 and by[147]['cast100ms'] == 30 and by[25793]['level'] == 12 and by[7447]['level'] == 26)
check('quest-gated: Scathe 156 (Lv15, UnlockLink 65886), Manaward 157 (Lv30, 65889)', by[156]['unlockLink'] == 65886 and by[157]['unlockLink'] == 65889)
check('role actions present (Addle 7560 Lv8, Sleep 25880 Lv10, Lucid 7562 Lv14, Swiftcast 7561 Lv18)',
      all(by[i]['isRoleAction'] for i in (7560, 25880, 7562, 7561)) and by[25880]['level'] == 10)
check('sorted by level and all <= 30', [a['level'] for a in acts] == sorted(a['level'] for a in acts) and max(a['level'] for a in acts) <= 30)
check('no BLM-only (ClassJob 25) or PvP rows', all(a['classJob'] in (7, -1) for a in lp.thm_actions_by_level()))
check('class-only filter drops role actions', all(not a['isRoleAction'] for a in lp.thm_actions_by_level(30, include_role=False)))

print(f'{N[0]}/{N[1]}')
sys.exit(0 if N[0] == N[1] else 1)
