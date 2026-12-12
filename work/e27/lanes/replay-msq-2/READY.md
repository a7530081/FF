# replay-msq-2 READY

Verdict: READY as data (inert). Engineering check PASS (checker 0 errors/1 warning, 7 unit tests OK, `git apply --check` OK). Not client-verified: only 69393 was touched live (partially).
Switch: none. Nothing reads `tests/fixtures/e28-replay/`; a walker opts in by reading `msq-2/index.json`.
Unblocks: per-quest independent assertions for 73 quests (orders 73-145 of the 2.0 story): step order, actor/EObj/item/emote/kill/duty/battle ids, expected quest seq after each step, reward block, and an explicit `open[]` list where the data cannot settle a step.
Conflicts: none with other patches (new paths only under tests/fixtures/e28-replay/msq-2 and tools/e28_replay). Regenerate (HOOKS H3) after msq-b and blk-msq-missing are merged, because 66280/66282/66284 are built from their overlays.
