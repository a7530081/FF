# Lane gap-data-6 (MISSING DATA, slice 6 of 6): STATUS

Patch lane. Deliverable: `gap-data-6.patch` (sha256 fb507d6c2558fe7599c9ddd2475ff9c5e4b07f889f65af591808b26feae15304). It adds NEW files only, all under
`data/original-client/quests/e27-gap-data-6/`: 10 corrected per-quest definitions, `register.json`, and the checker `check_gap_data_6.py`.
No shared list is touched (no change to playable.json, definitions-e25d.json, scenes/*.json or the indices). Nothing was run in the client or the server.
**Every quest stays CLOSED.** Each one still lacks a front capability and/or has gates left (see the table).

## Selection (reproducible, recomputed by the checker)
`work/codex/arr-base/quest-status.json`: status == OPEN, and reason matches
`/no scene mapping|has no BNpcName|spawn membership|spawn group|not placed|placement/i`. That gives 85 entries. They are sorted by id, and this lane takes those with index % 6 == 5:
65624 65684 65792 65856 65900 65992 66047 66103 66412 66591 66610 66629 66882 70058.
(The task's group text names "spawn group", so the reason "spawn membership ... unverified" was counted. Without it the group has 75 entries.)

Covered by other lanes (a per-quest definition already exists in their patch, checked with grep of `+++ b/.../<id>.json`): 66103 (class-PGL, job-MNK),
66591 (job-PLD), 66610 (job-BLM), 66629 (job-SMN). No file was written for these.

## Per-quest results
Status values. RESOLVED: the datum is fixed by a local sheet and corroborated. RESOLVED-REFERENCE: Sapphire 3.3 reference plus client-script agreement. CANDIDATE: content inference that still needs a client check, so it is written as an order-dp gate. PARTLY: name fixed, spawn/trigger still open. OPEN: unresolved.

| quest | name | missing-data gate | result | datum found | evidence (main) | remaining gates / capabilities |
|---|---|---|---|---|---|---|
| 65624 | 大鬥將的末路 | steps [2] no scene | CANDIDATE | seq2 伊爾伯德 1010533 -> sc5; seq3 1010046 -> sc6 (QB 101), replacing speaker-join 5->6 | MEASURED: quest text row 57 ILBERD_000_040 ("Bluefog soldiers saw her go north") + journal SEQ_03; scenes/65624 sc5 WalkOut, sc6 YesNoQuestBattle=101; listener spawn seq 2/3. INFERRED: content-based assignment | order-dp [2,3]; cutscene, quest-battle |
| 65684 | 不動搖的決意 | steps [5] no scene | CANDIDATE | seq5 維・凱碧 1010251 -> sc40 (QB 94); seq4 賈可 playPlan [39,40] -> [39] | MEASURED: rows 91 VKEBBE_000_075 / 92 VKEBBE_000_080, journal SEQ_05, sc40 YesNoQuestBattle=94 | order-dp [2,4,5] |
| 65684 | | BNpcBase 2864/2865/2866 no BNpcName | **OPEN** | candidates 3185 地靈看門人 (Garland zone 31 = step zone), 2686 法外地靈, 3020 地靈伏兵 | MEASURED Level 5110359-61 (t135); INFERRED Garland pairs; AkuTrack has no observation of these bases | 3 kill-name gates; event-enemies, hand-over, quest-battle |
| 65792 | 粉碎戰斧的劍風 | event enemy 1390 name inferred / spawn unverified | PARTLY | 1390 @ Level 4148249 -> BNpcName 1178 疾風怒濤 法爾莫爾 (also 1246 -> 1179) | MEASURED Level + BNpcName rows; INFERRED AkuTrack records 10531 (0.5 m), 13834172 (2.0 m) | spawn membership/trigger gate; order-dp [5]; emote, event-enemies, hand-over |
| 65856 | 成功的兩面 | steps [3] no scene | CANDIDATE | seq3 維斯坦 1002947 -> sc16; seq2 reminder -> sc15; seq4 1002955 -> sc17 (QB 18); dropped wrong 1002955->15 and 1002952->16/17 | MEASURED rows 72 WYSTAN_000_40, 73 WYSTAN_000_50, 80 BRASSSENTRY_000_57 + journal SEQ_03/04; sc17 YesNoQuestBattle=18 | order-dp [2,3,4,6]; hand-over, quest-battle. Note: definitions-e25d has no questBattles row for 65856 although Lua QUESTBATTLE0=18 |
| 65900 | 黑市交易 | receiver has no placement | RESOLVED | 1010849 -> Level 5580513, t145 (192.427,-27.482,199.351) | MEASURED Level row Object 1010849 type 8, the only such row (checker reads the whole sheet); INFERRED AkuTrack EventNpc 1010849 at the same spot x2 | |
| 65900 | | BNpcBase 363/2844 no BNpcName | RESOLVED | 363 @5589283 -> 3332 黑市商人的護衛; 2844 @5589286 -> 3333 黑市商人的護衛隊長 | MEASURED BNpcName/Level rows; INFERRED AkuTrack base+name observed 4.6 m / 0.0 m from the Level rows; Garland pairs | K2 kill requirement (count policy, not missing data); eobj-interact, event-enemies |
| 65992 | 策劃戰術的關鍵 | steps [3,5] no scene | CANDIDATE | seq3 克・莉霞 1005199 -> sc3; seq4 1005200 -> sc4 (QB 50); seq5 1005201 -> sc12; finish 1005201 -> sc21; dropped unnamed 1005202->12, 1005203->21 | MEASURED rows 55-61 KLYHIA_000_020-026, 65-74 KLYHIA_000_040-046 + journal SEQ_03-06; sc4 YesNoQuestBattle=50 | QB 50 entry gate; order-dp [3,4,5]; quest-battle, scene-zone-move |
| 66047 | 英雄之卵 | steps [2] no scene | RESOLVED-REFERENCE | seq2 贊特海爾 1001029 -> sc10 -> 11; EObj 2001690 -> 7, 2001691 -> 9; officers seq1 -> 3/4/5, seq2 -> 30/31/32 (former order-dp heads shifted by one) | MEASURED scene speakers FLAME/SERPENT/STORMOFFICER, ZANTHAEL; REFERENCE Sapphire ManFst300.cpp lines 109-143, 224-239, 386-395 | no gate left; still closed: cutscene, eobj-interact |
| 66412 | 寂靜的葬送 | steps [2,4] no scene | RESOLVED-REFERENCE | seq2 bodies 1006345-48 -> 4/6/8/10; seq4 1006349 -> 30, 1006344 -> 32, 1006350 -> 34, 1006351 -> 36; 車夫 1006362 seq4 -> 47 (was mis-bound to 1006349); each body is preceded by an event action (client defines 15/16/17) | MEASURED client defines + IsAcceptEvent seq 2/4 actor lists; REFERENCE Sapphire GaiUsb507.cpp lines 147-275 | order-dp [1]; hand-over (served only with OF_QUEST_ALLOW_HANDOVER=1) |
| 66882 | 水晶失竊事件 | event enemy 2853 name inferred / spawn unverified | PARTLY | 2853 @4620255 and 2877 @4620257 -> 2670 不明身份的掠奪者 | MEASURED Level/BNpcName; INFERRED AkuTrack 828255 (0.0 m), 25136700 (0.0 m) + more | spawn membership/trigger gate; event-enemies |
| 70058 | 超越幻想，究極武器 | steps [6] no scene | CANDIDATE | seq6 拉哈布雷亞 1039201 -> sc24 (QB 5061 prompt) -> sc25 (cutscene 2873) | MEASURED sc24 is the only YesNoQuestBattle (SYSTEM_100_900 level notice), journal SEQ_06, ENpcResident 1039201 | QB 5061 entry gate; order-dp [2..7]; instance-duty, quest-battle, scene-zone-move |

Tally: 10 quests authored. Missing-data gates resolved with sheet evidence: 2 quests (65900 placement + 2 kill names). Resolved at reference tier: 2 (66047, 66412).
Content candidates, now order-dp: 5 (65624, 65684 scene, 65856, 65992, 70058). Name-only (spawn/trigger still open): 2 (65792, 66882). Still OPEN: 1 gate group (65684 kill names).
All 10 remain closed.

## Files and how to use them
- `stage/.../<id>.json` (schema e27-gap-data-6-quest/1): `definition` = the definitions-e25d entry with this lane's edits applied. New interactions carry an `e27` block {basis, sceneTextKeys}, and confidence is `order-dp` (content inference) or `reference` (Sapphire). The file also has `edits` (every removed or added interaction), `gatesRemoved` / `gatesAdded` (exact strings), `resolutions` (gate, status, datum, evidence with MEASURED/INFERRED/REFERENCE/OPEN labels, live measurement) and `baseDefinitionSha256`.
- `register.json`: the selection, the covered quests, and per quest {file, results, remainingGates, capabilities, closed: true}. Integrator: when merging, replace the definitions-e25d entry with `definition`. The `scenes/<id>.json` scene maps were NOT regenerated, so regenerate or override them in the same change.
- `check_gap_data_6.py` (repo root: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-6/check_gap_data_6.py [--akutrack]`) re-checks:
  - the slice recomputation and the covered quests against the other lanes' patches;
  - the sha of each base definition (FAIL on drift);
  - the gate bookkeeping, and that every quest is still closed;
  - every edited interaction: it exists in the base or result, the actor is a client ACTOR/EOBJECT define, the name is verbatim ENpcResident, the scenes exist, the text keys are equal, and YesNoQuestBattle matches QUESTBATTLE0;
  - Sapphire `case <Actor>` reaching the cited Scene;
  - changed kills: BNpcBase row, verbatim BNpcName text, Level Object;
  - the receiver Level row (Object/territory/type/position, only row in the whole Level sheet);
  - every cited quest-text row key;
  - with `--akutrack`, every cited AkuTrack record (base, name, zone, distance <= 5 m from the Level row).
- `build_gap_data_6.py`: the generator. It writes only inside this lane folder.

## Exactly what was run
- Reading and analysis only (venv python `-I -B -X utf8`): quest-status.json, definitions-e25d.json, records.json, data/story/scenes/*.json, the nj4h96 readable script `gaiuse418_00088.txt`, exd sheets (ENpcResident, BNpcName, BNpcBase, Level, quest text) via tools/job_audit/local_excel.py, AkuTrack catalogue (gz, streamed), Garland mob.json, Sapphire cpp (read and grep). Scratch scripts were in the session scratchpad, outside the repo.
- `build_gap_data_6.py`, then `check_gap_data_6.py --root D:/Download/remake --akutrack`: PASS. A mutation test on a scratch copy (wrong BNpcName text, wrong Level row, wrong scene, wrong text row) gave 7 FAIL as expected.
- `git apply --check work/e27/lanes/gap-data-6/gap-data-6.patch` from the repo root: OK (writes nothing). `git apply --numstat`: 12 new files.
- Not run: tools/job_audit/check_enemy_names.py (it checks generated sources; rerun it after the integrator generates from these definitions), .NET build/tests, run-suites.sh, any client/server.

## Open items: shortest live measurements
1. **65684 kill names (top open item)**: seq 1 at 廢棄小屋 (t135, about 522,96,-454). When the three guards spawn, read the displayed name and the BNpcName id in the spawn packet. Expected one of 地靈看門人 3185 / 法外地靈 2686 / 地靈伏兵 3020.
2. 65624: seq 2 at 藍霧營地, talk to 伊爾伯德 1010533 and expect scene 5. At seq 3 at 青磷精煉所, 1010046 should give scene 6 (QB 101 prompt).
3. 65856: seq 3 in 金庫靈柩亭, talk to 維斯坦 1002947 and expect scene 16. At seq 4 at the ruins, 1002955 should give scene 17 (QB 18).
4. 65992: seq 3, 克・莉霞 1005199 should give scene 3. Seq 4, 1005200 should give scene 4 (QB 50). Seq 5, 1005201 should give scene 12 (2-choice menu).
5. 65684: seq 5, 維・凱碧 1010251 should give scene 40 (QB 94).
6. 70058: seq 6 in t1053, 拉哈布雷亞 1039201 should give scene 24 (QB 5061).
7. 65792: seq 6 near (141,53,229) t140. Find what spawns 粗野的斧術士 / 疾風怒濤 法爾莫爾 (the 運輸商品 2001408/2001409 interaction or the step start) and whether one or both kills complete the step.
8. 66882: seq 2 near (158,54,-57) t140. Find what spawns 不明身份的掠奪者 (指定地點 2003561?), how many, and when seq 3 starts.
9. 66047 / 66412 (reference tier): one spot check each. For 66047, 贊特海爾 in seq 2 should give scene 10 then 11. For 66412, 1006345 in seq 2 should give the event action then scene 4.
10. 65900: K2 count policy (not missing data). Talk to 被僱用的無賴 1010847, kill the 4, and check whether the sequence advances on the last kill or on a talk.
