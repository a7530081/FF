# Automatic rotation design (research and design only)

Status: design document, written 2026-12-06. Plan steps 2, 4, 5 and 6 were implemented in the rules on 2026-12-06 (see 4.2); everything else is still design. Nothing here has been verified in the original client or played; the evidence is engineering checks only.
Scope: how the player's auto-casting (AUTO) and AI party members decide the next action, for every job, from "currently owned legal actions". Part 1 surveys open-source tools, Part 2 records what our code does today, Part 3 is the design, Part 4 the ordered plan and open questions. Appendices carry the generated per-job outlines and the Action id table.

Evidence labels used throughout:
- `read` = I fetched the file and read the summary the fetch tool returned (see the caveat below).
- `inferred` = my reading of the above, or a number the fetch summary hedged.
- `implementation_choice` = my own decision for this project, no external source.
- `project-data` = already recorded in this repository (`data/jobs/rotations/*.json`, `docs/job-rotations.md`, `data/jobs/generated/*/actions.json`).

Caveat on Part 1. The web tool returns a model-written summary of each file, not the raw text. I asked it for paraphrase only, no code. Constants it explicitly hedged ("likely", "presumably") are listed as `inferred`. No source code was copied; GPL/AGPL material was not needed (the one GPL repository found is archived and was not read).

---

## 1. Survey of established tools

### 1.1 Sources read

| Tool | Repository | Revision read (UTC) | Licence | Files read |
|---|---|---|---|---|
| RotationSolver Reborn (RSR) | https://github.com/FFXIV-CombatReborn/RotationSolverReborn | main @ `ab85a41d0d`, 2026-12-01 04:05 | LGPL-3.0 (GitHub API) | `Rotations/Core/CustomRotation_Invoke.cs`, `_GCD.cs`, `_Ability.cs`; `Engine/Helpers/ActionHelper.cs`; `Engine/State/DataCenter.JobAndGcd.cs`, `DataCenter.Combat.cs`; `Rotations/Magical/BlackMage/BLM_Reborn.cs`; `Healer/WhiteMage/WHM_Reborn.cs`; `Tank/Warrior/WAR_Reborn.cs` |
| BossMod Reborn (BMR) | https://github.com/FFXIV-CombatReborn/BossmodReborn | main @ `30dea8fa25`, 2026-12-05 01:00 | BSD-3-Clause (GitHub API) | `Autorotation/RotationModule.cs`, `PartyHealth.cs`, `Standard/xan/Basexan.cs`, `xan/Casters/BLM.cs`, `xan/Healers/WHM.cs`, `xan/AI/AIBase.cs`, `AI/Healer.cs`, `AI/Tank.cs`, `Standard/veyn/VeynWAR.cs` |
| BossMod (upstream of BMR) | https://github.com/awgil/ffxiv_bossmod | pushed 2026-12-05 | BSD-3-Clause (GitHub API) | not read separately; BMR is a fork with extra modules |
| WrathCombo | https://github.com/PunishXIV/WrathCombo | main @ `e34e8b8489`, 2026-12-02 15:01 ("1.0.4.29") | BSD-3-Clause, "Copyright (c) 2024, Puni.sh" (LICENSE file read) | `AutoRotation/AutoRotationController.cs`, `Combos/PvE/WHM/WHM.cs`, `Combos/PvE/BLM/BLM.cs` (Simple Mode only; helper files not read) |
| XIVSlothCombo | https://github.com/Nik-Potokar/XIVSlothCombo | archived, last push 2024-11-21 | GPL-3.0 (GitHub API) | not read. Wrath is commonly described as its successor; I did not verify that lineage. Behaviour was taken from Wrath instead. |
| AEAssist | no public repository found by one web search | n/a | unknown | not read, not described |
| The Balance, Black Mage basic guide | https://www.thebalanceffxiv.com/jobs/casters/black-mage/basic-guide/ | page says patch 7.4, updated 2025-12-19 | guide text, paraphrased only | read once; other jobs' Balance guidance is already summarised in `docs/job-rotations.md` section 3 |
| Official job guides (TC and NA) | ffxiv.com.tw, na.finalfantasyxiv.com | n/a | n/a | per `docs/job-rotations.md` section 3 they contain skills and gauge text only, no rotations. They support mechanics, not priorities. |

Not found or not read: any simulated-lookahead optimiser (none of the modules read use one), RSR's time-to-kill tracker (`TimeToKillTracker`, defined in a file I did not read), BMR's `ActionQueue` and `SelectDotTarget` internals, Wrath's `CanWeave`/`DottableEnemy` helpers, XIVSlothCombo.

### 1.2 Architecture comparison

| Question | RSR | BMR (xan, veyn modules plus AI modules) | Wrath |
|---|---|---|---|
| Overall model | Priority chain of virtual hooks on one `CustomRotation` class; every job overrides the hooks it needs. `TryInvoke` runs per frame. read | One module per job fills a priority queue each frame (`PushGCD`/`PushOGCD` with numeric priority); the framework keeps the best GCD. Role behaviours (tank, healer AI) are separate modules that run beside the job module. read | A shared auto-rotation controller ticks, picks a heal or DPS target, then asks each job's "combo" function what the replaced button should become. Per-job code is a button-replacement priority list. read |
| GCD vs oGCD | The GCD candidate is computed first. If `CanUseGCD` (GCD remaining at or below a look-ahead of default GCD length times a config factor) the GCD is returned. Otherwise the oGCD chain `Ability(nextGCD)` is tried and, if nothing fits, the GCD is returned anyway. If no GCD exists an oGCD-only pass runs. read | GCD priority is `High + prio` (default prio 2), oGCD `Low + prio` (default 1); priority 0 means skip. A job's `Exec` decides what to push; the framework picks. read | Abilities are gated by remaining animation lock against a configurable queue window; GCDs by remaining GCD against the same window. Weave checks (`CanWeave`) are inside the job combos. read, thresholds not seen |
| Weave window | No oGCD in the last 0.5 s before the next GCD; no oGCD while casting; `NextAbilityToNextGCD` = GCD remaining minus animation lock. The live animation lock is read from the game. read | `CanWeave(cooldown, actionLock, extraGCDs, extraDelay)`: true when max(cooldown, current lock) + the action's lock + an estimated lock delay fits inside the GCD remaining (plus whole extra GCDs). Slidecast time = cast minus 0.5 s. read | animation lock vs queue window; exact numbers not in the files read. |
| Typical lock constant | not defined in files read (live value) | not defined in files read (live value, plus an estimated delay passed in) | not seen. Our own data uses 0.6 s (`data/jobs`, 4 occurrences of `animationLockSeconds`). |
| Lookahead / state machine / priority | Priority chain with guard conditions. No simulation found. | Priority list with feasibility lookahead (`CanFitGCD`, `CanWeave`). The BLM module carries a code comment saying a priority system fits Black Mage badly because of its MP cutoffs, so each GCD push carries an `mpCutoff`. read | Fixed priority chain. |
| Burst alignment | Optional "burst" flags; WHM delays Presence of Mind until 3 GCDs have been used and Assize until 4 in the opener. read | `EstimateRaidBuffTimings` gives (buff left, buff in); WAR spends gauge during raid buffs or a potion window, otherwise conserves except near overcap. read | WHM: Presence of Mind after 3 GCDs, Assize when a target is within 20 y. read |
| Resource pooling | MP cutoffs in BLM (see 1.3); Lily spent at max or "near full" (2 lilies and the third within 3 GCDs, configurable). read | Gauge thresholds in numbers (WAR: Infuriate only at or below 50 gauge; overcap checks at 100, or 50 if Infuriate is due). read | Lily overcap check on the gauge timer. read |
| AoE switch | Count of hostiles around a chosen centre; BLM thresholds listed in 1.3; "NoNewHostiles" option avoids pulling extra mobs. read | `NumAOETargets` counts priority targets inside the action's splash; strategies can force AoE or single target. WAR: Overpower line at 3 or more; Steel Cyclone/Decimate needs 4 targets in the middle levels, otherwise 3; Holy at 2 from Lv70, 3 below (the code has a TODO on breakpoints). read | Chooses the target hitting the most enemies; AoE is used only if it meets a configured target count and hits at least as many as single target. read |
| Target selection | Several modes; AoE centre chosen by count. | `SelectPrimaryTarget` keeps the current target in range else first priority target; `SelectTarget` scores candidates by priority targets inside the AoE shape (a forbidden target inside scores 0); `SelectDotTarget` picks DoT targets by timer. read, scoring internals not read | Highest/lowest max or current HP, tank target, nearest, furthest; hostile, alive, in LOS, not invincible, within max distance. read |
| Movement | BLM fallback order (see 1.3). | Instant chain for BLM (Polyglot, then proc Fire III, then Despair, then Thunder); the movement flag itself is only stored and the job decides. veyn WAR accepts `isMoving` but does not use it. read | Any action with a cast time is skipped while moving unless an orbwalker is present. read |
| Time to kill | BLM refuses Thunder when the target is inside a 9 s window. RSR's tracker is elsewhere (not read). read for the 9 s | WHM states it does not DoT dying enemies, through `SelectDotTarget` (internals not read, so the estimator is unverified). BLM module: "no explicit TTK condition". read | Simple Mode has no TTK argument in the files read. |
| Downtime / pre-pull | Fire III (Fire below Lv35) during countdown; Umbral Soul after 1.5 s with no hostile in range while in combat, 4 s idle out of combat; WHM Stone when remaining time is below cast plus lead; Regen on tank at 5 to 3 s. read | `PretendCountdown` adds a random 0.5 to 1.5 s lockout after the pull starts. read | Pre-emptive Regen on the focus target when out of combat; refreshes at 5 s left. read |
| Interrupt / stun | Interrupt hook in the GCD and oGCD chains. read | Tank AI: Interject (or Low Blow for stuns) when the charge is ready, an in-combat enemy flagged interruptible is casting and is within 3 y; only enemies already in combat are considered, "to avoid aggroing" deep-dungeon casters. Arm's Length when more than one enemy auto-attacks the tank. read | not in files read |
| Tank mitigation | Single-target defence order for WAR: Damnation/Vengeance when Rampart is cooling down or was used over 60 s ago; Rampart otherwise or when Vengeance is locked; Reprisal last; Raw Intuition/Bloodwhetting under 70% HP with enemies in range; Thrill under 60%; Equilibrium under 60% unless Holmgang. read | By predicted HP: under 80% a short mitigation, under 60% pick one of long/Rampart/short with a 1 s deadline, at or below 0 an invulnerability (WAR, MRD, DRK only, because PLD/GNB mitigation lacks application-delay protection). Raidwide within 5 s queues party mitigation, tankbuster on an ally within 4 s queues ally mitigation. WAR extras: Bloodwhetting under 75%, Thrill and Equilibrium under 50%. read | not in files read |
| Provoke | `ProvokeGCD/ProvokeAbility` hooks. read | Targets an enemy that is not a FATE mob, is at or above the invincible-priority tier and is targeting a non-tank. Ranged pull used when the primary target is 5 to 20 y away and Inner Release/Berserk is absent. read | not in files read |
| Healing, thresholds | Hooks `HealSingle*`, `HealArea*`; idle healing option when nothing else to do; WHM: Benediction below 30% (configurable), Divine Benison, Tetragrammaton, Asylum only when still. GCD order: Solace, Regen (only if target above 30%), Cure II, Cure; area: Rapture, Medica II/III while fewer than half the party have it, Cure III, Medica. read | Predicted-HP model (below). WHM thresholds: Cures below 50%, Tetragrammaton at the same point, Benison below 75% predicted, area heal at 75% average. Heal mode "Enabled / Babysit (tank's target only) / Disabled". read | Single heal threshold per target state (normal, regen present, Excogitation present). Simple WHM single-target order: Benediction at or below 20%, Tetragrammaton at or below 50%, Esuna at or above 40% with a cleansable debuff, Lucid, Asylum if still 5 s, Regen at or above 40%, Benison, Aquaveil on tank, Temperance, Solace, Thin Air at 2 charges, Cure II. Area: Assize, Asylum, Temperance and Plenary at 70% average, Liturgy at 50%, Rapture, Cure III when 75% of the party is in range, Medica II, Medica. Raidwide casts scale: 3 at 30% average or less, 2 at 60%, else 1. read |
| Predicted HP / emergency | `DPSTaken` = damage ratio over the last 5 s divided by (span + 2.5 s); party HP stats cached 15 ms; pending heals blended into the ratio. read | `PartyHealth`: predicted ratio starts from the game's pending ratio; each predicted damage event removes 30% of max HP for members in its mask; a member whose pending damage is at least max HP is excluded ("no heal can save them"); members with no-heal statuses excluded; Doom forces 0.01. Area heal chosen when the standard deviation of HP ratios is at most 0.25 and the average is under the threshold; otherwise the lowest member gets a single-target heal. read | Targets with true invulnerability are sorted last. Candidate heal target must be alive, within 30 y, in LOS, under its threshold. AoE heal needs a minimum count under an average threshold within 20 y. read |
| Raise | `RaisePlayerFirst` option puts raise before heals; Swiftcast used for raise. read | Modes none / Swiftcast only / slowcast (Swiftcast then raise if its next charge is over 8 s away) / hardcast; skip targets with a resurrection-restriction status; WHM uses Thin Air first. read | Target must be dead over 2 s, within 30 y, no raise status; use Swiftcast if the job needs it or wait until stationary; WHM raise: if Swiftcast is unavailable use Thin Air first, else Raise. read |
| Level / learned actions | `Role`/`IBaseAction` checks (not read in detail). inferred: each action carries its level. | `ActionUnlocked`, `TraitUnlocked`, option `MinLevel/MaxLevel`. read | The controller takes the first candidate id that is learned and not blocked, then lets the combo transform it. read |
| Gauge state | Read from the game's gauge object. inferred | Read from the game's gauge struct and status effects. read | Read from the game's gauge. inferred |
| Shared vs per-job | Shared: invoke order, hook list, targeting, role abilities. Per-job: the overridden hooks. | Shared: `Basexan` helpers (weave, cooldown, priority constants, targeting, raid-buff estimate), role AI modules. Per-job: `Exec`. | Shared: auto-rotation controller, role actions, target selection. Per-job: combo functions and config. |

### 1.3 Job specifics worth borrowing

Black Mage (RSR `BLM_Reborn`, BMR `xan/Casters/BLM`, Balance 7.4, Wrath Simple Mode; all `read`):
- MP is the phase driver. RSR constants: max 10000; Fire IV 1600 (800 with Umbral Hearts); Despair and Flare need at least 800; Fire III from neutral needs 6000. BMR: phase with neither element is fire at 96% MP or more, else ice; fire costs double in Astral Fire without hearts and nothing in Umbral Ice.
- Transpose rules (BMR): fire to ice when the next Flare/Flare Star cannot be fitted (below 800 MP swap; 800 to 2399 needs 3 Astral Soul; 2400 or more needs Flare Star unlocked); ice to fire at full hearts, near-max MP, an instant fire cast available and no Paradox. Pre-Umbral-Heart era: swap when fire MP is below 1600 or ice MP is above 90%.
- Umbral Soul in downtime in ice; Transpose in downtime in fire (RSR, BMR).
- Thunder: refresh when remaining time is below roughly 3 s (Balance "about 3 s"; RSR 6 s when moving and 9 s as AoE filler; skip when the target is inside 9 s of dying, RSR). Re-check 2026-12-06: RSR's general refresh is a configurable GCD count, not 3 s; Wrath uses 5 s single target and 3 s AoE with no TTK gate. Our 3 s is `project-data` (the catalog's `refreshOnlyWhenRemainingBelow`). BMR: AoE Thunder needs at least 2 targets, each extra target must be expiring and within 5 y.
- Polyglot: spend on overcap (RSR: at max with Enochian ending within 2 GCDs or Amplifier arriving within 2 GCDs), burst dump, forced spend before Manafont/Transpose/movement. Xenoglossy at one target, Foul at 2 or more.
- Movement: RSR order is Paradox (ice, or fire if MP fits), forced Polyglot, Thunder (6 s window), then Triplecast then Swiftcast when the next GCD is a cast, and Scathe last. BMR order is Polyglot, proc Fire III, Despair, Thunder. Balance lists Xenoglossy, Paradox, High Thunder, Aetherial Manipulation.
- AoE thresholds (RSR): Flare Star path 2 or more; with Fire IV 3 or more; Umbral Heart plus Flare 2 or more; Blizzard II line 3 or more. Balance: 3 or more targets use the Transpose loop with Freeze feeding two Flares; at 2 targets Blizzard IV replaces Freeze and Foul is preferred over Xenoglossy.
- Manafont: in Astral Fire when MP cannot fund another Fire IV/Despair (BMR: below `MinAstralFireMP`; RSR: below 800 or 1600 depending on Flare Star). Amplifier when Polyglot is not full and the gauge is more than 10 s from full (BMR `MaxPolyglotIn > 10`, re-read 2026-12-06: time until the gauge is full, not until the next stack) or whenever Polyglot is not at max (RSR).
- Ley Lines: opener only, or on cooldown while keeping one charge, never while moving unless allowed; standing-still requirement 2.5 s (Wrath, re-read 2026-12-06: `TimeStoodStill > 2.5`, min charges 1 single target, 0 AoE).
- Movement order differs between tools (re-read 2026-12-06): RSR Paradox, Polyglot, Thunder (6 s), Triplecast, Swiftcast, Scathe (opt-in); BMR weights Despair 20 > Polyglot 15 > Firestarter 10 > Paradox 5 > Thunder 0. Our Tier M order (polyglot, paradox, thunder, firestarter, instant finisher, Scathe; Swiftcast before Triplecast for a hard cast) is an `implementation_choice` between them.

White Mage (`read`): healing is separate from damage. oGCD tiers first (Benediction at 20 to 30% single, Tetragrammaton at 50%, Benison, Asylum when still, Temperance/Liturgy for raidwides), then Lily GCD heals, then Cure II. Damage order: Dia/Aero refresh, Misery, Glare IV, Holy (2 or 3 targets), Lily dump at overcap, Stone/Glare filler. Lucid Dreaming at MP at or below 70% (BMR), 75% (Wrath damage mode), 65% (Wrath heal mode), 80% (existing project data). Thin Air when the next GCD costs at least 1000 MP, last charge held for Raise (RSR default).

Warrior (`read`): single target Fell Cleave/Inner Beast at 50 or more gauge under Inner Release, otherwise gauge is conserved unless overcapping or inside raid buffs (BMR). Storm's Eye refresh when Surging Tempest is at most 30 s plus a GCD from expiring (BMR, with a second condition tied to the Inner Release cooldown); RSR refreshes when it will not outlast 3 GCDs. Orogeny instead of Upheaval at 3 or more targets (BMR). Onslaught keeps one charge in reserve unless burst or near overcap (BMR).

### 1.4 What is shared framework and what is per-job (the lesson for us)

All three tools put the same machinery in shared code: slot selection (GCD ready or weave window), role actions (interrupt, provoke, stance, mitigation, raise, cleanse, Lucid, Swiftcast), target selection and AoE counting, predicted party health, burst and raid-buff timing. The per-job part is a short priority list over gauge, procs and combos. None of them re-derives the rotation from potency each tick; they encode the priorities and use guards for resource cutoffs. Black Mage is the one job where the authors say a plain priority list strains, which is why MP cutoffs are attached to each push.

---

## 2. What our code does today

Read on 2026-12-06 from the working tree. The server is being edited by another agent while this is written, so line numbers can drift; treat them as pointers, re-check before relying on one. `docs/job-rotations.md` section 6 describes the 2026-12-05 planner and is partly stale (see 2.4).

### 2.1 Decision model

1. Tick loop: `CombatWorld.Advance` (`src/Reimagined.Combat/CombatWorld.cs` ~193 to 214). For each living actor: `ThinkMovement` if `AutoPilot`, `Move`, `UpdateResources`, resolve a finished cast, then if `AutoCast && JobWeaponReady`: `ProtectAgainstWarnings`, and if no cast is in progress and the GCD is ready (`NextCastAt <= Tick`) and no auto limit break fired, `PlanCast`. Time base is 60 ticks per second (`CombatWorld.cs:8`).
2. GCD choice: `PlanCast` (`Planning.cs:41`) walks the strategy steps for the actor's job and level bracket. Steps are either generic selectors (`heal-forecast`, `cleanse`, `acquire-target`, `song`, `charged-arrow`, `haste-on-boss`, `mitigation-on-telegraph`, `barrier-when-low`, `combo-heal`, `area-sweep`, `priority`) or data rules (`when` conditions, `do` ability ids, optional `target` and `weave`) run by `RunRule` (`StrategyRunner.cs:21`). The default step list is `StrategyConditions.DefaultSteps` (`src/Reimagined.Runs/Strategy.cs:49`).
3. Bracket choice: `StrategySteps` (`StrategyRunner.cs:12`) selects the bracket by `PermanentLevel`, not by which actions the actor owns. A rule skips an id not in `actor.Abilities` or with `MinPermanentLevel > PermanentLevel` (`StrategyRunner.cs:31-33`).
4. The `priority` selector (`PlanPriority`, `Planning.cs:193` to ~350) is one function holding the Black Mage, Archer, tank-combo and filler logic, using effect keys from the catalog (`Gameplay.Number/Flag`) instead of ids: burst gate (`burstAllowed`, `:199`), Lucid, Manafont, Amplifier, Polyglot, Paradox, Hawk's Eye, DoT upkeep with per-enemy "fresh within 3 s" test (`:280`), Thunderhead and Transpose handling (`:265`), Firestarter and instant-cast movement, Astral Soul, Ley Lines, element fillers by Umbral Hearts/MP, combo and filler fall-through. AoE threshold is 3, or 2 for builds tagged `control` (`:197`).
5. Healing: `PlanHealing` (`Healing.cs:103`) is a forecast model. For the next GCD window it projects each patient's HP with upcoming telegraphed events (`UpcomingHealthEvents`, `:43`), skips patients whose projected HP fraction is at or above `build.HealBelowHealthFraction` (0.65 per `docs/job-rotations.md` 6.6), scores each owned non-oGCD heal by whether it prevents death or raises HP, and can deliberately hold a filler for a heal that would land just after a hit. oGCD heals are meant to be spent by strategy rules (comment at `Healing.cs:105`).
6. Weave: `PlanWeave` (`StrategyRunner.cs:62`) is invoked from `UpdateKit` (`Kit.cs:247`) every tick. It runs only the `weave: true` data rules, only while a GCD is rolling (`NextCastAt > Tick`), no cast is in progress and the animation lock is over. `WeaveFits` (`:58`) requires `Tick + animationLock <= NextCastAt`. One rule may fire per call, and the loop returns after the first success or if a lock was set.
7. Existing emergency tier: `ProtectAgainstWarnings` (`AdditionalEffects.cs:123`) runs before `PlanCast` each tick and uses only the role actions Addle and Surecast when a telegraphed hit lands within 2 s.
8. Timing primitives: GCD length from data (`Kit.cs:25`, default 2.5 s, trait overrides); the GCD starts when a GCD action begins (`Casting.cs` ~44) with `NextCastAt = max(cast time, GCD)`; animation lock from the ability or the kit default (`Kit.cs:33`); oGCDs spend charges or a cooldown and set the lock (`Kit.cs:~380-395`).
9. Conditions available to data rules (`StrategyRunner.cs:72-154`): target/party flags, `gcd.remaining`, `combo.*`, `gauge:`, `charges:`, `cooldown.*`, `can_use`, `status.self|target|ally[.remaining]`, `enemies.near.target|self(radius)`, `target.ttk`, `party.*.hp.pct`, `moving`, `burst.window`, telegraph-derived flags (`incoming.tankbuster/raidwide/knockback`, `enemy.casting.interruptible`).
10. Movement: `ThinkMovement` (`Planning.cs:355`) handles areas and telegraphs, party assignments, tank pull and boss facing, then closing to `ApproachDistance`.
11. Target choice: `NearestEnemy` (`Planning.cs:7`): player preference, pull target, tank retrieval of loose enemies from non-tanks (within 15 y, LOS), else highest `TargetPriority` then nearest.
12. Rules to client: the rules host emits `cast-started`, `healed`, `damage`, `enemy-*` events; `OriginalFront/Program.cs` `Translate` (`:609`) maps `cast-started`, `cast-cancelled`, `damage|healed`, `enemy-hit`, `enemy-telegraph`, `enemy-defeated`, `actor-downed` to front messages. `bridge_front.py` `r_cast` (`:423`) turns a player `cast` into a native client queue request (`CAT_CAST_QUEUE`, `bridge_front.py:35`) and the client answers with its own action request about 0.1 to 0.95 s later (comment at `:37`, measured in e5d); a 2.0 s fallback exists.

### 2.2 Which jobs have rules

`data/jobs/strategies/`: `thm, blm, arc, brd, cnj, whm, mrd, war, gla, pld`.
- THM and BLM: bracket of legacy selectors only, no data rules, no weave steps (`thm.json`, `blm.json` are 1 KB each; zero `weave: true`).
- ARC (6 weave rules), BRD (12), CNJ (2), WHM (4), MRD (12), WAR (14), GLA (7), PLD (9): legacy selectors plus data rules for role actions and kit actions. Counts are `"weave": true` occurrences.
- All other jobs (MNK, DRG, NIN, SMN, SCH, DRK, AST, MCH, SAM, RDM, GNB, DNC, RPR, SGE, VPR, PCT, BLU, plus bases PGL, LNC, ACN, ROG) have no strategy file and use `DefaultSteps`, i.e. the generic `priority` selector, which has no logic for their gauges. Reference rotations for all 31 jobs exist as data (`data/jobs/rotations/*.json`, 5594-line `docs/job-rotations.md`) but are not executed.

### 2.3 Concrete weaknesses against Part 1

Verified by reading the code (read on 2026-12-06), unless marked "to confirm".

1. oGCD actions never reach the original client. Non-GCD actions end in `FinishUtility` which emits `utility-used` (`Kit.cs:~395`, `AdditionalEffects.cs:119`). `Program.cs` `Translate` has no case for it (grep for "utility" across `src/Reimagined.OriginalFront` and `work/original-client-run/bridge_front.py` finds nothing). So Addle, Lucid Dreaming, Swiftcast, Manafont, Amplifier, Berserk, Rampart, Infuriate and every weave rule take effect in the rules but are invisible and silent in the client, and the player's own client never learns the cooldown. This is the largest gap for "apply it to every job".
2. Weave policy is thin. `PlanWeave` requires `Cast is null`, so a weave can only start after a cast resolves, and `NextCastAt = max(cast, GCD)` (`Casting.cs` ~44). A 3.0 to 3.5 s spell (Fire III, Blizzard III, Fire II) therefore leaves no slot at all, and a 2.0 s spell (Fire IV) leaves 0.5 s, which is shorter than the 0.6 s lock the data uses, so the only slots a caster gets are after instant GCDs (Thunder, Paradox, procs). That matches retail behaviour but nothing in the rules states it as a policy, and it means a caster's oGCD list must be allowed to wait for such slots. Only the data jobs with `animationLockSeconds` (4 occurrences in `data/jobs`) have a nonzero lock; other kits lock for 0, so `PlanWeave` can in principle fire several oGCDs in the same tick (the loop returns after one success, but the next tick repeats). `WeaveFits` has no latency margin, although the client path lags 0.1 to 0.95 s (to confirm in the live client).
3. THM and BLM use a single monolithic `PlanPriority`. Rules recorded in `docs/job-rotations.md` 6.3 as missing (Firestarter Fire III spent only when moving, Flare Star gated by `burstAllowed`, Triplecast only for movement, Ley Lines only under `burstAllowed`, no Between the Lines/Retrace, no TTK gate on Thunder) are still true by reading `Planning.cs:199-345`.
4. Time to kill (`StrategyRunner.cs:166`): returns 999 until the first damage, then an average over the whole fight since first damage, so a long fight with an early burst makes the estimate high; trash dying quickly is not predicted at all before damage lands. The Thunder DoT path in `PlanPriority` does not call it.
5. Bracket by level, not by owned set (`StrategyRunner.cs:12-18`). A Roguelike run can give an action outside the bracket or withhold a staple. Selectors rely on effect keys, which tolerate absence, but data rules written for a bracket do not say what happens when their generator is missing.
6. Hard-coded thresholds in conditions: `party.below.hp.pct` counts members under 80% (`StrategyRunner.cs:122`); `enemy.casting.interruptible` and `target.casting` are "any telegraph and not boss" (`:93`), so every non-boss telegraph is treated as interruptible; `burst.window` = policy or boss or 3 enemies within 5 y (`:87`); 5 y radius and "3 or 2" AoE thresholds fixed in `PlanPriority`.
7. DoT refresh on every enemy under 3 s without a TTK test (`Planning.cs:280`), whereas the tools gate on TTK (RSR 9 s for Thunder; BMR via target selection).
8. No oGCD-first healing tier. `PlanHealing` handles GCD heals; oGCD heals (Benediction, Tetragrammaton, Asylum, Assize, Temperance) are not implemented for CNJ/WHM (`docs/job-rotations.md` 6.6 and 6.7) and the two healer strategy files have two to four weave rules.
9. Raise: CNJ/WHM have Swiftcast then Raise rules (`cnj.json`), but the condition is `party.dead >= 1` with `mp >= 2400`; there is no check that a raise is already pending on the target, that the target is in range and in LOS, or that the caster is safe to hard-cast.
10. Emergency tier is only Addle and Surecast. No defensive-by-predicted-HP model for tanks (the tank strategy rules use `incoming.tankbuster` and `self.hp.pct < 50`, not predicted HP), no invulnerability use, no interrupts beyond the flawed condition in point 6.
11. Targeting cannot hold a separate DoT target with a cap, nor score AoE centres by enemies in the splash; AoE counts are taken around the current target at 5 y.
12. No cast-while-moving policy shared across jobs: `requires-stationary-cast` is enforced in `Casting.cs:33` and movement handling for casters lives inside `PlanPriority` (BLM-shaped). Other casters (SMN, RDM, SCH, SGE, AST, PCT) have none.
13. Level sync: `MinPermanentLevel` is respected per rule, but upgrade chains (e.g. Thunder to Thunder III to High Thunder) are encoded by listing ids in `do` order in some data rules only; nothing checks whether the higher id is actually owned and ready before falling back.
14. The recorded design adaptations (free opposite-element swap, Transpose only for Thunderhead, forecast healing, burst gate on bosses) are documented in `docs/auto-combat-v31.md` but are mixed into code with the generic parts, so they cannot be switched per build.

### 2.4 Where `docs/job-rotations.md` section 6 is stale

Section 6 says WAR/CNJ have no weave steps and that `TimeToKill` is at `StrategyRunner.cs:143`. In the current tree the strategy files for WAR, MRD, GLA, PLD, CNJ, WHM, ARC, BRD already contain weave rules and `TimeToKill` is at `StrategyRunner.cs:166`. The behavioural comparison in that section (what the references do versus the old planner) remains useful and is reused below.

---

## 3. Design

### 3.1 Principles

1. One decision pipeline for every actor that auto-casts: the player in AUTO and every recruited companion. Inputs are the actor's own owned, level-legal actions (`actor.Abilities` with `MinPermanentLevel <= PermanentLevel`) and its resources. Nothing in the pipeline looks at "is this the player". The only differences are who controls movement and who chooses a preferred target (`implementation_choice`, matches the AGENTS rule that AI uses the same legal pools).
2. The level-bracketed tables in 3.9 are documentation and test oracles. Execution is one ownership-guarded rule list per job with ordered fallback chains (upgrade, then base). A run may grant an action from outside its bracket or withhold a staple (V3.1 pool, `MASTER-SPEC-V3.1.md` section 6: "the system updates the casting and skill loop from the skills and passives the player obtained this run" and "do not make every attack an independent auto cooldown"; section 7: tank/healer basics must not depend on random draws).
3. A rule never names a literal cost. Thresholds are written against catalog values: `cost(next X)`, `maxPolyglot`, `maxHearts`, `maxSoul` (the engine already exposes `PolyglotMaximum`, `HeartsMaximum`, `SoulMaximum`, `ElementalMaximum` in `CombatWorld.Snapshot`). Where this document prints 800 or 1600 it is the TC sheet value for orientation only.
4. Recommended builds (`PreferredTags`, `AbilityPriority`) only reorder equals: ties between legal choices and optional spenders. They never override emergency, upkeep, resource-safety or combo-continuation rules, and they never remove randomness from offers (V3.1 section 6 and 7).
5. Deterministic: no randomness inside the pipeline; ties break by ability id order (as the existing code does).
6. The rules server is authoritative for timing. The client route only presents (see 3.8).

### 3.2 Per-tick pipeline

Runs for each living actor with `AutoCast && JobWeaponReady`, replacing the current `ProtectAgainstWarnings` plus `PlanCast` plus `UpdateKit -> PlanWeave` ordering with one entry point `Decide(actor)`:

```
0 Snapshot      build DecisionContext once (3.3); nothing below re-queries world state
1 Gate          dead/bound/casting?  cast in progress -> only Tier E may interrupt; otherwise return
2 Tier E        emergency and defensive (may clip the GCD)
3 Slot          classify the moment: GCD-ready | weave-slot(n) | none
4 Tier W        oGCD list, only in a weave slot, in priority order, each checked by CanWeave
5 Tier G        GCD list, only when GCD-ready: heal/raise/cleanse -> upkeep -> spender/proc -> combo -> filler
6 Tier M        if the chosen GCD needs a cast and the actor is moving: substitute from the instant chain
7 Fallback      owned ready attack by tag, else nothing (never idle while an attack is owned)
```

Order inside a tick: Tier E first (as in RSR `EmergencyAbility`/`EmergencyGCD`, Wrath's heal-before-DPS decision), then oGCDs only while a slot exists (RSR/BMR), then the GCD. Unlike RSR, which computes the GCD first and then asks if an oGCD fits, we compute the slot first because the rules know exact tick timings (implementation_choice, simpler and deterministic).

Tier E content (all jobs; each rule is guarded by "action owned, ready, in range"):
- E1 prevent death: if any party member's predicted HP reaches 0 inside the next `lookahead` (tank buster, raidwide telegraph; the forecast already exists, `Healing.cs:43-100`): use the cheapest sufficient tool in this order by role: invulnerability (tank, only for jobs where the data confirms application-delay safety; BMR limits it to WAR, MRD, DRK), oGCD heal (healer), mitigation (tank), instant GCD heal. Source: BMR tank AI (`read`), Wrath oGCD-first heals (`read`); order is `implementation_choice`.
- E2 raise (see 3.6.5).
- E3 interrupt/stun: only enemies flagged interruptible by the encounter data; non-boss; within 3 y (BMR `read`). Requires adding a real `interruptible` flag; the current "any non-boss telegraph" condition (`StrategyRunner.cs:93`) is not acceptable.
- E4 existing Addle/Surecast logic (`AdditionalEffects.cs:123`) moves here unchanged.
- E5 knockback: Arm's Length/Surecast against `incoming.knockback` (BMR/RSR `read`).
Only Tier E may clip (start an oGCD whose lock overlaps the GCD, or start an instant GCD during a cast) and only when E1 or E5 would otherwise fail. Everything else respects 3.4.

### 3.3 DecisionContext (common inputs)

Immutable struct built once per tick per actor from existing state. Fields, with where they come from in the current code:

| Group | Fields | Source today |
|---|---|---|
| Clock | tick; `gcdRemaining = NextCastAt - Tick`; `lockRemaining = AnimationLockUntil - Tick`; `castRemaining`; `gcdLength` (haste, traits); `lockTicks(ability)`; `safetyMargin` | `ActorState`, `Kit.cs:25-40` |
| Owned set | `owned(id)` = in `Abilities` and `MinPermanentLevel <= PermanentLevel`; `ready(id)` (cooldown, charges, gauge, status requirement, `ResourceRestriction`); `costNext(id)`; `castTime(id)` given Swiftcast/Triplecast/haste/Ley Lines | `Kit.cs:~395`, `Casting.cs:~320` |
| Resources | MP, gauges by id (`Gauge(id)`), element stacks, hearts, polyglot + timer, soul, instant charges, combo (`LastWeaponskill`, `ComboUntil`), procs (Thunderhead, Firestarter, Paradox marker) | `ActorState`, `ResourceView` |
| Buffs/debuffs | self statuses and enemy statuses with remaining ticks, own-DoT remaining per enemy (`enemy.Dots`) | `ActiveStatus`, `EnemyStatus` |
| Targets | candidate enemies with distance, LOS, hp fraction, `TargetPriority`, enmity holder, telegraph, casting-interruptible flag, `ttk`; count in radius r around the chosen target and around self; the best AoE centre | `NearestEnemy`, `geometry.HasLineOfSight` |
| Party | per-member current and predicted HP fraction, role, dead flag, removable debuffs, distance, LOS; party average and spread (3.6.4); who is already being raised; healer alive and in range | `Healing.cs` forecast |
| Incoming | telegraphs resolving within N seconds (raidwide, tankbuster, knockback, area) | `enemy.Telegraph`, `PendingAttack` |
| Movement | `moving`, `movingSince`, `MovementGraceUntil`, `rules.MovementInterruptsHardcasts` | `Casting.cs:33` |
| Policy | burst policy (`manual/cooldown/situational`), build tags, auto-limit-break flag | `ActorState`, `BuildDefinition` |

### 3.4 Slots and weave rules

All numbers are in ticks (60 per second).

- `lockTicks`: the ability's `animationLockSeconds`, else the kit default, else 0.6 s (`project-data`: the GLA/MRD/PLD/WAR kits; re-checked 2026-12-06: none of BMR `Basexan.cs`, RSR or Wrath BLM files defines a 0.6 constant, BMR uses the action's `TotalDuration` and a live lock). Implemented: the 0.6 s default applies to automatic decisions of every job with a kit; human commands keep only explicit values, because the player's own client owns its lock (3.8); catalogs without kits (the legacy golden) keep 0. Jobs whose kit has no value must get one (today 0 means unlimited weaving; see 2.3 point 2).
- `CanWeave(ability, extraGcds = 0)`: `max(cooldownRemaining, lockRemaining) + lockTicks(ability) + safetyMargin <= gcdRemaining + extraGcds * gcdLength`. This is the BMR formula (`read`) with our `safetyMargin`.
- `safetyMargin` default 6 ticks (0.1 s), `implementation_choice`. Implemented as `WeaveSafetyMarginTicks` (`Decision.cs`). The client path lags 0.1 to 0.95 s on queued actions (`bridge_front.py:37`, measured e5d); that lag is presentation, not rules timing, so it is not added to the margin until a live check shows the client delaying the next GCD (open question Q1).
- No oGCD in the last `safetyMargin` before the next GCD even if it would fit (`implementation_choice`). Correction 2026-12-06: the "RSR 0.5 s guard" was not found in `CustomRotation_Invoke.cs` at `ab85a41d0d`; the nearest RSR constants are BLM-local (`MovementWeaveCutoff` 0.6, `DoubleWeaveThreshold` 1.25). The attribution is withdrawn.
- A cast in progress blocks oGCDs except Tier E (RSR `read`).
- Slot supply for casters: a hard cast of at least the GCD length leaves no slot; a 2.0 s cast leaves 0.5 s, below the 0.6 s lock; so casters get slots after instant GCDs and during downtime. Therefore Tier W lists for casters must tolerate waiting; rules that must not be starved (Manafont, Amplifier, Lucid, Swiftcast/Triplecast) carry a `deadline` after which they are promoted to "cast an instant GCD next" (e.g. Thunder) to create the slot (`implementation_choice`).
- Late weave: an oGCD flagged `lateWeave` (buff that should start as late as possible, e.g. Fight or Flight) uses the last fitting slot; otherwise the first.
- Only the first accepted oGCD per slot counts; after it `lockRemaining > 0` and the loop returns, as today.

### 3.5 Rule model: ownership-guarded chains

Rule format (extends the existing `StrategyStepData`; every field is optional):

```
id, tier (E|W|G|M), when[] (existing condition language), target (enemy|self|ally-lowest|...),
do: [ family or action id ... ]          # first owned+ready+legal member wins
family: ordered list, best first          # e.g. thunder_st: [36986 High Thunder, 153 Thunder III, 144 Thunder]
requiresOwned: [ids]                       # rule disabled if absent
ifAbsent: skip | use:<fallback rule id> | relax:<condition>   # what to do when a prerequisite or generator is absent
burstGate: none|policy                     # obey manual/cooldown/situational
ttkMin, ttkMax                             # time-to-kill window
source: tool/guide | project-data | implementation_choice
```

Absent-action behaviour (answers "how priorities degrade"):
1. Absent spender, present family member lower: the family chain picks the lower member (Thunder III when High Thunder is not owned). Source: Wrath takes the first learned candidate id (`read`).
2. Absent generator for a resource: thresholds use the catalog maximum, which is 0 when no action can produce it, so "wait for hearts" collapses to "do not wait". Example: Fire IV owned but Blizzard IV not owned: `maxHearts = 0`, so the ice phase ends on MP alone and Fire IV costs the full AF price.
3. Absent consumer: a generator whose resource nothing can spend is not cast for the resource (Blizzard IV is not chosen over Blizzard III just to build hearts when no heart consumer exists).
4. Absent role action (e.g. no Swiftcast): the movement chain skips it; if the chain is empty the actor holds still intent (3.6.6).
5. Project-original draft abilities (no Action row, effect keys such as `roleEffect`, `restoreManaFraction`, `grantsPolyglot`): they join through tag families (`filler`, `dot`, `instant`, `heal-single`, `heal-area`, `mitigation`, `gap-closer`, `resource-restore`, `burst-buff`) with the same guards, ranked after the named rules, using the existing `Gameplay.*` keys. The current `PlanPriority` already works this way for them; it keeps working through a thin "keyed" adapter.
6. Nothing legal for a slot: Tier G falls to the highest-potency owned ready attack; Tier W returns nothing.
7. Level sync / low level: the owned set already excludes locked actions, so a Lv20 THM never sees Fire III. Rules carry `minLevel` only for documentation and tests.

### 3.6 Shared modules

#### 3.6.1 Target selection
- Keep `NearestEnemy` order (player preference, pull target, tank retrieval, `TargetPriority`, distance).
- Add a separate DoT target chooser: candidates are enemies with `ttk >= ttkMin(dot)`, own DoT remaining below the refresh window, within the DoT's range; cap `maxDotTargets` (default 3, `implementation_choice`; BMR returns nothing past a cap `read`, Wrath passes a max count `inferred`). Prefer the primary target.
- AoE centre chosen by enemies hit inside the action's splash (BMR `SelectTarget` `read`), not always the current target; respect `NoNewHostiles` for non-tank jobs when the pack is not yet engaged (RSR option `read`, `implementation_choice` to default it on).

#### 3.6.2 Single target versus AoE
- Compute `n = enemies in radius around the candidate centre with LOS`. Pick AoE when `n * aoePotency * secondaryMultiplier > stPotency` for the next step of the chain, using catalog potencies, with the recorded breakpoints as tie-breakers: 2 for BLM Lv60+ Flare lines and WHM Holy at Lv70+, 3 otherwise, 4 for Fell Cleave versus Steel Cyclone in WAR 54-59 (`project-data` `aoeMeta`, BMR/RSR `read`).
- Hysteresis: once in an AoE chain, stay until `n` falls two below the threshold for 3 s, or the chain ends (`implementation_choice`; prevents flipping mid-combo and Fire/Ice loops).
- Combos: choose single-target or AoE chain at combo step 1; mid-chain keep the chosen chain unless it becomes impossible.

#### 3.6.3 Time to kill
- Replace `TimeToKill` (`StrategyRunner.cs:166`) with a rolling estimate: damage dealt to the enemy by all friendly actors over the last 8 s, minimum 3 s and 2 hits of samples, `ttk = hp / rate`; when below the minimum use the build-independent default (boss: 999; trash with hp below one expected party volley: 0 so no DoTs on one-shot mobs). `implementation_choice`; none of the tools read exposed their estimator (RSR's lives in a file not read).
- Gates (all `implementation_choice` unless marked): free instant DoT (Thunder, Aero/Dia, Bite) needs `ttk >= 9 s` (RSR Thunder `read`); a DoT that costs a GCD needs `ttk >= 0.6 * duration`; long cooldown burst (Berserk, Ley Lines, Manafont-for-damage) needs `ttk >= 15 s` for single buffs (`project-data` uses 15 s and 20 s).

#### 3.6.4 Healing
Keep the forecast planner (`PlanHealing`), which is closer to BMR's predicted-HP model than to the fixed thresholds in RSR and Wrath, and add three things around it:
1. An oGCD-first tier (Tier W/E for healers) driven by predicted HP, so Benediction/Tetragrammaton/Asylum/Assize/Temperance fire before a GCD heal is queued (RSR, BMR, Wrath all do this `read`).
2. A party health summary like BMR: average, spread. Area heal when `spread <= 0.25` and `average < threshold`, otherwise heal the lowest member (BMR `read`; threshold values below).
3. Exclusions like BMR: a member whose pending damage exceeds max HP is not healed (cannot be saved), members with invulnerability/no-heal statuses are skipped, a dead member is a raise target not a heal target.
Thresholds (predicted HP fraction unless noted; `implementation_choice` choosing between the tools' values, which are in 1.2): GCD heal gate stays `build.HealBelowHealthFraction` (existing 0.65); oGCD single emergency 0.25 (Wrath 0.20, RSR 0.30, project-data 0.25); medium oGCD 0.50 (BMR, Wrath); area average 0.75 (BMR 0.75, project-data 0.75, Wrath 0.70); strong area oGCD 0.60 to 0.50; shields before a telegraphed raidwide (BMR: within 5 s); Regen on the tank when absent and tank is below 0.90 or before pull (Wrath, project-data).

#### 3.6.5 Raise
Priority: after emergency heals, before everything else including DPS. Sequence: `Swiftcast` (oGCD in a weave slot) then `Raise` on the next GCD; add `Thin Air` when owned and the raise costs more than 1000 MP (Wrath, BMR, RSR `read`). Guards: target dead for at least 2 s, within range and LOS, not already being raised (record raise targets), no resurrection-restriction status, caster not moving unless instant, and for a hard cast no telegraphed raidwide or area resolving inside the cast time (BMR hardcast mode `read`; guard is `implementation_choice`). Without Swiftcast: hard cast only out of combat or when the party is stable (`implementation_choice`, the project data says hard-cast only if safe). Slowcast option from BMR (Swiftcast only if its next charge is over 8 s away) is not needed with a 60 s Swiftcast.

#### 3.6.6 Movement
Applies when the actor is moving and the chosen GCD has a cast time (`rules.MovementInterruptsHardcasts` or `requiresStationaryCast`, `Casting.cs:33`):
1. Substitute from the job's `instant` family in the order given in its table (BLM: Polyglot, proc Fire III, Paradox, Thunder when due, Despair when instant, then Triplecast/Swiftcast, Scathe last; RSR and BMR orders in 1.3).
2. If a charge-based instant (Triplecast, Swiftcast) is needed, queue it as a weave first (the existing `PrepareMobileHardcast` idea).
3. If nothing is instant: do not start the hard cast; wait (tick again). For AI, the movement planner is told `holdStillWanted` for up to 1.5 s so it can stop (`implementation_choice`; RSR/Wrath simply skip cast-time actions while moving `read`).
4. Slidecast: the BMR formula `cast - 0.5 s` is available as `slideStart`; an oGCD is allowed during the last 0.5 s of a cast only in Tier E. The engine does not model slidecasting now; not planned.

#### 3.6.7 Burst and resource alignment
- The existing `manual/cooldown/situational` policy stays. `situational` is: boss, or 3 enemies within 5 y, or a resource would overcap (`Planning.cs:199`).
- Add a party burst window signal: `burstWindowUntil` set by any ally's buff with `burst-buff` tag; pooled-resource spenders (Beast Gauge, Oath, Kenki, etc.) spend inside it, otherwise only to prevent overcap. This is BMR's `EstimateRaidBuffTimings` idea without the encounter planner (`read`). In a one-player-plus-companions party there are few buffs, so the default is "spend when ready unless overcap-safe pooling is explicitly defined for the job".

#### 3.6.8 Downtime and pre-pull
Downtime = no attackable target in range or none engaged: spend instants and refills (BLM Umbral Soul in ice, Transpose in fire; healers: Regen on tank, Lily dump); pre-pull when a pull is imminent (`combat.imminent`, existing): start the hard-cast opener `castTime` before contact for ranged jobs (RSR Fire III at countdown `read`).

#### 3.6.9 Tank duties (shared)
Stance up whenever the actor is the only/active tank; provoke when an enemy not targeting me has enmity on a non-tank and I am not the top enmity for it (BMR `read`); ranged pull at 5 to 20 y when not in melee and combo is not worth keeping (BMR `read`); Low Blow/Interject per E3; Arm's Length when more than one enemy auto-attacks me or knockback (BMR `read`); mitigation ladder by predicted HP of the tank: below 0.80 short mitigation, below 0.60 pick one of long/Rampart/short, raidwide within 5 s party mitigation, tankbuster on an ally within 4 s ally mitigation, at or below 0 invulnerability (BMR `read`; thresholds kept). Co-tank handling stays as the existing `cotank` target.

### 3.7 Recorded adaptations: keep or change

| Adaptation (source) | Decision |
|---|---|
| Opposite element swaps for free in V3.1; Transpose only for Thunderhead when no fire spell exists (`docs/auto-combat-v31.md`, `Planning.cs:265`) | Keep. It is a V3.1 rule. The reference rotations (BLM.b1 etc.) use Transpose as the swap; they are treated as the variant for jobs without that rule. Pipeline: Transpose is a family member of "element swap" and is chosen only when no free cast can swap or a Thunderhead refresh requires it. |
| Forecast healing (`Healing.cs`) | Keep as the GCD heal chooser. Add oGCD-first tier above it and area/single logic (3.6.4). |
| Burst gate: finisher/Flare Star/Ley Lines blocked on ordinary enemies under `situational` (`Planning.cs:199`) | Change. Resource finishers whose resource is lost when the phase ends (Astral Soul, Polyglot overcap, Umbral Hearts) must fire regardless of burst gate when `ttk` is enough; only true cooldown buffs obey the gate. Source: Balance (Flare Star when soul is full), `project-data` BLM.b11. |
| Lucid Dreaming below 80% MP outside Astral Fire for BLM (`Planning.cs:204`) | Change for BLM Lv35+: reference rotations do not use it in the loop. Keep for THM below Lv35 and for healers. |
| Manaward/Addle/Surecast triggers are design choices | Keep as implementation_choice. |
| AoE threshold 2 for `control` builds | Keep as a build tie-breaker only. |
| DoT refresh within 3 s on every enemy | Change: add `ttk` gate and `maxDotTargets`. Implemented for THM/BLM (window from the catalog `refreshOnlyWhenRemainingBelow`, 6 s while moving, gate ttk > 9 s, cap 3). |
| Thunder-weaver Transpose and Thunder on the same tick (`Planning.cs` legacy, check `level_30_thunder_without_fire_renews_dots_with_the_owned_transpose`) | Change (2026-12-06): Transpose is an oGCD with the planner's 0.6 s lock, so the Thunder it enables starts when the lock ends (about 36 ticks later). The check now requires Thunder within 45 ticks after each Transpose. |
| Manafont/Amplifier gated by `burstAllowed` (`situational`: boss or pack only) | Change: they are resource actions, used whenever their resource rule holds; only `manual` keeps them for the player. Ley Lines (a true cooldown buff) keeps the gate. |
| Polyglot spent only when moving, at cap or with the `polyglot` build tag | Keep, plus spend when the target's ttk is below 10 s (`implementation_choice`). The engine stops Polyglot generation at the cap, so a full gauge is always spent. |
| Manafont at GCD-ready (legacy `Utility()` before the GCD) | Change: Manafont is woven when a slot exists (after an instant or a Ley Lines-shortened cast); otherwise an owned instant Polyglot is cast to open the slot, else Manafont is used at GCD-ready as a bounded 0.6 s clip (`implementation_choice`, observed at BLM Lv35). |
| Cleanse only for Bard (`cleanseOrWard`) | Change: generic cleanse tier for all healers and Bard (3.5 family `cleanse`). |

### 3.8 What the original-client route must change

- The rules emit `utility-used` for every non-GCD action; the front has no case for it (2.3 point 1). The front must translate it into the same client action path as `cast-started` with zero cast time, for the player and for companions, otherwise Tier W and Tier E oGCDs exist only on the server. Which client mechanism to use for a player oGCD (native queue `CAT_CAST_QUEUE`, which skips subsequent requests when mishandled per `bridge_front.py:453-457`, or an effect-only presentation) must be measured. This is Part 4 step 1.
- The player's own client keeps its recast and animation lock. Our rules emit decisions at tick granularity. The weave margin is rules-side only until measured (Q1).

### 3.8a E22 implementation: spec rotations (2026-12-08)

- The planner input is now the derived spec (work/lane-rotations/derive/derived-rotations.json) translated by `tools/job_audit/spec_rotations.py` into `data/jobs/spec-rotations/<job>.json`; drops are listed in `evidence/jobs/spec-rotation-coverage.json`.
- `src/Reimagined.Combat/SpecRotation.cs` runs it for players and AI alike (CombatRules.SpecRotations; original-client route default on, `OF_SPEC_ROTATION=0` = previous planner). List choice: AoE when enemies within 5 m of the target reach aoeMinTargets, solo list when alone against a non-boss, else st. An entry fires only when owned (level, job quest), ready, in reach and its conditions hold. When no GCD entry fires, one oGCD may clip (derive simulator rule), then the previous planner runs. Healer support, tank duties and Second Wind stay ahead of the spec.
- Condition vocabulary added to StrategyConditions: `afford:<ability>`, `proc:thunderhead|firestarter|hawkseye`, `status.target:<a>|<b>` alternatives.
- The tables below remain the design record; where they differ from the spec files, the spec files are what runs. Measurements: docs/original-client-play.md E22.

### 3.8b E22 quest-locked actions (original-quest-lock-v1, 2026-12-08)

An action whose TC Action row has an UnlockLink is owned only after that Quest is complete, for every job. `JobData.ApplyQuestLocks` sets
`AbilityDefinition.RequiredQuestId` from `sheet.unlockLink` of the ability's first source action (hand data must agree). A quest counts as done from
`UnlockFlags jobquest.N` (rules job-quest chain) or `ClientQuests.Completed` (original client route). The spec translator writes `questLock` on each
such entry and the loader checks it (`E-spec-quest-lock`). The planner needs no special case: an unowned entry is skipped and the next entry (or
the older strategy) casts. List per job: evidence/jobs/quest-locked-actions.json. Check: Server.Checks pacing
`e22_quest_locked_actions_every_job_sheet_unlocklink_owned_only_after_quest`. BLU is pending (not in the catalog).

### 3.9 Per-job priority tables

Conventions: ids are TC Action rows from `data/jobs/generated/<job>/actions.json` (spot-checked against the names, appendix A has level, cast, recast and MP). `[S]` = the cited tool/guide, `[P]` = `project-data` from `data/jobs/rotations`, `[I]` = `implementation_choice`. Tool tags: `RSR`, `BMR`, `WRA` (Wrath), `BAL` (Balance), `GUIDE` (TC/NA official: mechanics only). Lists are priority order inside the tier, first applicable wins. Each rule is also guarded by "owned and ready".

#### 3.9.1 THM and BLM (full)

Resources: AF/UI stacks (0 to `ElementalMaximum`: 1 at Lv1-19, 2 at Lv20-34, 3 at Lv35+), MP, Umbral Hearts (Lv58+), Thunderhead, Firestarter, Paradox marker (Lv90+), Polyglot (Lv70+; cap 1, 2 at Lv80, 3 at Lv98), Astral Soul (Lv100). Neutral phase: no AF, no UI.

State machine (the phase), expressed as guards, not as a separate engine:
- Neutral: if `MP >= 96% max` enter fire (Fire III 152 if owned, else Fire 141); else enter ice (Blizzard III 154 if owned, else Blizzard 142). [BMR phase rule; RSR; P]
- AF -> UI when the next fire spender is unaffordable and no finisher is affordable; UI -> AF when MP is near full (and hearts full when Blizzard IV is owned). With V3.1's free swap, "enter" is the opposite-element cast itself; Transpose 149 only per 3.7.
- Leaving AF with Astral Soul or Flare Star pending loses it, so spend first.

Tier E (THM/BLM): Addle 7560 when a heavy magic raidwide resolves within 2 s [existing, I]; Surecast 7559 (Lv44) for knockback/interrupting hits [existing]; Manaward 157 (Lv30) when predicted hit on self is at least 30% of max HP or HP below 50% [P, I]; Sleep 25880 (Lv10) only when party lowest HP below 30% and 2 or more enemies [P, I; consider disabling for AUTO].

Tier W, in priority order (all after instant GCDs or in downtime for casters, see 3.4):
1. Lucid Dreaming 7562 (Lv14): THM/BLM below Lv35 only: MP below 75% and not in AF [RSR re-read 2026-12-06: no Blizzard III, in Umbral Ice and MP < 7500; we use the ownership of Blizzard III (Lv35) and 75% of max, I]. At Lv35+ off [BAL, P].
2. Amplifier 25796 (Lv86) when Polyglot below max and the gauge is more than 10 s from full [BMR `read`, re-checked 2026-12-06].
3. Manafont 158 (Lv30): in AF, `MP < cost(next fire spender)`, and (Lv100) no Flare Star pending, no hearts left to bridge; Lv86 blends: use after Despair is cast [BMR, RSR `read`; P].
4. Triplecast 7421 (Lv66, 2 charges): (a) cap protection when charges are full and entering ice (makes Blizzard III instant) [BMR `read`]; (b) movement (Tier M). Swiftcast 7561 (Lv18) for movement when no Triplecast charge [BMR, RSR].
5. Ley Lines 3573 (Lv52, 2 charges) on cooldown when `ttk >= 20 s` [I: none of the tools gate Ley Lines by TTK], not moving for 2.5 s [WRA `read`, re-checked], not standing in a telegraph [I]; Between the Lines 7419 (Lv62) when the circle is active and the actor stands outside it and is about to hard-cast, off while moving away is needed [P]; Retrace (Lv96, id 36988 per P) not right after Ley Lines [RSR `read`].
6. Aetherial Manipulation 155 (Lv50): not automatic (reposition tool) [P].
7. Transpose 149: per 3.7 only.

Tier G, BLM Lv60+ single target (priority order; the Lv35-59 and THM variants follow below):
1. Downtime/no target: UI -> Umbral Soul 16506 (Lv35) while stacks below max or MP below max or hearts below max; AF -> Transpose when MP below max [RSR, BMR `read`].
2. Raise/heal: none (DPS).
3. Thunder: best owned of [36986 High Thunder (Lv92), 153 Thunder III (Lv45), 144 Thunder (Lv6)] when Thunderhead is up and own DoT remaining is 3 s or less (or absent) and `ttk >= 9 s` [RSR 3 s and 9 s `read`, BAL "about 3 s", P (15/21/27 s ttk are P's inference)]. Note: DoT potency per tick dominates, do not refresh early [BAL].
4. Polyglot overcap: `polyglot == maxPolyglot` and (Amplifier ready within 2 GCDs or the next Polyglot within 2 GCDs): Xenoglossy 16507 at 1 target, Foul 7422 (Lv70) at 2 or more targets [RSR `read`, BAL; P]. Also spend one stack before downtime/end of fight (ttk below 10 s) [BAL].
5. In AF:
   a. Flare Star 36989 (Lv100) when Astral Soul is full (6): do not gate by burst policy [BAL; P BLM.b11].
   b. Despair 16505 (Lv72) when `MP >= 800` and `MP < cost(next Fire IV)` (instant at Lv100) [BAL; RSR `read`; P].
   c. Paradox 25797 (Lv90) when the marker is up and `MP >= cost(Paradox) + reserve(Despair 800 if owned)` [RSR `read`].
   d. Firestarter Fire III 152 (火苗) when active: cast it, do not hold it (free and instant) [P S3, S6]; use it for movement when needed [P].
   e. Fire IV 3577 (Lv60) while `MP >= cost(Fire IV)` (hearts reduce it) [P, BAL].
   f. If none affordable: Manafont (Tier W) if ready, else swap to ice: Blizzard III 154, made instant by Swiftcast or Triplecast if a charge is available and the next GCD would be a hard cast [BMR `read`].
6. In UI:
   a. Blizzard III 154 if stacks below max.
   b. Blizzard IV 3576 (Lv58) while hearts below `maxHearts` [P].
   c. Paradox in UI when the marker is up (free) [RSR `read`].
   d. When `MP >= 96% max` and hearts full (or `maxHearts == 0`) and no Paradox marker: enter AF with Fire III 152, or with Transpose + instant Fire III if Firestarter is up [BMR `read`].
7. Polyglot at 1 stack: hold for movement if `preferPolyglot` build tag or movement is likely, else spend only on overcap rule (4) [existing `preferPolyglot`, I].
8. Filler fallback: Blizzard/Fire according to phase; Scathe 156 (Lv15, 800 MP) only in Tier M [RSR, WRA `read`].

AoE (n >= 2 for Flare/Freeze lines at Lv50+, n >= 3 for Fire II/Blizzard II lines; [RSR, BAL `read`]; BAL: Freeze feeds two Flares, at 2 targets use Blizzard IV in place of Freeze and prefer Foul):
- AF: Flare 162 (Lv50, all remaining MP, hearts cost) when `n >= 2` and `MP >= cost(Flare)`; Flare Star (Lv100) if soul full; High Fire II 25794 (Lv82)/Fire II 147 (Lv18) at `n >= 3` while MP allows [P].
- UI: Freeze 159 (Lv40) until hearts full at `n >= 3`; Blizzard IV at `n == 2` [BAL; P]; High Blizzard II 25795/Blizzard II 25793 below Lv40 at `n >= 3`.
- Thunder II line [36987 High Thunder II (Lv92), 7420 Thunder IV (Lv64), 7447 Thunder II (Lv26)] when `n >= 3` and the AoE DoT is absent or at most 3 s [P; BMR says 2 targets for the top tier]; one DoT line at a time (they share a slot).
- Foul at `n >= 2`.

BLM Lv31-59 (job Lv30-34: `maxElement = 2`; Lv35+: 3 and Fire III/Blizzard III):
- Lv30-34: loop Fire 141 x N while `MP >= cost(Fire)` in AF; Blizzard 142 in UI until MP full; swap by the free opposite cast (Transpose only per 3.7); Manafont when out of MP [P BLM.b1].
- Lv35-39: Blizzard III 154 to enter ice, Blizzard 142 to refill, Fire III 152 to enter fire, Fire 141 as the AF spender; Umbral Soul in downtime [P BLM.b2, b3].
- Lv40-49: Freeze 159 for AoE; Firestarter (Lv42) spent as described in rule 5d; Thunder III 153 at Lv45 (ttk gate 15 to 21 s in P is its own inference; use 9 s per 3.6.3 [I]).
- Lv50-59: Flare 162, Ley Lines 3573 (Lv52), Aetherial Manipulation 155; at Lv58 Blizzard IV 3576 and hearts: Fire (141) costs 800 instead of 1600 with a heart [P BLM.b5, b6].
- Lv60-71: Fire IV 3577 replaces Fire as spender; Triplecast, Between the Lines (Lv62), Thunder IV 7420 (Lv64) for AoE, Foul 7422 (Lv70) [P BLM.b7].
- Lv72-99: Despair 16505 (Lv72); Xenoglossy 16507 (Lv80); High Fire II/Blizzard II (Lv82); Amplifier 25796 (Lv86); Paradox 25797 (Lv90); High Thunder 36986 (Lv92) and High Thunder II 36987; Retrace (Lv96) [P BLM.b8-b10].
- Lv100: Flare Star 36989; loop Blizzard III > Blizzard IV > Paradox > Fire III > Fire IV x3 > Paradox > Fire IV x3 > Flare Star > Despair [P BLM.b11, BAL].

THM Lv1-30 (class; same guards, the project's own AF/UI numbers are in the kitChange text of `data/jobs/rotations/thm.json`):
- Lv1-3: Blizzard 142 (Lv1) is the only spell until Fire 141 (Lv2). Cycle: Fire 141 while `MP >= cost(Fire)` in AF; Blizzard 142 otherwise; enter fire from full MP [P THM.b1, I].
- Lv4-5: Transpose 149 exists (5 s recast); V3.1 free swap makes it optional: use it only when a Blizzard cast would be a wasted step and Thunderhead is needed [3.7].
- Lv6-11: Thunder 144 (instant, Thunderhead) refresh at 3 s with `ttk >= 9 s`; while moving it is the free movement GCD with no ttk gate [P]; Addle 7560 (Lv8), Sleep 25880 (Lv10) [I].
- Lv12-17: Blizzard II 25793 (Lv12) at `n >= 3`; Lucid 7562 (Lv14) when MP below 75% and not AF; Scathe 156 (Lv15) in Tier M only [P].
- Lv18-19: Fire II 147 (Lv18) at `n >= 3` while MP allows; Swiftcast 7561 (Lv18) for movement [P].
- Lv20-25: two stacks (`ElementalMaximum = 2`): Fire adds a stack per cast, AF2 fire +60%; unchanged priorities [P THM.b6].
- Lv26-30: Thunder II 7447 (Lv26) AoE DoT at `n >= 3` and Thunderhead [P]; Manaward 157 (Lv30, quest-gated).

#### 3.9.2 Warrior line (MRD to WAR), full; Paladin line summarised

Resources: Beast Gauge 獸魂 (Lv35+, +10 Maim, +20 Storm's Path, +10 Storm's Eye, +50 Infuriate, cap 100), 戰場風暴 (Surging Tempest) status, Berserk/Inner Release, combo (`LastWeaponskill`, `ComboUntil`), Infuriate charges, Onslaught charges, enmity state of nearby enemies, own HP and predicted HP.

Tier E:
1. Holmgang 43 (Lv42) when the tank's predicted HP will reach 0 and no cheaper tool is ready [BMR `read` (WAR/MRD/DRK), I for order].
2. Interject 7538 (Lv18) / Low Blow 7540 (Lv12): enemy flagged interruptible, not a boss, within 3 y [BMR `read`; P]. Shield-bash style GCD stun is not used by Warrior.
3. Provoke 7533 (Lv15): an enemy that is not a FATE-level excluded mob targets a non-tank and I am not top enmity [BMR `read`; P MRD.b5 duty].
4. Arm's Length 7548 (Lv32): knockback incoming, or more than one enemy auto-attacking me [BMR `read`; P].
5. Shirk-like co-tank swap: not in the table (Shirk is not owned at these levels); use `cotank` target for Provoke only [I].

Tier W (priority order, slot required):
1. Defiance 48 (Lv10) when the status is absent and I am the active/only tank [P, all tools].
2. Mitigation by predicted tank HP: Rampart 7531 (Lv8) at a telegraphed tankbuster within 4 s or predicted HP below 0.60; Vengeance 44 (Lv38) preferred when Rampart is cooling down; Reprisal 7535 (Lv22) on telegraphed raidwide within 5 s, or when 4 or more enemies target me; Raw Intuition 3551 (Lv56) below 0.75-0.80 predicted while enemies auto-attack me; Thrill of Battle 40 (Lv30) below 0.60; Equilibrium 3552 (Lv58) below 0.60; Nascent Flash/Shake It Off are above Lv70 (outline) [BMR/RSR thresholds `read`; P for 4 enemies; I for order].
3. Berserk 38 (Lv6) in melee, burst policy allows, `ttk >= 15 s` [P], at Lv70+ Inner Release (outline).
4. Infuriate 52 (Lv50): gauge at most 50, and (2 charges, or burst window, or within 3 GCDs of cap) [BMR, RSR `read`; P].
5. Onslaught 7386 (Lv62): keep one charge unless burst or about to cap; also gap closer when out of melee [BMR `read`; P].
6. Upheaval (Lv64) / Orogeny (Lv86) at `n >= 3` / Primal Wrath (Lv96) [outline, BMR `read`].

Tier G (single target at Lv50-59; AoE and lower levels below):
1. Spender: Fell Cleave 3549 (Lv54) or Inner Beast 49 (Lv35) when gauge is at least 50 and (Berserk is active, or gauge is at least 81 with the next step giving +20 / at least 91 before a +10 step, or burst window) [P WAR.b2/b5; BMR `read` for overcap logic].
2. Surging Tempest upkeep: at combo step 3 use Storm's Eye 45 (Lv50) when 戰場風暴 is absent or at most 15 s remain, never when above 31 s; otherwise Storm's Path 42 (Lv26) [P WAR.b4]. (BMR's threshold is "30 s plus a GCD" for the newer 60 s window; the TC 7.3 data used here caps differently, so follow P and re-check after a live test.)
3. Combo chain: Heavy Swing 31 -> Maim 37 -> Storm's Path 42 / Storm's Eye 45. Out of melee range and Tomahawk 46 (Lv15) owned: Tomahawk (breaks the combo), only when stationary target is more than melee range away and not worth walking [P; BMR `read`].
4. AoE: when `n >= 3` (`n >= 2` at Lv40-49, `n >= 4` for Steel Cyclone/Fell Cleave choice at Lv54-59): Overpower 41 (Lv10) -> Mythril Tempest 16462 (Lv40); spender is Steel Cyclone 51 (Lv45) or Decimate 3550 (Lv60) [P WAR.b3-b6; BMR `read`].
5. Moving/out of reach: Tomahawk, Onslaught (Tier W gap closer).
6. If the tank's HP is below 0.50 at a Storm's Path step: take Storm's Path (heals 250) even when Storm's Eye is due [P MRD.b6; existing combo-heal].

Lower levels (class MRD, same guards): Lv1-3 Heavy Swing 31; Lv4-5 Maim 37 loop; Lv6-9 Berserk 38 and Rampart 7531 (Lv8); Lv10-14 Overpower 41 at `n >= 2` and Defiance 48, Low Blow (Lv12); Lv15-25 Tomahawk 46, Provoke 7533 (Lv15), Interject (Lv18), Reprisal (Lv22), AoE stays at `n >= 2`; Lv26-30 Storm's Path 42 and AoE breakpoint 3; Lv30 Thrill of Battle 40 below 0.60 HP; Lv32 Arm's Length; Lv35 gauge starts and Inner Beast 49; Lv38 Vengeance 44; Lv40 Mythril Tempest; Lv42 Holmgang 43; Lv45 Steel Cyclone 51; Lv48 Shake It Off-class tools are above Lv50 (outline). Job WAR starts at Lv30 and inherits MRD.

Paladin line (summary, ids in Appendix A): GLA Lv1-30 Fast Blade 9 -> Riot Blade 15 -> Rage of Halone 21 (Lv26; Royal Authority 3539 at Lv60); Total Eclipse 7381 (Lv6) at `n >= 2`, `n >= 3` from Lv26, with Prominence 16457 (Lv40) as step 2; Fight or Flight 20 (Lv2) on cooldown with `ttk >= 15 s`; Spirits Within 29 / Expiacion 25747 (Lv30 / Lv86) and Circle of Scorn 23 (Lv50) on cooldown; Goring Blade 3538 (Lv54) inside Fight or Flight; Sheltron 3542 (Lv35) at Oath gauge at or above 50 when mitigation is wanted or at 100; Iron Will 28 (Lv10) stance; Sentinel 17 (Lv38), Bulwark 22 (Lv52), Hallowed Ground 30 (Lv50) per the same predicted-HP ladder; Intervene 7382 (Lv62) charges for gap close; Cover 27 (Lv45) as co-tank tool [P GLA/PLD files; BMR `read` for PLD short mitigation needing 50 Oath].

#### 3.9.3 Healer: Conjurer and White Mage (full)

Resources: MP, Lily and Blood Lily (Lv52+/74+), Freecure proc (Lv32, Cure -> next Cure II free), Thin Air charges (Lv58), Presence of Mind, dead-member list, predicted HP list, removable debuffs, own DoT remaining on the DoT target.

Tier E:
1. Raise (3.6.5) when someone is dead: Swiftcast 7561 (Lv18) in a slot, then Raise 125 (Lv12; 8.0 s, 2400 MP); Thin Air 7430 first when owned [WRA, BMR, RSR `read`; P].
2. Emergency single heal: Benediction 140 (Lv50) at predicted HP at most 0.25 [WRA 0.20, RSR 0.30, P 0.25; I = 0.25].
3. Addle-type healer role actions are not used; Surecast 7559 (Lv44) for knockbacks [P].

Tier W (slot required, before any GCD heal):
1. Tetragrammaton 3570 (Lv60) at predicted HP at most 0.50 on one member [BMR, WRA `read`].
2. Asylum 3569 (Lv52) when a raidwide is telegraphed within 5 s or party average is at most 0.75 and the actor has stood still 5 s (not moving) [WRA `read`; P].
3. Assize 3571 (Lv56) on cooldown when any enemy within 15 y or party average at most 0.85; restores 5% MP (TC tooltip per P) [P, WRA `read`; BMR says "hit something"].
4. Presence of Mind 136 (Lv30): after 3 GCDs of combat, `ttk >= 15 s`, and no emergency pending [WRA `read`, P].
5. Lucid Dreaming 7562 (Lv14) at MP at most 75% [BMR 70, WRA 65/75, P 80; I = 75].
6. Thin Air 7430 (Lv58) when the next GCD costs at least 1000 MP; hold the last charge for Raise [RSR `read`].
7. Temperance/Plenary/Liturgy/Divine Benison/Aquaveil are above Lv60-80 (outline, appendix B).
8. Aetherial Shift 37008 (Lv40 per the TC table; reposition) only on a script request [P].

Tier G, in order:
1. Heals chosen by the forecast (`PlanHealing`, gate 0.65 predicted) with this ordering when several are legal: single: Afflatus Solace 16531 (Lv52; 0 MP, instant) if a Lily is available; Regen 137 (Lv35) on the tank if absent and tank below 0.90, only if the target is above 0.30; Cure II 135 (Lv30); Cure 120 (Lv2) below Lv30 or when MP is below 20% or Freecure is not applicable; area: Afflatus Rapture 16534 (Lv76) if owned; Medica II 133 (Lv50) as the HoT when fewer than half the party have it; Cure III 131 (Lv40) when party spread is at most 0.25 and average is at most 0.60; Medica 124 (Lv10) otherwise [RSR/BMR/WRA `read`; P].
2. Cleanse: Esuna 7568 (Lv10) on a member with a removable debuff when no heal is pending and that member is at or above 0.40 [WRA `read`; BMR requires more than a GCD plus 1.14 s left on the debuff].
3. DoT: Dia (Lv72), else Aero II 132 (Lv46), else Aero 121 (Lv4): refresh at 3 s remaining (instant, usable while moving); `ttk >= 12 s`; do not target dying enemies (BMR `read`); on trash, apply while the tank gathers then switch [P].
4. AoE damage: Holy 139 (Lv45; stun 4 s then shorter) when `n >= 3` within 8 y, or `n >= 2` from Lv70 (BMR: 2 at Lv70, 3 below `read`), or `n >= 2` when stun is needed [P].
5. Lily/Blood Lily spenders when not needed for heals: Afflatus Misery 16535 (Lv74) when Blood Lily is full; dump Solace/Rapture at overcap (2 lilies and the third within 3 GCDs [RSR `read`]).
6. Damage filler: best owned of [Glare line (Lv72+, rows not read for this document; take them from `data/jobs/generated/whm/actions.json`), Stone IV 7431 (Lv64), Stone III 3568 (Lv54), Stone II 127 (Lv18), Stone 119 (Lv1)] [P filler chain].
Movement (Tier M): DoT if due, Lily heal if a heal is needed, Swiftcast heal/raise if needed, otherwise wait; never a hard-cast filler while moving [RSR/WRA `read`].
Pre-pull: Regen 137 on the tank at 5 to 3 s before contact when owned [RSR, WRA `read`].

Levels (Conjurer 1-30, White Mage 30+): Lv1-3 Stone 119 and Cure 120 (Lv2); Lv4-9 Aero 121 (Lv4), Repose 16560 (Lv8) manual only; Lv10-17 Medica 124 and Esuna 7568 (Lv10), Raise 125 (Lv12), Lucid 7562 (Lv14); Lv18-29 Stone II 127 and Swiftcast 7561 (Lv18); Lv30-34 Cure II 135, Presence of Mind 136; Lv35-44 Regen 137 (Lv35), Cure III 131 and Aetherial Shift 37008 (Lv40), Surecast 7559 (Lv44); Lv45-51 Holy 139, Aero II 132 (Lv46), Rescue 7571 (Lv48, script only), Medica II 133 and Benediction 140 (Lv50); Lv52+ lily line and the rest in the outline [P CNJ/WHM brackets, appendix A].

#### 3.9.4 Other jobs (outline only)

Appendix B is generated from `data/jobs/rotations/*.json` and regrouped to 1-15, 16-30, 31-50, 51+. It lists, per group, the ordered first-action of each single-target rule, upkeep/burst/resource actions, the AoE breakpoint and the gauge and status inputs read by the rules. Marked "outline": the order is the order inside the JSON file, which the JSON authors wrote as priority order but nobody has run; the inputs column is the list of gauge/status names the engine must expose before the job can be implemented. Jobs whose first level is above a group show "n/a". Source column for every outline row is `project-data` (The Balance leveling and basic guides plus the TC tables, see `docs/job-rotations.md` section 3); I did not re-verify these against the tools read in Part 1.

Role patterns reused for all outline jobs: melee DPS (Fight/combos/positional: positionals are not modelled, treat as a non-requirement; gauge spend at cap or in burst), physical ranged (song/dance cycles, proc GCDs, Peloton-type utility off), casters (cast-time and movement chain), tanks (3.9.2), healers (3.9.3), pet jobs (SMN/SCH fairy: the pet follows the owner; auto-cast of pet commands is a later step).

### 3.10 Where this stops being enough (not designed)

Positionals, True North, pet command bar, Dance step input, Mudra sequencing (NIN), Blue Mage spell sets, Limit Break targeting (already `TryAutoLimitBreak`), encounter-specific mechanics (the encounter layer decides movement and telegraphs). These need job-specific input surfaces and are listed as open questions.

---

## 4. Implementation plan

Each step is small, independently shippable, has a rules-level check (extend `tests/Reimagined.Combat.Checks` or `tests/Reimagined.JobSim/Golden.cs`) and a live-client observation. The parallel agent editing the server owns code; this plan only orders the work.

| # | Step | Rules-level check | What must be seen in the live client |
|---|---|---|---|
| 1 | Front translation for non-GCD actions: add `utility-used` (and Tier E/W oGCDs) to `OriginalFront/Program.cs` `Translate`, and `bridge_front.py` handling for player and companion | Existing front self-check (`Program.cs:740-760`) extended: an oGCD produces a front `cast` message with `castSeconds` 0 and the right Action id; no duplicate for GCDs | Player AUTO THM uses Lucid/Addle with visible animation and cooldown on the hotbar; companion healer's oGCD animates; no later GCD is skipped (check the E5 problem of skipped queued actions, `bridge_front.py:453`) |
| 2 | Slot module: `DecisionContext` plus `CanWeave`, default lock 0.6 s for every kit, `safetyMargin` | New check: for each job file that has weave rules, no two oGCDs in one lock window and none inside the last margin of a GCD; a Swiftcast-before-Raise pair fits one slot | GCD cadence of the player and one companion unchanged on a stopwatch against a Lv10 THM dummy fight; measure client lag effect (Q1) |
| 3 | Real `interruptible` flag in encounter data and the `enemy.casting.interruptible` condition | Check: boss telegraphs and non-interruptible casts never trigger Interject/Low Blow; flagged casts do | A tank companion interrupts a flagged trash cast and ignores a boss cast |
| 4 | TTK estimator (3.6.3) replacing `TimeToKill` | Check: estimate within 30% after 3 s of known party damage on a scripted dummy; trash one-shot gets 0; boss gets 999 until samples | A dying trash mob is not DoT'd (no Thunder/Aero in the last seconds) |
| 5 | Owned-chain resolver and `ifAbsent` semantics (3.5): families, `maxPolyglot/hearts` thresholds, tag families for draft abilities | Check: generated builds with Fire IV but no Blizzard IV, Blizzard IV without Fire IV, and no Thunder III each still produce a legal loop without idling; golden comparison of legacy output unchanged for jobs not yet migrated | Build-limited BLM run completes a fire/ice cycle |
| 6 | THM/BLM migration: move `PlanPriority`'s BLM branches into data rules per 3.9.1 (Firestarter spend, Flare Star ungated, Triplecast/Swiftcast movement chain, Ley Lines, Manafont, Amplifier, Lucid change, Thunder ttk gate) | JobSim golden for THM Lv1/12/20/30 and BLM Lv35/60/72/100: sequence of cast ids and MP at each cast against the table; Thunder never refreshed before 3 s; no cast of Fire IV with MP below cost; Flare Star cast when soul is 6 | Watch the player's Fire/Ice cycle at Lv30 and Lv100 in the client; MP bar and element gauge consistent |
| 7 | Movement chain (3.6.6) and `holdStillWanted` | Check: moving BLM with Triplecast uses instants in the table order; with no instants it does not start a hard cast; `MovementInterruptsHardcasts` obeyed | Player AUTO while the human runs: no cast bars cancelled repeatedly |
| 8 | WAR/MRD migration per 3.9.2: gauge spending, Storm's Eye upkeep, AoE breakpoints by level, stance, mitigation ladder with predicted tank HP, provoke, Arm's Length, Holmgang | Check: Lv35 gauge never over 100 in a 2 min dummy run; Storm's Eye refresh window; Overpower at 2 targets Lv10-25 and 3 at Lv26+; Rampart used before a telegraphed tankbuster; Holmgang only when predicted HP reaches 0 | Companion tank holds a pack in the quarry fight; mitigation visible; existing pull checks (`tests/verify_tank_pull_field.py`) still pass |
| 9 | Healer migration per 3.9.3: oGCD-first tier, spread-based single/area choice, Raise with Swiftcast and guards, Esuna, Regen pre-pull, DoT and Holy rules | Check: a scripted raidwide with Benediction and Asylum available uses oGCDs first and a GCD heal only if still needed; raise not duplicated; healer never hard-casts while moving | Companion CNJ/WHM raises a downed player with Swiftcast, heals before a telegraphed hit |
| 10 | Party burst window (3.6.7) and pooled-resource spenders for gauge jobs | Check: gauge never overcaps in a fixed-length dummy for the migrated jobs | Visible alignment of two companions' burst |
| 11 | Outline jobs in waves: tanks (PLD, DRK, GNB), healers (SCH, AST, SGE) first, then DPS by gauge complexity | Per job: resource inputs exposed, golden loop for Lv30/50/70/100, no idle GCDs | One live run per role pair |
| 12 | Audit and documentation: update `docs/job-rotations.md` section 6, `docs/progress.md`, link this design | Tests listed above pass; document differences from tools stay recorded | Human playtest notes, not substitute for the above |

Rollout rule: migrate one job at a time behind its strategy file so the legacy `PlanPriority` result stays reproducible by the golden test until the job's rules replace it.

### 4.2 Implementation status (2026-12-06)

Engineering checks only. Nothing below was run in the original client or played.

| Step | Status | Where | Evidence |
|---|---|---|---|
| 2 | Done in the rules. `DecisionContext`, `CanWeave` (BMR structure plus a 6-tick margin), default 0.6 s lock for automatic decisions of every kit job (manual commands keep explicit values only; no-kit catalogs keep 0). Role oGCDs (`UseRole`) now start the lock. | `src/Reimagined.Combat/Decision.cs`, `Kit.cs`, `AdditionalEffects.cs`, `StrategyRunner.cs`, `CombatWorld.cs` | Combat check `auto_weaves_fit_one_lock_window_and_never_end_inside_the_gcd_margin` (all weave-rule jobs plus THM/BLM at Lv30/50/100), `swiftcast_for_raise_weaves_in_one_slot_without_delaying_the_gcd` (slot only, see Q11). Client lag (Q1) not measured. |
| 4 | Done in the rules. Rolling 8 s window, 3 s and 2 hits minimum; boss 999 and one-volley trash 0 by default. Public diagnostic `CombatWorld.EstimateTimeToKill(enemyId)`. | `src/Reimagined.Combat/TimeToKill.cs`, `State.cs` | Combat check `time_to_kill_estimate_tracks_party_damage_and_skips_one_shot_trash`. |
| 5 | Done for THM/BLM. Owned = in the run, level reached, supported; `ResolveChain` upgrade-to-base; `FallbackAttack` (highest owned ready reachable attack or element transition) so the actor never idles. Families and thresholds are kit data (`"autoRotation"` in `data/jobs/curated/thm.kit.json`, `blm.kit.json`), validated against the catalog. Other jobs keep their legacy planner. | `Decision.cs` | JobSim `rotation`: BLM Lv60 Fire IV without Blizzard IV, Blizzard IV without Fire IV, no Thunder III all loop with no idle GCD. Legacy JobSim `golden` byte-identical (736 scenarios). |
| 6 | Done for THM/BLM (model `elemental-v1`): 3.9.1 order, fire/ice and MP identity kept (V3.1 engine rules unchanged). Keep/change items in 3.7 applied. | `src/Reimagined.Combat/ElementalRotation.cs`, `Planning.cs` | JobSim `rotation` 12 scenarios (THM Lv1/12/20/30, frugal; BLM Lv35/60/72/100; three build-limited pools), golden `tests/Reimagined.JobSim/rotation-golden.txt`, evidence `evidence/jobs/rotation-golden-thm-blm.txt`. Assertions: no spell below its MP cost, no Thunder refresh above 3 s, idle gap at most 45 ticks, Flare Star before leaving fire, at least 2 fire-to-ice swaps. |
| 3 (rules part) | Done in Combat. Additive contract field `EnemyAttackDefinition.Interruptible` (`bool?`, trailing, default null). `true`/`false` decide; `null` keeps the legacy rule (non-boss casts only). Used by the Kit interrupt duty, the `enemy.casting.interruptible` / `target.casting` conditions and the role rotation. The encounter data in `config/` (Server-owned) does not set it yet. | `Contracts.cs`, `Kit.cs`, `StrategyRunner.cs`, `RoleRotation.cs` | Combat check `tank_interrupts_only_casts_flagged_interruptible`; JobSim `roles` party scenarios (Interject only on the flagged cast). |
| 8 | Done for MRD/WAR and GLA/PLD (model `tank-v1`). Combo upkeep (Storm's Eye at 10 s or less left), Storm's Path heal at 50% HP or less, gauge spender held for the buff and when the next gain fits, Infuriate when the gain fits, Sheltron at max gauge. Stance on only when off and no other tank holds one. Level-banded AoE breakpoint. Mitigation ladder from predicted HP (BMR AutoMit: <0.8 short, <0.6 or own buster long, then Rampart, then short; never stacked on an active long). Invulnerability at predicted 0 or HP 0.2 or less. Provoke a threatening enemy held by a non-tank. Interject only flagged casts; Low Blow only non-boss casts. Second Wind. Burst buffs on a boss or a target with TTK 15 s or more; oGCD damage when the buff is up or more than 15 s away. Ranged uptime when no melee action reaches. | `src/Reimagined.Combat/RoleRotation.cs`, `data/jobs/curated/{mrd,war,gla,pld}.kit.json` (`autoRotation`) | JobSim `roles`: MRD Lv1/15/30, WAR Lv35/50, GLA Lv1/15/30, PLD Lv50, single target and pack. No idle GCD, no overcap of a spendable gauge, no cancel, area actions on the 4-mob pack. Combat checks `tank_mitigation_ladder_uses_long_cooldown_first_and_never_stacks_on_it` and `tank_provokes_an_enemy_held_by_a_non_tank`. |
| 9 | Done for CNJ/WHM (model `healer-v1`). Order: instant Raise while Swiftcast is up; party heal by spread (radius 15, spread 0.25 or less, average 0.75 or less, at least 2 hurt); single heal by forecast (the existing `PlanHealing`); Raise (Swiftcast woven first, hardcast only if Swiftcast is more than 8 s away or no enemy is left, never while moving or threatened; dead for 3 s or more, not already being raised; healer, then tank, then others); Misery at 3 Blood Lilies; Lily heal at full lilies only once Misery is owned (BMR; before Lv74 a capped lily is left, JobSim simulate shows 2 lily overcap points for WHM Lv70). oGCDs: Swiftcast for Raise, Benediction at 0.25 or less, other oGCD heals at 0.5 or less, Esuna (remaining > GCD + 1.14 s, target HP 0.4 or more), Regen on the tank between 0.3 and 0.8, Presence of Mind after 7.5 s in combat with TTK 10 s or more, Lucid at MP 0.7 or less. DPS: DoT upkeep (3 s window, TTK gate 10 s, 2 targets at most), Holy at the level breakpoint, then the best filler. **Q11 fixed**: an instant reserved for Raise (`InstantReservedForRaise`) is not used by any other automatic cast and does not shorten heal forecasts. | `RoleRotation.cs`, `Casting.cs`, `Healing.cs`, `data/jobs/curated/{cnj,whm}.kit.json` | JobSim `roles`: CNJ Lv1/30 dummy, WHM Lv50 pack, and party scenarios CNJ Lv12 (hardcast Raise, Swiftcast not yet owned), CNJ Lv20, WHM Lv30/50 with MRD/WAR/PLD (scripted death at 20 s; raised, Esuna cleanses, nobody else dies). Combat checks `swiftcast_for_raise_weaves_in_one_slot_without_delaying_the_gcd` (the GCD after Swiftcast is the instant Raise) and `healer_keeps_a_swiftcast_reserved_for_raise_off_cure_under_heal_pressure`. |
| 11 (outline) | ARC (model `outline-v1`, marked outline): procs, DoT upkeep with the TTK gate, AoE at 3 targets, legacy song and charged-arrow selectors kept, Raging Strikes on boss or TTK 15 s or more, self Second Wind at 0.5. BRD stays on the legacy planner. | `data/jobs/curated/arc.kit.json` | JobSim `roles` ARC Lv1/15/30/50 dummy and Lv30 pack. |
| 12 (starter classes, outline) | PGL/MNK, LNC/DRG, ROG/NIN, ACN/SMN (model `outline-v1`) and SCH (model `healer-v1`), added 2026-12-06 from the generated TC data to Lv50. Catalogs `pugilist-starter.json`, `lancer-starter.json`, `rogue-starter.json`, `arcanist-starter.json` (built by `work/engine_jobs/make_starters.py`), curated kits and strategies per job. Loops: PGL/MNK run the three-form cycle (連擊 -> 盜龍身形 -> 雙掌打/正拳 -> 猛虎身形 -> 破碎拳/崩拳 -> 魔猿身形; one self status `monk_form` whose name is the current form, form-gated actions use `requiresStatus`), with the AoE form chain (破壞神衝, 四面腳, 地烈勁) at 3 targets; LNC/DRG run 精準刺 -> (開膛槍 when 龍槍 is down or at 10 s, else 貫通刺) -> (櫻花怒放 with its DoT | 直刺), 貫穿尖 out of reach, 猛槍 and the oGCD attacks (跳躍, 龍炎衝) in the burst weave, 死天槍 at 3 targets; ROG/NIN run 雙刃旋 -> 絕風 -> 旋風刃, 血雨飛花 at 3 targets, 奪取 and 斷絕 as oGCDs; ACN/SMN spam 毀滅 (中毀滅 from Lv30), 迸裂 at 3 targets, 吸取能量 -> 潰爛爆發 on the `aetherflow` gauge; SCH uses the CNJ/WHM healer block (Physick, Succor, Lustrate, Esuna, Swiftcast raise, Lucid, Bio DoT, Ruin filler, Art of War). No idle GCD in any scenario. Missing mechanics are in the data-gap list below. | `data/jobs/*-starter.json`, `data/jobs/curated/{pgl,mnk,lnc,drg,rog,nin,acn,smn,sch}.kit.json`, `data/jobs/strategies/*.json`, `src/Reimagined.Combat/RoleRotation.cs` (`PlanGaugeGenerator`) | JobSim `starters` 27 scenarios, golden `tests/Reimagined.JobSim/starters-golden.txt`, recruitability check (`CompanionPlanner.PlanRoles`, Lv15/30/50) and the autoRotation guard. Engineering only. |
| D (guard) | `work/engine_jobs/make_curated.py` refuses to write a kit that would lose a listed `autoRotation` block; the list is `data/jobs/curated/auto-rotation-models.json`, also read by JobSim `starters`. | `work/engine_jobs/make_curated.py`, `data/jobs/curated/auto-rotation-models.json` | JobSim `starters` (`autoRotation:` failures). |
| 1, 7, 10, 11 (rest) | Not started (BRD and the jobs above Lv50 outside the starter classes). | | |

Engineering checks only. Healer and tank thresholds were re-read at source (2026-12-06 re-reads, recorded next to each value in the kit files as `source`). Values that sit between tools are labelled `implementation_choice`.

Source corrections from the step 8/9 re-read (BMR @30dea8fa25, RSR @ab85a41d0d, Wrath @e34e8b8489):
- BMR never casts Benediction and leaves Regen commented out. Wrath uses Benediction at 20%, RSR at 30%. The project uses 0.25, labelled `implementation_choice`.
- Lucid: BMR (xan WHM) at MP 70% or less; Wrath at 6500 MP, RSR at 6000 MP. The project uses 0.7.
- AoE breakpoints differ between tools. Holy: BMR 2 at Lv70, otherwise 3; RSR 3. Tank AoE: RSR 2, BMR 3 with a TODO for low levels. The project uses level bands: MRD/WAR 2 from Lv1, 3 from Lv26, 2 from Lv40, 3 from Lv50; GLA/PLD 2, then 3 from Lv26; healers 3 except 2 at Lv70.
- Storm's Eye refresh: Wrath advanced uses 10 s or less, BMR 30 s plus one GCD, RSR 9 GCDs. The project uses 10 s.
- Infuriate: RSR at gauge 50 or less, Wrath at 40 or less, BMR never above 50. The project fires it only when the gain fits under the cap.
- Sheltron: RSR and Wrath at 100. The project uses the gauge maximum.

Data gaps (Combat-side, data/jobs), status 2026-12-06 after the starter-class work:
- Fixed: `pld.spirits_within` and `gla.circle_of_scorn` now carry `castSeconds: 0` (TC cast 0.0, oGCD). Scan of every catalog for oGCD attacks or heals without `castSeconds`: the same defect remains on `brd.pitch_perfect`, `brd.empyreal_arrow`, `brd.sidewinder` (all in `job-promotions.json`, a legacy-golden file; BRD has no autoRotation block, so no live effect) and on utilities without potency (`mrd.berserk`, `tank.*`, `ranged.*`, `gla.*` role actions, `war.infuriate`), where the missing value is harmless because they are woven by flag, not by cast time.
- Fixed: Reprisal (雪仇, TC 7535, Lv22, 60 s, 5 m, 10 s / 15 s from Lv98) added to GLA and PLD as `gla.reprisal` with `roleEffect: reprisal`, fired by `PlanTankDuties` on the mitigation ladder's trigger (`tank.reprisal`, implementation_choice threshold).
- Blocked (legacy golden): every addition to MRD/WAR/CNJ/WHM. `Golden.LegacyFiles` loads `marauder-starter.json`, `conjurer-starter.json`, `job-promotions.json` directly and prints the `# supported` id list; adding one unused ability (`war.upheaval`) changed line 1 of the 736-scenario golden (measured). Ready-to-apply entries and the engine rules they need are in `work/engine_jobs/pending/legacy-blocked-additions.json` (Equilibrium, Upheaval, Raw Intuition, Tetragrammaton, Asylum, Temperance, Assize). Needing a new engine effect: Holmgang (survive at 1 HP), Thrill of Battle (max-HP modifier), Onslaught (movement-aware gap closer), Bulwark (block), Thin Air (consumed free-cast status).
- Pets, mudra, ground zones, line shapes, chakra: not modelled, nothing faked. Carbuncle and the summoned Egis (SMN loses the TC summon actions 火神/土神/風神召喚 and the gem skills), the fairy (SCH), Ninjutsu and Trick Attack (NIN), Meditation/Steel Peak/Forbidden Chakra and Perfect Balance (MNK), Life Surge and the movement actions (DRG), form-conditional power buffs (連擊/正拳/崩拳 follow-up potency 功力 stacks), positionals inside a combo (the engine takes `comboPotency` and ignores a rear/flank bonus there: 旋風刃, 櫻花怒放).
- ROG/NIN: the TC ClassJob row for ROG has no starting town and no starter weapon (both 0), so ROG and NIN have no starter and are not candidates of `CompanionPlanner` (needs `StartingTownId`); they are reachable through `Golden.FullKit` and the data only.
- SCH: base class ACN has partyRole `damage`, so `CompanionPlanner` never offers SCH for a healer slot (`Candidates` takes classes of the slot's role). Needs a Runs change (outside this work).
- Healer off-GCD damage (Energy Drain on SCH) has no planner slot; `smn.painflare` loses the weave order to `acn.fester` (single versus area oGCD spender selection not designed).
- Not in the catalog (unchanged from before): Holmgang, Thrill of Battle, Raw Intuition, Equilibrium, Onslaught, Upheaval, Bulwark, Tetragrammaton, Asylum, Assize, Thin Air, Temperance (see Blocked above).
- Regen and Esuna are utilities in this engine (no GCD), so they are woven.
- The utility cleanse path does not charge Esuna's MP (unverified against TC).

Engine behaviour found by the party goldens: autopilot movement (`Planning.ThinkMovement`) steps out of any telegraph it stands in, including a 40 m boss-centred raidwide that cannot be avoided. A healer can walk out of spell range during a hard cast this way and get `target-or-resource-invalidated`. The goldens use a 12 m raidwide. An unavoidable flag on movement is not designed (`AvoidableGroundWarning` is presentation only).

Note: the `"autoRotation"` block lives in the curated kit files. `work/engine_jobs/make_curated.py` keeps it (it only refreshes sections it owns) and now refuses to write a kit that would lose a block listed in `data/jobs/curated/auto-rotation-models.json`; JobSim `starters` checks the same list. Never run `make_curated.py` without job arguments on the live tree: it rewrites every job.

### 4.1 Open questions

- Q1 (still open after step 2; the margin is 6 ticks). Does the client path delay the next GCD animation when a player oGCD is queued late? Needs a live measurement (e5d lag 0.1-0.95 s only measured for GCD requests). The margin stays 0.1 s until measured.
- Q2. How should the rules emit player oGCDs to the client: native queue (`CAT_CAST_QUEUE`) versus effect-only? The queue path had problems when mixed with server casts (`bridge_front.py:453-457`).
- Q3. Threshold sets are my selection among several tools' values; none is TC-specific. They should be tuned in play, and DPS-loss/HP-loss logs added to the combat evidence output.
- Q4. Surging Tempest window and Beast Gauge cap differ between the tools read (patch 7.5x values) and the TC 7.3 data used by this project; re-check in the rules data before encoding.
- Q5. TTK estimator behaviour in encounters with phases and invulnerable states is not designed.
- Q6. TC value for Fire/Blizzard AF/UI costs and heart cancelling in V3.1 are project-adapted (`docs/auto-combat-v31.md`, `blackmage-v31.json`); I did not re-derive them. Tables use `costNext`.
- Q7. Companion "humanisation" (a short random lockout at pull, as BMR does) is not decided; keep deterministic until a reason appears.
- Q8. Positionals, pets, Mudra, Dance steps need input surfaces (3.10).
- Q11 (found 2026-12-06 by the step 2 check; fixed by step 9, see 4.2). CNJ: `heal-forecast` runs before the `heal.raise` rules, so the instant from a woven Swiftcast can be consumed by a Cure, and at GCD-ready the raise rule hard-casts (8 s) before any slot exists. Step 9 must order raise before GCD heals and hold the instant for Raise.
- Q9. Source gaps (2026-12-06 re-check done for RSR @ab85a41d0d, BMR @30dea8fa25, Wrath @e34e8b8489 BLM files: corrections are inline above; still unread: RSR's TTK tracker, BMR `SelectDotTarget`, Wrath `DottableEnemy`, the Balance page numbers, AoE breakpoints per tier). Original note: AEAssist has no public source found; RSR's TTK tracker, BMR `SelectDotTarget`, Wrath `CanWeave`/`DottableEnemy` and the animation-lock constants were not read; the fetch summaries paraphrased files rather than quoting them, so every number labelled `read` should be re-checked against the file at the recorded revision before it is hard-coded.
- Q10. The TC official guide and 灰機 Wiki gave no rotation data (per `docs/job-rotations.md`), so no TC-community cross-check of priorities exists.

---

## Appendix A. Action id table (TC sheet values)

Generated from `data/jobs/generated/<job>/actions.json` (`thm blm war mrd pld gla cnj whm`), for the ids used in section 3.9. Columns: Action row id, TC name, unlock level, type, cast seconds, recast seconds, MP or gauge cost (sheet, interpreted), range metres (-1 melee/target dependent, 0 self/area).

| Id | Name | Lv | Type | Cast | Recast | Cost | Range |
|---|---|---|---|---|---|---|---|
|9|先鋒劍|1|GCD|0.0|2.5|-|-1|
|15|暴亂劍|4|GCD|0.0|2.5|-|-1|
|16|盾牌猛擊|10|GCD|0.0|2.5|-|-1|
|17|預警|38|oGCD|0.0|120.0|-|0|
|20|戰逃反應|2|oGCD|0.0|60.0|-|0|
|21|戰女神之怒|26|GCD|0.0|2.5|-|-1|
|22|壁壘|52|oGCD|0.0|90.0|-|0|
|23|厄運流轉|50|oGCD|0.0|30.0|-|0|
|24|投盾|15|GCD|0.0|2.5|-|20|
|27|保護|45|oGCD|0.0|120.0|50 忠義|20|
|28|鋼鐵信念|10|oGCD|0.0|2.0|-|0|
|29|深奧之靈|30|oGCD|0.0|30.0|-|-1|
|30|神聖領域|50|oGCD|0.0|420.0|-|0|
|31|重劈|1|GCD|0.0|2.5|-|-1|
|37|凶殘裂|4|GCD|0.0|2.5|-|-1|
|38|狂暴|6|oGCD|0.0|60.0|-|0|
|40|戰慄|30|oGCD|0.0|90.0|-|0|
|41|超壓斧|10|GCD|0.0|2.5|-|0|
|42|暴風斬|26|GCD|0.0|2.5|-|-1|
|43|死鬥|42|oGCD|0.0|240.0|-|6|
|44|復仇|38|oGCD|0.0|120.0|-|0|
|45|暴風碎|50|GCD|0.0|2.5|-|-1|
|46|飛斧|15|GCD|0.0|2.5|-|20|
|48|守護|10|oGCD|0.0|2.0|-|0|
|49|原初之魂|35|GCD|0.0|2.5|50 獸魂|-1|
|51|鋼鐵旋風|45|GCD|0.0|2.5|50 獸魂|0|
|52|戰嚎|50|oGCD|0.0|60.0|-|0|
|119|巨岩|1|GCD|1.5|2.5|200 MP|25|
|120|療傷|2|GCD|1.5|2.5|400 MP|30|
|121|勁風|4|GCD|0.0|2.5|200 MP|25|
|124|醫治|10|GCD|2.0|2.5|900 MP|0|
|125|復活|12|GCD|8.0|2.5|2400 MP|30|
|127|中巨岩|18|GCD|1.5|2.5|200 MP|25|
|131|大療傷|40|GCD|2.0|2.5|1500 MP|30|
|132|中勁風|46|GCD|0.0|2.5|200 MP|25|
|133|醫濟|50|GCD|2.0|2.5|1000 MP|0|
|135|中療傷|30|GCD|2.0|2.5|1000 MP|30|
|136|神速詠唱|30|oGCD|0.0|120.0|-|0|
|137|再生|35|GCD|0.0|2.5|400 MP|30|
|139|神聖|45|GCD|1.5|2.5|400 MP|0|
|140|天賜祝福|50|oGCD|0.0|180.0|-|30|
|141|火焰|2|GCD|2.0|2.5|800 MP|25|
|142|暴雪|1|GCD|2.0|2.5|400 MP|25|
|144|雷電|6|GCD|0.0|2.5|-|25|
|147|中火焰|18|GCD|3.0|2.5|1500 MP|25|
|149|星靈移位|4|oGCD|0.0|5.0|-|0|
|152|大火焰|35|GCD|3.5|2.5|2000 MP|25|
|153|大雷電|45|GCD|0.0|2.5|-|25|
|154|大暴雪|35|GCD|3.5|2.5|800 MP|25|
|155|乙太步|50|oGCD|0.0|10.0|-|25|
|156|崩潰|15|GCD|0.0|2.5|800 MP|25|
|157|魔法護盾|30|oGCD|0.0|120.0|-|0|
|158|魔泉|30|oGCD|0.0|120.0|-|0|
|159|冰寒|40|GCD|2.0|2.5|1000 MP|25|
|162|火光|50|GCD|2.0|2.5|all MP|25|
|3538|瀝血劍|54|GCD|0.0|2.5|-|-1|
|3539|王權劍|60|GCD|0.0|2.5|-|-1|
|3540|聖光幕簾|56|oGCD|0.0|90.0|-|0|
|3541|深仁厚澤|58|GCD|1.5|2.5|4000 MP|30|
|3542|盾陣|35|oGCD|0.0|5.0|50 忠義|0|
|3549|裂石飛環|54|GCD|0.0|2.5|50 獸魂|-1|
|3550|地毀人亡|60|GCD|0.0|2.5|50 獸魂|0|
|3551|原初的直覺|56|oGCD|0.0|25.0|-|0|
|3552|泰然自若|58|oGCD|0.0|60.0|-|0|
|3568|大巨岩|54|GCD|1.5|2.5|300 MP|25|
|3569|庇護所|52|oGCD|0.0|90.0|-|30|
|3570|神名|60|oGCD|0.0|60.0|-|30|
|3571|法令|56|oGCD|0.0|40.0|-|0|
|3573|黑魔紋|52|oGCD|0.0|120.0|-|0|
|3576|超暴雪|58|GCD|2.0|2.5|800 MP|25|
|3577|超火焰|60|GCD|2.0|2.5|800 MP|25|
|7381|日全蝕|6|GCD|0.0|2.5|-|0|
|7382|干預|62|oGCD|0.0|10.0|50 忠義|30|
|7386|猛攻|62|oGCD|0.0|30.0|-|20|
|7419|魔紋步|62|oGCD|0.0|3.0|-|25|
|7420|超雷電|64|GCD|0.0|2.5|-|25|
|7421|三連詠唱|66|oGCD|0.0|60.0|-|0|
|7422|穢濁|70|GCD|2.0|2.5|-|25|
|7430|無中生有|58|oGCD|0.0|60.0|-|0|
|7431|超巨岩|64|GCD|1.5|2.5|400 MP|25|
|7447|中雷電|26|GCD|0.0|2.5|-|25|
|7531|鐵壁|8|oGCD|0.0|90.0|-|0|
|7533|挑釁|15|oGCD|0.0|30.0|-|25|
|7535|雪仇|22|oGCD|0.0|60.0|-|0|
|7537|退避|48|oGCD|0.0|120.0|-|25|
|7538|插言|18|oGCD|0.0|30.0|-|-1|
|7540|下踢|12|oGCD|0.0|25.0|-|-1|
|7548|親疏自行|32|oGCD|0.0|120.0|-|0|
|7559|沉穩詠唱|44|oGCD|0.0|120.0|-|0|
|7560|昏亂|8|oGCD|0.0|90.0|-|25|
|7561|即刻詠唱|18|oGCD|0.0|60.0|-|0|
|7562|醒夢|14|oGCD|0.0|60.0|-|0|
|7568|復原|10|GCD|0.0|2.5|400 MP|30|
|16457|日珥斬|40|GCD|0.0|2.5|-|0|
|16462|秘銀暴風|40|GCD|0.0|2.5|-|0|
|16505|絕望|72|GCD|2.0|2.5|all MP|25|
|16506|靈極魂|35|GCD|0.0|2.5|-|0|
|16531|安慰之心|52|GCD|0.0|2.5|-|30|
|16532|天輝|72|GCD|0.0|2.5|400 MP|25|
|16534|狂喜之心|76|GCD|0.0|2.5|-|0|
|16535|苦難之心|74|GCD|0.0|2.5|-|25|
|16560|沉靜|8|GCD|2.5|2.5|600 MP|30|
|25747|償贖劍|86|oGCD|0.0|30.0|-|-1|
|25793|中暴雪|12|GCD|3.0|2.5|800 MP|25|
|25794|高階中火焰|82|GCD|3.0|2.5|1500 MP|25|
|25795|高階中暴雪|82|GCD|3.0|2.5|800 MP|25|
|25796|詳述|86|oGCD|0.0|120.0|-|0|
|25797|悖論|90|GCD|0.0|2.5|-|25|
|25880|催眠|10|GCD|2.5|2.5|800 MP|30|
|36986|高階雷電|92|GCD|0.0|2.5|-|25|
|36987|高階中雷電|92|GCD|0.0|2.5|-|25|
|36989|耀星|100|GCD|2.0|2.5|-|25|
|37008|乙太變移|40|oGCD|0.0|60.0|-|0|

## Appendix B. Outline per job (all jobs except THM, BLM, MRD, WAR, GLA, PLD, CNJ, WHM)

Generated by script from `data/jobs/rotations/*.json` on 2026-12-06; regrouped to Lv1-15, 16-30, 31-50, 51-100. "Single target order" is the first action of each single-target rule in file order (assumed priority order, not run). "Upkeep / burst / resource" is the first three of each such list. "AoE threshold" is the recorded enemy count. "Inputs" are gauge and self/target status names referenced by the rules (TC status names; many have no status row id yet, see `docs/job-rotations.md` section 7). Marked outline: nothing here has been executed or live-tested.

**ACN 巴術士 (Arcanist)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (ACN.b4)|Gemshine(25883) > Summon Ruby(25802) > Ruin(163)|Aethercharge(25800) ; Fester(181)|-|乙太超流, 土屬性乙太, 火屬性乙太, 黃寶石的奧秘|
|16-30 (ACN.b6)|Gemshine(25883) > Summon Ruby(25802) > Ruin II(172)|Aethercharge(25800) ; Lucid Dreaming(7562)|3|土屬性乙太, 火屬性乙太, 綠寶石的奧秘, 風屬性乙太|
|31-50|n/a: no bracket (kit starts later or class ends)||||
|51-100|n/a: no bracket (kit starts later or class ends)||||

**ARC 弓術士 (Archer)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (ARC.b3)|Venomous Bite(100) > Straight Shot(98) > Heavy Shot(97)|Venomous Bite(100) ; Raging Strikes(101) ; Bloodletter(110)|-|中毒, 鷹眼|
|16-30 (ARC.b5)|Windbite(113) > Venomous Bite(100) > Straight Shot(98) > Heavy Shot(97)|Venomous Bite(100) ; Raging Strikes(101) ; Bloodletter(110)|2|中毒, 風蝕箭, 鷹眼|
|31-50|n/a: no bracket (kit starts later or class ends)||||
|51-100|n/a: no bracket (kit starts later or class ends)||||

**AST 占星術師 (Astrologian)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (AST.b1)|Combust(3599) > Malefic(3596)|Astral Draw(37017) ; Play I(37019) ; Lucid Dreaming(7562)|-|燒灼|
|31-50 (AST.b3)|Combust II(3608) > Malefic II(3598) > Malefic(3596)|Divination(16552) ; Play I(37019) ; Astral Draw(37017) ; Lucid Dreaming(7562)|2|熾灼|
|51-100 (AST.b9)|Combust III(16554) > Fall Malefic(25871)|Divination(16552) ; Play I(37019) ; Astral Draw(37017) ; Lucid Dreaming(7562)|3|焚灼, 神諭預備|

**BLU 青魔道士 (Blue Mage)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (BLU.b2)|終有一死(34582) > Sonic Boom(18308)|必滅之炎(34579) ; Off-guard(11411) ; Moon Flute(11415) ; Bristle(11393) ; Aetherial Mimicry(18322) ; Magic Hammer(18305)|-|必滅之炎|
|16-30 (BLU.b4)|終有一死(34582) > Sonic Boom(18308)|必滅之炎(34579) ; Off-guard(11411) ; Moon Flute(11415) ; Bristle(11393) ; Aetherial Mimicry(18322) ; Magic Hammer(18305)|-|必滅之炎|
|31-50 (BLU.b6)|終有一死(34582) > Sonic Boom(18308)|必滅之炎(34579) ; Off-guard(11411) ; Moon Flute(11415) ; Bristle(11393) ; Aetherial Mimicry(18322) ; Magic Hammer(18305)|-|必滅之炎|
|51-100 (BLU.b6)|終有一死(34582) > Sonic Boom(18308)|必滅之炎(34579) ; Off-guard(11411) ; Moon Flute(11415) ; Bristle(11393) ; Aetherial Mimicry(18322) ; Magic Hammer(18305)|-|必滅之炎|

**BRD 吟遊詩人 (Bard)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (BRD.b1)|Windbite(113) > Venomous Bite(100) > Straight Shot(98) > Heavy Shot(97)|Raging Strikes(101) ; Barrage(107) ; Mage's Ballad(114) ; Bloodletter(110)|2|中毒, 紛亂箭, 風蝕箭, 鷹眼|
|31-50 (BRD.b2)|Windbite(113) > Venomous Bite(100) > Straight Shot(98) > Heavy Shot(97)|Raging Strikes(101) ; Battle Voice(118) ; Barrage(107) ; Mage's Ballad(114) ; Army's Paeon(116) ; Bloodletter(110)|2|中毒, 紛亂箭, 風蝕箭, 鷹眼|
|51-100 (BRD.b13)|Stormbite(7407) > Caustic Bite(7406) > Iron Jaws(3560) > Apex Arrow(16496) > Radiant Encore(36977) > Resonant Arrow(36976) > Refulgent Arrow(7409) > Burst Shot(16495)|Iron Jaws(3560) ; The Wanderer's Minuet(3559) ; Radiant Finale(25785) ; Raging Strikes(101) ; Mage's Ballad(114) ; Army's Paeon(116)|3|光明神的返場餘音預備, 共鳴箭預備, 放浪神的小步舞曲, 烈毒咬箭, 爆破箭預備, 狂風蝕箭, 紛亂箭, 詩心, 賢者的敘事謠, 軍神的讚美歌, 靈魂吟唱, 鷹眼|

**DNC 舞者 (Dancer)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (DNC.s1)|Reverse Cascade(15991) > Fountain(15990) > Cascade(15989)|Standard Step(15997)|2|對稱投擲|
|16-30 (DNC.s2)|Reverse Cascade(15991) > Fountainfall(15992) > Fountain(15990) > Cascade(15989) > Fan Dance(16007)|Standard Step(15997)|2|Feathers, 對稱投擲, 非對稱投擲|
|31-50 (DNC.s2)|Reverse Cascade(15991) > Fountainfall(15992) > Fountain(15990) > Cascade(15989) > Fan Dance(16007)|Standard Step(15997)|2|Feathers, 對稱投擲, 非對稱投擲|
|51-100 (DNC.b6)|Saber Dance(16005) > Starfall Dance(25792) > Technical Step(15998) > Last Dance(36983) > Standard Step(15997) > Fan Dance IV(25791) > Reverse Cascade(15991) > Fountain(15990)|Standard Step(15997) ; Technical Step(15998) ; Devilment(16011) ; Flourish(16013) ; Saber Dance(16005) ; Fan Dance(16007)|2|Esprit, Feathers, 對稱投擲, 扇舞・急預備, 扇舞・終預備, 技巧舞步結束, 拂曉舞預備, 提拉納預備, 流星舞預備, 結束動作預備, 落幕舞預備|

**DRG 龍騎士 (Dragoon)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (DRG.b1)|Full Thrust(84) > Disembowel(87) > Vorpal Thrust(78) > True Thrust(75)|Lance Charge(85) ; Jump(92) ; Life Surge(83)|-|龍槍|
|31-50 (DRG.b3)|Chaos Thrust(88) > Full Thrust(84) > Disembowel(87) > Vorpal Thrust(78) > True Thrust(75)|Chaos Thrust(88) ; Lance Charge(85) ; Battle Litany(3557) ; Dragonfire Dive(96)|3|櫻花怒放|
|51-100 (DRG.b13)|True Thrust(75) > Drakesbane(36952) > Wheeling Thrust(3556) > Fang and Claw(3554) > Chaotic Spring(25772) > Heavens' Thrust(25771) > Spiral Blow(36955) > Lance Barrage(36954)|Chaotic Spring(25772) ; Starcross(36956) ; Stardiver(16480) ; Nastrond(7400)|3|天龍眼, 死者之岸預備, 渡星衝預備, 紅蓮龍血, 龍眼|

**DRK 暗黑騎士 (Dark Knight)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (DRK.b1)|Souleater(3632) > Syphon Strike(3623) > Hard Slash(3617)|-|-|-|
|16-30 (DRK.b2)|Souleater(3632) > Syphon Strike(3623) > Hard Slash(3617)|Flood of Darkness(16466)|-|暗黑|
|31-50 (DRK.b5)|Souleater(3632) > Syphon Strike(3623) > Hard Slash(3617)|Salted Earth(3639) ; Blood Weapon(3625) ; Edge of Darkness(16467) ; Flood of Darkness(16466)|-|-|
|51-100 (DRK.b13)|Souleater(3632) > Syphon Strike(3623) > Hard Slash(3617) > Scarlet Delirium(36928) > Bloodspiller(7392) > Comeuppance(36929) > Torcleaver(36930)|Disesteem(36932) ; Living Shadow(16472) ; Shadowbringer(25757) ; Edge of Shadow(16470) ; Flood of Shadow(16469)|3|掠影的蔑視預備, 暗血, 腐穢大地, 血亂|

**GNB 絕槍戰士 (Gunbreaker)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (GNB.b2)|Brutal Shell(16139) > Keen Edge(16137)|No Mercy(16138) ; Danger Zone(16144)|-|-|
|16-30 (GNB.b4)|Solid Barrel(16145) > Brutal Shell(16139) > Keen Edge(16137)|Burst Strike(16162) ; No Mercy(16138) ; Danger Zone(16144)|-|晶壤, 無情|
|31-50 (GNB.b6)|Solid Barrel(16145) > Brutal Shell(16139) > Keen Edge(16137)|No Mercy(16138) ; Danger Zone(16144) ; Burst Strike(16162)|-|晶壤, 無情|
|51-100 (GNB.b18)|Solid Barrel(16145) > Brutal Shell(16139) > Keen Edge(16137) > Savage Claw(16147) > Wicked Talon(16150)|Reign of Beasts(36937) ; Noble Blood(36938) ; Lion Heart(36939)|-|命運之印預備, 心有靈獅, 撕喉預備, 晶壤, 無情, 穿目預備, 裂膛預備, 超高速預備, 音速破預備|

**LNC 槍術士 (Lancer)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (LNC.b2)|Vorpal Thrust(78) > True Thrust(75)|Life Surge(83)|-|-|
|16-30 (LNC.b4)|Full Thrust(84) > Disembowel(87) > Vorpal Thrust(78) > True Thrust(75)|Second Wind(7541) ; Life Surge(83)|-|龍槍|
|31-50|n/a: no bracket (kit starts later or class ends)||||
|51-100|n/a: no bracket (kit starts later or class ends)||||

**MCH 機工士 (Machinist)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (MCH.b1)|Hot Shot(2872) > Clean Shot(2873) > Slug Shot(2868) > Split Shot(2866)|Reassemble(2876) ; Hypercharge(17209)|2|Heat|
|31-50 (MCH.b4)|Heat Blast(7410) > Hot Shot(2872) > Clean Shot(2873) > Slug Shot(2868) > Heated Split Shot(7411) > Split Shot(2866)|Wildfire(2878) ; Reassemble(2876) ; Hypercharge(17209) ; Rook Autoturret(2864) ; Gauss Round(2874)|3|Battery, Heat, 過熱|
|51-100 (MCH.b10)|Blazing Shot(36978) > Air Anchor(16500) > Drill(16498) > Chain Saw(25788) > Full Metal Field(36982) > Heated Clean Shot(7413) > Heated Slug Shot(7412) > Heated Split Shot(7411)|Wildfire(2878) ; Automaton Queen(16501) ; Barrel Stabilizer(7414) ; Hypercharge(17209) ; Double Check(36979)|3|Battery, Heat, 全金屬爆發預備, 掘地飛輪預備, 過熱|

**MNK 武僧 (Monk)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (MNK.b1)|Bootshine(53) > True Strike(54) > Twin Snakes(61) > Snap Punch(56) > Demolish(66)|Steel Peak(25761) ; Steeled Meditation(36940)|3|猛虎功力, 猛虎身形, 盜龍功力, 盜龍身形, 鬥氣, 魔猿身形|
|31-50 (MNK.b5)|Bootshine(53) > Dragon Kick(74) > True Strike(54) > Twin Snakes(61) > Snap Punch(56) > Demolish(66)|Steel Peak(25761) ; 空鳴鬥氣(36941) ; Howling Fist(25763)|3|猛虎功力, 猛虎身形, 盜龍功力, 盜龍身形, 鬥氣, 魔猿功力, 魔猿身形|
|51-100 (MNK.b14)|Dragon Kick(74) > Leaping Opo(36945) > Rising Raptor(36946) > Twin Snakes(61) > Pouncing Coeurl(36947) > Demolish(66)|Riddle of Fire(7395) ; Brotherhood(7396) ; Riddle of Wind(25766) ; The Forbidden Chakra(3547) ; 萬象鬥氣(36943) ; Enlightenment(16474)|3|乾坤鬥氣彈預備, 無相身形, 猛虎功力, 猛虎身形, 盜龍功力, 盜龍身形, 紅蓮極意, 絕空拳預備, 脈輪, 震腳, 鬥氣, 魔猿功力, 魔猿身形|

**NIN 忍者 (Ninja)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (NIN.b1)|Aeolian Edge(2255) > Gust Slash(2242) > Spinning Edge(2240) > None(None)|Mug(2248) ; Trick Attack(2258) ; None(None)|-|-|
|31-50 (NIN.b5)|Aeolian Edge(2255) > Gust Slash(2242) > Spinning Edge(2240)|Suiton(2271) ; Kassatsu(2264) ; None(None) ; Trick Attack(2258)|3|忍隱, 活殺自在|
|51-100 (NIN.b16)|Aeolian Edge(2255) > Armor Crush(3563) > Gust Slash(2242) > Spinning Edge(2240)|Tenri Jindo(36961) ; Ten Chi Jin(7403) ; Dream Within a Dream(3566) ; Meisui(16489) ; Hellfrog Medium(7401) ; Katon(2266)|3|天理人道預備, 忍氣, 忍隱, 月影雷獸預備, 殘影鐮鼬預備, 活殺自在, 秘技預備, 風纏|

**PCT 繪靈法師 (Pictomancer)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (PCT.b2)|Water in Blue(34652) > Aero in Green(34651) > Fire in Red(34650)|-|4|乙太色調, 乙太色調II, 減色混合|
|16-30 (PCT.b3)|Water in Blue(34652) > Aero in Green(34651) > Fire in Red(34650)|Pom Motif(34664) ; Pom Muse(34670) ; Mog of the Ages(34676)|4|乙太色調, 乙太色調II, 減色混合|
|31-50 (PCT.b4)|Hammer Stamp(34678) > Water in Blue(34652) > Aero in Green(34651) > Fire in Red(34650)|Pom Motif(34664) ; Pom Muse(34670) ; Mog of the Ages(34676)|4|乙太色調, 乙太色調II, 減色混合, 重錘連擊|
|51-100 (PCT.b11)|Star Prism(34681) > Rainbow Drip(34688) > Comet in Black(34663) > Holy in White(34662) > Hammer Stamp(34678) > Thunder in Magenta(34655) > Stone in Yellow(34654) > Blizzard in Cyan(34653)|Striking Muse(34674) ; Fire in Red(34650) ; Pom Motif(34664) ; Pom Muse(34670) ; Mog of the Ages(34676)|3|乙太色調, 乙太色調II, 天星棱光預備, 彩虹點滴效果提高, 減色混合, 白色顏料, 繪靈幻景, 色調反轉, 調色值, 重錘連擊, 黑色顏料|

**PGL 格鬥士 (Pugilist)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (PGL.b4)|Bootshine(53) > True Strike(54) > Snap Punch(56)|Steel Peak(25761) ; Steeled Meditation(36940)|-|猛虎身形, 盜龍身形, 鬥氣, 魔猿身形|
|16-30 (PGL.b7)|Bootshine(53) > True Strike(54) > Twin Snakes(61) > Snap Punch(56) > Demolish(66)|Steel Peak(25761) ; Steeled Meditation(36940)|3|猛虎功力, 猛虎身形, 盜龍功力, 盜龍身形, 鬥氣, 魔猿身形|
|31-50|n/a: no bracket (kit starts later or class ends)||||
|51-100|n/a: no bracket (kit starts later or class ends)||||

**RDM 赤魔道士 (Red Mage)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (RDM.b1)|Verthunder(7505) > Veraero(7507) > Enchanted Riposte(7527) > Jolt(7503) > Riposte(7504)|Corps-a-corps(7506)|3|BlackMana, WhiteMana, 連續魔法|
|16-30 (RDM.b2)|Verthunder(7505) > Veraero(7507) > Enchanted Riposte(7527) > Verfire(7510) > Verstone(7511) > Jolt(7503)|Corps-a-corps(7506)|3|BlackMana, WhiteMana, 赤巨岩預備, 赤火焰預備, 連續魔法|
|31-50 (RDM.b4)|Enchanted Redoublement(7529) > Enchanted Zwerchhau(7528) > Enchanted Riposte(7527) > Acceleration(7518) > Verfire(7510) > Verstone(7511) > Verthunder(7505) > Veraero(7507)|Embolden(7520) ; Fleche(7517) ; Contre Sixte(7519)|3|BlackMana, WhiteMana, 促進, 赤巨岩預備, 赤火焰預備, 連續魔法|
|51-100 (RDM.b8)|Resolution(25858) > Scorch(16530) > Verholy(7526) > Verflare(7525) > Enchanted Redoublement(7529) > Enchanted Zwerchhau(7528) > Enchanted Riposte(7527) > Grand Impact(37006)|Embolden(7520) ; Vice of Thorns(37005) ; Manafication(7521) ; Acceleration(7518)|3|BlackMana, ManaStacks, WhiteMana, 促進, 光芒四射預備, 荊棘環繞預備, 赤巨岩預備, 赤火焰預備, 連續魔法, 顯貴衝擊預備, 魔法劍術|

**ROG 雙劍士 (Rogue)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (ROG.b4)|Gust Slash(2242) > Spinning Edge(2240)|Mug(2248)|-|-|
|16-30 (ROG.b6)|Aeolian Edge(2255) > Gust Slash(2242) > Spinning Edge(2240)|Mug(2248)|-|-|
|31-50|n/a: no bracket (kit starts later or class ends)||||
|51-100|n/a: no bracket (kit starts later or class ends)||||

**RPR 奪魂者 (Reaper)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (RPR.b2)|Shadow of Death(24378) > Waxing Slice(24374) > Slice(24373)|-|3|死亡烙印|
|16-30 (RPR.b3)|Shadow of Death(24378) > Infernal Slice(24375) > Waxing Slice(24374) > Slice(24373)|-|3|死亡烙印|
|31-50 (RPR.b4)|Shadow of Death(24378) > Soul Slice(24380) > Blood Stalk(24389) > Infernal Slice(24375) > Waxing Slice(24374) > Slice(24373)|Blood Stalk(24389) ; Grim Swathe(24392)|3|Soul, 死亡烙印|
|51-100 (RPR.b8)|Arcane Circle(24405) > Perfectio(36973) > Lemure's Slice(24400) > Communio(24398) > Sacrificium(36969) > Cross Reaping(24396) > Void Reaping(24395) > Plentiful Harvest(24385)|-|3|LemureShroud, Shroud, Soul, VoidOrbs, 夜遊魂, 夜遊魂衣預備, 妖異之鐮, 完人預備, 播魂種, 死亡烙印, 死亡祭品, 死亡祭祀, 神秘環, 祭牲預備, 絞決效果提高, 縊殺效果提高, 處刑人|

**SAM 武士 (Samurai)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (SAM.b1)|Jinpu(7478) > Hakaze(7477)|-|-|-|
|16-30 (SAM.b3)|Iaijutsu(7867) > Gekko(7481) > Kasha(7482) > Shifu(7479) > Jinpu(7478) > Hakaze(7477)|-|3|彼岸花|
|31-50 (SAM.b4)|Iaijutsu(7867) > Meikyo Shisui(7499) > Gekko(7481) > Kasha(7482) > Yukikaze(7480) > Shifu(7479) > Jinpu(7478) > Hakaze(7477)|Meikyo Shisui(7499) ; Hissatsu: Shinten(7490)|3|Kenki, 彼岸花, 明鏡止水|
|51-100 (SAM.b9)|Tendo Setsugekka(36966) > Tendo Goken(36965) > Ogi Namikiri(25781) > Kaeshi: Namikiri(25782) > Zanshin(36964) > Shoha(16487) > Iaijutsu(7867) > Meikyo Shisui(7499)|Meikyo Shisui(7499) ; Tendo Setsugekka(36966)|3|Kenki, Kenpu, 天道, 奧義斬浪預備, 彼岸花, 明鏡止水, 殘心預備, 燕回返預備|

**SCH 學者 (Scholar)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (SCH.s1)|Ruin(17869)|Summon Eos(17215) ; Bio(17864)|-|朝日小仙女, 毒化|
|16-30 (SCH.c1)|Ruin(17869)|Bio II(17865)|-|中度毒化|
|31-50 (SCH.c3)|Ruin(17869)|Bio II(17865) ; Aetherflow(166) ; Energy Drain(167)|2|中度毒化, 乙太超流|
|51-100 (SCH.c11)|Broil IV(25865)|Biolysis(16540) ; Chain Stratagem(7436) ; Dissipation(3587) ; Energy Drain(167)|2|乙太超流, 蠱毒法|

**SGE 賢者 (Sage)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (SGE.b2)|Phlegma(24289) > Dosis(24283)|-|2|-|
|16-30 (SGE.b3)|Eukrasian Dosis(24293) > Eukrasia(24290) > Phlegma(24289) > Dosis(24283)|-|2|均衡, 均衡注藥|
|31-50 (SGE.b4)|Eukrasian Dosis(24293) > Eukrasia(24290) > Phlegma(24289) > Dosis(24283)|Druochole(24296)|2|Addersgall, 均衡, 均衡注藥|
|51-100 (SGE.b7)|Psyche(37033) > Pneuma(24318) > Eukrasian Dosis III(24314) > Eukrasia(24290) > Phlegma III(24313) > Toxikon II(24316) > Dosis III(24312)|Rhizomata(24309) ; Druochole(24296)|2|Addersgall, Addersting, 均衡, 均衡失衡, 均衡注藥III|

**SMN 召喚士 (Summoner)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15|n/a: no bracket (kit starts later or class ends)||||
|16-30 (SMN.b1)|Gemshine(25883) > Summon Ifrit(25805) > Summon Emerald(25804) > Ruin II(172)|Aethercharge(25800) ; Energy Drain(16508) ; Fester(181) ; Lucid Dreaming(7562)|3|乙太超流, 土屬性乙太, 火屬性乙太, 綠寶石的奧秘, 黃寶石的奧秘|
|31-50 (SMN.b3)|Ruin III(3579) > Gemshine(25883) > Summon Titan(25806)|Energy Drain(16508) ; Aethercharge(25800) ; Fester(181)|3|乙太超流, 綠寶石的奧秘, 風屬性乙太|
|51-100 (SMN.b12)|Ruin III(3579) > Summon Titan II(25839) > Ruin IV(7426)|Summon Bahamut(7427) ; Necrotize(36990) ; Searing Light(25801)|3|乙太超流, 日光普照預備, 灼熱之閃預備, 綠寶石的奧秘, 超毀滅預備, 龍神附體|

**VPR 毒蛇劍士 (Viper)**

| Lv | Single target order (first rule action, in file order) | Upkeep / burst / resource | AoE threshold | Inputs |
|---|---|---|---|---|
|1-15 (VPR.b1)|Reaving Fangs(34607) > Steel Fangs(34606) > Swiftskin's Sting(34609) > Hunter's Sting(34608)|Hunter's Sting(34608)|3|猛襲, 疾速, 蛇銳牙【穿裂】|
|16-30 (VPR.b2)|Reaving Fangs(34607) > Steel Fangs(34606) > Swiftskin's Sting(34609) > Hunter's Sting(34608) > Flanksting Strike(34610) > Flanksbane Fang(34611) > Hindsting Strike(34612) > Hindsbane Fang(34613)|-|3|大銳牙【亂擊】, 猛襲, 疾速, 蛇銳牙【穿裂】, 銳牙【側擊】, 銳牙【側裂】, 銳牙【背擊】, 銳牙【背裂】|
|31-50 (VPR.b2)|Reaving Fangs(34607) > Steel Fangs(34606) > Swiftskin's Sting(34609) > Hunter's Sting(34608) > Flanksting Strike(34610) > Flanksbane Fang(34611) > Hindsting Strike(34612) > Hindsbane Fang(34613)|-|3|大銳牙【亂擊】, 猛襲, 疾速, 蛇銳牙【穿裂】, 銳牙【側擊】, 銳牙【側裂】, 銳牙【背擊】, 銳牙【背裂】|
|51-100 (VPR.b10)|Reaving Fangs(34607) > Steel Fangs(34606) > Swiftskin's Sting(34609) > Hunter's Sting(34608) > Flanksting Strike(34610) > Flanksbane Fang(34611) > Hindsting Strike(34612) > Hindsbane Fang(34613)|Serpent's Ire(34647) ; Vicewinder(34620) ; Uncoiled Fury(34633) ; Uncoiled Twinfang(34644)|3|大銳牙【亂擊】, 猛襲, 疾速, 祖靈力, 祖靈降臨, 祖靈降臨預備, 蛇銳牙【穿裂】, 銳牙【側擊】, 銳牙【側裂】, 銳牙【背擊】, 銳牙【背裂】, 靈力值, 飛蛇之魂|
