# Lane gap-cap-4: quests waiting for a capability, slice 4 of 4 (E27 patch lane)

Date 2026-12-12. Patch lane: nothing in the main tree was changed except this folder. ENGINEERING CHECK ONLY: nothing was run in the client, no server or listener was started.
Deliverable: `work/e27/lanes/gap-cap-4/gap-cap-4.patch` (plain `git apply`, new files only, 0 edits). Apply check result: see "What I ran".

## Group and slice (INFERRED reading, please confirm)
No document defines "WAITING FOR A CAPABILITY". The lane used this predicate over `work/codex/arr-base/quest-status.json` (a clue file): `status == OPEN` and `reason` matches `等待前端能力|能力清單缺|event enem|quest battle|emote|hand|wait|capab` (case-insensitive). That gives 164 entries; sorted by quest id, index mod 4 == 3 gives the 41 ids in `register.json` `sliceIds` (full ordered group in `groupIdsSorted`). The predicate is wide on purpose (it also catches `quest battle N: entry only at order-dp` and `kill: event enemies` reasons). If gap-cap-1..3 used a narrower predicate the partition has holes or overlaps; compare `groupIdsSorted`.

## Result
- 25 quests authored (one file each, status closed, registrable false, 0 verification issues, 0 merge-ready): `data/original-client/quests/e27-gap-cap-4/<id>.json`. "Resolved" here means: file complete and everything except the capabilities and the live items verified against the local sheets. All 25 stay closed.
- 16 quests skipped as COVERED (a definition file for that quest already exists in another lane's patch):
- 65607 霧中的歧路: job-BRD (e27-job-BRD/65607.json)
- 65629 希爾菲的試煉: class-CNJ (e27-class-CNJ/65629.json)
- 65851 斧術的基石: class-MRD (e27-class-MRD/65851.json)
- 65976 心為森所惑: class-CNJ (e27-class-CNJ/65976.json)
- 65997 巴術最高級命題的證明: job-SCH (e27-job-SCH/65997.json), job-SMN (e27-job-SMN/65997.json)
- 66103 拳聖: class-PGL (e27-class-PGL/66103.json), job-MNK (e27-job-MNK/66103.json)
- 66588 英雄巡禮: job-WAR (e27-job-WAR/66588.json)
- 66592 敬仰的背影: job-PLD (e27-job-PLD/66592.json)
- 66596 高舉騎士的聖劍: job-PLD (e27-job-PLD/66596.json)
- 66604 戰神之槍: job-DRG (e27-job-DRG/66604.json)
- 66608 蒼天之龍騎士: job-DRG (e27-job-DRG/66608.json)
- 66612 勸誘的迷霧，陰沉的門扉: duty-2 (e27-job-BLM/66612.json), job-BLM (e27-job-BLM/66612.json)
- 66622 弓兵的戰歌: job-BRD (e27-job-BRD/66622.json)
- 66628 大地的召喚: job-SMN (e27-job-SMN/66628.json)
- 66632 邪道與正道: job-SMN (e27-job-SMN/66632.json)
- 66638 新時代的學者: job-SCH (e27-job-SCH/66638.json)

## Files (all new, folder data/original-client/quests/e27-gap-cap-4/)
- `<id>.json` x25: the definitions-e25d quest object plus `schema e27-gap-cap-4-quest/1`, `status closed`, `registrable false`, `capabilities` (= required tokens), `missingCapabilities`, and an `e27` block (token derivation, verification, loader and gate hazards, live measurements, shortest live measurement).
- `register.json` (integrator list; `mergeableNow` is `[]`; `quests` with required and missing tokens; `covered`; group and slice). `selection.json` (build input). `gc4_lib.py`, `build.py` (regenerates the files from local data, writes only `--out`), `check.py` (checker, exit 1 on any issue).
- Nothing is registered anywhere. No playable.json, QuestCatalog, FrontServedCapabilities, event_flow or trial file is touched. No loader reads the folder.

## Capability tokens (rule MEASURED, additions INFERRED)
Only existing tokens are used (the 12 in definitions-e25d plus `hand-over-multi`, which no quest here needs). Required = tokens in definitions-e25d `capabilities` plus tokens derived from the steps: interact-eobj / wait-at-location / investigate / enter-area with EObj / any interaction with trigger `interact-eobj` -> `eobj-interact`; use-emote -> `emote`; instance-entry -> `instance-duty`; use-action-at-location -> `use-action`; attune-aetheryte -> `attune`; deliver-item -> `hand-over`; a kill with an `eventEnemy` placement -> `event-enemies`. Derived-only additions are listed per file under `e27.capabilityTokens.addedByLaneInferred`. Served now (MEASURED, event_flow.py SUPPORTED_CAPABILITIES = ClientQuests.cs FrontServedCapabilities, checker confirms equal): cutscene, guild-join, hand-over (needs OF_QUEST_ALLOW_HANDOVER=1), scene-zone-move.
Closed means `status closed`, `registrable false`, and `loaderAndGateHazards` lists the gates that stay after the capabilities are served (order-dp or unmapped steps, K2 kills, null BNpcName).

## Per-quest table (details and row ids in each file)
| quest | Lv | required tokens | missing (not served) | verification | data gaps that stay after the capability is served |
|---|---|---|---|---|---|
| 65589 第四分隊的危機 | 50 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | kill target BNpcBase 3566 has no BNpcName; kill: event enemies + talk target (K2): kill requirement OPEN; steps [2] have no scene mapping; steps [5] are mapped by order alone (order-dp): measure in the client first; step 4: bnpcNameId null: QuestCatalog.Load G |
| 65620 冷若霜雪的冰神濕婆 | 50 | instance-duty | instance-duty | 0 notes | - |
| 65660 冒險者入門 | 1 | attune | attune | 0 notes | - |
| 65682 消逝之星 | 20 | eobj-interact, event-enemies, quest-battle, use-action | eobj-interact, event-enemies, quest-battle, use-action | 5 notes | kill: event enemies + talk target (K2): kill requirement OPEN; quest battle 93: entry only at order-dp (owner check); steps [1, 3, 5] are mapped by order alone (order-dp): measure in the client first; steps [7] have no scene mapping |
| 65749 刃與心 | 30 | eobj-interact, quest-battle | eobj-interact, quest-battle | 2 notes | quest battle 96: entry only at order-dp (owner check); steps [1, 3] are mapped by order alone (order-dp): measure in the client first |
| 65769 心與行 | 45 | eobj-interact, quest-battle, scene-zone-move | eobj-interact, quest-battle | 3 notes | quest battle 99: entry only at order-dp (owner check); steps [2] are mapped by order alone (order-dp): measure in the client first |
| 65798 箭雨中的勝機 | 15 | eobj-interact, event-enemies, quest-battle | eobj-interact, event-enemies, quest-battle | 0 notes | quest battle 20: entry only at order-dp (owner check); steps [2] are mapped by order alone (order-dp): measure in the client first; steps [4] have no scene mapping |
| 65879 凶猛火神伊弗利特 | 20 | cutscene, eobj-interact, instance-duty, quest-battle, scene-zone-move | eobj-interact, instance-duty, quest-battle | 0 notes | - |
| 65899 艾奧傑亞的支柱 | 50 | cutscene, instance-duty | instance-duty | 0 notes | - |
| 65915 潛入牧場的黑影 | 10 | eobj-interact | eobj-interact | 0 notes | - |
| 65954 交錯的思緒 | 50 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | - |
| 65993 策劃戰術的關鍵 | 10 | eobj-interact, quest-battle, scene-zone-move | eobj-interact, quest-battle | 0 notes | quest battle 50: entry only at order-dp (owner check); steps [3, 5] have no scene mapping; steps [4] are mapped by order alone (order-dp): measure in the client first |
| 66055 暴虐風神迦樓羅 | 44 | instance-duty | instance-duty | 0 notes | - |
| 66154 背後的同謀 | 17 | eobj-interact, event-enemies | eobj-interact, event-enemies | 4 notes | kill: event enemies + talk target (K2): kill requirement OPEN |
| 66274 穿針引線 | 23 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | - |
| 66322 眼中的災禍之光 | 28 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | - |
| 66346 泰蛋討伐勇武後傳 | 30 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | - |
| 66422 冰雪大地 | 36 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | kill: event enemies + talk target (K2): kill requirement OPEN; steps [2, 3] are mapped by order alone (order-dp): measure in the client first |
| 66477 對抗巨龍的歷史 | 40 | eobj-interact, quest-battle, scene-zone-move | eobj-interact, quest-battle | 0 notes | quest battle 61: entry only at order-dp (owner check); steps [1] are mapped by order alone (order-dp): measure in the client first |
| 66540 奪取魔導裝甲 | 46 | emote, eobj-interact, quest-battle | emote, eobj-interact, quest-battle | 0 notes | quest battle 63: entry only at order-dp (owner check); steps [2] are mapped by order alone (order-dp): measure in the client first |
| 66895 超越之力與不滅之人 | 50 | eobj-interact, event-enemies | eobj-interact, event-enemies | 0 notes | - |
| 67255 不淨之物 | 50 | cutscene, eobj-interact, event-enemies, hand-over | eobj-interact, event-enemies | 0 notes | kill: event enemies + talk target (K2): kill requirement OPEN; steps [2] are mapped by order alone (order-dp): measure in the client first |
| 69398 浮出水面的犯人 | 23 | eobj-interact, event-enemies, quest-battle, scene-zone-move | eobj-interact, event-enemies, quest-battle | 0 notes | kill: event enemies + talk target (K2): kill requirement OPEN; quest battle 13: entry only at order-dp (owner check); steps [3] are mapped by order alone (order-dp): measure in the client first; steps [4] have no scene mapping |
| 69419 手握武器的人們 | 50 | event-enemies | event-enemies | 0 notes | kill: event enemies + talk target (K2): kill requirement OPEN; steps [2] are mapped by order alone (order-dp): measure in the client first |
| 70127 皇都伊修加爾德保衛戰 | 50 | cutscene, eobj-interact, instance-duty, quest-battle | eobj-interact, instance-duty, quest-battle | 2 notes | quest battle 5063: no entry interaction aligned; steps [1, 3] are mapped by order alone (order-dp): measure in the client first; steps [2] have no scene mapping |

Totals (MEASURED by the check.py rebuild): 88 NPC references (name = ENpcResident, Level row Object/Territory/position equal) all match; 66 kill rows, 63 with BNpcName text equal to the sheet and 3 with no BNpcName (65589, BNpcBase 3566); 62 event-enemy Level rows (Type 9, Object = BNpcBase, territory, position) all match; 56 EObj targets, 41 with at least one Level row whose Object is that EObj id (15 OPEN placement); 48 reward items named as in the Item sheet; quest names and native ids equal the Quest sheet.

## Evidence labels
- MEASURED: Quest / ENpcResident / EObjName / BNpcName / Item / ContentFinderCondition / TerritoryType / QuestBattle / Level sheets under `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` via `work/quest-data/common.py`; `definitions-e25d.json`, `spawn-groups-e25d.json`, `scenes/<id>.json`, `quest-battles/<id>.json`, `npcs/<territory>.json`, `duties/cfc-<n>.json` (existence).
- INFERRED: derived tokens; event-enemy names from the Sapphire twin / Garland pairing (text MEASURED, Level-row-to-name link not; AGENTS.md keeps placement, BNpcBase and name separate); every order-dp scene alignment; quest-battle entry confidence.
- OPEN: all client behaviour (EObj click carrier, event enemy spawn and displayed name, quest battle entry and result, duty entry/exit, emote and use-action packets, attune order).
- 70127: MEASURED that the QuestBattle sheet has no row 5063 and ContentFinderCondition 885 (皇都伊修加爾德保衛戰, TerritoryType 1068) carries Content 5063, ContentLinkType 1. The file requires both `quest-battle` (e25d step type) and `instance-duty` (INFERRED); which route the client uses is OPEN.
- Loader hazards (INFERRED from ClientQuests.cs:197-199): a kill row with no counter and no `eventEnemy.levelRow`, or `bnpcNameId` null, makes QuestCatalog.Load throw and break the merged catalog. In this slice only 65589 step 4 (three rows, BNpcBase 3566) has it: DO NOT MERGE 65589 until a BNpcName for base 3566 is bound. 66346 (qty 0) is safe only because its row has an `eventEnemy.levelRow`.
- 65915 already has `data/original-client/quests/trial/65915.json`; not touched.

## Shortest live measurement per quest (OPEN; first entry of each file's `liveMeasurements`)
- 65589: [eobj-interact] at step 3 (kill) click or stand at EObj [(2004643, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[5045775]]
- 65620: [instance-duty] duty 真 濕婆殲滅戰 (CFC 79, territory 377): enter from the quest step, finish the boss, check the quest advances and the exit returns to the start zone
- 65660: [attune] at step 1 walk to 瑪代勒 and 帕瑟蒙特雷 and use the aetheryte; confirm the quest advances only after both are attuned (targets: [1000323, 1000768])
- 65682: [use-action] at step 2 (在拉撒格蘭關使用「隱遁」收集情報) use the action at the marked place; log the packet kind and counter
- 65749: [eobj-interact] at step 1 (interact-eobj) click or stand at EObj [(2004927, '東方木人'), (2005015, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[5327246], []]
- 65769: [quest-battle] QuestBattle 99 (file present): walk the quest to the entry (scene confidence order-dp, sequence 2), accept the prompt, record the zone change, the result and the step after return
- 65798: [eobj-interact] at step 1 (kill) click or stand at EObj [(2001430, 'unnamed'), (2001431, 'unnamed'), (2001432, 'unnamed'), (2001433, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[3982560], [3982561], [3982562], [3985699]]
- 65879: [eobj-interact] at step 2 (wait-at-location) click or stand at EObj [(2001592, '指定地點')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4092602]]
- 65899: [instance-duty] duty 真 伊弗利特殲滅戰 (CFC 59, territory 292): enter from the quest step, finish the boss, check the quest advances and the exit returns to the start zone
- 65915: [eobj-interact] at step 2 (interact-eobj) click or stand at EObj [(2000688, '篝火的殘跡'), (2000689, '陌生的皮袋')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[3687683], [3687684]]
- 65954: [eobj-interact] at step 4 (kill) click or stand at EObj [(2005062, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[5607273]]
- 65993: [quest-battle] QuestBattle 50 (file present): walk the quest to the entry (scene confidence order-dp, sequence 4), accept the prompt, record the zone change, the result and the step after return
- 66055: [instance-duty] duty 迦樓羅討伐戰 (CFC 58, territory 1047): enter from the quest step, finish the boss, check the quest advances and the exit returns to the start zone
- 66154: [eobj-interact] at step 1 (kill) click or stand at EObj [(2001663, 'unnamed'), (2001664, 'unnamed'), (2001665, 'unnamed'), (2001866, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[], [], [], []]
- 66274: [eobj-interact] at step 1 (kill) click or stand at EObj [(2001949, '指定地點'), (2001950, '指定地點'), (2001951, '指定地點'), (2001952, '指定地點'), (2001953, '指定地點')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4268899], [4268900], [4268901], [4268902], [4268903]]
- 66322: [eobj-interact] at step 1 (kill) click or stand at EObj [(2001982, '指定地點')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4273283]]
- 66346: [eobj-interact] at step 1 (kill) click or stand at EObj [(2002034, '指定地點'), (2002633, 'unnamed'), (2002634, 'unnamed'), (2002635, 'unnamed'), (2002636, 'unnamed'), (2002637, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4286899], [4334655], [4334657], [4334658], [4334659], [4334660]]
- 66422: [eobj-interact] at step 1 (kill) click or stand at EObj [(2002503, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4321909]]
- 66477: [quest-battle] QuestBattle 61 (file present): walk the quest to the entry (scene confidence order-dp, sequence 1), accept the prompt, record the zone change, the result and the step after return
- 66540: [emote] at step 1 (穿上帝國兵的裝備 對巡邏部隊做「帝國式軍禮」的情感動作) perform the emote at the target; log the emote id the client sends and whether the step advances (emote id source: Lua define, OPEN)
- 66895: [eobj-interact] at step 1 (kill) click or stand at EObj [(2003591, 'unnamed'), (2003592, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4628661], [4628662]]
- 67255: [eobj-interact] at step 3 (kill) click or stand at EObj [(2005852, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[5889879]]
- 69398: [eobj-interact] at step 2 (kill) click or stand at EObj [(2001954, 'unnamed')]; log the carrier packet (Talk 766 / 953 / 994 / selection only) per work/e26/live/eobj-install.md; Level rows [[4268907]]
- 69419: [event-enemies] at step 1 (和難民風貌的男人對話 討伐劍術士) after its trigger, check the client draws ['武裝難民(base 2852)', '武裝難民(base 3114)', '武裝難民(base 3115)', '發動攻勢的劍術士(base 3116)', '維持守勢的劍術士(base 3117)'] at Level rows [4841637, 4841640, 4841641, 4841643, 4841644] with the displayed name verbatim (tools/job_audit/check_enemy_names.py), kill one, then re-enter the zone; counter must not double
- 70127: [quest-battle] QuestBattle 5063 (file present): walk the quest to the entry (scene confidence none, sequence None), accept the prompt, record the zone change, the result and the step after return

Cross-cutting: (1) EObj click carrier (work/e26/live/eobj-install.md); (2) event enemy spawn and displayed name (tools/job_audit/check_enemy_names.py in the client); (3) quest battle entry for the order-dp entries; (4) duty entry for 65620, 65899, 66055, 65879, 70127.

## What I ran
- build.py --out <scratch> --root D:/Download/remake, then check.py --root D:/Download/remake: files 25, issues 0, sheets read.
- Negative test (scratch copy): false kill name, status open and a made-up token in one file: checker exit 1, 6 issues.
- Patch written from Python (LF, /dev/null headers); `git apply --check` from the repo root; applied into an empty scratch directory and check.py run there with --root pointing at the repo.
- Python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8. No .NET, front tests, server or client.

## Not run
Any live session; front/rules tests (nothing in src or work/original-client-run changed); comparison of the group predicate with gap-cap-1..3.
