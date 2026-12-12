# E27 lane c5-shb-duties: Shadowbringers (漆黑反叛者) MSQ duties and trials

This lane delivers engineering data only. Nothing was played in the original client. No game, server or listener was started. No git write was made, and nothing in the main tree was written outside this folder.
Evidence labels: MEASURED (sheet row, file:line or command output), INFERRED, OPEN.

## Result
- **Patch:** `c5-shb-duties.patch` (14 new files, all under `data/original-client/duties/e27-shb/`; sha256 f0171528…2004).
  - `git apply --check` from the repo root at HEAD 66f6bf34: **OK** (exit 0).
  - The patch has no absolute paths. A grep for `D:\Download` and `nj4h96` in the patch gives 0 hits.
- **Duties: 11 接 (registered-inert data files), 4 held (先留), 0 bound for trials that have two bodies.**
  - Solo instanced quest battles: 7 先留.
  - Field QuestBattle rows: 4 先留.
  - Codex `shb-base/duty-results`: 1 要改 (not applied; superseded by this folder).
- **Switch:** default-off, and inert until registered. Every file has `registration.enabled/registered = false`, `completion.enabled = false` and `finalDeathBinding = null`. `register.json` has `enabled:false, registered:false`.
  - Nothing reads `duties/e27-shb`. DutyCatalog reads `duties/index.json` and the files it names. This is the same reading as lane c5-hw-duties, INFERRED from the loader.
  - **HOOKS: none.** Registering a duty means adding it to `duties/index.json`. That is an owner/integrator decision and stays closed until a live death record exists.

## One rule set (choice)
- **Chosen:** the e27 duty-lane format and binding rule of lane **c5-hw-duties** (`duties/e27-hw`). The builder, checker and test here are the same code with ShB data, and the checker was derived from `c5-hw-duties/src/check_e27_hw.py`. Each expansion's duty data therefore has exactly one schema and one death-credit rule.
- **Not chosen:** the Codex proposal `work/codex/shb-base/duty-results`. Its files are `proposals/shb-duties` plus result contracts with `bosses: []`.
  - All 15 of its clear steps were re-derived here from `data/story/msq/quests` and agree. MEASURED: they match verified.json `checks`.
  - Its 656 `bossNameLink` = 257 is rejected (xrev-漆黑-a C1).
  - It embeds absolute `nj4h96` paths (xrev C6).
  - Its layout and coffer candidates remain clue data only. Applying both versions would create two rule sets, so it must not be applied in parallel.
- **xrev findings adopted:**
  - C1: 656 is bound to 8249 斯托爾戈. Column38 = 257 is recorded as a conflict and is not used.
  - C2: final bosses carry tier labels, and placement stays OPEN.
  - C5: base 9020 is ModelChara 480, the shared helper. It is listed under `helperBodiesWithBossNames` and never credits.
  - C10: the party-fill note is recorded and the Trust (DawnContent) rows are listed.

## Binding rule (same as e27-hw)
A final body `(BNpcName, BNpcBase)` is bound only when both of these hold:
- At least two independent local sources name it. The sources are InstanceContent Column38, objective text, BossMod, Lodestone, AkuTrack and the quest todo text.
- Exactly one rank-2 non-helper base carries that name in the territory.

The builder asserts the second condition from AkuTrack, and also asserts that no other name is observed on the final base. A death credits a clear step only when all of these hold:
- the name and base are both exact;
- it happens in the duty territory;
- it happens before the player leaves;
- the quest is at the stage just before that step;
- the step has not already been credited.

The checker's `replay()` is the offline reference for this rule.

## Decisions per duty
Every value in this table was re-read by the checker:
- Party, level sync and item-level sync are MEASURED from catalogue/duties.json, which is read from ContentFinderCondition and ContentMemberType.
- Names are MEASURED against BNpcName Column0.
- Quest, stage and the 5010000 todo are MEASURED from data/story.

| CFC | TC name | Party | Lv req/sync | iLv sync | MSQ quest, clear stage | Final boss (BNpcName / base) | Decision |
|---:|---|---:|---|---:|---|---|---|
| 676 | 殺戮鄉村水灘村 | 4 | 71/72 | 0 | 68836 靈光衛, seq 4 | 8301 斐利亞 / 10124 | 接 (no sheet link; BossMod+Lodestone+AkuTrack) |
| 649 | 水妖幻園多恩美格禁園 | 4 | 73/74 | 0 | 68848 封印之匙, seq 2 | 8146 樂聖 因克・佐恩 / 3860 | 接 (IC Column38 = 8146) |
| 657 | 緹坦妮雅殲滅戰 | 8 | 73/74 | 0 | 68856 美餐一頓, seq 2 | 8361 緹坦妮雅 / 10221 | 接 (only rank-2 body; trial) |
| 651 | 文明古跡奇坦那神影洞 | 4 | 75/76 | 0 | 68876 奇坦那神影洞, seq 2 | 8233 艾洛斯 / 10161 | 接 |
| 656 | 避暑離宮馬利卡大井 | 4 | 77/78 | 0 | 69157 我在這裡沉睡, seq 2 | 8249 斯托爾戈 / 9851 | 接 (IC Column38 = 257 conflicts, rejected) |
| 652 | 終末幻想亞馬烏羅提 | 4 | 80/80 | 440 | 69190 漆黑反叛者, seq 7 | 8210 至大災獸 / 10177 | 接 |
| 692 | 魔法宮殿宇宙宮 | 4 | 80/80 | 470 | 69210 住在宮殿的隱者, seq 2 | 9046 盧格斯 / 11283 | 接 (text 23418 打倒盧格斯) |
| 714 | 黑風海底阿尼德羅追憶館 | 4 | 80/80 | 500 | 69305 潛入更深處, seq 2 | 9264 魯克嘶・蒂母 / 11519 | 接 (9265 海洋之手 other rank-2, never credits) |
| 737 | 漆黑決戰諾弗蘭特 | 4 | 80/80 | 500 | 69313 異界強者, seq 3 | 9511 幻光狂戰士 / 12029 | 接 (text 25005) |
| 746 | 魔術工坊瑪托雅工作室 | 4 | 80/80 | 0 | 69547 師徒情深, seq 4 | 9741 仙子豬之母 / 12299 | 接 (text 25905) |
| 777 | 黃金平原帕戈爾贊草原 | 4 | 80/80 | 0 | 69598 戰火燎原, seq 3 | 10077 真月巴哈姆特 / 12650 | 接 (text 25105) |
| 659 | 偽造天界格魯格火山 | 4 | 79/80 | 420 | 69179 熄滅最後的光, seq 3 | 8262 得到寬恕的猥褻, bases 10190 / 10191 | 先留: two rank-2 bodies, terminal body OPEN |
| 666 | 無瑕靈君殲滅戰 | 8 | 79/80 | 420 | 69179, seq 5 | 8353 無瑕靈君, bases 10491 / 10494 | 先留: phase 1/2 bodies (BossMod P2 = 10494, INFERRED) |
| 687 | 黑迪斯殲滅戰 | 8 | 80/80 | 0 | 69190, seq 9 | 8352 黑迪斯, bases 10569 / 10570 | 先留: phase bodies (BossMod P2 = 10570, INFERRED) |
| 738 | 光之戰士殲滅戰 | 8 | 80/80 | 0 | 69314 起始與終結之光, seq 2 | 9462 光之戰士, bases 11741 / 11742 | 先留: two bases with the same ModelChara |

Shared facts for these duties:
- **Clear sequence and post-result step:** the next todo carries listener 5020000 at stage +1. This is MEASURED. Its meaning, "result after leaving", is INFERRED.
- **69179 carries two duties.** 659 clears at seq 3 and 666 at seq 5. The step after 666 is `和琳對話` (1030303, seq 255) with no 5020000 listener.
- **69190 carries two duties.** 652 clears at seq 7 and 687 at seq 9.
- **Same quest, different stages:** `sameQuestTwoDuties` in `register.json` records these pairs. The checker verifies that the stages differ, and a test verifies that a 652 death at stage 8 or 9 does not credit.
- **Mid bosses:** these are BossMod (name, base) pairs in the territory. Their text is MEASURED and their order is OPEN. They never credit the clear.
- **Party:** each 4-player dungeon has a DawnContent (Trust) row from 1 to 11 with a member NPC list taken from the catalogue. The 8-player trials 657, 666, 687 and 738 have no DawnContent row, so their companion roster is OPEN. The default is generic recruited AI by role.
- **Unlock:** for all 15 duties, CFC.UnlockQuest is empty and no quest reward unlocks the duty (MEASURED). Entry is INFERRED to be through the MSQ quest's INSTANCEDUNGEON# parameter.

## Solo and field quest battles (先留, capability missing)
- **Solo instanced quest battles: 7 先留.** These are QUESTBATTLE0 = InstanceContent row, where Column47 is the CFC, ContentType is 任務戰鬥 and the party is 1 player. All are MEASURED:
  - 680 廢都拿巴示艾蘭 (69155)
  - 681 機關、詛咒、劇毒與…… (68873)
  - 702 純白誓約、漆黑密約 (69218)
  - 724 英雄無法安息 (69301)
  - 743 褪色的記憶 (69311)
  - 764 威爾布蘭德揚帆起航 (69551)
  - 780 死鬥至黎明 (69602)

  Column38 is 0 for all of them. What they lack is the scripted solo battle path (story allies, enemy roster, win/lose signal).
- **Field QuestBattle sheet rows: 4 先留.** These have no CFC:
  - 185 (68841 敏菲利亞營救作戰, territory 861)
  - 186 (69142 震動雷克蘭德, 862)
  - 191 (69167 謊言的泡沫, 863)
  - 192 (69174 前往採礦之路, 864)

## What I ran
- **Read-only exploration** (scratch `…/scratchpad/shb/explore.py`). It read:
  - InstanceContent, InstanceContentTextData, BNpcName and BNpcBase through `tools/job_audit/local_excel.read_sheet`;
  - catalogue/duties.json;
  - world_evidence.sqlite (bossmod_all_modules, stats_lodestone_duty_boss_references_global), opened read-only;
  - AkuTrack battle_npc_observations.jsonl.gz, using the existing file with no rescan;
  - the scan of every expansion-3 quest in data/story/msq/quests for INSTANCEDUNGEON# and QUESTBATTLE#.
- **Builder:** `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_e27_shb.py --repo D:/Download/remake --out <scratch>/out/data/original-client/duties/e27-shb` printed `files 11 held/open 4 solo 7 fieldQB 4`. All of its assertions passed.
- **Checker and test in scratch:** `check_e27_shb.py --selftest` gave `checked 11 duty files (sheets read), 0 issues` and `selftest 16/16 mutations detected`. `test_e27_shb.py` gave 7 tests, OK.
- **Patch:** `make_patch.py --stage <scratch dir>` wrote the patch, then `git apply --check` ran at the repo root (OK).
- **Applied test:** I extracted `git archive HEAD data/original-client/catalogue data/story/msq/quests tools/job_audit` into scratch and ran `git apply` there. The checker and test then passed in place (repo root = three folders up).
- **Not run:**
  - `tools/job_audit/check_enemy_names.py`. It scans only config/dungeons and state/conversion-cache, not data/original-client/duties. The lane checker does the verbatim BNpcName check instead.
  - Codex verify.py and build.py, because they spawn processes.
  - The client, any server, and run-suites.sh.

## OPEN, with the shortest live measurement
1. **Final death to duty clear (all 15).** No local source links the boss death to the clear. Shortest measurement: one live clear of any registered duty, for example 676, recording the dying actor's BNpcName and BNpcBase plus the clear result. A single record confirms or refutes the rule.
2. **Terminal body for 659, 666, 687 and 738.** Shortest measurement: one death record at the clear of each.
3. **Boss placement and arrival PopRange.** There is no native encounter or LGB anchor, and AkuTrack rows are samples, not spawns.
4. **Chest, stay, exit and return reward flow.** Every step is OPEN until it is seen in the client.
5. **Duty Finder or Trust unlock and the item-level gate behaviour.**
6. **Solo and field quest battles.** The capability does not exist yet.

## Owner decisions (conservative default taken)
- **Register any e27-shb duty in `duties/index.json`:** default no. The data stays inert until item 1 is measured.
- **Companions for the 8-player trials without a Trust row:** default is generic recruited AI by role, filling 7 slots.
- **Held trials:** default is no binding. Picking the BossMod phase-2 base would be INFERRED and is not adopted.
- **Codex shb duty-results:** default is to not apply them.
