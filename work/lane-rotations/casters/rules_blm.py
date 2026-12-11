# -*- coding: utf-8 -*-
"""THM (Lv1-29) / BLM (Lv30-100) rules. One rule table; bracket builder filters by level.
Rule: (list, lo, hi, action_id, condition, label, note)
list: st | aoe | og (oGCD/weave) | move | open | burst
Labels: T1 = derived from local sheet text; S:<id> = source id in notes.md; INF = extrapolated (see notes.md)
Condition atoms are AND-joined with ' & '; see conditionVocabulary in rotations.json.
IDs: 141 Fire, 142 Blizzard, 144 Thunder, 147 Fire II, 149 Transpose, 152 Fire III, 153 Thunder III, 154 Blizzard III,
155 Aetherial Manipulation, 156 Scathe, 157 Manaward, 158 Manafont, 159 Freeze, 162 Flare, 3573 Ley Lines,
3576 Blizzard IV, 3577 Fire IV, 7419 Between the Lines, 7420 Thunder IV, 7421 Triplecast, 7422 Foul, 7447 Thunder II,
16505 Despair, 16506 Umbral Soul, 16507 Xenoglossy, 25793 Blizzard II, 25794 High Fire II, 25795 High Blizzard II,
25796 Amplifier, 25797 Paradox, 36986 High Thunder, 36987 High Thunder II, 36988 Retrace, 36989 Flare Star,
7560 Addle, 7561 Swiftcast, 7562 Lucid Dreaming, 7559 Surecast, 25880 Sleep
"""
R = []
def r(lst, lo, hi, aid, cond, lab, note=''):
    R.append(dict(l=lst, lo=lo, hi=hi, id=aid, c=cond, lab=lab, n=note))

FULL = 'mp>=9600'   # BMR AlmostMaxMP (0.96 x 10000) used as "MP refilled"

# ---------------- THM Lv1-3: Blizzard (Lv1), Fire (Lv2). One stack, no Transpose.
r('st', 1, 1, 142, 'true', 'INF', 'Only spell at Lv1. Blizzard from no aspect enters UI1: ice costs 0 in UI, so it can be cast forever.')
r('st', 2, 3, 141, 'gauge:AF>=1 & afford:141', 'T1+S:BAL-LV', 'Fire in AF1: 180 x1.4 = 252, costs 800x2 = 1600 MP.')
r('st', 2, 3, 142, 'gauge:AF>=1 & !afford:141', 'INF', 'Out of MP in AF: Blizzard clears AF (x0.9), the next Blizzard enters UI1 (+2500 MP per ice hit in UI1).')
r('st', 2, 3, 141, 'gauge:AF==0 & gauge:UI==0 & ' + FULL, 'INF', 'No aspect and full MP: Fire (800 MP, enters AF1).')
r('st', 2, 3, 141, 'gauge:UI>=1 & ' + FULL, 'INF', 'UI and full MP: Fire only clears UI (costs 0), a second Fire enters AF1.')
r('st', 2, 3, 142, 'true', 'INF', 'Default: Blizzard (refill via UI1 hits).')
# ---------------- THM Lv4-19: Transpose (oGCD, 5 s) swaps AF1<->UI1
r('st', 4, 19, 141, 'gauge:AF>=1 & afford:141', 'T1+S:BAL-SUB35', 'Fire spam until MP is low (Balance Sub-35).')
r('og', 4, 34, 149, 'gauge:AF>=1 & !afford:141 & cd_ready:149 & can_weave', 'T1+S:BAL-SUB35', 'AF out of MP: Transpose to UI1, then Blizzard until MP full.')
r('st', 4, 34, 142, 'gauge:UI>=1 & mp<9600', 'T1+S:BAL-SUB35', 'Blizzard until MP is full (UI hit restores 2500 at UI1, 5000 at UI2).')
r('og', 4, 34, 149, 'gauge:UI>=1 & mp>=9600 & cd_ready:149 & can_weave', 'T1+S:BAL-SUB35', 'MP full in UI: Transpose to AF1 and cast Fire.')
r('st', 4, 19, 141, 'gauge:UI>=1 & mp>=9600 & !cd_ready:149', 'INF', 'Transpose cooling down: Fire clears UI, next Fire enters AF1.')
r('st', 4, 19, 141, 'gauge:AF==0 & gauge:UI==0 & mp>=9600', 'INF', 'No aspect, full MP.')
r('st', 4, 19, 142, 'gauge:AF>=1 & !afford:141 & !cd_ready:149', 'INF', 'Transpose cooling down: Blizzard clears AF.')
r('st', 4, 19, 142, 'true', 'INF', 'Fallback.')
# Thunder (Lv6) - 100 + 45 DoT; only with Thunderhead (any AF/UI entry or swap)
r('st', 6, 44, 144, 'buff:thunderhead & dot_remaining:thunder<=3 & ttk>=12', 'T1+S:BAL-THU', 'Refresh below 3 s. DoT 45 x 24 s ticks every 3 s; worth it when target lives >= ~12 s.')
r('st', 45, 91, 153, 'buff:thunderhead & dot_remaining:thunder<=3 & ttk>=12', 'T1+S:BAL-THU', 'Thunder III 120 + 50 DoT 27 s (TC sheet).')
r('st', 92, 100, 36986, 'buff:thunderhead & dot_remaining:thunder<=3 & ttk>=12', 'T1+S:BAL-THU', 'High Thunder 150 + 60 DoT 30 s.')
# ---------------- THM Lv20-34: two stacks (Aspect Mastery II). Same loop; AF2 = x1.6, UI2 = +5000 MP.
r('st', 20, 34, 141, 'gauge:AF>=1 & afford:141', 'T1+S:BAL-SUB35', 'Fire until MP low. At AF2 a Fire is 180 x1.6 x1.1(trait Lv20) = 317.')
r('st', 20, 34, 141, 'gauge:UI>=1 & mp>=9600 & !cd_ready:149', 'INF', 'Transpose cooling down.')
r('st', 20, 34, 141, 'gauge:AF==0 & gauge:UI==0 & mp>=9600', 'INF', 'No aspect.')
r('st', 20, 34, 142, 'gauge:AF>=1 & !afford:141 & !cd_ready:149', 'INF', 'Transpose cooling down: Blizzard clears one AF stack.')
r('st', 20, 34, 142, 'true', 'INF', 'Fallback.')
# Scathe (Lv15 Q) 100 pot, 20% double, instant, 800 MP: movement filler
r('move', 15, 100, 156, 'moving & no_instant', 'INF', 'Instant filler while moving when no instant resource is left (MP cost 800). Not part of the loop.')
# ---------------- BLM Lv30-34 (job start): Manafont (Lv30 Q, 120 s): full MP, AF max, Thunderhead
r('og', 30, 100, 158, 'gauge:AF>=1 & !afford:main_fire & cd_ready:158 & can_weave & ttk>=15', 'T1+S:BAL-BASIC', 'Refill instead of a Blizzard phase. 7.x Manafont: full MP + AF3 + Thunderhead (+3 Umbral Hearts at 58, +Paradox at 90 per sheet).')
# ---------------- Lv35+: Fire III (290) / Blizzard III (290, Lv35 Q), Umbral Soul, 3 stacks
r('st', 35, 100, 152, 'gauge:AF>=1 & buff:firestarter', 'S:BAL-LV', 'Firestarter (Lv42, 40% on Fire): free instant Fire III as soon as it is up (Balance leveling: use as they come). For Lv90+ see Paradox rules.')
r('st', 35, 57, 141, 'gauge:AF>=1 & afford:141', 'T1+S:BAL-LV', 'Balance Lv35-59: B3 > B1 > F3 > Fire spam until MP is low.')
r('st', 35, 57, 154, 'gauge:AF>=1 & !afford:141', 'T1+S:BAL-LV', 'End of fire phase: Blizzard III (cast time halved in AF3; swaps to UI3).')
r('st', 35, 57, 142, 'gauge:UI>=1 & mp<9600', 'T1+S:BAL-LV', 'UI3 ice hit restores 10000 MP, so one Blizzard refills (B3 itself does not restore).')
r('st', 35, 57, 152, 'gauge:UI>=1 & mp>=9600', 'T1+S:BAL-LV', 'Fire III from UI3: costs 0, cast halved (1.75 s), enters AF3.')
r('st', 35, 57, 152, 'gauge:AF==0 & gauge:UI==0 & mp>=9600', 'INF', 'No aspect: open with Fire III.')
r('og', 35, 100, 149, 'gauge:AF>=1 & !afford:main_fire & !quest_done:154 & cd_ready:149', 'INF', 'Without the Blizzard III quest, exit AF with Transpose.')
r('st', 35, 57, 154, 'true', 'INF', 'Fallback: Blizzard III (FALLBACK table gives Blizzard 142 if the quest is missing).')
# Lv58-59: Blizzard IV (Lv58 Q) adds 3 Umbral Hearts, Umbral Soul gives 1
r('st', 58, 59, 141, 'gauge:AF>=1 & afford:141', 'T1+S:BAL-LV', 'Hearts remove the AF x2 MP cost for 3 fire casts: ~7 Fire per 10000 MP.')
r('st', 58, 59, 154, 'gauge:AF>=1 & !afford:141', 'T1+S:BAL-LV', '')
r('st', 58, 59, 3576, 'gauge:UI>=1 & (mp<9600 | gauge:UH<3)', 'T1+S:BAL-LV', 'B3 > B4 > F3: Blizzard IV restores MP (UI3) and gives Umbral Hearts x3.')
r('st', 58, 59, 152, 'gauge:UI>=1 & mp>=9600 & gauge:UH>=3', 'T1+S:BAL-LV', '')
r('st', 58, 59, 152, 'gauge:AF==0 & gauge:UI==0 & mp>=9600', 'INF', '')
r('st', 58, 59, 154, 'true', 'INF', '')
# Lv60-71: Fire IV (Lv60 Q): B3 > B4 > F3 > F4 x7
r('st', 60, 100, 3577, 'gauge:AF>=1 & afford:3577 & !gauge:AS>=6', 'T1+S:BAL-LV', 'F4 x7 per 10000 MP before Despair exists (3 x 800 with Hearts + 4 x 1600).')
r('st', 60, 89, 154, 'gauge:AF>=1 & !afford:3577 & !afford:16505', 'T1+S:BAL-LV', '')
r('st', 60, 89, 3576, 'gauge:UI>=1 & (mp<9600 | gauge:UH<3)', 'T1+S:BAL-LV', '')
r('st', 60, 89, 152, 'gauge:UI>=1 & mp>=9600 & gauge:UH>=3', 'T1+S:BAL-LV', '')
r('st', 60, 89, 152, 'gauge:AF==0 & gauge:UI==0 & mp>=9600', 'INF', '')
r('st', 60, 89, 154, 'true', 'INF', '')
# Lv70 Foul (600, cast 2.0, Polyglot every 30 s inside AF/UI). Lv80 Xenoglossy 890 instant, Foul instant.
r('st', 70, 79, 7422, 'gauge:POLY>=1 & !moving', 'S:BAL-LV', 'Polyglot cap 1 at Lv70-79: spend as soon as it is ready (600 vs F4 300 x1.8).')
r('st', 70, 79, 7422, 'gauge:POLY>=1 & moving', 'INF', 'Cast time 2.0 until Lv80; moving needs Swiftcast/Triplecast.')
r('st', 80, 97, 16507, 'gauge:POLY>=2', 'T1+S:BAL-LV', 'Spend at cap (2 at Lv80, 3 at Lv98) so a 30 s Polyglot is not wasted; Xenoglossy 890 instant.')
r('st', 98, 100, 16507, 'gauge:POLY>=3', 'T1+S:BAL-LV', 'Polyglot cap 3 at Lv98.')
r('move', 80, 100, 16507, 'moving & gauge:POLY>=1', 'S:BAL-LV', 'Movement: spend a stored Polyglot (keep one when possible).')
r('move', 70, 79, 7422, 'moving & gauge:POLY>=1 & (buff:swiftcast | buff:triplecast)', 'INF', 'Foul has a 2.0 s cast before Lv80: only usable while moving with a free cast.')
# Lv72 Despair (350, flat any MP >= 800)
r('st', 72, 100, 16505, 'gauge:AF>=1 & !afford:3577 & mp>=800', 'T1+S:BAL-LV', 'Last GCD of the fire phase uses all remaining MP.')
r('st', 72, 89, 154, 'gauge:AF>=1 & !afford:3577 & !afford:16505', 'T1+S:BAL-LV', '')
# Lv90+ Paradox (540, instant) + crystal
r('st', 90, 100, 25797, 'gauge:PARADOX>=1 & gauge:UI>=1 & gauge:UH>=3', 'S:BAL-LV', 'B3 > B4 > Paradox (free in UI) > F3.')
r('st', 90, 100, 25797, 'gauge:PARADOX>=1 & gauge:AF>=1 & !buff:firestarter & afford:25797', 'S:BAL-LV', 'Paradox in AF (after ~3 F4) refreshes Firestarter 100%; do not overwrite an existing proc.')
r('st', 100, 100, 36989, 'gauge:AF>=1 & gauge:AS>=6', 'T1+S:BAL-LV', 'Lv100: Flare Star needs 6 Astral Soul (each F4/Flare adds). Cast before Despair.')
r('st', 100, 100, 16505, 'last_gcd:36989 & mp>=800', 'S:BAL-LV', 'Lv100 order F4 x6 > Flare Star > Despair.')
r('st', 90, 100, 3576, 'gauge:UI>=1 & (mp<9600 | gauge:UH<3)', 'T1+S:BAL-LV', '')
r('st', 90, 100, 152, 'gauge:UI>=1 & mp>=9600 & gauge:UH>=3', 'T1+S:BAL-LV', 'Prefer the Firestarter proc version (instant) if up: same action id 152.')
r('st', 90, 100, 152, 'gauge:AF==0 & gauge:UI==0 & mp>=9600', 'INF', '')
r('st', 90, 100, 154, 'gauge:AF>=1 & !afford:3577 & !afford:16505', 'T1+S:BAL-LV', 'B3 after Despair: cast halved in AF3. Paradox crystal lights on AF3->UI.')
r('st', 90, 100, 154, 'true', 'INF', 'Fallback.')
# ---------------- AoE (3+ targets)
r('aoe', 12, 17, 25793, 'true', 'S:BAL-AOE+INF', 'Blizzard II 80/target, 3.0 s cast (0 MP in UI). No Fire II before Lv18, so the AoE loop stays in UI1 (no swap).')
r('aoe', 18, 34, 147, 'gauge:AF>=1 & afford:147', 'S:BAL-AOE', 'Balance AoE 12-35: Blizzard II until MP full > Transpose > Fire II x3 > Transpose.')
r('og', 18, 34, 149, 'gauge:AF>=1 & !afford:147 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-AOE', 'AoE loop: Transpose after Fire II x3.')
r('aoe', 18, 34, 25793, 'gauge:UI>=1 & mp<9600', 'S:BAL-AOE', '')
r('og', 18, 34, 149, 'gauge:UI>=1 & mp>=9600 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-AOE', '')
r('aoe', 18, 34, 147, 'gauge:UI>=1 & mp>=9600 & !cd_ready:149', 'INF', 'Transpose cooling down.')
r('aoe', 18, 34, 25793, 'true', 'INF', '')
r('aoe', 35, 39, 147, 'gauge:AF>=1 & afford:147', 'S:BAL-LV', 'Balance 35-40: Blizzard II x2 > Fire II x4 (no Transpose).')
r('aoe', 35, 39, 25793, 'gauge:AF>=1 & !afford:147', 'S:BAL-LV', '')
r('aoe', 35, 39, 25793, 'gauge:UI>=1 & mp<9600', 'S:BAL-LV', '')
r('aoe', 35, 39, 147, 'true', 'S:BAL-LV', '')
r('aoe', 40, 49, 159, 'gauge:UI>=1', 'S:BAL-LV', 'Balance 40-49: spam Freeze (120/target, 1000 MP, UI only, ice restore applies).')
r('aoe', 40, 49, 147, 'gauge:AF>=1 & afford:147', 'S:BAL-LV', 'Only to refresh Thunder II: Transpose > Fire II x3 > Transpose.')
r('og', 40, 49, 149, 'gauge:AF>=1 & !buff:thunderhead & !dot_remaining:thunder<=3 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-LV', 'Back to UI once Thunder II is refreshed.')
r('og', 40, 49, 149, 'gauge:UI>=1 & !buff:thunderhead & dot_remaining:thunder<=3 & cd_ready:149 & targets>=3 & ttk>=12 & can_weave', 'S:BAL-LV', 'Balance 40-49: Transpose > Fire II x3 > Transpose to refresh Thunder II (a swap grants Thunderhead).')
r('aoe', 40, 49, 25793, 'true', 'INF', 'No aspect: Blizzard II to enter UI.')
r('aoe', 50, 57, 159, 'gauge:UI>=1 & mp<9600', 'S:BAL-LV', 'Balance 50-57: Freeze x2 > Transpose > Fire II > Flare > Transpose.')
r('og', 50, 57, 149, 'gauge:UI>=1 & mp>=9600 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-LV', '')
r('aoe', 50, 57, 147, 'gauge:AF>=1 & gauge:AF<2 & afford:147', 'S:BAL-LV', 'Fire II to reach AF2 before Flare (Flare 240 x AF multiplier, uses all MP).')
r('aoe', 50, 57, 162, 'gauge:AF>=1 & mp>=800', 'S:BAL-LV', '')
r('og', 50, 57, 149, 'gauge:AF>=1 & mp<800 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-LV', '')
r('aoe', 50, 57, 25793, 'true', 'INF', '')
r('aoe', 58, 81, 159, 'gauge:UI>=1 & (mp<9600 | gauge:UH<3)', 'S:BAL-LV', 'Balance 58-99: Freeze > Foul/Thunder II/Freeze > Transpose > Flare x2 > Transpose. Freeze gives 3 Umbral Hearts.')
r('og', 58, 100, 149, 'gauge:UI>=1 & mp>=9600 & gauge:UH>=3 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-LV', 'AoE loop swap.')
r('aoe', 58, 81, 162, 'gauge:AF>=1 & mp>=800', 'S:BAL-LV', 'Flare x2: UH makes the first Flare cost 2/3 of remaining MP.')
r('og', 58, 100, 149, 'gauge:AF>=1 & mp<800 & cd_ready:149 & targets>=3 & can_weave', 'S:BAL-LV', 'AoE loop swap back after Flare x2.')
r('aoe', 58, 81, 25793, 'true', 'INF', '')
r('aoe', 82, 100, 159, 'gauge:UI>=1 & (mp<9600 | gauge:UH<3)', 'S:BAL-LV', '')
r('aoe', 100, 100, 36989, 'gauge:AF>=1 & gauge:AS>=6', 'S:BAL-LV', 'Lv100: Freeze > Foul/High Thunder II > Transpose > Flare x2 > Flare Star > Transpose.')
r('aoe', 82, 100, 162, 'gauge:AF>=1 & mp>=800', 'S:BAL-LV', '')
r('aoe', 82, 100, 25795, 'true', 'INF', 'Transpose cooling down: High Blizzard II as UI-entry filler (High Fire II 25794 for AF).')
# AoE fillers: Polyglot (Foul AoE 600 w/ 25% falloff / Xenoglossy single)
r('aoe', 70, 100, 7422, 'gauge:POLY>=1 & (moving | gauge:POLY>=2)', 'S:BAL-LV', 'Foul is the AoE Polyglot spender (600, -25% falloff); Balance uses it as filler and for movement.')
# AoE thunder
r('aoe', 26, 63, 7447, 'buff:thunderhead & dot_remaining:thunder<=3 & ttk>=12', 'T1+S:BAL-LV', 'Thunder II 60 + 30 DoT.')
r('aoe', 64, 91, 7420, 'buff:thunderhead & dot_remaining:thunder<=3 & ttk>=12', 'T1+S:BAL-LV', 'Thunder IV 80 + 35 DoT.')
r('aoe', 92, 100, 36987, 'buff:thunderhead & dot_remaining:thunder<=3 & ttk>=12', 'T1+S:BAL-LV', 'High Thunder II 100 + 40 DoT.')
# ---------------- oGCD / role / burst
r('og', 52, 100, 3573, 'cd_ready:3573 & !moving & ttk>=20 & gauge:AF>=1 & can_weave', 'S:FORUM+S:BAL-BASIC', 'Ley Lines (-15% cast/recast circle, 20 s, 2 charges in-circle uses). Place at the start of a fire phase; not when the party cannot stand still (forum: healers dislike it).')
r('og', 62, 100, 7419, 'buff:ley_lines & !in_ley_circle & will_hardcast', 'INF', 'Between the Lines: hop into the circle before a hard cast (needs the circle; <= 1 s of travel).')
r('og', 66, 100, 7421, 'cd_ready:7421 & moving & !buff:swiftcast', 'S:FORUM', 'Triplecast: movement or instant Transpose-swap chains (forum standard-kai). Hold one charge for movement.')
r('og', 66, 100, 7421, 'cd_ready:7421 & buff:ley_lines & gauge:AF>=1 & ttk>=15', 'S:FORUM', 'In-circle burst alignment.')
r('og', 86, 100, 25796, 'cd_ready:25796 & gauge:POLY<poly_cap', 'T1+S:BAL-BASIC', 'Amplifier (120 s): gives a Polyglot stack; use whenever Polyglot is below cap.')
r('og', 96, 100, 36988, 'buff:ley_lines & in_ley_circle & !can_cast_in_circle', 'INF', 'Retrace: re-place the circle where the party stands (inherits remaining time).')
r('og', 35, 100, 16506, 'gauge:AF==0 & gauge:UI>=1 & !in_combat', 'S:BAL-LV', 'Umbral Soul in downtime: max UI, full MP, +1 Umbral Heart (58+).')
r('og', 18, 100, 7561, 'cd_ready:7561 & moving & !buff:triplecast & will_hardcast', 'INF', 'Swiftcast for movement; also for Transpose-then-B3 swaps at Lv>=90.')
r('og', 14, 100, 7562, 'gauge:UI>=1 & mp<6000 & in_combat', 'S:FORUM', 'Lucid Dreaming only helps in UI (no MP regen in AF). Low value in BLM; automate only when MP is the limit.')
r('og', 8, 100, 7560, 'target.casting_big_magic & cd_ready:7560', 'INF', 'Addle (-10% magic) against telegraphed magic hits. Dungeon/party only.')
r('og', 44, 100, 7559, 'self.casting_hard & incoming.knockback', 'INF', 'Surecast against knockback/draw-in during a hard cast.')
r('og', 30, 100, 157, 'hp_pct<=60 & cd_ready:157', 'INF', 'Manaward (30% max HP shield).')
r('og', 50, 100, 155, 'ley_circle.out_of_position | needs_gap_close', 'INF', 'Aetherial Manipulation / Between the Lines are positioning tools, not damage.')

# ---------------- priorities (lower = earlier); 'true' fallbacks are forced to 90 in build.py
_P = {}
for _i in (144, 153, 36986, 7447, 7420, 36987): _P[_i] = 10
for _r in R:
    if _r['l'] in ('st', 'aoe'):
        if _r['id'] in (144, 153, 36986, 7447, 7420, 36987): _r['p'] = 10
        elif _r['id'] == 16507 and 'POLY>=2' in _r['c'] or _r['id'] == 16507 and 'POLY>=3' in _r['c']: _r['p'] = 12
        elif _r['id'] == 152 and 'firestarter' in _r['c']: _r['p'] = 20
        elif _r['id'] == 36989: _r['p'] = 22
        elif _r['id'] == 16505 and 'last_gcd' in _r['c']: _r['p'] = 24
        elif _r['id'] == 25797: _r['p'] = 30
        elif _r['id'] == 7422: _r['p'] = 40

# ---------------- extras: (jobs, lo, hi, key, value)
X = []
def x(lo, hi, key, val): X.append(('THM BLM', lo, hi, key, val))
x(1, 19, 'resources', {'AF': 'max 1 stack (Aspect Mastery Lv1): fire +40%, fire MP x2, no natural MP regen, ice MP 0, ice potency -10%',
                       'UI': 'max 1 stack: ice MP 0, each ice hit in UI restores +2500 MP, fire MP 0, fire potency -10%',
                       'timers': 'none: AF/UI are permanent in the 7.x client (sheet: 持續時間：永久)', 'MP_max': 10000})
x(20, 34, 'resources', {'AF': 'max 2 stacks (Aspect Mastery II Lv20): AF2 fire +60%, ice -20%', 'UI': 'max 2 stacks: UI2 ice hit restores +5000 MP, fire -20%', 'rule': 'Fire/Blizzard I/II add one stack per hit'})
x(35, 100, 'resources', {'AF': 'max 3 stacks (Aspect Mastery III Lv35): AF3 fire +80%, ice -30%, ice cast time halved; Fire III sets AF3',
                         'UI': 'max 3 stacks: UI3 ice hit restores +10000 MP, fire -30%, fire cast time halved; Blizzard III sets UI3'})
x(6, 100, 'resources', {'Thunderhead': 'granted when entering AF/UI from none and when swapping AF<->UI; required to cast Thunder (consumed). TC sheet says permanent (Balance 7.4 says 30 s: disagreement, sheet wins)'})
x(1, 34, 'kit_notes', ['Weaving: Fire/Blizzard cast 2.0 s on a 2.5 s GCD leave 0.5 s of slack: Transpose/Swiftcast/Manafont are used inline right after the cast ends (clip <= 0.1 s accepted, INF); Fire II/Blizzard II 3.0 s leave none.'])
x(35, 100, 'kit_notes', ['Weaving: casts shorter than the 2.5 s GCD (Fire/Blizzard/Fire IV/Blizzard IV/Despair/Flare/Flare Star 2.0 s) leave 0.5 s of slack; Fire III/Blizzard III from UI3/AF3 (1.75 s) leave 0.75 s = one oGCD; 3.5 s hard casts leave none. Hard-casting weave only after the cast completes (can_weave).'])
x(42, 100, 'resources', {'Firestarter': 'trait Lv42: 40% on Fire I -> next Fire III free and instant; permanent in TC text'})
x(56, 100, 'resources', {'Enochian': 'Lv56 trait: +5% damage while in AF/UI (10% Lv70, 15% Lv78, 22% Lv86, 27% Lv96)'})
x(58, 100, 'resources', {'UH': 'Umbral Hearts 0-3: granted by Blizzard IV (Freeze at Lv40 gives them from Lv58), Umbral Soul (1), Manafont; each heart removes the AF x2 MP cost of one fire spell; Flare spends all hearts for 2/3 MP cost'})
x(70, 100, 'resources', {'POLY': 'Polyglot: +1 per 30 s while AF/UI active (Lv70 cap 1; Lv80 cap 2; Lv98 cap 3); Foul (Lv70, cast 2.0 until Lv80) / Xenoglossy (Lv80)'})
x(90, 100, 'resources', {'PARADOX': 'crystal lights on UI3+UH3 -> AF transition and on AF3 -> UI transition; Fire/Blizzard become Paradox (540, instant, free in UI, gives Firestarter in AF)'})
x(100, 100, 'resources', {'AS': 'Astral Soul 0-6: +1 per Fire IV, +3 per Flare; Flare Star (Lv100, 500) spends 6; Despair becomes instant'})
x(1, 100, 'aoe_min_targets', 3)
x(12, 17, 'aoe_arithmetic', 'Blizzard II 80 x N per 3.0 s cast vs Blizzard 180 per 2.5 s: N=3 -> 240/3.0=80/s > 72/s (T1 sheet potencies)')
x(18, 34, 'aoe_arithmetic', 'Fire II 80 x N / 3.0 s vs Fire 180 / 2.5 s: N=2 53/s < 72/s, N=3 80/s > 72/s -> breakpoint 3')
x(40, 57, 'aoe_arithmetic', 'Freeze 120 x N / 2.0 s (UI only): N=2 120/s vs Blizzard 180/2.5 = 72/s; but vs Fire III-based ST cycles break-even is 3 (Balance)')
x(58, 100, 'aoe_arithmetic', 'Flare 240 (-30% off-target) x N vs Fire IV 300: N=2 ~ 410 vs 300 but Flare ends AF early; Balance uses 3+ for the Freeze/Flare cycle')
x(1, 29, 'cycle', ['Lv1: Blizzard spam', 'Lv2-3: Fire x5 (AF1, 1600 MP each) -> Blizzard x2 (first clears AF, second enters UI1 +2500 MP per hit) -> repeat',
                    'Lv4-29: Fire until MP < cost -> Transpose -> Blizzard until MP full -> Transpose -> repeat (Balance Sub-35)'])
x(30, 34, 'cycle', ['Fire (AF2 after 2) until MP low -> Manafont (when ready) or Transpose -> Blizzard until full -> Transpose'])
x(35, 57, 'cycle', ['Blizzard III > Blizzard > Fire III > Fire x(MP) ... repeat; Thunder when DoT < 3 s; Umbral Soul between pulls'])
x(58, 59, 'cycle', ['Blizzard III > Blizzard IV > Fire III > Fire x7'])
x(60, 71, 'cycle', ['Blizzard III > Blizzard IV > Fire III > Fire IV x7 (Balance 60-71)'])
x(72, 89, 'cycle', ['Blizzard III > Blizzard IV > Fire III > Fire IV x6-7 > Despair (Balance 72-89)'])
x(90, 99, 'cycle', ['Blizzard III > Blizzard IV > Paradox > Fire III > Fire IV x3 > Paradox > Fire IV x3 > Despair (Balance 90-99); Manafont after Despair extends AF'])
x(100, 100, 'cycle', ['same as 90-99 with Flare Star before Despair (Balance); forum 7.2 "standard-kai": Transpose then Swiftcast/Triplecast Blizzard III and Transpose then Firestarter Fire III avoid the polarity-switch damage penalty (saves ~377 potency per loop; forum figure uses F3/B3 290)'])
x(18, 100, 'role_rules', [{'action_id': 7561, 'rule': 'Swiftcast: movement or Transpose->instant swap spell; keep off cooldown otherwise unused'}])
x(14, 100, 'role_rules', [{'action_id': 7562, 'rule': 'Lucid Dreaming: only in UI with MP < 6000 (no regen in AF, forum + sheet); optional'}])
x(8, 100, 'role_rules', [{'action_id': 7560, 'rule': 'Addle: boss magic raidwide / heavy magic hit in party content'}])
x(44, 100, 'role_rules', [{'action_id': 7559, 'rule': 'Surecast: only when a knockback/draw-in lands during a hard cast'}])
x(10, 100, 'role_rules', [{'action_id': 25880, 'rule': 'Sleep: not automated (owner: not needed)'}])
x(1, 29, 'party_notes', ['THM is a class: its kit continues unchanged into BLM at Lv30'])
x(30, 100, 'party_notes', ['Ley Lines needs the party to stand still in the circle (forum); keep a Polyglot/Triplecast for forced movement; Manafont/Ley Lines/Triplecast/Amplifier align to 120 s raid-buff windows if present (BLM has no personal burst buff)'])

# ---------------- THM solo-field estimate (Lv1-5). Inputs: Mappy-mode at-level mob HP (hp-v3.md via lane-research/answers.md, T3),
# damage formula (Allagan Studies 5.0, T3), sheet potency + sheet trait multipliers (T1: x1.0 below Lv20).
# UNVERIFIED inputs: LevelMAIN(Lv1)=20, INT~24 (fATK 115), JobAttr 115, starter-staff weapon damage WD. Shown as a range, not a result.
import math
_HP = {1: 44, 2: 51, 3: 59, 4: 68, 5: 91}
def _dmg(pot, wd, fatk=115, af=1.0):
    d1 = math.floor(pot * fatk / 100)
    fwd = math.floor(20 * 115 / 1000 + wd)          # LevelMAIN(1)=20 assumed for Lv1-5
    return math.floor(d1 * fwd / 100) * af
def _casts(hp, d): return math.ceil(hp / d)
SOLO_TABLE = {}
for lv, hp in _HP.items():
    row = {}
    for wd in (3, 4, 5, 6, 7):
        bl = _dmg(180, wd)
        fi = _dmg(180, wd, af=1.4) if lv >= 2 else None
        row['WD%d' % wd] = dict(blizzard_dmg=bl, blizzard_casts=_casts(hp, bl), fire_af1_dmg=fi, fire_af1_casts=(_casts(hp, fi) if fi else None))
    SOLO_TABLE[lv] = dict(mob_hp=hp, by_weapon_damage=row)
_s1 = SOLO_TABLE[1]['by_weapon_damage']
x(1, 1, 'solo_notes', ['Lv1 at-level mob (HP ~44): Blizzard 180 potency, no trait multiplier before Lv20 -> %s casts at weapon damage 3 / %s at 5 / %s at 7 (derived, unverified inputs). Weapon damage 4-5 reproduces the owner memory of about 4 casts; this is a calibration, not a confirmation.' % (_s1['WD3']['blizzard_casts'], _s1['WD5']['blizzard_casts'], _s1['WD7']['blizzard_casts']),
                       'MP is not a constraint at Lv1: Blizzard costs 0 once UI1 is on (first cast from no aspect costs 400).'])
_s5 = SOLO_TABLE[5]['by_weapon_damage']
x(2, 5, 'solo_notes', ['Lv2-5 at-level mobs HP 51/59/68/91 (Mappy mode): see solo_table in rotations.json meta (casts by weapon damage 3-7). Fire from AF1 is 252 potency, 1600 MP; 10000 MP = 6 casts, i.e. one to two mobs per MP bar.',
                        'Between mobs: stay in AF while MP >= 1600; when MP < 1600 Lv2-3 cast Blizzard twice (AF -> none -> UI1) and Blizzard until MP >= 1600 (+2500 MP per UI1 hit); Lv4+ Transpose (5 s oGCD) replaces the first Blizzard. Out of combat UI regenerates MP, AF does not (sheet).',
                        'At Lv5 (HP 91) Fire in AF1 needs about %s casts at weapon damage 5 vs %s Blizzard casts: fire is the solo opener once AF1 is on.' % (_s5['WD5']['fire_af1_casts'], _s5['WD5']['blizzard_casts'])])
x(6, 29, 'solo_notes', ['Thunder (Lv6, 100 + 45 x 8 ticks) is worth casting on a mob only if it will live >= ~12 s; at-level field mobs die in 4-6 casts (~10-15 s), so open with Thunder on the first pull from a swap (Thunderhead) only when ttk >= 12.',
                         'Solo field: Scathe is not needed; use Swiftcast (Lv18) only when a mob reaches the caster; Sleep (Lv10) never.'])
x(30, 100, 'solo_notes', ['Solo field at level: same state machine as the party loop; skip Ley Lines/Triplecast/Amplifier unless ttk >= 20 s; Umbral Soul after each pull when MP is not full.'])

TOKENS = {'buff:thunderhead': '雲砧', 'buff:firestarter': '火苗', 'buff:ley_lines': '黑魔紋', 'buff:triplecast': '三連詠唱', 'buff:swiftcast': '即刻詠唱',
          'gauge:AF': '星極火', 'gauge:UI': '靈極冰', 'gauge:UH': '靈極心', 'gauge:POLY': '通曉', 'gauge:PARADOX': '悖論水晶', 'gauge:AS': '星極魂',
          'dot_remaining:thunder': '(own thunder DoT; status ids differ per Thunder tier, not resolved by name)'}
# Quest-locked ids that appear in st/aoe lists -> what to do when the job quest is not done (or None = drop the entry)
FALLBACK = {154: (142, 'Blizzard III quest missing: Blizzard (clears AF; a 2nd Blizzard enters UI) with Transpose when ready'),
            159: (25793, 'Freeze quest missing: Blizzard II'), 153: (144, 'Thunder III quest missing: Thunder'), 162: (147, 'Flare quest missing: Fire II'),
            3576: (142, 'Blizzard IV quest missing: Blizzard'), 3577: (141, 'Fire IV quest missing: Fire (still needs AF)'), 7422: (None, 'Foul quest missing: skip'),
            156: (None, 'skip')}

# ---- openers / burst (INF: Balance opener images could not be read; sequence is the standard shape derived from the same loops)
r('open', 35, 100, 152, 'true', 'INF', 'Pre-pull: Fire III (hard cast ends as the timer hits 0, enters AF3). Lv35-44: then Fire loop.')
r('open', 45, 91, 153, 'buff:thunderhead', 'INF', 'Thunder III once, then continue the loop.')
r('open', 92, 100, 36986, 'buff:thunderhead', 'INF', 'High Thunder once.')
r('open', 52, 100, 3573, 'true', 'INF', 'Ley Lines weave early in the first AF phase.')
r('open', 66, 100, 7421, 'true', 'INF', 'Triplecast weave when the first Fire IV is about to start (all charges: Fire IV/Despair casts).')
r('open', 60, 100, 3577, 'true', 'INF', 'Fire IV x6 inside AF3, MP permitting.')
r('open', 72, 100, 16505, 'true', 'INF', 'Despair as the AF3 MP dump.')
r('open', 72, 100, 158, 'true', 'INF', 'Manafont right after Despair: refills MP for a second Fire IV block.')
r('open', 100, 100, 36989, 'true', 'INF', 'Flare Star once Astral Soul reaches 6.')
r('burst', 30, 100, 158, 'burst & mp<800', 'INF', 'Manafont when MP is dry.')
r('burst', 52, 100, 3573, 'cd_ready:3573 & in_combat', 'INF', 'Ley Lines on cooldown (30 s window, party-friendly).')
r('burst', 66, 100, 7421, 'charges:7421>=1 & gauge:AF>=1', 'INF', 'Triplecast to turn hard casts into instants for movement or slide.')
r('burst', 86, 100, 25796, 'cd_ready:25796 & gauge:POLY<poly_cap', 'INF', 'Amplifier when Polyglot is below cap.')
