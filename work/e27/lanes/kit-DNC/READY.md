# kit-DNC READY

Verdict: READY to integrate as data + 8 one-line hooks (engineering evidence only; nothing here is client or human-play evidence).
Measured: the checker (tests/Reimagined.DncKit.Checks) 400/400 cases pass at EVERY level 1-100 x {player ST, player AoE, AI companion ST, player ST with the 68790 quest lock open}, each case run twice for determinism
(30 s windows; Lv100 player ST 240 s covers every damage action and both dances). Result: `results-all-levels.json` (uses truncated to 12 per case). Earlier default-level run 76/76 at 60 s.
Switch: install D1/D2 + H1-H8 (HOOKS.md). Without D1 the job does not exist; with D1 but without H1-H8 the loader rejects the `dancer` key.
Unblocks: DNC 舞者 as a playable/AI-companion job from its start level 60 (quest 68785, data/jobs/job-quests.json) to 100 with the full sheet kit (46 engine abilities from the 50 sheet rows: 3 limit breaks and 解除閉式舞姿 18073 excluded),
all 18 traits listed, gauges 幻扇/伶俐/舞步, the Standard/Technical Step state machine, and level-bracketed spec rotations (30 brackets, ST + AoE + oGCD).
Conflicts: none by file (all new). Shared anchors with other kit lanes in Kit.cs/Casting.cs (see HOOKS.md); `GameplayKeys` gains one key `dancer`. The 技巧舞步 family is quest-gated (UnlockLink 68790): with `QuestLockInterim` ON (host default) it is owned,
with it OFF the checker verifies it is NOT owned and never used (case "locked").
Not done / needs the engine: see STATUS.md "Engine gaps".
