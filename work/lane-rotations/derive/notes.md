# Lane "derive": rotations derived from the skills' own text (2026-12-08)

Owner instruction: derive rotations from the TC tooltip text and sheet data, not only from guides; handle limit breaks and pets.
Client data: TC 7.3 (2026.11.05). Everything here is engineering output: no client run, no human playtest.

## Files
| file | content |
|---|---|
| `build_skills.py` -> `skills.json`, `parse-coverage.json` | Part 1: effect model for 31 jobs (1330 actions, 2100 level brackets, 455 traits, statuses) |
| `sim.py`, `blm.py`, `jobmod.py`, `jobs/*.py` | Part 2 engine: generic text-driven simulator, THM/BLM aspect module, per-job gauge/state modules (v2) |
| `replay_check.py` | replays the shipped lists through the engine (all 60 checked brackets reproduce the stored pps) |
| `check_skills_stable.py` | checks that v2 parse additions did not change existing fields |
| `derive.py` -> `derive-out/<JOB>.json` | candidate generation, search, guide translation and comparison per kit-change level |
| `assemble.py` -> `derived-rotations.json`, `guide-differences.json` | merged output in the physical-dps bracket shape plus a fidelity audit |
| `thm_check.py` -> `thm-casts-to-kill.json` | THM Lv1-15 casts and seconds per at-level mob |
| `blm_check.py` -> `blm-inf-check.json` | sensitivity of one BLM inference |
| `roles.py` -> `role-duties.json` | tank/healer mitigation, shields and heals from the text, with efficiency and use rules |
| `lb-pets/limit-breaks.json`, `lb-pets/pets.json` (+ notes) | Parts 3 and 4 |
| `gen_tables.py` -> `tables.md` | the tables at the end of this file |

Labels: **T1** = local TC sheet or tooltip text; **T3** = web; **INF** = inference made here.

## Method
1. **Text model (T1).** The repo's generated per-job data (`data/jobs/generated`, already parsed from ActionTransient/TraitTransient/Status and the Action columns) is normalized into one record per action per level bracket. Each record holds: potency, combo potency, positional potency, conditional potency, falloff, AoE, DoT/HoT potency and duration, heal, shields, granted statuses with durations, requirements, gauge gain/spend, proc chance, percent effects, charges, cast, recast, cooldown group, MP, range/radius, replacement chains and unlock level/quest. Extra regexes cover the gaps the generic parser left: trait damage multipliers, recast/duration/stack changes, haste, enemy damage-down, Swiftcast, True North and similar effects. Fragments still not understood stay verbatim in `unparsed`. A partial regex hit keeps the residue, so coverage is not overstated.
2. **Simulator.** The engine is deterministic. All of the following are read from the text model:
   - GCD and cast times, recasts and cooldown groups. Sheet rule: CooldownGroup 58 is the GCD itself. A GCD with its own group plus AdditionalCooldownGroup 58 has a 2.5 s GCD and a separate recast.
   - Charges, combos (Action.ActionCombo + 連擊中威力, 30 s window INF), and `PreservesCombo` (T1 column).
   - AoE falloff, DoT ticks every 3 s (snapshotting buffs at application, INF), self damage buffs and haste.
   - Procs. The default is a deterministic expectation (chance credit accrues and the proc fires when the credit reaches 1). Seeded random runs are also done (`party_pps_seeded_procs_mean_sd`, 10 seeds).
   - Ready states: a 發動條件 status, consumed on use when its name ends in 預備 or it is the ActionProcStatus.
   - Gauges:
     - Gains and spends come from the 獲得/消耗 text.
     - Costs come from the sheet PrimaryCostType/Value columns (T1). Each cost type is mapped to a gauge name through `data/jobs/generated/resources.json`. A type with no name maps to the job's only text gauge that has no cost type (INF), otherwise to a placeholder `cost<N>`.
     - A cost with no parsed gain source makes the action unusable, and the bracket is labelled `partial`.
     - Gauge caps are 100 for percentage gauges and 3 for unit gauges such as cartridges (INF).
     - Known gap: RDM cost type 43 maps to 白魔元 only, so the both-mana check does not fire. RDM is fully `partial`, and its pps is withheld.
     - The gauges used at each level are listed in the bracket's `resources` field.
   - MP regenerates 200 per 3 s tick (T3). Astral Fire blocks regen (T1).

   Animation lock is 0.6 s (INF). An oGCD needs 0.6 s before the next GCD. A hard cast of 2.0 s on a 2.5 s GCD leaves no weave slot, so an oGCD that has waited more than one GCD may clip once.
   THM/BLM run in `blm.py`, which carries every aspect number from trait 296/458/459/460/465/616 and the action texts (see its header). Requirements the parser could not read (`text` type, e.g. "亞靈神巴哈姆特顯現中") are treated as never satisfied. In v1 the bracket was then labelled `partial`, and no guessed state was used. In v2 a job module reads such requirements (`text_ok`). A bracket counts as "simulated" when every action with an unread requirement, cost or pet text is declared in the module's `HANDLES` and the audit has no remaining gaps. That is a code-coverage statement, not a check against the client. The largest INF assumptions per module are listed below.
3. **Candidates from text.** Entries are generated from each action's own text:
   - 發動條件 statuses and gauge thresholds become conditions.
   - Combo predecessors become `combo.last:id`.
   - DoT refreshes use thresholds 0/3/6 s.
   - Self-buff upkeep (`status.self:X remaining<=0/3/6/10`) comes from the percent-effect text.
   - AoE entries are generated at 2/3/4/5 targets.
   - Damage oGCDs and buffs are used on cooldown, and gauge spenders when their requirement is met.
   - THM/BLM candidates are written from the aspect text; each carries its justification in `why`.
4. **Search.** First-improvement local search moves entries, drops them and inserts entries from the pool. The pool is the text candidates plus the translated guide entries, so this is also "local improvement over the guide spec". The search runs from two starts (text order and guide order) and keeps the better result. The objectives are:
   - party: potency per second over 180 s on one target, with positionals hit (INF: party melee stand correctly);
   - solo: total time for a chain of 5 at-level field monsters with a 4 s gap. The monster faces the player, so there is no positional bonus; the MP and aspect state carry over between mobs;
   - AoE: mean potency per second over 2-5 targets.

   `aoe_min_targets` is the smallest n at which the AoE list beats the single-target list by more than 0.5%. Lists are pruned afterwards: duplicates, entries after an unconditional entry, and entries whose removal does not lower the objective are dropped.
5. **Guide comparison.** Each guide list is translated into engine atoms. The casters vocabulary (`buff:`, `dot_remaining:`, `ttk`, `afford:main_fire`, OR groups expanded) and the physical-dps / tanks-healers vocabularies (`AND`, `combo.step.hitN`, `combo.window`) are all handled. Situational atoms (moving, self HP, incoming, positional, party state) disable their entry. Each such entry is counted and reported, and a guide whose list leaves the engine idle for more than 9 s out of 180 s is marked "not runnable". Only differences checked against the guide source count as corrections (`status: verified` in `guide-differences.json`). See the ranked list.
6. **Monster HP in potency units.** HP is the at-level ordinary field monster Mappy mode (T3, answers.md section 2: Lv1 44, 5 91, 10 192, 20 413, 30 780, 40 1601, 50 2589, geometric interpolation INF) divided by damage per potency. Damage per potency is f(ATK) x f(WD) / 10^4. The inputs are:
   - f(ATK) = floor(75 x (AP - MAIN) / MAIN) + 100 (T3);
   - AP = floor(MAIN x job modifier) + 2 tribe (job modifier T1 ClassJob columns 16-20; tribe INF; MAIN from levelmods-akhmorning.csv, T3);
   - f(WD) = floor(MAIN x mod / 1000) + weapon damage;
   - weapon damage from the TC Item sheet (T1). Columns 12/13 phys/magic damage, 14 delay, 31 EquipLevel, 38 ClassJob; ClassJob column 12 is the starting weapon (THM 風化咒杖 WD 8).

   Three weapons are reported: starter, typical (median WD of the job's weapons with EquipLevel in (L-5, L], used for the solo objective) and best (the strongest item ≤ L; it is often a special item such as 莫古利手杖 or 掠奪長杖).

   The rest of the gear is ignored (naked plus weapon), so damage is a lower bound. f(DET) is 1000 and crit/DH are at base. The job trait multiplier is applied in the simulator from the trait text (e.g. THM ×1.1 at Lv20 and ×1.3 at Lv40; nothing below Lv20). There is no level-mod data above 50 in local sources, so casts-to-kill is only given for Lv ≤ 50. **Auto-attacks are not simulated**, so melee/tank/ranged solo kill times are pessimistic, typically by 10-15% (INF).


## Changelog
- **v2.0.0 (2026-12-08).** `derived-rotations.json` now has a `version` field. The schema is "derived-rotations v2".
  - **Job modules (`jobmod.py`, `jobs/*.py`).** Every combat job except BLU now has a gauge/state-machine module read from its own tooltip and trait text. Each number in a module cites an Action/Trait/Status row or is labelled INF/T3.
    - `jobs/nin.py`: ROG/NIN. Mudras, ninjutsu, 天地人, 忍氣, 分身 shadow hits.
    - `jobs/arcanist.py`: ACN/SMN/SCH. Aetherflow, carbuncle, gems/primals/demis as pet damage, the fairy and its heals.
    - `jobs/healers.py`: CNJ/WHM/AST/SGE. Lilies, cards, Earthly Star, Addersgall/Addersting, Eukrasia, Kardia.
    - `jobs/melee_tanks.py`: MRD/WAR, PGL/MNK, LNC/DRG, DRK, GNB.
    - `jobs/ranged_rpr.py`: ARC/BRD, MCH, DNC, RPR.
    - `jobs/late_jobs.py`: SAM, RDM (both manas charged properly), VPR, PCT. BLU feasibility is in its header: not built, because the loadout is a player choice and needs a loadout optimiser.
  - **Engine (`sim.py`).**
    - Module hooks: `text_ok`, `handles_cost`.
    - `schedule()` for pet and delayed hits.
    - The party 2-minute window.
    - The healer/tank duty model.
    - Sheet gauge costs charged generically.
  - **Parse coverage.** Brackets with an unread fragment fell from 616 to 441; traits with unread text fell from 226 to 84. There are 82 new `extra` kinds. Existing fields are unchanged; `check_skills_stable.py` gives a byte-identical dump without `extra`/`unparsed`.
  - **BLM.** Each BLM bracket has `ui_order_variants.after` and `.before`: the full lists optimised under each Umbral-Ice MP-restore ordering. The default `st_priority` for Lv30-57 is still the robust list. Switch after measuring in the client.
  - **Limit breaks.** `lb-pets/limit-breaks.json` and `limit-breaks-notes.md` now have:
    - an availability rule, with tiers;
    - per-row animation keys for all 31 rows;
    - the client requirements.
- **v1 (earlier on 2026-12-08).** Generic text engine and THM/BLM aspect module. Many jobs were `partial`.

## Party buffs (v2 model, INF)
- **Party window.** Party-mode runs multiply all damage by `party_window.mult` (default 1.15, INF) during t = 7-27 s and every 120 s after that. This stands for the other members' raid buffs.
  - DoTs snapshot the window at application. Pet hits use the window at hit time.
  - The search therefore aligns the job's own 2-minute buffs and burst with the window.
- **Comparison.** `metrics.party_pps_1t_no_window` re-runs the same list with the window off, so it compares with v1 figures.
- **Own party buffs** (Battle Litany, Chain Stratagem, Divination, Embolden, Searing Light, Brotherhood, Arcane Circle, Starry Muse, Technical Finish, Battle Voice/Radiant Finale) count only on the caster's own damage. Several modules use the INF factor ×1.039 for crit/DH-type buffs.
- Cross-job alignment beyond the fixed window is not modelled.

## Duties (v2 model, INF)
- **Healers.**
  - A healing need accrues at `0.15 × (strongest single-target GCD heal without HoT/shield) / 2.5` potency per second.
  - Party-wide heals count 4 targets.
  - oGCD and gauge heals are used first, through the module rules for lilies, Addersgall, Aetherflow, fairy, Kardia and Earthly Star. A GCD heal is cast only when the need covers 80% of the best usable heal.
  - Reported per bracket as `heal_potency_ps` and `shield_potency_ps`. The damage figures already include the GCDs lost to healing.
- **Tanks.** Personal mitigation oGCDs (values from `role-duties.json`) fill free weave slots when no mitigation is active. The engine records coverage. No damage intake is modelled.
- These parameters are guesses for an AI party member, not raid data. Healer pps therefore depends on `DUTY` in `sim.py`.

## Largest INF assumptions per module (v2)
- **DRK.** Darkside blocks MP regeneration. Only the Status 751 text says so. With this switch off, Lv100 pps is 317.7 instead of 305.8.
- **MNK.** Crit rate is 0.20, and 3 other attackers feed chakra. The fight starts with 5 chakra. Nadi never expire.
- **NIN.**
  - Mudras take 0.5 s.
  - 夢幻三段 = 3×180 (T3). If it is 180 in total, Lv100 drops to 363.2.
  - Pre-pull hide.
- **SMN/SCH.**
  - Carbuncle and the fairy are present before the fight.
  - Demi autos fire per Impulse (T3).
  - Chain Stratagem counts as ×1.039.
  - Fairy heals cover most of the heal need, so Seraph, Consolation and Recitation are never cast.
- **Healers.**
  - Lilies and Addersgall start at 0.
  - The shield-break rate equals the heal need.
  - Kardia is pre-applied.
  - Cards are played on self.
- **RDM.**
  - Grand Impact (37006) costs 400 MP by analogy. Action 37006 is missing from skills.json, so the module adds it.
  - The module re-adds 7525/7526. These ids appear in `module_added_action_ids`.
- **VPR / PCT.**
  - VPR combo window is 30 s.
  - PCT canvases start painted.
- **BRD/MCH/DNC/RPR.**
  - Soul Voice, Repertoire and Esprit proc rates.
  - Rook/Queen cadence.
  - Wildfire hit value.
  - Apex Arrow interpolated between its potencies.
- **DRG.** The module patches `kit()` so 幻象衝 (7399) survives a replacedBy data bug at Lv74+.

Brackets below a job's real starting level are dropped (`assemble.START`, T3/INF): SAM/RDM 50, GNB/DNC 60, RPR/SGE 70, VPR/PCT 80, other jobs 30.

## Engine hooks requested by the module authors (not done; each is worked around inside the module)
- Engine calls `replace()`.
- Settable animation lock.
- `pre_apply`.
- Per-cast GCD recast override.
- Per-tick callback.
- Haste keyed by status name, with `s.hastes` available before `init`.
- Guaranteed crit+DH applying both factors.
- Shield key `percentOfHeal`/`percent` mismatch in `build_act`.
- `resourceAtLeast` deferred to the module.
- Search insert moves are evaluated after a reset, which wastes them; this limits SCH Lv70-71 by about 1.3%.

## Condition keys for the implementer (v2)
`condition-keys.json` lists, per job, the `gauge:` keys used in the shipped lists that fall outside the base vocabulary (examples: NIN `MUDRA/TCJ/KASSATSU/TRICK/忍氣`, SAM `SEN/MEIKYO/KENKI`, RDM `DUAL/MINMANA/STACKS`, SMN `DEMI/ATTUNE/RUBY`). Each key's meaning and the rule that updates it are in the job module's `gauge()` / `on_cast()` (`jobs/*.py`). The live engine needs the same state machine; rotation_to_strategy.py does not know these keys yet.
- `derived-rotations.json` v2.0.0 now has 630 brackets for 30 jobs, after dropping brackets below each job's starting level. All of them are labelled simulated.
- `replay_check.py` replays the top and middle bracket of every job; all 60 reproduce the stored pps.

## Fidelity per job (brackets)

| job | brackets | simulated | partial | pps at top bracket | main gaps |
|---|---|---|---|---|---|
| GLA | 11 | 11 | 0 | 111.06 |  |
| PLD | 32 | 32 | 0 | 265.94 |  |
| MRD | 10 | 10 | 0 | 111.9 |  |
| WAR | 33 | 33 | 0 | 274.73 |  |
| DRK | 29 | 29 | 0 | 305.79 |  |
| GNB | 18 | 18 | 0 | 317.8 |  |
| CNJ | 9 | 9 | 0 | 87.61 |  |
| WHM | 32 | 32 | 0 | 239.49 |  |
| SCH | 33 | 33 | 0 | 212.42 |  |
| AST | 31 | 31 | 0 | 190.98 |  |
| SGE | 16 | 16 | 0 | 225.3 |  |
| PGL | 11 | 11 | 0 | 129.33 |  |
| MNK | 28 | 28 | 0 | 283.1 |  |
| LNC | 10 | 10 | 0 | 118.14 |  |
| DRG | 29 | 29 | 0 | 348.52 |  |
| ROG | 12 | 12 | 0 | 113.61 |  |
| NIN | 29 | 29 | 0 | 370.73 |  |
| SAM | 23 | 23 | 0 | 383.56 |  |
| RPR | 16 | 16 | 0 | 348.45 |  |
| VPR | 11 | 11 | 0 | 407.5 |  |
| ARC | 12 | 12 | 0 | 85.23 |  |
| BRD | 30 | 30 | 0 | 246.37 |  |
| MCH | 31 | 31 | 0 | 302.5 |  |
| DNC | 19 | 19 | 0 | 210.01 |  |
| THM | 12 | 12 | 0 | 121.19 |  |
| BLM | 27 | 27 | 0 | 389.53 |  |
| ACN | 13 | 13 | 0 | 139.41 |  |
| SMN | 26 | 26 | 0 | 387.03 |  |
| RDM | 26 | 26 | 0 | 377.24 |  |
| PCT | 11 | 11 | 0 | 357.86 |  |

## Differences vs guide specs (|delta| > 1%, verified against the guide source)

Rows by status (guide-differences.json): verified 51, guide degraded (translation) 337, unreviewed 94. Only verified rows are listed; reasons in the next section.

| job | levels | derived pps | guide pps | gain % | casts per 180 s, derived minus guide |
|---|---|---|---|---|---|
| SCH | 70-71 | 143.18 | 0.0 | 14318000000.0 | 魔炎法 +66, 中度毒化 -66, 吸取能量 +8, 乙太超流 +3, 醒夢 +3 |
| NIN | 70-71 | 224.13 | 115.9 | 93.4 | 雙刃旋 -21, 絕風 -20, 旋風刃 +14, 雷遁之術 +13, 天之印 +13 |
| SCH | 100-100 | 212.42 | 144.24 | 47.3 | 極炎法 +20, 吸取能量 +9, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 92-93 | 195.89 | 134.24 | 45.9 | 極炎法 +18, 吸取能量 +12, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 94-95 | 212.42 | 147.39 | 44.1 | 極炎法 +18, 吸取能量 +12, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 96-97 | 212.42 | 147.39 | 44.1 | 極炎法 +18, 吸取能量 +12, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 98-99 | 212.42 | 147.39 | 44.1 | 極炎法 +18, 吸取能量 +12, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| GNB | 80-81 | 213.17 | 149.27 | 42.8 | 利刃斬 -11, 爆發擊 +10, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| GNB | 82-83 | 213.17 | 149.27 | 42.8 | 利刃斬 -11, 爆發擊 +10, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| SCH | 82-84 | 185.27 | 134.24 | 38.0 | 極炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 85-85 | 185.27 | 134.24 | 38.0 | 極炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 86-87 | 185.27 | 134.24 | 38.0 | 極炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 88-89 | 185.27 | 134.24 | 38.0 | 極炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 90-91 | 185.27 | 134.24 | 38.0 | 極炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 78-79 | 165.37 | 120.18 | 37.6 | 死炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 80-81 | 165.37 | 120.18 | 37.6 | 死炎法 +19, 吸取能量 +11, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 72-73 | 163.66 | 120.18 | 36.2 | 死炎法 +19, 吸取能量 +8, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 74-75 | 163.66 | 120.18 | 36.2 | 死炎法 +19, 吸取能量 +8, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| SCH | 76-77 | 163.66 | 120.18 | 36.2 | 死炎法 +19, 吸取能量 +8, 醒夢 +3, 乙太超流 +3, 連環計 +2 |
| GNB | 70-71 | 182.09 | 134.25 | 35.6 | 利刃斬 -8, 爆發擊 +7, 裂膛 +6, 穿目 +6, 猛獸爪 +6 |
| GNB | 72-75 | 182.09 | 134.25 | 35.6 | 利刃斬 -8, 爆發擊 +7, 裂膛 +6, 穿目 +6, 猛獸爪 +6 |
| GNB | 84-85 | 225.26 | 168.85 | 33.4 | 利刃斬 -11, 爆發擊 +10, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| GNB | 86-87 | 225.26 | 168.85 | 33.4 | 利刃斬 -11, 爆發擊 +10, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| GNB | 100-100 | 317.8 | 241.4 | 31.6 | 殘暴彈 -8, 利刃斬 -8, 迅連斬 -8, 裂膛 +6, 穿目 +6 |
| DRG | 60-61 | 168.5 | 130.14 | 29.5 | 直刺 +13, 龍尾大迴旋 -12, 龍牙龍爪 +12, 跳躍 +6, 櫻花怒放 -5 |
| DRG | 62-63 | 168.5 | 130.14 | 29.5 | 直刺 +13, 龍尾大迴旋 -12, 龍牙龍爪 +12, 跳躍 +6, 櫻花怒放 -5 |
| GNB | 76-79 | 195.93 | 151.36 | 29.4 | 裂膛 +6, 穿目 +6, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -5 |
| GNB | 90-91 | 243.59 | 188.24 | 29.4 | 殘暴彈 -8, 利刃斬 -8, 爆發擊 +8, 迅連斬 -7, 裂膛 +6 |
| GNB | 92-93 | 243.59 | 188.24 | 29.4 | 殘暴彈 -8, 利刃斬 -8, 爆發擊 +8, 迅連斬 -7, 裂膛 +6 |
| GNB | 88-89 | 217.1 | 173.23 | 25.3 | 利刃斬 -7, 猛獸爪 +6, 凶禽爪 +6, 裂膛 +6, 穿目 +6 |
| DRK | 68-69 | 169.42 | 136.54 | 24.1 | 血濺 +18, 吸收斬 -6, 重斬 -6, 噬魂斬 -6, 暗黑鋒 +1 |
| DRK | 70-73 | 169.42 | 136.54 | 24.1 | 血濺 +18, 吸收斬 -6, 重斬 -6, 噬魂斬 -6, 暗黑鋒 +1 |
| DRK | 74-79 | 180.06 | 145.69 | 23.6 | 血濺 +18, 吸收斬 -6, 重斬 -6, 噬魂斬 -6, 暗影鋒 +1 |
| GNB | 62-63 | 161.27 | 132.02 | 22.2 | 利刃斬 -9, 爆發擊 +7, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| GNB | 64-67 | 161.27 | 132.02 | 22.2 | 利刃斬 -9, 爆發擊 +7, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| GNB | 68-69 | 161.27 | 132.02 | 22.2 | 利刃斬 -9, 爆發擊 +7, 猛獸爪 +6, 凶禽爪 +6, 殘暴彈 -6 |
| GNB | 94-95 | 288.3 | 236.49 | 21.9 | 裂膛 +6, 穿目 +6, 猛獸爪 +6, 利刃斬 -6, 凶禽爪 +6 |
| GNB | 96-97 | 288.3 | 236.49 | 21.9 | 裂膛 +6, 穿目 +6, 猛獸爪 +6, 利刃斬 -6, 凶禽爪 +6 |
| GNB | 98-99 | 288.3 | 236.49 | 21.9 | 裂膛 +6, 穿目 +6, 猛獸爪 +6, 利刃斬 -6, 凶禽爪 +6 |
| DRK | 80-81 | 205.24 | 170.87 | 20.1 | 血濺 +18, 吸收斬 -6, 重斬 -6, 噬魂斬 -6, 暗影鋒 +1 |
| DRK | 82-83 | 205.24 | 170.87 | 20.1 | 血濺 +18, 吸收斬 -6, 重斬 -6, 噬魂斬 -6, 暗影鋒 +1 |
| GNB | 60-61 | 159.47 | 135.98 | 17.3 | 猛獸爪 +6, 利刃斬 -6, 凶禽爪 +6, 殘暴彈 -5, 迅連斬 -3 |
| DRK | 84-85 | 215.33 | 184.44 | 16.7 | 血濺 +18, 吸收斬 -6, 重斬 -6, 噬魂斬 -6, 暗影鋒 +1 |
| SCH | 66-69 | 145.13 | 127.42 | 13.9 | 魔炎法 +7, 吸取能量 +5, 醒夢 +3, 連環計 +2, 轉化 +1 |
| SCH | 60-61 | 133.42 | 118.6 | 12.5 | 吸取能量 +6, 氣炎法 +6, 醒夢 +3, 轉化 +1, 中度毒化 -1 |
| SCH | 62-63 | 133.42 | 118.6 | 12.5 | 吸取能量 +6, 氣炎法 +6, 醒夢 +3, 轉化 +1, 中度毒化 -1 |
| SCH | 64-65 | 143.15 | 127.42 | 12.3 | 魔炎法 +6, 吸取能量 +6, 醒夢 +3, 轉化 +1, 中度毒化 -1 |
| SCH | 54-55 | 132.51 | 118.6 | 11.7 | 氣炎法 +7, 吸取能量 +3, 醒夢 +3, 中度毒化 -1 |
| SCH | 56-57 | 132.51 | 118.6 | 11.7 | 氣炎法 +7, 吸取能量 +3, 醒夢 +3, 中度毒化 -1 |
| SCH | 58-59 | 132.51 | 118.6 | 11.7 | 氣炎法 +7, 吸取能量 +3, 醒夢 +3, 中度毒化 -1 |
| DRG | 40-44 | 130.2 | 117.89 | 10.4 | 跳躍 +6, 龍劍 +5, 開膛槍 +2, 貫通刺 -1, 直刺 -1 |

## Guide brackets the engine could not run faithfully

| job | levels | reason |
|---|---|---|
| PLD | 64-65 | atoms: dropped(situational atom): moving |
| MRD | 15-17 | atoms: dropped(situational atom): moving && not combat.in_melee_ran |
| WAR | 30-31 | atoms: dropped(situational atom): moving && not combat.in_melee_ran |
| WAR | 62-63 | atoms: burst.window; dropped(situational atom): moving && not combat.in_melee_ran |
| DRK | 90-91 | atoms: burst.window |
| CNJ | 4-7 | atoms: dropped(situational atom): moving |
| WHM | 30-31 | atoms: dropped(situational atom): moving |
| WHM | 72-73 | atoms: dropped(situational atom): moving / engine idles 16 s/180 s on the guide list |
| WHM | 74-75 | atoms: burst.window; dropped(situational atom): moving / engine idles 16 s/180 s on the guide list |
| WHM | 85-85 | atoms: burst.window; dropped(situational atom): moving / engine idles 17 s/180 s on the guide list |
| WHM | 92-93 | atoms: burst.window; dropped(situational atom): moving / engine idles 10 s/180 s on the guide list |
| SCH | 30-34 | atoms: dropped(situational atom): moving |
| SCH | 54-55 | atoms: dropped(situational atom): moving / engine idles 14 s/180 s on the guide list |
| SCH | 66-69 | atoms: burst.window; dropped(situational atom): moving / engine idles 14 s/180 s on the guide list |
| SCH | 70-71 | atoms: burst.window; dropped(situational atom): moving |
| SCH | 72-73 | atoms: burst.window; dropped(situational atom): moving / engine idles 45 s/180 s on the guide list |
| SCH | 100-100 | atoms: burst.window; dropped(situational atom): moving / engine idles 48 s/180 s on the guide list |
| AST | 30-33 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving; mp.pct<=80 / engine idles 47 s/180 s on the guide list |
| AST | 34-35 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving; mp.pct<=80 / engine idles 48 s/180 s on the guide list |
| AST | 40-43 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving; mp.pct<=80 / engine idles 44 s/180 s on the guide list |
| AST | 58-59 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving / engine idles 44 s/180 s on the guide list |
| AST | 62-63 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving / engine idles 42 s/180 s on the guide list |
| AST | 64-67 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving; mp.pct<=70; mp.pct<=80 / engine idles 44 s/180 s on the guide list |
| AST | 74-75 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; dropped(situational atom): moving; mp.pct<=70; mp.pct<=80 / engine idles 40 s/180 s on the guide list |
| AST | 90-91 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; cooldown.remaining:16552<=20s; dropped(situational atom): moving; mp.pct<=70 / engine idles 40 s/180 s on the guide list |
| AST | 98-99 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; cooldown.remaining:16552<=20s; dropped(situational atom): moving; mp.pct<=70 / engine idles 39 s/180 s on the guide list |
| AST | 100-100 | atoms: card.held:太陽神之衡 or card.held:戰爭神之槍; cooldown.remaining:16552<=20s; dropped(situational atom): moving; mp.pct<=70 / engine idles 38 s/180 s on the guide list |
| SGE | 70-71 | atoms: dropped(situational atom): moving; target.within(6) |
| SGE | 90-91 | atoms: dropped(situational atom): moving; dropped(situational atom): party.lowest.hp.pct<=70; target.within(6) |
| PGL | 15-17 | atoms: dropped(situational atom): not in_combat |
| MNK | 30-31 | atoms: dropped(situational atom): not in_combat |
| MNK | 80-81 | atoms: dropped(situational atom): not in_combat; gauge:太陰鬥氣 present; gauge:太陽鬥氣 present |
| DRG | 52-53 | atoms: burst.window |
| DRG | 56-57 | atoms: combo.last:3554|3556 |
| DRG | 64-67 | atoms: combo.branch.last:buff; combo.branch.last:pure|none; combo.last:3554|3556 |
| DRG | 70-71 | atoms: burst.window; combo.branch.last:buff; combo.branch.last:pure|none; combo.last:3554|3556 |
| DRG | 86-87 | atoms: combo.branch.last:buff; combo.branch.last:pure|none; combo.last:25771|84; combo.last:25772|88 |
| ROG | 15-17 | atoms: target.hp.pct>25 |
| NIN | 30-31 | atoms: dropped(situational atom): moving; mudra.charges>=2; position.rear; stealth.hidden / engine idles 0 s/180 s on the guide list |
| NIN | 35-37 | atoms: mudra.charges>=2 / engine idles 0 s/180 s on the guide list |
| NIN | 45-49 | atoms: mudra.charges>=2; position.rear / engine idles 0 s/180 s on the guide list |
| NIN | 54-55 | atoms: mudra.charges>=2; status.self:風纏 stacks<=3; status.self:風纏 stacks>=1; status.self:風纏 stacks>=4 / engine idles 0 s/180 s on the guide list |
| NIN | 62-63 | atoms: burst.window; mudra.charges>=2; status.self:風纏 stacks<=3; status.self:風纏 stacks>=1 / engine idles 0 s/180 s on the guide list |
| NIN | 90-91 | atoms: burst.window; dropped(situational atom): moving; mudra.charges>=2; status.self:風纏 stacks<=3 / engine idles 0 s/180 s on the guide list |
| SAM | 50-51 | atoms: sen.count<=1; sen.count==1; sen.count>=3; sen:月之閃 absent |
| SAM | 68-69 | atoms: sen.count<=1; sen.count==1; sen.count>=2; sen.count>=3 |
| SAM | 74-75 | atoms: burst.window; sen.count<=1; sen.count==1; sen.count>=3 |
| SAM | 100-100 | atoms: burst.window; sen.count<=1; sen.count==1; sen.count==2 |
| RPR | 82-83 | atoms: dropped(situational atom): time.since.combat.start<=0s |
| VPR | 80-81 | atoms: burst.window; combo.last:34606|34607; combo.last:34608|34609; combo.last:34620|34621|34622|34623|34624|34625 / engine idles 128 s/180 s on the guide list |
| VPR | 82-83 | atoms: burst.window; combo.last:34606|34607; combo.last:34608|34609; combo.last:34620|34621|34622|34623|34624|34625 / engine idles 120 s/180 s on the guide list |
| VPR | 86-87 | atoms: burst.window; combo.last:34606|34607; combo.last:34608|34609; combo.last:34621|34622 / engine idles 110 s/180 s on the guide list |
| VPR | 90-91 | atoms: burst.window; combo.last:34606|34607; combo.last:34608|34609; combo.last:34621|34622 / engine idles 108 s/180 s on the guide list |
| BRD | 52-53 | atoms: burst.window |
| BRD | 54-55 | atoms: burst.window; cooldown.remaining:3558<=2.5s |
| BRD | 90-91 | atoms: burst.window; coda.count>=1; cooldown.remaining:3558<=2.5s |
| MCH | 40-44 | atoms: not queen.active |
| MCH | 80-81 | atoms: burst.window; not queen.active |
| MCH | 90-91 | atoms: burst.window; cooldown.remaining:16500>=8s; not queen.active |
| MCH | 100-100 | atoms: burst.window |
| DNC | 70-71 | atoms: cooldown.remaining:15997>=6s; cooldown.remaining:15998<=10s; status.self:對稱投擲 present or status.self:非對稱投擲 present |
| DNC | 76-77 | atoms: cooldown.remaining:15997>=6s; status.self:對稱投擲 present or status.self:非對稱投擲 present |
| DNC | 92-93 | atoms: burst.window; cooldown.remaining:15997>=6s; status.self:對稱投擲 present or status.self:非對稱投擲 present |
| DNC | 100-100 | atoms: burst.window; cooldown.remaining:15997>=6s; status.self:對稱投擲 present or status.self:非對稱投擲 present; status.self:扇舞・終預備 present or status.self:扇舞・急預備 present |
| SMN | 66-69 | atoms: burst |
| SMN | 80-81 | atoms: ally_hp_pct<=75; burst; demi_next:bahamut; demi_next:phoenix |
| SMN | 100-100 | atoms: ally_hp_pct<=60; ally_hp_pct<=75; burst; demi_next:bahamut |
| RDM | 50-51 | atoms: combo:7527; combo:7528; in_melee; lower_mana:black |
| RDM | 58-59 | atoms: burst; combo:7527; combo:7528; in_melee |
| RDM | 60-61 | atoms: burst; combo:7527; combo:7528; in_combo |
| RDM | 68-69 | atoms: burst; combo:7527; combo:7528; combo:7529 |
| RDM | 80-81 | atoms: burst; combo:7525; combo:7526; combo:7527 |
| RDM | 86-87 | atoms: ally_hp_pct<=80; burst; combo:7525; combo:7526 |
| RDM | 90-91 | atoms: ally_hp_pct<=80; burst; combo:16530; combo:7525 |
| PCT | 80-81 | atoms: burst; canvas_empty:animal; canvas_empty:landscape; canvas_empty:weapon |
| PCT | 88-89 | atoms: ally_hp_pct<=80; burst; canvas_empty:animal; canvas_empty:landscape |

## AoE breakpoints: derived vs guide

| job | levels | derived aoe_min_targets | guide aoe_min_targets |
|---|---|---|---|
| GLA | 6-7 | 3 | 2 |
| GLA | 8-9 | 3 | 2 |
| GLA | 10-11 | 3 | 2 |
| GLA | 12-14 | 3 | 2 |
| GLA | 15-17 | 3 | 2 |
| GLA | 18-21 | 3 | 2 |
| GLA | 22-25 | 3 | 2 |
| PLD | 35-37 | 3 | 2 |
| PLD | 38-39 | 3 | 2 |
| PLD | 40-44 | 3 | 2 |
| PLD | 45-47 | 3 | 2 |
| PLD | 48-49 | 3 | 2 |
| PLD | 50-51 | 3 | 2 |
| PLD | 52-53 | 3 | 2 |
| PLD | 54-55 | 3 | 2 |
| PLD | 56-57 | 3 | 2 |
| PLD | 58-59 | 3 | 2 |
| PLD | 60-61 | 3 | 2 |
| PLD | 62-63 | 3 | 2 |
| PLD | 64-65 | 3 | 2 |
| PLD | 68-69 | 3 | 2 |
| PLD | 70-71 | 3 | 2 |
| PLD | 72-73 | 3 | 2 |
| PLD | 74-75 | 3 | 2 |
| PLD | 96-97 | 2 | 3 |
| PLD | 98-99 | 2 | 3 |
| PLD | 100-100 | 2 | 3 |
| MRD | 10-11 | 3 | 2 |
| MRD | 12-14 | 3 | 2 |
| MRD | 15-17 | 3 | 2 |
| MRD | 18-21 | 3 | 2 |
| MRD | 22-25 | 3 | 2 |
| WAR | 38-39 | 2 | 3 |
| WAR | 50-53 | 2 | 3 |
| WAR | 54-55 | 2 | 4 |
| WAR | 56-57 | 2 | 4 |
| WAR | 58-59 | 2 | 4 |
| WAR | 60-61 | 2 | 3 |
| WAR | 62-63 | 2 | 3 |
| WAR | 64-65 | 2 | 3 |
| WAR | 66-67 | 2 | 3 |
| WAR | 68-69 | 2 | 3 |
| WAR | 80-81 | 3 | 4 |
| WAR | 84-85 | 2 | 3 |
| WAR | 86-87 | 2 | 3 |
| WAR | 90-91 | 2 | 3 |
| WAR | 92-93 | 2 | 3 |
| WAR | 94-95 | 2 | 3 |
| WAR | 96-97 | 2 | 3 |
| WAR | 98-99 | 2 | 3 |
| DRK | 40-44 | 3 | 2 |
| DRK | 45-47 | 3 | 2 |
| DRK | 48-49 | 3 | 2 |
| DRK | 50-51 | 3 | 2 |
| DRK | 52-53 | 3 | 2 |
| DRK | 54-55 | 3 | 2 |
| DRK | 56-59 | 3 | 2 |
| DRK | 60-61 | 3 | 2 |
| DRK | 62-63 | 3 | 2 |
| DRK | 64-65 | 3 | 2 |
| DRK | 66-67 | 3 | 2 |
| DRK | 68-69 | 3 | 2 |
| DRK | 70-73 | 3 | 2 |
| DRK | 74-79 | 3 | 2 |
| DRK | 80-81 | 3 | 2 |
| DRK | 82-83 | 3 | 2 |
| DRK | 84-85 | 3 | 2 |
| DRK | 86-87 | 3 | 2 |
| DRK | 88-89 | 3 | 2 |
| DRK | 94-95 | 3 | 2 |
| GNB | 60-61 | 3 | 2 |
| GNB | 62-63 | 3 | 2 |
| GNB | 64-67 | 3 | 2 |
| GNB | 68-69 | 3 | 2 |
| GNB | 70-71 | 3 | 2 |
| GNB | 72-75 | 3 | 2 |
| GNB | 76-79 | 3 | 2 |
| GNB | 80-81 | 3 | 2 |
| GNB | 82-83 | 3 | 2 |
| GNB | 84-85 | 3 | 2 |
| GNB | 86-87 | 3 | 2 |
| GNB | 88-89 | 3 | 2 |
| GNB | 90-91 | 3 | 2 |
| GNB | 92-93 | 3 | 2 |
| WHM | 82-84 | 2 | 3 |
| WHM | 85-85 | 2 | 3 |
| WHM | 86-87 | 2 | 3 |
| WHM | 88-89 | 2 | 3 |
| WHM | 90-91 | 2 | 3 |
| WHM | 92-93 | 2 | 3 |
| WHM | 94-95 | 2 | 3 |
| WHM | 96-97 | 2 | 3 |
| WHM | 98-99 | 2 | 3 |
| WHM | 100-100 | 2 | 3 |
| SCH | 46-47 | 3 | 2 |
| SCH | 48-49 | 3 | 2 |
| SCH | 50-51 | 3 | 2 |
| SCH | 52-53 | 3 | 2 |
| SCH | 54-55 | 3 | 2 |
| SCH | 56-57 | 3 | 2 |
| SCH | 58-59 | 3 | 2 |
| SCH | 60-61 | 3 | 2 |
| SCH | 62-63 | 3 | 2 |
| SCH | 64-65 | 3 | 2 |
| SCH | 92-93 | 3 | 2 |
| SCH | 94-95 | 3 | 2 |
| SCH | 96-97 | 3 | 2 |
| SCH | 98-99 | 3 | 2 |
| SCH | 100-100 | 3 | 2 |
| AST | 45-45 | 3 | 2 |
| AST | 46-47 | 3 | 2 |
| AST | 48-49 | 3 | 2 |
| AST | 50-53 | 3 | 2 |
| AST | 54-57 | 3 | 2 |
| AST | 58-59 | 3 | 2 |
| AST | 60-61 | 3 | 2 |
| AST | 62-63 | 3 | 2 |
| AST | 68-69 | 3 | 2 |
| AST | 72-73 | 2 | 3 |
| AST | 74-75 | 2 | 3 |
| AST | 76-77 | 2 | 3 |
| AST | 78-79 | 2 | 3 |
| AST | 80-81 | 2 | 3 |
| AST | 82-84 | 2 | 3 |
| AST | 85-85 | 2 | 3 |
| AST | 86-87 | 2 | 3 |
| AST | 88-89 | 2 | 3 |
| AST | 100-100 | 2 | 3 |
| DRG | 56-57 | 2 | 3 |
| DRG | 58-59 | 2 | 3 |
| DRG | 60-61 | 2 | 3 |
| DRG | 62-63 | 2 | 3 |
| DRG | 82-83 | 2 | 3 |
| DRG | 84-85 | 2 | 3 |
| NIN | 35-37 | 3 | 2 |
| NIN | 38-39 | 3 | 2 |
| NIN | 40-44 | 3 | 2 |
| NIN | 45-49 | 3 | 2 |
| NIN | 50-51 | 2 | 3 |
| NIN | 52-53 | 2 | 3 |
| NIN | 54-55 | 2 | 3 |
| NIN | 56-61 | 2 | 3 |
| NIN | 62-63 | 2 | 3 |
| NIN | 64-65 | 2 | 3 |
| NIN | 66-67 | 2 | 3 |
| NIN | 68-69 | 2 | 3 |
| NIN | 70-71 | 2 | 3 |
| NIN | 72-73 | 2 | 3 |
| NIN | 74-75 | 2 | 3 |
| NIN | 76-77 | 2 | 3 |
| NIN | 80-81 | 2 | 3 |
| NIN | 84-87 | 2 | 3 |
| NIN | 88-89 | 2 | 3 |
| NIN | 92-93 | 3 | 2 |
| NIN | 94-95 | 3 | 2 |
| SAM | 50-51 | 4 | 3 |
| SAM | 52-53 | 4 | 3 |
| SAM | 54-55 | 2 | 3 |
| SAM | 56-59 | 4 | 3 |
| SAM | 60-61 | 4 | 3 |
| SAM | 62-65 | 4 | 3 |
| SAM | 66-67 | 4 | 3 |
| SAM | 70-71 | 4 | 2 |
| SAM | 72-73 | 4 | 2 |
| RPR | 76-77 | 3 | 2 |
| RPR | 78-79 | 3 | 2 |
| RPR | 80-81 | 3 | 2 |
| RPR | 82-83 | 3 | 2 |
| RPR | 84-85 | 3 | 2 |
| RPR | 86-87 | 3 | 2 |
| RPR | 88-89 | 3 | 2 |
| RPR | 90-91 | 4 | 2 |
| RPR | 92-93 | 4 | 2 |
| RPR | 94-95 | 5 | 2 |
| VPR | 90-91 | 4 | 3 |
| VPR | 92-93 | 4 | 3 |
| VPR | 94-95 | 4 | 3 |
| VPR | 100-100 | 2 | 3 |
| ARC | 18-19 | 3 | 2 |
| ARC | 20-23 | 3 | 2 |
| ARC | 24-24 | 3 | 2 |
| ARC | 25-29 | 3 | 2 |
| BRD | 30-31 | 3 | 2 |
| BRD | 32-34 | 3 | 2 |
| BRD | 35-37 | 3 | 2 |
| BRD | 38-39 | 3 | 2 |
| BRD | 40-44 | 3 | 2 |
| BRD | 45-49 | 3 | 2 |
| BRD | 50-51 | 3 | 2 |
| BRD | 52-53 | 3 | 2 |
| BRD | 54-55 | 3 | 2 |
| BRD | 56-59 | 3 | 2 |
| BRD | 60-61 | 3 | 2 |
| BRD | 62-63 | 3 | 2 |
| BRD | 64-65 | 3 | 2 |
| BRD | 66-67 | 3 | 2 |
| BRD | 76-77 | 2 | 3 |
| BRD | 78-79 | 2 | 3 |
| BRD | 80-81 | 2 | 3 |
| BRD | 82-83 | 2 | 3 |
| BRD | 84-85 | 2 | 3 |
| BRD | 86-87 | 2 | 3 |
| BRD | 88-89 | 2 | 3 |
| BRD | 90-91 | 2 | 3 |
| BRD | 92-93 | 2 | 3 |
| MCH | 35-39 | 3 | 2 |
| MCH | 50-51 | 2 | 3 |
| MCH | 52-53 | 2 | 3 |
| MCH | 58-59 | 2 | 3 |
| MCH | 60-61 | 2 | 3 |
| MCH | 62-63 | 2 | 3 |
| MCH | 64-65 | 2 | 3 |
| MCH | 70-71 | 4 | 3 |
| MCH | 94-95 | 2 | 3 |
| MCH | 100-100 | 2 | 3 |
| DNC | 60-61 | 3 | 2 |
| DNC | 62-65 | 3 | 2 |
| DNC | 66-67 | 3 | 2 |
| DNC | 68-69 | 3 | 2 |
| DNC | 70-71 | 3 | 2 |
| DNC | 72-75 | 3 | 2 |
| DNC | 76-77 | 3 | 2 |
| DNC | 78-79 | 3 | 2 |
| DNC | 80-81 | 3 | 2 |
| DNC | 82-83 | 3 | 2 |
| DNC | 84-85 | 3 | 2 |
| DNC | 86-87 | 3 | 2 |
| DNC | 88-89 | 3 | 2 |
| DNC | 90-91 | 3 | 2 |
| DNC | 96-97 | 3 | 2 |
| DNC | 98-99 | 3 | 2 |
| DNC | 100-100 | 3 | 2 |
| THM | 12-13 | 4 | 3 |
| THM | 14-14 | 2 | 3 |
| THM | 15-17 | 2 | 3 |
| THM | 20-25 | 4 | 3 |
| BLM | 30-34 | 2 | 3 |
| BLM | 35-39 | 2 | 3 |
| BLM | 40-41 | 2 | 3 |
| BLM | 58-59 | 2 | 3 |
| BLM | 86-89 | 2 | 3 |
| BLM | 90-91 | 2 | 3 |
| BLM | 94-95 | 2 | 3 |
| BLM | 96-97 | 2 | 3 |
| BLM | 98-99 | 2 | 3 |
| SMN | 30-34 | 4 | 3 |
| SMN | 35-39 | 4 | 3 |
| SMN | 40-43 | 2 | 3 |
| SMN | 44-44 | 2 | 3 |
| RDM | 80-81 | 4 | 3 |
| RDM | 82-83 | 4 | 3 |
| RDM | 90-91 | 4 | 3 |
| PCT | 80-81 | 2 | 3 |
| PCT | 82-83 | 2 | 3 |
| PCT | 84-85 | 2 | 3 |
| PCT | 86-87 | 2 | 3 |
| PCT | 88-89 | 2 | 3 |
| PCT | 90-91 | 2 | 3 |
| PCT | 92-93 | 2 | 3 |
| PCT | 96-97 | 2 | 3 |
| PCT | 98-99 | 2 | 3 |

## THM Lv1-15 casts per at-level field monster (mob HP = Mappy mode, T3)

| Lv | mob HP | weapon (WD) | Blizzard dmg | first mob: casts / s | chain avg: casts / s per mob | first-mob sequence |
|---|---|---|---|---|---|---|
| 1 | 44.0 | starter (8) | 20.0 | 3 / 7.0 | 3.0 / 7.0 | 暴雪 暴雪 暴雪 |
| 1 | 44.0 | typical (9) | 22.0 | 3 / 7.0 | 3.0 / 7.0 | 暴雪 暴雪 暴雪 |
| 1 | 44.0 | best (9) | 22.0 | 3 / 7.0 | 3.0 / 7.0 | 暴雪 暴雪 暴雪 |
| 2 | 51.0 | starter (8) | 19.8 | 3 / 7.0 | 2.8 / 6.5 | 火焰 火焰 火焰 |
| 2 | 51.0 | typical (9) | 21.8 | 2 / 4.5 | 2.4 / 5.5 | 火焰 火焰 |
| 2 | 51.0 | best (9) | 21.8 | 2 / 4.5 | 2.4 / 5.5 | 火焰 火焰 |
| 3 | 59.0 | starter (8) | 19.8 | 3 / 7.0 | 3.2 / 7.5 | 火焰 火焰 火焰 |
| 3 | 59.0 | typical (9) | 21.8 | 3 / 7.0 | 2.8 / 6.5 | 火焰 火焰 火焰 |
| 3 | 59.0 | best (9) | 21.8 | 3 / 7.0 | 2.8 / 6.5 | 火焰 火焰 火焰 |
| 4 | 68.0 | starter (8) | 19.6 | 3 / 7.0 | 3.4 / 8.04 | 火焰 火焰 火焰 |
| 4 | 68.0 | typical (9) | 21.6 | 3 / 7.0 | 3.2 / 7.54 | 火焰 火焰 火焰 |
| 4 | 68.0 | best (9) | 21.6 | 3 / 7.0 | 3.2 / 7.54 | 火焰 火焰 火焰 |
| 5 | 91.0 | starter (8) | 19.4 | 4 / 9.5 | 4.4 / 10.54 | 火焰 火焰 火焰 火焰 |
| 5 | 91.0 | typical (9) | 21.4 | 4 / 9.5 | 4.2 / 10.04 | 火焰 火焰 火焰 火焰 |
| 5 | 91.0 | best (11) | 25.3 | 3 / 7.0 | 3.4 / 8.04 | 火焰 火焰 火焰 |
| 6 | 108.0 | starter (8) | 19.4 | 5 / 12.0 | 5.0 / 12.48 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 6 | 108.0 | typical (11) | 25.3 | 4 / 9.5 | 4.0 / 9.5 | 暴雪 雷電 星靈移位 火焰 火焰 |
| 6 | 108.0 | best (11) | 25.3 | 4 / 9.5 | 4.0 / 9.5 | 暴雪 雷電 星靈移位 火焰 火焰 |
| 7 | 124.7 | starter (8) | 21.2 | 5 / 12.0 | 5.0 / 12.48 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 7 | 124.7 | typical (11) | 27.0 | 4 / 9.5 | 4.2 / 10.0 | 暴雪 雷電 星靈移位 火焰 火焰 |
| 7 | 124.7 | best (11) | 27.0 | 4 / 9.5 | 4.2 / 10.0 | 暴雪 雷電 星靈移位 火焰 火焰 |
| 8 | 144.0 | starter (8) | 21.2 | 6 / 14.5 | 6.0 / 14.58 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 |
| 8 | 144.0 | typical (11) | 27.0 | 5 / 12.0 | 5.0 / 12.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 8 | 144.0 | best (11) | 27.0 | 5 / 12.0 | 5.0 / 12.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 9 | 166.3 | starter (8) | 21.0 | 6 / 14.5 | 6.4 / 16.34 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 |
| 9 | 166.3 | typical (11) | 26.7 | 5 / 12.0 | 5.4 / 13.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 9 | 166.3 | best (13) | 30.5 | 5 / 12.0 | 5.0 / 12.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 10 | 192.0 | starter (8) | 21.0 | 7 / 17.0 | 7.4 / 18.24 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 火焰 |
| 10 | 192.0 | typical (13) | 30.5 | 5 / 12.0 | 5.4 / 13.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 10 | 192.0 | best (13) | 30.5 | 5 / 12.0 | 5.4 / 13.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 11 | 207.3 | starter (8) | 21.0 | 8 / 19.5 | 8.2 / 20.12 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 火焰 火焰 |
| 11 | 207.3 | typical (13) | 30.5 | 6 / 14.5 | 5.8 / 14.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 |
| 11 | 207.3 | best (15) | 34.3 | 5 / 12.0 | 5.0 / 12.48 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 12 | 223.8 | starter (8) | 20.8 | 8 / 19.5 | 8.4 / 21.18 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 火焰 火焰 |
| 12 | 223.8 | typical (15) | 34.0 | 5 / 14.5 | 5.4 / 13.58 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 12 | 223.8 | best (16) | 35.9 | 5 / 12.0 | 5.4 / 13.08 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 13 | 241.6 | starter (8) | 23.1 | 8 / 19.5 | 8.2 / 20.42 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 火焰 火焰 火焰 |
| 13 | 241.6 | typical (16) | 38.5 | 5 / 12.0 | 5.4 / 13.08 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 13 | 241.6 | best (20) | 46.2 | 5 / 12.0 | 5.0 / 12.04 | 暴雪 雷電 星靈移位 火焰 火焰 火焰 |
| 14 | 260.8 | starter (8) | 22.9 | 9 / 22.6 | 8.8 / 22.18 | 火焰 雷電 火焰 火焰 火焰 火焰 火焰 星靈移位 暴雪 暴雪 |
| 14 | 260.8 | typical (16) | 38.2 | 6 / 14.5 | 5.6 / 13.82 | 火焰 雷電 火焰 火焰 火焰 火焰 |
| 14 | 260.8 | best (20) | 45.8 | 5 / 12.0 | 5.0 / 12.32 | 火焰 雷電 火焰 火焰 火焰 |
| 15 | 281.6 | starter (8) | 22.9 | 10 / 24.5 | 9.4 / 23.32 | 火焰 火焰 火焰 火焰 火焰 火焰 雷電 星靈移位 暴雪 暴雪 暴雪 |
| 15 | 281.6 | typical (20) | 45.8 | 5 / 12.0 | 5.2 / 12.82 | 火焰 火焰 火焰 火焰 火焰 |
| 15 | 281.6 | best (24) | 53.4 | 5 / 12.0 | 4.6 / 11.0 | 火焰 火焰 火焰 火焰 火焰 |

Sensitivity (mob HP x1.5, typical weapon): Lv1 4 casts/9.5s, Lv2 3 casts/7.0s, Lv3 4 casts/9.5s, Lv4 4 casts/9.5s, Lv5 5 casts/12.0s, Lv6 5 casts/12.0s, Lv7 6 casts/14.5s, Lv8 6 casts/14.5s, Lv9 7 casts/17.0s, Lv10 7 casts/17.0s, Lv11 8 casts/19.5s, Lv12 8 casts/19.5s, Lv13 7 casts/17.0s, Lv14 8 casts/20.1s, Lv15 8 casts/20.1s

## Parse coverage

Actions 1330, level brackets 2100; brackets with an unread fragment: 736 before -> 441 after the derive regexes; traits 455, with unread text 84.
Most frequent unread fragments: 發動部分技能後，該技能發生變化 (9); 目標身中部分弱化效果或處於非戰鬥狀態時無效 (7); 若已經附加死亡烙印狀態，則 (6); 神聖魔法效果提高與安魂祈禱狀態並存時，優先適用神聖魔法效果提高的效果 (5); 進入跳舞模式 (5); 對目標造成束縛效果 (4); 進入戰鬥狀態後效果消失，並且戰鬥狀態下也無法重新生效 (4); 在處於靈極冰狀態時只會解除該狀態 (4); 當 | ，根據附加的脈輪發動必殺技 (4); 2種脈輪：發動翻天腳 (4); 發動物理攻擊 (4); 彈唱賢者的敘事謠 (4); 該追加效果在賢者的敘事謠狀態下持續發動 (4); 根據自身附加的乙太發動對應的技能 (4); 隱藏自己的身形，大多數敵人都無法發現自己 (4)


## Ranked differences with reasons
**THM casts-to-kill (owner's memory: about 4 casts ≈ 10 s).** With the starter or typical weapon the engine gives 4 casts / 9.5 s at Lv5-7 and 2-3 casts / 4.5-7 s at Lv1-4. From Lv8 to Lv15 a level-typical weapon gives 5-6 casts / 12-14.5 s. The cast count excludes 星靈移位, and the 雷電 DoT ticks can land the kill. If the starter staff (WD 8) is kept to Lv15, this rises to 10 casts / 24.5 s. Assumptions: Mappy-mode HP (T3), weapon-only gear, no auto-attack. Lv5-7 matches the owner's memory, and later levels are within about 1.5x of it.

**v2 note.** pps figures include the party window (INF ×1.15 for 20 s every 120 s), so they are higher than v1. Comparisons below were made under the same engine for derived and guide.

The auto-generated table above lists every bracket where the guide is "runnable" and the two differ by more than 1%. Most of those rows are **translation artefacts**, as the job-module work showed:
- Guide atoms such as `mudra_sequence`, `combo.branch.*`, `burst.window`, `coda.count`, `cooldown.remaining:*`, card/`mp.pct`, Sen and canvas atoms, and demi steps cannot be read. The entries that use them are disabled, so the guide runs degraded.
- Examples: NIN without ninjutsu, DRG Lv64+, MNK never Blitzing (button 25764), SMN Lv80+ without demis, SAM/VPR/RDM/PCT, BRD/MCH/DNC/RPR, and WHM/CNJ, where `target.boss` became unconditional DoT spam.

Those rows are **not** corrections. Only the rows below were checked against the guide source (every list in the bracket) or re-run with a hand-corrected translation of the guide.

### Differences, ranked
Labels used below:
- **verified-structure:** the guide source lacks the entry, or orders it after an unconditional filler. This was checked by searching every list in the bracket or by printing the translated guide list.
- **agent-reported:** a job-module agent re-translated the guide by hand. Whether that run used the same party-window setting (×1.15) as the derived run was not re-verified, so treat the percentage as indicative only.

Rows marked verified-structure are flagged `status: verified` in `guide-differences.json`. Percentages are v2, windowed, from the table above.
1. **DRG Lv60-63 (+29.5%), verified-structure.** Bracket DRG.b5 has no 直刺 step and no 跳躍 (it says "Chain rules as DRG.b4" but does not include them).
2. **GNB Lv60-100 (+17 to +43%), verified-structure for the order.** 猛獸爪 and 凶禽爪 come after the unconditional 利刃斬, so they are never reached. Part of the gap may come from the guide's `gauge:晶壤` atom not reading the module's cartridge gauge; this is not traced.
3. **DRK Lv68-85 (+17 to +24%), verified-structure.** 血濺 comes after the unconditional 重斬.
4. **SCH Lv54-100 (+12 to +47%), verified-structure.** The guide has no Lucid Dreaming and idles for MP. At Lv70-71 its DoT name does not resolve, so the guide scores 0.
5. **NIN Lv70 (+93% vs the stored guide; +16% agent-reported vs a re-translation), verified-structure.** The guide has no 天地人 at Lv70.
6. **DRG Lv40-44 (+10.4%), verified-structure.** Bracket DRG.b2 has no 跳躍.
7. **MCH Lv30-31, verified-structure.** Bracket MCH.b1 has no 虹吸彈.
8. **RDM Lv6-9 (+5.3%), verified-structure.** The guide never uses 短兵相接 (Action 7506: potency 130, 2 charges).
9. **Agent-reported, not re-verified:**
   - WHM Lv70: +11.8%; lilies spent on 安慰之心.
   - AST Lv70/90: +11.0% / +7.4%. AST Lv100 +15.1% is unexplained, possibly a settings mismatch.
   - NIN Lv50/90/100: +4 to +7%; 水遁 is prepared before Trick.
   - ACN: about +3%; the Ruin window is wasted.
   - SMN Lv45: the Garuda summon is potency 100.
   - SCH Lv30: +1.3%; early DoT recast.
10. **BLM (+2 to +5%) and THM Lv6-25 (+2 to +3.5%), from v1 runs.**
    - Earlier phase switches and more 大暴雪.
    - The guide re-casts 魔紋步 far more often.
    - BLM now ships both Umbral-Ice orderings in `ui_order_variants`. Example Lv44: after 196.3 vs before 189.0 pps, each with its own list.
11. **Reclassified as translation artefacts:**
    - ROG Lv18-29: the guide has 攻其不備 only in its untranslated opener.
    - MNK: the Blitz button 25764 is never resolved.
    - WAR Lv96+: cooldown-group mismatch on 7389.
    - DRG Lv64+: `combo.branch.*` atoms.
    - SMN Lv80+: demi steps.
    - BRD/MCH/DNC/RPR/SAM/VPR/RDM/PCT higher levels.
    - WHM/CNJ: `target.boss`.
12. **Not traced:** WAR Lv35-50 and 70-78 (1-2%), GNB Lv50-56 (5%), and the 91 "unreviewed" rows in `guide-differences.json`.


## Limit breaks (Part 3; details in `lb-pets/limit-breaks.json`, `lb-pets/limit-breaks-notes.md`)
- **Rows (T1).** 31 LB Action rows (ClassJob columns 28-30 = index.json limitBreakActionIds; BLU has none).
  - Tank 197-199: -20% for 10 s, -40% for 15 s, -80% for 12 s.
  - Melee 200-202: potency 2400 / 5250 / 9000.
  - Caster 203-205: potency 1650 / 3600 / 6150, ground circle with radius 8 / 10 / 15 m and cast 2 / 3 / 4.5 s.
  - Healer 206-208: heals 25% / 60% / 100%, and LB3 also raises.
  - Job LB3 rows and ranged-physical 4238/4239 have empty ActionTransient text, so their effect values are INF/T3.
- **Availability (v2; full rule in `lb-pets/limit-breaks-notes.md`, "Availability rule").**
  - Party of 4 or more only (T1 HowToPage 240-243). The gauge is shared.
  - Bar count (T3): light party 1 bar, plus a 2nd at the final boss; full party 3; alliance raid one gauge per party.
  - Quest battles are 1-player content (T1). Trust and Duty Support NPC LB rows exist (T1 rows). That these rows are the NPCs' LBs is INF, and which NPC fires them and when is T3.
  - PvP uses a separate per-player LB.
  - "Duties only, no field LB" is the owner's project rule; retail is unconfirmed.
- **Presentation.** The Action id alone selects the animation, VFX and camera. LB1/LB2 are shared per role and LB3 is job-unique. Keys resolve for 31/31 rows.
- **Client.** The gauge goes through ActorControl category 505, which is static exe evidence and untested. Firing uses an Effect packet with the LB action id.
- **Repo.** `src/Reimagined.Combat/LimitBreak.cs` has a gauge, a manual command and an auto rule. Its fill formula, its 0.25 damage scale and the single bar it grants solo are project rules, not the original. Only the THM/BLM LB has parsed data.
  - Tank, healer, ranged-physical and job LB3 have no handler.
  - No client wire is documented: there is no LB gauge message, addon name or opcode.
- **Auto policy (INF from the text).**
  - Never solo.
  - The healer LB fires when 2 or more members are dead (1 or more in a light party).
  - The tank uses the lowest tier that covers a telegraphed lethal raidwide.
  - Otherwise a DPS fires it as a kill shot or in burst. Prefer ranged-physical (shortest lock), then caster on stacked packs. Melee fires only on a stationary boss.
  - One LB at a time.

## Pets and summons (Part 4; details in `lb-pets/pets.json`, `lb-pets/pets-notes.md`)
- **Pet sheet (T1).** Columns 1-8 are pet-side Action ids; columns 9-14 are PetAction command ids (回收 / 跟隨 / 移動 / 待命 / 截擊 / 等待指示 / 自主戰鬥 / 協助戰鬥). 14 mechanics are recorded, with tooltip potencies (e.g. Akh Morn 7449 1300, Queen 16503 340-680, Rook 7416 160-320, Earthly Star 7440/7441 205/310) and an auto rule each.
- **Rotation engine.** Pet and demi actions need states the text parser cannot read (e.g. "亞靈神巴哈姆特顯現中"). They are never assumed available, and the bracket is labelled `partial`. In v1, SMN, SCH, MCH from Lv40, DRK Living Shadow, AST cards and NIN mudras/Bunshin had no trustworthy pps. v2 simulates them in the job modules via `sim.schedule`; `metrics.pet_pps` gives the pet share. Pet cadence and delay are INF in each module header.
- **Chocobo.** Taken from the Buddy sheets (3 stances, 10-level skill trees). Gysahl Greens last 30 min (T3). It is field only.
- **Trust / Duty Support.** DawnContent lists 67 duties; there is no local behaviour data.
- **Client unknowns.** The pet hotbar/command packets, pet action packets, the chocobo spawn subkind and pet HP sync.

## Notes for the implementer
- **Atoms `tools/job_audit/rotation_to_strategy.py` does not accept.** The derived lists use some atoms that `convert_condition` rejects:
  - `afford:<id>`: MP covers the cost under the AF/UI rules;
  - `combo.step.hitN`: comes only from translated guide entries;
  - the THM/BLM gauge names `gauge:AF / UI / UH / POLY / POLYGAP / PARADOX / AS / TH (雲砧) / FS (火苗) / SW`. They pass the regex but need gauge keys in the engine.

  Everything else is the physical-dps vocabulary.
- **Conditions are only the decision part.** Usability (text requirements, MP, cooldown, charges) is checked by the engine before a condition is evaluated. A list may therefore end in a `true` entry that is not castable at every moment, e.g. Holy Spirit when MP is short.
- **Party vs solo lists.** `st_priority` is the long-fight list with positionals hit. When the solo optimum differs, `solo_st_priority` is the list for field monsters (front-loaded and without positionals). The monster faces the player, and no text gives a positional except True North (真北: "一定時間內無視技能的方向要求"). True North was not used solo because its 45 s charge cost competes with nothing at field TTK. This is INF.
- **Tank and healer duties.** Static mitigation, shield and heal values with a text-derived use rule are in `role-duties.json`; healer heals are not simulated. Interrupt, stun, taunt and stance ladders stay as in `work/lane-rotations/tanks-healers`.

## Unknowns and gaps
- Monster HP is a T3 observation cluster for Lv ≤ 50 only. Levels above 50 have no local level mods, so no casts-to-kill is given there. Gear other than the weapon is ignored, and crit/DH/DET are at base.
- The animation lock (0.6 s) and the combo window (30 s) are INF. DoT snapshotting is INF. The MP tick (200 per 3 s) is T3. The Lucid Dreaming value (55 -> 550 per tick) is INF.
- Gauge-heavy kits (songs, cards, mudras, Kenki/Sen, dances, Lily, Addersgall, Aetherflow) are now driven by the job modules (v2). Their per-module INF assumptions are listed in each `jobs/*.py` header. BLU is not modelled.
- Party buffs use the v2 fixed 2-minute window (INF). Real cross-job alignment is not simulated.
- Healing uses the v2 duty model (INF parameters). Enmity is not simulated. Movement is not simulated (no `moving` entries in the derived lists; movement rules stay as in the guide specs).
