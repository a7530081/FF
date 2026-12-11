# our-code-review: verified findings (workflow 2026-12-08; independent re-check applied)

## Verdicts
Labels: MS = I measured it in a log line or current source; INF = inferred; UNK = not determined. Line numbers are for the current src (another agent is editing; bridge_front.py has already drifted, so function names are given). My recount scripts and outputs are in D:\Download\remake\work\lane-wf\our-code-review-verify\ (gaps.py, win.py, gaps-xs152.txt, gaps-xpre.txt, gaps-gla.txt, verify-notes.txt). Note: verify-notes.txt was written before the last pass and is wrong on three points (xpre 4.1 s, WHM recover time, P16); this output supersedes it.

ITEM 1 (S152, e19c-xs152-1796694513)
- CONFIRMED (MS): 70 move-stuck, 33 "graph pending", 87 no-target-nearby, 147 MOVETO of which 19 at y = -40.00, 3 companion-recover (all from y -40.0), 5 cast-fizzled + 2 confirm-fizzled + 2 cast-cancelled.
- CORRECTED (MS): 39 roam walks (not 38); 19 roam-end stuck (17 native + 2 "stuck at", not 18); 15 of 21 approaches started beyond 24 m and 13 beyond 25 m (not 12); 7 approach intervals of exactly 600 ticks plus one of 609 (not 8); 19 pending lines at ticks 8033..8573 (not 20).
- CONFIRMED (MS): "navigation, not companion scheduling, is the dominant loss". All 17 confirm-to-confirm gaps of 8 s or more contain a roam or approach walk; the six largest (47.1, 35.8, 27.4, 22.6, 18.3, 12.7 s) contain move-stuck or roam-end stuck. Longest run with gaps of 6 s or less: 64.7 s (matches the reported 66 s).
- CONFIRMED (MS): the stall metric. accept_run.py line 17 defines stall = next request - (previous request + max(cast, 2.5)). My raw gaps minus 2.5 reproduce 10.21 s (xs152, 12.71 raw), 8.88 s (GLA, 11.38 raw) and 4.14 s (xpre, 6.64 raw).
- CONFIRMED (MS): R1 repeat-segment behaviour. +166.17..+205.07: five roam targets, each sends the same first segment four times ((205.75,-2.66,-9.75), (205.25,-2.80,-11.25), (206.25,-2.90,-12.25)) while the client reports (203.0..203.1, -4.11..-4.14, -8.8) moved=0.00. Code: NativeWalkStep, Program.cs:1139-1158, MaxRepaths = 3 at :1054.
- CONFIRMED (MS): routes through y = -40. +117.66..+133.54: "move-route 4 points to (171.4,18.4) partial, ends (171.2,18.2) 0.3 m short", MOVETO (171.25,-40.00,7.75) and (171.25,-40.00,18.25) while the player is at y about -1 and the goal is at y +6.32. Code: planar-only partial goal in TryFindPathToward (PcbCombatGeometry.cs:213-221); MaxDrop = 40 with LedgePolicy.Drop (CharacterMover.cs:26-27, :250-252).
- CONFIRMED (MS/INF): the -40 plane is collision geometry, not a clamp. No -40 constant exists in src (grep); MaxDrop is relative to the feet, and an exact -40.00 at many XZ from feet heights of -1..-4 can only be a real surface. What that surface is: UNK.
- PARTLY REFUTED (MS): hypothesis H-A (start node snapped onto the ledge top). FindNode accepts a node only within 1 m in height (PcbDerivedWalkGraph.cs:54, maxDy = 1), so the start node is at most 1 m above the player; the first waypoints are 1.3-1.5 m above. H-A can explain at most a 1 m ledge within 1.5 m.
- NEW (MS, code): FieldWorlds.DirectlyWalkable (FieldWorld.cs:1937-1954) returns true on planar arrival within 0.6 m and never compares the end height with the goal. The detour point is taken from Stand(cand + (0,3,0)), i.e. the top surface. At +160.13 the "approach detour" target was (203.23,-2.69,-10.00) and the player ended at y -4.106, 1.4 m below it. SendNextSegment also falls back to navRoute[0] without a walkability test (Program.cs:1097-1103).
- CONFIRMED (MS): R2. approachBlockedUntil = tick + (melee ? 1.5 : 10) s at Program.cs:983. In the +149.23..+161.93 gap: target died +150.86, ENGAGE accepted in the same tick, no approach until +155.91 (exactly 600 ticks after the one at tick 10911), stuck at +160.13, next confirm +161.93.
- REFUTED (MS): "territory-engage falls back to 30 m with no sight check". The fallback at FieldWorld.cs:908-909 calls SameLevelGround (FieldWorld.cs:1447-1449), which is 6 m height plus line of sight when EngageSameGround is set, and the host sets it (Program.cs:192). The real differences from the host pick are radius (30 m against 24 m), no level filter and no roamSkip filter.
- CONFIRMED (MS): R3. RoutePendingSeconds = 10 (Program.cs:1070), retry every 0.5 s (:896-901). Prewarm (PcbCombatGeometry.cs:362) is called only from FieldWorld.QuestBattle.cs:121; the roam route never calls it. "Pending" is reported whenever any tile is building and the start is off the returned graph (PcbCombatGeometry.cs:203-206), so some pending lines are off-graph starts (INF, as the analyst said). Two approach walks 10 s apart (ticks 10911, 11511) both got "graph pending" and went straight.
- CONFIRMED (MS): R5 code (Program.cs:1617, 2 s out of combat). CORRECTED: at tick 6380 "arrived", the engage at 6400 failed with no-target-nearby and RoamStep started a second roam to the same monster at 6410 because EngagePickId() was null (Program.cs:876). Resetting nextEngageTick in StopRoam("arrived") would not have helped that instance.
- CONFIRMED (MS): companion path. SteerCompanions (FieldWorld.cs:1149-1216) walks by straight SetMoveInput; CombatWorld.Move (CombatWorld.cs:392-402) calls TryStep (Movement.cs:47-54), which returns move.Moved and ignores move.Dropped. Move is used by actors only; monsters call TryStep from Enemies.cs:144.
- NEW (MS, code): the out-of-combat follow walk (FieldWorld.cs:1205-1214) uses the same straight walk and has no strand check; recovery exists only in the fighting branch.
- CONFIRMED (MS): companion action counts BRD 178, WAR 93 (41 Tomahawk action 46, 19 autos), WHM 49 effects; "ranged.uptime" 39 times in the front log; median gap between DEATH lines 4.49 s (analyst 4.7). CORRECTED: all 74 WHM casts are action 119 and 46 resolved, so 28 did not resolve (not 25).
- UNVERIFIABLE (not recounted): "26 WHM casts had their target die within 1.6 s", "14 combo steps", the silent WAR/WHM window at +151..+162, and the budget table rows for seconds (220.8 s roam, 138.1 s stuck, 150.5 s GCD-busy).
- CONFIRMED (MS): MovementInterruptsHardcasts defaults to false (Contracts.cs:105).
- xpre (MS): 2 move-stuck, 51 pending, 48 no-target, 16 roam walks (analyst 15), 10 approaches, 5 roam-end stuck, 3 companion-recover. "4.1 s longest stall" is CONFIRMED under the in-fight metric, but xpre still has confirm gaps of 35.8, 20.0 and 16.8 s across walks, so it does not show that pre-pull fixes continuity.

ITEM 2 (damage climb)
- CONFIRMED (MS): root cause is the automatic in-run draft. PlayerDownAndProgress (Program.cs:2437-2475) takes every offer and reports it with Say() (:486, front log only); the rules logs contain 0 "draft" lines.
- CONFIRMED (MS): each damage step follows a pick by 2.5-2.6 s. e20-xcnj: picks at 1796690613.630 (earth_attunement), ...658.629 and ...694.092 (stone); damage 140 -> 168 at ...616.123, 204 at ...661.122, 240 at ...696.589. e20-xthm: 180 -> 198 -> 216 -> 259 after blizzard, blizzard, frost_prism. e21-xthm-1796728137: 21 -> 23 -> 25 -> 30 after picks at 1796699379.010, ...384.354, ...389.758.
- CORRECTED (MS): the THM sequence has four values (198 was left out). CNJ also took cnj.quick_prayer at 1796690636.196 (no damage effect).
- CLOSED UNK (MS): thm.blizzard potency 180, potencyPerRank 18, maxRank 3 (data/jobs/blackmage-v31.json:276); thm.frost_prism potencyMultiplier 1.2, elementFilter ice (:1896); cnj.stone 140 + 30 per rank, cnj.earth_attunement 1.2 (conjurer-starter.json:16, :30).
- CONFIRMED (MS): RunExperienceToNext = 20 + 10(L-1) (RunService.cs:743), 32 run XP per kill (FieldWorld.cs:51), PermanentLevel frozen at entry (CombatWorld.cs:46), rank and passive code in Casting.cs:279 and the loop after :296.
- REFUTED (MS): "a field run is restarted only in EnterTerritory". FieldWorlds.Leave -> EndRun -> runs.EndFieldRun (FieldWorld.cs:689-715) ends the run, and Leave is called on territory change (Program.cs:451), town entry (:459), class change (:1406), test setlevel (:1455), travel test aid (:1793), character select (:1928) and the new-session restart (:444). Picks survive only a resume in the same territory at the same entry level. Log support: in e21, thm.frost_prism (maxRank 1) is offered again after the Lv15 jump.

ITEM 3 (max HP)
- CONFIRMED (MS): town 100 came from the front placeholder (chara_lobby.zone_chara hp=100, bridge_front.select_character hp0=100). v1 values 1000 and 2970: the e20 rules log prints "original-front-level-hp-v1 ... THM Lv24 1640, Lv35 2370"; the doc formula gives 451 at Lv6 (floored to 1000) and 2969 at Lv44. The printed values are rounded to tens (INF from 1640/2370/2970).
- CONFIRMED (MS): level-health.json is original-front-player-hp-v3; THM Lv1 70, Lv3 88, Lv6 106, Lv44 987.
- CONFIRMED (MS): the C# producer list is complete. Grep finds max HP set only at CombatWorld.cs:48 (AddActor), CombatWorld.SetRealMaxHealth (:277-285), ActorStatusEffects.cs:80, FieldWorld.cs:751, Program.cs:2244 (ApplyPlayerStats) and :2291 (ApplyFoodHp); AuthorityHost.cs:773 adds the actor with 1000 + gear and no SetRealMaxHealth. Front: zone_c PlayerSpawn packs c['hp'] twice at +0x4c; PlayerStats uses c['hp']; r_level passes chara['hp'] to levelup_packets (bridge_front.py:3287 now); STAT_OVERRIDE excludes HP and requires an equal level (level_packets.py:113-117). Row 7 (QuestBattle) not opened: UNVERIFIABLE.
- CONFIRMED (MS): CurrentStats uses fieldRun.PermanentLevelAtEntry in the field and the career level in town (Program.cs:2215-2218). In e21-xthm-1796728137 the natural level-ups to Lv2 (1796699384.355) and Lv3 (...400.324) produced no player-stats line and no "STATS PlayerStats sent"; only the jumps to 15 and 35 did (rules log lines 236, 345).
- PARTLY VERIFIED: "town and field agree after E21" is shown for field entry only (hp 70, hpMax 70). No town entry was checked in this log.
- UNVERIFIABLE: what the character window shows after a field level-up (code reading only).

ITEM 4 (GLA, e19-gla-1796682729)
- CONFIRMED (MS): timeline between seq 27 (+57.17) and seq 29 (+68.54): two queued Fast Blade intents (19 at +61.24, 20 at +65.61) got no client request for 1.5 s each and expired target-gone when an auto-attack (90) killed the 51-HP target.
- CONFIRMED (MS): stale `untouched` entries. All 7 disengage-unreachable lines follow an ENGAGE accepted in the same tick. Ids are reused on respawn: m140.3926372 died at 1796653965.357, respawned at ...980.330, dropped at ...981.668; m140.3926338 died ...4009.434, respawned ...4024.430, dropped ...4028.046. The entry is keyed by id and removed only on a drop (Program.cs:939-945).
- CONFIRMED (MS, code): SeenInReach uses ApproachReach = 20 m for every job (Program.cs:931).
- UNVERIFIABLE: why the client sent no request. Supporting measurement (MS): at intent 19 the walk was stopped 6.1 m short of its MoveTo end point, i.e. about 8 m from where the monster stood when the walk began; at intent 20 about 1.8 m short. The melee-intent-dropped block (Program.cs:954-959) never fired in e19-gla or e19c-xgla.
- CONFIRMED (MS): the stall is partly a metric artefact; the player was killing with auto-attacks, which the GCD-request metric does not count.
- CONFIRMED (MS): range margin min(2.5, 10 % of range) in ClientIntentRestriction (ClientTimed.cs:44-54): 2.7 m for range 3, 22.5 m for range 25.

## Corrected findings
# Corrected findings (static recheck; items 1 and 4 are E19 logs only, items 2 and 3 are confirmed in E21)

## 1. S152 party: 64.7 s longest run, 8-14 s stalls, 3 recoveries
The time is lost in the player's own walking, not in companion scheduling (MS). All 17 gaps of 8 s or more between player GCD confirms contain a roam or approach walk, and the six largest contain stuck walks.

**R1. Stuck native walks (largest loss, MS).**
- 70 move-stuck events, 19 walks ended "stuck".
- NativeWalkStep (Program.cs:1139-1158) re-sends an identical segment up to four times and nothing remembers a blocked segment across re-plans or roam targets. Measured: five targets in a row, 6.5 s each, +166.2..+205.1.
- The blocked segments end 1.3-1.5 m above the player's reported feet at 2.8-4.6 m distance. Cause of that mismatch is UNK. Ranked hypotheses:
  1. (MS code, INF link) DirectlyWalkable (FieldWorld.cs:1937-1954) accepts planar arrival without comparing height, and the detour point comes from the top surface, so the host put the player at the foot of a ledge (+160.13 detour to y -2.69, player ended at y -4.106).
  2. (INF) the rules mover accepts a climb the client's MoveTo cannot make.
  3. (INF, weakened) start-node snap; it can explain at most 1 m because FindNode limits height to 1 m.
- Routes through the y = -40.00 collision surface: 19 of 147 MOVETO. Causes (MS code): 40 m drops are graph edges (CharacterMover.cs:26-27), and the partial goal is chosen by planar distance only (PcbCombatGeometry.cs:213-221), so a node 46 m below the goal counts as 0.3 m short.

**R2. One approach per 10 s for ranged jobs (MS).** Program.cs:983. Seven start-to-start intervals of exactly 10.00 s. In the 12.71 s gap at +149.2 (10.21 s by the accept_run metric) 5.05 s were pure waiting for the block.
- Contributing (MS): the host pick radius is 24 m, the shared fallback is 30 m, the approach reach is 20 m and the rules issue a 25 m spell only inside 22.5 m. 15 of 21 approaches started beyond 24 m.
- The fallback does check height and line of sight; it differs in radius, level filter and roamSkip only.

**R3. Graph waits (MS).** 25 roam waits of 0.5 s (ticks 6747-6897 and 8033-8573, the second 9.5 s long) plus 8 pending answers on approach or re-plan. Prewarm is not called on this route. Some pending answers are off-graph starts (INF).

**R4. Party kills the cast target (MS).** 5 cast-fizzled, 2 confirm-fizzled, 2 cast-cancelled; median gap between deaths 4.49 s.

**R5. 2 s engage cadence out of combat (MS code, Program.cs:1617).** In the cited instance the engage right after arrival failed for lack of a pickable target, so only a faster retry while a pick exists would help.

**Companions.**
- Straight SetMoveInput walk, Move ignores the Dropped flag, three recoveries from y -40.0 (MS).
- The out-of-combat follow walk has the same fall risk and no recovery (MS code, new).
- BRD 178 actions, WAR 93 (41 Tomahawk), WHM 46 of 74 Stone casts resolved (28 lost) (MS).
- Why the WAR and WHM were silent at +151..+162: UNK, not rechecked.

**xpre.** Fewer stuck walks (2 events, 5 walks) and a 4.14 s in-fight stall, but confirm gaps of 35.8, 20.0 and 16.8 s remain across walks, and it had 3 recoveries too (MS).

## 2. Damage climbing at the same level
Root cause confirmed (MS): the host takes every draft offer automatically and logs it only to the front. Each step in damage follows a pick by about 2.5 s.
- CNJ: 140 -> 168 (earth_attunement x1.2) -> 204 (stone rank 2, +30) -> 240 (rank 3).
- THM: 180 -> 198 -> 216 (blizzard +18 per rank) -> 259 (frost_prism x1.2); 21 -> 23 -> 25 -> 30 in E21.
- Level is not the source: the actor's level is frozen at run entry.
- Correction: the run, and with it every pick, ends on every territory change, town entry, class change, setlevel and character select, not only on the new-session restart. Damage therefore falls back after any zone change.
- This is the V3.1 design working; the defects are the missing rules-log line and that pacing checks treat it as unexplained.

## 3. Max HP 100 / 1000 / 2970
- Town 100 was the front placeholder; 1000 and 2970 were the v1 table with its 1000 floor (MS).
- Today the table is v3 (THM Lv6 106, Lv44 987) and field entry agrees between rules and front (MS, field entry only).
- Remaining splits:
  - (MS) In the field, stats use the run's entry level; in town they use the career level. Natural level-ups in a field run send no new stats (Lv2 and Lv3 in e21 produced none).
  - (MS code) The level-up PlayerStats carries the login chara['hp'], and STAT_OVERRIDE never supplies HP.
  - (MS code) PlayerSpawn writes current HP as max HP.
  - (MS code) The duty party stays at 1000 + gear (AuthorityHost.cs:773).
  - (MS code) Companions use the naked table.

## 4. GLA target switch (11.38 s between confirms, 8.88 s by the metric)
- (a) Stale `untouched` entries (MS): a one-shot monster leaves an entry; the id is reused on respawn; on re-engage it is dropped in the same tick and skipped for 180 s. 7 of 7 drops fit.
- (b) Two queued Fast Blade intents got no client request for 1.5 s each (MS). Cause UNK; the walk was stopped about 8 m and about 3.8 m from the monster's earlier position, which fits "client still sees the target out of range" (INF).
- (c) SeenInReach uses 20 m for melee (MS code). Its effect is small and it is also the guard that protects monsters waiting their turn.
- (d) The player was killing 51-59 HP monsters with 90-damage auto-attacks, which the GCD metric does not count (MS).

## Corrected patches
# Patch verdicts and corrections (none applied; for the single writer of src/)

**P1 Blocked-segment memory: KEEP.** Valid whatever the cause of the ledge mismatch. Add: stop at once when a re-plan returns the same first segment and no detour was found. Measure: move-stuck 70 -> under 15; no repeated identical MOVETO.

**P1b (new) Height check in walkability tests.** FieldWorlds.DirectlyWalkable (FieldWorld.cs:1937-1954): on planar arrival also require |pos.Y - to.Y| <= about 0.8 m. This affects the detour choice (Program.cs:1152-1153), the straight-route shortcut in PlanNativeRoute (:1074) and segment picking (:1099). It is host-route code only. Measure: no MOVETO whose target Y differs from the last reported player Y by more than 1 m at under 5 m distance.

**P2 No routes through big drops: CHANGE.**
- The proposed "3 m between consecutive waypoints" is unsafe: waypoints are collapsed turning points, so a long legitimate slope is rejected. If done host-side, reject only when |dY| > max(3, 1.2 x planar distance).
- Better: an optional maxEdgeDrop argument on TryFindPath / TryFindPathToward (default unlimited, so dungeons and monsters are unchanged) that skips edges falling more than about 3 m, applied to both the A* and the Reachable set.
- Partial goal: do not use the "|dY| > 6" cutoff. A goal 100-280 m away is often at another height, and the cutoff would return None and bring back the mass roam-skips of e11-c5. Rank by 3D distance instead (both bestD and the minGain baseline). In the measured case the -40 node is 46 m away in 3D and loses to any surface node.
- Measure: MOVETO lines with y -40.00 (19) -> 0.

**P3 Approach block: CHANGE.** `points` carries no monster id and the block is one scalar, so the patch as written cannot be applied. Carry the id of the approached monster; keep 10 s only for the same id; allow another id after 0.7 s; clear when an approach ends "casting" or "in reach". Measure: no 600-tick series; the 5 s wait at +150.9..+155.9 disappears.

**P4 Engage only what can be hit: CHANGE.**
- The stated reason (fallback without sight) is wrong; the fallback has height and sight checks.
- What remains valid: do not send an empty territory-engage when the host has no pick (the fallback reaches 30 m and ignores level and roamSkip), and pick within what the rules will actually cast at (22.5 m for a 25 m spell).
- The proposed measure does not follow from this patch: approaches beyond 24 m also come from chain pulls and from monsters that aggro on companions.

**P5 Engage as soon as a pick exists: KEEP the "while walking" half only.** The StopRoam("arrived") half would not have changed the cited instance (no pickable target at that moment).

**P6 Prewarm: KEEP, with a caveat.** Each prewarm seed uses one of the four seed slots of a tile, so prewarm only from grounded points (the Stand result), not raw monster coordinates. Expect a partial gain, because some pending answers are off-graph starts.

**P7 Companions must not fall: CHANGE the gate.** CombatWorld.Move serves every actor including players on other routes, and "auto-cast actor" also describes the human on this route. Add an explicit per-actor flag (for example a noDrop argument on SetMoveInput) set at the two companion call sites, FieldWorld.cs:1185 and :1211, and refuse a step whose terrain move reports Dropped with a fall over 3 m. Also add the strand check to the out-of-combat follow branch (:1205-1214). Measure: companion-recover 3 -> 0.

**P8 Pre-pull default: KEEP as a re-measure only.** xpre still has 35.8 s and 20.0 s walk gaps.

**P9 Companion casts on dying targets: KEEP, optional.** Baseline is 28 unresolved of 74 (not 25).

**P10 Rules-log line for picks: KEEP.** Sites: PlayerDownAndProgress (Program.cs:2471-2472) and the companion loop (FieldWorld.cs:1559-1565). `rank` must be read from profile.Run.Abilities after SelectAbility.

**P11 Pacing checks state the drafted state: KEEP.**

**P12 Owner decision: REWORD.** Picks are lost on every territory change, town entry, class change and character select, not only when the level has risen. The question for the owner is whether a field run's picks should survive a zone change.

**P13 HP follows the career level in the field: CHANGE.**
- Do not use the "restart the field run" option: it wipes all picks at every level-up (damage sawtooth) and collides with P12.
- Limit it to stats: let CurrentStats use the career level and call ApplyPlayerStats on a level change, leaving draft eligibility frozen at entry.
- Flag for the owner: this also raises the actor's damage scale mid-run through SetPlayerStats, and MonsterLevelScale still reads the frozen actor level (CombatWorld.cs:450), so decide whether that level moves too.

**P14 Front carries max HP separately: KEEP.** Function names: zone_c.p_player_spawn, the PlayerStats send in zone_c, bridge_front.r_level (line 3287 now), level_packets STAT_OVERRIDE.

**P15 Same HP in duties and for companions: KEEP.** AuthorityHost.cs:773 has no SetRealMaxHealth.

**P16 Prune `untouched`: KEEP, but the per-tick prune alone is not enough.** If combat ends between the death and the respawn, Approach does not run and the entry survives until the monster is engaged again. The load-bearing part is removal on kill. Most robust: add a last-seen tick to the entry and reset it when the monster was not seen engaged for 1 s or more; also clear the map when combat ends. Measure: no disengage-unreachable in the same tick as ENGAGE accepted (7 now).

**P17 Melee keeps closing while an instant is queued: EXPERIMENT ONLY.** It rests on an inferred cause. The front comment in _q_send says the client does not cast while MoveTo runs, and both logs show requests only after MOVESTOP, so skipping the stop may lose requests. First add the proposed log line (target's last sent position and distance at QUEUE send), repeat the run, then decide.

**P18 Melee reach in the drop rule: REJECT as written.** SeenInReach both picks the 5 s limit and gates the drop. With a 2.6 m reach every engaged monster waiting at 3-20 m becomes droppable after 5-12 s, which undoes the E12 r3 guard. P16 removes the measured defect; leave the 20 m value.

**P19 Melee metric: KEEP.**

## Remaining unknowns
- Why the client stands 1.3-1.5 m below the rules' route points at (203-206, -9..-12) in territory 152. Three hypotheses remain (walkability test ignoring height, mover climb limits, start snap of at most 1 m). Separating them needs a collision probe of that spot or a live run that logs player Y against segment Y; I ran neither.
- What the y = -40.00 surface in 152 is. It is real collision geometry (no constant in src), flat over x 143-181, z 0-33; its source object was not identified.
- Why the client sent no request for GLA intents 19 and 20. The front log has no monster position lines. Client range and "no cast while MoveTo runs" behaviour were not measured in the exe.
- Whether "graph pending" at ticks 8033-8573 was a real 9.5 s build or an off-graph start; the flag is global.
- Not recounted by me: the budget seconds (220.8 s roam, 138.1 s stuck, 150.5 s GCD-busy), "26 WHM casts died within 1.6 s", the WAR combo count of 14, and the silent WAR/WHM window at +151..+162.
- Character-window HP after a field level-up and town HP after E21: code reading and a field-entry log line only; no town entry or screenshot checked.
- FieldWorld.QuestBattle.cs:184 as an HP producer was not opened.
- Items 1 and 4 are measured on E19 logs only. No S152 or roam-off GLA run exists after monster HP v5 and the stat pipeline, so kill speed, walk lengths and the GLA one-shot behaviour may differ on current code.
- Line numbers will drift: another agent is editing src and bridge_front.py (already moved by 20-40 lines since the analyst's pass). Use the function names.
