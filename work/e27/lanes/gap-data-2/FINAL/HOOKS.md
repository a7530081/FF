# gap-data-2 integrator hooks (shared files this patch does NOT edit)

Each per-quest file carries the exact block to merge. Labels: MEASURED is a sheet fact; INFERRED is a scene alignment.

1. **65645, intro tour.**
   - Append `65645.json` `introTourRow` to `data/original-client/quests/intro-tour.json` `quests`. The limsa tour then holds [65644, 65645]. The builder is `work/e26/tools/build_intro_tour.py`.
   - Add `65645.json` `definition` to `playable.json`. Capability `attune` is served only through IntroTour under `OF_QUEST_INTRO=1`.
2. **`data/original-client/quest-battles/index.json`.** Each file's `questBattleEntry` carries the new entry.

   | QB | Quest | Current entry | New entry |
   |---|---|---|---|
   | 14 | 65697 | seq 2 呂凱洛 scene 5 | seq 3 庫普魯・叩波 (1003002) scene 5 |
   | 29 | 66005 | seq 3 紋有藍色刺青的男人 scene 19 | seq 4 索扎伊・拉扎伊 (1002647) scene 19 |
   | 57 | 66260 | seq 2 科姆希奧 scene 4 | seq 3 克拉克希奧 (1002998) scene 4 |

3. **`scenes/65697.json`, `scenes/66005.json`, `scenes/66260.json`.** Apply each file's `sceneMapEdits`:
   - 66260 scene 90 becomes the seq 0 accept scene.
   - Scene 4 is removed from 科姆希奧.
4. **65959.** Add `killBinding` (BNpcBase 130 at Level 5607530 → BNpcName 3342 蛻皮蝙蝠, INFERRED) to `kill-bindings-e25d.json`. Then run `tools/job_audit/check_enemy_names.py` once an encounter exists.
5. **Generator gate (66751, 65645).** The gate must accept EObj and Aetheryte targets/receivers, not only ENpc placements.
6. **After merging,** run `check_gap_data_2.py --merged`.
