# c5-sb-optional FINAL (2026-12-12; patch built and checked at HEAD f61df076-39ef0c3f, `git apply --check` re-run OK at cd242cec; no data/, src/ or config/ change in that range)

## Verdict
ready-data-only. The review verdict is "integrate". No must-fix items.
- Nit (`edit*.py` scratch files in the lane folder): they are tracked in HEAD and not in the patch. I left them alone; the integrator may drop them.
- Nit (TC install path in the `installedBuild` string): a read-only reference; left as is.

## Version chosen
- **Codex alternative in work/codex/takeover2:** none. There is no `takeover2/c5-sb-optional`, and a grep of `takeover2/wave*` for sb-/Stormblood/紅蓮 finds nothing.
- **Codex `work/codex/sb-base/optional-quests`** (535 default-off definitions): stays 要改, not applied. It has 1,504 unresolved intermediate steps and non-NPC report ends. It is used only as the clue list for the set; every row was re-read from the Quest sheet.
- **The patch is the reviewed lane patch, byte-identical:** `FINAL/c5-sb-optional.patch`, sha256 fb5355bd...f123.
  - `build_c5_sb_optional.py` re-run against the current tree gives output byte-identical to the patch files (`diff -r` empty apart from check.py and test_check.py, which the builder does not write). Nothing needed regenerating. The builder input `work/codex/sb-base/optional-quests/inventory.json` did not change between f61df076 and cd242cec.

## Files the patch adds
45 new files under `data/original-client/quests/e27-sb-optional/`; it modifies nothing:
- register.json (`quests: []`, 430 `notRegistered`; copy in FINAL/)
- inventory.json
- quest-exp-61-70.json (ParamGrow rows 61-70, data only, not loaded)
- 20 inert draft definitions: 68240 68243 68246 68291 68296 68361 68384 68400 68425 68458 68472 68473 68474 68475 68476 68541 68633 68675 68713 68714
- the 20 matching `scenes/<id>.json`
- check.py
- test_check.py

## Hooks the integrator must add
None. No loader globs `quests/` subfolders, so the data is inert. To register a quest later:
1. serve its territory and the system handler it needs;
2. confirm its scene map;
3. move it from `notRegistered` to `quests[]` and rerun `check.py --sheets`.

## Switch
None.

## Playable after integration
0 of 430. All 20 drafts are blocked by an unserved territory, and 7 of them also by a missing system.
- **20 drafts, shortest live path:** serve one SB field, for example 613 紅玉海, with `npcs/<T>.json`, then play 68243 翡翠與紅 once. They also need quest-exp rows above Lv60: merge `quest-exp-61-70.json` (owner decision 1).
- **System blockers on the 7 drafts** (from `register.json` `notRegistered[].blockers`):
  - 68296 緘默之民: OtherReward 風脈泉. The reward rule belongs to c5-sb-currents.
  - 68458: OtherReward 開放刺魚, plus the crafter/gatherer model (漁師).
  - 68541, 68675, 68713 and 68714: custom-delivery (SatisfactionNpc 2/3/4/4; no owner, no handler), plus the crafter/gatherer model.
  - 68633: UNLOCK_BANZOKU, plus beast-tribe-ledger (BeastTribe 11), plus the crafter/gatherer model.
  - Possible owner of the crafter/gatherer model: the adapt-crafting-gathering lane (owner decision: crafting and gathering as in the original). Not verified that it covers quest ClassJobCategory acceptance.
- **Hunt drafts 68472-68475:** blocked only by territory and quest-exp. Their bill rules belong to c5-sys-hunts.
- **Proposals 68422 思鄉心切 (146) and 68722 貧民窟的希望 (131/141/156):** served territories, but multi-target steps map by scene order only. Live: test-grant the predecessors (68089/68421, 68717) and record which scene each NPC plays.
- **The other 408:** blocked by capability (eobj-interact 136, event-enemies 113, instance-duty 27, emote 14, quest-battle 5) and by system (beast-tribe-ledger 98, crafter-gatherer-model 44, otherReward 25, ...). 366 have incomplete step lists. Kill targets: BNpcName OPEN.

## Checks run
- `git apply --check FINAL/c5-sb-optional.patch` from the repo root: OK.
- Scratch `git archive HEAD` export with its own `git init`: the patch was really applied with `git -c core.autocrlf=false apply`, together with the other three c5-sb FINAL patches, with no collision.
- `check.py` and `test_check.py` with `--root` = the scratch export fail with `KeyError: 67090`. This is because `data/story/quests/quests` is untracked, so it is not in the export.
- They were therefore run with `--root` = the live repo (read-only) and `--lane` = the scratch-applied folder:
  - `check.py --sheets`: PASS (sheets).
  - `test_check.py --root <repo> --sheets`: 27/27, including 24 negative mutations.
- **Independent name spot-check** (`tools/job_audit/local_excel`, Quest sheet): 68240 紅玉公主的秘密, 68296 緘默之民, 68472 初級雄兵狩獵任務, 68541 梅・娜格的老主顧, 68714 逼近崖畔亭的黑影 all equal. The review already matched 14 names and 14 issuers.
- Not run: .NET, run-suites, check_enemy_names.py (no enemy name written), any game or server.

## Conflicts with other lanes defining the same ids
- **Quest definition files:** none. A scan of every `work/e27/lanes/**/*.patch` for an added `<id>.json` with the 20 draft ids finds only this lane, and HEAD has none.
  - No overlap with c5-sb-jobs (89 ids, intersection empty) or with x-sb-1..4 (main story, genre 6/7).
- **c5-sb-currents** lists all 24 of its side-quest currents (68175 ... 68327) as references. All 24 are in this lane's `notRegistered`, and 68296 is drafted here. They are complementary, not duplicates: the current reward rule belongs to c5-sb-currents.
- **`quest-exp-61-70.json`:** no other lane adds a quest-exp extension (patch scan). c5-sb-jobs and x-sb-* need the same rows, so merge it once into `quest-exp.json` if the owner agrees.
- **Text-only cross references:** c5-ew-optional and c5-shb-optional mention 68693, 68704 and 68725. The ids stay here (Quest.Expansion 2).
