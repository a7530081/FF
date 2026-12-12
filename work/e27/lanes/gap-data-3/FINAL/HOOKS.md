# gap-data-3 integrator hooks (shared files this patch does NOT edit)

All of the following is INFERRED from static script, sheet and reference evidence. None of it has been measured in the client.

1. **`data/original-client/quest-battles/index.json`**
   - **QB 42 (65888).** The current entry is seq 4, 可可比格, scene 15, with confidence `structure`.
     - Three lanes derive seq 5, 可可布奇 (1002310, Level 4009278, territory 145), scene 15: gap-data-3, gap-order-4 and the gap-data-4 crossLane clue.
     - Scene 15's speaker key is COCOBUKI.
     - Change the entry only after the live check: at seq 4, confirm that 可可比格 ends after scene 14 with no prompt; at seq 5, confirm that 可可布奇 shows the QB42 yes/no prompt.
   - **QB 15 (65665).** The index entry already matches: seq 3, 負傷的魔道士, scene 19. The open question is whether scene 18 plays first.
   - **QB 5063 (70127).** It has no index entry and no row in the local QuestBattle sheet.
     - The entry found in static data is seq 1, 馬瑟蘭 1006454, scene 2, with battle territory TerritoryType 1068 (script define TERRITORYTYPE0).
     - Add it only when the battle content has a source.
2. **`data/original-client/quests/scenes/<id>.json`** for 65589, 65665, 65748, 65888, 66391, 66894 and 70127.
   - The order-dp maps there are shifted. Replace each with the interactions of the per-quest file in this patch.
   - SceneDocs reads only `scenes/<id>.json`.
3. **Kill bindings** in `kill-bindings-e25d.json`:
   - BNpcBase 3566 at Level 5045957, 5046029 and 5046030 → BNpcName 3179 第六大隊魔導先鋒 (65589).
   - BNpcBase 187 at Level 3952090, 3952281 and 3952286 → BNpcName 901 棱柱礦爬蟲 (66039).
   - Both bindings are per instance, because the same bases carry other names elsewhere.
   - Run `tools/job_audit/check_enemy_names.py` once an encounter is generated.
4. **`playable.json`:** add none of these quests. 65748 is closed only by gates, and `Reachable()` ignores gates.
