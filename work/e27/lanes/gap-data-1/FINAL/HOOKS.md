# gap-data-1 integrator hooks (shared files this patch does NOT edit)

Each change below is INFERRED, not measured in the client. Keep the quests closed until the live checks in `../STATUS.md` pass.

1. **`data/original-client/quest-battles/index.json`**
   - **QB 37 (66086):** today the entry is seq 1, actor null, scene 2, structure. Set the actor to 穿袍子的少女 (ENpc 1003996, listener 0) and keep scene 2.
   - **QB 47 (66218):** today the entry is seq 1, 不滅隊軍官, scene 5, join. The lane gives seq 2, 飛空艇乘務員 (1004887, listener 4), scene 5. A second prompt is scene 13 (range Level 4126799). Remove the QB47 prompt from 不滅隊軍官 scene 4 and from 黑渦團軍官 scene 12.
   - **QB 24 (65950) and QB 51 (65994):** the index already matches this lane's entry. No change.
2. **`data/original-client/quests/scenes/66086.json`:** move scene 2 from EObj 2001853 to ENpc 1003996. EObj 2001853 now gets scene 3 (empty, order-dp).
3. **`scenes/66218.json`:** scenes 5 and 13 belong to listener 4 (1004887) and listener 12 (range 4126799). They do not belong to 1004883 (4+5) or 1004885 (12+13).
4. **`scenes/65950.json`:** listener 3 (吉姆托塔 1002237, seq 3) owns scene 5. It is not unused.
5. **`scenes/66726.json`:** seq 5, 咕波洛・叩普 1008277 → scene 20. The seq 3/4 escort layout stays OPEN.
6. **`definitions-e25d.json` 65690 seq 1 kills:** use the five listener rows 5110345, 5110346, 5110348, 5110349 and 5110352 instead of the duplicated list. Do this only if that file is regenerated; the per-quest file already carries the fix.
7. **`playable.json`:** do NOT add any of these quests.
