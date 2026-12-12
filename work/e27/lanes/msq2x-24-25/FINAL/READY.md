# READY: msq2x-24-25 (2026-12-12, checked at HEAD 147766fd and 26eea7f6)

These are engineering checks only. Nothing was played in the client, and no server or game was started.

1. **Verdict: ready.** It adds 6 new files and is inert until merged (no switch). Apply it before msq2x-255.
2. **Codex version: none.** `work/codex/takeover2/msq2x-24-25/` does not exist.
3. **Fixes applied (all scoped to this lane):**
   - **Must-fix (WAVE2 group 3, WAVE5 4. c5-arr-post): 65963 removed from `open[]`.** It now sits in a new `supersededBy[]` list as `{65963 漫長的慶功會, station 220, lane msq2x-255, file e27-msq2x-255/65963.json}`. msq2x-255 owns this quest's remap.
     - Checker:
       - The inventory partition is now quests + open + installed + supersededBy, with an overlap check.
       - A superseded entry needs a verbatim name, no definition file in this lane, and a named owner lane.
       - Superseded rows are exempt from the inPlayable-stale check, so the checker still passes after msq2x-255 merges.
     - Tests: 1 positive and 4 negative cases added, 29 in total.
   - **register.json regenerated at the current HEAD.** The duty data files cfc-27/79/59/60/61/32/84 are committed at HEAD now, so their blocker text changed from "untracked in working tree only" to "at HEAD". The old register failed the lane's own builder byte-reproduction test at HEAD; the regenerated one passes. 65588.json and scenes/65588.json are byte-identical to the reviewed patch.
   - **Merged mode fixed.** After merge step 2 the builder now exits with a clear message, because its generator input scenes/65588.json then carries the override. `test_reproduces` skips under `E27M2425_MERGED=1`, as msq2x-255 already does. Before this change the merged test run failed with a StopIteration.
   - **REVIEW nits not taken:**
     - The `--exd` flag is optional. The install path is the repo convention.
     - The scratch path is in the lane's STATUS.md only, not in the patch.
4. **Files the patch adds** (`FINAL/0001-e27-msq2x-24-25-FINAL.patch`, sha256 8bf12d1d07805c1c950d3a1a9d308a4b75f1a4f457cee02bf6cb9db494fc5a8c, LF, 6 new files):
   - data/original-client/quests/e27-msq2x-24-25/{65588.json, scenes/65588.json, register.json}
   - tools/quest_e27_msq2x_24_25/{build_msq2x_24_25.py, check_msq2x_24_25.py, test_msq2x_24_25.py}
   - A copy of the register is at FINAL/register.json.
5. **Hooks (merge steps, no code hooks):**
   1. Append e27-msq2x-24-25/65588.json to playable.json `quests`. Set `order` directly before 65590 (167 at HEAD); recompute it if other lanes merged first.
   2. Replace data/original-client/quests/scenes/65588.json with e27-msq2x-24-25/scenes/65588.json.
   3. Update the derived lists that still call 65588 blocked: playable-blocked-e25d.json, scenes/index.json, and the coverage files if they are kept.
   4. Rerun `check_msq2x_24_25.py --merged` and the tests with `E27M2425_MERGED=1`.
   - Hazard: regenerating playable.json from definitions-e25d.json drops this merge.
6. **Switch: none.** The quest needs the existing scene path (OF_SCENES_NEW=1) and a `questgrant` of 66996.
7. **Playable after integration: 1 quest.**
   - 65588 抄寫師的陰影 is reachable only with a test grant of 66996, which is not installed.
   - It is a dead end until 65589 第四分隊的危機 is served. 65589 needs the event-enemies capability, and BNpcBase 3566 has no BNpcName.
   - Live measurements still needed:
     - Does seq 2 伊爾伯德 play scene 6 (cutscene 606) and advance?
     - Does 阿爾菲諾 replay scene 8?
     - What is the unnamed ACTOR3 1009960?
     - Does the scene 9 reward show the 4-item choice window, and which return index carries the choice?
     - Cutscene EventPlay flags (M1).
   - The other 24 OPEN quests in the range stay closed behind closed capabilities, mostly eobj-interact, event-enemies, instance-duty and quest-battle. 65614 is blocked on scene dispatch: the YesNo result in scene 6 is unmeasured.
8. **Checks run** (fresh apply of the FINAL patch into an empty scratch git dir with autocrlf off; venv python -I -B -X utf8):
   - `git apply --check` from the repo root: OK at 147766fd and at 26eea7f6.
   - `check_msq2x_24_25.py`: `1 registered, 24 OPEN, 16 installed, 1 superseded by another lane`, 0 errors.
   - `test_msq2x_24_25.py`: 29 tests OK.
   - Merged composite: a scratch copy of the needed quest, story, src and front files, with this patch and the msq2x-255 patch applied and both lanes' merge steps done (65588 order 167, 65963 order 183, 65964 needsTestGrant [] / order 184).
     - `--merged` check: 0 errors.
     - `E27M2425_MERGED=1` tests: 29 run, OK (1 skipped).
     - msq2x-255 `--merged` check: 0 errors.
     - msq2x-255 tests: 27 run, OK (4 skipped).
   - .NET rules smoke (lane `smoke-dotnet/`, src/Reimagined.Runs copied to scratch, private artifacts path):
     - Build: 0 errors.
     - The quest loads with steps 0:accept, 1:talk, 2:talk, 255:report and capabilities [cutscene].
     - Accept: refused with `prerequisite` before 66996 and with `level` at Lv49; ok at Lv50.
     - Talks: 伊爾伯德 at seq 1 gives wrong-npc; 阿爾菲諾 moves to seq 2; 伊爾伯德 moves to seq 255.
     - Completion: refused at 伊爾伯德, ok at 勞班.
     - `Reachable` = False.
   - The original REVIEW verified 42 Quest names, 5 ENpcResident rows and 4 items verbatim. These names are unchanged.
   - Not run: the game, any server, work/e14/run-suites.sh.
9. **Conflicts with other lanes:**
   - **65963:** resolved here in favour of msq2x-255 (supersededBy). c5-arr-post `superseded[]` asks for exactly this.
   - **65588:** gap-data-2 lists it under `covered` → this lane's file, so the two agree. c5-arr-post `codexDecisions` says to take this lane's 65588 version (接), which also agrees.
   - **65964:** job-DRG lists it only as a prerequisite inventory row (no definition). msq2x-255 changes its needsTestGrant at merge.
   - **Inventory duplicates:** stations 206-221 also appear in the msq2x-255 inventory. c5-arr-post marks them as a duplicate listing that is not used.
   - **`order` values** are computed against the unmerged playable.json. Recompute them when merging in sequence (WAVE2 group 3).
