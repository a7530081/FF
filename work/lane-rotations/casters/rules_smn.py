# -*- coding: utf-8 -*-
"""ACN (Lv1-29) / SMN (Lv30-100). Rule: (list, lo, hi, id, condition, label, note). Labels: T1 sheet, S:<id> source, INF.
Ids: 163 Ruin, 172 Ruin II, 3579 Ruin III, 7426 Ruin IV, 16511 Outburst, 25826 Tri-disaster, 25883 Gemshine, 25884 Precious Brilliance,
25800 Aethercharge, 3581 Dreadwyrm Trance, 7427 Summon Bahamut, 25831 Summon Phoenix, 36992 Summon Solar Bahamut,
25802/25805 Summon Ruby/Ifrit, 25803/25806 Summon Topaz/Titan, 25804/25807 Summon Emerald/Garuda, 25838/25839/25840 Summon Ifrit II/Titan II/Garuda II,
181 Fester, 36990 Necrotize, 3578 Painflare, 16508 Energy Drain, 16510 Energy Siphon, 25801 Searing Light, 36991 Searing Flash
"""
R = []
def r(lst, lo, hi, aid, cond, lab, note='', p=None):
    d = dict(l=lst, lo=lo, hi=hi, id=aid, c=cond, lab=lab, n=note)
    if p is not None: d['p'] = p
    R.append(d)

# ---- filler Ruin family
r('st', 1, 29, 163, 'true', 'T1+S:BAL-SMN-LV', 'Ruin 240, 1.5 s cast, 300 MP. Balance: Ruin spam on single target.')
r('st', 30, 53, 172, 'true', 'T1+S:BAL-SMN-LV', 'Ruin II (id 172) 270 from Lv30 (quest).')
r('st', 54, 100, 3579, 'true', 'T1+S:BAL-SMN-LV', 'Ruin III 300 (310 at Lv84, 400 at Lv94).')
r('st', 62, 100, 7426, 'buff:further_ruin', 'T1+S:BAL-SMN-LV', 'Ruin IV (instant) is granted by Energy Drain/Siphon; spend before it expires (60 s) and before refreshing.', p=35)
# ---- primal summons: only with arcanum (Aethercharge) and no attunement left. Order Ruby -> Topaz -> Emerald (Balance).
r('st', 6, 29, 25802, 'buff:ruby_arcanum & gauge:ATTUNE==0', 'T1+S:BAL-SMN-LV', 'Summon Ruby 400 + 2 Ruby attunement.', p=25)
r('st', 30, 89, 25805, 'buff:ruby_arcanum & gauge:ATTUNE==0', 'T1+S:BAL-SMN-LV', 'Summon Ifrit 500 (600 Lv50).', p=25)
r('st', 90, 100, 25838, 'buff:ruby_arcanum & gauge:ATTUNE==0', 'T1+S:BAL-SMN-LV', 'Summon Ifrit II.', p=25)
r('st', 15, 34, 25803, 'buff:topaz_arcanum & gauge:ATTUNE==0 & !buff:ruby_arcanum', 'T1+S:BAL-SMN-LV', 'Summon Topaz 400 + 4 Topaz attunement (Lv15 quest).', p=26)
r('st', 35, 89, 25806, 'buff:topaz_arcanum & gauge:ATTUNE==0 & !buff:ruby_arcanum', 'T1+S:BAL-SMN-LV', 'Summon Titan 500 (600 Lv50).', p=26)
r('st', 90, 100, 25839, 'buff:topaz_arcanum & gauge:ATTUNE==0 & !buff:ruby_arcanum', 'T1+S:BAL-SMN-LV', 'Summon Titan II.', p=26)
r('st', 22, 44, 25804, 'buff:emerald_arcanum & gauge:ATTUNE==0 & !buff:ruby_arcanum & !buff:topaz_arcanum', 'T1+S:BAL-SMN-LV', 'Summon Emerald 400 + 4 attunement.', p=27)
r('st', 45, 89, 25807, 'buff:emerald_arcanum & gauge:ATTUNE==0 & !buff:ruby_arcanum & !buff:topaz_arcanum', 'T1+S:BAL-SMN-LV', 'Summon Garuda 100 AoE (600 Lv50).', p=27)
r('st', 90, 100, 25840, 'buff:emerald_arcanum & gauge:ATTUNE==0 & !buff:ruby_arcanum & !buff:topaz_arcanum', 'T1+S:BAL-SMN-LV', 'Summon Garuda II.', p=27)
# ---- attunement spenders: Gemshine (Lv6-71, cast 2.5 on the base row) -> Rites (Lv72+)
r('st', 6, 71, 25883, 'gauge:ATTUNE>=1', 'T1+S:BAL-SMN-LV', 'Gemshine: use every attunement stack (Balance). Potency is conditional text in the sheet (not in the Action row).', p=20)
r('st', 72, 100, 25823, 'gauge:RUBY>=1', 'T1+S:BAL-SMN-LV', 'Ruby Rite 480/510/580, cast 2.8 (hard cast; not usable on the move).', p=20)
r('st', 72, 100, 25824, 'gauge:TOPAZ>=1', 'T1+S:BAL-SMN-LV', 'Topaz Rite 320-340 instant; Titan stacks are best spent on the move.', p=20)
r('st', 72, 100, 25825, 'gauge:EMERALD>=1', 'T1+S:BAL-SMN-LV', 'Emerald Rite 220-280 instant. Open question: Ruin III 310/400 is higher per GCD (sheet); Balance still says spend every Gemshine (they are free of MP).', p=20)
# Astral Flow (Lv86+): after the primal's stacks
r('st', 86, 100, 25835, 'buff:crimson_cyclone_ready', 'T1+S:BAL-SMN-LV', 'Crimson Cyclone 430/520 (dash, needs a path); then Crimson Strike 25885 (melee range 3 m).', p=15)
r('st', 86, 100, 25885, 'buff:crimson_strike_ready', 'T1+S:BAL-SMN-LV', 'Crimson Strike 430/520.', p=14)
r('st', 86, 100, 25837, 'buff:slipstream_ready & !moving', 'T1+S:BAL-SMN-LV', 'Slipstream 430/520 hard cast 3.0 + ground DoT 30.', p=16)
r('og', 86, 100, 25836, 'buff:mountain_buster_ready', 'T1+S:BAL-SMN-LV', 'Mountain Buster 150/160 oGCD: weave after Titan Rites.')
# ---- demi summons / trances
r('st', 6, 57, 25800, 'cd_ready:25800 & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', 'Aethercharge (60 s): +50 Ruin power for 15 s and grants the arcanum set; use on cooldown.', p=21)
r('st', 58, 69, 3581, 'cd_ready:3581 & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', 'Dreadwyrm Trance 15 s: Ruin III -> Astral Impulse 440/500, Outburst -> Astral Flare 180; Deathflare 500 oGCD.', p=21)
r('st', 70, 79, 7427, 'cd_ready:7427 & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', 'Summon Bahamut (Lv70): Wyrmwave via Astral Impulse; Akh Morn 1300 oGCD.', p=21)
r('st', 80, 99, 7427, 'cd_ready:7427 & demi_next:bahamut & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', 'Demi alternate Bahamut/Phoenix from Lv80 (button 7427 becomes 25831 after Bahamut).', p=21)
r('st', 80, 99, 25831, 'cd_ready:25831 & demi_next:phoenix & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', 'Summon Phoenix: Fountain of Fire 540/580, Brand of Purgatory AoE 240, Rekindle heal.', p=21)
r('st', 100, 100, 36992, 'cd_ready:36992 & demi_next:solar_bahamut & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', 'Lv100 demi order Solar Bahamut > Bahamut > Solar Bahamut > Phoenix (Balance leveling).', p=21)
r('st', 100, 100, 7427, 'cd_ready:7427 & demi_next:bahamut & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', '', p=21)
r('st', 100, 100, 25831, 'cd_ready:25831 & demi_next:phoenix & in_combat & gauge:ATTUNE==0 & ttk>=15', 'T1+S:BAL-SMN-LV', '', p=21)
# trance GCD replacement buttons (ids resolve from Ruin III while in the demi window)
r('st', 58, 100, 25820, 'buff:dreadwyrm | buff:bahamut | buff:solar_bahamut', 'T1+S:BAL-SMN-LV', 'Astral Impulse 440 (500 Lv94) replaces Ruin III during Dreadwyrm/Bahamut.', p=18)
r('st', 80, 100, 16514, 'buff:phoenix', 'T1+S:BAL-SMN-LV', 'Fountain of Fire 540/580 replaces Ruin III during Phoenix.', p=18)
r('st', 100, 100, 36994, 'buff:solar_bahamut', 'T1+S:BAL-SMN-LV', 'Umbral Impulse 620.', p=18)
# ---- oGCD: aetherflow, Fester/Necrotize, Searing Light, enkindles
r('og', 10, 100, 16508, 'cd_ready:16508 & gauge:AETHERFLOW==0 & in_combat', 'T1+S:BAL-SMN-LV', 'Energy Drain 200 + 2 Aetherflow (+Further Ruin Lv62). On cooldown.')
r('og', 10, 91, 181, 'gauge:AETHERFLOW>=1', 'T1+S:BAL-SMN-LV', 'Fester 340: spend stacks at once in single-target (Balance).')
r('og', 92, 100, 36990, 'gauge:AETHERFLOW>=1', 'T1+S:BAL-SMN-LV', 'Necrotize 460.')
r('og', 52, 100, 16510, 'cd_ready:16510 & gauge:AETHERFLOW==0 & targets>=3', 'T1+S:BAL-SMN-LV', 'Energy Siphon 100 AoE (shares Energy Drain cooldown) for 3+ targets.')
r('og', 66, 100, 25801, 'cd_ready:25801 & (burst | ttk>=20) & in_combat', 'T1+S:BAL-SMN-LV', 'Searing Light +5% party (sheet; Balance says 3%): on cooldown with the demi window.')
r('og', 96, 100, 36991, 'buff:searing_flash_ready', 'T1+S:BAL-SMN-LV', 'Searing Flash 600 AoE oGCD.')
r('og', 60, 100, 3582, 'buff:dreadwyrm', 'T1+S:BAL-SMN-LV', 'Deathflare 500 once at the start of Dreadwyrm Trance (Lv60-69).')
r('og', 70, 100, 7429, 'buff:bahamut', 'T1+S:BAL-SMN-LV', 'Enkindle Bahamut/Akh Morn 1300 (id 7429/7449).')
r('og', 80, 100, 16516, 'buff:phoenix', 'T1+S:BAL-SMN-LV', 'Enkindle Phoenix 1300.')
r('og', 80, 100, 25830, 'buff:phoenix & ally_hp_pct<=75', 'T1+S:BAL-SMN-LV', 'Rekindle heal (Phoenix).')
r('og', 100, 100, 36998, 'buff:solar_bahamut', 'T1+S:BAL-SMN-LV', 'Enkindle Solar Bahamut 1500.')
r('og', 100, 100, 36996, 'buff:solar_bahamut', 'T1+S:BAL-SMN-LV', 'Sunflare 800 oGCD (button of Astral Flow while Solar Bahamut).')
r('og', 2, 100, 25799, 'hp_pct<=70 & cd_ready:25799', 'INF', 'Radiant Aegis (carbuncle shield 20% HP).')
r('og', 100, 100, 36997, 'ally_hp_pct<=60 & buff:solar_heal_ready', 'INF', 'Lux Solaris party heal.')
# role
r('og', 18, 100, 7561, 'cd_ready:7561 & moving & will_hardcast', 'INF', 'Swiftcast for a hard-cast Gemshine/Ruby Rite while moving.')
r('og', 14, 100, 7562, 'mp<4000 & in_combat', 'INF', 'Lucid Dreaming: SMN has MP-costing Ruin family; use under 40% MP.')
r('og', 8, 100, 7560, 'target.casting_big_magic & cd_ready:7560', 'INF', 'Addle.')
r('og', 44, 100, 7559, 'self.casting_hard & incoming.knockback', 'INF', 'Surecast.')
# ---- AoE (3+)
r('aoe', 26, 73, 16511, 'true', 'T1+S:BAL-SMN-LV', 'Outburst 100 per target (Ruin III 300 ties at 3, wins from 4 only when Ruin III; Balance uses 3+).')
r('aoe', 74, 100, 25826, 'true', 'T1+S:BAL-SMN-LV', 'Tri-disaster 120 per target.')
r('aoe', 26, 81, 25884, 'gauge:ATTUNE>=1', 'T1+S:BAL-SMN-LV', 'Precious Brilliance (attunement AoE) replaces Outburst while attuned.', p=20)
r('aoe', 82, 100, 25832, 'gauge:RUBY>=1', 'T1+S:BAL-SMN-LV', 'Ruby Catastrophe 210 (cast 2.8).', p=20)
r('aoe', 82, 100, 25833, 'gauge:TOPAZ>=1', 'T1+S:BAL-SMN-LV', 'Topaz Catastrophe 140 instant.', p=20)
r('aoe', 82, 100, 25834, 'gauge:EMERALD>=1', 'T1+S:BAL-SMN-LV', 'Emerald Catastrophe 100 instant.', p=20)
r('aoe', 58, 100, 25821, 'buff:dreadwyrm | buff:bahamut', 'T1+S:BAL-SMN-LV', 'Astral Flare 180 AoE replaces Outburst/Tri-disaster in the demi window.', p=18)
r('aoe', 80, 100, 16515, 'buff:phoenix', 'T1+S:BAL-SMN-LV', 'Brand of Purgatory 240 AoE.', p=18)
r('aoe', 100, 100, 36995, 'buff:solar_bahamut', 'T1+S:BAL-SMN-LV', 'Umbral Flare 280 AoE.', p=18)
r('aoe', 6, 100, 25802, 'false', 'INF', '', p=99)  # placeholder removed below
R[:] = [x for x in R if x['c'] != 'false']
# primals/demis/Aethercharge also apply in AoE lists (same choices): mirror every p<=27 'st' summon rule into aoe
for _x in [dict(y) for y in R if y['l'] == 'st' and y.get('p', 50) in (21, 25, 26, 27)]:
    _x['l'] = 'aoe'; _x['lo'] = max(_x['lo'], 26)
    if _x['lo'] <= _x['hi']: R.append(_x)
for _x in [dict(y) for y in R if y['l'] == 'st' and y['id'] in (25835, 25885, 25837, 25820, 16514, 36994) ]:
    if _x['id'] in (25835, 25885, 25837): _x['l'] = 'aoe'; R.append(_x)

X = []
def x(lo, hi, key, val): X.append(('ACN SMN', lo, hi, key, val))
x(1, 100, 'aoe_min_targets', 3)
x(1, 100, 'resources', {'MP_max': 10000})
x(10, 100, 'resources', {'AETHERFLOW': 'Energy Drain / Energy Siphon give 2 stacks (cap 3 recalled, INF); Fester/Necrotize/Painflare spend 1'})
x(6, 100, 'resources', {'ATTUNE': 'Aethercharge (Lv6-57) / Dreadwyrm (58+) / demi summons grant the arcana (ruby, +topaz at 15, +emerald at 22); each primal summon gives Ruby 2 / Topaz 4 / Emerald 4 attunement stacks for 30 s that become Gemshine/Rite casts; stacks lost if the timer ends'})
x(62, 100, 'resources', {'Further_Ruin': 'buff from Energy Drain/Siphon, 60 s, enables Ruin IV'})
x(26, 29, 'aoe_arithmetic', 'Outburst 100 x N per 2.5 s GCD vs Ruin 240: N=3 300 > 240 (T1)')
x(30, 53, 'aoe_arithmetic', 'Outburst 100 x N vs Ruin II 270: N=3 300 > 270')
x(54, 73, 'aoe_arithmetic', 'Outburst 100 x N vs Ruin III 300: N=3 ties, N=4 wins; Balance says 3+ because Painflare/Energy Siphon also hit')
x(74, 100, 'aoe_arithmetic', 'Tri-disaster 120 x N vs Ruin III 300/310/400: N=3 360 > 300; at Lv94 (Ruin III 400) N=4 is the strict breakpoint (480 > 400, 360 < 400), Balance still says 3+ (INF to use 4 at Lv94+)')
x(1, 29, 'solo_notes', ['Ruin spam; Lv2 Carbuncle (pet, use 25798); Lv6 Aethercharge + Summon Ruby then Gemshine x2; Lv10 Energy Drain then Fester; Lv15 Topaz; Lv22 Emerald; Lv26 Outburst for 3+. Solo field mob = about 4-6 Ruin casts; opening with Aethercharge -> summon -> 2-4 Gemshine adds burst.'])
x(30, 100, 'solo_notes', ['Solo field at level: skip Searing Light and demi summons unless ttk >= 15 s (cooldowns are 60 s); Energy Drain only on mobs that survive 10+ s.'])
x(1, 29, 'cycle', ['Ruin x N; Aethercharge on cooldown -> Summon (Ruby > Topaz > Emerald) -> Gemshine x stacks -> next primal; Energy Drain -> Fester'])
x(30, 57, 'cycle', ['Aethercharge -> Ifrit (Gemshine x2) -> Titan (Gemshine x4) -> Garuda (Gemshine x4) -> Ruin II/III filler; Energy Drain + Fester; Painflare AoE'])
x(58, 69, 'cycle', ['Dreadwyrm Trance replaces Aethercharge: Astral Impulse x ~5 + Deathflare, then primals chain; Ruin IV after Energy Drain/Siphon'])
x(70, 99, 'cycle', ['Demi (Bahamut/Phoenix) -> Enkindle -> primals chain (Ifrit, Titan, Garuda) with Astral Flow buttons (86+); Searing Light with demi; Fester after Energy Drain'])
x(100, 100, 'cycle', ['Demi order Solar Bahamut, Bahamut, Solar Bahamut, Phoenix (Balance); Searing Light -> Searing Flash; primals between demis'])
x(18, 100, 'role_rules', [{'action_id': 7561, 'rule': 'Swiftcast for Raise or a hard-cast Rite while moving'}])
x(8, 100, 'role_rules', [{'action_id': 7560, 'rule': 'Addle on heavy boss magic'}])
x(12, 100, 'role_rules', [{'action_id': 173, 'rule': 'Resurrection (8.0 s cast): Swiftcast first in party; AI companions raise the dead per project rules'}])
x(14, 100, 'role_rules', [{'action_id': 7562, 'rule': 'Lucid Dreaming when MP < 40%'}])

FALLBACK = {25805: (25802, 'Summon Ifrit quest missing: Summon Ruby (base)'), 25806: (25803, 'quest missing: Summon Topaz; if that is also missing use Ruin'),
            25807: (25804, 'quest missing: Summon Emerald'), 25803: (None, 'Summon Topaz quest missing: skip entry, Ruin family continues'),
            3581: (None, 'Summon Bahamut quest missing: skip, keep Ruin loop'), 172: (163, 'Ruin II quest missing: Ruin'),
            3579: (172, 'Ruin III quest missing: Ruin II, else Ruin'), 25820: (3579, 'Astral Impulse quest missing: Ruin III'),
            25821: (3579, 'Astral Flare quest missing: skip AoE special, Ruin III/Outburst')}
FALLBACK[7427] = (None, 'Summon Bahamut quest missing: skip; Ruin loop continues')

r('open', 30, 53, 163, 'true', 'INF', 'Pre-pull Ruin (hard cast) so the first Summon lands at 0.')
r('open', 54, 100, 3579, 'true', 'INF', 'Pre-pull Ruin III.')
r('open', 30, 69, 25805, 'true', 'INF', 'Summon the first primal.')
r('open', 66, 100, 25801, 'true', 'INF', 'Searing Light weave right after the demi summon (burst window).')
r('open', 70, 99, 7427, 'true', 'INF', 'Summon Bahamut; Lv80+ the cycle then alternates demis (demi_next).')
r('open', 100, 100, 36992, 'true', 'INF', 'Lv100 opener starts with the Solar Bahamut summon.')
r('open', 52, 100, 16510, 'true', 'INF', 'Energy Drain/Aetherflow filler after the summon.')
r('burst', 66, 100, 25801, 'cd_ready:25801 & in_combat', 'INF', 'Searing Light with the demi.')
r('burst', 70, 100, 7429, 'buff:bahamut | buff:dreadwyrm', 'INF', 'Enkindle during Bahamut.')
r('burst', 80, 100, 16516, 'buff:phoenix', 'INF', 'Enkindle Phoenix.')
r('burst', 100, 100, 36998, 'buff:solar_bahamut', 'INF', 'Enkindle Solar Bahamut.')
