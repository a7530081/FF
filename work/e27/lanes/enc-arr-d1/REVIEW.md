# REVIEW enc-arr-d1 (read-only review, HEAD 4f1717d6)

Verdict: integrate (minor notes, no blocker).

- Applies: `git apply --check` passes.
- New files only: 7 files, all `/dev/null` to `b/`. 5 JSON under data/original-client/encounters/e28-arr-d1, 1 checker, 1 test.
- Inert: switches registered/enabled false and finalDeathBinding null (checker enforces them, test_switch_on covers it). Nothing reads the folder until HOOKS.md hook 1 (`E28_ENC_ARR_D1=1`, a proposed env var that does not exist yet).
- Absolute user paths: none in the data. The test file defaults EXD to `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`. It is overridable by env and read-only; minor.
- Network: none. Source URLs (BossMod, cactbot, Garland) appear only as evidence strings. No socket, urllib or subprocess in the code.
- Names: spot-checked 12 names against BNpcName_0_tc.exd (主宰者 加爾梵斯, 銳牙夸爾, 麥迪森船長, 海虎牙 鄧恩, 虛無魂魔, 強腕的居格斯, 怒水腐液, 憤怒的科托斯, 伊弗利特, 壞血野狗, 屍鬼士兵, 古殼蟹). All present. The checker compares Column0 for all 248 ids and the 47 Action rows. I did not run it, per the no-suites rule.
- Web-sourced values: labelled MEASURED, Community, INFERRED or OPEN. HP is `value: null` except Sastasha, which is marked INFERRED. No invented HP. The tests include test_hp_invented.
- Tests: 9, each with assertions. They mutate copies and expect the checker to flag the change. They depend on the installed sheets, the venv and state/test-work/story-schemas.
- STATUS: honest. It lists what was not run (.NET, game, check_enemy_names.py) and states the OPEN items.
- Notes for the integrator: do not spawn together with the spawn dataset's ambient points (same instance ids); the Kottos/Gyges base disagreement is flagged in the data (`baseAgreesWithBossMod=false`); `check_enemy_names.py` does not read this folder, so wire the new checker in.
