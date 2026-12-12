# replay-real-host FINAL (2026-12-12, regenerated against HEAD cd242cec)

## Verdict
**ready** as an engineering test kit. The patch adds new files only and is inert by default.

The replay shows that this tree's Python front and this tree's .NET rules host agree with the bytes logged live. It shows nothing about client behaviour. The lane has no row in any WAVE*-SUMMARY.md.

**Start sequence still current.** `Program.Main` in `src/Reimagined.OriginalFront/Program.cs` has not changed since the lane base 6f3ec59. The only diff hunks since then are inside Bridge, at line 96 and later. The ReplayHost copy is the same five steps: the QuestSwitches line, QuestTrialIds, OpeningNoExit, StationSwitches and Load. `QuestSwitches.Names` (src/Reimagined.Runs/IntroTour.cs) is also unchanged since 6f3ec59.

## Version chosen
- No Codex version exists. `work/codex/takeover2/replay-real-host` is absent, and `work/codex` never mentions the lane.
- The lane's own version is used, plus the REVIEW fixes:
  - **Fix 4: SocketHost is fenced.** `REPLAY_TRANSPORT=socket` now also needs `REPLAY_SOCKET_UNTESTED=1`. Without it, `find_host` returns "fenced", the host is not started and no listener opens.
    - The code was kept rather than deleted, because it is plan option A and the only way to compare against the real-time 60 Hz `Serve` loop.
    - It has still never been run. Check K7 now asserts the fence.
  - **Fixes 1, 2 and 3** edit files owned elsewhere: test_live_replay.py and run-suites.sh. They are given as exact hook text in `HOOKS.md`, not as patches.

## Files the patch adds (`replay-real-host.patch`, 6 new files, no edits)
- `tests/Reimagined.ReplayHost/Reimagined.ReplayHost.csproj`
- `tests/Reimagined.ReplayHost/Program.cs` (stdio host: no TcpListener, no port; refuses `--state` under `<root>/state`)
- `work/original-client-run/real_host_kit.py`
- `work/original-client-run/live_replay_data.py`
- `work/original-client-run/test_live_replay_host.py`
- `work/original-client-run/test_real_host_kit.py`

## Hooks the integrator must add
See `HOOKS.md`. All three are optional:
- **H1:** run-suites.sh builds ReplayHost and exports `FFXIV_REPLAYHOST_DLL`. Without it the replay always SKIPs.
- **H2:** test_live_replay.py: the 3.4 reward drift (R12) and importing `live_replay_data.py`.
- **H3:** an engineering-only section in docs/original-client-play.md.

## Switches
| switch | what it does |
|---|---|
| `FFXIV_REPLAYHOST_DLL` | Turns the replay on (stdio host). Unset → SKIP, exit 0. |
| `REPLAY_ALLOW_STALE=1` | Runs a DLL that is older than src. |
| `REPLAY_TRANSPORT=socket` + `FFXIV_ORIGINALFRONT_DLL` + `REPLAY_SOCKET_UNTESTED=1` | Fenced loopback transport, never run. |
| `REPLAY_KEEP` | Keeps the temp save. |
| `REPLAY_PROJECT_ROOT` | Sets the project root the host and plans read. |
| `REPLAY_FRONT_DIR` | Sets where the front modules are imported from. |

## What it would make playable
- **0 quests, 0 duties, 0 items.** This is a regression harness for the opening and early-quest path: 66130, 66105, aetheryte 9, guild 1001286, merchant 1003908, zone lines 2377064 / 2377075.
- It still needs:
  1. **Live:** whether the client accepts the real-host bytes, in particular the zone to 130 that follows the 66105 accept, and the 2377075 `unknown-exit` answer that follows a pos-driven zone change.
  2. **R8.2:** the aethernet from/to shard ids of the live menu return (rules.log:58-59), to be hard-coded from the front log.
  3. **R9:** the 66105 report payloads (log3:12875, Lv3 log3:12923).
  4. **A first run of the fenced socket transport** in a session that is allowed to open a loopback listener, to compare with real-time ticking.

## Checks run
Scratch: %TEMP%/claude/s/190163945200/scratchpad/rdy4-rrh-acn-arc-cnj. The host was built from HEAD cd242cec `src` plus the patch.

| check | result |
|---|---|
| `git apply --check` from the repo root | OK |
| real apply of the FINAL patch to a fresh HEAD tree, compared with the tested tree | identical |
| build of Reimagined.ReplayHost (work/engine_route/dotnet, -m:1, private artifacts, no build server) | 0 errors |
| `test_real_host_kit.py` (front from the HEAD tree) | **13/13 PASS**, including K7 with the new fence and K8 (23 payloads equal those in test_live_replay.py) |
| `test_live_replay_host.py` with no variable set | SKIP, exit 0 |
| `test_live_replay_host.py` against the real host (front and host from the HEAD tree; host reads main-tree data read-only) | **26/26 PASS, PENDING 2 (R8.2, R9)**, exit 0. Still shows `INFO R12 DRIFT 3.4`. R13: no HANDLE ERROR. |
| main-tree writes during the run, checked by mtime against a stamp | `data/`, `config/`: none. `state/` (depth 3): only `state/original-client-runs/live3-b/careers.json(.previous)`, the running live session's own save, which this host does not use (`--state` was a temp `of-replay-*` dir, removed afterwards). |

Why the host read the main tree:
- The first attempt pointed `REPLAY_PROJECT_ROOT` at the scratch HEAD archive. It failed with `territory not served: 130`, because TerritoryCatalog needs the git-ignored `state/conversion-cache/territories`, which must not be copied.
- The second run therefore read the main tree read-only. Its data/config/src equal HEAD: `git status` is clean for those paths.

Not run: SocketHost (fenced, never run), run-suites.sh (forbidden), the game, any server or listener.

## Conflicts with other lanes
- No other lane's patch or `register.json` adds or edits `tests/Reimagined.ReplayHost`, `real_host_kit.py`, `live_replay_data.py` or the two tests. No other patch touches `test_live_replay.py` or `run-suites.sh`.
- The host prints `QuestSwitches.Line()`, built from the fixed list `QuestSwitches.Names`. Check R0.1 expects every non-live token in it to be `-`.
  - A lane that adds a name to that list with a default of `-` passes (K2).
  - A name added with any other default fails R0.1 until it is added to the live set.
  - The rotation switches (`OF_CNJ_SPEC_OVERLAY`, `OF_ARC_SPEC_OVERLAY`, `OF_THM_SPEC_OVERLAY`, `OF_GLA_SPEC_OVERLAY`, `OF_MRD_CLASS_SPEC`) are not in `QuestSwitches.Names`, and child_env drops every inherited `OF_*` key. They therefore cannot affect the replay.
