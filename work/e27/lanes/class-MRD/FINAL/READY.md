# READY class-MRD

**Verdict: ready-data-only** (inert definitions; `register: []`, all 7 quests blocked).

**Codex version chosen:** none (no work/codex/takeover2/class-MRD). Ours kept. The 10 corrections against Codex round2-fixes (STATUS.md; re-derived by the checker so a stale one fails) are retained as measured differences, not taken.

**REVIEW.md was missing; own review result:** applies cleanly; new files only (8 data + 4 tools); inert (every e27 block `enabled/registered/live` false, register `enabled:false`, nothing in src/ or work/ reads the folder); no network or process code; names verbatim (see spot-check); tests assert (14, including 6 negative mutations and builder-output byte equality).

**Files the patch adds** (FINAL/class-MRD-data.patch 8 files + FINAL/class-MRD-tools.patch 4 files; both pass `git apply --check` from the repo root against HEAD f61df076):
- data/original-client/quests/e27-class-MRD/{65849..65855}.json, register.json
- tools/e27/class_mrd/{mrd_common,build_class_mrd,check_class_mrd,test_check_class_mrd}.py

**Fix applied:** TC sheet path now `E27_TC_EXD` env var (default unchanged), matching the other class lanes.

**Hooks the integrator must add:** none. **Switch name:** none (inert).

**Quests that would become playable:** 0 now. Needs: 65849 (eobj-interact, quest-battle 25, enter-area range), 65850/65851 (event-enemies), 65852 (eobj-interact, event-enemies), 65853 (event-enemies, quest-battle 26), 65854 (quest-battle 27 only; closest to servable, needs a scene decision), 65855 (eobj-interact, event-enemies, quest-battle 28; enemy identity open: listener base 9 vs Level objects 12/2/179). Live measurement: which scene a click on rocks/wagons plays; whether Heavy Swing on an EObj is an action packet or click; what the 65852 "whistle" is; how many of four spawned enemies must die (65850/51 seq3, 65853 seq5); quest-battle entry actor/sequence (25/26/27/28); 13 ambient 嬰猴 existence; optional-reward choice window and EXP amounts.

**Checks run (scratch tree, FINAL patches applied for real):**
- `check_class_mrd.py --root .`: 595 checks, 0 errors, 15 OPEN (sheets read through tools/job_audit/local_excel).
- `test_check_class_mrd.py` (E27_MRD_ROOT / E27_MRD_DEFS pointed at scratch): 14 tests OK.
- Independent TC-sheet spot-check: Quest 65849 豪傑的試練與責任, 65850/65851 斧術的基石, 65852 斧刃之聲, 65853 移動山脈庫加塔, 65854 突破阻隔, 65855 斬斷宿怨之日; BNpcName 408 嬰猴, 965 平原闊步龍, 966 帕崔帕坦豹, 13 禿鷲; ENpcResident 1000926 布拉烏托塔, 1000927 威爾恩茲恩, 1002684/1002685 索爾克維布; EventItem 2000525 西蓋爾德的水袋, 2000526 西蓋爾德的皮包. All verbatim.
- Not run: dotnet, client, server, check_enemy_names.py (no quest here is playable). Engineering checks only.

**Conflicts with other lanes defining the same ids:**
- No file-path collision with any other lane patch.
- job-WAR defines 65853, 65854, 65855 in e27-job-WAR/ (name, level, capabilities identical to ours: 65853 event-enemies+quest-battle, 65854 quest-battle, 65855 eobj-interact+event-enemies+quest-battle). Duplicate definitions, different folders; register each id from one source only (suggest job-WAR as owner of Lv20-30 step content, class-MRD for the Lv5-15 quests and the corrections list). gap-order-1 lists 65853 under both class-MRD and job-WAR. gap-order-6 records 65852 as covered by class-MRD.
