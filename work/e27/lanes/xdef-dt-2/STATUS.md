# xdef-dt-2 STATUS (2026-12-13)

Slice: Dawntrail (黃金遺產, Expansion 5) main story, chain positions 43-84 = 70438 為守護笑容而戰 .. 70479 以手撫痛, 42 quests, sizes [42,42,41]/125 (data/story/msq/chain.json; same slicing as x-dt-2; previous slice ends 70437, next slice starts 70480; the 125-quest chain per work/e27/lanes/x-dt-3/CORRECTION-7x.md). Linear chain (no joins or branches in this slice). Engineering data only: nothing was played, no client, server, listener or .NET was run.
Known problems 67150, 67181, 68498: none of them is in this slice (Heavensward/Stormblood quests; no duplicate in the 42 ids).

## What was produced (MEASURED = re-derived by check.py; INFERRED / OPEN as marked)
- `0001-e28-xdef-dt-2.patch`: 87 NEW files, all under `data/original-client/quests/e28-xdef-dt-2/`: 42 `<id>.json` definitions, 42 `scenes/<id>.json` scene maps, `register.json`, `check.py`, `test_check.py`. `git apply --check` OK at the repo root; applied into an empty scratch dir together with `blk-npcs-dt.patch`, check.py 0 problems, test_check.py 0 failures (45 planted mistakes all caught).
- Each definition: issuer/receiver, steps (seq 0..255, kinds, ToDo text with macros, targets) with NPC placements (Level row, territory, position, NPC-table presence), EObj targets, kill targets with Level rows and BNpcName status, areas, emotes, scene interactions (candidate scene runs per actor with confidence; pinned or open), items (event items, trade scenes, rewards), quest battles / duties by id, capability tokens + closedCapabilities, territories (not served / without NPC table), playGates, definition.open (exact missing datum per item), previous/level/requirements.
- `build_xdef_dt_2.py` (generator), `make_patch.py`, `src/check.py`, `src/test_check.py` (copied into the patch). Re-run: `build_xdef_dt_2.py <repo> <stage outside repo> <overlay root holding the blk-npcs-dt patch applied>`; make_patch.py <stage> <out>.

## Method
- The builder is a copy of the in-flight `xdef-dt-1` builder (itself derived from xdef-shb-1, which adapts the side-north pipeline: Quest / ENpcResident / BNpcName / Level / QuestListenerParams / EObjName / Emote / EventItem sheets, data/story quest records and decoded Lua scene runs), with these changes (the dt-1 originals still carry the old behaviour; the dt-1 check.py also hard-codes slice 1 and Expansion 3, which are fixed here):
  1. slice 2 ids, X_DT2_DRAFTS (the 11 x-dt-2 drafts 70440 70441 70446 70447 70453 70454 70464 70468 70471 70473 70477 are superseded by the full files), joins/branches empty;
  2. check.py: slice taken from chain offsets (not ids[:size]), Quest.Expansion == 5 (the shb copy tested 3);
  3. EObj presence rule re-derived by check.py (lane-specific, xdef-dt-1 / xdef-dt-3 will count these as open): `ok` = a row of that EObj base sits at the instance named by a type-45 ToDo Level row whose Object is the base (first-row-only matching of the template produced 26 false `eobj-not-placed`); `ok-by-base` (17 steps) = no such Level row (the ToDo Level rows are type-51 area rows or siblings) but exactly one row of the base over the Level-row territory plus the other territories of the quest; the row's territory, instance and position are copied into the step; several rows = `ambiguous-by-base` open item. INFERRED association by base id;
  4. quest battles: Quest param QUESTBATTLE0 5070 / 5069 / 5075 is not a row of the QuestBattle sheet (rows 0-200, MEASURED); it is InstanceContent id = ContentFinderCondition Column54, whose Column53 territory is 1211 / 1212 / 1213 and TerritoryType Column11 points back at the CFC row (983 為守護笑容而戰, 982 友之試煉, 998 守護者還是毀滅者; all asserted in builder and checker). Their definition carries that territory and the CFC; the gate that stays is `quest-battle-data` (no data/original-client/quest-battles/<id>.json: enemies, waves, actions not authored);
  5. `scene-zone-move`: pseudo listener 5020000 steps ("zone-arrival") add the token only when the quest has more such steps than quest battles; one per battle is taken as the battle result (70438 70444 70478 get no scene-zone-move). INFERRED (tools/story/build_class_job_quests.py lines 198-210 call 5020000 a territory entry unless the quest has instanced content);
  6. the area ToDo naming an NPC (e.g. 70448 step 2, 70460) is a talk step; x-dt-2 counted 10 such quests as `eobj-interact` area targets, here they carry only what the steps need (70460 has no tokens). INFERRED;
  7. kill-name-open items list the world-evidence reference candidates seen in the Level-row territory (never bound; community observations, not TC proof) in the datum and in `referenceCandidates`.
- NPC tables: the blk-npcs-dt patch applied in scratch (overlay); every `npcTable` presence claim assumes it is merged.

## Results (MEASURED from the generated files)
- 42 definitions, 42 scene maps. 8 are definition-complete (70444 70446 70451 70452 70454 70464 70469 70477); 34 carry exact open items: scene-pin-open 116, kill-name-open 6, todo-trigger-open 1 (123 total). No npc-not-placed and no eobj-not-placed item remains.
- NPC placements: 346/346 issuer/receiver/step-target ENpc rows resolve to an NPC-table row of the blk-npcs-dt tables at their Level row. EObj targets: 34 `ok`, 17 `ok-by-base`.
- scene-pin-open (116): the interaction's scene run is only an order alignment of the decoded script (confidence order-dp), not structural; the exact missing datum is the scene number the client requests for that actor at that step (the decoded script has no actor-to-scene dispatch; IsAcceptEvent exact pairing pins 4 interactions in 70462). Candidate scene runs are listed per item; none is claimed.
- kill-name-open (6): BNpcBase 17697 17698 (70449), 17699 17700 (70461), 17701 (70465), 17702 (70467) have no BNpcName macro, listener ConditionValue or enemy binding; reference candidates in the same territory: 13515 崇靈之民強盜 for 17697, 13516 迎曦之民強盜 for 17698, 13518 其瓦固雷電獵犬 for 17702 (unbound). 70475 kill (BNpcBase 17703) is bound by the todo's BNpcName macro 13519 幼年鬃背獸. check_enemy_names.py was not run (no encounter source was generated).
- todo-trigger-open (1): 70472 seq 4 todo 3 (generic target 5000000, no area row, no kill verb): what completes it is only in the client script.
- Gates: territory-not-served 65 (all 14 territories 1170 1171 1185 1186 1189 1190 1191 1194 1198 1207 1211 1212 1213 1219 are absent from data/territories/served-index.json), quest-battle-data 3 (5070 / 5069 / 5075). No-NPC-table territories: 1211 1212 1213 (the other 11 have blk-npcs-dt tables); these quest-battle copies carry no Level-8 NPC rows (blk-npcs-dt withheld 1211-1213, no Level attribution).
- Closed capabilities needed (steps): eobj-interact 22 quests, event-enemies 5, quest-battle 3 (70438 70444 70478), instance-duty 2 (70445 duty IC 96 / CFC 829, 70462 duty IC 97 / CFC 831), emote 1 (70452). Quests needing no closed token (served capabilities only): 17.
- Duties/solo instances by id: IC 96 神聖禁地深空天坑 (terr 1194), IC 97 前哨基地先鋒營 (terr 1198, event terr 1219); QB (InstanceContent) 5070 / 5069 / 5075.
- OPEN, not claimed: all client behaviour, the Lv94 start (70438) and Lv99 end level, QB 5069/5070/5075 enemy definitions, where 1211-1213 quest-battle NPCs come from, scene dispatch of the 116 items, hand-over answer carrier, the meaning of pseudo listener 5020000 per step (see 5).
- Web sources: none used (every value above is from local sheets, data/story and the NPC tables).

## Per quest
| pos | id | TC name | Lv | open items | closed capabilities | territories |
|---|---|---|---|---|---|---|
| 43 | 70438 | 為守護笑容而戰 | 94 | scene-pin-open:1 | quest-battle | 1189,1211 |
| 44 | 70439 | 穿越冥境隧路 | 94 | scene-pin-open:2 | eobj-interact | 1189 |
| 45 | 70440 | 樹海之民——輝鱗族 | 94 | scene-pin-open:4 | - | 1189 |
| 46 | 70441 | 雙血教 | 94 | scene-pin-open:2 | - | 1189 |
| 47 | 70442 | 託付的情誼 | 94 | scene-pin-open:4 | eobj-interact | 1189 |
| 48 | 70443 | 收集星星的碎片 | 95 | scene-pin-open:6 | eobj-interact | 1189 |
| 49 | 70444 | 友之試煉 | 95 | - | eobj-interact,quest-battle | 1189,1212 |
| 50 | 70445 | 通往黃金鄉的道路 | 95 | scene-pin-open:5 | eobj-interact,instance-duty | 1185,1189,1194 |
| 51 | 70446 | 新的黎明 | 95 | - | - | 1185 |
| 52 | 70447 | 前路皆光明 | 95 | scene-pin-open:6 | - | 1185 |
| 53 | 70448 | 一路向北 | 95 | scene-pin-open:2 | - | 1185,1190 |
| 54 | 70449 | 於犎牛背上顛簸 | 95 | kill-name-open:2,scene-pin-open:4 | event-enemies | 1190 |
| 55 | 70450 | 奪回手鐲！ | 95 | scene-pin-open:4 | eobj-interact | 1190 |
| 56 | 70451 | 舞翼飛龍大作戰 | 95 | - | eobj-interact | 1190 |
| 57 | 70452 | 荒野上的老規矩 | 95 | - | emote,eobj-interact | 1190 |
| 58 | 70453 | 薩卡圖拉爾鐵路公司 | 95 | scene-pin-open:1 | - | 1190 |
| 59 | 70454 | 尊崇自然的崇靈之民 | 96 | - | - | 1190 |
| 60 | 70455 | 大地轟鳴之日 | 96 | scene-pin-open:4 | eobj-interact | 1170,1190 |
| 61 | 70456 | 拭去血淚 | 96 | scene-pin-open:7 | eobj-interact | 1170,1185 |
| 62 | 70457 | 與夥伴們 | 96 | scene-pin-open:2 | eobj-interact | 1170,1185 |
| 63 | 70458 | 心連心 | 96 | scene-pin-open:3 | - | 1170,1185 |
| 64 | 70459 | 覆蓋荒野的黑影 | 96 | scene-pin-open:6 | - | 1185,1190 |
| 65 | 70460 | 開拓前路 | 96 | scene-pin-open:2 | - | 1190 |
| 66 | 70461 | 因為我喜歡圖萊尤拉 | 96 | kill-name-open:2,scene-pin-open:3 | eobj-interact,event-enemies | 1190 |
| 67 | 70462 | 黃金晨輝 | 97 | scene-pin-open:1 | eobj-interact,instance-duty | 1190,1191,1198,1219 |
| 68 | 70463 | 雷雲之下的大地 | 97 | scene-pin-open:4 | eobj-interact | 1191 |
| 69 | 70464 | 理王斯菲茵 | 97 | - | - | 1191 |
| 70 | 70465 | 穹頂裡的一天 | 97 | kill-name-open:1 | eobj-interact,event-enemies | 1191 |
| 71 | 70466 | 雲端 | 97 | scene-pin-open:9 | eobj-interact | 1171,1191 |
| 72 | 70467 | 調節靈魂之人 | 97 | kill-name-open:1 | eobj-interact,event-enemies | 1171,1191 |
| 73 | 70468 | 攜手之路 | 97 | scene-pin-open:2 | - | 1171,1191 |
| 74 | 70469 | 九號解決方案 | 97 | - | - | 1171,1186,1191 |
| 75 | 70470 | 導遊理王 | 97 | scene-pin-open:5 | eobj-interact | 1186 |
| 76 | 70471 | 必須守護的家人 | 98 | scene-pin-open:1 | - | 1186 |
| 77 | 70472 | 藍色鱗片的霍比格族 | 98 | scene-pin-open:6,todo-trigger-open:1 | eobj-interact | 1186 |
| 78 | 70473 | 嗷嗷有勁能量特飲 | 98 | scene-pin-open:5 | - | 1186,1207 |
| 79 | 70474 | 尋找年幼的你 | 98 | scene-pin-open:2 | eobj-interact | 1191,1207 |
| 80 | 70475 | 水下的街巷 | 98 | scene-pin-open:5 | eobj-interact,event-enemies | 1191 |
| 81 | 70476 | 知曉舊事的騎士 | 98 | scene-pin-open:3 | eobj-interact | 1191 |
| 82 | 70477 | 不同的路 | 98 | - | - | 1191 |
| 83 | 70478 | 守護者還是毀滅者 | 98 | scene-pin-open:1 | quest-battle | 1186,1191,1213 |
| 84 | 70479 | 以手撫痛 | 99 | scene-pin-open:4 | - | 1186,1207 |

