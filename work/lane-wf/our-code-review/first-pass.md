# our-code-review: first pass (unverified)

# Code review of four live defects (static, read-only)

Labels: **MS** = measured in a log line or file:line; **INF** = inferred; **UNK** = not determined.
Nothing was built, launched or edited outside `work/lane-wf/our-code-review/`.

**Version drift.** Items 1 and 4 are measured only on E19 logs (`e19c-xs152-1796694513`, `e19-gla-1796682729`), before monster HP v5 and the stat pipeline. Items 2 and 3 are confirmed in the newest E21 log (`e21-xthm-1796728137`). The code cited is the current `src`.

---

## 1. S152 party: 66 s longest fight, 8–14 s stalls, 3 companion recoveries

### Where the time goes (MS, `budget.py` on `e19c-xs152-1796694513-rules.log`)

| Measure | e19c-xs152 | e19c-xpre (`OF_PREPULL=1`) |
|---|---|---|
| Span from first confirm | 454 s | 276 s |
| Player GCD-busy (sum of max(cast, 2.5)) | 150.5 s (33 %) | 148 s (54 %) |
| Roam walks | 38 walks, 220.8 s | 15 walks, 70.9 s |
| Walks that ended "stuck" | 18 walks, 138.1 s (includes walking before the stall) | 5 walks, 14.5 s |
| `move-stuck` events | 70 (at least 105 s at 1.5 s each) | 2 |
| "graph pending" route lines | 33 (about 16.5 s) | 51 (about 25.5 s) |
| `ENGAGE no-target-nearby` | 87 | 48 |
| Approach walks | 21, 19.2 s | 10, 6.2 s |

The dominant loss is the player's own navigation, not companion action scheduling. The companions kill a monster every 4.7 s (median gap between DEATH lines), so each pack is cleared fast and every walk longer than 5 s splits the "continuous fight".

### R1: native walks that end stuck (largest loss)

- **MS.** 70 `move-stuck` events sit in three clusters: (205–208, −10…−14) 45 events; (129.8, 6.2) 12; (171, 18…33) 9.
- **MS.** The 43.3 s gap at +165.8…+209.1: the client reports `POS move x=202.973 y=-4.106 z=-8.870 moved=0.00` while the host sends the same segment four times per target (`MOVETO player -> (205.75, -2.66, -9.75)` #31–34). It then picks the next target, whose route starts with the same blocked hop. Five targets in a row cost 6 s each (+166.18 … +205.08). Only a target to the west (+205.58) freed it.
- **MS, code.** `NativeWalkStep` (`src/Reimagined.OriginalFront/Program.cs:1139-1158`): after a stuck, if no side-step is found it re-plans and re-sends an identical segment. It gives up only after `MaxRepaths` = 3 (`:1143`). Nothing remembers a blocked segment across repaths or across roam targets.
- **MS.** The segment targets are 1.2–1.4 m above the player's reported feet (y −2.66/−2.80/−2.90 against −4.106) at 2.8–4.6 m distance. The player got there through `approach detour` MoveTo #30 to (203.23, −2.69, −10.00), a detour point grounded by `Stand(cand + (0,3,0))` (`:1152-1153`), which searches from 3 m above downward.
- **Ranked hypotheses for the (205, −11) cluster:**
  - H-A (INF): the route start snaps to a node on the ledge top (`NearestNode(graph, from, 1.5f)`, `src/Reimagined.Combat/PcbCombatGeometry.cs:206, 244-258`) while the player stands below it.
  - H-B (INF): the rules mover (StepHeight 0.5, MaxSlope 50°, `src/Reimagined.Geometry/CharacterMover.cs:19-21`) accepts a climb the client's MoveTo cannot do.
  - I could not separate the two without probing the collision (UNK).
- **MS.** Routes through an under-map plane at y = −40.00: 19 of 147 MOVETO in xs152 (6 of 48 in xpre) carry y = −40.00, e.g. `(171.25, -40.00, 7.75)` ×7.
  - At +117.67: `move-route 4 points to (171.4,18.4) partial, ends (171.2,18.2) 0.3 m short`, while the goal is at y +6.32. The client stays on y ≈ −1 and is blocked at z ≈ 8.8 for 16 s (4 × `9.8 m left`).
  - Cause 1 (MS, code): `PcbDerivedWalkGraph.Flood` builds edges with `mover.Move` under `LedgePolicy.Drop`, `MaxDrop = 40` (`PcbDerivedWalkGraph.cs:200-262`, `CharacterMover.cs:26-27`), so a 38 m fall is a graph edge.
  - Cause 2 (MS, code): `TryFindPathToward` picks the partial goal by planar distance only (`Pd`, `PcbCombatGeometry.cs:213-220`), so a node 46 m below the goal counts as "0.3 m short".
  - What the −40 plane is, is UNK (INF: a flat catch plane under terrain seams).

### R2: the approach is limited to one per 10 s for ranged jobs

- **MS, code.** `Program.cs:982-983`: `approachBlockedUntil = tick + (melee ? 1.5 : 10) s`.
- **MS, log.** Approach starts are exactly 10.00 s apart 8 times: +43.71/53.70/63.70, +145.91/155.92, +267.92/277.92/287.91, +317.07/327.07, +407.85/417.85.
- **MS.** In the 10.21 s stall that `accept_run` reports (+149.2):
  - +149.23 Fire starts; +150.87 the target is killed by the BRD (`cast-fizzling no-other-target`).
  - +150.87 `ENGAGE accepted` on a monster 28.6 m away.
  - No intent until the approach is allowed at +155.92 (exactly 10 s after the one at +145.91).
  - +160.14 stuck with 1.8 m left; +161.27 the companions kill it; the next cast is at +161.94.
- **MS, code (contributing).** Out-of-reach engages come from two places:
  - `EngageChoice` (`Program.cs:1651-1661`) picks within 24 m with line of sight, but the approach reach is 20 m (`:921`).
  - When it returns `{}`, `territory-engage` falls back to the nearest idle or engaged monster within `TargetRadius` = 30 m with no sight check (`src/Reimagined.Server/FieldWorld.cs:907-910, 267`).
  - 12 of 21 approaches started at more than 24 m (25.2–29.0 m).

### R3: waits for the regional walk graph

- **MS.** Ticks 8033→8603 (9.5 s): 20 × `move-route none (graph pending) (straight) to (156.5,3.2)` before `roam-start`.
- **MS, code.** `RoamStep` waits up to `RoutePendingSeconds` = 10, retrying every 0.5 s (`Program.cs:896-901, 1070`). Graphs are per 32 m tile, flooded on demand on one background worker (`PcbCombatGeometry.cs:276-279, 335-358`). `Prewarm` exists (`:361`) but the host route never calls it.
- **INF.** `Building` is global ("any flood"), so some pending answers may be an off-graph start rather than a real build.

### R4: the party kills the player's cast target

- **MS.** 5 `cast-fizzled target-removed`, 2 `confirm-fizzled target-gone`, 2 `cast-cancelled relocated`. Each costs a 1.7 s cast plus a retarget. With a 4.7 s median kill, overkill-guard-v3 is not enough.
- **MS.** The `relocated` cancel at +147.50 came 0.5 s after `roam-end casting`: an approach walk was stopped for the intent and the client's last position report moved the caster.

### R5: engage is retried only every 2 s out of combat

- **MS, code.** `Program.cs:1617`.
- **MS, log.** `roam-end arrived` at tick 6380; ENGAGE tries at 6400 (`no-target-nearby`) and 6520 (accepted). `StopRoam("arrived")` does not reset `nextEngageTick`.

### Companions

- **Scheduling path (MS, code).** `SteerCompanions` (`FieldWorld.cs:1149-1216`): with formation on, the autopilot is off; each tick the target is `KeptTarget ?? SpreadTarget ?? FightTarget`, and the companion walks to its formation point by a straight `SetMoveInput` (`:1180-1187`) with no path-finding.
- **Recoveries (MS).** Three `companion-recover` lines:
  - WHM from (178.2, −40.0, 10.2), tick 10491 (about +138.9 s).
  - WAR from (183.8, −40.0, 0.8) and BRD from (182.7, −40.0, −0.7), both tick 26731 (about +409.6 s).
  - All at y = −40.0: the same under-map plane.
- **Recovery root cause (MS, code).** `CombatWorld.Move` → `TryStep` (`src/Reimagined.Combat/CombatWorld.cs:392-402`, `Movement.cs:47-54`) ignores `move.Dropped`, and the mover allows a 40 m drop. A straight walk over a terrain seam falls to −40. `companion-strand-recover-v1` (`FieldWorld.cs:1169-1179`) repairs the symptom 1.5 s later.
- **Action rates (MS, `ally_gaps.py`, 199 s of combat).**
  - BRD: 178 actions (0.89/s).
  - WAR: 93 (0.47/s), of which 41 are Tomahawk (action 46) and 19 autos. The rules chose `ranged.uptime` 39 times against 14 combo steps, so the tank is mostly not in melee reach (INF: targets die or move before a straight walk reaches 1.0 m).
  - WHM: 74 `CAST ally` but only 49 `EFFECT`. 26 casts had their target die within 1.6 s of the cast start. It uses only `fallback.attack → cnj.stone` (action 119) at Lv44.
- **Silent companions (MS).** +151.27…+162.70 the WAR did nothing after Provoke; +150.4…+164.9 the WHM landed nothing (its +152.33 cast on m152.4618303 never resolved). Only the BRD hit that monster. This is the same (203–206, −10) ledge where the player was stuck (INF: no reach or sight from where they stood; UNK exactly).
- **Not a cause (MS).** `CombatRules.MovementInterruptsHardcasts` defaults to false and nothing sets it, so the formation walk does not cancel companion casts.

---

## 2. Per-hit damage climbs at the same level

**Root cause (MS): the in-run draft is running; the picks are logged only in the front log.**

- `PlayerDownAndProgress` (`Program.cs:2458-2475`) takes every field-run offer automatically and reports it with `Say()` (`:486`). That goes to the front (`E3 RULES draft offer …`), not to the rules log, which is why the E20 note found no pick lines there.
- Run level thresholds are small: `RunExperienceToNext = 20 + 10·(L−1)` (`src/Reimagined.Runs/RunService.cs:743`) against 32 run XP per kill (`FieldWorld.cs:51`), so roughly one offer per kill early on.
- CNJ, `e20-xcnj-1796719353-stdout.log`:
  - 1796690613.630 took `cnj.earth_attunement` (`potencyMultiplier` 1.2, `data/jobs/conjurer-starter.json:30`) → 140 × 1.2 = 168 from cast 11.
  - 1796690658.629 took `cnj.stone` rank 2 (`potencyPerRank` 30, `:16`) → 170 × 1.2 = 204 from cast 29.
  - 1796690694.092 took `cnj.stone` rank 3 → 200 × 1.2 = 240 from cast 43.
  - The step times match the damage lines in the rules log.
- THM, `e20-xthm`: `thm.blizzard` twice, then `thm.frost_prism` (`potencyMultiplier` 1.2, ice; `data/jobs/blackmage-v31.json`) → 180 → 216 → 259. The +18 per rank is INF from the arithmetic; I did not print the blizzard row.
- Still present in E21 (MS, `e21-xthm-1796728137`): blizzard 21 → 23 → 25 → 30, with picks at 1796699379.010, …384.354, …389.758.
- Code sites: `src/Reimagined.Combat/Casting.cs:279` (rank) and the passive loop after `:296`.
- Level is not the source (MS): the actor's `PermanentLevel` is frozen at `run.PermanentLevelAtEntry` (`CombatWorld.cs:46`), which is what `MonsterLevelScale` reads (`:450`).
- Side effect (MS, code): a field run is restarted only in `EnterTerritory` (`Program.cs:441-447`). All picks vanish on the next zone-in or session, so damage drops back.

This is the V3.1 product working as designed. The defects are the missing log line and that the pacing checks and docs treat it as unexplained.

---

## 3. Max HP 100 in town, 1000 in the field (Lv6 THM), 2970 at Lv44

### Why the owner saw three numbers (E20 state)

- **Town 100 (MS).** A town has no rules actor; the front fell back to its placeholder: `chara_lobby.zone_chara(v, hp=100)` (`chara_lobby.py:376`) and `select_character(..., hp0=100)` (`bridge_front.py:441, 450`).
- **Field 1000 and 2970 (MS).** The v1 table was `max(1000, round(10 × (12 + 6.625 × (L−1)) × mod / 100))`: Lv6 gives 451, floored to 1000; Lv44 gives 2969 → 2970 (`docs/original-client-play.md:577`).

### Every producer of max HP today

| # | Where | Value |
|---|---|---|
| 1 | `CombatWorld.AddActor`, `CombatWorld.cs:48` | 1000 + gear bonus |
| 2 | `FieldWorlds.AddActor`, `FieldWorld.cs:750-751` | `LevelHealth(job, PermanentLevelAtEntry)`; player and companions; naked table |
| 3 | `ApplyPlayerStats`, `Program.cs:2231-2254` | `PlayerStatPipeline.Compute` (`PlayerStatPipeline.cs:145`); adds tribe, gear, food |
| 4 | `ApplyFoodHp` fallback, `Program.cs:2258-2293` | table + food VIT |
| 5 | `EmitEntered`, `Program.cs:1904-1908` | `hpMax` for town and field entry |
| 6 | `AuthorityHost.cs:773` (duty party) | 1000 + gear; no `SetRealMaxHealth` |
| 7 | `FieldWorld.QuestBattle.cs:184` | through #2 |
| 8 | `ActorStatusEffects.cs:70-82` | status `maxHealthMultiplier` |
| 9 | `zone_c.py:171` (PlayerSpawn) | packs `c['hp']` as both current and max |
| 10 | `zone_c.py:288` (PlayerStats) | `c['hp']` |
| 11 | `bridge_front.py:2573, 3155` | `player_hp_max or c['hp']` |
| 12 | `bridge_front.py:3266` (`r_level`) | passes `chara['hp']` to `levelup_packets` |
| 13 | `level_packets.py:113-117` | `STAT_OVERRIDE` never overrides HP and only applies when its level equals the packet's level |

### State after E21 (MS)

`level-health.json` is now `original-front-player-hp-v3` (THM Lv6 = 106, Lv44 = 987). Town and field entry agree: `RULES entered … "level": 1, "hp": 70, "hpMax": 70`.

### Residual splits

- **Level-up inside a field run (MS).** `CurrentStats` uses `fieldRun.PermanentLevelAtEntry` in the field (`Program.cs:2217-2218`) but the career level in town.
  - In `e21-xthm-1796728137` the natural level-ups Lv1→2 (1796699384.355) and Lv2→3 (…400.324) produced no `player-stats` line and no `STATS PlayerStats sent (rules stats)`.
  - Only the test-aid jumps to 15 and 35 did (rules log lines 236 and 345), because those leave and re-enter.
  - So after levelling in the field, max HP stays at the entry level (70) while a town visit shows the new level (88 at Lv3).
- **Character window on level-up (INF from code).** The level-up PlayerStats carries `chara['hp']`, the value from login, and the override is skipped because the level no longer matches.
- **PlayerSpawn (MS, code).** It writes current HP as max HP; an entry at partial HP shows a wrong maximum until the next status list.
- **Duties (MS, code).** The duty party keeps 1000 + gear.
- **Companions (MS, code).** They use the naked table, with no tribe or gear.

---

## 4. GLA target switch stall, 8.88 s (e19-gla, roam off)

### Timeline between GCD confirm seq 27 (+57.19) and seq 29 (+68.56) (MS)

- +57.71–58.14 approach 3.9 m; +58.36 an auto-attack (90) kills the next monster (HP 51).
- +59.21–61.24 walk to a monster 19.8 m away.
- +61.26 intent 19 `gla.fast_blade`, `QUEUE send`. The client sends no request while the player stands still (`moved=0.00`) for 1.5 s. +62.76 the auto-attack kills the target; the intent expires `target-gone`.
- +62.74–62.80 three `ENGAGE accepted` each followed in the same tick by `disengage-unreachable` (m140.3926338 / 3926308 / 3926358, hp 51/51, 23.3–25.0 m).
- +62.95–65.63 walk 25.3 m; intent 20; again no client request for 1.5 s; +67.13 auto kills; expired.
- +67.33–68.24 walk 9.1 m; intent 21; client request at +68.56.

### Causes

- **(a) Stale `untouched` entries (MS).**
  - All 7 `disengage-unreachable` lines of the run sit in the same tick as an `ENGAGE accepted` (`gla_drops.py`).
  - Six are monsters that died 15–21 s earlier and respawned 0.4–6.5 s before the drop. One respawned 1.3 s before, which is under any 5 s or 12 s limit.
  - `untouched` (`Program.cs:920, 939`) is keyed by monster id and removed only on a drop (`:945`). A one-shot monster leaves an entry with full HP and melee distance. After respawn and re-engage, HP is equal and the distance is larger, so the old `Since` stands and it is dropped at once and skipped for 180 s (`:946`).
  - Effect: nearer monsters are thrown away and later walks get longer.
- **(b) The client did not request two queued weaponskills (MS that it happened; cause UNK).** The front does not log monster moves, so I could not compare the client-side monster position. H1 (INF): the rules issue the intent as soon as its own distance is within range − 0.3 = 2.7 m (`src/Reimagined.Combat/ClientTimed.cs:44-54`) while the monster is still running in, and `Approach` stops the walk for any pending intent (`Program.cs:962-963`), leaving the player where the client still sees the target out of range.
- **(c) `SeenInReach` uses the 20 m ranged reach for melee (MS, code).** `Program.cs:931, 937`: when nothing is within 20 m with sight the drop limit is 5 s.
- **(d) Metric artefact (MS).** Monsters had observed HP 51–59 and an auto-attack does 90. The player was killing with autos while `accept_run` counts only GCD requests. In `e19c-xgla` the longest gap was 7.53 s, at a setlevel test aid.

Helper scripts and dumps are in `D:\Download\remake\work\lane-wf\our-code-review\`: `stalls.py`, `window.py`, `budget.py`, `ally_gaps.py`, `gla_drops.py`, `timeline-xs152.txt`, `stalls-xs152.txt`.

## Patches
# Patch proposals (not applied) and how to measure each with zero input

All are for the single writer of `src/`. Order is by expected gain. "Measure" names the run to repeat and the line or `accept_run` number that should change.

## S152 (item 1)

**P1. Blocked-segment memory.** `src/Reimagined.OriginalFront/Program.cs`, `NativeWalkStep` (`:1139-1158`) and `RoamStep` (`:893`).
- Add `Dictionary<(int,int),(Vector3 From,long Until)> navBlocked`, keyed by the 0.5 m cell of the segment end.
- On `move-stuck`: record the segment for 120 s. If no detour was found and the re-plan gives the same first segment (planar < 0.6 m), call `StopRoam("stuck")` at once instead of sending it three more times.
- In `RoamStep`, after `StartNativeMove`: if the first segment is in `navBlocked` and the player is within 2 m of the recorded `From`, set `roamSkip[pick.Id]` and return, so the next target is tried on the next tick.
- Measure: repeat E10-S152. `move-stuck` should fall from 70 to under 15; no identical `MOVETO … (roam seg 2..4)` repeats; `roam-end stuck` time (budget.py) from 138 s to under 30 s.

**P2. No routes through big drops; height-aware partial goal.** Host-side first, to keep dungeons and monsters untouched.
- `Program.cs`, `PlanNativeRoute` (`:1077-1084`): reject a route (treat as no route) when two consecutive waypoints differ by more than 3 m in Y, or when a partial route's end is more than 6 m in Y from `navGoal`.
- `src/Reimagined.Combat/PcbCombatGeometry.cs:213-220`: skip nodes with `|node.Y − goal.Y| > 6`, or use 3D distance, when choosing `best`. This is shared code; companions and monsters that use `TryFindPathToward` change too.
- Do not lower `MaxDrop` or change `Flood` globally without re-running the dungeon and monster checks.
- Measure: repeat E10-S152. Count front `MOVETO` lines containing `, -40.00,` (19 now) → 0; no `move-stuck` at (171.x, 18–33).

**P3. Approach block per target.** `Program.cs:982-983`.
- Replace the single `approachBlockedUntil` with a per-monster map. Keep 10 s for the same monster (that guard is for unseen monsters), allow a different engaged monster after 0.7 s, and clear the map on a kill.
- Measure: approach start-to-start intervals (budget.py) no longer show the 10.00 s series; `accept_run` "longest GCD stall" (10.21 s) should fall below about 6 s.

**P4. Do not engage what the player cannot hit.** `Program.cs`, `EngageChoice` (`:1651-1661`) and the caller (`:1615-1623`); leave the shared `territory-engage` alone.
- Use the player's reach as pick radius: 20 m for ranged, about 6 m plus walk for melee.
- When there is no pick, do not send an empty `territory-engage` that falls back to 30 m without sight; let roam or approach close in. Check both the out-of-combat pull and the in-combat retarget (`NoLivingTarget`).
- Measure: `roam-start approach engaged monster at N m` with N > 24 (12 now) → 0.

**P5. Engage as soon as a pick exists while roaming.** `Program.cs`, `RoamStep` (after `:912`) and `StopRoam` (`:1259`).
- While a roam walk runs, every 15 ticks: `if (EngagePickId() is not null) nextEngageTick = tick`. Do the same in `StopRoam("arrived")`.
- Measure: tick distance from `roam-end arrived` to the next `ENGAGE … accepted` (140 ticks at tick 6380) under 30; `ENGAGE no-target-nearby` count (87) drops.

**P6. Pre-warm the next tiles.** `FieldWorlds`: add a pass-through to `RegionalWalkGraphs.Prewarm` (`PcbCombatGeometry.cs:361`). Call it from `RoamStep` at roam start for the goal's tile and the tiles on the straight line, and from `ChainPull` for the next `NearestIdleMonster`.
- Measure: `move-route none (graph pending)` lines (33) under 8; no run of more than 4 in a row.

**P7. Companions must not fall through seams.** `src/Reimagined.Combat/CombatWorld.cs:392-402` (`Move`).
- For auto-cast (AI) actors, refuse a step when the terrain move reports `Dropped` and the Y difference exceeds 3 m. Use `terrain.Move` directly there instead of `TryStep`, which discards the flag (`Movement.cs:47-54`). Players are unchanged.
- Better follow-up: steer the formation walk with the existing `SteerDirection` route instead of a straight `SetMoveInput` (`FieldWorld.cs:1180-1187`).
- Measure: `TIMELINE companion-recover` (3) → 0 in E10-S152; WAR Tomahawk share (41 of 93) falls.

**P8. Keep opt-in pre-pull, re-measure after P1–P3.** `e19c-xpre` already shows a 4.1 s longest gap and 54 % GCD-busy, but it walked a different route, so it is not a clean A/B. Run both settings with the same nonce after P1–P3 before changing the default.

**P9 (rules, optional). Companion casts on dying targets.** 26 of 74 WHM casts died with their target. Apply the same overkill guard to AI hard-casters, or let a companion retarget a running cast as the player's does.
- Measure: `E3 CAST ally` minus `E3 EFFECT ally` for the WHM (25) under 8.

## Damage climb (item 2)

**P10. Log picks in the rules log.** `Program.cs:2472`: add
`Console.WriteLine($"TIMELINE draft-pick {pick.AbilityId} rank {rank} from [{options}] runLevel={profile.Run?.Level} tick={tick} hostT={Now():F3}")`.
Do the same for companions at `FieldWorld.cs:1564`.
- Measure: any THM or CNJ Lv1 run. Each damage step in `TIMELINE damage` is preceded by a `draft-pick` line.

**P11. Make the pacing checks and docs use it.** PacingChecks and the E20/E21 kill-time notes should state the rank and passives at each kill. Decide with the owner whether the 10–20 s at-level rule applies to the first kill only or to the drafted state. Do not remove drafts; they are the V3.1 product.

**P12 (design decision, owner).** A field run restarts on zone-in when the career level has risen (`Program.cs:441-447`), which drops all picks, so damage falls back. Either carry the loadout into the restarted run or show the reset.

## Max HP (item 3)

**P13. Follow the career level inside a field run.** `Program.cs`.
- On a career level change in `PlayerDownAndProgress` (`:2477`), either restart the field run at the saved spot (the same sequence `EnterTerritory` uses at `:443-446`) when out of combat, or let `CurrentStats` use the career level in the field too (`:2217-2218`) and set the actor's `PermanentLevel`.
- Then call `ApplyPlayerStats` so a `stats` message goes out before the level-up packets.
- Measure: `e21-xthm`-style run. After `E3 LEVEL THM Lv2 (was 1)` there is a `TIMELINE player-stats … THM/2/…` line and `STATS PlayerStats sent (rules stats): THM Lv2 HP=81`; a town visit shows the same number.

**P14. Front carries max HP separately.** `work/original-client-run`.
- Add `hp_max` to the zone chara. Set it from `hpMax` in `start_link` and `select_character` (`bridge_front.py:431, 450`).
- `p_player_spawn` packs `(hp, hp_max)` (`zone_c.py:171`).
- PlayerStats and `r_level` use `player_hp_max` (`zone_c.py:288`, `bridge_front.py:3266`).
- `STAT_OVERRIDE` supplies HP (`level_packets.py:113-117`).
- Measure: `test_level_packets.py` / `test_e3.py` vectors, then one login at partial HP: PlayerSpawn +0x4c/+0x50 differ and the character window HP equals the `stats` value.

**P15. Same HP in duties and for companions.**
- `AuthorityHost.cs:773`: call `SetRealMaxHealth` as `FieldWorld.cs:750-751` does.
- Companions: decide whether they take the pipeline value (tribe 0, mirrored gear) or stay naked, and record it.
- Measure: an `OF_DUTY=1` run. The player's `hpMax` in the party list equals the field value.

## GLA (item 4)

**P16. Prune `untouched`.** `Program.cs`, `Approach` (before `:932`): `foreach (var id in untouched.Keys.Where(k => engaged.All(e => e.Id != k)).ToList()) untouched.Remove(id);`. Also remove on kill.
- Measure: repeat the e19-gla scenario. No `disengage-unreachable` in the same tick as an `ENGAGE accepted` (7 now).

**P17. Melee keeps closing while an instant is queued.** `Program.cs:956-963`.
- For melee with a pending instant intent, do not `StopRoam("casting")` while the target is beyond `MeleeStandOff + 0.3`.
- Front: skip the "a queued action" MoveStop for instant actions (`bridge_front.py:2814-2815`).
- Shorten the no-request hold for instant weaponskills.
- This rests on H1, which is inferred. Measure first: add a front log line with the target's last sent position at `QUEUE send`, repeat e19-gla, and compare distances for requests that were and were not answered.

**P18. Melee uses its own reach in the drop rule.** `Program.cs:931, 937`: use `PlayerRange().Reach` in `SeenInReach`, and do not apply the 5 s limit to a monster that is closing in.

**P19. Metric.** `accept_run.py`: for melee, report the longest gap between any player damage event beside the GCD-request stall, so one-shot kills by auto-attack are not read as stalls.

## Unknowns
- **Stuck cluster at (205–208, −10…−14) in 152.** 45 of 70 stuck events are here and the cause is not settled. Either the route starts from a node on a ledge above the player (start-node snap), or the rules mover accepts a 1.3 m climb the client cannot make. Separating them needs a collision probe of that spot or a live run with P1 logging the player Y against the first waypoint Y.
- **The y = −40.00 plane in 152.** I did not identify what it is or why the terrain collision lets actors reach it at x 143–181, z 0–33. The logs only show that it is flat and reachable.
- **Why the client sent no request for GLA intents 19 and 20.** The front log has no monster position lines, so "client sees the target out of range" is inferred, not measured.
- **Why the WAR and WHM did nothing at +151…+162.** The WHM's cast at +152.33 never resolved and the target lived until +161.27. Likely no reach or sight at the same ledge; companion cast cancels are not logged.
- **"Graph pending" waits.** Some may be an off-graph start point rather than a real build, because the pending flag is global.
- **Blizzard +18 per rank.** Inferred from 21→23→25 and 180→216; I did not print the `potencyPerRank` of `thm.blizzard`. The frost_prism 1.2 and the CNJ values are read from the data files.
- **Character-window HP after a field level-up.** Read from code only (stale `chara['hp']`, override skipped on level mismatch); not checked on a screenshot.
- **Items 1 and 4 on current code.** They are measured on E19 logs only. No S152 or roam-off GLA run exists after monster HP v5 and the stat pipeline, so kill speed, walk lengths and the GLA one-shot behaviour may differ now.
- **Client slope and step limits.** I did not measure them in the exe; they are needed to decide whether the rules mover's 50° / 0.5 m settings are too permissive for client MoveTo routes.
