# gap-data-4 integrator hooks (shared files this patch does NOT edit)

All entries below are INFERRED from the event-order tiling and speaker/text anchors. Keep the gates until each one is measured.

1. **`data/original-client/quest-battles/index.json`**

   | QB | Quest | Current entry | New entry |
   |---|---|---|---|
   | 89 | 66992 | seq 1, 敏菲利亞, scene 4 (join) | seq 2, 赫利・博爾達 1009282, scene 4 |
   | 97 | 65751 | seq 4, 燕, scene 23 (order-dp) | seq 5, 朧 1010618, scene 23 |
   | 91 | 65680 | seq 5, 賈可, scene 19 | already matches; no change |

2. **`data/original-client/quests/scenes/<id>.json`** for 65680, 65751, 66047, 66412 and 66992: apply the interaction changes in each file's `e27-gap-data-4.changes`. SceneDocs reads only those files.
3. **65991 kill binding:**
   - BNpcBase 39 in territory 134 → BNpcName 962 海岸蛞蝓 (INFERRED).
   - The second kill entry points at Level 4260927 (ENEMY3), not 4260926.
   - Run `tools/job_audit/check_enemy_names.py` once an encounter exists.
4. **`playable.json`:** do not add any of these quests.
