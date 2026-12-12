# E27 lane tool-walker: STATUS (2026-12-13)

**Engineering check only.** A host-protocol walk shows what the rules host accepts. It says nothing about the client, the front's routing, markers or proximity.

## Deliverable

- `tool-walker.patch` (sha256 007621be573ffbe9...) adds 6 new files under `tools/claude/walk_arr/`. It edits no existing file.
  - The files are README.md, hostlink.py, arrdata.py, walker.py, report.py and check_walk_arr.py.
  - `git apply --check` from the repo root passes. It was run on the main tree with the writer's edits present.
  - I applied the patch to an empty scratch git repo and ran the checker there: 14/14.
- `baseline.md` is the per-quest and per-gate report of the run against HEAD c40df4f4, with the findings at the top.
- `evidence/walk-results-compact.json` holds every class's per-quest rows, kill traces, gates, job-change attempts and the first 60 travel refusals.
- `evidence/host-handle-errors.txt` holds the single HANDLE ERROR line.

## What I ran

1. Builds. Each built `git archive <HEAD> src` into scratch, with work/engine_route/dotnet, `-c Release -m:1 --artifacts-path <scratch>`, the lane's DOTNET_CLI_HOME / NUGET_PACKAGES / MSBuildEnableWorkloadResolver=false settings, and node reuse and shared compilation off. Each gave 0 errors.
   - d416723e: used for smoke runs 1-3 and runs base1 and base2.
   - **c40df4f4**: used for the final run base3.
2. `check_walk_arr.py`: **14/14 PASS**. This is the fake host: no dotnet, no socket, no process. The checks:
   - K1: reserved ports are never picked.
   - K2: a state dir inside the repo is refused.
   - K3: inherited OF_* variables are dropped.
   - K4: the shortfall sum.
   - W1-W9: zone-line travel, kill by engage, a not-registered quest gets a labelled grant, normal and aided stay separate, the level gate plus setlevel, no host-only battle-result is sent, a kill budget break, `--no-aids` sends no aid, intent gets a confirm.
   - R1: the report.
3. Real-host runs. Each was `walker.py --profile live3` with all 8 start classes in parallel, every class its own host on its own ephemeral port and temp state:
   - smoke1 (PGL, 6 quests);
   - smoke2 (PGL and CNJ, 10 quests);
   - smoke3 (THM and GLA, 6 quests);
   - base1 and base2 (full, previous walker revisions; superseded);
   - **base3 (full, final revision, = baseline.md)**: 02:12-03:08, about 3000-3330 s per class.
4. Walker revisions between the runs. These are fixes in the harness, never tuning toward an answer:
   - travel only after the host accepts, so a rule-refused quest costs no aid;
   - non-applicable start-class variants are dropped, and the walker-order hint is overridden by the host;
   - field kills target the step's BNpcName (`player-target`) and answer `intent` with `confirm`;
   - aids used inside a quest are reported;
   - kill spawn territories are taken nearest first.

Not run:
- the `all-on` profile (OF_QUEST_BATTLE=instance, OF_ROOM_WARP=1);
- `--no-aids` against the real host;
- the `--live` mode of the checker;
- run-suites.sh, tools/suite/run.py, the game and any reserved port.

No web lookups were needed.

## Results (see baseline.md for every quest)

| item | label |
|---|---|
| Limsa: 65643 is not in playable.json, only in trial/65643.json, and is not in the live3 OF_QUEST_TRIAL list. The host answers unknown-quest, so MRD and ACN are aided from quest 1 | MEASURED (host answer; quests[] ids check) |
| Ul'dah: 6 normal-flow quests, then 66086 (and 66079) `battle-enter` -> `quest-battle-entry-not-served` (OF_QUEST_BATTLE=prompt) | MEASURED |
| Gridania: 6 normal-flow quests, then 65981 is unknown-quest | MEASURED |
| 117-125 of 265-274 targets per class are registered; aided, the host completes all but 1-9 of them (CNJ hit its time limit) | MEASURED |
| Field kills credit counters only when the walker targets plus confirms. Without confirm, casters killed nothing (base1) | MEASURED (host answers); that the client must confirm is from Program.cs:1783 Confirm and bridge_front.py:1878 |
| 46 kill fights stalled below the ToDo count in 75 s | MEASURED counters; cause INFERRED |
| 32-34 level gates per class; kills in 60 s windows gave 0-4 levels per class; summed shortfall about 75k-80k EXP | gates MEASURED; shortfall INFERRED (RunService.cs:828 100xLv mirrored, exp from the host's `level` messages) |
| GLA, LNC and THM have no soul crystal when the first job quest is `class`-refused | MEASURED |
| ACN soul crystal move -> `HANDLE ERROR Stored operation receipt is invalid.` | MEASURED (evidence/host-handle-errors.txt); cause OPEN |
| No zone-line path into 351, 212 or 205, or across the sea; teleport refused `in-combat` | MEASURED against the data; the walker gap (no room warp or ferry) is OPEN |
| 69389: event enemy without placement | MEASURED |

## Main-tree writes

- The hosts got `--state <temp>/state/original-client-runs/walk-<cls>` outside the repo. That path shape is needed by the setlevel aid, Program.cs SetLevelTestAid. The temp dirs were removed afterwards. The stopped attempt left 8 empty-of-use temp saves (02:11); I deleted those as well.
- `find data config -newer <smoke1 host out>` lists only writer files: data/original-client/quests/e27-b/*, e27-gap-data-1/*, quest-battles/*.
- `state/` (depth 2) shows only state/assets.sqlite-shm, state/run-checks and state/server-checks/<guid>. These are other lanes' check runs.
- Attributing these to others is INFERRED from their names, plus the host's save going to `--state`.
- In the main tree I created only work/e27/lanes/tool-walker/.

## Processes

- I started:
  - python walkers;
  - their `dotnet Reimagined.OriginalFront.dll` children, each capped at `--seconds 3700` and ended with `bye`, then wait, terminate or kill;
  - two `dotnet build`s;
  - four `tail` processes from my own monitors, which I stopped by PID.
- One base3 attempt on the old DLL was stopped through its own task. A CommandLine scan afterwards found no walker host left running.
- I killed nothing else.

## Open / next

- **Travel.** Add room-warp (data/original-client/travel/room-warps.json and warps.json, OF_ROOM_WARP) and ferry legs to the walker graph. Wait out combat before teleporting (`auto off` was not always enough).
- **Kill stalls.** Find the cause: how many targets are alive and the respawn time near the spawn point.
- Run the `all-on` profile, `--no-aids`, and longer `--class-seconds` so that CNJ finishes.
- **Job change.** Find where the job's soul crystal should come from (the job-unlock quest reward). Find the cause of the ACN receipt error.
- The walker uses the step's first `emoteIds` entry and `targetEobj` levelRow as the interact instance. The live carrier uses the layout instance (live3.md item 1), so the front's mapping is not exercised here.
