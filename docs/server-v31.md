# Authoritative host V3.1

The .NET8 host runs the same Runs and Combat libraries for human and AI actors. The current engineering scope is character creation → town → shared three-stage reconstructed trial → combat XP and independent drafts → boss completion → atomic settlement → town → a fresh run. This does not establish original boss fidelity, visual acceptance, balance or human gameplay acceptance.

## Launch and local data

From the workspace, build `src/Reimagined.Server/Reimagined.Server.csproj` with the portable .NET8 SDK. Set DOTNET_CLI_HOME and NUGET_PACKAGES to the existing workspace engine_route directories, MSBuildEnableWorkloadResolver=false, and build with `-m:1 -p:BuildInParallel=false`. Run the compiled DLL with:

```
--project-root <absolute FFXIVReimagined path> --state <private state directory> --listen http://127.0.0.1:17431
```

The default state directory is `state/server-v31`. Non-loopback binding requires explicit `--allow-lan`. Session tokens and careers remain local ignored state. There is no TLS endpoint or internet-hosting acceptance. Never commit tokens. Installation and exported files on D remain read-only.

## HTTP and WebSocket contract

JSON uses camelCase properties and string enums. Except health and session creation, requests require `Authorization: Bearer <token>`.

| Endpoint | Behavior |
| --- | --- |
| GET /health | status, designVersion, tickRate |
| POST /api/session | `{resumeToken?}` returns ownerId/token. Existing ownership requires its token. |
| GET /api/catalog | Source-audited catalog, four build profiles and gameplay metadata |
| GET /api/adventure | Current practice route, per-stage run-level recommendations, independent duty comparison, equipment, drop and field commission definitions |
| GET /api/characters | `{characters:[Career...]}` for authenticated owner |
| POST /api/characters | `{requestId,name,jobId:"THM",appearance?}` returns CharacterView |
| GET /api/state?characterId=… | character, location, partyId, combat, members, lastSettlement, serverTick |
| POST /api/command | `{requestId,characterId,kind,args:{...}}` returns accepted/reason/state/result |
| WS /api/stream?characterId=… | Authenticated snapshots at 20Hz; send only ping or close. Commands use HTTP. |

CharacterView contains career/run/revision. Career starts at THM1 and retains appearance, equipment, progress and unlocks. The only verified appearance set is c0101/face1/hair1; color/height values are stored but their exact rendering is not accepted. The town BLM initiation condition is currently THM30 plus a completed trial; the condition is reconstructed and not an original quest reproduction.

Command kinds and arguments:

| Kind | args |
| --- | --- |
| enter | buildId |
| quest-accept | questId |
| quest-turn-in | questId. Requires accepted commission and the owned quest item. |
| equip | slot, itemId. Requires ownership, correct slot, adequate career level and a town state. |
| party-join | partyId, buildId |
| select | offerId, abilityId, replacementAbilityId? |
| reroll | offerId |
| exclude | offerId, abilityId |
| move | x,z input axes; normalized, capped speed, expires after 18 ticks |
| ability | abilityId,targetId?,x?,z? destination |
| target | targetId; null/missing clears selected preference |
| autocast | enabled |
| burst | policy: situational, on-cooldown, manual; canonical snapshots use situational/cooldown/manual |
| limit-break | abilityId, targetId? (party limit break, see "Limit break" below; works in a dungeon party and in the field world) |
| auto-limit-break | enabled (career setting, default on; also applied to the active run and the live combat actor) |
| settle | runId? |
| job-unlock / job-select | jobId |
| appearance | name,appearance |
| equip | slot,itemId |

No client XP, career-level or boss-defeat grant endpoint exists. Damage and defeat events award rewards. One player's pending offer never pauses another player. A joining human replaces one companion. Companions earn career levels and take legal choices through Runs; their combat uses the same acquired skills and resource strategy. Unsupported combat skills are excluded through the optional Runs draft capability predicate, without changing source catalog records.

## Limit break (2026-12-05, engineering only)

Implementation: `src/Reimagined.Combat/LimitBreak.cs` (gauge, command, auto rule), routed by `AuthorityHost` (`case "limit-break"` / `"auto-limit-break"`) and `FieldWorld.LimitBreak.cs` in the field. Limit breaks stay outside the loadout and the draft pool (`JobData.cs` keeps them out of the pool and the grant checks; `Gameplay.Supported` still reports them unsupported for drafting). The command has its own entry point instead of `ability`.

**Source data (TC, verbatim).** The catalog rows `caster.skyshard` / `caster.starstorm` / `blm.meteor` carry only the tier (`partyLimitLevel` 1/2/3, ClassJob limit breaks 1-3). Cast, range, effect range and potency are read at run time from the generated Action rows (`data/jobs/generated/<job>/actions.json`, built from the local TC sheets; cross-checked 2026-12-05 against `D:/Download/nj4h96/tables/Action.json` and `ActionTransient.json`): ActionCategory 9 極限爆發, PrimaryCostType 11, CastType 2 (circle), TargetArea.

| Tier | Action | Name | Cast | Range | Effect range | Potency (ActionTransient) | Jobs (catalog) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 203 | 蒼天破碎 | 2.0 s | 25 m | 8 m | 1650 | THM, BLM |
| 2 | 204 | 小型隕石 | 3.0 s | 25 m | 10 m | 3600 | THM, BLM |
| 3 | 205 | 隕石流星 | 4.5 s | 25 m | 15 m | 6150 | BLM (Lv30) |

**Project balance rules (not original data).** Gauge units: 10,000 per bar. Bars by party size (following the light/full party split): 1 member 1 bar, 2-4 members 2 bars, 5-8 members 3 bars; so Meteor needs a party of five or more (the eight-party drill), and a four-member dungeon party tops out at Starstorm. Fill, only while the party is in combat (a living member and an attackable enemy in the combat world): 50 units per second; dealing damage gives 2,500 units per enemy maximum health dealt (a whole ordinary enemy = a quarter bar) and 10,000 per boss maximum health (a whole boss = one bar), a limit break's own damage excluded; taking damage gives 2,000 units per member maximum health lost. A wipe (every member down) empties the gauge. The gauge persists across the stages of one instance and for the life of a field session; it is not saved, so a server restart, a party recovery or a field suspend/resume starts it empty. Damage: TC potency × 0.25 (`LimitDamageScale`) × the caster's weapon multiplier, to every attackable enemy within the effect range of the ground point where the target stood at cast start (Meteor 1,538; Starstorm 900; Skyshard 412 at weapon multiplier 1), no job buffs. Current bosses have 1,200-3,900 health, so the verbatim potency would delete them.

**Command `limit-break` `{abilityId, targetId?}`.** Refusals (`accepted:false`, `reason`): `limit-break-unknown-ability` (not a limit row), `limit-break-wrong-job`, `limit-break-level-locked`, `limit-break-effect-unimplemented` (row without potency: tank/healer limit breaks), `limit-break-not-in-combat` (also in town), `limit-break-party-too-small` (tier above the party's bars), `limit-break-gauge-not-full`, `limit-break-in-progress` (another member is casting one), `limit-break-invalid-target`, `limit-break-target-out-of-range` (25 m and line of sight), `limit-break-mounted` (field), `actor-downed`, `weapon-job-mismatch`. Without `targetId` the current target, else the nearest enemy. A manual limit break cancels the member's current cast (`cast-cancelled` detail `limit-break`) and ignores the recast; the tier's bars are spent at cast start, and a cast lost to death, knockback, an interrupt or a relocation is not refunded. A draft during the cast does not interrupt it, and it still lands when its target dies or despawns. Casting while moving follows the project's 45% moving-cast rule. Dungeon replays of the same `requestId` return the stored result (`ManualReceipts`, as `ability`).

**Snapshot `state.combat.limitBreak`** (dungeon and field): `value`, `maximum`, `unitsPerBar`, `bars`, `barsFilled`, `inCombat`, `abilities[]` (`actorId`, `abilityId`, `tier`, `sourceActionId`, `ready`, `castSeconds`, `rangeMeters`, `radiusMeters`, `potency`) for every member, `autoActorIds`, `lastUsedBy`, `lastAbilityId`, `lastUsedAt`. The cast itself appears as the member's `cast` (ability id, source action 205 for Meteor). Career: `career.autoLimitBreakEnabled` (stored as `autoLimitBreak`, null = on); run copy `run.autoLimitBreak`.

**Events:** `limit-break-used` (actor, target, ability, `amount` = tier, `sourceActionId`, `detail` `manual:tier-N` / `auto:tier-N`), then `cast-started`, `damage` per enemy hit and `cast-completed` (`detail` `limit-break:<hits>`); `limit-gauge-bar` (`amount` = filled bars, `detail` `filled/bars`) when a bar fills; `limit-gauge-reset` (`detail` `wipe`).

**Auto rule (no-chore default, per career, default on).** When the gauge is full (all bars) and a boss is the member's target or the nearest boss in range, the designated member fires its highest limit break the bars allow. Designated member: the party leader (lowest party slot, the character who opened the party or the field session) decides with its own setting; if it is off nobody fires automatically and the gauge is kept for a manual use. If it is on, the first member in slot order whose auto-casting is on, whose own career setting is on and who owns a usable limit break fires (the leader first; companions use their own careers, default on, and the same legal rows). Only that member tries, so a gauge never fires twice. With auto-battle off the leader does not fire automatically, so a companion that owns a limit break takes it. Field monsters are never bosses, so the auto rule never fires in the field; manual use there works.

**Reachability in current content (measured on the host, port 17451, scratch build).** Toto-Rak with a THM Lv1 and three companions lasts about 23 s: the gauge reaches 1 bar at the end of stage 1 and 2 bars at the start of Graffias; the auto rule fires Starstorm on Graffias 2.8 s later (900 to Graffias, both 80% adds and the tail) and the run settles normally. The eight-party drill (one 3,900-health boss, 8 members, 3 bars) peaks at 10,296 units (1 bar) in about 19 s, so **Meteor (3 bars) is not reachable in any current content** under the party-size rule; a four-member party tops out at Starstorm, as in the original light party. Making Meteor reachable is a one-constant decision (`LimitBarsFor`) or needs longer content.

**Gaps.** Only the three caster rows are in the catalog: tank (197-199, 4240), healer (206-208) and ranged physical (4238/4239/4244) limit breaks are not defined (their rows carry mitigation/heal text or empty level-3 text and need their own handlers), so a party without THM/BLM fills a gauge it cannot use. The original gauge fill formula and LB damage formula are not in the local sheets; the rules above are project rules. The client has no gauge HUD or button yet (client agent). Not rendered, not played.

Checks: Combat.Checks `LimitBreakChecks.cs` (5: bars/fill, TC rows, refusals, manual Meteor, auto rule; suite 95/0); Server.Checks `LimitBreakChecks.cs` (3 in-process: career/run setting and replay, field refusal and snapshot, a manual Starstorm in a real Western Thanalan fight; 3/0). JobEngine.Checks 36/0 and Runs.Checks 37/0 as before. HTTP probe on port 17451 (scratch build, own data directory): in town `limit-break` is refused `limit-break-not-in-combat`; dungeon entry shows `combat.limitBreak` with 2 bars for 4 members; refusals `limit-break-gauge-not-full` and `limit-break-wrong-job` (THM Meteor); `auto-limit-break` false reaches career, run and `autoActorIds`, and a replay is accepted; the Toto-Rak run above. The full Server.Checks HTTP suite was not rerun.

## Encounter configuration

`--encounters <absolute JSON path>` overrides the default encounter. The default required path is `config/dungeons/totorak-study.json`. `EncounterSet` has `dungeon` (Runs DungeonDefinition), `stages` (Combat EncounterDefinition array) and `actorSpawns` (1–8 `{x,z}` points in meters). Each stage has id/name/enemies; enemies use the public Combat EnemyDefinition, including sourceReference and nativeModelPath. Enemy IDs must be unique across stages, and every required boss must exist, with a required boss in the last stage. Recursive phase and cast spawns are validated. All positions must be finite.

Default actor positions are (-4,4),(-2.6,4),(-1.2,4),(0.2,4). Default trial stages place two enemies near (-2,-3)/(3,-4), then two near (-3,-4)/(3,-4), then a boss at (0,-3). These coordinates are configuration, not recovered original map placements. Current source m0001 scorpion visual and circle/cone/donut sequences are reconstructed placeholders for source-exact Graffias behavior. A verified original map does not prove these enemy placements or server scripts. User reference https://ff14.huijiwiki.com/wiki/首页 is supplementary encounter research; claims require page-level/source evidence and actual runtime validation.

## Persistence, replay and limits

Run commands and settlements are atomically persisted with payload-checked operation IDs. Settlement replay cannot add rewards again or detach a subsequent run. The latest-settlement pointer is stored on Career. Manual combat action IDs are deduplicated within the live party; conflicting payload reuse is rejected. These manual action receipts are not persisted across host restart. Movement and toggles are state-setting controls. Body limit is 32KB; session issuance is limited to 30 requests/minute. The host serializes world ticks and commands.

Owner tokens survive host restart. Active runs are reconstructed from a fresh encounter checkpoint; stable enemy reward IDs prevent duplicate rewards already granted. Exact enemy health, timers, party membership and positions are not currently persisted. Party-wide crash restoration and durable manual action receipts remain work. Operation receipts now have a retention rule (below); run and settlement history and live manual receipts still grow without one. Large-scale/concurrent public hosting is unproven.

### Save store design (2026-12-04)

`RunService` has two save modes (`SaveMode`, src/Reimagined.Runs/SaveStore.cs):

- **Deferred** is used by the authority (Program.cs). At start it takes `careers.json.lock` with no sharing and holds it for the process lifetime. A second authority or an offline tool on the same save fails within 5 s with an explicit "in use" error. It removes stale `careers.json.*.tmp` files, loads the save once, verifies the SHA-256 and reconciles every career. Reads and mutations then run on the in-memory state under a private lock, with no disk I/O. Each committed entity (career, run, settlement, receipt) keeps an immutable compact-JSON fragment.
  - A failed update is rolled back from the fragments of its own career and active run, and uncommitted additions are dropped. Reads and results are detached copies because HTTP replies are serialised after the gate is released.
  - A dedicated `save-writer` thread composes the payload from the fragments outside every lock. It coalesces all commits made while the previous write was running, writes a temp file, fsyncs, then `File.Replace`s with `careers.json.previous`.
  - If the save was changed by another program while owned, that file is kept as `careers.json.foreign-<time>`; it is not loaded.
  - `RunService.Dispose` drains the writer. Program.cs disposes it after the host stops.
- **WriteThrough** (default) keeps the earlier per-call lock, reload, verification and synchronous write. Tests and the offline `seed` fixture use it, and several instances may share one file.

The file format is unchanged: envelope `{version, sha256, payload}` with an upper-case SHA-256 of the payload's UTF-8 bytes. The payload is now written compact rather than indented.

**Durability contract.** HTTP `POST /api/command`, `POST /api/characters`, `GET /api/state` and stream snapshots release the gate, then await `WhenDurable(revision)` before replying, but only when that request changed the save. An acknowledged mutation therefore survives a hard kill. Tick-originated mutations (kill XP, loot, AI choices, boss credit, AI settlement) never wait. They are flushed by the next write, normally within a few milliseconds, and a hard kill can lose that unflushed tail. Those are the same stable-ID operations a restart replays from the encounter checkpoint. A kill can never leave a torn file: the replace is atomic and the envelope hash is verified on load.

**Receipt retention.** A receipt is keyed by owner and operation ID. It stores the payload hash, the result JSON, and new metadata: character, run, sequence, kind and pinned. Receipts from older saves are attributed on load from their stored result. Per character, from newest to oldest:

1. The newest 8 receipts keep their full result, so a client retry gets the original reply.
2. Older receipts of the character's current active run are compacted to hash-only. A restart replays enemy, boss, practice and choice operations by stable ID and must not grant them twice. A replay of a compacted receipt returns the current character view.
3. The character's creation receipt is also kept hash-only, so a retried creation does not answer `character-exists`. Its server-side siblings (`starter-equipment`, `starter-equip`) are not pinned. A very late retry replays the creation and re-runs those two operations. That is harmless in town, but during a run they reject with `career-change-during-run`.
4. All other receipts are removed.

Settlement replay does not depend on receipts. The first load of an old save writes a one-time `careers.json.pre-receipt-retention` copy.

**Lock-file users.** Only the authority opens a live save. The offline seed fixture (`Reimagined.JobQuests.Checks seed`) and the Python fixtures that edit `careers.json` now do so while the authority is stopped: tests/verify_job_quest_http.py, verify_dungeon_weapon_http.py and verify_story_battle_http.py stop it, seed, then restart it. Seeding or editing a save while its authority runs is no longer supported: the seed fixture fails on the lock, and a direct file edit is set aside as `.foreign-*` and not loaded. The tools/engine_route scripts `check_aetherial_step`, `check_collection_windows`, `check_creation_identities` and `check_bard_song` already edit between `serve` blocks.

**Authority gate and tick.**
- Requests wait for the gate with `SemaphoreSlim.WaitAsync`, so no pool thread blocks on it.
- The 60 Hz loop runs on a dedicated above-normal thread. Due times are anchored to a `Stopwatch` origin, so there is no drift. It sleeps on a high-resolution waitable timer and does not spin. It catches up at most 6 late ticks, then resumes the schedule.
- The old `PeriodicTimer(1/60 s)` truncated the period to 16 ms, which explains the measured 62.5 ticks/s: 1000/16 = 62.5.
- `TickParty` and `move` use `CombatWorld.Tick` instead of building a full snapshot just to read the tick. That leaves one snapshot per party per tick. The snapshot contract is unchanged.
- `State` reads the character and its latest settlement in one store read.
- The server uses workstation concurrent GC (`ServerGarbageCollection=false`, `ConcurrentGarbageCollection=true`); the published runtimeconfig has `System.GC.Server: false`.
- Every slow tick (woke more than 250 ms late, or more than 100 ms in the gate wait or the work) logs a warning with GC pause, collection counts and thread-pool state. A one-minute `Tick health` line reports the achieved rate.

### Measured effect and the 13–14 s pause (2026-12-04, client-less, port 17431)

These are `tools/perf/Run-ServerLoad.ps1` captures. They use the Godot cadence: state at 5 Hz, move at 10 Hz, one THM in Toto-Rak with three companions. Summaries come from `tools/perf/load_stats.py`. Ticks/s is the slope of the reply `serverTick` over time.

| Capture | median / P95 / P99 / max ms | ticks/s (worst 1 s) |
| --- | --- | --- |
| load-move (before, fresh save) | 13.3 / 27.6 / 94.0 / 217 | 61.35 (47.8) |
| load-move-seeded (before, copy of 573 KB real save) | 38.3 / 221.6 / 554.3 / 685 | 53.6 (4.0) |
| load-move-after | 11.2 / 14.5 / 15.8 / 69 | 60.00 (58.7) |
| load-move-seeded-after | 11.4 / 13.8 / 14.9 / 66 | 60.00 (58.7) |
| soak-cycle-after: 360 s, 13 runs, ≥116 observed kills, 5306 requests | 11.1 / 13.1 / 14.6 / 70 | 60.00 (58.6) |
| hog64-before-servergc: old build, 64 busy processes on 32 logical CPUs | 44.2 / 956 / 2181 / 2661 | 37.2 (1.9) |
| hog64-after: new build, same 64 busy processes | 11.3 / 127 / 151 / 164 | 59.93 (51.6) |
| hog64-after-servergc: new build forced to Server GC, same 64 busy processes | 15.9 / 145 / 254 / 259 | 59.99 (45.9) |
| load-move-final: final build (after the detached-read and lock-retry fixes) | 1.7 / 12.0 / 12.5 / 67 | 60.00 (58.7) |
| load-move-seeded-final: final build, copy of the real save | 1.8 / 11.8 / 29.7 / 195 | 60.00 (49.9) |
| hog64-final: final build, 64 busy processes | 21.8 / 138 / 187 / 251 | 59.88 (38.6) |
| soak-cycle-final: final build, 360 s, 13 runs, ≥124 observed kills, 5307 requests | 1.8 / 12.0 / 13.3 / 58 | 60.00 (58.6) |

The `*-after` rows were measured on an intermediate build; the `*-final` rows are the build that passed all checks. The median falling from about 11 ms to about 1.8 ms is not a server change: the server's own "Request finished" times for POST requests are sub-millisecond in both load-move-after and load-move-final (median 0.71 vs 0.60 ms). The difference is on the loopback/client side and depends on machine load from other work at the time. In load-move-seeded-final, one burst at 37 s (state 195 ms, move 136 ms) and a worst second of 49.9 ticks logged no slow-tick warning (thresholds 250 ms late / 100 ms gate or work); its cause was not identified. No `*-final` server log contains a slow-tick warning.

During soak-cycle-final the server logged `Tick health` every minute: 60.00 ticks/s; after the first minute max late ≤1.0 ms, max gate wait ≤0.7 ms, max tick 3.1–8.7 ms, 13–15 ms GC pause per minute, 6–7 pool threads. During the earlier soak the server logged `Tick health` every minute: 60.00 ticks/s, max tick 3.5–19 ms, max gate wait ≤1 ms after the first minute, about 15–27 ms of GC pause per minute, 6–8 pool threads, working set about 120 MB. On a copy of the real save, the first load moved receipts from 118 to 33 and the file from 573 KB to 179 KB; careers, runs and settlements were unchanged.

**What the logs show about the 13–14 s pause**
- In run4 one `move` command spent 14 073 ms between "Executing endpoint" and "Writing value". No other request started in that time.
- The sampler (`run4-hidden.server-samples.csv`) shows server CPU +0.07 s and server threads flat at 52 during that window. In the same window the **Godot** process went from 53 to 84 threads and from 17 to 420 CPU-seconds. That is every one of the 32 logical CPUs, and the sampler itself skipped 11 s. The thread dump during the stall showed `Ready=2`, meaning runnable server threads were not being scheduled.
- run2 shows the same pattern several times: Godot +300 to +650 CPU-seconds per 10–20 s sample while the server gets +0.0 to 0.3 s. There, server threads did grow from 52 to 103 under Server GC: per-core GC threads plus pool injection while handlers blocked on `lock(gate)`.
- run1 has 146 requests of more than 1 s, up to 73 s each.
- run3 and run5 had no such Godot CPU burst (Godot peaked at 55–56 threads) and no stall. So run5's clean result does not by itself show that workstation GC was the fix.
- The client in use then (`work/rollback/2026-12-04-pre-fullmap/src/Reimagined.Client/Authority.gd`) created a new `HTTPRequest` with `use_threads = true` and an 8 s timeout for every call. The current client uses three fixed lanes without threads.

**Proven**
- The pause coincides with the client saturating all cores, and the server was not running then rather than waiting on its own I/O. The sampler shows file sizes unchanged and no write bytes.
- Before this change, the server degraded catastrophically under CPU saturation: 2.7 s replies and a worst second of 1.9 ticks with 64 busy processes.
- After this change, the same saturation gives a 164 ms maximum and 59.9 ticks/s, even with Server GC forced back on. The improvement comes from the combination of three server changes, which were not measured separately:
  - no save I/O under the gate;
  - the tick loop on its own above-normal thread instead of the pool;
  - requests waiting asynchronously, so no pool threads are parked.

  Workstation GC alone is not the measured cause. Each saturation result is a single 45 s sample.

**Suspected, not proven**
- The 13–14 s length most likely comes from the old client: each in-flight request held its own busy-polling HTTPRequest thread, and requests piled up whenever a reply was slow, for example a 0.3–0.7 s kill stall with the real save or a dungeon load. That kept every core busy until the 8 s timeouts and the main-thread load drained.
- This feedback loop was not reproduced without Godot. Busy processes alone produced at most a 2.7 s stall on the old build.
- The rendered client run after these changes is still owed. The server log now records any late tick with GC and pool state, so a recurrence can be attributed from that log alone.

**Not verified here**
- Rendered/Godot runs.
- Multi-hour soak.
- Large numbers of concurrent players.
- Growth of run and settlement history, which is still unbounded.
- tools/Check-Client.ps1 starts `src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll`, while tools/Start-LocalGame.ps1 rebuilds into `state/local-runtime/server`. Check-Client measures whatever was last built into bin/Release, and it does not build it itself. That directory was rebuilt from this change on 2026-12-04.

### Persistence verification (2026-12-04)

- Final build: Runs.Checks 37/37 (adds a DetachedReads check: values returned by `Read` cannot alias live state), Domain.Checks 19/19, Server.Checks 18/18 (63 s, `REIMAGINED_SAVE_VERIFY=1`). Additional HTTP verifications passed: verify_bard_lesson, verify_bard_promotion, verify_trial_enemy_names. verify_field_hordes_http (`KeyError: 'id'` on `fieldRoutes`) and verify_polyglot_http (`('both-two', ['quarry-ridgeback'], 2)`) fail identically on the pre-change baseline build, so they are pre-existing and not caused by this change.
- Earlier run: Runs.Checks 36/36 passed, including five new Deferred-mode checks in tests/Reimagined.Runs.Checks/PersistenceChecks.cs:
  - Failed operations leave memory and disk unchanged, including a loot update that throws mid-loop.
  - Crash safety: a child process writes continuously and is killed 20 times, 16 of them mid-write with its temp file present (latest run). Every file loaded with a valid checksum, and the surviving career XP was never less than the last operation acknowledged as durable.
  - After the final kill, re-applying the last acknowledged operations granted nothing twice.
  - Restart replay of full, hash-only and conflicting receipts.
  - The owner lock rejects a second store.
  - Migration of a copy of the real save. The real file's hash was checked unchanged.
- Server.Checks: 18/18 (61 s) with `REIMAGINED_SAVE_VERIFY=1`, which compares the persisted image with a full serialisation after every commit and rollback.
- Combat.Checks: 83/83. JobQuests.Checks: passed.
- HTTP verifications against the new build passed, the same set as the pre-change baseline: verify_job_quest_http, verify_dungeon_weapon_http and verify_story_battle_http (these three now seed with the authority stopped), verify_companion_roles_field and verify_eight_party_http.
- evidence/client/full-run.json remains `passed=false` for an unrelated enemy-audio assertion.


## Territory location and original collision (2026-12-04)

One movement rule for the authority: original baked collision (`state/conversion-cache/territories/<bg>/collision/collision.rcol`, from tools/territory/bake_collision.py) moved by the shared `Reimagined.Geometry.CharacterMover` (radius 0.4 m, step 0.5 m, slope 50°, wall slide, ground follow, ledge drop). Town walking and combat both use it. Packs load once at startup (w1t1, w1t2, f1r1; 40–100 ms each) and are shared read-only by every party and town occupant. There was no written integration plan at the end of the Collision section of docs/territory-pipeline.md; this section and the delivery list it was built from are the plan.

### Coordinate frames

- **World frame**: FFXIV world metres, Y up, exactly as the bg/collision files. Every town position (`territory.*`) is in this frame. Facing is `atan2(x, z)` radians of the walking direction (0 = +Z, π/2 = +X).
- **Combat frame**: unchanged local metres per route. `CombatPoint` gained an additive `y` (feet height in the same local frame). Ranges, reach and areas stay planar (`Distance`); `Distance3D` exists for future use. Flat arenas report `y = 0`.
- **Toto-Rak binding**: `totorak.study` (the default route) is bound to f1r1 with world = local + (224, −39.29175, −144), no rotation. The offset is the client's `map_center` for the default Toto-Rak scene (Main.gd places the native scene at native − map_center). `/api/adventure` route views carry `collision: {territoryId: 1039, bgName: "f1r1", origin: {x,z,y}, frame: "local + origin = FFXIV world metres (Y up); no rotation"}`; routes without a binding carry `collision: null` and keep their flat arena bounds.
- **Ul'dah SafeTown district**: world = local + centre (−47, 4, −141), facing 1 (identity), read from `state/conversion-cache/towns/uldah/district.json`. That file carries only centre and facing; the spawn local (0,0,5) and the station points are the SafeTown.gd constants (`SPAWN`, station positions, `INTERACTION_RANGE` 2.5), mapped through that frame. The spawn lands at world (−47, 4, −136), verified standable and connected to every 130 exit.

### Command: `town-move`

`{requestId, characterId, kind: "town-move", args: {x, z}}`. `x, z` is a world-frame XZ direction, each clamped to [−1, 1]; the vector is normalised when longer than 1 (a shorter vector walks slower). The input expires after 24 ticks (0.4 s, same as `field-move`); the client re-sends while a key is held and sends `{x:0, z:0}` to stop. Speed is `CombatWorld.OnFootSpeed` = 4.5 m/s (the combat on-foot speed; the current client walks the old SafeTown at 4.0 m/s locally and the field at 3.7 m/s — the field is not converted yet). Reply `accepted:false, reason:"not-in-town-territory"` when the character is in a party/run, in the field, or has no served home town (since 2026-12-05 Limsa and Gridania births get their own served town, see "Data-driven territories and travel"). The command name starts with `town-` so it never enters the `field-` routing. Existing `move` (combat) and every field command are unchanged.

### Snapshot: `state.territory`

Present when the character has no run and no field presence and its home city (or saved location) has a served town or indoor map; otherwise `null`. All other state fields are unchanged.

```
territory: {
  territoryId: 130 | 131, bg: "bg/ffxiv/wil_w1/twn/w1t1", bgName: "w1t1", frame: "ffxiv-world-metres-y-up",
  speed: 4.5,
  self:   {id, name, jobId, weapon, x, y, z, facing, moving, appearance, equipment, wornAppearances},
  people: [same shape: other characters standing in the same territory],
  exits:  [{instanceId, destinationTerritoryId, destinationName, action: "transfer"|"field"|"unavailable", fieldZoneId,
            centre: {x,y,z}, distance (planar metres), inside, status}],
  nearestExit, occupiedExit,                      // copies of exits[] entries or null
  stations: [{id: "quest"|"guild"|"gear"|"route"|"aetheryte", position: {x,y,z}, range, inRange,
              npcId, instanceId, name, title, yaw, functions, source}],   // 130 only; original placements (2026-12-05)
  npcs: [{id, instanceId, name, title, x, y, z, yaw, functions, layerClass, levelRow, distance}],   // original placements within 40 m, nearest 32
  aethernet: [{aetheryteId, name, markerInstanceId, popRangeId, position, range, inRange, distance}], // 130: crystal 9, shards 33, 34
  district: {cityId: "uldah", centre: {x,y,z}, facing: 1, source} | null,
  inputUntil, snapshotTick, loadingUntil, loading
}
```

Positions are rounded to 1 mm, facing to 1e-4 rad. `self.y` is the ground height the server stands the character on.

### Exits (ExitRange) and transfers

Exits come from `scene/markers.json`: each ExitRange is a trigger volume (unit cube or cylinder times the instance matrix, row-vector layout as System.Numerics) with its destination territory, destination PopRange and the return PopRange in its own territory. A character is inside when its waist (feet + 0.9 m) is inside the volume. Only an outside → inside transition triggers, so arriving on a PopRange that overlaps an exit never bounces.

| Action | Meaning |
| --- | --- |
| `transfer` | Destination is baked (130 ↔ 131). The server moves the character to the paired destination PopRange (grounded), takes the PopRange facing, stops input and persists. |
| `field` | Destination is a field zone in config/travel/fields.json (130 exit 2377075 → 140). The server performs exactly the existing `field-enter` rule (same city/MSQ checks, same field state); the town position becomes the exit's return PopRange (2377077), where the character reappears after leaving the field. A refusal leaves the character in place with `status` set on that exit. The current client's SafeTown gate and route-station `field-enter` paths are unchanged. |
| `unavailable` | Destination not baked and not a field zone (130 exit 2377056 → 141). Nothing happens; `status: "destination-not-built"`. |

### Persistence

`Career.townLocation = {territoryId, x, y, z, facing}` (world frame). Saved when the character stops, every 10 s while walking, before any other command is executed (so `enter` or `field-enter` mid-walk keeps the walked position), on transfer/field entry, on leaving town (run, field, stream release, 60 s idle) and on host shutdown. These saves bypass operation receipts (`SaveStore.UpdateUntracked`) and use the same deferred writer; a hard kill loses at most the walk since the last save. On load the saved point is used only when it is in the character's home city territories and still standable; otherwise the SafeTown spawn is used.

### Position-dependent town features

| Feature (SafeTown-era) | Mapping now |
| --- | --- |
| Quest giver, gear vendor, route board, aetheryte (SafeTown.gd stations, 2.5 m interaction range) | **Replaced 2026-12-05 by original placements** (`TownPresence.UldahStations`, data/territories/npcs/w1t1.json): quest = 莫莫蒂 1001353 (4 m from the customer side of the Quicksand counter; nearest reachable floor 1.77 m in front), guild = 帕帕斯 1001310, gear = 勞力士 1004417, route = 米米古恩 1001978 (2.5 m each), aetheryte = the plaza crystal (row 9, 8 m: its PopRange is 6.6 m from the marker). Exposed as `stations` with `inRange` by planar distance; menus remain client-driven and are not gated on `inRange` by the server. Details: [territory-npcs.md](territory-npcs.md#applied-in-the-server-2026-12-05-engineering-evidence). |
| Fast travel in town | `town-aethernet {aetheryteId}`: within range of the crystal (8 m) or a shard (4 m), move to the destination's original PopRange; every point of the served town is usable without attuning. Refusals: `aethernet-not-in-range`, `aethernet-unknown-destination`, `aethernet-same-point`, `town-loading`. |
| SafeTown gate → `field-enter {zoneId: 140}` | Unchanged; the 130 exit 2377075 now gives the same entry server-side. |
| Route station `field-enter` for other cities' zones (after MSQ 65781) | Unchanged. |
| Dungeon `enter`, quest, equip, job commands | Not position-gated (unchanged). |
| SafeTown-era config (`district.json`, station points) | Kept; it now feeds the world mapping. |

### Combat on original collision

`ICombatGeometry3D` (`TryGround`, `Move`, `TryFindPath`) is implemented by `PcbCombatGeometry` over a shared `TerritoryCollision`. When a route has a binding, CombatWorld uses it for player movement (slide, steps, ground Y), enemy pursuit, knockback, spawns (grounded) and line of sight (chest height 1.4 m, the pack's sight-blocking bit). AI companions and pursuing enemies walk straight while a 6 m probe walk is clear and otherwise follow an A* route on the derived walk graph (`PcbDerivedWalkGraph`, 0.5 m cells, flooded within 45 m of the route's placements in the background at startup, about 0.3–2 s). Routes are cached per agent and re-checked every 10–14 ticks; a failed search backs off 60 ticks. Until the graph is ready AI movement falls back to straight moves with slide. An agent that makes no progress for 6 steering ticks sidesteps for 8 ticks (alternating sides) and then follows the graph route for 2 s instead of the straight probe (see snags below). Every placement of a bound route is validated at startup; a route with an invalid placement is logged and keeps open geometry. Legacy flat arenas (`ArenaBounds`) now slide along a bound on diagonal input (per-axis retry); other `ICombatGeometry` implementations are unchanged.

Measured (headless, this machine, two runs): a 4-player Toto-Rak party (four AUTO actors, stage-one boss plus a pursuing add) costs 0.010–0.028 ms mean, 0.036–0.145 ms p99, 0.13–0.38 ms max per 60 Hz tick with the pack (open geometry 0.006–0.007 ms mean). The worst single A* search on the f1r1 graph (77 sampled goals) is 0.12 ms; an off-graph goal fails in 0.01 ms. See `territoryMeasurements` in evidence/combat-checks-v31.json.

Known limits: Toto-Rak boss doors are not modelled (open arena edges were already walkable). (Superseded 2026-12-05 by the mover snag fix below; the text that follows records the earlier state.) The walk graph validated edges with the mover's 0.2 m substeps, but play moves 0.02–0.075 m per tick, so a steep sliver a few centimetres wide could dead-stop the per-tick mover on a graph edge (Geometry.Checks walked at speed/30 and did not see this). On f1r1 160 of 57,549 graph edges snag at per-tick steps; with the sidestep an AUTO marauder starting on each snagged edge reached a target 5 m along it in 93 of 107 trials (14 unresolved, listed in the evidence, mostly at raised root/lip edges around local (−9, 13), (6, 13), (−35, 3)). A player walking that exact line also stops and must steer around. In 130 one snag is recorded at (−17.46, 8.01, −111.28) on the route to exit 2377068. A finer edge validation in the Geometry flood is the real fix. Nothing here is rendered-client evidence; the current client still moves locally in town until the client step uses `state.territory`.

## Seamless open field: Western Thanalan 140 (2026-12-05)

Scope (V3.1 amendment): a private single-player game. One human plus AI companions; there is no per-human interest management, joining or multi-human sync. Combat happens where the monster stands; there is no arena hand-off, no snapping and no confirmation to start or end a field fight. Dungeons, trials and story battles stay instanced. Auto-casting is the default (`Career.AutoBattle`, default true, remembered).

### Architecture and why

- **One authoritative field session per character per territory** (`src/Reimagined.Server/FieldWorld.cs`, `FieldWorlds`). It holds one long-lived `CombatWorld` built on `PcbCombatGeometry` over the w1f1 pack (origin 0: combat frame = FFXIV world metres) with `RegionalWalkGraphs` for AI routes. The human and the AI companions are actors in that world for the whole visit. **The world's enemy set is exactly the engaged monsters**: a monster is added (`CombatWorld.AddEnemy`, new partial `CombatWorld.Territory.cs`) when it aggroes or is targeted, and removed on kill, leash or wipe. Everything else lives in the session's own monster layer (idle, roaming, returning, dead). Why: CombatWorld's auto-casting, AI movement, enmity, telegraphs and rewards are reused unchanged, while 384 ambient placements cost only a cheap per-tick state machine. The session is not a `Party`, so the existing party tick never touches it; `AuthorityHost` ticks `fields.Tick` in its own try/catch.
- **Field run** (`RunMode.Field`, `RunService.EnterFieldRun/EndFieldRun`): the Roguelike build and draft rules apply (drafts are offered per level as in a run), but career XP is credited immediately per kill (`CreditFieldCareerExperience`) and never accumulated for a settlement. Leaving ends the run without a Settlement record. Town and career operations that do not change identity (equip, quests, attunement, appearance, `SaveTownLocation`) are allowed during a field run (`RequireOutsideRunOrField`); job selection and `enter` (dungeons, trials) leave the field first.
- **Regional walk graphs**: the 642,000+ m² w1f1 flood exceeds the 3,000,000-node cap, so AI routing uses 32 m tiles each flooded 56 m around its centre on one background worker, LRU of 24 (`PcbCombatGeometry.cs`, `RegionalWalkGraphs`). The first route request in a tile seeds its flood; a flood under 64 nodes (an isolated ledge or prop) is discarded and re-seeded from a later requester. Since 2026-12-05 (`regional-graph-seeds-v2`) a tile may hold up to 4 floods: a requester gets only a graph that contains it (node within 1.5 m, the same test as the path start), and a requester outside every graph of its tile seeds another flood (one build at a time per tile, none within 2 m of an earlier kept seed; a discarded seed is dropped, so it neither counts toward the 4 nor blocks a later requester after the backoff); before, a small closed pocket that seeded first (QB18's old start, 116 nodes) left everyone else in the tile without routes. Until a tile is ready AI falls back to straight moves with slide.
- **Activation**: a 32 m spatial hash; placements within 60 m of the player are simulated (respawn, roam, aggro); within 70 m they are visible in the snapshot. Engaged monsters are always simulated.

### Entry, exits and persistence

- Walking into Ul'dah ExitRange 2377075 (`TownPresence`, action `territory`) enters 140 at the paired PopRange 2371472, grounded with a ring search (`FieldTerritory.Stand`). The legacy `field-enter {zoneId:140}` route-board command is unchanged; `territory-enter {territoryId:140}` enters at the same arrival PopRange from anywhere outside a run/party.
- In 140, ExitRange 2369965 → 130 PopRange 2377077 (transfer back to town presence). 2376981 → 141 now transfers into the 141 field world (Central Thanalan, checked both ways 140 ↔ 141 → 130 in `field_141_central_thanalan_exits_both_ways_140_141_130`); 4389283 → 341 still reports `status: "destination-not-built"`. An exit while in combat reports `status: "in-combat"`.
- `Career.townLocation` holds the field position (`territoryId: 140`). It is saved when the player stops, every 10 s while moving, on exit, on idle suspend (60 s without commands, out of combat) and at host shutdown. After a host restart the active field run is adopted (same run id) and the player reappears at the saved point; when that point is not standable, the arrival PopRange is used.
- All 33 PopRanges are grounded at load (wider vertical search: 3 m above, 30 m below); none lacks a floor.

### Commands (`POST /api/commands` and WebSocket, same envelope)

| Command | Args | Effect |
| --- | --- | --- |
| `territory-move` (aliases `move`, `field-move`, `town-move`) | `{x, z, y?}` | World-frame XZ direction, clamped to [−1, 1]; expires after 24 ticks. On foot through CombatWorld (4.5 m/s, casting at 45%); mounted on the shared mover at 6.0 + 1.5 × ground-speed tier m/s; `y` ∈ [−1, 1] climbs/descends while flying. |
| `territory-target` (alias `target`) | `{targetId}` or `{targetId: null}` | Selects a visible monster within 30 m. An idle monster is engaged immediately when auto-battle is on (dismounts first; refused while flying). With auto-battle off the monster is only selected (`selected-idle`); a manual `ability` on it starts the fight. |
| `territory-engage` (alias `field-engage`) | `{targetId?}` | Engages the given or nearest idle monster within 30 m. |
| `ability` | `{abilityId, targetId?, x?, z?}` | Manual cast; engages an idle target first. |
| `territory-auto` (aliases `autocast`, `field-auto`) | `{enabled}` | Auto-battle on/off (remembered in the career). |
| `burst` | `{policy}` | Unchanged. |
| `territory-companions` | `{enabled}` | Companions on/off (remembered in `Career.fieldCompanions`, default on). |
| `territory-mount` / `territory-dismount` (aliases `field-mount`/`field-dismount`) | `{mountId?}` | 1 s summon (TC Action 4 Cast100ms 10). Refused in combat. |
| `jump` | `{automaticTakeoff?}` | On foot: the combat jump. Mounted on a flying mount with the territory's aether currents: take off. |
| `territory-leave` (alias `field-leave`) | `{}` | Leave to 130 PopRange 2377077 (refused in combat). |
| `field-hunt`, `field-board`, `field-boarding` | | Refused (`field-unavailable` / `solo-field`) while in the field world. |

### Snapshot: `state.world` (`FieldWorldView`), with `state.mode = "field"`

```
world: {
  territoryId: 140, bg, bgName: "w1f1", frame: "ffxiv-world-metres-y-up", serverTick, combatTick,
  self: {id, name, jobId, x, y, z, facing, moving, movement: "foot"|"mount"|"flight", mountId, mountCallCompletesAt,
         altitude, health, maxHealth, down, speed, inputUntil, autoBattle, companions, aggroImmuneUntil, jump, loadingUntil, loading,
         mountCall: {characterId, mountId, startedAt, completesAt, riders: [player id, companion ids]} | null},
  companions: [{id, name, jobId, x, y, z, facing, health, maxHealth, riding, fighting, mountId}],   // mountId: companion-mount-v1 = the leader's mount, 0 on foot
  monsters:   [{id: "m140.<Level instance id>", bNpcNameId, name (TC BNpcName verbatim), level, bNpcBaseId,
                modelPath, variant, modelScale, x, y, z, facing, state: "idle"|"roaming"|"engaged"|"returning",
                moving, health, maxHealth, aggro: "passive"|"vision"|"hearing", targetId, generation}],
  exits: [as state.territory.exits], occupiedExit,
  music: {situation (BGMSituation id), rangeId, inCombat, zoneInOnly},
  inCombat, recentKills: [{tick, monsterId, bNpcNameId, name, level, territoryId, generation}],
  counts: {placements, alive, active, engaged, visible}, interestRadius: 70, status,
  npcs: [{id, instanceId, name, title, x, y, z, yaw, functions, layerClass, levelRow, distance}]   // original EventNPCs within 40 m (2026-12-05)
}
```

`state.combat` is the session's CombatSnapshot (actors, engaged enemies, areas, telegraphs; events trimmed to the last 48) and `state.members` the human and companions. Ids are stable per placement; `generation` increments on each respawn. Only monsters within 70 m are listed.

Music: the highest-priority MapRangeBGM range containing the waist (15 ranges from markers.json), otherwise the territory's base situation; `inCombat` lets the client switch to its battle track.

### Monsters

- **Placement**: 384 ambient placements of `scene/spawns.json` (Level instance ids, positions, facing, the group's level range, popInterval, wander). Level = the group's lower bound (the placement level is not otherwise stated). Roaming: random points within the group's wander range (6 m), roam speed 1.6 m/s, on the shared mover. Respawn after popInterval seconds (generation + 1).
- **Names**: BNpcName id and name verbatim from the installed TC sheet via the spawn extraction; BNpcBase, ModelChara path, variant and scale come from the same row and are recorded separately.
- **Aggro**: passive monsters never aggro. Vision: sight range (BNpcBase sense 1 range), a 75° cone in front, line of sight at 1.4 m. Hearing: hearing range (sense 2) all around. Both shrink by `1 − gap/10` when the player's permanent level exceeds the monster's and are zero at a 10-level gap. Mounted, flying, downed or recently revived (10 s) players are not noticed. Companions join every engaged monster's enmity list (they assist with the same auto-casting).
- **Leash**: a monster disengages when it is drawn beyond its territory range (40 m) from home, or when the player is more than territory range + 10 m from its home; it walks home at chase speed and resets to full health.
- **Wipe and rest**: when the whole party is down every monster disengages; the player revives in place after 5 s with 10 s aggro immunity. After 3 s out of combat the party is restored to full.
- **Stats (`field-level-baseline-v1`)**: reviewed definitions are reused where they exist: the `config/travel/field-hunts.json` field-hunt definitions for BNpcName 49 (ladybug) and 262 (chipmunk): 95 HP, `field-nip`, variant 2, scale 2.0. Every other placement uses the level baseline anchored on those reviewed level-1 values: HP = round(95 × (1 + 0.45 (L − 1))), one circle attack `field-strike` (radius 1.85 m, 1.8 s telegraph, 3 s recovery) of round(12 + 6.625 (L − 1)) damage, run XP 32, career XP 40 (the existing per-enemy constant), chase 3.0 m/s, melee reach 1.15 m. This is project balance, not original data.
- **Rewards**: paid once per kill through the existing reward path (`AwardRunExperience` with receipt key `field-enemy-<runId>-<sessionNonce>-<monsterId>-<generation>`; loot by BNpcName drop table; AI companions auto-pick drafts by their build). The kill event carries BNpcName id, name, level, territory and generation. Rewards never block movement.
- **2026-12-05 spawn tables (engineering evidence only, not seen in the client)**: the server reads `state/conversion-cache/territories/<bg>/spawns/spawns.json` (not `scene/`). Ambient placements / distinct BNpcName: f1f1 (148) 631/33, f1f2 (152) 446/54, f1f3 (153) 387/31, f1f4 (154) 437/30, s1f1 (134) 369/18, s1f2 (135) 390/20, s1f3 (137) 235/24, s1f4 (138) 360/51, w1f1 (140) 384/33, w1f2 (141) 627/20 (new today), w1f3 (145) 367/25. Placement source for all: Sapphire data/bnpcs/<bg>/<bg>.json at the pinned commit 620aed1 (reference-derived); names/identity from the TC sheets. Regenerate with `py -3 tools/territory/build_spawns.py <territoryType> --no-download`; check with `py -3 tools/job_audit/check_enemy_names.py` (1323 names, 0 issues; FATE/quest groups whose BNpcName row has no TC text are listed under `nonAmbientUnnamedGroupsNotSpawned` in the report and are not spawned). The floor check leaves some placements without standable floor (w1f2: 6 of 679 points); FieldWorld skips those and records an issue. Only w1f1 (140) has been exercised by the field server and client so far.

### Movement

- On foot: CombatWorld movement on the w1f1 pack (`CharacterMover`).
- Mounted: the same mover at 6.0 + 1.5 × `groundSpeedTier` m/s (config/travel/mounts.json); companions ride along at their formation slots.
- Flight (flying mount and the territory's aether currents, the existing `FieldFlight` rules): 9 m/s horizontal, 5 m/s vertical, altitude 0–12 m above the ground below; terrain more than 2 m above the flight height blocks; clamped to the pack bounds.
- Companions follow at formation slots (2.5 m behind, spread sideways); they are placed directly while the player rides or when more than 25 m behind; in combat they switch to AutoPilot.
- **Hold rule `field-companion-hold-v1`** (project balance, FieldWorld.cs): in a field fight the companions stay out (auto-casting off) until the player's first damaging hit on an engaged monster, a party member falls below 70 % HP, or 10 s pass; then they open with AutoPilot and auto-casting. The opening reason is recorded (`player-hit`, `player-hurt`, `companion-hurt`, `hold-timeout`, `rule-off`). Why: before the rule level-synced companions one-shot ambient monsters before the player could act. A party fight with no player cast still ends (timeout or hurt), measured in FieldChecks.
- **Geometry fixes found by the story walk** (Combat `PcbCombatGeometry`): `CanStand` also accepts a point the shared mover can stand on (an overhang above 65865's 光蚊群 placement rejected the enemy), and `Move` re-grounds only when neither the centre sample nor the mover's support ring holds the foot (the player froze at 141 (123.53, 11.38, 251.54)).
- **Support-ring re-grounding (2026-12-05):** `PcbCombatGeometry.Move` re-grounds feet that no centre floor holds with `TryGround`, then with `Mover.TrySnapToGround` (centre, else the 8-point support ring, the mover's one standing rule). Before, a body held only by the ring (140 at 251.11, 53.36, 108.61) was frozen and the chain walk stalled there for good (66159). Check `story_combat_geometry_moves_a_body_held_only_by_the_support_ring`.
- **Engage failures**: if `AddEnemy` rejects a monster (ArgumentException) the failure is recorded in `EngageFailures` and the monster stays idle instead of aborting the tick.

### Fate of legacy features

| Legacy feature | Now |
| --- | --- |
| `field-enter` hunting grounds (FieldTravel, three fixed contact points) | Kept for zones other than 140 and as the route-board path. In 140 the ambient monsters at their original placements replace the three contact points. |
| `field-hunt` (instanced arena hand-off with snapping) | Refused inside the field world; the monsters are fought in place. The legacy instanced hunts remain reachable through `field-enter` outside 140. |
| Field hunt definitions `field-hunt.140.*` | Reused as the reviewed stat definitions of BNpcName 49 and 262. |
| Horde (`field-horde`) | Still instanced; started from the field world it ends the field visit, runs the horde and settling returns to the field world at the same position (HTTP check: location `dungeon`, cleared in 28 s, back in 140 at the saved point). `field-horde-teleport` unchanged. |
| Job trials and dungeons (`enter`) | Instanced; they end the field run first and are expected to settle back the same way as hordes (shared path; only the horde case is checked, `enter` from the field is not). |
| `field-attune` (aether currents) | Reads the field-world position: on foot, out of combat, within 3 m (3D) of the ground current. ARR 140 has no positioned ground currents, so it is refused there (`field-attune-in-field`, HTTP check). |
| Class/job quest practice | The player's own effective hits/heals in the field count toward active practice objectives (`FieldWorlds.PracticeListener` → `RunService.RecordPracticeHit`, same rule as instanced runs; one count per cast). |
| 148 practice field | Untouched. |
| Field boarding (`field-board`) | Refused (single player). |

### Mover snag fix (Geometry; port to the GDScript mover)

The per-tick snag (a walk-graph edge the mover dead-stops on at 0.02–0.075 m steps) is fixed in `CharacterMover` and `PcbDerivedWalkGraph`:

1. **Foot support ring** (`SupportRadius` 0.15 m): ground is sampled at the centre plus 8 points on a 0.15 m ring (`TryGetSupport`); the highest standable sample within the step height supports the foot. A sliver narrower than the ring no longer stops or drops the character.
2. **Low lips** (`LipHeight` 0.3 m): a rise up to 0.3 m is climbed without the `StepDepth` landing check (kerbs, roots, tile edges).
3. **Swept profile** (`ProfileSpacing` 0.05 m, `RaisedStripBlocks`): the ground between start and end is sampled every 5 cm; a raised strip thinner than `ThinStrip` 0.025 m is ignored, a real wall still blocks.
4. **Hover**: when a downward step's push away from a face fails, the foot keeps its old height for that step instead of stopping.
5. **Diagnostics**: `StepFailure` enum and `ProbeSubstep` report why a step failed.
6. **Walk graph**: each flood edge is also walked at the play step sizes `PlayValidationSteps` = 0.075, 0.05, 0.02 m (`WalksInSteps`) before it is accepted. `Flood(..., validateSteps: [])` gives raw edges (used for gate reachability and client vector export).

Effect (edges snagging at 75 mm per tick): f1r1 148/56,629 → raw 10/57,075 → play-validated 0; w1t1 22/33,909 → raw 2/34,103 → 0. Play-validated graphs have 0 snags at the validated 75/50/20 mm steps; at mounted steps (100/125 mm, player-driven, never routed on the graph) 1 edge per region snags at 125 mm and those steps are held to the raw residual limit (≤ 0.03 %). Validation removes 22 of 57,075 nodes (f1r1) and 3 of 34,103 (w1t1). Gate reports (C# `--report`): exits reached unchanged (w1t1 7/7, w1t2 6/6), Level standable unchanged, walkable area w1t1 22,583 → 22,688 m², w1t2 25,504.5 → 25,745.5 m², f1r1 19,522 → 19,555.75 m². In w1t2 a 552 m² drop-only pit at y −14 (no Level points, not walkable out of) is no longer flood-reachable; two previously blocked areas that contain ENpc placements (228 m² and 67 m²) are now reachable. The ledge synthetic check now stops at 5 + SupportRadius (the ring supports the foot 0.15 m past the edge). f1t2 (baked by another job during this work): walkable area 45,914 → 41,382 m²; the loss is a 5,145 m² flat floor at y −16 under the −4…−6 m river banks (no Level points on it, reached before only by a 10 m drop); exits reached (4/5) and Level standability are unchanged. The f1f1 (293/300) and f1t2 (299/300) wall-crossing failures, the f1t1/f1t2 "route to exit" failures and the f1t1 NPC standability (201/229) are identical with the pre-change mover (checked with scratch builds of both). `tools/territory/check_collision.py` was not rerun (it rewrites the cached gate reports); the C# `--report` it wraps was run into scratch for w1t1, w1t2, f1r1, f1t1 and f1t2.

### Findings from the first rendered field run, and fixes (2026-12-05)

Source: client agent run `evidence/territories/w1f1/field-client-t6`, docs/client-v31.md "Seamless field 140".

1. **Mover dead stop on w1f1 slopes (fixed in `CharacterMover.Move`; port to the GDScript mover).** At (421.27, 93.82, 169.52) heading (−0.87, −0.49) a 0.075 m (and 0.1 m) substep failed with `DownPenetrates`: the stepped-down point touches a face, the push-away point also penetrates, and the "keep the level" fallback finds no support within ±0.05 m. 0.02 and 0.05 m steps pass. Change: when a substep is refused, `Move` no longer stops at once. It
   - retries the same displacement in two halves, recursively up to `FallbackDepth` = 3 times (0.075 → 0.0375 → 0.019 → 0.009 m; `Advance`);
   - then tries the larger, then the smaller axis component of the substep (each must be at least 20 % of it), each with one halving level (`SlideAxis`);
   - stops only if all of these fail. `MoveResult.Blocked` is true for any fallback.
   - **Second round (same day, after the full Geometry run):** a fallback piece is refused when it would drop off a ledge (`drop`) or rise more than a standable slope over its own length (`rise > length·tan(MaxSlopeDegrees) + 0.01 m`), so the fallback never climbs a lip or rail in tiny pieces and never slides off an edge. Walk-graph flooding (`PcbDerivedWalkGraph.Flood`, also `TerritoryCollision.BuildWalkGraph`) uses the strict rule (`MoveSettings.SubstepFallback = false`): with the fallback, the flood accepted edges a node-following walker could not replay, and the w1f3 scripted walk to exit 153 failed (A/B: fails with the fallback in the flood, passes without; passes again after this change). Settings for the port: `SubstepFallback` (default true) and `SubstepSlide` (default true) on `MoveSettings`; `Reimagined.Geometry.Checks --real <gate-input.json> [--no-fallback] [--no-slide]` runs the real-data checks of one territory for A/B, and `FFXIV_WALK_TRACE=<file>` writes the walker's node positions.
   Result (scratch diagnostic on the real pack): the first point now advances 0.086 m per 0.075 m request and 200 ticks of free steering travel 15 m with 0 stuck ticks (before: 200 stuck ticks). The second point (422.25, 94.19, 168.56) heading (−0.99, 0.14) is a genuine obstacle: 0.5 m ahead the ground rises 0.85 m (94.02 → 94.89, above the 0.5 m step height, a rock about 0.4 m deep), so pushing straight into it slides only along it (0.003–0.015 m per tick), and every other heading moves freely. That is the collision rule, not a mover defect. At this round the 130 stair landing near (−48.2, 5.0, −144) still held the body on its 0.15 m support ring and then dropped about 1 m in one tick (later addressed by the continuous step-down below; the 1 m fall is now spread over 6 ticks at 75 mm).
   - **Continuous step-down (third round, 2026-12-05; port to the GDScript mover).** The 130 "stair landing" at (−48.2, 5.0, −144) is a 1 m vertical face (t62168/t62170, the 5.0 platform's north-east edge) beside the real stair, which is a 27° ramp running −x (continuous already: 0.039 m per 75 mm tick). Walking off the face, the instant rule held the body on the support ring 0.09–0.15 m past the edge, then dropped 1.001 m and pushed 0.31 m sideways in one tick (no grounded position exists between the ring's reach and the lower-level clearance of the face). Rule now (`MoveSettings.DescentSlope` = 2, `DescentMaxDrop` = 1.5 m; `TryDescend`, `TryLand`, `Settle`):
     - when a substep's ground lies more than `moved × DescentSlope` below the feet and at most `DescentMaxDrop` below, and the instant rule would land there (`TryLand`: push ≤ radius, floor within 0.1 m, no penetration), the feet go down only `moved × DescentSlope`; the rest follows in later substeps with the feet above the ground (`MoveResult.Grounded` false, now real);
     - the mid-air feet never go into a face: if the lowered body penetrates, it moves toward the landing point by at most `moved`, else it takes the lowest clear height (bisection, 8 steps) — beside a 1 m face it stays about 0.51 m below the top until the centre is a radius clear;
     - a drop is reported (`Dropped`) only on the substep that leaves support; mid-air substeps never report it (an actor left mid-air, e.g. by knockback, can still step);
     - a mid-air substep where the instant rule would hold the level takes a support at most `LipHeight` above the feet, else keeps the feet height if clear (narrow grooves);
     - drops deeper than `DescentMaxDrop`, landings the instant rule refuses, and `DescentSlope = 0` keep the instant rule; ramps up to 50° (tan 1.19 < 2) are untouched;
     - `Settle(feet, maxDescent)` continues a descent with no input (down ≤ maxDescent, sideways ≤ maxDescent / DescentSlope); a `Move` whose every substep is refused while mid-air settles in place by the requested share (so a body stopped against a rail at the foot of a ledge still lands); a zero-length `Move` returns the feet unchanged and reports `Grounded` truthfully.
     **On by default for every `CharacterMover` caller; `DescentSlope = 0` restores the instant rule exactly** (Geometry.Checks `--no-glide` reproduces the baseline snag and stair outputs line for line). `PcbDerivedWalkGraph.Flood` always uses `DescentSlope = 0` (node heights stay ground heights).
     **Server/combat/client follow-up required:**
     - `TownPresence.Tick` and `FieldWorld` mounted moves call `Move` only with input, accept a result only when XZ changed and persist `Feet` when movement stops, so a player who stops mid-descent hangs (and is saved) mid-air until the next move: up to 0.85 m above the floor on the 1 m landing (first mid-air tick), at most `DescentMaxDrop` − 0.15 = 1.35 m in general. They should call `Settle(feet, DescentSlope × step)` every tick while the last result had `Grounded == false` (not only when input stops) and accept Y-only changes.
     - `PcbCombatGeometry.Move` (on-foot field, dungeons, companions, monsters) re-grounds feet that are neither on a centre floor within ±0.05 m nor `CanStandAt` before each `Move`, so on that path a descent is spread over one tick only: on the landing face 0.150 m then 0.851 m with a 0.237 m push-out (before: 1.001 m + 0.31 m in one tick). Continuous descent there needs the re-grounding to keep feet whose last result was not grounded (Combat owner).
     - The GDScript port must follow (the client predictor now disagrees with the authority on every step-down steeper than 2 × step until ported); the exported client reference vectors (`--export-vectors`) were re-exported on 2026-12-05 with `grounded` per move and the descent settings (docs/client-v31.md "Server rules the client must port"); `--export-routes` was not rerun.
     Measured (Geometry.Checks `--stairs` → `evidence/territories/w1t1/stair-descent.json`, w1t1 pack, rule vs instant): landing face at 75/50/20/100/125 mm per tick, max per-tick descent 1.001 m → 0.150/0.100/0.040/0.200/0.250 m, max per-tick horizontal 0.310 → 0.091 m (75 mm), hold-then-drop ticks 1 → 0, 6 mid-air ticks at 75 mm, same floor (4.000); `Settle` from each of those 6 mid-air points lands within 9 calls; stepped flight near (−166.8, 14.7, 53.3) 0.449 → 0.150 m; 0.49 m box edge 0.490 → 0.150 m; ramp per-tick heights identical. Descending raw graph edges walked at 75 mm, edges with a tick descending more than 0.16 m: w1t1 1,538 → 1 of 54,422 (stalled 38 → 31), w1t2 2,376 → 116 (stalled 15 → 14), w1f1 51,581 → 17,988 (stalled 869 → 713; every remaining one drops 1.4 m or more, i.e. falls beyond `DescentMaxDrop`, which stay instant). Snag regions: play-validated 0 at 75/50/20 mm unchanged; raw f1r1 8/10/11/4/5 → 2/2/3/1/2, w1t1 1/1/2/1/1 → 0/0/1/0/1. `--real` on all 32 baked packs: identical PASS/FAIL lines with the rule on and off (w1t1/w1t2/w1f1/w1f3 identical to the pre-change baseline; the known wall/NPC/s1f5/s1fa failures unchanged). Combat.Checks 95/0 with the rule on (scratch project copy). Pre-existing, unchanged: the instant landing push carries the body across a 0.1 m rail 1.45 m tall 0.2–0.3 m past a 1 m ledge (synthetic case; the rule is never looser than the instant rule there). Engineering only; not seen in a rendered client.
2. **Engaged monsters attacking.** CombatWorld enemies report hits as `enemy-hit` events (not `damage`). Pursuing enemies (`PursuitSpeed` > 0) only start an attack once within `MeleeReach` (planar); a monster whose terrain step fails never gets in reach and never attacks, which matches the client log (spawned, defeated, removed only) and the slope dead stop above, since monster pursuit uses the same `TryStep`/mover. New check `field_engaged_monster_that_survives_attacks_the_party`: the player engages the nearest idle BNpcName 262 and BNpcName 49 placements without casting and requires an `enemy-hit` with damage on the player within 15 s (time to first hit recorded in the measurements).
3. **Town movement carried into the field.** The 1.8 m west offset equals 24 ticks × 0.075 m: a move sent before the transfer arrived after it and drove the new field session for its full 24-tick input window. The loading hold (4) drops every move while loading, and `territory-ready` clears the intent.
4. **Client loading hold.** After field entry, a field-to-field transfer, a restart resume, a town transfer (130 ↔ 131) or a new town presence, the character is not simulated as present until the client sends `territory-ready` (alias `client-ready`) or `LoadingHoldTicks` = 300 ticks (5 s) pass. While loading:
   - move commands are accepted but dropped (`result.status: "loading"`);
   - `territory-target`, `territory-engage`, `ability` and `jump` are refused with `field-loading`;
   - monsters do not notice the character.
   Snapshot fields: `world.self.loading` / `loadingUntil`, `territory.loading` / `loadingUntil`. In-process checks that drive no client set `ClientLoadingHold = false`; the HTTP check and `field_client_loading_hold_drops_carried_moves_and_refuses_fights_until_ready` exercise it.
5. **`state.mode`** is now serialised (equal to `location`: `"field"` in the field world). A field monster engaging emits combat event kind `field-engaged` instead of the dungeon reinforcement kind `enemy-spawned`; one that engages while the party is already in combat emits `field-joined` (2026-12-05); the client should word them as a monster engaging and a monster joining the fight.

Music: the server uses radius 1 for range cylinders; the client will follow. **Intended extent (2026-12-05): ±1 on every local axis** (X, Y and Z, box and cylinder alike): a point is inside when `|local.y| <= 1` and either `|local.x| <= 1 && |local.z| <= 1` (box) or `local.x² + local.z² <= 1` (cylinder), with `local` = world × inverse instance matrix, so the instance scale is the half-size. The client's ±0.5 Y extent should become ±1. Basis: the same rule is used for ExitRange (`TerritoryExit.Contains`), and the town and field walk checks enter the 130/131/140/141 exits at their original places with it; no separate evidence for MapRangeBGM shapes exists (inferred from the shared LGB range layout).

### Measurements and checks (engineering only; no rendered client)

In-process `FieldChecks.cs` (Server.Checks; manual 60 Hz ticks on the real w1f1 pack, Deferred save mode as the host runs, this machine, 2026-12-05):

| Item | Result |
| --- | --- |
| Load | TerritoryCatalog with all packs 400–520 ms (w1f1 909,683 triangles); field data 33 ms; 384 placements (57 with reviewed definitions), 33/33 PopRanges grounded, 15 music ranges, no issues |
| Entry | walking (per-tick `town-move` on a test-side A* route) into 130 ExitRange 2377075 lands on 140 PopRange 2371472, field run active, 3 companions, position persisted |
| Long walk | 41 m per-tick `territory-move` along an A* route on w1f1: 629 ticks, 0 snags; companions within 8 m |
| Fight (solo) | passive ladybug (BNpcName 49) ignores a player standing 2 m away for 3 s; `territory-target` engages in place; the player's auto-cast Blizzard kills it (180 damage, 2 s); drift < 0.5 m; kill event carries BNpcName/TC name/territory 140; career XP +40 exactly once (no second payment after 2 more seconds); run XP awarded; respawn after the 15 s pop interval with generation 1 |
| Fight (party) | companions re-enabled; the next passive monster (BNpcName 262) is killed with companion damage |
| Aggro | vision: Lv13 BNpcName placement aggroes a player 7 m in front (sight 14 m); leash when the player is beyond 40 + 10 m; it returns home and is idle; hearing: Lv5 placement aggroes at 4 m (hearing 10 m); a Lv20 player in front of a Lv10 vision monster is ignored |
| Companion hold rule (`field-companion-hold-v1`, before = rule off / after = rule on; evidence/server-checks-v31.json `companionHold`) | Player targets a Lv2 BNpcName 262 (auto-battle on): before, the companions killed it in 0.02 s with 160 damage, player 0 damage and 0 casts; after, the player's own cast landed at 1.72 s (259 damage, the kill), companions 0. Hearing aggro of a Lv5 BNpcName 284 with no player cast (auto-battle off): before, companions killed it in 0.17 s; after, the companions held, opened by `hold-timeout` at 9.98 s and killed it at 10.03 s (310 damage). So a party fight with no player cast still ends. |
| Activation | 0 active far from all placements; 49–54 of 384 active at the densest spot |
| Snapshot | densest spot: 62–64 monsters within 70 m; `state.world` 24.6–25.3 KB, whole `ServerState` 51–57 KB JSON |
| Tick cost (1 human + 3 companions, densest spot, regional graphs of the 3×3 tiles ready) | idle 0.07 ms mean, p99 0.09 ms, one 14.9 ms outlier in 600 ticks (not attributed); fighting 4 monsters pulled from 8–25 m (they chase; 122 A* searches in 900 ticks) 0.086 ms mean, p99 0.45 ms, max 1.04 ms. Earlier runs without ready graphs: fighting 0.08–0.11 ms mean, max 2.4–4.6 ms. With the WriteThrough store (the tests' old default) kills cost up to 66 ms p99/114 ms max: the save mode dominates spikes, so the checks now use Deferred like the host. |
| Regional graphs | 32 m tile, 56 m play-validated flood: 3.8–4.4 s mean, 4.6–5.8 s max, up to 36,728 nodes; 3×3 tiles 34–39 s on the single worker (machine shared with other jobs). AI uses straight moves with slide while a tile builds. |
| Auto-engage repeatability | 20 engagements of passive Lv1–2 monsters with companions: the player was casting at the target on the first tick every time; companions killed each within 4–10 ticks (balance note: companions one-shot 95 HP monsters). An earlier intermittent run in which the player never started a cast during a short party fight (2 of about 8 runs, before the check was restructured) was not reproduced and its cause is not established. |
| Mount / flight | mount 15 (tier 0) 6.0 m/s on the ground, companions riding; take-off with aether currents, altitude ≤ 12 m (10.2 m reached), 9 m/s, landing, dismount |
| Exit | walking into 140 ExitRange 2369965 returns to 130 PopRange 2377077, field run ended, town presence restored |
| Restart | a new RunService/FieldWorlds over the same save (no shutdown persist) resumes the same field run id at the stopped position with companions |

HTTP (`Program.cs`, own host and data directory, port 17449): `territory-enter`, server-side walk with `territory-move`, `territory-target` and an in-place kill with kill event, hard-kill restart resuming the field run and position, `territory-leave` back to 130.

## Data-driven territories and travel (2026-12-05, engineering only)

Every built town, field and indoor pack is served by the same code; nothing names a territory except the Ul'dah SafeTown district frame, the Ul'dah stations and the Toto-Rak combat binding.

### What is served, from data

- `data/territories/served-index.json` (`tools/server/build_served_index.py`, rerun after a bake): one entry per baked bg under `state/conversion-cache/territories` with collision + markers. `territoryId` is the canonical TerritoryType row (the lowest row whose TerritoryIntendedUse is 0 town or 1 field; indoor `evt`/`twn` bgs use their lowest row), with `placeName`, `city`, `served` (`town` / `field` / `indoor` / null), `notServedReason` and flags (spawns, music, transports, npcs, npcAppearance). Not served: dungeons/raids/quest battles (use 3/9/...), the `*fa` solo-duty field variants and anything without a canonical open row.
- `TerritoryCatalog.Load` reads the index. Towns and indoor areas go to `Maps` (TownPresence), fields to `FieldMaps` (FieldWorlds). A baked pack missing from the index is reported in `Issues` (stale index) and not served.
- `data/territories/geometry-gate.json` (`tools/server/run_geometry_gate.py <Geometry.Checks dll> [bg...]`, merges): the FAIL lines of `Reimagined.Geometry.Checks --real` per served pack. They never hold a pack back; they are listed as `defects` on `state.territory` / `state.world`. A pack the gate has not run on gets `geometry-gate not run: ...`.
- TownPresence: `HomeMap` = Ul'dah 130 (SafeTown district spawn kept), else the city's town holding its aetheryte, else its lowest town. A saved `townLocation` in any served town or indoor map is honoured (falls back to that map's arrival when unstandable). Stations stay Ul'dah-only. Other maps spawn at `TerritoryTravel.ArrivalFor` (warp arrival PopRange, ExitRange arrival, aetheryte PopRange, then any PopRange with a floor).
- FieldWorlds: per-territory field data (spawns, music, drops) loads lazily on first entry; BNpcName sets per field are read eagerly so story kill bindings can be resolved without loading a field (`FieldWorlds.Places`). A field without `spawns.json` is served with `spawnStatus: "no-spawn-table"`.
- Exits link wherever both sides are served: 95 of the 101 ExitRanges of the 34 served packs (table below; the 6 others lead to unserved 180, 339, 341, 398, 399).
- NPC placements: `TerritoryNpcs.Load` now reads every `data/territories/npcs/<bg>.json` that has a `territoryId` (one data-driven listing change; the generator is tools/territory). Only w1t1, w1t2, w1f1, w1f2 have placement files today.

### Startup cost (measured, scratchpad harness, this machine, 34 served packs)

| Mode | Load time | Working set | Notes |
| --- | --- | --- | --- |
| Lazy (default) | 424 ms | 65 MB (baseline 27 MB) | markers, travel index, NPC files; 0 collisions loaded |
| Eager (`FFXIV_TERRITORY_EAGER=1` or `Load(root, eager: true)`) | 1,691 ms | 2,075 MB (managed 1,845 MB) | all 35 collision packs (34 + Toto-Rak f1r1), parallel |

**The host is not this lazy yet.** `StoryQuestHost` (constructed at host start) resolves kill bindings through `fields.Territories[...]`, which loads 9 fields and their 9 collisions (measured in TerritoryChecks `hostStartup`: story host 2,461 ms after a 530 ms catalog load). The fix is one line in StoryQuestHost.cs (line 36, owned by the story runtime): use `fields.Places(territory, bnpcNameId)`, which answers from the eagerly read BNpcName sets. Until then the startup figure of the host is the catalog plus those 9 packs.

First touch of a collision: w1t1 36 ms, w1f1 260 ms (+93 MB), r1f1 619 ms (+267 MB; 2.53 M triangles). Collisions are `Lazy<T>` (ExecutionAndPublication) shared per bg; `TerritoryCatalog.Prefetch(map)` loads the exit destinations of a map on the thread pool when a character enters it, so walking through an exit normally finds the destination loaded. Earlier eager measurement (32 packs): 1,089 ms collision load, 1,650 MB working set. Lazy loading was chosen.

### Travel commands (`POST /api/commands` and WebSocket, same envelope)

All three return the usual `{accepted, reason, state, result}`; a refusal leaves position, gil and receipts unchanged. The fare and the destination are one receipted mutation (`RunService.PayTravel`, new partial `src/Reimagined.Runs/TravelFares.cs`); the walked position is persisted first. The receipt binds the request (`teleport <id>`, `warp <row> <source>`, `go <id>`), not the fee or arrival derived from the position: a retried request id returns `result.travel.replayed: true` without validating or moving again, and another request under a used id is refused `operation-conflict`. If the arrival is refused after payment (e.g. the field run cannot start), `RunService.RefundTravel` (operation `<id>:refund`) returns the fee and the previous location and the refusal is passed on. Arrival starts the loading hold (`territory-ready` ends it) and the destination is the persisted `townLocation` (fields: the field session position). Leaving a field by travel ends the field run.

| Command | Args | Rule |
| --- | --- | --- |
| `teleport` | `{aetheryteId}` | Needs the attune flag `aetheryte.<id>` (written by the story runtime on attunement). Destination territory must be served. Fee rule **`teleport-fee-v1` (project rule, not original data)**: clamp(100 + round(0.25 × distance between the TerritoryTypeTelepo X/Y of the current and destination territories), 100, 999) gil; no local sheet carries the original fee (AetheryteSystemDefine has no cost, TelepoRelay holds post-ARR relays only, the transport files record "teleportGil: not a sheet column"). 130 → 129 costs 546 gil under this rule. Free while a granting quest is active (`grants` kind `teleport`: 69414 「前往石之家」, MINFILIA_000_024 「乙太之光的傳送費我會付給你的」, territory 156). |
| `warp` | `{sourceId, warpRow}` | An original Warp row at its ENpc/EObj source (`sourceId` = ENpcBase/EObj id or the LGB instance id). Within 4 m planar and 6 m vertical of the placement. WarpCondition checked: required quests (`completeParam` 2 read as any-of, inferred from 66043/66064/66082 being the three city variants of one chain step; else all-of) and class level. Fee = the Warp's gil (e.g. 120 for the airship desks). Free while a granting quest is active. |
| `territory-go` | `{territoryId}` | Command travel to any served territory, no fare, at its default arrival. **Not an original mechanism**: it exists for indoor areas whose entry warp source is not in the data, and for checks. |

Refusal codes: `travel-in-instance`, `travel-in-hunt`, `in-combat`, `territory-loading`, `travel-no-position`, `teleport-unknown-aetheryte`, `teleport-not-attuned`, `teleport-destination-not-served`, `teleport-no-floor`, `travel-insufficient-gil`, `warp-unknown`, `warp-not-in-range`, `warp-locked` (reason `warp-quest-required: a or b` / `warp-level-required: n`), `warp-destination-not-served`, `warp-no-floor`, `territory-not-served`, `territory-no-floor`.

Snapshot: `state.territory.travel` and `state.world.travel` = `{feeRule, aetherytes: [{aetheryteId, name, territoryId, placeName, served, attuned, fee, free, freeBecause}], warps: [{warpRow, name, question, subtype, sourceKind, sourceId, sourceName, instanceId, position, distance, inRange, destTerritoryId, destName, served, fee, free, locked, reason}]}` (attuned aetherytes; warp sources within 12 m). `state.territory` also carries `kind` (`town`/`indoor`), `placeName` and `defects`; `state.world` carries `placeName`, `defects`, `spawnStatus`.

Data: `data/territories/travel-index.json` (`tools/server/build_travel_index.py`): 27 aetherytes (kind aetheryte, PopRanges from the transport files), 105 warps (57 between served territories), TerritoryTypeTelepo X/Y, and grants:

- **66064 「海都與森都」** grants the Ul'dah airship flights (warp rows 131101 → Gridania 132, 131102 → Limsa 128) and the quest's second flight 131106 Limsa → Gridania (TODO_05 黎・諾芙蘿, TODO_06 gangplank); without 131106 the active quest would strand the player in Limsa because WarpCondition 9 needs a completed variant. Evidence in the quest text: Raubahn hands over the 「飛空艇登艇證」 (RAUBAHN_000_22, SEQ_03/SEQ_04, TODO_02) and SYSTEM_000_300 says flights are paid in gil after the quest. The free trip is implemented as "while 66064 is active"; 66043 and 66082 (the other city variants) are matched to their own desks by required quest.
- Ul'dah airship desk: 艾麗艾諾拉 1004433, instance 4077455 (−23.591, 83.2, −2.275), reached by the lift 維拉海爾姆 1001834 (instance 3643230, warp 131095 → 130 PopRange 4164411 at Y 81.8). 131102 arrives at the Level row 4103399 (−12.692, 91.5, −7.603) in 128.

Indoor areas and door warps: see "Territory transitions from NPCs and objects" below (2026-12-05 update: the entry into 210 is now served from its quest script; the older statement that 131098 and 131088 had no source was re-checked and stands only for 131088/131090).

### Territory transitions from NPCs and objects (2026-12-05, engineering only)

**How the data expresses them (TC sheets, rows read 2026-12-05; indices checked).** A transition is a `Warp` row (542 rows: Name, Question, PopRange, ConditionSuccessEvent, ConditionFailEvent, ConfirmEvent, TerritoryType, WarpCondition, WarpLogic, cutscene columns). Its holder is one of:

| Holder | Evidence | Served by |
| --- | --- | --- |
| ENpc: an `ENpcBase.ENpcData0..31` slot holds the Warp row id, the NPC is placed by a Level row (type 8) | 1009973 holds 131166 (接待室, 395) | `tools/server/build_travel_index.py` (transport files, placed in the baked layers) or `build_scripted_entries.py` (`level-row-holder`: placed by a Level row only) |
| EObj: `EObj` Data (column 0 of the 20-column TC sheet; EXDSchema has 21 fields, so unnamed) holds the Warp row id, placed by a Level row (type 45) | 2001695 holds 131085 (leave 210); 2002879 holds 131145 (leave 石之家) | same |
| Quest script: the quest's Quest-sheet script parameters carry `TERRITORYTYPEn` = the Warp's TerritoryType and `POPRANGEn` = the Warp's PopRange, and the quest text sheet's YesNo text equals `Warp.Question`; the NPC is a quest ACTOR whose `IsAcceptEvent` hook returns true | Warp 131098 = 66087 `TERRITORYTYPE0` 210 / `POPRANGE0` 4087066, text `Q1_000_1` 「要進入銀胄團總長室嗎？」, guard 1004005 (`ACTOR1`, accepted at SEQ_1 and SEQ_FINISH) placed in 131 by Level 4094111 | `build_scripted_entries.py` (`quest-script-entry`) |
| `ConditionSuccessEvent` / `ConditionFailEvent` | DefaultTalk rows: 131098 -> 590451 「哦哦，冒險者閣下，您是來見歐文閣下的嗎？有事的話我就帶您進去。」 / 590452 「前面是銀胄團總長室。閒人禁止入內。」 (not referenced by any ENpcBase, EObj, Level EventId or CustomTalk column) | the transition's `intro` line |
| `WarpCondition` | row 8 = RequiredQuest1 66087, no gil, no class level | `Locked` rule below |

Checked and empty for Warp 131098: `ENpcBase` ENpcData0..31 of all 56,121 rows, `EObj` column 0 (also all Warp ids 131088/131090/131074/131121/131122/131144), `Level.EventId` and `Level.Object`, all 959 `CustomTalk` rows. `CustomTalk` is not the carrier for these.

**Rule (generic, generated).** `tools/server/build_scripted_entries.py` (called last by `build_travel_index.py`, also runnable alone) appends two kinds of generated entries to `data/territories/travel-index.json` warps and writes `data/territories/transition-survey.json`:

1. `quest-script-entry`: a Warp row with no placed holder whose (TerritoryType, PopRange) equals a quest's (TERRITORYTYPEn, POPRANGEn) and whose Question equals one of that quest's system texts. Source NPC = the quest ACTOR accepted by the script (`IsAcceptEvent` true) and placed (Level type 8) outside the destination; when several quests use the same Warp row the single actor common to all of them. Anything else stays unresolved (listed with its candidates in `questScriptUnresolved`). `questScript.sourceBasis` says `unique` or `common-to-N-quests`. Arrival = the Level row of the POPRANGE (position and yaw).
2. `level-row-holder`: a Warp row whose holder (ENpcBase data or EObj data) is placed by a Level row in a served territory that the transport files did not list (22 Warp rows today: the rooms 351 and 395 and the Heavensward cities).

**Server.** `TravelBook` reads `questScript`, `successText`, `failText`. `TravelBook.Locked` counts a required quest as met while it is accepted **or** completed for a quest-script entry (inference: the entered room is the destination of the quest's own first ToDo and the quest is the only condition the sheet names; ordinary Warp rows keep "completed", the airship rule is unchanged). `story-goto` `Route` is now a Dijkstra over served exits (cost 1) and free, unlocked, placed warps (cost 20): `kind: "exit"` (first hop an ExitRange) or `kind: "warp"` (`warpRow`, `sourceInstanceId`, `hops`, a note for quest-script entries); previously only a direct warp was offered.

**Client contract.** (1) The guard is an ordinary placed NPC (Level 4094111 in 131, quest layer, shown by npc-pop-v1). (2) `npc-interact {instanceId}` returns the usual `interaction` plus `transitions: [TravelWarpView]` for the transitions whose source placement is that instance: `{warpRow, question, intro, locked, reason, inRange, destTerritoryId, destName, served, fee, arrivalFacing, questScriptQuests}`. `intro` is the Warp's success line when unlocked and its fail line when locked (reason `warp-quest-required: 66087`). (3) The client plays the intro, asks `question` (yes/no) and on yes sends `warp {sourceId: instanceId, warpRow}` (the existing command: 4 m planar / 6 m vertical, WarpCondition, fee, receipt); no (or `cancel-interaction`) leaves everything unchanged. (4) Arrival: the Level row of the POPRANGE (210: (-0.018, -0.2, 5.685), facing -3.1355 rad = the Pop yaw), saved as the town location, loading hold as for any travel. (5) The same offer is in `state.territory.travel.warps` while the player is within 12 m of the NPC (arrival-mode clients need no npc-interact). (6) Way back: the room's exit object is an EObj holding the leave Warp (210: EObj 2001695, warp 131085, placement (0, 0.9, 10.2), arrival PopRange 4107979 in 131 at (-121.644, 40, 97.232), 3.3 m from the guard); it is offered and confirmed with the same `warp` command from the EObj's placement. The in-room arrival is 4.5 m from the exit object, so the player walks to it.

**Survey, rooms the 2.0 main story enters** (indoor bgs `/evt/` referenced by an expansion-0 main-story quest; `transition-survey.json`; the seven rooms; all seven packs are served):

| Room | Entry Warp | Entry served by | Exit (leave object) |
| --- | --- | --- | --- |
| 210 銀胄團總長室 (w1e4) | 131098 | **quest script 66087, guard 1004005 in 131 (served now)** | EObj 2001695 -> 131 (131085) served |
| 205 芙蓉圓桌 (f1e5) | 131121 | quest-script entry, 寂靜的魔道士 1000460 in 133, basis `common-to-5-quests` (66043, 66725, 66727, 66984, 66989; inferred, the only actor accepted in all five) served | EObj 2001216 -> 133 (131076) served |
| 212 砂之家 (w1e6) | 131088, 131090 | **not served**: no holder in ENpcBase/EObj/Level/CustomTalk, no quest with matching POPRANGE params (fail events 590450 / 590564 are in no sheet) | EObj 2001716 -> 140 (131089) and 2001717 inner door (131091) served |
| 204 神勇隊司令室 (f1e4) | 131074 | **not served**: same (WarpCondition 3 = 65983 or 66213; success/fail DefaultTalk 590352/590353) | EObj 2001215 -> 132 (131075) served |
| 198 提督室 (s1e4) | 131122 | **not served**: the one quest that matches (66082) has 8 candidate actors and no common actor to intersect with (`questScriptUnresolved`) | exit Warp 131123 has no holder placed in the room (Level rows type 8/45 checked) |
| 351 石之家 (l1e1) | 131144, 131142, 131367 | 131142 (EObj 2002878) level-row holder served; 131144 and 131367 not served (no holder) | EObjs 2002879 -> 156 (131145), 2002880 / 2011105 inner doors served |
| 395 接待室 (r1e2) | 131166 | placed ENpc 1009973 in 155 served | EObj 2004781 -> 155 (131167) served |

Counts over the 533 Warp rows with a destination (of 542; the buckets below were recounted after the level-row-holder pass, 131187 now has a level-row holder) (`warpRowsBySource`): placed source 97, level-row holder 22, quest-script entry 2 (131098, 131121), quest-script unresolved 1 (131122; 131187 is a Heavensward case with three candidates), holder named by ENpcBase/EObj data but not placed in any baked layer or Level row 315 (160 ENpc, 155 EObj; most are in unserved territories), no holder anywhere 96. None of the seven rooms has an ExitRange marker (`exits: 0` in all seven marker files), which is why they had "no served exits". `territory-go` stays the labelled workaround for the not-served entries.

**Checks.** `story_quest_script_entry_to_210_is_offered_by_the_guard_and_left_through_the_exit_object` (data shape of 131098/131085; story-goto routes exit 131 then 210 from 130 and warp from 131; npc-interact offers it with the success line, range and arrival facing; far refused `warp-not-in-range`; arrival at POPRANGE 4087066 with facing -3.1355; exit object returns to PopRange 4107979 beside the guard; a character without 66087 is shown the fail line and refused `warp-locked`). The chain walker no longer plans exits itself: it asks `story-goto` for each hop, walks to the exit volume or to the warp source, reads the offer from the travel snapshot, and sends `warp`; the transitions it took are recorded under `walk.transitions` in the evidence.

### Settle after stopping mid-descent

When the last mover result had `Grounded == false` and there is no input, every tick calls `CharacterMover.Settle(feet, DescentSlope × step)` (2 × 0.075 m on foot; the mount's step when mounted) and keeps its result; a stop mid-descent is never saved in the air. Positions are saved only when grounded (on landing, on stop, every 10 s while walking). Applies to `TownPresence.Tick` and the mounted path of `FieldWorlds`; the on-foot field path re-grounds through `PcbCombatGeometry` and is unchanged. Settle may also move the feet sideways toward the landing (at most maxDescent / DescentSlope per tick); the change is accepted whole, not Y-only. Measured at the 1 m face beside the 130 stair (landing (−48.2, 4.0, −144)): stopped at Y 4.851, 4.551 two ticks later with the saved Y still the last grounded 5.001, settled to 4.000 after moving 0.24 m sideways, saved Y 4.000.

### Per-pack table (2026-12-05)

| bg | territory | place | served as | exits linked/total | spawns (ambient points) | NPC placements / appearance | defects (geometry gate) |
|---|---|---|---|---|---|---|---|
| s1t1 | 128 | 利姆薩・羅敏薩上層甲板 | town | 4/4 | - | none | none |
| s1t2 | 129 | 利姆薩・羅敏薩下層甲板 | town | 4/4 | - | none | none |
| w1t1 | 130 | 烏爾達哈現世回廊 | town | 7/7 | - | placements+appearance | none |
| w1t2 | 131 | 烏爾達哈來生回廊 | town | 6/6 | - | placements+appearance | none |
| f1t1 | 132 | 格里達尼亞新街 | town | 5/5 | - | none | npc-floors 201/229 of 230 |
| f1t2 | 133 | 格里達尼亞舊街 | town | 5/5 | - | none | walls 299/300 |
| r2t1 | 418 | 伊修加爾德下層 | town | 5/5 | - | none | none |
| r2t2 | 419 | 伊修加爾德上層 | town | 6/6 | - | none | none |
| s1e4 | 198 | 提督室 | indoor | 0/0 | - | none | walls 0/0 |
| f1e4 | 204 | 神勇隊司令室 | indoor | 0/0 | - | none | none |
| f1e5 | 205 | 芙蓉圓桌 | indoor | 0/0 | - | none | none |
| w1e4 | 210 | 銀胄團總長室 | indoor | 0/0 | - | none | walls 0/0 |
| w1e6 | 212 | 砂之家 | indoor | 0/0 | - | none | npc-floors 49/65 of 69 |
| l1e1 | 351 | 石之家 | indoor | 0/0 | - | none | npc-floors 418/530 of 541 |
| r1e2 | 395 | 接待室 | indoor | 0/0 | - | none | npc-floors 7/8 of 8 |
| r2e4 | 433 | 福爾唐伯爵府 | indoor | 0/0 | - | none | none |
| s1f1 | 134 | 中拉諾西亞 | field | 4/4 | 369 | none | none |
| s1f2 | 135 | 拉諾西亞低地 | field | 4/5 (unserved: 339) | 390 | none | none |
| s1f3 | 137 | 東拉諾西亞 | field | 4/4 | 235 | none | none |
| s1f4 | 138 | 西拉諾西亞 | field | 2/2 | 360 | none | none |
| s1f5 | 139 | 拉諾西亞高地 | field | 2/4 (unserved: 180) | 134 | none | walk-to-exit: 2148 nodes, 874 m walked, stopped at (−416.16, −2.49, 89.27) |
| w1f1 | 140 | 西薩納蘭 | field | 2/3 (unserved: 341) | 384 | placements+appearance | none |
| w1f2 | 141 | 中薩納蘭 | field | 6/6 | 627 | placements+appearance | none |
| w1f3 | 145 | 東薩納蘭 | field | 3/3 | 367 | none | none |
| w1f4 | 146 | 南薩納蘭 | field | 2/2 | 436 | none | walls 295/300 |
| w1f5 | 147 | 北薩納蘭 | field | 2/2 | 85 | none | walls 299/300 |
| f1f1 | 148 | 黑衣森林中央林區 | field | 4/4 | 631 | none | walls 293/300 |
| f1f2 | 152 | 黑衣森林東部林區 | field | 2/2 | 446 | none | walls 299/300 |
| f1f3 | 153 | 黑衣森林南部林區 | field | 3/3 | 387 | none | walls 299/300 |
| f1f4 | 154 | 黑衣森林北部林區 | field | 4/4 | 437 | none | walls 299/300 |
| r1f1 | 155 | 庫爾札斯中央高地 | field | 2/2 | 364 | none | none |
| l1f1 | 156 | 摩杜納 | field | 2/2 | 156 | none | none |
| r2f1 | 397 | 庫爾札斯西部高地 | field | 2/4 (unserved: 398, 399) | - (no-spawn-table) | none | gate not run (gate-input.json missing; baked by another agent during this work) |
| a2f1 | 401 | 阿巴拉提亞雲海 | field | 3/3 | - (no-spawn-table) | none | gate not run (same) |

"walls 0/0" on s1e4/w1e4 means the wall probe found no tall wide wall to test in these small rooms (a check-design failure, not a known leak). Not served: f1d1, f1d2, f1r1, s1d1, s1d2, w1d1, w1d5 (instances; f1r1 stays the Toto-Rak combat pack), r1fa, s1fa, w1fa (`*fa`). Regenerate: `py -3 tools/server/build_served_index.py`, then the gate script, then `tools/story/build_territory_demand.py`.

### Checks (tests/Reimagined.Server.Checks/TerritoryChecks.cs; in-process, real collision; engineering only)

`territory_every_indexed_pack_is_served_from_data_lazily`, `territory_pack_without_code_reference_is_entered_and_described` (s1t1 128 and indoor w1e4 210), `territory_exit_walk_141_to_145_on_original_collision` (per-tick `territory-move` into ExitRange 2372300), `territory_exit_walk_from_a_data_served_town_into_its_field_132_to_148` (town-move into 1317552, field run starts; back through 1317623, run ends), `territory_teleport_needs_attunement_and_pays_the_fee_rule` (unattuned, unknown, 0 gil refusals; 5000 → 4454 gil; the retried id replays without charging; another request under it is `operation-conflict`), `territory_teleport_town_to_field_within_the_field_and_back_to_town` (129 → 145 aetheryte 18, same-field relocation, back to 129 ending the field run), `territory_airship_warp_to_limsa_with_the_66064_pass` (lift, walk to the desk, free trip, arrival within 3 m of the Level row, then the free onward flight 131106 to 132), `territory_airship_warp_to_limsa_charges_120_gil` (50 gil refused; 500 → 380), `territory_settle_after_stopping_mid_descent_saves_the_landing`. Seeded values (gil, 66064 active, 66043 completed) are written into the scratch save before the services open and labelled seeded: there is no gil-granting command. `FFXIV_SERVER_CHECKS_ONLY_TERRITORY=1` runs only these. The HTTP part adds `town_presence_serves_the_gridania_birth_town_from_data` (replaces `town_move_refused_where_no_town_territory_is_baked`) and `travel_commands_through_the_host_reply_refuse_and_replay` (teleport refusal, `territory-go` 133 with loading hold, replay, conflict). Nothing here is rendered-client or human-play evidence.

## Main scenario step runtime (2026-12-05)

Server side of docs/main-scenario.md 6.4. Data: `data/story/msq/chain.json` and `quests/<id>.json` (local TC sheets). Code: `src/Reimagined.Runs/StoryQuests.cs` (`StoryBook` compiles quests into steps; `RunService` story mutations), `src/Reimagined.Server/StoryQuestHost.cs` (positions, arrivals, kill listener, `state.quests`). Nothing is quest-specific; a step that cannot be bound to served content makes its quest **blocked with a reason**, never faked.

### Rules

- **Territory mapping**: a quest Level row's TerritoryType is served by the territory with the same bg scene (e.g. 182 → 130). QuestBattle variants (TerritoryType intended use 9, e.g. 270/248/271/273) are instances and never map onto the open map.
- **Accept** at the issuer's Level placement (`story-accept`), within the reach range, prerequisites (`Previous` / any-of) met, start-class variant allowed (Quest.ClassJobUnlock vs the character's start class), level met (`story-level-required`).
- **Steps**: one per original ToDo (`TODO_nn` key by index). Types: `talk`, `deliver`, `interact` (EObj), `attune` (aetheryte, sets `aetheryte.<id>`), `travel`, `defeat`, `instance`. Steps in the same Seq complete in any order; Seq 255 is the report. Reach: 4 m planar for NPCs/objects, 6 m for aetherytes, vertical tolerance 6 m (project rule).
- **Completion on arrival** (no-chore rule): the server checks the authoritative town/field position every 6 ticks (10 Hz) and applies the first pending arrival. Completing the last part of the report is the turn-in. When the report NPC also issues the next quest, that quest is accepted in the same interaction (chain). `story-interact` / `story-advance` / `story-turn-in` do the same on request.
- **Kills** count from normal field kills (`FieldWorlds.KillListener`, one idempotent mutation per kill key). Binding rule: the ToDo's BNpcBase listener must have exactly one spawn-capture candidate in the territory whose verbatim TC name appears in the ToDo text, and the served field must place it (65865 → 298 光蚊群 ×4). Quest-layer enemies that only spawn on arrival (66039, 3 ENEMY instances of 901 棱柱礦爬蟲) are blocked: quest-layer spawning is not implemented. The separate binding file `data/story/msq/enemy-bindings.json` (`tools/story/build_enemy_bindings.py`, schema 1: `quests.{id}.enemies.{ENEMY#}` with `status`, `bNpcNameId`, `tcName`, `layoutInstanceId`) is read at load. Policy (coordinator, 2026-12-05):
  - `name-bound-reference` (strict) and `name-bound-reference-position-drift` entries bind.
  - An `unresolved` entry binds only with a `single-consistent` candidate whose name appears in the quest's own ToDo text. It is marked **presumed**.
  - Ambiguous candidates and entries with no candidate never bind; they are listed in the blocked reason.
  - Every binding used carries a label in the step's source text (`state.quests` objective `adaptation`/source): reference-derived (3.3-era capture; names and levels are not 7.3 evidence), drift flagged, or presumed.

  A binding is used for a BNpcBase kill step when it names exactly one BNpcName that the served field places. For ENEMY# layout instances (spawn-on-arrival enemies and pseudo-listener enemy groups) a strict binding moves the quest from "kill target unbound" to "needs quest-layer spawning", which is still not implemented (`story_reads_separate_enemy_bindings_file_when_present`; counts in the measurement `enemyBindingsFile`).
- **Rewards** (`msq-xp-v1`, project balance): gil and items from the quest row; experience `100 + max(0, T(next) − T(this))` with `T(L) = 50·L·(L−1)`, so the turn-in covers the next route quest's level. Items go through the normal inventory (`item.<id>`); an optional reward is the player's `story-reward` choice or the default rule. Completion writes `MainScenario.CompletedQuestIds`, `msq.<id>`, `RewardedQuestIds` and the unlock flags.
- **Legacy milestone campaign** (`msq-accept` / `msq-complete`, 55 quests) is kept as a parallel shortcut. Both paths write `CompletedQuestIds`; the step runtime offers whatever the prerequisites allow, so a save advanced by the campaign continues at the right quest (checked on a copy of the real save).

### Commands

| Command | Args | Effect |
| --- | --- | --- |
| `story-accept` | `{questId}` | Accept at the issuer (refused: `story-issuer-not-in-reach`, `story-not-available`, `story-level-required`, `story-blocked`). |
| `story-interact` (alias `story-advance`) | `{targetId}` | Complete the reachable parts for that ENpc/EObj and accept what it issues. |
| `story-turn-in` | `{questId}` | Same as interacting with the report target. |
| `story-reward` | `{questId, itemId}` | Optional-reward choice (before or after the turn-in default). |
| `story-dialogue` | `{questId}` | Read-only: the quest text sheet rows (`journal`, `todo`, `dialogue`, `system`), cutscene references and speakers. Text is the local TC sheet verbatim; nothing is written. |
| `auto-pick` | `{enabled}` | Automatic skill choices (default on; `career.autoPickEnabled`). |
| `resolve-choices` | `{includeNewest}` | The client countdown ended: the recommended build takes the pending choices. |

All return the usual `{accepted, reason, state, result}`; `story-no-position` when the character is neither in town nor in the field.

### Snapshot: `state.quests` (`StoryStateView`)

```
quests: {
  rule: "msq-step-runtime-v1", route: "uldah",
  active: [{id, name, level, readyToTurnIn,
            objectives: [{questId, questName, todoIndex, seq, type, text, todoKey, targetKind, targetId, targetName,
                          territoryId, x, y, z, radius, progress, count, bNpcNameId, adaptation, distance}],
            journal: {key, text}, cutscenes: [{instruction, cutsceneId, path}],
            dialogue: {sheet, speakers, skippable, command: "story-dialogue"},
            rewards: {gil, experience, items, options, chosenOption}}],
  available: [{id, name, level, levelMet, issuer: objective}],
  guide: objective | null,          // the next thing to do, always present while something is runnable
  blocked: {id, name, order, reason} | null,   // the first quest on the route that cannot run, and why
  completedOnRoute, routeLength,
  recent: [{sequence, kind: "accept"|"step"|"kill"|"turn-in", questId, questName, todoIndex, todoKey, text, journalKey,
            cutscenes, grants, scene}]        // last 16, persisted (scene is view-only)
}
```

Client scene numbers (2026-12-05): `active[]` and `available[]` carry `scenes: {script, accept: {scenes, basis}, turnIn: {scenes, basis}, complete, basis}`, each objective carries `scene: {scenes, basis, play}` (accept scenes on the issuer objective, step scenes on a step, the turn-in scene on the report step), and each `recent` event carries the scene(s) for that event. Source: `data/story/msq/scene-map.json` (`tools/story/build_scene_map.py`); rules and counts in [quest-scenes.md](quest-scenes.md#server-scene-mapping-2026-12-05-engineering-evidence). Unmapped steps have `scene: null`.

### NPC interaction and quest scenes: contract (PUBLISHED 2026-12-05, IMPLEMENTED 2026-12-05)

Implemented in `src/Reimagined.Server/NpcInteraction.cs` (host) and `src/Reimagined.Runs/StoryQuests.cs` (`StoryBook.PlanInteraction`, `Expects`; `RunService.StoryOpenInteraction` / `StorySceneResult` / `StoryCancelInteraction`). The shapes below are the published ones; the additions and exact field names actually served are in **"As implemented"** at the end of this section.

**Interaction mode.** The first `npc-interact` sets `career.story.interactive` (persisted; shown as `state.quests.interactive`). From then on NPC parts (talk, deliver and the report, i.e. ENpcResident targets) complete **only** through `npc-interact` + `scene-result`; objects (EObj), aetherytes and areas still complete on arrival. A character that never talks keeps the arrival rule for everything (fallback for clients without the scene hook).

**1. `npc-interact {instanceId}`** — the player talks to one original placement (`state.territory.npcs[]` / `state.world.npcs[]` / `stations[]` `instanceId`). Server checks: same territory, planar distance ≤ the placement's range (4 m; stations use their own `range`; 莫莫蒂 4 m from the counter side), not loading, not in combat. Reply `result.interaction`:

```
interaction: {
  token,                                   // opaque, single use; ties scene-result to this interaction
  npc: {id, instanceId, name},
  kind: "quest-accept" | "quest-step" | "quest-turn-in" | "job-quest" | "station" | "talk",
  questId | null, todoIndex | null,
  script: "data/story/scenes/<questId>.json" | null,
  scenes: [n, ...], play: "in-order" | "primary-then-alternates", basis,   // from state.quests scene fields
  expects: [{scene, callId, method: "QuestOffer"|"YesNo"|"Menu"|"QuestReward"|"NpcTrade", choices}],  // results the server needs back
  station: "quest"|"guild"|"gear"|"route"|"aetheryte" | null              // for kind "station": the menu to open
}
```

Priority when an NPC has several functions: quest turn-in ready → quest step → quest accept (offer) → job quest (`job-quest-interact` rules) → station menu → default talk (`kind: "talk"`, no state change). Refusals: `npc-not-in-range`, `npc-unknown`, `territory-loading`, `in-combat`.

**2. `scene-result {token, results: [{scene, callId, value}], skipped: bool}`** — sent once after the client finishes (or skips) the scene(s). `callId` is the decoded call `id` in the scene file (for example `QuestOffer` is call 3 in an offer scene, `ret#3` in later conditions); `value` is the call's return value (`true`/`false` for QuestOffer, YesNo and QuestReward; the 0-based index for Menu; the chosen item id for an optional reward). Server effects:
- `quest-accept`: accepted only when the QuestOffer result is `true`; `false` or a skip that declines leaves the quest available.
- `quest-step`: the step part completes (same idempotent mutation as arrival). A YesNo that the script uses to start a quest battle (`YesNoQuestBattle`) answers whether to enter it.
- `quest-turn-in`: rewards are granted when QuestReward returns `true`; a chosen optional reward item may be sent as `value`.
- A skipped scene counts as the default answer (accept, yes, first option), the no-chore rule.
Reply: the new state, plus `result.applied: [{kind, questId, todoIndex}]`. A repeated `token` replays the same result (operation receipt).

**3. State additions.** `state.quests.pendingInteraction` (the open token, if any, so a reconnecting client can finish or cancel it) and `cancel-interaction {token}`.

Unknowns that the client will hit: engine constants and the unit of `Wait` (docs/quest-scenes.md), which scene of a "primary-then-alternates" list is used on a second visit, and CUTB playback.

**As implemented (2026-12-05).**
- `npc-interact {instanceId}` → `result.interaction = {token, npc: {id, instanceId, name}, kind, questId, todoIndex, script, scenes, play, basis, expects: [{scene, callId, method, choices}], station}`. The instance may be an NPC placement of the current territory (`state.territory.npcs` / `state.world.npcs`, data/territories/npcs) or an aethernet crystal/shard marker (`kind: "station"`, `station: "aetheryte"`). Range: the station's own range, else 4 m planar (`StoryBook.ReachRange`), vertical 6 m. The quest reach is evaluated at the NPC placement, so the client's standing spot does not have to be on the quest Level point. `expects` lists every call with a decoded id in the named scenes whose method is QuestOffer, QuestReward, YesNo, YesNoQuestBattle, Menu, PointMenu, NpcTrade or Snipe (`choices` = Menu/PointMenu option count). The token is derived from the request id, so a retried `npc-interact` returns the same token (operation receipt). A new `npc-interact` replaces an unanswered one. Refusals: `npc-unknown`, `npc-not-in-range`, `territory-loading`, `in-combat`, `story-no-position`.
- `kind` priority: `quest-turn-in` (the report of an active quest) → `quest-step` → `quest-accept` (an offer whose level and prerequisites are met and that is not blocked) → `job-quest` (an offered class/job quest issued or received by this NPC) → `station` (Ul'dah stations and aethernet points) → `talk`.
- `scene-result {token, results: [{scene, callId, value}], skipped}` → `result = {token, applied: [{kind, questId, todoIndex}], replayed}`. A result is matched to its method through `expects` by (scene, callId); a result may also carry `method` directly. Missing answers and `skipped: true` count as the default yes (no-chore rule). `applied` kinds: `accept`, `declined` (QuestOffer or QuestReward false), `step`, `turn-in` (rewards granted; a numeric QuestReward value that names one of the quest's optional items is stored as the reward choice first), `quest-battle-start` / `quest-battle-declined` / `quest-battle-unavailable` (a YesNoQuestBattle answer; see "Quest battles (qb-adapt-v1)" below), `job-quest` / `job-quest-<refusal>` (the existing `job-quest-interact` rule runs), `nothing` (station/talk). A chained accept (the report NPC issues the next quest) appears as an extra `accept`. Repeating an answered token returns the stored `applied` with `replayed: true`; an unknown token is refused `interaction-unknown-token`.
- `cancel-interaction {token}` clears the open interaction. `state.quests.pendingInteraction` holds the open one (same fields as `interaction` plus `territory, x, y, z` of the NPC).
- **Journal "go to"** `story-goto {questId?}` (read-only, never completes a step) → `result = {questId, questName, todoIndex, type, text, targetKind, targetId, targetName, territoryId, placeName, position, instanceId, sameTerritory, distance, route}`. Without `questId` it uses `state.quests.guide`. `route.kind`: `here` (walk), `aethernet` (`aetheryteId`: a town crystal/shard more than 30 m nearer the target than you), `teleport` (`aetheryteId`, `fee`: an attuned aetheryte in the target territory; the fee is 0 with a quest grant), `exit` (`exitInstanceId` of the first hop, `hops` territory ids over served exits), `warp` (`warpRow`, `sourceInstanceId`), `go` (only `territory-go` reaches it; not an original mechanism), `unreachable` (same territory, the target is not on foot from here and no lift/warp/exit chain reaches it), `none` (target territory not served). `route.steps` (route-regions-v1) lists every hop in order `{kind: exit|warp, fromTerritory, toTerritory, exitInstanceId | warpRow, sourceInstanceId, sourceName, warpName, question, text}` and `route.note` names the next hop in words ("Next hop: 找「維拉海爾姆」，選擇「4層：烏爾達哈飛艇坪」 ..."). The route is a search over (territory, arrival point) nodes, not over territory ids: **route-regions-v1** (project rule, 2026-12-05). From the character's position the usable edges are the exits and warp sources it can walk to (flood fill over the original collision under the player's mover rule, `RouteReach`: the same graph, radius rule 1.2 x distance + 60 m and height rule as the chain walker), each lands at its arrival point (grounded like `TerritoryTravel.Arrive`), and the goal is a node in the target's territory from which the target can be walked to. Exit cost 1, warp cost 20 (same-territory lifts included); A* with the territory-level cost as bound, an edge's reachability is only tested when it is the cheapest candidate left. Floods run on town and indoor maps only; open fields and a flood at its node cap answer *unknown* and are treated as reachable (never as a block). Cost: one flood of a 130 radius of 170 m is about 58,000 nodes and 11 s, cached per 1 m start cell, so a long first answer is possible. The teleport branch (not `walkOnly`) is unchanged and does not look at regions. Refusals: `story-goto-nothing` (the message names the blocked quest and its reason when the chain is blocked), `story-goto-not-served`.
- **Pop conditions** (`npc-pop-v1`, project rule): every entry of `state.territory.npcs` and `state.world.npcs` carries `visible` and `pop` (the reason). Generic, and any non-quest layer: shown. Ul'dah stations: shown. A quest-layer placement whose Level row is used by a main scenario quest (issuer, target or step target): shown while one of those quests is active or can be accepted, hidden otherwise. Quest-layer placements no MSQ quest references stay shown (their condition is not interpreted; job-quest and side-quest layers are not evaluated). Opening-only placements (the 182 opening variant, e.g. 維蒙德 1003987 who issues 66130) are now listed and follow the same rule, except that unreferenced ones are hidden. Festival and test layers stay omitted. Level rows are read from the placement's `levelRow.row`.

### Quest-layer enemies (`quest-spawn-v1`, 2026-12-05)

A defeat step whose enemies are ENEMY# layout instances of the quest (pseudo listener 5000000, or BNpcBase listeners with an EObj where the enemies appear on arrival) is no longer blocked when **every** instance has a BNpcName under the bindings policy (the quest's own ENEMY row, or an `enemy-bindings.json` entry used as strict / drift / presumed) and a position on a served territory. While the step is current, `StoryQuestHost` (1 Hz) asks the field world to place exactly those monsters (`FieldWorlds.SetQuestSpawns`); they use the ambient monster rules (stats `field-monster-v1` from the placement level, hearing aggro 15 m, leash 40 m) but never respawn, and they are removed when the step no longer wants them (unless engaged). Their kills go through the normal kill path, so the step counts them (`StoryStep.Counts`). Count = the ToDo quantity when it is set (capped by the number of instances), else the number of instances. The original object inspection that makes them appear is not required (adaptation, stated in the objective's `adaptation`). In `state.world.monsters` they carry `questSpawn` (the key `q{quest}.{todo}.{layout}`) and id `qq{quest}.{todo}.{layout}`. Model: the binding's model path, else an ambient placement of the same BNpcName or BNpcBase in a loaded field.

### Quest battles (`qb-adapt-v1`, 2026-12-05, adapted 改編)

The instanced quest battles of the Ul'dah route are played as **labelled adaptations** (coordinator decision 2026-12-05 under the AGENTS.md adaptation rule), built only from local data: `data/story/msq/quest-battle-adaptations.json` (`tools/story/build_quest_battle_adaptations.py`, from `quest-battles.json`, the decoded quest Lua and the Cutscene/BNpcName sheets). Implemented for QuestBattle 37 (66086 大霸王樹下), 18 (65856 成功的兩面) and 44 (66196 消失在銅鈴中的夢; behind Copperbell, which is still not served). Not represented: 65872 QuestBattle 39 (no battle ToDo; its quest completes by talk, the duty is skipped and listed in the coverage evidence as `questBattleNotRepresented`).

**Step.** The battle ToDo (pseudo listener 5020000 with a QuestBattle) compiles to `type: "battle"` whose target is the NPC of the launch ToDo (`launchTodoIndex`: 66086 → 莉莉菈 1003996, 65856 → 維斯坦 1002955, 66196 → 佩恩特德・梅薩 1004621) and whose scene is the YesNoQuestBattle scene of the quest Lua. It never completes on arrival; `objective.adaptation` carries the 改編 label and `objective.source` the data source. `story-goto` points at the launch NPC.

**Launch.**
- `npc-interact` at the launch NPC: when the talk part of the launch ToDo is still open it is `kind: "quest-step"` and, if its scenes include the YesNoQuestBattle call, the same `scene-result` first completes the talk and then answers the battle; otherwise (talk already done) it is `kind: "quest-battle"` with `scenes: [yesNoScene]`. A yes (or skip / missing answer: the no-chore default) applies `quest-battle-start` and the reply carries `result.battle = {questBattle: {questId, todoIndex, questBattleId, territoryTypeId, rule, adapted, label, launch}}` (or `{error, message}`); no: `quest-battle-declined`. A replayed token never starts the duty again.
- `quest-battle-start {questId?}`: the same launch without a scene (clients that do not play the YesNo); refused `quest-battle-not-here` unless standing within 4 m of the launch NPC's Level point with the battle step current.
- `quest-battle-leave`: give up; returns at once (counts as not won, no penalty).

**Duty (field world, `FieldWorld.QuestBattle.cs`).** A private session on the baked pack of the battle territory's scene (w1f2 for QB37/18, w1t1 for QB44) under the battle's TerritoryType id (`state.world.territoryId` 270 / 248 / 274; `state.mode` stays `"field"`), with no exits, no ambient monsters, companions by rule `qb-companions-v1` (below: the script's party is `INIT_P_POP_*`; a duty with no script ally takes the player's regular AI companions), no travel (`travel-in-instance`) and `state.world.travel` null. The run is `quest-battle.<id>`, never saved as a location: the saved location stays at the launch point, so a restart or idle suspend mid-duty ends the run and resumes there (`FieldWorlds.DropStaleQuestBattle`).
- Enemies: exactly the `INIT_POP_*` Level placements, in waves by param group (QB37: `INIT_POP_01_*` ×2, then `INIT_POP_02_*` ×4 with `INIT_POP_BOSS` once the first group has fallen; QB18: the one golem; QB44: A, B and C together, no group in the names). Force-engaged on spawn (no sight/hearing or level-gap rule), no leash, no respawn, stats `field-monster-v1` at the quest level (4 / 9 / 17); the QuestBattle header's third value (8 / 13 / 21, level sync?) is not used. Names: QB37 boss 布蘭伽 (BNpcName 945, `nameStatus: "presumed"`: the only row equal to the objective text 「打倒布蘭伽！」); its six adds show the candidate 布蘭伽的隨從 (942) with `nameStatus: "unconfirmed-candidate"` (名稱未確認; not a fact); QB18 泥土魔像 (rows 30 and 616 read the same, `presumed-row-ambiguous`, 30 carried); QB44 保鑣 (`unconfirmed-objective-text`: the objective names them, no BNpcName link). `state.world.monsters[].nameStatus` carries the status; tools/job_audit/check_enemy_names.py checks every displayed text against its row.
- **Companions in duties (`qb-companions-v1`, project rule, 2026-12-05, owner direction: all content is played with AI companions; replaces the earlier "no regular companions in duties").** When a quest-battle duty has no script party NPC (`def.Allies` empty: no `INIT_P_POP_*` placement), the player's regular AI companions enter the duty with the player (the same roster, `CompanionPlanner` jobs, legal skill pools, job resources and auto-casting as in the field world; they follow the player's start point). A duty that has script allies (QB37, 35, 11, 12, 36, 38) keeps only those, as before. A win and a loss are still decided by the player's falling (win targets / player KO); companions are not a win or lose condition. Applies to QB44, QB18, QB15 and QB29. **Recruited, not resident (owner direction, 2026-12-06):** these companions are recruited at duty start for this duty and leave when it ends (`EndRun` ends each companion's run with `companion-<reason>`); `state.world.questBattle.companionsRecruited`/`companionsLeave` say so. The default that makes companions present in the field at all is the remembered `territory-companions` switch (`Career.FieldCompanions`, default on; `FieldWorld.cs` case `territory-companions`, `AuthorityHost.cs` case `territory-companions` for instanced runs). Switching to on-demand recruiting would touch: the default and the `Start(... companions && career.FieldCompanions)` gate and `AddCompanions` call in `FieldWorld.cs` (recruit only when content asks), the `AuthorityHost.cs` dungeon `AddCompanions` call, the `FieldCompanions` field of the career and its switch/UI, the field-companion checks, and the duty gate here (which today needs the switch on). No numbers were tuned. Measured with a Lv1 and a quest-level THM and the starter staff (check `story_adapted_quest_battles_start_on_their_baked_packs_...`): QB44 won in 11.4 s (lowest player health 76 percent, Lv1) and 10.0 s (88 percent, Lv17); QB18 4.1 s, QB15 4.0 s and QB29 4.0 s (trivially short: three companions plus the player against one or two enemies). The snapshot says which rule applied in `partyRule` (known inaccuracy: the text is chosen from the duty definition alone; the companions only actually enter when the career's `FieldCompanions` switch is on, because `Start` takes `companions && career.FieldCompanions`).
- Party NPC (QB37 only): 桑克瑞德 at Level 4077150 under the companion rules (auto-cast, AI movement, the field companion hold does not apply in duties), job chosen by `CompanionPlanner` for role damage (not from source). **Plain attacker**: the battle talk says he heals, but the QuestBattle params contain no action row for him, so no heal is given.
- Win: every `win.params` placement has fallen (QB37 the boss; QB18 the golem; QB44 all three); surviving enemies are removed. Lose: player KO. After `QuestBattleReturnSeconds` (3 s) the player is put back at the launch point (field: a new visit there; town: placed); a win completes the battle ToDo (`story-battle-won` mutation, event kind `battle-won` in `state.quests.recent`) and the next objective is the quest's next ToDo. Lose: no penalty; talk to the launch NPC again to retry.
- No timer is shown or enforced: the header value 30 may be a limit but its unit is unverified.
- **Stalemate guard** (`qb-stalemate-v1`, project rule, 2026-12-05): when neither side loses any health for `QuestBattleStalemateSeconds` = 60 s (player, party NPC and duty enemies; a kill counts as a loss; a new wave restarts the clock) the duty ends with `outcome: "stalemate"`, `outcomeReason` names the rule in Chinese and English, and after the usual 3 s the player is returned to the launch point like a loss (no penalty, the battle step stays open; talk to the launch NPC to retry). Chosen 60 s: many times the longest gap between hits in a running fight (2.5 s GCD, enemy recoveries of a few seconds; QB37 is won in about 16 s). While the duty runs `secondsSinceDamage` shows the clock. The authority logs `stalemate` in `BattleLog`. It is a safety exit against soft-locks, not a timer from the source.
- Battle talk (QB37 only; the TC text verbatim, speaker 桑克瑞德): `SQ_01_01` when the first group appears, `SQ_02_01..03` with the second group, `SQ_HP15` when the boss falls to 15 %, `PLAYER_ALMOST_DOWN` when the player falls to 25 % (project threshold). Not emitted: `SQ_03_01` (its 增援 group has no placement in the data, so nothing is spawned for it) and the numbered QB18/QB44 lines (no trigger in their keys).
- Cutscenes: listed in `questBattle.cutscenes` for the client to play: `CUT_SCENE_01` (140 / 189 / 76) with `play: "battle-start"`, QB44's `CUT_SCENE_02/03` (77, 78) with `play: "after-win"`. The order is **inferred** from the define numbers (no QuestBattle script in local data). The server does not wait for them; they are references with the Cutscene sheet path, and no subtitle export exists for them.

**Snapshot `state.world.questBattle`** (`FieldQuestBattleView`, null outside duties): `questId, questName, questBattleId, territoryTypeId, rule, adapted: true, label, wave, waves, winText, winBasis, outcome (null | "won" | "lost" | "abandoned" | "stalemate"), outcomeReason (null, or the stalemate text), stalemateSeconds (60), secondsSinceDamage (null after the result), returnAt (tick), returnTerritoryId, enemies: [{param, monsterId, bNpcNameId, name, nameStatus, bNpcBaseId, modelChara, scale, wave, boss, state}], talk: [{tick, key, text, speaker, trigger}], cutscenes: [{define, cutsceneId, path, play, basis}], allyName, allyKit, partyRule (`qb-companions-v1: regular companions` or `qb-companions-v1: script allies only`), loseRule, timeLimit (null), timeLimitNote, startBasis, levelBasis, notUsed, sources`. The start point is the party NPC's Level row (QB37) or, adapted, 12 m from the first group towards the nearest type-5 marker of the battle territory but at most halfway to that marker (QB18 4.0 m: Level 4163982 is 8.1 m away on a rock, and the old 12 m start lay 3.9 m beyond it in a closed 116-cell pocket with no walk route or chest-height sight to the golem; "2 m short of the marker" was tried and still stood on the rock, because a start is grounded on the highest floor up to 3 m above; QB44 3.6 m, marker 7.2 m away). The story check `story_quest_battle_starts_and_first_groups_reach_each_other_on_the_walk_graph` floods from the start and from every first-wave placement and requires each to reach the other. **Walk graphs:** the duty requests the walk-graph tiles of its placements and start at launch (enemies first; non-blocking, a w1f2 tile takes several seconds of wall time to build); until a tile is built an enemy walks straight. `FieldWorlds.WaitQuestBattleRoutes` lets checks whose ticks outrun the wall clock wait for those builds (the QB18 stall was first measured there: 20 s of duty ran in 169 ms of wall time with the tile still unbuilt). The shared regional graphs (`regional-graph-seeds-v2`) give a requester only a graph that contains it (a node within 1.5 m); otherwise they start another flood from the requester (one build at a time per tile, at most 4 seeds per tile, none within 2 m of an earlier seed). Monster models: the BNpcBase's ModelChara is in `enemies[].modelChara`; no `modelPath` is served for these bases yet (no loaded ambient placement shares them).

### Quest battle survey and generic adaptations (`qb-adapt-v1`, 2026-12-05)

**Update to the section above.** Ten battles are adapted now (QB37, 18, 44 hand-curated; QB35, 11, 15, 29, 36, 12, 38 generic), the step has `allies` (a list, each with `wave`, optional `bNpcNameId` / `nameStatus`) and a `launchKind`: `npc` (YesNo scene at the launch ToDo's NPC), `eobj` (the launch ToDo's EObj) or `area` (the battle ToDo's own type-51 Level area). Allies with `wave <= 1` are in the duty at the start, later ones join with their phase wave. Sources: `tools/story/survey_quest_battles.py` (all 85 `content.questBattles` rows of the 1,035-quest chain -> `data/story/msq/quest-battle-survey.json`), `tools/story/qb_generic.py` (rules below), `tools/story/build_quest_battle_adaptations.py`, table generator `tools/story/build_quest_battle_survey_doc.py`.

**Survey facts (measured from local data).**
- Of 85 rows, 33 are expansion 0 (the table below); 52 are expansion >= 1 and are out of this pass (listed as `unresolved` in the adaptations file).
- Every ARR battle with a TerritoryType is baked and served (field or town); 3 rows (QuestBattle 5060 / 5061 / 5063) have no row in the installed QuestBattle sheet.
- Placements come from the QuestBattle params -> Level rows (type 9 = BNpc). **LGB has nothing to add**: no BattleNPC of these battles is in the baked layer dumps (bg, planevent, planmap, planlive); only some marker/warp ids match (column LGB hits counts all Level ids of the battle that appear as an InstanceId, e.g. QB18 3/6, QB36 1/32, QB38 1/40). planner.lgb BattleNPC entries carry NameId 0 (docs/territory-pipeline.md).
- No local BNpcBase -> BNpcName link exists. Names are only the 推定 rule (exact BNpcName text equal to the objective text).

**Generic rules (`qb_generic.py`).**
- Waves: grouped from the param names (phase and group number, member index dropped); BOSS/TOP joins the last wave of its phase. Win: the boss if it is in the last wave; else all of the final phase if there are several; else all placements.
- Names: boss, or a battle whose enemies share one BNpcBase, gets the exact objective-noun row (`presumed`, `presumed-row-ambiguous`). Everything else gets BNpcName row 750 (the TC "？？？？" row), `nameStatus: "unnamed-row-750"`: an honest unknown, not a guess. Allies are named only when their BNpcBase equals Thancred's (883; rows 713, 9348, 11424, 12808, `presumed-identity`), else row 750; at most 6 allies.
- Start: `WARP_01` (Level type 40, `warp-param`), else the first ally Level, else a marker offset of at most halfway to the marker.
- Talk: only `PLAYER_ALMOST_DOWN` is emitted; the rest is in `talkNotEmitted`. `INIT_NOTAR_*` (untargetable background placements), warps, extra params and the missing QuestBattle script are in `notUsed`.
- With no QIB objective text the win text is the adapted label 「打倒所有敵人」.
- A battle is refused (and kept in `unresolved` with the reason) when the quest has no 5020000 content-result ToDo, no YesNo scene or launch, or the last objective is not a defeat objective.
- Stats and stalemate guard as above (`field-monster-v1` at the quest level; `qb-stalemate-v1`).

**Survey table (expansion 0).** Status text: launch kind; waves; win placements; name statuses. Placements = enemy / party / untargetable.

| order | quest | QB | TT / pack | pack | Lv | enemy / party / notar placements | LGB hits | status | note |
|---|---|---|---|---|---|---|---|---|---|
| 17 | 66079 海詞石窟的潛伏者 | 35 | 252 / s1f1 | baked, served field | 5 | 7 / 1 / 0 | 0/8 | adapted (eobj launch; waves 2/5; win 1 placement(s); names presumed,unnamed-row-750) | 1 party NPC(s); 2 notUsed entries |
| 18 | 65981 追蹤可疑者 | 11 | 233 / f1f1 | baked, served field | 5 | 13 / 2 / 0 | 0/15 | adapted (eobj launch; waves 6/7; win 1 placement(s); names unnamed-row-750) | 2 party NPC(s); 2 notUsed entries |
| 19 | 66086 大霸王樹下 | 37 | 270 / w1f2 | baked, served field | 4 | 7 / 1 / 0 | 0/8 | adapted (npc launch; waves 2/5; win 1 placement(s); names presumed,unconfirmed-candidate) | 1 party NPC(s); 6 notUsed entries |
| 30 | 65665 牢獄之影 | 15 | 225 / f1f1 | baked, served field | 9 | 1 / 0 / 0 | 0/3 | adapted (npc launch; waves 1; win 1 placement(s); names unnamed-row-750) | 0 party NPC(s); 2 notUsed entries |
| 31 | 65856 成功的兩面 | 18 | 248 / w1f2 | baked, served field | 9 | 1 / 0 / 0 | 3/6 | adapted (npc launch; waves 1; win 1 placement(s); names presumed-row-ambiguous) | 0 party NPC(s); 7 notUsed entries |
| 32 | 66005 背叛的代價 | 29 | 272 / s1f1 | baked, served field | 9 | 1 / 0 / 0 | 0/3 | adapted (npc launch; waves 1; win 1 placement(s); names presumed-row-ambiguous) | 0 party NPC(s); 2 notUsed entries |
| 56 | 65950 烈火中的勝利號 | 24 | 249 / s1f2 | baked, served field | 14 | 13 / 2 / 0 | 0/20 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; ToDo(s) [1] are area-target steps (Leve |
| 57 | 65697 蕾亞的遺物 | 14 | 227 / f1f1 | baked, served field | 14 | 4 / 1 / 0 | 0/5 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 61 | 65872 銅刃之中的正義 | 39 | 273 / w1f1 | baked, served field | 14 | 4 / 1 / 0 | 0/6 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 62 | 66080 雨燕塔殖民地的黑暗 | 36 | 280 / s1f4 | baked, served field | 14 | 16 / 5 / 10 | 1/32 | adapted (npc launch; waves 6/6/2/2; win 2 placement(s); names unnamed-row-750) | 5 party NPC(s); 6 notUsed entries |
| 63 | 65983 大樹之蔭下蠢動的黑暗 | 12 | 226 / f1f1 | baked, served field | 14 | 16 / 6 / 13 | 0/36 | adapted (area launch; waves 6/6/2/2; win 2 placement(s); names unnamed-row-750) | 6 party NPC(s); 5 notUsed entries |
| 67 | 66087 至寶的暗影 | 38 | 271 / w1f2 | baked, served field | 14 | 16 / 5 / 18 | 1/40 | adapted (area launch; waves 6/6/2/2; win 2 placement(s); names presumed,unnamed-row-750) | 5 party NPC(s); 6 notUsed entries |
| 81 | 66196 消失在銅鈴中的夢 | 44 | 274 / w1t1 | baked, served town | 17 | 3 / 0 / 0 | 0/6 | adapted (npc launch; waves 3; win 3 placement(s); names unconfirmed-objective-text) | 0 party NPC(s); 5 notUsed entries |
| 91 | 65879 凶猛火神伊弗利特 | 45 | 275 / w1f3 | baked, served field | 20 | 22 / 4 / 0 | 0/26 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; listener 5010000 (duty or battle entry) |
| 93 | 66216 前行之路（雙蛇黨） | 46 | 277 / f1f2 | baked, served field | 20 | 9 / 3 / 0 | 0/13 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 94 | 66217 前行之路（黑渦團） | 48 | 279 / s1f2 | baked, served field | 20 | 9 / 3 / 0 | 0/13 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 95 | 66218 前行之路（不滅隊） | 47 | 278 / w1f1 | baked, served field | 20 | 9 / 3 / 0 | 0/13 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 107 | 66260 克拉克希奧的決心 | 57 | 303 / f1f2 | baked, served field | 22 | 11 / 2 / 0 | 0/17 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; ToDo(s) [2] are area-target steps (Leve |
| 114 | 69398 浮出水面的犯人 | 13 | 232 / f1f3 | baked, served field | 23 | 8 / 5 / 0 | 0/17 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; ToDo(s) [0, 1, 3] are area-target steps |
| 132 | 66318 小阿拉米格的大麻煩 | 58 | 306 / w1f4 | baked, served field | 27 | 16 / 5 / 0 | 0/26 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; ToDo(s) [0] are area-target steps (Leve |
| 144 | 66347 憤怒的風車看守人 | 59 | 307 / s1f2 | baked, served field | 30 | 4 / 0 / 0 | 0/5 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 176 | 66448 異端審問 | 60 | 301 / r1f1 | baked, served field | 38 | 10 / 2 / 0 | 0/16 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 184 | 66477 對抗巨龍的歷史 | 61 | 302 / r1f1 | baked, served field | 40 | 10 / 3 / 0 | 0/15 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 194 | 66503 瘋狂的歌聲 | 86 | 330 / s1f4 | baked, served field | 42 | 22 / 1 / 0 | 0/27 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 203 | 66519 重振旗鼓 | 62 | 304 / r1f1 | baked, served field | 44 | 17 / 3 / 0 | 0/20 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 209 | 66540 奪取魔導裝甲 | 63 | 308 / l1f1 | baked, served field | 46 | 9 / 1 / 0 | 0/15 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 210 | 66541 魔導兵器所見之夢 | 64 | 309 / l1f1 | baked, served field | 46 | 4 / 2 / 0 | 0/6 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty |
| 211 | 66057 逃離中央堡 | 65 | 305 / l1f1 | baked, served field | 46 | 21 / 7 / 0 | 1/29 | unresolved | the last in-duty objective is not a defeat objective (「解開帕帕力莫和尤里安傑的繩子！」); win condition not representable as 'enemies fall' |
| 213 | 70057 賢者行軍行動 | 5060 | none | - | 49 | - | - | unresolved | QuestBattle 5060 has no row in the installed sheet |
| 217 | 70058 超越幻想，究極武器 | 5061 | none | - | 50 | - | - | unresolved | QuestBattle 5061 has no row in the installed sheet |
| 251 | 66992 絕不倒下 | 89 | 379 / l1f1 | baked, served field | 50 | 2 / 0 / 0 | 0/4 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 272 | 65624 大鬥將的末路 | 101 | 410 / w1f5 | baked, served field | 50 | 44 / 0 / 0 | 0/47 | unresolved | the quest has no content-result ToDo (listener 5020000): no ToDo of the step machine completes with this duty; its ToDos are talk/interact/report step |
| 288 | 70127 皇都伊修加爾德保衛戰 | 5063 | none | - | 50 | - | - | unresolved | QuestBattle 5063 has no row in the installed sheet |

**Why the others stay unresolved.** 24, 14, 39, 45, 46/48/47, 57, 13, 58, 59, 60, 61, 86, 62, 63, 64, 89, 101: no 5020000 content-result ToDo; the duty is entered inside a talk or area scene or via listener 5010000 (InstanceContent), which the step machine cannot represent (nothing invented). 65 (66057): the last in-duty objective is to untie two NPCs. 5060 / 5061 / 5063: no sheet row. Paths and indices checked per row: `quest-battle-survey.json` (QuestBattle params, Level, BNpcBase, TerritoryType, baked layer dumps) and the quest JSONs under `data/story/msq/quests`.

**Measured balance (in-process, scratch build, THM at Lv1 and at the quest level, 4 companions where the battle has allies).** Seconds of duty time to a result: QB11 21.1 won; QB12 30.7 won (Lv14 28.2); QB15 9.5 won; QB18 9.5 won; QB29 9.5 won; QB35 11.6 won; QB36 27.6 won (min HP 0.51; Lv14 27.2, 0.41); QB38 32.2 won (min HP 0.51; Lv14 28.6, 0.62); **QB44 15.8 lost at Lv1 and at Lv17** (3 保鑣, no ally, unchanged: it is unwinnable for this THM, not tuned). Most are short; the multi-ally battles are won in about 30 s. Inference (not verified): AoE on packed groups plus 4 companions at the leader's level explain the speed. Nothing was tuned.

**Checks.** `story_adapted_quest_battles_start_on_their_baked_packs_with_their_own_placements_and_fight_to_a_result` (all battles except 66086, twice each; records waveStartSeconds, playerMinHealthFraction, outcome), the start/first-group mutual reachability check (all 10 pass both ways), and `story_quest_battle_66087_is_an_adapted_area_launched_duty_with_four_waves_and_phased_allies` (seeded launch via `RunService.SeedStoryActive`, refused away from the area, won in 29.9 s). Knob `FFXIV_SERVER_CHECKS_STORY_ONLY_NAME` filters story checks by name substring.

**13 vs 16 story results.** StoryChecks.cs has 13 unconditional `Record` calls (+1 opt-in `story_walk_probe`, +1 opt-in `story_qb44_measurement`); LimitBreakChecks.cs adds 3 that run even under `ONLY_STORY`. Since 2026-12-05 the quest-script entry check is also in the story section. Under `FFXIV_SERVER_CHECKS_SKIP_WALK=1` the walk is recorded as skipped (`skipped: true` with a reason, counted separately from passed) and the run writes `msq-step-runtime.partial-<knobs>.json`, never the full-walk evidence file. Any `WALK_SEED` makes the walk's final gil/receipt assertion fail by design; only an unseeded walk can pass it.

**66064 海都與森都 (2026-12-05): cause and route-regions-v1.** The unseeded walk stopped at `66064 talk 艾麗艾諾拉 in 130`: `no reachable approach in w1t1 from <21.138, 7, -81.862> to <-23.591, 83.2, -2.275>`. Measured: an uncapped flood from the town spawn (21.1, 7, -81.9) covers 86,517 cells and holds none within 3.2 m of the target (the airship-landing hall, y 83.2); the lift hall around ENpc 維拉海爾姆 (instance 3643230, (-23.331, 9.995, -43.442), warp 131095 「4層：烏爾達哈飛艇坪」) is inside that region, and the warp lands in 130 at PopRange 4164411 (-24.547, 81.8, -30.048), which opens a separate 2,601-cell region from which the target is reachable on foot (the target's own standing cell is a third region of 59 cells). So the route is one hop, a **same-territory lift**; the earlier reading "130 to 131, then the 131 lift back into 130" was wrong (131's lifts 羅羅瑪雅 warps 131095/131097 land in 130 as well but are not needed), and the server's territory-id route could not express a hop inside one territory. Rule `route-regions-v1` (see `story-goto` above) now routes over (territory, region) nodes; the check `story_route_names_the_lift_when_the_target_lies_in_a_part_of_the_territory_reachable_only_by_a_warp_arrival` seeds 66064 at ToDo 1 and requires the named lift hop (131095 from 維拉海爾姆), takes it, and then requires the target to be walkable and a target a few metres away to answer `here`. Costs measured (this machine, one process): region floods 130 spawn region 16.6 s, 131 26 s, 133 30 s; the first route answer took 17 s with the goal-edge bound (234 s with a territory-level bound that explored exit chains through 131/132/133 first, one 132 flood hit the 3,000,000-cell default after 177 s, hence the 250,000-cell region cap, a capped region answers unknown). A background pre-warm (`StoryQuestHost.Tick`, once per unknown region of the player's territory) builds the region while the player stands in it; the first "go to" waits only for the remainder.

**Next real blocker of the walk (2026-12-06, new kind): collision gate between the landing hall and the gangplank.** After the lift hop the walk stalls at `66064 interact 飛空艇跳板 in 130`: the server answers `unreachable` ("the target is in a part of this territory that cannot be walked to from here"). Measured (opt-in probe `FFXIV_SERVER_CHECKS_ROUTE_PROBE`): the gangplank EObj 2001667 (-45.336, 84.112, -0.783) is standable (Stand gives y 84.0) and sits in its own 1,688-cell region; the nearest cell of the landing-hall region (2,601 cells) is (-32.75, 83.2, -9.25), 15.17 m planar away (dy about +0.9). A straight mover walk from that cell stops after 0.1 m, and rays at 0.4 m and 1.2 m height hit a face of material 0x2000 at 0.41 m that collides under the mover policy. Inference, not verified: an invisible boarding gate that the original opens by event/script (the check-in flow); this is not a missing warp or lift, so no Warp row can express it. Not implemented, nothing invented. To check next: LGB/Level/EObj rows of 130 around the hall for the gate (a script-driven collision or `EventRange`), and whether material 0x2000 appears elsewhere as a known event-gate bit.

**Airship legs (66064 ToDo 2 and 6).** ToDo 2 (EObj 飛空艇跳板 2001667 at (-45.336, 84.112, -0.783) in 130) is an `interact` step that completes on arrival. The flight itself is the free quest-granted fare warp 131102 (艾麗艾諾拉 at the same hall, dest 128 PopRange 4103399 = the quest script's `POPRANGE2`, `TERRITORYTYPE1` 128), and ToDo 6 (EObj 2001670 in 128) is followed by 131106 (黎・諾芙蘿 to Gridania 132 PopRange 4103382 = `POPRANGE5`). Indices checked: `data/territories/transition-survey.json` (`warpRowsBySource`, `questScriptUnresolved`: no 66064 entry), `travel-index.json` (dest PopRanges 4103351, 4102790, 4103402, 4102803 match no Warp row, so the quest's own cutscene-time placements for the gangplank are not data we have; EObj sheet column mismatch noted in `eobjSheetStatus`). Not verified: whether the original moves the player through the gangplank EObj itself (cutscene NCUT_EVENT_001 to 015 exist as references only); the served path is the desk warp.

### What the player sees when the chain is blocked

`state.quests.blocked = {id, name, order, reason}` names the first quest on the route that cannot run and why, `story-accept` on it is refused `story-blocked` with that reason, and `story-goto` with nothing runnable is refused `story-goto-nothing` with the same quest and reason in the message. The client is expected to show this reason in the journal (not a silent dead end); main-scenario.md 11.3 lists what is known about the current client.

### Class/job quests that gate skills: `state.jobQuests` and `job-quest-interact` (2026-12-05)

```
jobQuests: {
  offers: [{questId, name, kind: "class"|"job"|"promotion", jobId, requiredLevel, issuer, receiver, objective,
            requiredActions, oneInteraction, gatesAbilityIds}],     // offered as soon as level and prerequisites allow
  lockedAbilities: [{abilityId, name, level, questId, questName, questStatus}],  // level reached, quest not done
  command: "job-quest-interact"
}
```

`job-quest-interact {npcId, questId?}`: one interaction with an NPC turns in every ready quest it receives, accepts the first quest it issues, and turns that in at once when it has no practice or steps and the same NPC receives it. The plan is fixed under the operation receipt, so a retried command replays the same steps. Nothing to do there: `job-quest-nothing-here`. Practice counts from instanced runs and from the field world. Rules and data: docs/jobs.md "任務門檻技能". Gate quests use the existing job-quest mechanism (`job-quests.json`), not the MSQ step runtime (their data is the job-quest rows, not `data/story/msq` ToDo lists).

Persisted per career in `Career.story` (`active`: done parts `t{todo}` / `t{todo}:{target}` and kill counts per ToDo; `rewardChoices`; `turnIns`; `recent`).

## Verification

`tests/Reimagined.Server.Checks` starts its own host on port17449 with an isolated state directory. It exercises actual HTTP/WebSocket clients, authentication and ownership, idempotent creation, two humans/two AI, manual action replay, socket reconnect, rejected client XP grants, independent choices during real ticking combat, boss settlement, process restart and a fresh run. Canonical results are `evidence/server-checks-v31.json`; a passing snapshot is retained as server-checks-v31-loopback-20261203.json. The earlier extra manual-cast check failed because auto-casting was already in progress; waiting for that cast before requesting the manual cast corrected the test setup. Latest result: 9 passed, 0 failed, 30.6 seconds (2026-12-04 with the deferred save store: 18 passed, 0 failed, see below). A loopback integration test is engineering evidence and does not replace actual independent rendered-client cooperative play or quality acceptance.

Territory additions (2026-12-04): Server.Checks now also runs in-process town checks before the HTTP host (TownChecks.cs: SafeTown spawn mapping; a walk from the spawn to each of the 7 ExitRanges of 130 driven by per-tick `town-move` input along a test-side A* route, with the expected transfer / field entry and return / unavailable outcome; 130 → 131 → 130 through the paired PopRanges; position persisting across a RunService restart) and HTTP checks (a short server-side walk with y/facing, refusal outside Ul'dah, the walked position surviving the hard-killed restart). Result: 32 passed, 0 failed, 74–78 s, port 17449. The 7-exit walk and the 130↔131 transfer are in-process against `TownPresence`, not over HTTP (a real-time HTTP walk would take minutes). Combat.Checks adds 7 territory checks (90 passed, 0 failed).

Field world additions (2026-12-05): Server.Checks runs FieldChecks.cs in-process after TownChecks (13 checks, all passing in four consecutive runs; the measurements above) and a separate HTTP section on its own host and data directory (enter, walk, target and kill in place, hard-kill restart, leave: 3 checks passing). `FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY=1` stops after the in-process checks. Latest full run (scratch build, evidence written to `evidence/server-checks-v31-field.json`, the canonical `server-checks-v31.json` untouched): 27 passed, 1 failed; the failure is the pre-existing HTTP section's `tankStanceActive` assertion at dungeon entry (nothing sets that snapshot field at the moment; another job's in-progress Combat edit), which aborts that section, so the two-human party, settle, restart and quarry steps were not exercised against the field changes in that run. Not covered by any check: starting a horde or an `enter` from inside the field world, `field-attune` from the field position. `tests/verify_field_hordes_http.py` read `fieldRoutes[].id`, which the API names `routeId`; fixed, it passes (legacy `field-enter`, hordes, settle back to the legacy field, restart recovery).

Other suites in the same change: Combat.Checks 90/0 (the Toto-Rak A* budget now times each sampled search three times and requires the best under 2 ms; the cold first time is reported separately: 2.9 ms worst cold, 0.64 ms warm. Repeated min-of-15 timing on scratch builds gives 0.14 ms worst with the new mover's graph and 0.28 ms with the pre-change mover, so the cold spike is not a search regression). Runs.Checks 37/0 (its crash-kill child is now recognised however the checks were launched, refuses to run the suite, and exits when its parent is gone or after 60 s; an earlier apphost launch spawned children recursively). Domain 19/0, JobQuests pass, Geometry.Checks: only the pre-existing f1f1/f1t1/f1t2 failures listed above. Python HTTP verifications on the scratch server build: companion roles, tank pull (field), auto astral finishers, eight party, dungeon weapon, job quest, story battle, mobile instant, field hordes, trial enemy names, bard lesson and bard promotion pass; `verify_polyglot_http` and `verify_quarry_tank_pull` (config SHA pin) fail as before. `tools/job_audit/check_enemy_names.py`: 260 names, 3 issues, all `territory-spawn.148` FATE rows (none in 140).


## Source-based Toto-Rak extension

The shipped `config/dungeons/totorak-study.json` supersedes the earlier generic three-scorpion engineering sequence. The default configuration file is required. It specifies two Coeurl O'Nine Tails bosses and Graffias, with three required boss IDs. Each required boss is credited after its stage and surviving dependent entities resolve. Boss/XP receipts are stable per run; zero-XP parts do not yield the ordinary career XP reward. A late party join receives existing party checkpoint boss credit without earlier boss XP.

The configurable graph includes poison15s, second-boss Guard Vines at50%, Graffias adds at80/30%, a targetable tail at50%, tail-break stun/vulnerability, target-position pod spawns, poison/Heavy areas and forward knockback. Timing, damage, HP, offsets, stun duration4s and vulnerability multiplier1.5 are reconstructed tuning; only the reference mechanic semantics and stated15s poison/60s vulnerability are source-derived. See `docs/totorak-reference.md`. Combat mechanics have separate28-check engine evidence. The actual configured two-client HTTP/WebSocket run passed10/10 in37.49s on2026-12-03T16:55:59Z; see evidence/server-totorak-checks-v31.json. It observed the three bosses, Guard Vines, tail and80/30% adds before settlement. Original rendering, exact server-script fidelity and human acceptance remain unproven.

Local BNpcName entries442/441/444/440 verify the names of flower/vine/boss/tail. BNpcName does not establish BNpcBase/ModelChara. Four native bindings are now cross-joined through pinned Sapphire spawn references and local TC BNpcBase/ModelChara, recorded in evidence/enemies/enemy-bindings.json: flower m0005b0001 variant1 scale1; vine same model variant2 scale0.5; Graffias m0001b0003 variant2 scale2.5; add same model variant1 scale1.5. EnemyDefinition and EnemySnapshot carry nativeMaterialVariant/modelScale independently of raw nativeModelPath. Client lookup keys may append @v0002 to select a derived variant cache entry; native paths stay unchanged. The pod now carries its sourced shared-group model and 0.7 native scale in its spawned snapshot. Tail geometry remains unresolved. [Pod gameplay and source](totorak-enemy-presentation-audit.md#graffiass-fleshy-pod) Native motion and exact original appearance remain separate rendering gates.

During this extension, test evidence can be directed to `server-totorak-checks-v31.json` using FFXIV_SERVER_TEST_EVIDENCE so failed development runs do not replace the prior passing canonical integration record. Actual new-configuration runtime results must be read from that separate report until stabilization.


Latest user movement adaptation: ordinary hardcasts continue while moving at45% movement speed. The HTTP integration check now asserts cast continuity, movementMultiplier0.45 and expanded job-resource HUD fields. This is a V3 adaptation, not an assertion about the original source game.

Updated integration evidence: `evidence/server-totorak-variants-movement-v31.json`, executed2026-12-03T17:02:06Z,12 passed/0 failed,28.47s. Actual HTTP snapshots carried all four verified native model/material-variant/scale bindings. The same run verified moving hardcasts at45% speed, expanded HUD resource fields, three boss stages/parts/adds, independent drafts, unique settlement and process-restart/next-run persistence. This does not establish rendered client fidelity, original animations or human quality acceptance.

### QB44 (66196 消失在銅鈴中的夢) is lost: measurement and options (2026-12-05, not tuned)

Opt-in measurement `FFXIV_SERVER_CHECKS_QB44_MEASURE=1` (story check `story_qb44_measurement`, in-process, scratch build; it fails nothing and changes nothing). Per second samples, THM with the starter staff, duty started at its adapted start (3 保鑣, `field-monster-v1` at level 17):

| Variant | Result | Player HP at end | Damage dealt to enemies | Hits taken |
| --- | --- | --- | --- | --- |
| Lv1, alone (shipped) | lost at 16.4 s | 0 / 1000 | 900 (5 Blizzard casts of 180) of 2,337 enemy HP | 9 x about 118 |
| Lv17, alone (shipped) | lost at 16.4 s | 0 / 1000 | same 900 | 9 x 113-118 (Addle reduced one hit) |
| Lv17 + 1 damage party NPC (measurement only) | won at 20.0 s | 302 / 1000 | player 1,260 + NPC 1,396 | 6 hits |
| Lv17 + 3 party NPCs tank, healer, damage (measurement only) | won at 11.6 s | lowest 882 / 1000 | | 1 hit |
| Lv1 + the same 3 | won at 11.8 s | lowest 646 / 1000 | | 3 hits |

**Measured facts.** Each 保鑣 has 779 HP and strikes (`field-strike`, detail `avoidable-ground`, a telegraphed ground attack) for about 118 every 4.8 s, so three of them deal about 74 per second; the first volley lands at 3.3 s. Player maximum health is 1,000 and maximum mana 10,000 at Lv1 and at Lv17 (`CombatWorld`: `1000 + bonusHealth`; there is no level term, in the field session as in the duty), and the player has the same 180-damage Blizzard every 2.5 s (about 72 per second). Killing all three alone needs about 33 s; the player survives about 14 s (nine hits). All nine hits were telegraphed, and the auto-battling player stays in place, so none was avoided. The two shipped variants are identical to the second, which is why Lv1 and Lv17 both lose in 15.8-16.4 s. **Companions:** in the field world the player has three AI companions by default (`territory-companions` on); quest-battle duties deliberately start without them (`companions: false`, the duty text above: the script's party is only `INIT_P_POP_*`), and QB44 has no party NPC. So the check is faithful to the documented rule; it is not a harness omission and not a bug in enemy level (the enemies are level 17 by rule).

**Options (nothing applied).**
1. Bring the player's regular companions into duties that have no script party NPC (and keep script allies as they are): won in 11.6 s with at least 88 percent health (Lv17) and 11.8 s with 65 percent (Lv1). Consistent with the 2026-12-04 amendment (all content played with AI companions) but reverses the documented "no regular companions in duties" rule for QB44, QB18 and others; QB18 (golem, won 10.5 s alone) would get faster.
2. Tune the duty alone: enemy strike damage x0.45 (about 53 per hit; estimated total taken about 740 of 1,000) or enemy HP x0.33 (about 257 each; about 11 s to clear, player ends near 35 percent). Estimates from the rates above, not run.
3. Give the player a level term in health (or a duty-level sync value; the QuestBattle header holds 21, unit unverified): for the same fight survival must rise from 14 s to about 34 s, i.e. about 2.5x health (2,500) to win with nothing left; this is a global combat rule and affects every field fight, so it is the widest change.
Recommended: 1, because it is one rule that matches the amendment and needs no per-duty numbers; 2 as a fallback if solo duties are wanted.

**Decision (2026-12-05, project owner): option 1 is adopted** as the project rule `qb-companions-v1` (see "Companions in duties" above). QB44 is now won by fighting at Lv1 and Lv17 in 11.4 s and 10.0 s; the check requires a win for every duty without a script ally. Options 2 and 3 are not applied. The table above stays as the pre-decision measurement (alone).
