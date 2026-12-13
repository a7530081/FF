# 2026-12-13 第 0 步逐檔分類

基準 950a08ea。保留 Git 短狀態，M 代表已追蹤修改，?? 代表未追蹤。排除測試器執行時的 run.lock。清單未收錄本次新增的交接及備份。

## 甲類 4 件

```text
?? work/e28/tools/merge_e27c_msqc.py
?? work/e28/w-build1-base.out
?? work/e28/w-ck-build-3.out
?? work/e28/w-ck-e27.out
```

## 乙類 184 件

以下按來源分列，不拆分處置。work/codex 內含接手前的 Codex 作業，無法僅憑 git status 判定每份作者。

### 主樹及其他位置 63 件

```text
 M Play-Trial.cmd
 M data/original-client/quests/scene-flags.json
 M docs/original-client-play.md
 M src/Reimagined.OriginalFront/DutyHost.cs
 M src/Reimagined.OriginalFront/Program.cs
 M src/Reimagined.OriginalFront/QuestHost.cs
 M src/Reimagined.Runs/ClientDuties.cs
 M src/Reimagined.Runs/ClientQuests.cs
 M src/Reimagined.Runs/IntroTour.cs
 M src/Reimagined.Runs/QuestTradeMulti.cs
 M src/Reimagined.Runs/RunService.Quests.cs
 M tests/Reimagined.Duty.Checks/Program.cs
 M tests/Reimagined.IntroTour.Checks/Program.cs
 M tests/Reimagined.QuestVars.Checks/Program.cs
 M tests/Reimagined.StationTrial.Checks/Program.cs
 M tests/Reimagined.TradeMulti.Checks/Program.cs
 M tools/original-client/quests/build_scene_flags.py
 M work/e14/run-suites.sh
 M work/e26/tools/build_trade_multi.py
 M work/e28/live-checklist.md
 M work/e28/paths.txt
 M work/e28/specs/login-unlock-state.md
 M work/e28/specs/opening-cutscenes-and-scene-flag-rows.md
 M work/e28/specs/trade-single-retry.md
 M work/lane-scenes/build_scenes.py
 M work/original-client-run/bridge_front.py
 M work/original-client-run/event_flow.py
 M work/original-client-run/intro_tour.py
 M work/original-client-run/scene_flag_table.py
 M work/original-client-run/test_eobj_install.py
 M work/original-client-run/test_intro_tour.py
 M work/original-client-run/test_quest_vars.py
 M work/original-client-run/test_scene_flag_table.py
 M work/original-client-run/test_station_flow.py
 M work/original-client-run/test_trade_multi.py
 M work/original-client-run/trade_multi.py
 M work/original-client-run/zone_c.py
?? c5-sys-achievements.patch
?? data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json
?? data/original-client/quests/e27-c/65614.json
?? data/original-client/quests/e27-c/66058.json
?? data/original-client/quests/e27-c/66426.json
?? data/original-client/quests/e27-c/register.json
?? data/original-client/quests/e27-c/scenes/65614.json
?? data/original-client/quests/e27-c/scenes/66058.json
?? data/original-client/quests/e27-c/scenes/66426.json
?? data/original-client/quests/instance-content-unlock.json
?? src/Reimagined.OriginalFront/LoginUnlockChecks.cs
?? src/Reimagined.OriginalFront/OpeningSeenChecks.cs
?? src/Reimagined.Runs/LoginUnlock.cs
?? src/Reimagined.Runs/OpeningSeen.cs
?? tools/quest-e27c/build_e27c.py
?? tools/quest-e27c/check_e27c.py
?? tools/quest-e27c/test_e27c.py
?? tools/story/build_instance_content_unlock.py
?? work/e26/review/02-code-only.patch
?? work/e26/w-ranges/suite-run.out
?? work/e27/w-final-runner.out
?? work/original-client-run/login_unlock.py
?? work/original-client-run/scene_chain.py
?? work/original-client-run/test_login_unlock.py
?? work/original-client-run/test_opening_director.py
?? work/original-client-run/test_scene_chain.py
```

### work/codex 121 件

```text
 M work/codex/baseline/baseline.md
 M work/codex/inventory/report.md
 M work/codex/state-drafts/STATE.md
?? work/codex/baseline/python-static-results.json
?? work/codex/cleanup/STATUS.md
?? work/codex/cleanup/can-delete.txt
?? work/codex/cleanup/classification.json
?? work/codex/cleanup/report.md
?? work/codex/cleanup/sizes-focused.md
?? work/codex/cleanup/sizes.md
?? work/codex/data-inventory/decision-files.md
?? work/codex/data-inventory/ignore-check-fixture/.gitignore
?? work/codex/data-inventory/nontext.json
?? work/codex/data-inventory/redact-header-fields.py
?? work/codex/data-inventory/refine-final-review.py
?? work/codex/data-inventory/refine-limits.py
?? work/codex/data-inventory/refine-patch-eof.py
?? work/codex/data-inventory/refine-report.py
?? work/codex/data-inventory/refine-scope.py
?? work/codex/data-inventory/refine-staging.py
?? work/codex/data-inventory/refine-threshold.py
?? work/codex/data-inventory/refine.py
?? work/codex/data-upload/ignore-check-fixture/.gitignore
?? work/codex/data-upload/refine-runtime.py
?? work/codex/docs-split/E10.md
?? work/codex/docs-split/E11.md
?? work/codex/docs-split/E12.md
?? work/codex/docs-split/E13.md
?? work/codex/docs-split/E14.md
?? work/codex/docs-split/E15.md
?? work/codex/docs-split/E16.md
?? work/codex/docs-split/E17.md
?? work/codex/docs-split/E18.md
?? work/codex/docs-split/E19.md
?? work/codex/docs-split/E20.md
?? work/codex/docs-split/E21.md
?? work/codex/docs-split/E22.md
?? work/codex/docs-split/E23.md
?? work/codex/docs-split/E24.md
?? work/codex/docs-split/E25-A.md
?? work/codex/docs-split/E25-B.md
?? work/codex/docs-split/E25-C.md
?? work/codex/docs-split/E25-D.md
?? work/codex/docs-split/E4.md
?? work/codex/docs-split/E5.md
?? work/codex/docs-split/E6.md
?? work/codex/docs-split/E7.md
?? work/codex/docs-split/E8.md
?? work/codex/docs-split/E9.md
?? work/codex/docs-split/STATE.md
?? work/codex/docs-split/STATUS.md
?? work/codex/docs-split/index.md
?? work/codex/docs-split/manifest.json
?? work/codex/docs-split/outdated.md
?? work/codex/event-enemy/after-result.json
?? work/codex/event-enemy/after2-result.json
?? work/codex/expansion-handoff/tail-emote/Probe.cs
?? work/codex/expansion-handoff/tail-emote/verified.json
?? work/codex/expansion-handoff/tail-emote/verify.py
?? work/codex/finish-offline-docs.py
?? work/codex/inventory/apply-codecheck-notes.py
?? work/codex/inventory/code-check-notes.md
?? work/codex/lookups/06-layout-counts-r10.json
?? work/codex/lookups/probe.json
?? work/codex/lookups/probe.py
?? work/codex/pack11/implement.py
?? work/codex/pack11/make-checks.py
?? work/codex/pack11/make-draft.py
?? work/codex/paths/before/tools/story/build_quest_scenes.py
?? work/codex/paths/before/tools/story/crosscheck_pack_quests.py
?? work/codex/paths/before/tools/story/cutb_parse.py
?? work/codex/paths/before/work/e14/run-suites.sh
?? work/codex/paths/before/work/lane-jobquests/build_jobquests.py
?? work/codex/paths/before/work/original-client-run/level_packets.py
?? work/codex/paths/before/work/original-client-run/run_e1.ps1
?? work/codex/paths/before/work/original-client-run/run_e3.ps1
?? work/codex/paths/before/work/original-client-run/sheets/_s.py
?? work/codex/paths/before/work/original-client-run/sheets/build.py
?? work/codex/paths/before/work/original-client-run/sheets/gen_bnpc_models.py
?? work/codex/paths/before/work/original-client-run/sheets/gen_charamake.py
?? work/codex/paths/before/work/original-client-run/sheets/gen_level_health.py
?? work/codex/paths/before/work/original-client-run/weather_front.py
?? work/codex/paths/before/work/original-front-build.sh
?? work/codex/paths/before/work/quest-data/common.py
?? work/codex/paths/finish-reports.py
?? work/codex/paths/make-patch.py
?? work/codex/paths/proposed/local-paths.json
?? work/codex/paths/proposed/tools/project_paths.py
?? work/codex/paths/proposed/tools/story/build_quest_scenes.py
?? work/codex/paths/proposed/tools/story/crosscheck_pack_quests.py
?? work/codex/paths/proposed/tools/story/cutb_parse.py
?? work/codex/paths/proposed/work/e14/run-suites.sh
?? work/codex/paths/proposed/work/lane-jobquests/build_jobquests.py
?? work/codex/paths/proposed/work/original-client-run/level_packets.py
?? work/codex/paths/proposed/work/original-client-run/run_e1.ps1
?? work/codex/paths/proposed/work/original-client-run/run_e3.ps1
?? work/codex/paths/proposed/work/original-client-run/sheets/_s.py
?? work/codex/paths/proposed/work/original-client-run/sheets/build.py
?? work/codex/paths/proposed/work/original-client-run/sheets/gen_bnpc_models.py
?? work/codex/paths/proposed/work/original-client-run/sheets/gen_charamake.py
?? work/codex/paths/proposed/work/original-client-run/sheets/gen_level_health.py
?? work/codex/paths/proposed/work/original-client-run/weather_front.py
?? work/codex/paths/proposed/work/original-front-build.sh
?? work/codex/paths/proposed/work/quest-data/common.py
?? work/codex/paths/scan-source.py
?? work/codex/paths/scan.json
?? work/codex/paths/scan.md
?? work/codex/paths/source-scan.json
?? work/codex/paths/source-scan.md
?? work/codex/preflight/approved-paths.nul
?? work/codex/save-backup/STATUS.md
?? work/codex/takeover/03-before-counter-results.json
?? work/codex/takeover/capture-baseline.py
?? work/codex/takeover/finish.py
?? work/codex/takeover/fixtures.py
?? work/codex/takeover/page-fixtures.py
?? work/codex/takeover/pipeline.py
?? work/codex/takeover/rebase-tests.py
?? work/codex/takeover/resume.py
?? work/codex/takeover/verified-stack-2.json
?? work/codex/takeover/verified-stack-3.json
```
