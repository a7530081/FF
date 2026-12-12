# E27 patch lane gap-data-5: MISSING DATA, slice 5 of 6

The patch is `gap-data-5.patch`. It holds 18 NEW files, all under `data/original-client/quests/e27-gap-data-5/`. `git apply --check` from the repo root passes and writes nothing. Nothing in the main tree was modified.

- `<id>.json` x10: the definitions-e25d record (playable.json shape) with the corrections, plus an `e27` block. That block lists the resolved items with evidence labels, the corrections (before/after), remainingGates, open items and liveCheck. Every record is closed: `status` held or superseded, `registrable` false.
- `scenes/<id>.json` x6 (65682 65856 66057 66196 66448 66995): a copy of `quests/scenes/<id>.json` with the corrected interactions. Readiness is recomputed with the rule in `work/e25c/tools/scene_event_order.py:533-553`. The builder asserts that the rule reproduces the source readiness of each map first, and it does for all 6. The old readiness is kept as `readinessBefore`.
- `register.json`: the selection, covered quests, `register: []` and `held` (10). `enabled`, `registered` and `live` are false.
- `check_gap_data_5.py`: the checker. It validates names against TC BNpcName, ENpcResident and EObjName, kill and placement rows against TC Level, quest text sheet existence, scenes and QB prompts against `data/story/scenes`, speaker claims, scene-map readiness, the register and selection consistency, and that every record stays closed. `--aku` rescans the AkuTrack rows it cites. `--self-test` runs 3 negative mutations.

The builder is `build_gap_data_5.py`; it is read-only on all sources and stages outside the repo. The survey scripts I used are in `survey/`. The integrator copy of the register is `register.json`.

## Selection

The predicate is the same as lanes gap-data-1 and gap-data-2, so the slices line up:

- Entries of `work/codex/arr-base/quest-status.json` with status != 等實機 and reason matching `/no scene mapping|no BNpcName|not placed|spawn group|placement|without/i`. That gives 75 entries, sorted by id.
- I take the entries at index % 6 == 4.
- The slice is: 65613 65682 65768 65856 65900 65992 66057 66196 66448 66611 66672 66995.

Two of these are already covered (not authored again):
- 65992: `work/e27/lanes/class-ACN/class-ACN.patch` has it in register.json under blocked, with the full issuer, receiver and steps entry.
- 66611: `work/e27/lanes/job-BLM/0001-job-BLM-quest-definitions-and-checker.patch` has `e27-job-BLM/66611.json`.

Note: my first pass used my own regex, which gave an 85-entry group. I dropped it for the peer predicate. Its stray findings for quests that belong to other slices are kept at the end as clues.

## Per-quest result

The **Resolved** column is the datum found. **Still open** lists the remaining gates and missing capabilities. All ten stay closed. "Resolved" means the missing datum was found; the quest is **not** playable.

| quest | name | missing datum -> resolved | label | still open |
|---|---|---|---|---|
| 65613 | 雪原追擊 | Kill BNpcBase 726 at Level 5040708 (seq 5) -> BNpcName 3182 憎恨異端者 | listener row and Level row MEASURED, name INFERRED | gate: steps [3] order-dp; caps eobj-interact, event-enemies |
| 65682 | 消逝之星 | Seq 7 (賈可 ACTOR6 1010237 at 莫拉比造船廠) had no scene -> scene 48 (JACKE + YesNoQuestBattle QB 93). Scene 48 was removed from seq 6 黑市商人 ACTOR5. QB 93 entry gate cleared. | chain/text MEASURED, mapping INFERRED | gates: steps [1,3,5] order-dp, K2; caps event-enemies, quest-battle, use-action |
| 65768 | 攻與守 | (a) Receiver EObj 2004932 指定地點 is placed: Level 5327295 (territory 134) and `npcs/134.json` eobjs, layer QST_JobNin450_003. The gate was false, because the generator looks up receivers in the ENpc index only (`work/e25d/tools/build_playable_e25d.py:285`). (b) Kill rows per sequence from QuestListenerParams[2/8/15/22/29]: seq1 5330180 (T134), seq3 5330182 (T135), seq5 5330171 (T137), seq7 5330175 (T139), seq9 5330179 (T180). definitions-e25d had reused 5330180/5330182 for seq 5/7/9. (c) Name 3166 帝國陰影 for all five rows. | (a) MEASURED; (b) MEASURED; (c) INFERRED: observed at 5330182/5330171/5330179, base-only at 5330180/5330175 | gates: steps [4,6,8,10] order-dp, K2; caps eobj-interact, event-enemies |
| 65856 | 成功的兩面 | Seq 3 (維斯坦 1002947) had no scene -> scene 16 (辛苦了…孩子們已經回家去了…就來希拉狄哈遺跡吧). Seq 4 維斯坦 1002955 -> 17 (YesNoQuestBattle QB 18). Seq 2 repeat -> 15. 1002952 -> 18 (it was 16 + QB 18). | text/chain MEASURED, mapping INFERRED | gate: steps [6] order-dp; cap quest-battle |
| 65900 | 黑市交易 | (a) Receiver 伊爾伯德 1010849 is placed: Level 5580513 (T145, Type 8) and `npcs/145.json`, instance 5580513, layer QST_GaiUse502. (b) Kill names: 363@5589283 -> 3332 黑市商人的護衛, 2844@5589286 -> 3333 黑市商人的護衛隊長. 372 and 364 confirmed as 3332. | (a) MEASURED; (b) rows MEASURED, names INFERRED (observations 0.0-4.6 m) | gate: K2; caps eobj-interact, event-enemies |
| 66057 | 逃離中央堡 | Seq 4 (deliver to 畢格斯 1006562) had no scene -> 29 (BIGGS + NpcTrade), with 30 after on ret==1. Seq 2-5 realigned by speaker blocks (A/B/C/D soldiers, CID, GLAUMUNT). Seq 5 EObj 2002376 -> 34, 35 (QB 65), so QB 65 moved off GLAUMUNT 32. | chain/text MEASURED, mapping INFERRED | no scene gate left; caps emote, eobj-interact, quest-battle |
| 66196 | 消失在銅鈴中的夢 | Seq 4 (佩恩特德・梅薩 1004621) had no scene -> 11 (empty handler; 12 = the EObj 2001854 cutscene). The EObj sits on the NPC in layer QST_ManFst205. | chain/placement MEASURED, which listener completes OPEN | gate: steps [4] order-dp (kept deliberately); caps instance-duty, quest-battle |
| 66448 | 異端審問 | Seq 3 (烏爾利內 1006416) had no scene -> scene 4 (HOURLINET + YesNoQuestBattle QB 60). It had been glued to seq 2 奧爾什方 by proximity. | chain/text MEASURED, mapping INFERRED | no scene gate left; cap quest-battle |
| 66672 | 南方堡死戰 | The issuer and receiver have no placement, and that cannot be fixed. Issuer ENpcResident 1034221 has an empty name, and no TC Level row has Object 1034221 (full sheet scan). The ToDo text says 本任務已經過調整 建議放棄本任務 前往青磷精煉所找艾德爾斯坦重新領取. The current version is 69409 (XxaFst502_03873, 艾德爾斯坦 1006646). | MEASURED | superseded; gates unchanged; cap instance-duty |
| 66995 | 風霜驟臨 | Seq 5 (狄蘭達爾家的騎兵 1009087) had no scene -> 29 (剛才有個女人消失在了大冰壁中？). Seq 4 and seq 5 realigned: the same ten listeners, in the same order, map to scenes 18/19..28 and 29..38. | chain/text MEASURED, mapping INFERRED | no scene gate left; cap event-enemies |

**Evidence labels.**
- MEASURED is used only for TC sheet rows (Level, BNpcName, ENpcResident, EObjName, quest text), QuestListenerParams (`data/original-client/quests/msq-arr.json` and `class-ROG-NIN.json` `listenerParamsRaw`), decoded script structure (`data/story/scenes/<id>.json` IsAcceptEvent order, scene steps and texts), and front territory tables (`data/original-client/npcs/<t>.json`).
- AkuTrack observations (`work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz`, `_TW_7_3_verified` false) are always INFERRED. Their uuid prefix, page offset, item index and distance are stored per resolved item.
- Speaker-key to actor joins are INFERRED. The Talk target is param 1 in every scene used.

## What I ran

All runs used `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.

1. Survey, read-only, scripts in `survey/`:
   - quest-status grouping; decode of the Sheet tags in the quest text sheets (`tags.py`);
   - TC Level rows by id, plus a full Level scan for Object 1034221 / 1006657 / 1010849 / 1010848 / 2005107 / 2005112 (`lvl.py`, `lvlobj.py`);
   - IsAcceptEvent chains and scene listings (`chain.py`, `ana.py`, `sc.py`);
   - AkuTrack position matches against the Level rows (`aku*.py`; one full pass of the 104 MB file per script).
2. `build_gap_data_5.py --stage <scratchpad>/gd5/stage` writes the stage tree and `gap-data-5.patch`. It prints the slice, the covered quests and the gates per quest.
3. `check_gap_data_5.py --root D:/Download/remake --folder <stage folder> --self-test` gave `checked 10 records, 6 scene maps: OK`. The self-test caught all 3 mutations (kill name, level row, readiness).
4. The same with `--aku` gave OK: every cited AkuTrack row matched base, name, zone and distance.
5. `git apply --check work/e27/lanes/gap-data-5/gap-data-5.patch` from the repo root gave OK.
6. `git apply` into an empty scratch repo gave 18 files, identical to the stage except line endings (system autocrlf). The checker run on that applied tree gave OK.

Not run: the game, any server or listener, `work/e14/run-suites.sh`, or any write to the main tree outside this folder.

## Open items: shortest live measurement

Each item is one session with the quest at the given step; record the event-start scene number and the sequence that follows.

1. **66196 step 4.** After 銅鈴銅山, in 流沙屋, target 佩恩特德・梅薩. Is the scene 11 (empty) or 12 (cutscene), and does seq 4 advance? This is why the gate stays order-dp.
2. **65682 step 7.** Talk to 賈可 at 莫拉比造船廠. Expect scene 48 with the QB 93 prompt. Note whether the prompt or the QB victory moves seq 7 to 8.
3. **65856 step 3.** After the 4th cookie, talk to 維斯坦 1002947. Expect scene 16 ending with 就來希拉狄哈遺跡吧, and the journal moving to 再次和維斯坦對話.
4. **66057 step 4.** Hand ITEM0 to 畢格斯. Expect scene 29 (trade window), then scene 30.
5. **66448 step 3.** Talk to 烏爾利內. Expect scene 4 with the QB 60 prompt. Scene 18 is a second QB 60 prompt, still attached to ACTOR11 1006425 at order-dp; it may be the EVENTRANGE0 (Level 4333660) trigger. That is OPEN.
6. **66995 steps 4/5.** Talk to 狄蘭達爾家的騎兵 twice. Expect 18 (+19 cutscene), then 29.
7. **Nameplates.** 65613 seq 5 at Level 5040708 (expect 憎恨異端者). 65768 seq 1 at Level 5330180 (T134) and seq 7 at 5330175 (T139), which have no observation (expect 帝國陰影). 65900 seq 2 at Level 5589283-86.
8. **66672.** Nothing to measure. The playable 南方堡死戰 is 69409, which is data-ready and waiting for instance-duty.

## Clues for other slices (not authored here)

These came from my first, superseded selection.

- **66039** (slice of gap-data-3):
  - BNpcBase 187 -> BNpcName 901 棱柱礦爬蟲. The SEQ_01 journal text names 稜柱礦爬蟲 (character 稜 in plain text, not a Sheet tag).
  - The listener rows are 3952090 / 3952281 / 3952286. definitions-e25d repeats 3952090 three times.
  - AkuTrack has nid 901 at 0.0 m (3952281) and 0.5 m (3952286), and 4.1 m at 3952090, where an ambient 277 sits at 2.8 m.
- **66391** (gap-data-3): seq 3 targets five NPCs. Speaker keys and the IsAcceptEvent order give the mapping:
  - 1006266 -> 51 and 1006317 -> 53/54 (LANDENEL);
  - 1006316 -> 55/56 (UODHNUN) and 1006318 -> 57/58 (BRAYFLOX);
  - 1006319 -> 59/61 (SHAMANILOHMANI).

  definitions-e25d gave 53/54 to 1006318/1006319.
- **69407** (gap-data-1) and **66751** (gap-data-2) are already authored by those lanes. My findings agree with theirs:
  - 69407: the SEQ_01 Sheet tags give BNpcName 1809/1810 for item 2003022. Listener 55 has conditionType 0, so whether other base-55 names count is OPEN.
  - 66751: EObj 2003023 is in `npcs/148.json` with Level 4515177.

## Next work

The integrator should merge only after the capabilities listed per quest are served. The generators (definitions-e25d / lane-scenes) must carry `e27.corrections`, or a regeneration restores the old mappings. The live checks above are the remaining evidence.
