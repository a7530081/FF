# READY class-LNC

**Verdict: ready-data-only** (inert definitions, all `enabled:false registered:false live:false`; 0 quests registered, 7 blocked with measured blockers).

**Codex version chosen:** none (no work/codex/takeover2/class-LNC). Ours kept. STATUS.md lists Codex round2-fixes corrections (65583 seq3 missing Level row 3777652; 65571/65679 one vs two rows), stored in register.json `codexNotes`.

**Files the patch adds** (FINAL/class-LNC-tools.patch 2 files + FINAL/class-LNC-data.patch 8 files; both pass `git apply --check` from the repo root against HEAD f61df076; apply together):
- tools/e27-class-lnc/class_lnc.py, tools/e27-class-lnc/test_class_lnc.py (13 tests)
- data/original-client/quests/e27-class-LNC/{65583,65571,65679,65591,65592,65974,65975}.json, register.json

**Fix applied (REVIEW nit):** TC sheet path now `E27_TC_EXD` env var (default unchanged); `import os` added. Without sheets the checker reports INFO (not a pass for sheet checks).

**Hooks the integrator must add:** none. **Switch name:** none (inert; register.json `enabled:false`). A quest may be moved into `registered` only when its file shows `missingCapabilities: []`, `gates: []` and `class_lnc.py check` passes.

**Quests that would become playable:** 0 now. Needs: 65583 (event-enemies, eobj-interact; steps 2 and 4 no scene mapping), 65571/65679 (event-enemies, eobj-interact), 65591 (event-enemies, wait-at-location, quest-battle 7), 65592 (wait-at-location, eobj-interact, quest-battle 8 and 55), 65974 (event-enemies, eobj-interact; eobj 2001081 has no Level row), 65975 (eobj-interact, quest-battle 9 and 10). Live measurement still needed: which of the 8 crab rows / 2 nests count in 65583; one vs two kills per step in 65571/65679; whether eobj 2001081 exists at runtime; quest-battle entry scenes and enemy BNpcNames (QB 7, 8, 55, 9, 10 unbound); nameplate names.

**Checks run (scratch tree, FINAL patches applied for real):**
- `class_lnc.py check --root .`: 0 failures, 14 INFO; `--no-sheets`: 0 failures, 15 INFO.
- `test_class_lnc.py`: 13 tests OK (including the real-file test, which runs inside the applied tree).
- Independent TC-sheet spot-check (local_excel, not the lane checker): Quest 65583 無懼的尖槍, 65571/65679 勇氣之卵石, 65591 實力的證明, 65592 命運的長槍, 65974 功勳卓越之人, 65975 勇氣的證明; BNpcName 603 河堤盲頭蟹, 41 飛蠅群, 592 鈍蟾蜍, 120 安樂蜥, 21 小頑童, 607 狂怒樹妖, 613 紅氣球怪, 16 狂野疣豬, 17 氣球怪, 38 黑蝙蝠; EventItem 2000230 惡臭的誘餌. All verbatim matches.
- Not run: dotnet, front, client, server, check_enemy_names.py. Engineering checks only.

**Conflicts with other lanes defining the same ids:**
- No file-path collision with any other lane patch.
- 65975 also has a definition in job-DRG (e27-job-DRG/65975.json, different folder); gap-order-3 records 65592 and 65975 as covered here. gap-data-1 records 65583 as covered by this lane. Integrator registers from one source only.
