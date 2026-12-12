# E27 lane c5-sb-duties: Stormblood (紅蓮解放者) MSQ duties and trials

> 2026-12-12 FINAL pass: the root `c5-sb-duties.patch` and `src/` are SUPERSEDED by `FINAL/` (they still credit one stage early in `replay()`). Use `FINAL/c5-sb-duties.patch`; see FINAL/READY.md.


These are engineering data and offline checks only. Nothing was played in the original client. No game, server or listener was started, nothing in the main tree was written, and only read-only git was used. Labels: MEASURED (file / sheet row / command output), INFERRED, OPEN. HEAD at check time: 31931bf2.

## 1. Result

| item | count |
|---|---|
| duties named by the SB MSQ (162 quests, `data/story/msq/quests`, expansion.id 2) | 13 CFC: 12 SB + CFC 59 (ARR trial) |
| **接**: inert duty files written (`registered:false`, `enabled:false`, `finalDeathBinding:null`) | **8**: 238, 240, 241, 242, 247, 279 (dungeons), 239, 537 (trials) |
| **先留**: held (name confirmed, more than one final body) | **3**: 585, 243, 263 |
| **先留**: open (no single final name/body) | **1**: 611 |
| **先留**: cross-expansion credit only (no file) | **1**: CFC 59 via 68025 |
| **先留**: MSQ solo quest battles (listed, not authored) | 15 (one group decision) |
| **要改**: Codex `work/codex/sb-base/duties` proposal | not applied in parallel (see section 3) |

## 2. Patch and switches

`c5-sb-duties.patch` (sha256 fd53f819...b2): 11 NEW files, all under `data/original-client/duties/e27-sb/`. It changes nothing else.
- `cfc-{238,239,240,241,242,247,279,537}.json`: duty facts, the boss binding, the clear sequence and the open list.
- `register.json`: duties, heldOrOpen, soloBattlesOpen, crossExpansionCredit, msqSet, chosenVersion. A copy is in this lane folder.
- `check_e27_sb.py`: the checker. `[--selftest]`; repo root = `E27_REPO` or three folders up; sheets = `E27_TABLES` or the TC named_tables path.
- `test_e27_sb.py`: 8 unittest cases, including an offline death-credit replay.

Switches: none. No HOOKS. MEASURED inertness: the same as c5-hw-duties. `DutyCatalog` reads `duties/index.json` and only the files it names, and nothing enumerates `duties/e27-sb`. The files are inert until an integrator adds rows to index.json and sets a finalDeathBinding.

Rebuild (lane folder, not in the patch): `build_e27_sb.py --repo <repo> --out <dir>` (read-only on every source). `make_patch.py <stage> <patch>` writes the patch. `src/` holds the checker and test sources.

## 3. Choice of version (one rule set)

- **Chosen: this folder.** It uses the e27 duty-lane format, the same builder logic and the same checker rules as sibling lane `c5-hw-duties` (HW). Those rules came from duty-1, duty2x-a and the ARR files. As a result, HW and SB share one schema and one death-credit rule.
- **Codex `work/codex/sb-base/duties` (13 patches to `proposals/sb-duties`) is not to be applied alongside this. Decision: 要改.** Reasons: all 13 have `bosses: []` (xrev-紅蓮-a C4). Its cfc-59 duplicates the ARR file (C9). Absolute `D:\` paths are embedded (C11). Its 68089/242, 68068/243 and 68025/59 contracts are declared-only (C10).
  - I re-derived its clear steps here from `data/story/msq/quests`. They agree for every duty with a clear step: 68005 seq 4 = Codex contract 68005/238 seq 4.
  - I re-read its inferred boss names from BNpcName. They all match the text, and the bindings are now backed by evidence.
  - Its layout, coffer and entrance candidates stay clue data and are not taken into these files.
- x-sb-1..4 (MSQ slices) mark duties only as the `instance-duty` capability token, so there is no overlap. xrev-紅蓮-b covers jobs and systems only.

## 4. Per duty

Party sizes, level sync and item-level sync are MEASURED from ContentFinderCondition (`catalogue/duties.json`). The clear step is MEASURED: the quest todo whose targets include listener 5010000 and whose Level row is in the duty territory. "5010000 = duty clear" is INFERRED.

| CFC | TC name | party | lv req/sync | ilvl req/sync | entry quest (param) | clear step | final boss (BNpcName / BNpcBase, MC, rank) | decision |
|---|---|---|---|---|---|---|---|---|
| 238 | 漂流海域賽蓮海 | 4 | 61/62 | 240/0 | 68005 乘風破浪 (INSTANCEDUNGEON0) | 68005 seq 4 | 6074 羅蕾萊 / 6910, 1716, 2 | 接 |
| 240 | 試煉行路巴兒達木霸道 | 4 | 65/66 | 250/0 | 68043 巴兒達木霸道的試煉 | 68043 seq 1 | 6155 胡鷹 / 6822, 1710, 2 (parts 右翼 BNpcName 6183 / base 7178 and 左翼 BNpcName 6184 / base 7179 never credit) | 接 |
| 241 | 解放決戰多瑪王城 | 4 | 67/68 | 255/0 | 68060 決戰多瑪王城 | 68060 seq 4 | 6205 強化格林瓦特 / 7124, 1917, 2 | 接 |
| 242 | 巨砲要塞帝國白山堡 | 4 | 69/70 | 260/290 | 68080 潛入帝國白山堡; also named by 68089 (INSTANCEDUNGEON1, no clear step) | 68080 seq 6 | 6268 煉獄炎魔 / 6830, 1754, 2 | 接 |
| 247 | 紅蓮決戰阿拉米格 | 4 | 70/70 | 280/310 | 68089 紅蓮解放者 (INSTANCEDUNGEON0) | 68089 seq 1 | 6039 芝諾斯・耶・加爾烏斯 / 7082, 1969, 2 (same-name rank-0 body 7083 never credits; BNpcName 5954 has the same text and is not observed here) | 接 |
| 279 | 沉沒神殿斯卡拉遺跡 | 4 | 70/70 | 300/370 | 68500 廢王的黃金 | 68500 seq 4 | 6910 直言不諱 赫羅德里克 / 8110, 1927, 2 | 接 |
| 239 | 神龍殲滅戰 | 8 | 70/70 | 280/0 | 68089 紅蓮解放者 (INSTANCEDUNGEON2) | 68089 seq 3 | 5640 神龍 / 6531, 1893, 2 (the only rank-2 body; seen on maps 405 and 406) | 接 |
| 537 | 月讀殲滅戰 | 8 | 70/70 | 335/0 | 68610 圓月 | 68610 seq 3 | 7225 月讀 / 8720, 2210, 2 (the only rank-2 body) | 接 |
| 585 | 死亡大地終末焦土 | 4 | 70/70 | 340/0 | 68680 終末焦土 | 68680 seq 2 | 7672 霧龍 confirmed. Bodies 9265 (MC 2313, BossMod) and 9268 (MC 2314) are both rank 2 | 先留 |
| 243 | 須佐之男殲滅戰 | 8 | 63/64 | 0/0 | 68025 豪神須佐之男 (INSTANCEDUNGEON1); 68068 names it with no clear step | 68025 seq 2 | 6221 須佐之男. Bodies 6903 (BossMod) and 6904 are rank 2, plus 天之叢雲 7300 rank 2 | 先留 |
| 263 | 吉祥天女殲滅戰 | 8 | 67/68 | 0/0 | 68068 美神吉祥天女 | 68068 seq 5 | 6385 吉祥天女. Bodies 7712 (BossMod) and 7715 are rank 2 | 先留 |
| 611 | 國境防線基姆利特暗區 | 4 | 70/70 | 360/0 | 68719 開戰之時 | 68719 seq 1 | Open. IC link 7859 is never observed (same text as 7857). Bodies 7857 茱莉亞 / 9647, 7858 安妮亞 / 9648 and 7861 茱莉亞&安妮亞 / 9649 are all rank 2. BossMod pairs 7861 with 9648 | 先留 |
| 59 | 真 伊弗利特殲滅戰 (ARR) | 8 | | | 68025 (INSTANCEDUNGEON0, IC 20004) | none in territory 292 (MEASURED: no 5010000 todo there) | owned by the ARR files | 先留 (crossExpansionCredit only) |

Rule for a bound final, MEASURED by the checker: at least two independent local sources must name the boss, and exactly one non-helper rank-2 base with that name must be observed in the territory.
- Sources: InstanceContent Column38 (dungeons), BossMod module NameID/base and Lodestone section, all from world_evidence.sqlite at reference tier; and AkuTrack (name, base) rows, at community observation tier with `_TW_7_3_verified` false.
- Helper bases (ModelChara 480, for example 6358, 9020 and 410) that carry boss names are listed under `helperBodiesWithBossNames` and never credit the clear.
- The checker re-reads every name from BNpcName Column0, the same rule as tools/job_audit/check_enemy_names.py.

Placement:
- `boss.placement.status = OPEN` for all 12. The planmap LGBs hold no BattleNpc instance type (MEASURED for the 8 dungeon planmaps). No `spawns/encounters` file exists for these territories.
- New native evidence: `boss.arenaAnchor` for the 6 bound dungeons (held/open duties have no file; the builder computes it for 585 and 611 too, but does not write it). It uses the planmap LGB `退出點` EObj 2000139 and the `LVD_FaithLayout` ENpc group, read from the read-only nj4h96 JSON with pack-relative paths.
- The nearest exit lies 3.3 to 12.7 units from the AkuTrack boss sample, and the Faith group 11 to 26 units away. That places the final arena natively. The boss spawn point itself stays OPEN.
- Trials have no such layer, so their arena anchor is OPEN.

Companions:
- Each dungeon has a DawnContent row (224 to 231). Its planmap has 3 or 4 `LVD_FaithLayout` ENpc bases (for example 1045277 to 1045280 in o3d1) whose ENpcResident names are empty. I INFERRED these are the Duty Support actors.
- Trials have no DawnContent row. The project rule (one player plus recruited AI companions, released afterwards) applies to both.

## 5. What was run (MEASURED)

- `python -I -B -X utf8 build_e27_sb.py --repo D:/Download/remake --out <scratch>/stage/...`. Output: `files 8 held/open 4 solo 15 cross 1`. The builder asserts that the MSQ set is 162 quests and that the named-duty set equals DUTIES plus CROSS.
- `check_e27_sb.py --selftest` in the scratch stage and in a clean `git archive HEAD` export with the patch applied by `git apply`: `checked 8 duty files (sheets read), 0 issues`; `selftest 12/12 mutations detected`.
- `test_e27_sb.py`: `Ran 8 tests ... OK`. The tests cover: current data; default-off; held/open have no file; mutations; the replay (helper, mid-boss, wrong territory, after leaving, wrong stage, double death credits once); 68089 cross-credit between 247 and 239; 68089 declared-only 242 never credits; MSQ set completeness.
- `git apply --check c5-sb-duties.patch` from the repo root: OK (writes nothing).
- Not run: tools/job_audit/check_enemy_names.py (it does not read `duties/`; this checker applies the same name rule), any .NET build, run-suites, game or server.

## 6. Cross-lane finding (要改, for lane duty-1)

duty-1 STATUS says "InstanceContent Column38 is NOT 0 for 57 and 58 (6089, 6910)". That reading looked up InstanceContent rows 57 and 58, which are SB dungeons, not the ARR trials:
- MEASURED: IC 57 Column47 = CFC 262 (惡黨孤城黃金閣, link 6089 保鑣).
- MEASURED: IC 58 Column47 = CFC 279 (沉沒神殿斯卡拉遺跡, link 6910 直言不諱 赫羅德里克).

The ARR trials CFC 57 and 58 use IC 20xxx rows. The conclusion "Column38 is not a boss link for trials" still holds, because every SB trial row checked (20045, 20046, 20048, 20055) has Column38 = 0. Only the stated evidence is wrong.

## 7. OPEN, and the shortest live measurement

1. Top item: final boss death leading to duty clear, for all 12 duties. For each duty, enter it from its entry quest and record the death actor (NameId, BaseId, spawn id) and the quest step change, once. Do the held ones first: 585 (9265 vs 9268), 243 (6903/6904/7300), 263 (7712/7715) and 611 (do both twins have to die, and which name row: 7857 or 7859).
2. Boss spawn point and arrival PopRange.
3. The flow from clear banner and sound through chest, staying, exit and return reward.
4. Duty Finder unlock (CFC.UnlockQuest is empty for all 12) and item-level gate behaviour.
5. Whether the nameplate shows the sheet name.
6. The 15 MSQ solo quest battles need the quest-battle capability (scripted solo battle with story allies). That is not party-duty work: 67989/QB159, 67999/155, 68010/5005, 68034/163, 68051/5008, 68064/160, 68085/158, 68086/5017, 68088/167, 68508/5024, 68560/181, 68563/178, 68612/5025, 68683/5026, 68721/5028.

## 8. Owner decisions (conservative default taken)

- Death-credit binding relies on community observation (AkuTrack) plus reference data (BossMod/Lodestone), with no TW live record. Default: files stay `registered:false` with `finalDeathBinding:null` until one live death record exists.
- Trial companions (8 players, no DawnContent row). Default: generic recruited AI by role (2/2/2/2 per the sheet); the roster is OPEN.
- Whether the dungeon `LVD_FaithLayout` actors, which have empty names, should be the companion bodies. Default: not used; recruited companions only.
- Held/open duties stay closed. No guess picks one body.
