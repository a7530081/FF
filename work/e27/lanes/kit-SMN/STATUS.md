# kit-SMN status: 召喚士 SMN complete job kit Lv1-100 (E28 patch lane)

Engineering only. Nothing here was played in the client, so nothing here is client behaviour. All runs were in a private scratch tree outside the repo: a copy of src, data/jobs, quests/playable.json and items/shops/items at main 021a8c61, plus rotation-ACN FINAL 0001+0003+0002, plus this patch and HOOKS.md. state/, the game folder and the junctions were not copied. Nothing in the main tree was changed except this lane folder.

## Deliverable
`kit-SMN.patch` adds 12 NEW files. `git apply --check` from the repo root passes (see READY.md).
- `data/jobs/e28-kits/SMN/`:
  - `build_smn_kit.py`: the generator.
  - `apply_smn_hooks.py`: the HOOKS.md applier.
  - `smn-kit-catalog.json`: 42 abilities.
  - `smn-job-lists.json`
  - `curated/smn.json`: 66 dispositions.
  - `curated/smn.kit.json`: 48 project abilities, 23 level bindings, 7+1 gauges, 27 traits, `summonerRules`.
  - `spec-rotations/smn.json`: 6 rotation-ACN brackets for Lv1-49, plus 18 new brackets for Lv50-100.
  - `ownership-by-level.json`: what SMN owns at each level 1-100, what it gains and loses, and the sheet rows, quest locks and traits per level.
- `src/Reimagined.Combat/SummonerKit.cs`: the SMN rules, as a partial CombatWorld. No ability ids are written in the code; every rule comes from data.
- `tests/Reimagined.SmnKit.Checks/` (Program.cs and csproj): drives the host planner path.
- `tools/job_audit/check_smn_kit_sheet.py`: compares every number with the installed TC Action rows.

## Kit per level (MEASURED: data/jobs/generated/smn/actions.json and traits.json, the local TC 7.3 export)
Ability ids `acn.*` and `smn.summon_ifrit/titan/garuda` come from rotation-ACN (arcanist-rotation.json) and are reused, not redefined. Everything else is new here. `qN` is the Action or Trait UnlockLink quest.

| Lv | gained (ability ids) | lost (replaced) | sheet rows / traits |
|---|---|---|---|
| 1-29 | rotation-ACN class kit: ruin, summon_carbuncle (2), radiant_aegis (2, new here), physick (4), aethercharge + summon_ruby + ruby_ruin (6), addle (8), energy_drain + fester + sleep (10), resurrection (12), lucid (14), summon_topaz + topaz_ruin (15, q66639), swiftcast (18), emerald (22), outbursts (26) | – | 163, 25798, 25799, 16230, 25800, 25802, 25883, 7560, 181, 16508, 25880, 173, 7562, 25803 q66639, 7561, 25804, 16511, 25884; traits 466 q66639, 66, 467 |
| 30 | ruin_ii (q65997), summon_ifrit (q66627) | ruin | 172, 25805; traits 217, 468 |
| 35 / 40 / 44 / 45 | summon_titan (q66628) / painflare (q66629) / surecast / summon_garuda (q66631) | – | 25806, 3578, 7559, 25807; traits 469, 69, 470 |
| 50 | – (Egi potency 600 from the 25805-25807 level bindings) | – | trait 471 q66632 |
| 52 | energy_siphon (q67637) | – | 16510 |
| 54 | ruin_iii (q67638) | ruin_ii | 3579; trait 473 |
| 58 | dreadwyrm_trance, astral_impulse, astral_flare (q67640) | aethercharge | 3581, 25820, 25821; trait 474 |
| 60 | deathflare (q67641) | – | 3582, 25822 (transform button) |
| 62 | ruin_iv (毀滅之暗, needs 超毀滅預備 from Energy Drain or Siphon) | – | 7426; trait 475 |
| 66 | searing_light | – | 25801 |
| 70 | summon_bahamut, enkindle_bahamut (q68165) | dreadwyrm_trance | 7427, 7429, 7449 (pet row); trait 178 |
| 72 / 74 | ruby/topaz/emerald_rite / tri_disaster | gem ruins / outburst | 25823-25825, 25826; traits 476, 477 |
| 80 | summon_phoenix, fountain_of_fire, brand_of_purgatory, enkindle_phoenix, rekindle | – | 16514-16516, 25830, 25831; trait 502 |
| 82 | ruby/topaz/emerald_catastrophe | gem outbursts | 25832-25834; trait 478 |
| 84 / 88 / 94 / 98 | potency tables, Aegis 2 charges, Swiftcast 40 s, Addle 15 s (bindings / ByPermanentLevel) | – | traits 479, 480, 644, 664, 643 |
| 86 | crimson_cyclone, crimson_strike, mountain_buster, slipstream | – | 25835, 25836, 25837, 25885; trait 503 |
| 90 | summon_ifrit_ii, summon_titan_ii, summon_garuda_ii | summon_ifrit, summon_titan, summon_garuda | 25838-25840; trait 481 |
| 92 / 96 | necrotize / searing_flash | fester / – | 36990, 36991; traits 617, 618 |
| 100 | summon_solar_bahamut, umbral_impulse, umbral_flare, sunflare, lux_solaris, enkindle_solar_bahamut | – | 36992, 36994-36998; trait 619 |

Gauges (kit resources, rotation-ACN's 7 are kept):
- carbuncle 1 (Lv2);
- rubyFavour, topazFavour and emeraldFavour 1 (Lv6/15/22);
- fireAttunement 2, earthAttunement 4, windAttunement 4;
- aetherflow (existing, maximum 3).

The demi pet states are statuses:
- 龍神附體 (Status 3228; trance and Bahamut);
- 鳳凰附體 (3229);
- 烈日龍神附體: internal, no Status row, see OPEN.

The ready states are 深紅旋風預備 2724, 深紅強襲預備 4403, 螺旋氣流預備 2725, 山崩預備 2853, 超毀滅預備 2701, 灼熱之閃預備 3873 and 日光普照預備 3874. Named statuses use verbatim TC names and ids from generated/smn/statuses.json.

## Rules (summonerRules, SummonerKit.cs; MEASURED from the sheet text unless marked)
- **Demi summons are GCD spells.** The sheet marks them gcd, with CooldownGroup 10 and 58 and a 60 s recast. `gcdUtility` makes them wait for the GCD and start it. All four share cooldownGroup `smn.demi`. 乙太蓄能 25800 (same sheet groups) shares their recast through `linkedCooldowns`, set both ways.
- **Each demi refills all three favours** (gaugeGain). A demi pet blocks the Egi summons and Radiant Aegis (`forbidsStatus`). The sheet text says 之前召喚出的卡邦庫爾會被暫時回收.
- **An Egi or gem summon:**
  - costs its favour (PrimaryCostType 71);
  - gives its attunement (火 2, 土/風 4, sheet text);
  - sets the other two attunements to 0 (`setsGauge`);
  - starts the 30 s attunement timer (`gaugeExpiry`: 持續時間 30秒);
  - clears the other ready states (`clearsStatuses`).

  Ifrit and Garuda grant 深紅旋風預備 and 螺旋氣流預備 from Lv86 (25805/25807 brackets [86-100]).
- **Rites and catastrophes** spend 1 attunement (PrimaryCostType 72-74). Topaz grants 山崩預備 from 86.
- **Energy Drain and Energy Siphon** share their recast (`linkedCooldowns`, 共用冷卻時間). From Lv62 they grant 超毀滅預備, which Ruin IV consumes.
- **Enkindles** share cooldownGroup `smn.enkindle` (sheet CooldownGroup 6). Deathflare, Rekindle and Sunflare share `smn.astral_flow` (CooldownGroup 5). Each requires its demi status.
- **Demi cycle (INFERRED from trait text).**
  - Lv70-79: Bahamut only.
  - Lv80+: Bahamut, then Phoenix. Trait 502: 龍神召喚變為鳳凰召喚 after 亞靈神巴哈姆特顯現結束後.
  - Lv100: Solar, Bahamut, Solar, Phoenix. Trait 619 says 交錯顯現; the exact order is web-informed J_SMN100.
  - The cycle is built from the internal statuses `smn.cycle_phoenix_next` and `smn.cycle_after_solar`. Bahamut sets the first from Lv80 and Phoenix consumes it. Solar sets the second at Lv100; Bahamut and Phoenix clear it.
- **Searing Light** gives the party a 1.05 damage multiplier within 30 m for 20 s. From Lv96 it grants 灼熱之閃預備.
- **Lux Solaris** needs 日光普照預備 from Solar.
- **Radiant Aegis** is a 20% max HP shield for 30 s. It has 2 charges from Lv88 (MaxCharges 2).
- **Role actions** are SMN copies of the caster role actions: addle, sleep, swiftcast, surecast. Lucid comes from rotation-ACN.

## Rotation (spec brackets Lv50-100; ORDER web-informed, every value local)
Sources are those already recorded in data/jobs/rotations/smn.json: B_SMN_LV and B_SMN_BASIC (The Balance), J_SMN70 and J_SMN100 (Game8), G_SMN and T_SMN (official guides). They were not fetched again.

**Single target, GCD order:**
1. Demi summon when ready (Solar, Bahamut, Phoenix, Trance).
2. The demi's impulse or Fountain.
3. Crimson Strike, then Crimson Cyclone, then Slipstream.
4. Rite of the current attunement (topaz, ruby, emerald).
5. Egi or primal summon (Titan, Garuda, Ifrit; newest form first), only when no attunement and no ready state is left.
6. Ruin IV.
7. Ruin III, Ruin II or Ruin (MP ≥ 300).

**oGCD order:**
1. Carbuncle when absent.
2. Aethercharge (until Lv58 or while trance is locked).
3. Searing Light.
4. Searing Flash.
5. Enkindle and Astral Flow of the active demi.
6. Mountain Buster.
7. Energy Siphon at 3+ targets, otherwise Energy Drain, at aetherflow 0.
8. Painflare at 3+ targets, otherwise Necrotize or Fester, at aetherflow 1+.
9. Rekindle, Lux Solaris (≤5 s left on its ready state), Aegis, Lucid (`project-data` conditions).

**AoE** (aoeMinTargets 3): the same structure with Astral/Umbral Flare, Brand of Purgatory, catastrophes, Tri-disaster and Outburst.

**Opener:** the same priority at combat start. Measured at Lv100 single target: Ruin III → Carbuncle → Solar Bahamut → Searing Light → Searing Flash → Enkindle → Umbral Impulse ×5 + Sunflare → Titan II → Topaz Rite + Mountain Buster ×4 → Lux Solaris → Garuda II → Slipstream → Emerald Rite ×4 → Ifrit II → Cyclone → Strike → Ruby Rite ×2 → Ruin IV → Bahamut at 63 s.

## What I ran (all in scratch, results MEASURED)
| check | result |
|---|---|
| `tests/Reimagined.SmnKit.Checks`, 25 levels (30, 35, ..., 100) × 4 modes (player single target with quests; player AoE; AI companion single target; player with quests locked: only 66627, interim off) × twice | **100/100 PASS**: S1 ownership = sheet, S2 legality, S3 gauges/MP/HP bounds, S4 GCD/recast/shared groups, S5 gauge accounting, S6 demi windows/cycle/follow-ups, S7 no refusals, S8 spec + determinism, S9 coverage |
| mutation M1: remove `gaugeCost` from smn.ruby_rite | FAIL as expected (S5 fire attunement over-spent) |
| mutation M2: remove `gcdUtility` from Bahamut | FAIL as expected (S9 demis never used) |
| mutation M3: empty Solar `forbidsStatus` | FAIL as expected (S6 order Solar>Solar) |
| mutation M4: remove Phoenix `consumesStatus` | FAIL as expected (S6 demi #3 Phoenix, expected Bahamut). This bug existed in an earlier build and was hidden by a 90 s window. The windows are now 150 s from Lv80 and 320 s at Lv100, with a minimum demi count. |
| mutation M5: remove the Aethercharge/demi `linkedCooldowns` | FAIL as expected (S4 Aethercharge 36 ticks after Solar, shared 60 s group) |
| final rerun after the fixes (the numbers in this table) | SMN 100/100; rotation-ACN 21/21; sheet 382/0; ACN sheet 113/0 |
| `tools/job_audit/check_smn_kit_sheet.py` (installed TC Action rows via local_excel) | 382 values match, 0 mismatches (42 abilities, 23 bindings) |
| rotation-ACN `tests/Reimagined.ArcanistRotation.Checks` with this kit applied | 21/21 PASS |
| rotation-ACN `check_acn_rotation_sheet.py` | 113 match, 0 mismatch |
| `tests/Reimagined.JobEngine.Checks` with the kit | 55/55 PASS (after copying evidence/jobs/quest-gates-applied.json into scratch) |
| `tests/Reimagined.Combat.Checks` with the kit | 114 pass, 2 fail. Both failures are missing scratch inputs: config/dungeons/totorak-study.json and the state/ collision pack, which must not be copied. |
| `tools/suite/tests/route_rotation` Program (built in scratch; not run.py) | ACN L10/30/50 fail R4 **with rotation-ACN alone too** (verified by stashing this kit): gap G6 below. All other classes pass. |
| generator idempotence (regenerate on the installed tree) | identical bytes |
Not run: tools/suite/run.py, work/e14/run-suites.sh, any server or front, the client.

## INFERRED
- The demi cycle order at Lv80 and Lv100 is inferred from trait text 502/619; the exact order is web-informed J_SMN100.
- The Lv50-100 rotation priority is web-informed and was not compared to a damage simulator.
- Slipstream's 15 s ground zone (威力 30) is modelled as a DoT on the enemies hit.
- The gem summons stay owned under the Egi/primal successors, following rotation-ACN's `originalKeepsReplaced` convention. In the original game the button is replaced. The favour gauges require `acn.summon_*` (kit resources `requiresAbility`), so removing them would disable Titan II. The planner always picks the newest form first.

## OPEN
- 烈日龍神附體 has no Status row: local Status sheet searched by name (only 808/3228 龍神附體 and 3229 鳳凰附體 exist). It is an internal status with the Action 36992 text name and duration.
- Trait 471 (Lv50, quest 66632) raises Egi potency to 600 by level binding only; the quest gate is not applied to the binding.
- 7449 死亡輪迴 (Bahamut's pet action) is folded into 7429 Enkindle Bahamut; the pet autos are not modelled.
- Rekindle's delayed HoT trigger (蘇生之炎 2704/2705) is not modelled. The status is applied with its 30 s duration only.
- The demi cycle state persists across fights within a run, because the cycle statuses last 3600 s.
- At Lv100 with 68165 still open (locked mode), Summon Bahamut is not owned. 烈日龍神召喚 36992 has no UnlockLink, so it is owned. It fires once, and `smn.cycle_after_solar` is then never cleared, so later demi windows are Aethercharge only (MEASURED in the locked L100 case: demis = solar_bahamut). How the original game behaves without the Bahamut quest is unverified.
- The ACN rows 25808-25810 and 25814-25816 are not in generated/smn (they come from rotation-ACN via the raw sheet). The checker reports them as INFO "no sheet row".
