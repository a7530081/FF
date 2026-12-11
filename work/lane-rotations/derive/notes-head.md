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
