# Lane gap-data-6 (MISSING DATA, slice 6 of 6): STATUS

This is a patch lane. The live build is `stage75/`; `stage/` is the superseded 85-entry build and is marked `stage/SUPERSEDED.txt`. The deliverable is `gap-data-6.patch` (sha256 9cd2759d7ca35621109d07daa824e236c532d8e6db6e09cbdf0aa552e2f411f1). It contains only NEW files, all under `data/original-client/quests/e27-gap-data-6/`:
- 11 corrected per-quest definitions;
- `register.json`;
- the checker `check_gap_data_6.py`.

No shared list is touched: playable.json, definitions-e25d.json, scenes/*.json and the indices are unchanged. Nothing was run in the client or the server.
**All 11 quests stay CLOSED.** Each still lacks a front capability, has remaining gates, or both.

## Selection (reproducible; the checker recomputes it)
- Source: `work/codex/arr-base/quest-status.json`.
- Filter: status != 等實機 and reason matches `/no scene mapping|no BNpcName|spawn group|not placed|placement/i`. This gives 75 entries.
- Slice: sorted by id, index % 6 == 5. That is 12 quests: 65624 65684 65798 65884 65904 65993 66060 66211 66519 66613 66718 69398.

This predicate matches the one used by sibling lanes gap-data-1, 2, 3 and 5 (all give the same 75 ids). An earlier build of this lane also counted "spawn membership", which gives 85 entries. That build is superseded; see the last section.
**Partition warning for the integrator:** gap-data-4 uses the 85-entry predicate (`spawn membership` added). Its slice therefore does not match index%6==3 of the 75-entry list, and some 75-list quests at index%6==3 may be uncovered.

Covered by an msq/class/job lane: 66613 (job-BLM patch adds e27-job-BLM/66613.json). No file was written for it.
The following non-skip lanes also add files for quests in this slice (`register.json` `alsoIn`); the integrator must choose between them. Compared from their patches:
- **gap-cap-4 (65798, 65993, 69398):** its interactions are the unchanged base, and it keeps the "no scene mapping" gates. This lane's files are a superset.
- **gap-data-4 (69398):** it agrees on every head: 1006201 -> 6, 1006203 -> 8 (seq 4 owns the QB 13 prompt), 2002271 -> 9, 2001954 -> 10. It rates them order-exact and drops the QB-entry and order-dp gates. This lane keeps them as order-dp, because the evidence is journal and accept-list order only.
- **gap-unlock-1 (66060):** it has the same interactions but keeps the issuer and receiver gates unchanged. This lane adds the receiver row and the retired-variant gate. Note that the client script's seq 0 actor is 勞班 1006657 while the Quest sheet issuer is the unnamed 1034221.

## Per-quest results
Evidence labels: MEASURED (sheet row / script / file line), INFERRED, OPEN. Sapphire 3.3 and AkuTrack are labelled INFERRED (reference tiers).

Result statuses:
- RESOLVED: the datum is fixed by a local sheet.
- CANDIDATE: a content inference, written as an order-dp gate, so it still needs a client check.
- PARTLY: the name is bound, but the spawn or trigger is still open; the base-form gate is kept.
- OPEN: unresolved.

| quest | name | missing-data gate | result | datum found | main evidence | remaining gates / missing capabilities |
|---|---|---|---|---|---|---|
| 65624 | 大鬥將的末路 | steps [2] no scene | CANDIDATE | seq2 伊爾伯德 1010533 -> sc5; seq3 伊爾伯德 1010046 -> sc6 (QB 101). Replaces the speaker-join 5->6, which could not separate the two 伊爾伯德 ENpcs | MEASURED: quest text row 57 ILBERD_000_040 (Bluefog soldiers saw her go north), journal SEQ_03, sc5 WalkOut, sc6 YesNoQuestBattle=101, listener spawn seq 2/3 | order-dp [2,3]; cutscene, quest-battle, scene-zone-move |
| 65684 | 不動搖的決意 | steps [5] no scene | CANDIDATE | seq5 維・凱碧 1010251 -> sc40 (QB 94); seq4 賈可 playPlan [39,40] -> [39] | MEASURED: rows 91 VKEBBE_000_075 and 92 VKEBBE_000_080, journal SEQ_05, sc40 YesNoQuestBattle=94 | order-dp [2,4,5] |
| 65684 | | BNpcBase 2864/2865/2866 no BNpcName | **OPEN** | candidates: 3185 地靈看門人 (Garland zone 31 = step zone), 2686 法外地靈, 3020 地靈伏兵 | MEASURED: Level 5110359-61 (t135), TODO_00 / SEQ_01 text. INFERRED: Garland pairs. AkuTrack has no sighting of these bases | 3 kill-name gates; event-enemies, hand-over, quest-battle |
| 65798 | 箭雨中的勝機 | steps [4] no scene | CANDIDATE | seq4 阿爾迪斯 1004091 (流沙屋, Level 3982744) -> sc40 (QB 20); seq3 1004224 [27,40] -> [27] | MEASURED: journal SEQ_04/05 (archers attack while talking at 流沙屋), row 77 ALDIS_000_69 in sc25, sc40 the only YesNoQuestBattle=20. INFERRED: IsAcceptEvent SEQ_4 order | QB 20 entry gate; order-dp [2,3,4]; event-enemies, quest-battle |
| 65884 | 凋零之危 | BNpcBase 166/1238 no BNpcName | PARTLY | 166 @4074126 and 1238 @4184413 -> 1177 蜥蜴人破壞者 | MEASURED: Level and BNpcName rows. INFERRED: AkuTrack records 14705873 and 8326866, both 0.0 m from the Level rows; Garland (1238 pairs only with 1177) | gates "event enemy BNpcBase 166/1238: name inferred, spawn membership and trigger unverified"; order-dp [1,3,5]; eobj-interact, event-enemies, hand-over |
| 65904 | 帝國軍迎擊作戰 | steps [2] no scene | CANDIDATE | seq2 尤尤哈塞 1010867 -> sc17; dropped unnamed 1010868->16 and 1010869->17; seq1 穆恩布瑞達 1010875 -> 16 | MEASURED: row 76 YUYUHASE_000_052 (marked areas) and journal SEQ_03, sc16 = sc8 key MOENBRYDA_000_010 | order-dp [2] |
| 65904 | | BNpcBase 3566 no BNpcName | PARTLY | 3566 @5589315 (seq 3 and 4) -> 3118 第七大隊魔導先鋒 | MEASURED: Level and BNpcName rows. INFERRED: AkuTrack record 54194345 (0.8 m); Garland 3118/3179 | gate "event enemy BNpcBase 3566: name inferred, ..."; event-enemies |
| 65993 | 策劃戰術的關鍵 | steps [3,5] no scene | CANDIDATE | seq3 克・莉霞 1005199 -> sc3; seq4 1005200 -> sc4 (QB 50); seq5 1005201 -> sc12; finish 1005201 -> sc21; dropped unnamed 1005202->12 and 1005203->21 | MEASURED: rows 55-61 KLYHIA_000_020-026, rows 65-74 KLYHIA_000_040-046, journal SEQ_03-06, sc4 YesNoQuestBattle=50 | QB 50 entry gate; order-dp [3,4,5]; quest-battle, scene-zone-move |
| 66060 | 超越幻想，究極武器 | issuer + receiver no placement | RESOLVED | retired variant: issuer 1034221 has no name and no Level row, and TODO_00 says abandon and re-accept from 勞班 (Quest row 70058 has the same name, issuer 勞班 1006657). Receiver 敏菲利亞 1006692 -> Level 4259227 (t212) | MEASURED: TODO_00 row 24, ENpcResident 1034221 empty, whole Level sheet (1034221 absent; 1006692 has a single row) | policy gate + "retired variant ... never offer"; instance-duty, scene-zone-move |
| 66211 | 挑戰沙斯塔夏之人 | issuer + receiver no placement | RESOLVED | retired variant (Quest row 65781 has the same name, issuer 巴德龍 1000972). Receiver 巴德龍 1000972 -> Level 1673081 (t128) | MEASURED: as above | policy + retired gates; instance-duty |
| 66519 | 重振旗鼓 | steps [1] no scene | CANDIDATE | seq1 伊尼亞思 1006522 -> sc2; seq2 雅・修朵拉 [2,3] -> [3] (QB 62); 伊達 [4,14] -> [4]. sc14 is the EVENTRANGE0 prompt | MEASURED: row 53 IGNACE_000_012 and journal SEQ_02 (聖人旅道). INFERRED: Sapphire GaiUsc408.cpp lines 84-105 and 130-134 | order-dp [1,2]; **EVENTRANGE0 4330077 -> scene 14 (second QB 62 prompt) OPEN**; quest-battle, scene-zone-move |
| 66718 | 埋沒聖堂的尋石之旅 | issuer + receiver no placement | RESOLVED | retired variant (TODO_00: re-accept from 斯拉佛伯恩; no other Quest row has this name, so the successor is OPEN). Receiver 斯拉佛伯恩 1006530 -> Level 4264514 (t156) | MEASURED: as above | policy + retired gates; instance-duty |
| 69398 | 浮出水面的犯人 | steps [4] no scene | CANDIDATE | seq4 勞倫修斯 1006203 (Level 4250774) -> sc8 (QB 13); seq3 1006201 [6,8] -> [6] | MEASURED: row 61 LAURENTIUS_000_034 (sc6 WalkOut), journal SEQ_04/05, sc8 the only YesNoQuestBattle=13 | QB 13 entry gate; K2; order-dp [3,4]; event-enemies, quest-battle, scene-zone-move |

Tally: 11 quests authored, 1 covered.
- Missing data fixed by sheets: 3 quests (66060, 66211, 66718: placements, plus the retired-variant finding).
- Names bound with spawn still open: 2 quests (65884, 65904).
- Scene gaps turned into content-backed order-dp CANDIDATEs needing a client check: 7 quests (65624, 65684, 65798, 65904, 65993, 66519, 69398).
- Still OPEN: 65684 kill names (top item); 66519 scene 14 range trigger; 66718 successor row.
- All 11 remain closed.

## Files and how to use them
- `stage75/.../<id>.json` (schema e27-gap-data-6-quest/1):
  - `definition` is the definitions-e25d entry with this lane's edits applied. New interactions carry an `e27` block {basis, sceneTextKeys}. Their confidence is `order-dp`, or `reference` for the two Sapphire-backed 66519 heads.
  - `edits` lists every interaction removed or added.
  - `gatesRemoved` and `gatesAdded` hold the exact gate strings.
  - `resolutions` gives, per gate: status, datum, evidence, and the live measurement.
  - `baseDefinitionSha256` is the sha of the base entry.
- `register.json`:
  - the selection, the covered quests, and the predicate warning;
  - per quest: {file, alsoIn, results, remainingGates, capabilities, closed: true}.
  - Merging means replacing the definitions-e25d entry with `definition`. The `scenes/<id>.json` scene maps were NOT regenerated; regenerate or override them in the same change.
- `check_gap_data_6.py`. Run it from the repo root: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-6/check_gap_data_6.py --root . [--akutrack]` (this is the tested form). It re-checks:
  - the slice, and the covered quest against the other lanes' patches;
  - the base sha (FAIL on drift);
  - the gate bookkeeping, and that every quest is closed;
  - each edited interaction:
    - it exists in the edits log;
    - the actor is a client ACTOR/EOBJECT define;
    - the ENpcResident name is verbatim;
    - the scenes exist and the text keys are equal;
    - YesNoQuestBattle matches QUESTBATTLE0;
  - each quest-battle prompt scene is owned by at most one interaction;
  - a scene chained after YesNo/Menu has a condition;
  - Sapphire `case <Actor>` reaches the cited scene;
  - changed kills: BNpcBase row, verbatim BNpcName, Level Object;
  - receivers: Level Object, territory, type 8, position, and that the row is the only one in the whole Level sheet;
  - retired variants: issuer 1034221 unnamed, with no Level row; TODO_00 row 24 carries "本任務已經過調整" and the cited re-accept fragment; the same-name Quest rows equal the cited successor, and the successor's base issuer matches;
  - every cited quest-text row key;
  - with `--akutrack`: every cited AkuTrack record (base, name, zone, <= 5 m from the Level row).
- `build_gap_data_6.py` is the generator. It writes only `stage75/` and `gap-data-6.patch` inside this lane.

## Exactly what was run
- Read-only analysis with the venv python (`-I -B -X utf8`), using scratch scripts in the session scratchpad outside the repo. Sources read:
  - quest-status.json, definitions-e25d.json, work/quest-data/cache/records.json, data/story/scenes/*.json;
  - nj4h96 `scripts_readable/.../gaiuse418_00088.txt`;
  - exd ENpcResident, BNpcName, BNpcBase, Level and quest text (via tools/job_audit/local_excel.py);
  - AkuTrack battle/all-object catalogues (streamed gz), Garland mob.json, Sapphire cpp.
- `build_gap_data_6.py`, then `check_gap_data_6.py --root . --akutrack` from the repo root: PASS.
- Gate convention check over definitions-e25d.json: there are 779 non-completing order-dp heads on steps that the order-dp gate does not list, and the gate never lists seq 255. So the new non-completing heads (65904 seq 1 -> 16, 65993 seq 255 -> 21) follow the base convention and are not added to the gate.
- Mutation test on a scratch copy of this build: a second interaction claiming QB scene 40 (65798), BNpcName 3118 changed to 3179 (65904) and a receiver moved by 1 m (66211). All gave FAIL, 4 lines total. A second mutation, a wrong successor row (66211) and a wrong TODO fragment (66718), gave FAIL, 3 lines. Wrong scene, text-row and Level-row mutations were tested on the superseded first build with the same checker code paths.
- `git apply --check work/e27/lanes/gap-data-6/gap-data-6.patch` from the repo root: OK (writes nothing). Numstat: 13 new files.
- The patch was applied with `git -c core.autocrlf=false apply` in an empty scratch git directory outside the repo. `diff -r` against stage75 shows the content byte-identical, and the applied checker with `--root .` gives PASS.
- `git diff --quiet HEAD -- definitions-e25d.json quest-status.json data/story/scenes`: clean, so the base shas are HEAD content.
- Not run: tools/job_audit/check_enemy_names.py (rerun it after generation from these definitions), .NET build/tests, run-suites.sh, any client or server.

## Open items: shortest live measurements
1. **65684 guard names (top open item).** At seq 1 at 廢棄小屋 (t135, about 522,96,-454), when the three guards spawn, read the displayed name and the BNpcName id in the spawn packet. Expected: one of 地靈看門人 3185 / 法外地靈 2686 / 地靈伏兵 3020.
2. 65624:
   - seq 2 at 藍霧營地: 伊爾伯德 1010533 should give scene 5;
   - seq 3 at 青磷精煉所: 1010046 should give scene 6 (QB 101).
3. 65798, seq 4 at 流沙屋: 阿爾迪斯 1004091 should give scene 40 (QB 20).
4. 65993:
   - seq 3: 克・莉霞 1005199 should give scene 3;
   - seq 4 at 岩鍋: 1005200 should give scene 4 (QB 50);
   - seq 5: 1005201 should give scene 12 (2-choice menu).
5. 69398, seq 4 (t153, ~33,11,-13): 勞倫修斯 1006203 should give scene 8 (QB 13).
6. 65684, seq 5: 維・凱碧 1010251 should give scene 40 (QB 94).
7. 65904:
   - seq 2: 尤尤哈塞 1010867 should give scene 17;
   - seq 3/4 at (~-258,60,-66): the ENEMY1 spawn name should be 第七大隊魔導先鋒.
8. 65884, seq 4 at 145 (~-354,-36,290): interact with 裝甲運兵車 2001511; the spawned enemies should be named 蜥蜴人破壞者. Record how many must die.
9. 66519, seq 1 at 秘石塔: 伊尼亞思 1006522 should give scene 2. At seq 2, note whether the QB 62 prompt comes from talking to 雅・修朵拉 1006525 (scene 3) or from entering range 4330077 (scene 14).

## Superseded first build (kept: this lane deletes nothing)
`stage/` and `superseded-85/` hold a first build made with the 85-entry predicate. Its slice also included 65792, 65856, 65900, 65992, 66047, 66412, 66882 and 70058. These belong to other lanes' slices under the 75-entry predicate (gap-data-5: 65856, 65900, 65992; gap-data-4: 66047, 66412; gap-data-2: 70058), or to no slice (65792, 66882). They are **not** in the patch.

Findings worth handing to those lanes, unchecked by this lane's final checker:
- **65900:** receiver 1010849 is at Level 5580513 (the only row; AkuTrack agrees). For kills, 363 -> 3332 黑市商人的護衛 (AkuTrack 4.6 m) and 2844 -> 3333 黑市商人的護衛隊長 (0.0 m). Keep the gates in "name inferred" form.
- **65856:** the seq 3 talk is scene 16 (WYSTAN_000_50 + guard report). Scene 15 is the seq 2 reminder. The QB 18 prompt is scene 17.
- **66047:** Sapphire ManFst300 and the scene speakers put the officers at seq 1 -> 3/4/5 and seq 2 -> 30/31/32. EObj 2001690 -> 7, 2001691 -> 9, and 贊特海爾 1001029 -> 10 then 11 (after YesNo = yes). The current order-dp heads are off by one.
- **66412:** Sapphire GaiUsb507 maps the bodies: seq 2 -> 4/6/8/10 and seq 4 -> 30/32/34/36. The coachman's seq 4 scene is 47, which the base binds to 1006349.
- **70058:** scene 24 (the only QB 5061 prompt) suits 拉哈布雷亞 1039201 in seq 6. Scene 25 is OPEN. In the base, 畢格斯 seq 5 [23,24] claims scene 24 too.
- **65792 / 66882:** AkuTrack corroborates 1390 -> 1178, 1246 -> 1179, and 2853/2877 -> 2670 at their Level rows. Spawn and trigger stay open.
