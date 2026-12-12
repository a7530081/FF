# READY job-WAR

**Verdict: ready-data-only** (inert definitions + inventory; register `enabled:false`, `playableAdds: []`; 0 quests become playable).

**Codex version chosen:** none (no work/codex/takeover2/job-WAR). Ours kept. REVIEW.md said integrate and listed no must-fix items, so no content changed.

**Regenerated against current HEAD:**
- `work/e27/lanes/job-WAR/build_lane.py --repo <scratch tree of HEAD> --stage <scratch>` was run. All 13 data files match the patch content after ignoring line endings. The builder writes CRLF on Windows; the patch carries LF.
- FINAL/job-WAR.patch was rebuilt from an applied scratch tree. Its content equals the original job-WAR.patch.

**Files the patch adds** (FINAL/job-WAR.patch, 14 new files, no edits; `git apply --check` from the repo root OK at HEAD 26eea7f6):
- data/original-client/quests/e27-job-WAR/{65853,65854,65855,66121,66585,66586,66587,66588,66589,66590,66655}.json, inventory.json, register.json
- tools/e27-job-war/check_job_war.py

`build_lane.py` stays in the lane folder only. It is not in the patch.

**Hooks the integrator must add:** none. **Switch name:** none. Nothing reads the folder (`git grep e27-job-WAR HEAD -- src tools tests work/original-client-run` gives 0 hits).

**Quests/duties/items it would make playable after integration: 0.** register.json `waitingForCapability`:
- event-enemies: 65853, 65855, 66586, 66587, 66588, 66589
- quest-battle: 65853, 65854, 65855, 66585, 66590 (QB 26/27/28/66/67)
- eobj-interact: 65855, 66121, 66585, 66655
- instance-duty: 66655

Beyond the missing capabilities:
- 66585 (job unlock, 戰士之證 / OtherReward 12) needs a job-change rule. No server code handles Quest.OtherReward.
- 66588 and 66589 are closest to playable. Every data gate passes; they wait only for event-enemies.
- 66586 and 66587 wait for event-enemies plus an order-dp scene measurement.
- 65855's three search events use BNpcBase 9 with no BNpcName. This stays unbound.
- QB enemy names are reference candidates.
- EXP stays null (ParamGrow formula not recovered).

Live measurements still needed:
- Scene order on the order-dp steps.
- The 66585 job-change packet.
- The quest-completed flag packet for 戰慄 40, 原初之魂 49, 秘銀暴風 16462, 鋼鐵旋風 51 and 戰嚎 52.
- Event-enemy spawn triggers for 66586-66589.
- The optional-reward choice window for 65853/65854/65855.

**Checks run (scratch git tree from `git archive HEAD`, FINAL patch really applied):**
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e27-job-war/check_job_war.py --repo .` → `OK job-WAR: 11 quests, ... playableAdds=[]`. Passed with both core.autocrlf=false and true.
- Negative test: renaming 65854 to 突破阻隔X → `FAIL (1) 65854 name/level/nativeId differs from class-MRD-WAR.json`, rc=1.
- TC-sheet spot-check: 22 entries, 0 mismatches.
  - Quest: 65853, 65854, 66585 責任與使命, 66588 英雄巡禮, 66589 較量, 66590 頂級戰士, 66655 復甦的上古武器（勇悍斧）, 66221 為了財富為了國家.
  - ENpcResident: 1002682/1002684/1006761 索爾克維布, 1006771 葡萄酒港自警團團長.
  - Action: 40 戰慄, 46 飛斧, 49 原初之魂, 51 鋼鐵旋風, 52 戰嚎, 16462 秘銀暴風.
  - BNpcName: 2010 巨型沙蠕蟲, 2013 無管角石, 2014 翡翠火焰蜥蜴, 2015 海奎特, 1832 武伽瑪羅巡邏員, 1833 武伽瑪羅採石員.
  - The kill bindings themselves stay labelled T3 INFERRED (Garland pairing), except 紅螳螂 (T1).
- Not run: dotnet, server, client, check_enemy_names.py (nothing registered). These are engineering checks only.

**Conflicts with other lanes defining the same ids:**
- No file-path collision.
- class-MRD/FINAL defines 65853, 65854 and 65855 in e27-class-MRD/. Name, level, previous and capabilities are identical:
  - 65853: event-enemies + quest-battle
  - 65854: quest-battle
  - 65855: eobj-interact + event-enemies + quest-battle
- class-MRD's READY suggests job-WAR as owner of the Lv20-30 step content. This lane agrees: register these three ids from job-WAR only.
- 65855's enemy identity stays OPEN in both lanes (base 9, no name).
- c5-hw-jobs/FINAL lists 66121 as `ownedElsewhere: job-WAR`.
- gap-order-1, gap-order-2, gap-order-4, gap-order-5, gap-order-6, gap-data-2, gap-data-3, gap-data-4 and gap-cap-4 list ids of this lane only as covered or group members. They are not competing definitions.
