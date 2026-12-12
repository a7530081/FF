# E27 lane replay-real-host: STATUS (2026-12-12)

This is an engineering check only. A passing replay shows that this tree's Python front (`event_flow`) and this tree's .NET rules host (`Reimagined.OriginalFront.Bridge` over `Reimagined.Runs`) agree with each other and with the bytes that the front and rules logs recorded in the owner's live session. **It shows nothing about client behaviour.** Nothing in this lane touched the client, the game or any listener.

Plan implemented: work/e26/plan/replay-real-host.md (R0-R12).

## Deliverable

- `replay-real-host.patch`: one patch with 6 new files and no edits to existing files. It is made against HEAD `6f3ec59`. `git apply --check` from the repo root **passes**: it was run on the main tree with the writer's uncommitted edits present, and it wrote nothing. I also applied it to an empty scratch directory and compared the result with what I tested. The files are identical apart from CRLF, because `core.autocrlf=true`.
- `evidence/`: output of the runs described below. These are engineering logs, not client evidence.
  - `run-test_live_replay_host.txt` (front modules from the working tree) and `run-test_live_replay_host-HEADfront.txt` (front modules from HEAD).
  - `host-stderr-trimmed.txt`: the host's rules-log lines, without the `TIMELINE player-stats` lines.
  - `transcript-excerpt.jsonl`: messages in both directions, without stats/inv/spawn/tick noise.

## What the patch adds

| file | what |
|---|---|
| `tests/Reimagined.ReplayHost/Reimagined.ReplayHost.csproj`, `Program.cs` | A **stdio host**. It is a new console project with a ProjectReference to OriginalFront. It runs Program.Main's start sequence: the `QUEST switches` line, `QuestTrialIds`, `OpeningNoExit`, `StationSwitches`, then `Load`. It reads the same environment as Main, and then **never calls `Serve()`**: no TcpListener, no port. Each stdin line goes to `Bridge.Handle` (or is `{"type":"replay-tick","n":N}`, which runs `Tick()` N times). stdout carries that input's `Drain()` lines and then one `replay-done`. All `Console.WriteLine` diagnostics go to stderr. It exits with code 2 if `--state` is missing or lies under `<root>/state`. Ticks are driven by the harness, so a replay is deterministic. |
| `work/original-client-run/real_host_kit.py` | `StdioHost`, the default transport. `SocketHost` is plan option A: an ephemeral 127.0.0.1 port, reserved-port guard {54992-54996, 17431, **17480**}, identity check on `FRONT connected 127.0.0.1:<our port>`, `--seconds 900` cap. Other pieces: `RealWorld` (plan §4: same answer shape as `test_live_replay.World`; the mirror is fed only by `quest-state` via `apply_sync`; one EventFlow per zone connection; answer matched by ctx; `zone` → quest-sync; completion → quest-sync), `find_host`, `child_env` (drops every inherited `OF_*` key), `switch_tokens_ok`, `state_dir_ok`, and a temp `of-replay-*` save that is removed afterwards. |
| `work/original-client-run/live_replay_data.py` | The 23 client payloads, copied with their `log3:NNNN` comments from test_live_replay.py, which cannot be imported. Also the host-side facts from rules.log with line numbers. |
| `work/original-client-run/test_live_replay_host.py` | Scenarios R0-R11, plus R13: no `HANDLE ERROR` lines. |
| `work/original-client-run/test_real_host_kit.py` | 13 pure unit checks. No host, no socket. A scripted fake host drives the real event_flow. K8 also checks that every copied payload still equals the one in test_live_replay.py. |

## Switches: everything is inert by default

- `test_live_replay_host.py` prints `SKIP ... FFXIV_REPLAYHOST_DLL is not set` and exits 0 unless `FFXIV_REPLAYHOST_DLL` names a built `Reimagined.ReplayHost.dll`.
- The socket transport also needs `REPLAY_TRANSPORT=socket` plus `FFXIV_ORIGINALFRONT_DLL`.
- **Deliberate deviation from the plan:** the plan falls back to the test_bridge DLL. I removed that fallback, because run-suites.sh runs every `test_*.py`, and a fallback would start a host in every suite run.
- If the DLL is older than the newest `src/Reimagined.{OriginalFront,Runs,Server,Combat,Domain,Geometry}/**/*.cs`, the test SKIPs unless `REPLAY_ALLOW_STALE=1`.
- Other variables:
  - `REPLAY_KEEP=1` keeps the temp save together with `host.out` and `transcript.jsonl`.
  - `REPLAY_PROJECT_ROOT` sets the root the host and plans read.
  - `REPLAY_FRONT_DIR` sets where the `event_flow` modules are imported from.
- run-suites.sh builds only the `tests/Reimagined.<p>.Checks` names it lists, so the new project is never built or run by the suite.
- Host switches are exactly the live set from rules.log:1: `OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_CUTSCENE_FLAGS=0`. **`OF_FIELD_NONCE` is not set**, against plan §3 (see Findings, item 4).
- Front switches are as in test_live_replay.py:32.

## What I ran (all in my scratch dir C:\Users\a7530081\AppData\Local\Temp\claude\s\190163945200\scratchpad\rrh)

1. Host source is `git archive HEAD src` (6f3ec59) plus the new project. I built it with work/engine_route/dotnet, `-c Release -m:1 --artifacts-path <scratch>/artifacts`, and the lane's DOTNET_CLI_HOME/NUGET_PACKAGES/MSBuildEnableWorkloadResolver settings. Result: 0 warnings, 0 errors.
2. A stdio smoke test (hello, select, quest-sync, bye): host Load took about 3 s.
3. `test_real_host_kit.py`: **13/13 PASS**, with both the working-tree front and the HEAD front.
4. `test_live_replay_host.py` with no variable set: SKIP, exit 0.
5. `test_live_replay_host.py` against the real host, `REPLAY_ALLOW_STALE=1` (the HEAD-built DLL is older than the writer's working-tree src mtimes):
   - **Front from the working tree** (dirty: event_flow.py hash 62b0a35…, writer edits in progress): **26/26 PASS, PENDING 2 (R8.2, R9)**.
   - **Front from HEAD** (`git archive HEAD 'work/original-client-run/*.py' data/original-client` into scratch): **26/26 PASS, PENDING 2**. In this run the front modules read their own HEAD data copy, but RealWorld's plans/npcs/shops and the host still read the working-tree `data/` through `REPLAY_PROJECT_ROOT`.
   - The first run gave 24/27 and was fixed in the harness or the expectation, never by tuning toward the answer. See Findings 1 and 4.
   - Start-failure path: a DLL that is not a .NET app gives `FAIL harness: host start host exited ...` plus the summary line `REAL HOST REPLAY 0/1`, exit 1, and leaves no temp save.
6. `test_live_replay.py`, the existing model test, read-only with `-B`: 39/39.

**Not run:**
- The SocketHost (plan option A). My lane line allows ephemeral loopback ports, but the shared rules say never to start a listener, so I took the stricter reading by choice. SocketHost ships unexecuted behind two switches. Its code is untested apart from the port-picker unit checks K4/K5.
- The host built from the writer's working-tree src. Only HEAD src was built.
- run-suites.sh, the game, and any server.

Processes: the only programs I started were my own `dotnet ReplayHost.dll` children and `dotnet build`. The children ended through `bye` and stdin close, with atexit and terminate/kill as fallback. `dotnet build` may have left its own build-server processes running. I killed nothing. No temp `of-replay-*` directory is left.

Main-tree writes by the host (it ran with `--project-root D:/Download/remake`): `git status` cannot show writes to git-ignored `state/`, so I checked by mtime with `find state (depth 2) data config -newer <scratch>/smoke.out`, where smoke.out was written by the first host start.
- `data/` and `config/`: no hits.
- `state/conversion-cache/field-hunts`: no hits.
- Hits elsewhere in `state/`: only `state/assets.sqlite-shm` and `state/server-checks/<guid>`. Neither name appears anywhere in `src/**/*.cs`, so they come from other lanes (Server.Checks and asset tools), not from this host. The ReplayHost's own save went only to the temp `--state`.

## Results (labels: MEASURED = log line read / code line, INFERRED, OPEN)

| row | result | label |
|---|---|---|
| R0 | The host prints the live switch tokens (others `-`), OPENING 182/183/181 and the INTRO list `65621,…,66106` | MEASURED rules.log:1,2-4,8 (quoted in plan §1) |
| R0.4 | `hello` in an empty save attaches `local-tester` THM Lv1 in 130 (`--territory 130` accepted) | MEASURED (this run); this was plan §3 OPEN |
| R1 | New PGL career, openingTerritory 182 → `entered` 182 (40.211,4,-151.389) rot -1.6591. Quest-state empty. The 506 gets EventStart+EventFinish arg 182 and no rules message | MEASURED rules.log:22-23, log3:1890-1891 |
| R2 | Decline: no accept op; the host has 66130 neither active nor completed | MEASURED log3:2104-2175 |
| R3 | **The accept bytes now come from Runs**: UpdateQuest `000000005202ff0002…`. Complete gives `UpdateQuest, QuestCompleteFlag(5202010100000000), UpdateInventorySlot, QuestTracker, EventFinish`. A `level` message `{level 2, oldLevel 1, exp 33, expToNext 200, gained 0}` | MEASURED log3:2535, log3:3238-3242 (read by this lane), rules.log:30 |
| R4 | Real accept of 66105 (seq 1, acceptJob 2, UpdateQuest `00000000390201000200…`), then in the same batch, after the quest-result, exactly one `zone` to 130 at (21.54,7.00,-80.79) | MEASURED log3:3743-3745, rules.log:32-33 |
| R5 | aetheryte-result: accepted, newlyAttuned, id 9. intro-todo aetheryte gives vars [0,1,16]; guild 1001286 gives [1,1,16] | MEASURED log3:5572-5688, 6482-6487 |
| R6.1 | zonejump 2377064 in 130 gives travel-result accepted plus a zone to 131 (100.439,4,-103.41) rot 0.7527 | MEASURED rules.log:46-47 |
| R7 | Merchant 1003908 gives seq 255 (UpdateQuest `000000003902ff0002…`), and the host quest-state shows seq 255 | MEASURED log3:10154-10199 |
| R10 | zonejump 2377075 and 2377064 inside 182 give `accepted false, reason opening-territory, code 4`, with no zone | INFERRED synthetic input; TravelHost.cs:96-100 |
| R11 | NpcTrade returns count 0 (710) and [0,0,0] (486): no merchant op, the host keeps seq 1; then [1] credits to seq 255 | INFERRED synthetic input |
| R8.2, R9 | PENDING | the aethernet from/to shard ids and the 66105 report payloads are not hard-coded |

## Findings

1. **DRIFT in the Python model (R12).** test_live_replay.py check 3.4 expects the completion of 66130 to send `UpdateQuest, QuestCompleteFlag, QuestTracker, EventFinish`. The live front log (log3:3238-3242, which I read) and the real host both send **`UpdateInventorySlot` between QuestCompleteFlag and QuestTracker**: the quest reward of 103 gil, with exp 133 in the answer's `reward`. The model has no reward, so it passes its own check while disagreeing with live. test_live_replay_host.py prints `INFO R12 DRIFT 3.4` only while test_live_replay.py's 3.4 line still lacks `UpdateInventorySlot`. The owner of test_live_replay.py should add the reward to `Rules.answer('complete')` and update 3.4. That file is not edited here. MEASURED.
2. **Host half of docs/original-client-play.md:4511 settled offline (engineering).** In this host, zone line 2377075 behaves differently depending on what arrives first:
   - (a) a 527 alone: the host moves the character to 140 through the town-exit path. No `TRAVEL zonejump` line is printed.
   - (b) a `pos` at the logged 527 point (log3:7771) plus ticks first: the pos-driven TownExit moves the character to 140. The 527 that follows then gets **`travel-result accepted false, reason unknown-exit`** plus the log line `zonejump 2377075: not an exit of 140`. This is exactly rules.log:38.

   This supports the plan's INFERRED reading that live took path (b). 2369965, 2376287 and 2372279 under variant (a) all changed zone through the exit-box or town-exit path, with no TRAVEL line. That matches rules.log, which has only two TRAVEL zonejump lines. 2377064 is the only leg answered through the travel lane. Label: INFERRED for live; MEASURED for this host offline.
3. Plan §8 items now measured: hello in an empty save; `--territory 130` is accepted; the quest-state of a new career is empty; the shape of the `level` message (R3.6 INFO); no `quest-update` between the quest-result and the zone in the R4 batch (see transcript).
4. **Harness artefact, kept as a warning.** With the plan's `OF_FIELD_NONCE=replay1`, the second career of one host that entered 140 threw `RuleException: An operation ID was reused with another payload` inside Tick. The cause is that the field-run operation id is `"field-" + territory + "-" + nonce` (src/Reimagined.Server/FieldWorld.cs:680, nonce at :674). The harness now leaves the nonce random, as live did ("FIELD NONCE random", Program.cs:319).
   - INFERRED, OPEN: a live session with `OF_FIELD_NONCE` set, where two careers (or one career twice with a different build) enter the same field in one host process, would hit the same refusal.

## Open items (need a live session or another lane)

- **Top open item:** whether the client accepts the real-host bytes. This replay cannot answer it. In particular: the zone to 130 that follows the 66105 accept, and the 2377075 "unknown-exit" answer that comes after a pos-driven zone change (does the client stay loaded, or wait for a zone that never comes?).
- R8.2: the aethernet `from`/`to` shard ids of the live menu return (rules.log:58-59). They must be hard-coded from the front log, with line numbers.
- R9: the 66105 report payloads (log3:12875, Lv3 log3:12923, rules.log:62).
- The socket transport (option A) has not been run: it is the first thing to try in a session that may start a loopback listener.
- Whether the real-time 60 Hz ticking of `Serve` changes any answer compared with the harness-driven ticks. Only option A can show this.
- Host stdout encoding (rules.log non-UTF-8 names): in stdio mode the host writes UTF-8 explicitly. The live console code page is still OPEN.
- Follow-up edits for owners, not done here:
  - run-suites.sh: build tests/Reimagined.ReplayHost and export `FFXIV_REPLAYHOST_DLL` so the suite runs the replay with a fresh DLL.
  - test_live_replay.py: import live_replay_data.py, and the 3.4 drift fix.
  - docs/original-client-play.md: an E26/E27 section with these results, labelled engineering-only.
