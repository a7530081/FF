# READY: msq2x-255 (2026-12-12, checked at HEAD 147766fd and 26eea7f6)

Engineering checks only. Nothing was played in the client, and no server or game was started.

1. **Verdict: ready.** The patch adds 7 new files and is inert until registered (no switch). Apply it after msq2x-24-25.
2. **Codex version: none.** `work/codex/takeover2/msq2x-255/` does not exist.
3. **Fixes:** none were needed. The REVIEW verdict was integrate, with two STATUS.md documentation nits: HEAD ids and the scratch path. Those nits are outside the patch, so they were not changed.
   - The FINAL patch is byte-identical to the reviewed 0001 patch (LF).
   - The builder rerun at the current HEAD reproduced 65963.json, scenes/65963.json and proposals/scenes/65964.json byte-identically.
4. **Files the patch adds** (`FINAL/0001-e27-msq2x-255-FINAL.patch`, sha256 eb41e2ecc1cbde1d67a932d0d6b1661575563d50ffd823a4ceafb2e8d9325722, 7 new files):
   - data/original-client/quests/e27-msq2x-255/65963.json
   - data/original-client/quests/e27-msq2x-255/scenes/65963.json
   - data/original-client/quests/e27-msq2x-255/proposals/scenes/65964.json
   - data/original-client/quests/e27-msq2x-255/register.json (copy in FINAL/register.json)
   - tools/quest_e27_255/build_e27_255.py
   - tools/quest_e27_255/check_e27_255.py
   - tools/quest_e27_255/test_e27_255.py
5. **Merge steps** (no code hooks; also listed in register.json `merge`):
   1. Append e27-msq2x-255/65963.json to playable.json with `order` between 65961 and 65964 (181/182 at HEAD; recompute after msq2x-24-25 shifts the orders).
   2. Replace scenes/65963.json with the lane map.
   3. In 65964, set needsTestGrant [65963] → [] and prerequisitesInList → true.
   4. Update scenes/index.json and playable-blocked-e25d.json.
   5. Optional, owner decision: replace scenes/65964.json with the proposal, which plays scene 5 (the 2.55 ending cutscenes and the staff roll) after the reward scene 4.
   6. Rerun `check_e27_255.py --merged` and the tests with `E27_255_MERGED=1`. A half merge is caught by the checker.
6. **Switch: none.** The quest needs OF_SCENES_NEW=1 and a `questgrant` of 65962.
7. **Playable after integration: 1 quest** (65963 漫長的慶功會), plus 65964 希望的燈火 on the proposal path, which is already installed.
   - Reachable only with a test grant of 65962, which is OPEN (eobj-interact, wait-at-location, hand-over). Natural play stops at 65954 (event-enemies) and 70127 (InstanceContent 5063).
   - Live measurements still needed:
     - Does scene 2 (cutscenes 713/714) play right after scene 1?
     - Scene 3 YesNo: what status does a No return (0, or 0x32/0x33)? With status 0, scene 4 still plays; a test pins that.
     - Do all 18 cutscenes of scene 4 play?
     - POPRANGE0/1 relocation after scenes 4 and 8 (T141 Level 5608625 / T155 Level 5608535) is not served. Does the client stall without a move? This is a shared gap with 33 installed quests and needs the zone-change carrier (M3).
     - 巴薩羅繆 scene 6 is non-advancing; confirm that live.
     - Cutscene flags (M1).
     - Does the 65964 proposal play scene 5 and the staff roll?
8. **Checks run** (fresh apply of the FINAL patch into an empty scratch git directory with autocrlf off; venv python -I -B -X utf8):
   - `git apply --check` from the repo root: OK at both heads.
   - `check_e27_255.py`: `ok 65963 漫長的慶功會: 4 steps, 6 NPC placements checked`, 0 errors.
   - `test_e27_255.py`: 27 tests OK.
   - Merged composite: msq2x-24-25 FINAL plus this patch, both merges done (65963 order 183; 65964 order 184, grant cleared).
     - `--merged`: 0 errors.
     - `E27_255_MERGED=1` tests: 27 run, OK (4 skipped).
   - .NET rules smoke (lane smoke-dotnet, src/Reimagined.Runs copied to scratch):
     - Build: 0 errors.
     - The catalog loads 188 quests. 65963 has steps 0/1/2/255 and caps [cutscene].
     - Before 65962 the quest is refused with `prerequisite`; after, it is ok.
     - Talks: 皮平 early → wrong-npc; 巴薩羅繆 → wrong-npc (non-completing); 侍女 → seq 2; 阿爾菲諾 → wrong-npc; 皮平 → seq 255.
     - Completion: 雅艾勒 → wrong-npc; 奧爾什方 → ok.
     - Reachable(65963/65964) = False.
   - The REVIEW independently checked these names verbatim: 17 Quest rows, 8 ENpcResident rows, BNpcName 3340, 3 EventItem rows and 3 Level rows. Unchanged.
   - Not run: the game, any server, run-suites.
9. **Conflicts with other lanes:**
   - **65963:** also listed by msq2x-24-25. That lane's FINAL moves it to `supersededBy` → msq2x-255, which matches c5-arr-post `superseded[]` and its 接 decision.
   - **65964:** job-DRG lists it only as a prerequisite inventory row. This lane's merge step 3 changes its grant.
   - No other register.json defines 65963.
   - The orders (181/182) are computed against the unmerged playable.json; recompute them after msq2x-24-25.
