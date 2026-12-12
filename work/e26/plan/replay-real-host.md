# Replaying the live sessions against the REAL .NET rules host (spec only, 2026-12-12)

Status: DESIGN ONLY. I edited no file and started nothing: no host, listener, build or game. Everything said below about host answers is
either MEASURED from code or the live rules log (file:line), or OPEN until the harness first runs. A passing replay only shows that the
Python front and the real host agree with each other and with the logged bytes. **It never shows how the client behaves.**

Labels: MEASURED (file:line) = read in code, data or a log. INFERRED = deduced, not read. OPEN = unknown until run.

## 0. Why

`work/original-client-run/test_live_replay.py` replays the owner's 2026-12-12 client packets into `event_flow.EventFlow`. Its rules side
is a hand-written Python model (`class Rules`, test_live_replay.py:73-127). The file says so itself: "whatever the real host answers is not
tested here" (test_live_replay.py:74-75, :14-16). Every quest-result byte the checks compare (UpdateQuest seq/acceptJob/vars, the
completion, the intro counters) comes from that model, not from `Reimagined.Runs`. The aim is to run the same packets against
`Reimagined.OriginalFront` (Bridge → RunService), offline, with no fixed port and a throwaway save.

## 1. What exists today (MEASURED)

| Item | Where | What it gives us |
|---|---|---|
| Host process + loopback socket test | work/original-client-run/test_bridge.py:12-13 (DLL `work/original-front-build/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll`), :266-282 | `Popen([dotnet, DLL, --project-root, --state <mkdtemp 'of-bridge-test-'>, --port free_port()])`. It waits for the `READY` line, then a daemon thread drains stdout (:277-280: "a full pipe blocked the host mid-test"). It ends with terminate, wait 10 s, kill and rmtree (:366-375). This is the pattern to copy. |
| free_port | work/original-client-run/test_lobby_b.py:11-12 | bind(127.0.0.1, 0), read the port, close. There is a race window between close and the host's bind. |
| Host CLI | src/Reimagined.OriginalFront/Program.cs:38-61 | `--port` (default 54996; 17431/54994/54995 refused, :50-51), `--state` (default `<root>/state/original-client` = **the owner's save**, :52), `--territory` (default 140 = a field), `--seconds N`, `--no-auto-engage`. |
| READY line | Program.cs:32 then :33 `bridge.Serve()`; listener created at :3385-3387 | **`READY port=` is printed BEFORE the socket binds.** It echoes the argument, not the bound port. So `--port 0` would print `READY port=0` and the real port could not be found. READY does not mean "listening". RulesLink.connect already retries (bridge_front.py:363-376). |
| Listener | Program.cs:3385-3387 | `TcpListener(IPAddress.Loopback, port)`, `ExclusiveAddressUse = true`. Loopback only, so there is no hijack of a port already bound. |
| One front per process | Program.cs:3425-3430 (`if (a.Seconds <= 0) break;` at :3428) | On front close, `if (a.Seconds <= 0) break;`, so the process exits. With `--seconds N` it waits for a new connection until N s. It **loops on** after `bye` (:3419), so N is also the orphan cap. |
| Shutdown persist | Program.cs:3450-3454 | Dispose runs `fields.PersistAll` and `runs.Dispose`. A killed process skips this, which is harmless with a temp save. |
| Save lock | src/Reimagined.Runs/SaveStore.cs:454-460 | A lifetime `.lock`: "Only one authority may own a save". Two hosts on one state dir fail loudly, so a dir per run is required, not optional. |
| Save location | Program.cs:164-166 (`<state>/careers.json`), :1579 (`<state>/howto-seen.json`), QuestTrial.cs:82-84 (only with OF_QUEST_TRIAL) | The OriginalFront writes nothing outside `--state` on this path. Runs/Server write only through SaveStore.cs:443/473 (same dir) and Server/SessionStore.cs:39 (the HTTP server, not used here). |
| Magic state-dir names | Program.cs:309-312 (`of-selftest-*` → fixed nonce), :569-572 and :1690-1693 (test aids only under `state/original-client-runs/` or `of-selftest-*`) | Use the prefix **`of-replay-`**. It gets no special treatment, which is what we want. |
| In-process pattern | OpeningExitChecks.cs:24-34, :199-211; Program.cs:3647, :4060-4075 | `new Bridge(a with { StateDir = ... })`, `Handle(JsonObject)`, `Drain()`. The `select` shape: careerId, name, job, classJob, startTerritory 130, startPos home aetheryte (-144.305,-3.155,-163.06), weaponItem, openingTerritory. A quest-op is `{type, ctx, op, questId, npc, choice}`. |
| Suite runner | work/e14/run-suites.sh:31 (`FFXIV_SERVER_TEST_DLL` export precedent), :71 (selftest), :75-77 (every `test_*.py` in original-client-run is run) | A new `test_*.py` is picked up automatically. It must SKIP cleanly when no DLL is given. |
| Front → rules glue | bridge_front.py:363-380 (connect: source port must avoid 54992-54996 and 17431, then `hello`), :386-395 (`select`), :496-501 (select fields), :728-733 (527 → `zonejump{exitId}`), :921-931 (step.rules sent as is; step.travel → travel-op), :997-1004 (after `completeFlag`: `quest-sync`) | The harness has to copy exactly these pieces of BridgeConn. |
| Host message cases | Program.cs:693 hello, :697 select, :718 ready, :770 quest-sync, :774-792 quest-op/aetheryte-op (+ :780 `OpeningExitOnAccept` after the answer), :834 zonejump → :1791-1805 `ZoneJump` (field exit box / `TownExit` / :1809 `TravelZoneJump`) | Routing. The `zone` message after an opening accept is emitted inside the same `Handle` call as the quest-result (:777-780), so it arrives in the same Drain batch. |
| Quest ops have no territory check | QuestHost.cs:94-122, :137-141 | attune and intro-todo do not look at the host's current territory. Zone order is therefore not *required* for credit, but the replay keeps the live order so that the `zone`/travel answers are exercised. |
| Opening refusal | TravelHost.cs:28, :96-100; Program.cs:244-245 | With OF_OPENING=1, zone-line, teleport, return and aethernet are refused in 182 with `reason "opening-territory", code 4`. |

Live host record of the session being replayed: work/original-client-run/logs/play-1797094550-rules.log (63 lines, git-ignored, local).
- :1 `QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=- OF_QUEST_CUTSCENE_FLAGS=0 OF_QUEST_TEST_AID=- ...`
- :2-5 OPENING territories 182/183/181. :8 INTRO quests `65621,65644,65659,65660,66104,66105,66106`. :15 `READY port=54996`.
- :21-23 `CHARAMAKE created career ... PGL ... weapon item.1680`; `OPENING start: ... -> territory 182 at (40.21,4.00,-151.39) facing -1.659`.
- :30 `level-shown after quest: Lv1->2 exp 0->33`. :62 `Lv2->3 exp 33->11`.
- :32-33 `OPENING exit: quest 66105 <name> accepted in 182 (issuer 1003988 @182, receiver 1001353 @130) -> city 130 at (21.54,7.00,-80.79)`; `TRAVEL arrive (opening exit)`.
- :38 `TRAVEL zonejump 2377075 -> travel-result ... accepted false, reason "unknown-exit"`.
- :46-47 `TRAVEL zonejump 2377064 -> accepted, territory 131 at (100.439,4,-103.41) rot 0.7527`.
- :58-59 aethernet → 130 (-144.305,-3.155,-163.06).
- **Encoding:** the non-ASCII names in this log (:21 character name, :32 quest name) are not UTF-8 bytes; the console code page is OPEN. The quest name 冒險者入門 comes from data/original-client/quests/playable.json (66105), not from the log. So the harness must read host stdout as **bytes** (or `errors='replace'`) and match only ASCII tokens. A strict UTF-8 decode would raise in the drain thread, the pipe would fill and the host would block (the test_bridge.py:277-280 failure).
- The rules log has **only two** `TRAVEL zonejump` lines (38, 46) for five zone changes. The other changes (140→130, 131→141, 141→131) went through a path that prints no TRAVEL line. This matches docs/original-client-play.md:4511 ("各換區由哪一條路徑處理仍 OPEN").
- **Position-driven exits (MEASURED code, Program.cs:1856-1871):** each Tick, a town character whose last reported `pos` (`townFeet`) lies inside a town exit box is moved by `TownExit` (:1867-1871, armed again once it is outside). A field character is moved by the field exit rule (:1856-1866, `TerritoryOf` changes). The front forwards every client position report as `pos` (bridge_front.py:721-723) *before* it forwards the 527 (:728-733). In rules.log, :37 (`CLIENT-TIMED ... tick 64111`, field entry) and :39 (`HOLD field ... tick 64112`) bracket :38 (`zonejump 2377075 -> unknown-exit`). So the host was most likely already in 140 because of `pos` when the 527 came. ZoneJump then found no 140 exit 2377075 and the travel lane answered unknown-exit (INFERRED from this order plus Program.cs:1793-1797). **Replaying the 527 alone does not replay the live path.**

Zone lines (MEASURED data/original-client/travel/zone-lines.json `zoneLines[]`):

| exit | from | to | dest position | live (docs/original-client-play.md:4511) |
|---|---|---|---|---|
| 2377075 | 130 烏爾達哈現世回廊 (candidates include 182) | 140 西薩納蘭 | (461.61, 95.87, 158.40) | changed zone; rules answered unknown-exit after the front was in 140 |
| 2369965 | 140 西薩納蘭 | 130 烏爾達哈現世回廊 | (-171.65, 13.99, -14.04) | changed zone, no TRAVEL line |
| 2377064 | 130 (candidates include 182) | 131 烏爾達哈來生回廊 | (100.44, 4.00, -103.41) | accepted (rules.log:46) |
| 2376287 | 131 | 141 中薩納蘭 | (23.51, 17.59, 566.50) | changed zone, no TRAVEL line |
| 2372279 | 141 中薩納蘭 | 131 烏爾達哈來生回廊 | (152.68, 4.00, 40.74) | changed zone, no TRAVEL line |

## 2. Transport options

| Option | Host change | Port race | Isolation | Verdict |
|---|---|---|---|---|
| A. Subprocess + `free_port()` + `--port N` (as test_bridge.py) | none | small window, see guards | temp `--state` | **Phase 1: works with the tree as is** |
| B. `--port 0`, host prints the bound port | Program.cs: bind before READY, print `((IPEndPoint)listener.LocalEndpoint).Port` | none | same | **Phase 2: proposed patch (small)** |
| C. `--stdio`: newline JSON on stdin/stdout, diagnostics moved to stderr | Program.cs: a second Serve loop, `Console.SetOut(stderr)` | no socket at all | same | later, if B is refused. Bigger change: every `Console.WriteLine` becomes stderr. |
| D. In-process .NET: new tests/ project or self-test `--replay <jsonl>`, replaying a front→rules transcript through `Bridge.Handle/Drain` | new project referencing OriginalFront (an Exe; a ProjectReference to it is allowed, INFERRED) | none | `a with { StateDir }` | complementary. It cannot run event_flow (Python), so it replays a transcript written by A/B. Good for a deterministic golden of host answers only. |

Phase 1 guards for A (no host edit):
1. Choose the port with `free_port()`, retrying while it is in {54992..54996, 17431} (bridge_front.py:369-371 list plus Args :51). Never use the default 54996, so an owner's live session is never touched.
2. After `READY`, connect with retry (≤ 15 s). If the process has exited (bind failed: `ExclusiveAddressUse`), restart on a new port, at most 3 attempts.
3. **Identity check against a foreign listener in the window.** After connecting, our socket's local port must appear in the host's stdout line `FRONT connected 127.0.0.1:<ourport>` (Program.cs:3400) within 5 s. Otherwise close and FAIL as harness error "connected to another listener". Our own source port is chosen as in bridge_front.py:367-372.
4. Use `--seconds 900` as an orphan cap. The harness also terminates the process in `finally`, then waits 10 s and kills.

Phase 2 patch (proposed, not made): in Program.cs:31-33, construct the listener in a `Bridge.Bind()` before printing READY and print the real port. `Serve()` uses the bound listener. `--port 0` then needs no reservation check (0 is not in :51). The READY line keeps its format `READY port=<n>`, so test_bridge.py and the launchers are unchanged. The harness reads `port=` from READY and skips guards 1-3 (guard 3 can stay as cheap insurance).

## 3. Isolation of save state and environment

- **State dir.** Use `tempfile.mkdtemp(prefix='of-replay-')` (system temp, like test_bridge). The harness REFUSES to start (FAIL, not SKIP) if the resolved `--state` lies under `ROOT/state` or equals Program.cs:52's default. It passes `--state` always; the argument is never omitted. rmtree in `finally`. With `REPLAY_KEEP=1` it keeps the dir and prints the path.
- **One host per run, one career per scenario.** `hello` (Program.cs:693-697: `EmitEntered` for the character Load attached; what Load attaches in an EMPTY state dir, and in which territory, is OPEN, because the tail of Load and `EnterTerritory` were not read), then `select` with a fresh `careerId` per scenario (`rp-<scenario>-<n>`, regex Program.cs:2496 `[A-Za-z0-9_.:-]{1,64}`). A new career + `openingTerritory 182` is the only way into the opening (Program.cs:2447-2460, OpeningSelect: `created && at is null`). Careers share one careers.json but have independent quest logs, attunements and locations. Host-instance state carried across selects (outbox, `shown`, openingExit pending): `select` clears shown/party (Program.cs:698-699). Per-instance switches are read once (Program.cs:103-111), so scenarios needing different HOST switches need another process. None of the planned ones do: OF_QUEST_SCENE_FLAGS (control 3.5) is front-only. MEASURED: `rg OF_QUEST_SCENE_FLAGS src` has no hit at all.
- **Start territory.** Use `--territory 130` (a town; INFERRED, OPEN whether Load accepts a town start territory, so fall back to the default if it fails). The default 140 put the live start character in a field world from tick 2 (rules.log:16 "HOLD field until the client is ready (tick 2)"). Also `--no-auto-engage`.
- **Child env.** Build it from scratch: `os.environ` minus every `OF_*` key, then add only host switches. Live host set (rules.log:1): `OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_CUTSCENE_FLAGS=0`, nothing else. Add `OF_FIELD_NONCE=replay1` for the field legs (Program.cs:309-314) and `DOTNET_CLI_HOME=<root>/work/engine_route/dotnet-home` (test_bridge.py:268). **Check:** parse the host's `QUEST switches:` line into `K=V` tokens. The four live values must match rules.log:1 and every other token must be `-`. This survives a new name being added to IntroTour.cs:61, and it proves that no shell switch leaked in.
- **Front env** (in the Python process, exactly as test_live_replay.py:20-27): pop all `OF_*`, then `OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_CUTSCENE_FLAGS=0 OF_QUEST_SCENE_FLAGS=1 OF_OPENING_ENTER=arg`.
- **Stdout.** Send it to `<state>/host.out` through a drain thread (test_bridge.py:277-280). Read it as **bytes** (`Popen(..., stdout=PIPE)` without `text=`) and decode with `errors='replace'`. Checks match ASCII tokens only. Host encoding: OPEN (see §1, rules.log:21/:32).
- **DLL.** Read the path from env `FFXIV_ORIGINALFRONT_DLL`, falling back to the test_bridge path. If it is missing: print `SKIP real-host replay: no DLL` and exit 0. If it is older than the newest `src/Reimagined.{OriginalFront,Runs,Server,Combat,Domain,Geometry}/**/*.cs`: SKIP (exit 0) unless `REPLAY_ALLOW_STALE=1`. The test never builds. (Today the test_bridge DLL is 14:49:18 and Program.cs is 14:47:44, MEASURED `ls` 2026-12-12. Other agents keep editing src, so stale is the normal case outside run-suites.)
- **No network beyond loopback.** The host binds only Loopback (Program.cs:3385). The harness connects only to 127.0.0.1.

## 4. Answer loop (RealWorld, same API as test_live_replay.World)

`RealWorld.send(t, op, hex)` returns the same dict shape (`packets, rules, finished, notes, plays`) plus `host=[every host message seen]`
and `zones=[zone msgs]`.
1. Call `fl = flow(cur_territory)`. Flows are built only after a `quest-state` was applied to the shared `QuestMirror` with `apply_sync`. The mirror is never seeded by hand (no `mirror.level/job_id/completed =`).
2. Call `st = fl.on_client(op, bytes)` and record packets. For each `r` in `st.rules`, send it as is (ctx comes from event_flow.py:755-760). Then wait (≤ 10 s) for a host message with `type in {quest-result, aetheryte-result, shop-result}` and `ctx == r.ctx`. Everything that arrives meanwhile is routed by type:
   - `quest-update` → `fl.on_rules` (unsolicited, event_flow.py:889-894).
   - `zone` → append to `zones` and set `cur_territory = m.territory`. Then send `quest-sync` and apply the `quest-state`. BridgeConn does this at zone-in (bridge_front.py:804). **Its zone_change packets are NOT replayed.**
   - `level`, `stats`, `inv*`, `log`, `travel-*`, `entered`, `mode` and anything else → recorded only.
   - Then `st = fl.on_rules(answer)` and loop (≤ 20, as World).
3. After a `quest-result` with `completeFlag`, send `quest-sync` and apply the result (bridge_front.py:1002-1003).
4. For `st.travel` entries, send `travel-op` with a fresh ctx (bridge_front.py:925-929) and wait for its `travel-result`.
5. A settle drain of 300 ms after each step catches a `zone` that is not in the answer batch (field exit legs).
6. `RealWorld.zonejump(exit_id)` sends `{type:'zonejump', exitId}` (bridge_front.py:733). It waits ≤ 10 s for `zone` or `travel-result`, and ticks happen in real time inside Serve. For a field territory, it first sends `ready` (Program.cs:718), because the field is held until the client is ready (rules.log:39-40 "HOLD field ... released: client ready"). Whether the hold blocks the exit box: OPEN.
7. `RealWorld.pos(x,y,z,rot)` sends `pos`. In town it sets `townFeet`, which the opening exit uses as the arrival point (Program.cs:2486-2488).

Every message both ways is appended to `<state>/transcript.jsonl` (`{"dir":"front>host"|"host>front","t":...,"m":...}`). That file is the input for option D.

## 5. Replay scenarios (exact order; payload constants are those of test_live_replay.py:189-213 with their log lines; see §6 item 1, because test_live_replay.py cannot be imported: it runs its checks and calls `sys.exit` at import)

Common start, scenario setup `S(name)`: `select{careerId:'rp-'+name, name:'Replay', job:'PGL', classJob:2, startTerritory:130, startPos:[-144.305,-3.155,-163.06], weaponItem:1680, openingTerritory:182}`. classJob 2 = acceptJob in log3:2535. Weapon 1680 is from rules.log:21. The startPos is the home aetheryte (Program.cs:4062 comment). Then `quest-sync`.

| # | Scenario | Inputs | Checks (label) |
|---|---|---|---|
| R0 | Host identity | start | `QUEST switches` tokens: the four live values are as in rules.log:1 and the rest are `-` (MEASURED). OPENING lines name 182/183/181 (rules.log:2-4). INTRO line lists `65621,65644,65659,65660,66104,66105,66106` (rules.log:8). `FRONT connected` shows our port (harness). |
| R1 | Opening entry | `S('open')` | `entered.territory == 182` at (40.21,4.00,-151.39) facing -1.659 ±0.01 (rules.log:22-23). quest-state has no active quests and none completed (OPEN: whether the state carries something). The 506 (`P506`) through `send(182,506,…)` sends **no** host message and gives `EventStart, EventFinish` with arg 182 (same as model 1.2-1.4). |
| R2 | 66130 decline | `S('decl')`, TALK_66130_ISSUER, RET_66130_S0_DECLINE | No quest-op is sent. After `quest-sync`, 66130 is in neither active nor completed (real host, OPEN until run). PENDING logic as in model 2.5. |
| R3 | 66130 accept + hand-in | `S('main')`: ISSUER, S0_ACCEPT, S1, S2, then REPORT, S4, S5 | The real `quest-result accept` gives UpdateQuest prefix `000000005202ff000200000000000000` (log3:2535; **first test where this comes from Runs, not the model**). Scenes 1 and 2 give EventFinish. Scene 4 flags 0xC02. Complete gives `UpdateQuest, QuestCompleteFlag(5202010100000000), QuestTracker, EventFinish`. A host `level` message Lv1→2 exp 0→33 (rules.log:30; exact message shape OPEN). `quest-state.completed ∋ 66130`. |
| R4 | 66105 accept + opening exit | same career: `pos(21.54,7.00,-80.79,-0.228)`, TALK_66105_ISSUER, S0, S50 | The answer batch is `quest-result` (accepted, seq 1, acceptJob 2, UpdateQuest prefix `00000000390201000200000000000000`, log3:3743) then **one `zone` to 130 at (21.54,7.00,-80.79)** (rules.log:32-33). The front packets are as in model 4.3. `cur_territory` becomes 130. |
| R5 | Aetheryte + guild in 130 | TALK_66105_AETH, S1, S2, TALK_66105_GUILD, S3 | `aetheryte-result accepted, newlyAttuned true, id 9`. intro-todo aetheryte 9 → vars[:3] == [0,1,16] (log3:5683-5688). Guild 1001286 → [1,1,16] (log3:6482-6487). Both are real-host counters. |
| R6 | Zone lines, live order (characterization) | Each exit is run in two variants, each on its own career prefix. **(a)** `zonejump` only. **(b) INFERRED**: `pos` at the 527 point, wait ≤ 2 s for a pos-driven `zone`, then `zonejump`. Only 2377075 has its point hard-coded: ZONEJUMP_527 (-180.24,14.0,-13.44), log3:7771. For the others, use the exit box `position` from zone-lines.json (INFERRED, OPEN until the front-log points are hard-coded). Order: 2377075 in 130; `ready`; 2369965 in 140; 2377064 in 130 | 2377064 (a): `travel-result accepted, territory 131 (100.439,4,-103.41) rot 0.7527` plus `zone` 131 (rules.log:46-47, **asserted**). For all others **record, do not assert a path**: `INFO path exit <id> variant <a/b>: zone→<t> via {pos-tick|travel-result|refused}`. rules.log:38 `unknown-exit` is reproducible only by variant (b), i.e. a 527 that arrives after the pos-driven zone change (§1). Variant (a) is expected to answer through ZoneJump directly (Program.cs:1791-1805; INFERRED). This settles the HOST half of docs/original-client-play.md:4511 only. |
| R7 | Merchant in 131 | TALK_66105_MERCH, S4_OK, S5 | intro-todo merchant 1003908 → seq 255 (log3:10195-10199). Host quest-state shows 66105 at seq 255. |
| R8 | 131↔141 lines + return (characterization) | Variants (a) and (b) as in R6: `zonejump(2376287)`, `ready`, `zonejump(2372279)`, then synthetic `travel-op aethernet` (INFERRED message shape: copy bridge_front._travel_op; the menu-return packets are not hard-coded) | Record each path. Aethernet → 130 (-144.305,-3.155,-163.06) (rules.log:58-59, asserted when the message shape is confirmed; otherwise OPEN). |
| R9 | 66105 report | TALK at receiver 1001353 in 130 + returns | **OPEN: payloads not hard-coded yet** (log3:12875, Lv3 log3:12923; rules.log:62 Lv2→3 exp 33→11). Whoever adds them hard-codes them from the front log with line numbers, as test_live_replay does. Until then the row prints PENDING. |
| R10 | Refusals (INFERRED, synthetic) | `S('trap')` in 182: `zonejump(2377075)` and `zonejump(2377064)` | `travel-result accepted false, reason 'opening-territory', code 4`, no `zone` (TravelHost.cs:96-100). The rows' territoryCandidates include 182 (zone-lines.json), and this is the trap the guard exists for (docs/original-client-play.md:3669). |
| R11 | Empty NpcTrade | `S('trade')` via R3-R5 prefix + 2377064, then MERCH with RET_66105_S4_EMPTY / S4_ZERO | No merchant op is sent. Host quest-state keeps 66105 at seq 1. Then the S4_OK path credits (model 4.12-4.13 on the real host). |
| R12 | **Model drift** | R2-R5, R7, R11 run once through `World` (model) and once through `RealWorld` | For each step, front packet names and full payload hex are equal. For each rules answer: `accepted`, `entry.seq`, `entry.vars`, `entry.acceptJob`, `completeFlag`. A difference prints `DRIFT <check>: model <..> real <..>` and counts as FAIL: the model has drifted from Runs and test_live_replay.py's model must be fixed in the same change. |

Not covered (state this in the output banner): BridgeConn glue (zone_change PrepareZoning/InitZone, Conditions 792 release, `_events_spawn`, `scene on/off` hold, 503 patch, class info refresh), timing (SCENE_RETURN_WAIT timers), client acceptance of any byte. 1.9 and 5.x of test_live_replay need no host and stay there.

## 6. Files

New (proposed; not created by this spec):
0. `work/original-client-run/live_replay_data.py`: the payload constants (with their `log3:NNNN` comments) and the `Rules`/`World` model, moved out of test_live_replay.py. test_live_replay.py then imports them; that is a later edit by its owner. Until then, the new test COPIES the constants with their log lines, and R12 is limited to what can be built without the model.
1. `work/original-client-run/real_host_kit.py`: `HostProcess` (env, state dir, port guard, READY, identity, drain, stop), `RulesClient` (socket, reader thread, send, `wait(pred, timeout)`, transcript), `RealWorld` (§4). It is not named `test_*`, so the suite runner does not run it.
2. `work/original-client-run/test_live_replay_host.py`: scenarios R0-R12. SKIP exits 0. A harness error is a FAIL with the `harness:` prefix.

Later edits (owners of those files; NOT done here):
3. `work/e14/run-suites.sh`: `export FFXIV_ORIGINALFRONT_DLL=$ROOT/$OUT/bin/Reimagined.OriginalFront/release/Reimagined.OriginalFront.dll` next to :31, so the suite uses the DLL it just built.
4. `src/Reimagined.OriginalFront/Program.cs`: the Phase-2 bind-before-READY patch (§2). Optional option C/D.
5. `docs/original-client-play.md`: a new E26 section with the results labelled engineering-only. `docs/tasks.md`: a coverage row.

## 7. Test skeleton (test_live_replay_host.py; sketch, not run)

```python
"""E26 live replay against the REAL rules host (Reimagined.OriginalFront). Engineering check only: front + host agree with the logged
bytes; nothing here is client behaviour. SKIP (exit 0) without a fresh DLL. Spec: work/e26/plan/replay-real-host.md."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
for k in [k for k in os.environ if k.startswith('OF_')]: os.environ.pop(k)
os.environ.update(OF_QUEST_INTRO='1', OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0', OF_QUEST_SCENE_FLAGS='1', OF_OPENING_ENTER='arg')
import real_host_kit as K
import live_replay_data as P            # §6 item 0 (payloads + model World). Do NOT import test_live_replay (it runs and exits at import).
HOST_ENV = dict(OF_QUEST_INTRO='1', OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0', OF_FIELD_NONCE='replay1')
LIVE_SWITCH_LINE = ('QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=- OF_QUEST_CUTSCENE_FLAGS=0 '
                    'OF_QUEST_TEST_AID=- OF_QUEST_LOCK_INTERIM=- OF_QUEST_EXP_V0=- OF_NO_QUESTS=- OF_EVENTS=-')      # rules.log:1

dll = K.find_dll()                      # FFXIV_ORIGINALFRONT_DLL or test_bridge path; None / stale -> SKIP
if dll is None: print('SKIP real-host replay: %s' % K.why_skip()); sys.exit(0)
with K.HostProcess(dll, env=HOST_ENV, territory=130, extra=['--no-auto-engage', '--seconds', '900']) as host:   # temp of-replay- state, port guard
    check('R0 host switch tokens as live rules.log:1', K.switch_tokens_ok(host.ascii_lines, LIVE_SWITCH_LINE), host.ascii_lines[:1])
    link = K.RulesClient(host)           # hello -> entered (start character, 130); identity check on FRONT connected
    w = K.RealWorld(link)
    e = w.select('rp-open', job='PGL', class_job=2, opening=182)
    check('R1 new PGL career enters 182 at (40.21,4.00,-151.39) (rules.log:22)', K.near(e, 182, 40.21, 4.00, -151.39), e)
    o = w.send(182, 506, P.P506)
    check('R1 506: no host message; EventStart+EventFinish arg 182', not o['rules'] and K.names(o) == ['EventStart', 'EventFinish'], o)
    w.select('rp-main', job='PGL', class_job=2, opening=182)
    for op, hx in ((766, P.TALK_66130_ISSUER), (486, P.RET_66130_S0_ACCEPT)): o = w.send(182, op, hx)
    check('R3 real accept -> UpdateQuest 5202ff0002 (log3:2535)', K.pre(o, 'UpdateQuest') == '000000005202ff000200000000000000', o)
    # ... R3-R11 as in the table; zone legs:
    w.pos(21.54, 7.00, -80.79, -0.228)
    o = K.seq(w, 182, [(766, P.TALK_66105_ISSUER), (486, P.RET_66105_S0), (710, P.RET_66105_S50)])
    check('R4 accept then one zone to 130 at the reported point (rules.log:32-33)', [z['territory'] for z in o['zones']] == [130], o['zones'])
    r = w.zonejump(2377064)
    check('R6 2377064 -> 131 (100.439,4,-103.41) (rules.log:46)', K.travel_ok(r, 131, 100.439, 4, -103.41), r)
    for ex in (2377075, 2369965, 2376287, 2372279): print('INFO path exit %d: %s' % (ex, K.describe(w.zonejump(ex))))   # characterization
    K.drift_checks(check, P)            # R12: model World vs RealWorld, step by step
print('REAL HOST REPLAY %d/%d' % (sum(R), len(R))); sys.exit(0 if all(R) else 1)
```

Harness sketch (`real_host_kit.py`, essentials only):
```python
RESERVED = {54992, 54993, 54994, 54995, 54996, 17431}           # bridge_front.py:369-371 + Program.cs:51
class HostProcess:
    def __enter__(self):
        self.state = tempfile.mkdtemp(prefix='of-replay-'); assert not under(self.state, os.path.join(ROOT, 'state'))
        for attempt in range(3):
            self.port = free_port_not_in(RESERVED)
            self.p = subprocess.Popen([DOTNET, self.dll, '--project-root', ROOT, '--state', self.state, '--port', str(self.port),
                                       '--territory', str(self.territory)] + self.extra, env=self.child_env(),
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT)   # bytes: host encoding OPEN
            if self.wait_ready(180) and self.p.poll() is None: return self   # READY != listening (Program.cs:32 vs :3385): RulesClient retries
            self.stop()
        raise HarnessError('host did not start on 3 ports')
    def child_env(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('OF_')}; env.update(self.env)
        env['DOTNET_CLI_HOME'] = os.path.join(ROOT, 'work', 'engine_route', 'dotnet-home'); return env
    def __exit__(self, *a):
        self.stop(); (print('KEPT', self.state) if os.environ.get('REPLAY_KEEP') else shutil.rmtree(self.state, ignore_errors=True))
```

## 8. Open questions to settle on the first run (none can be answered without starting the host)

- Host Load time, used to size the READY timeout (180 s is a guess). OPEN.
- Whether the quest-state of a brand-new opening career is empty, and the exact `level` message shape after 66130. OPEN.
- Which path handles 2377075, 2369965, 2376287 and 2372279 on the host (exit box, TownExit or TravelZoneJump), and whether the field hold blocks the exit box before `ready`. OPEN (R6/R8 print it).
- The aethernet travel-op message shape from the menu return (event_flow `step.travel`). OPEN, R8.
- Whether the host emits anything between quest-result and zone that event_flow must see (e.g. `quest-update`). The loop routes it anyway. OPEN.
- Field legs with `OF_FIELD_NONCE` and `--no-auto-engage`: whether 140/141 spawn monsters that act without `ready`. Characterization only.
