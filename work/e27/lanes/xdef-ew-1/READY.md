# READY xdef-ew-1 (2026-12-13)

Verdict: ready-data-only, inert. All 39 quests of the 曉月 slice 1 (chain positions 1-39, 69893 .. 69931) have a full definition `<id>.json` plus a scene map `scenes/<id>.json`, register.json, check.py, test_check.py: 81 NEW files, `0001-e28-xdef-ew-1.patch` (sha256 prefix d6482dfc7effd471). `git apply --check` OK on the dirty main tree; applied in an empty scratch repo after blk-npcs-ew: check.py 0 errors, test_check.py 19/19 planted mistakes caught. Never seen in the client.

Switch: none (nothing reads the folder). Unblocks: x-ew-1's "territory-not-served" blocker (placements of NPC targets resolve from the blk-npcs-ew tables; 0 npc-not-placed), per-step scene candidates/pins, kill/duty/QuestBattle references by id, capability tokens per quest.

Known slice problems: 67150, 67181 (Heavensward) and 68498 (Stormblood) do not fall into this slice; recorded in register `slice.knownProblems`.

Gates carried from x-ew-1: script-kind-unverified (19 quests) and standby-step (6) are recomputed per quest in `definition.gates`; the zone-not-served gates list the unserved territories. 556 open items (scene-pin-open 524, kill-name-open 20, step-completion-open 8, duty-data 2, quest-battle-data 2); 2 quests have open == [].

Conflicts: needs blk-npcs-ew applied first; x-ew-1 (same ids, different folder, superseded); sibling x-ew-2 must start at 69932 (register `nextSliceFirst`); duties 783/785 and QuestBattle 5051/5045 stay open in c5-ew-duties (no data file), referenced by id.
