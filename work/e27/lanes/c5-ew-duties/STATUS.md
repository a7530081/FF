# c5-ew-duties lane (2026-12-12): 曉月 Endwalker MSQ duties and trials

Engineering data only. Nothing was played in the original client. No game, server or listener was started. Nothing in the main tree was written, and no git write was made to the repo. HEAD at build: fb0e1baf; `git apply --check` re-run at d403271b.

## Delivery
- `c5-ew-duties.patch` adds 19 NEW files under `data/original-client/duties/e27-ew/` and touches no existing file. `git apply --check` from the repo root: **OK** (writes nothing).
  - **`cfc-{786,787,789,790,792,796,802,822,823,844,869,870,886,896,949,964}.json`**: the 16 duties with a bound final-boss candidate. Each file holds:
    - party size and roles, the companion rule and the Duty Support row;
    - level, level sync, item-level requirement and sync, and the time limit;
    - the MSQ entry quest with its previous quests;
    - the final body (BNpcName + BNpcBase + ModelChara + rank) and its name sources;
    - kept apart, and never crediting: helper bodies that carry the boss name (base 9020, ModelChara 480), the rank-6 mid bosses and other bodies with the same name;
    - the death-credit rule;
    - the clear step (the 5010000 todo in the duty territory, with `atSeq`/`nextSeq`) and the post-result step (5020000);
    - the placement lookup (LGB files, world-evidence placement rows and project spawn files checked), the flow sheet values and an OPEN list.
  - **`register.json`** (a copy is in this folder) holds:
    - the 16 file entries;
    - `heldOrOpen` (783, 785) with body candidates and reasons;
    - `soloBattlesOpen` (8 EW quest battles);
    - `excluded` (ARR-genre 70057/70058/70127 content);
    - `stageConvention`.
  - **`check_e27_ew.py`** is the checker. `--selftest` runs 13 mutations, and `replay()` is the offline death-credit reference. **`test_e27_ew.py`** has 6 unittest cases, including a cross-credit test for the three quests that have two duties (69985, 70000 and 70284).
- Lane-only (not in the patch): `build_e27_ew.py` (the generator: local sources only, writes only to `--out`), `make_patch.py`, and `src/` (the checker and test sources).
- HOOKS: none. Data only.

## Switches
Everything is inert:
- `registered:false`, `enabled:false`, `completion.enabled:false` and `finalDeathBinding:null`;
- boss `placement.status:"OPEN"`.

The checker fails if any of these changes, or if an absolute path appears in the data. Nothing reads `duties/e27-ew`: DutyCatalog reads `duties/index.json`.

## One version (choice)
- **This folder supersedes Codex `work/codex/ew-base/duty-results`.** Do not apply its 18 cfc patches in parallel, for these reasons:
  - every one has `bosses: []` (xrev-曉月-a C1);
  - they embed private `D:\` paths (C3);
  - they target `proposals/ew-duties`, which would be a second rule set.
- **Codex's 18 clear steps agree.** I re-derived them here from `data/story/msq/quests`, and **all 18 match**: 783→69913 s3, 785→69931 s4, 802→69934 s2, 789→69945 s4, 787→69973 s2, 786→69985 s2, 790→69985 s4, 792→70000 s1, 796→70000 s3, 844→70065 s1, 869→70128 s4, 870→70133 s3, 896→70210 s3, 886→70213 s4, 822→70272 s7, 949→70278 s2, 823→70284 s1, 964→70284 s5.
  - For 69931 s4, the todo lists territories 958 and 969. Only 969 is accepted, the same as Codex.
- **Codex's other material stays clue data and is not adopted:** the observation clusters (which mix allies, 木人 541 and blank name 108), and the layout and coffer candidates.
- **xrev-曉月-a C1a was re-checked:**
  - 785 (two 阿尼瑪 rows) and 783 (three sisters) are confirmed ambiguous and held.
  - 823 杜蘭特 12590, 870 巴爾巴莉希亞 11398 and 796's extra 謳歌終結之物 bases are rank-0 bodies (MEASURED BNpcBase Column10). Each of these duties still has exactly one rank-2 body, so it is bound, and the extra bodies are listed as never crediting.
  - Base 9020 (ModelChara 480) is treated as a helper everywhere and is never used as identity evidence.
- **No other e27 lane delivers EW duty data.** x-ew-1..4 list `instance-duty` as a closed capability. xrev-曉月-a/b are reviews only.
- **Codex `expansion-handoff/duty-*` folders, grepped for the 18 ids:**
  - `duty-identity/candidates.md` lists the same (name, base) pairs for every bound boss, as candidates only: it selects no final boss and proves 0 spawn positions. It agrees with this folder.
  - `duty-stage-links/stages.md` gives 783 s3→4, 792 70000 s1→2, 796 s3→4, 823 70284 s1→2 and 964 s5→6. These equal `atSeq`/`nextSeq` here and support the stage convention.
  - `duty-objective-roles/matrix.md` maps 785 to 10285/13309 by exact objective text. **This folder keeps 785 held instead**, because a second rank-2 阿尼瑪 body (10288/13312) is observed and text alone cannot pick the terminal body. That is the conservative choice; a live death record decides it.

## Stage convention (integrator item)
- `clearSequence` is `[quest, atSeq]`. Credit is given only while the quest sequence equals `atSeq` (the 5010000 todo's `completesSeq` value). The quest then moves to `nextSeq`.
- This matches `src/Reimagined.Runs/DutyQuestResults.cs:21-39` (`Sequences.Contains(progress.Seq)`) and Codex's manifest. It also fits the data: the last todo carries 255 (SEQ_FINAL), and 70000/70065/70284 enter their duty at seq 1.
- The sibling lane c5-hw-duties `replay()` credits from `completesSeq - 1`, an off-by-one under this reading. That folder was not touched. The integrator should align it before either replay is used as a reference. This reading is INFERRED.

## Decisions (接 16 / 要改 1 / 先留 10)
| CFC | Duty (TC) | Quest → seq | Party / sync / ilvl req/sync | Final body (name / base, MC) | Decision |
|---|---|---|---|---|---|
| 802 | 佐狄亞克殲滅戰 | 69934 → 2 | 8, Lv84, 0/0 | 10456 佐狄亞克 / 12876 (MC 3163) | 接 (AkuTrack: only 2 rows) |
| 789 | 末日樹海萬相森國 | 69945 → 4 | 4, Lv86, 510/0 | 10719 斯伐婆奴 / 13291 (3137) | 接 |
| 787 | 創造環境極北造物院 | 69973 → 2 | 4, Lv88, 515/0 | 10399 赫密士 / 13450 (3194) | 接. BossMod has two D043Hermes records on base 13450, NameID 10399 and 10363 (also 赫密士). 10363 is never observed; which row spawns is OPEN, and 10363 never credits |
| 786 | 星海深幽尋因星晶鏡 | 69985 → 2 | 4, Lv90, 520/550 | 10293 邪執外道的亞蒙 / 13422 (3209) | 接 (AkuTrack: only 2 rows) |
| 790 | 海德林殲滅戰 | 69985 → 4 | 8, Lv90, 0/550 | 10453 海德林 / 13546 (3164) | 接 |
| 792 | 最終幻想末世終跡 | 70000 → 1 | 4, Lv90, 540/570 | 10316 拉啦 / 13511 (3136) | 接 (the objective text does not name the boss) |
| 796 | 終結之戰 | 70000 → 3 | 8, Lv90, 540/570 | 10448 謳歌終結之物 / 13555 (3191) | 接. Rank-0 bodies 13557 and 13558 carry the same name and never credit |
| 844 | 近東秘寶阿爾扎達爾海底遺跡群 | 70065 → 1 | 4, Lv90, 560/600 | 11238 門奴 / 14017 (3543) | 接 |
| 869 | 異界孤城特羅亞宮廷 | 70128 → 4 | 4, Lv90, 575/630 | 11372 斯卡米留尼 / 14789 (3588) | 接 |
| 870 | 巴爾巴莉希亞殲滅戰 | 70133 → 3 | 8, Lv90, 585/0 | 10298 巴爾巴莉希亞 / 14801 (3589) | 接. 11398 / 14802 (rank 0) never credits |
| 896 | 雪山奧窟冥魂石洞 | 70210 → 3 | 4, Lv90, 590/630 | 11995 凱納槽 / 15074 (3727) | 接 |
| 886 | 盧比坎特殲滅戰 | 70213 → 4 | 8, Lv90, 595/0 | 12054 盧比坎特 / 15086 (3729) | 接 |
| 822 | 間歇靈泉哈姆島 | 70272 → 7 | 4, Lv90, 605/0 | 12334 八足巨妖 / 16042 (3888) | 接 (AkuTrack: only 2 rows) |
| 949 | 高貝扎殲滅戰 | 70278 → 2 | 8, Lv90, 615/0 | 12365 高貝扎 / 16212 (3850) | 接 |
| 823 | 異界深淵月面地下溪谷 | 70284 → 1 | 4, Lv90, 620/0 | 12584 杜蘭特 / 16450 (3930) | 接. 12590 / 16409 and 16660 (rank 0) never credit |
| 964 | 澤羅姆斯殲滅戰 | 70284 → 5 | 8, Lv90, 625/0 | 12586 澤羅姆斯 / 16462 (3922) | 接 (AkuTrack: only 2 rows) |
| 785 | 魔導神門巴別塔 | 69931 → 4 | 4, Lv84, 505/0 | 10285 / 13309 (MC 3120, the BossMod record) vs 10288 / 13312 (MC 3252), both 阿尼瑪 at rank 2 | 先留: the terminal body is unknown |
| 783 | 異形樓閣佐特塔 | 69913 → 3 | 4, Lv82, 500/0 | three rank-2 bodies: 拉格 13299, 多格 13298, 馬格 13297 (also the three D013MagusSisters actors in `prior_bossmod_actor_candidates`) | 先留: the clear may need the whole group. BossMod NameID 10265 梅加斯三姐妹 is never observed. The objective text row spells it 梅格斯三姐妹. Both are kept verbatim |
| 812 / 793 / 795 / 804 / 798 / 874 / 910 / 960 | 踏破風雪 / 無盡寒夜 / 上一任阿謝姆的教導 / 擴散的末日 / 曉月之終途 / 失傳的力量 / 未料想過的交易 / 那雙眼中映出的是 | 69919 / 69930 / 69968 / 69975 / 70000 / 70130 / 70209 / 70288 (QUESTBATTLE0 = IC 5051 / 5045 / 5046 / 5049 / 5047 / 5062 / 5065 / 5067) | 1 player, scripted | none | 先留 (8): these need the solo scripted-battle capability, not the party duty path |
| Codex duty-results set | | | | `bosses: []` | 要改: superseded by this folder; do not apply |

The excluded rows are not counted:
- CFC 16 and 830 (quest 70058) already have duty files at `duties/cfc-16.json` and `cfc-830.json`, and both name 70058.
- Quest battles 865, 867 and 885 belong to quests 70057, 70058 and 70127, which are JournalGenre 新生艾奧傑亞/第七星曆 with Expansion 0. All of these belong to the ARR lane.

## Evidence labels
- **MEASURED** (read this session):
  - ContentFinderCondition facts through `data/original-client/catalogue/duties.json`: name, territory, party, level, sync, ilvl and DawnContent row (all 11 dungeons have one; of the 7 trials only 790 has one, and 802, 796, 870, 886, 949 and 964 have none).
  - InstanceContent Column47 = CFC for all 18 rows plus the 8 quest battles.
  - **Column38 = 0 for all 18**: no sheet link to a boss.
  - InstanceContentTextData objective rows: 27105, 30505, 30205, 30305, 30105, 32805, 33905, 35226, 36605 and 37805.
  - BNpcName Column0 for every id. BNpcBase Column3 and Column10 for every base.
  - Quest todos in `data/story/msq/quests/*.json`.
  - **Placement lookup:** for each of the 18 territories, the 6 LGB files under the TerritoryType Column1 level folder (listed by `nj4h96:index/assets.sqlite` table `scenes`) hold **no instance whose baseId is the final base**, for any instance type. Types 83, 87 and 90 are undecoded. The files and the type histogram are listed per duty in `boss.placement.lookup`.
  - `world_evidence.sqlite` `tw_client_placement_references` has rows only for 823 (13) and 896 (1). None of them is a final base: they are Level type-9 rows for other bases, such as 16337 and 16314.
  - `data/original-client/spawns/` has no file for any of the 18 territories.
  - How the boss is spawned (director or otherwise) is OPEN; this is not a claim about client behaviour.
  - **Unlock:** `unlockQuest` is null and `questsUnlockingViaReward` is empty for all 18 (catalogue). The MSQ entry quest being the unlock is INFERRED.
- **Reference tier** (`world_evidence.sqlite`): BossMod modules (NameID and record base), Lodestone boss sections, `boss_aggro_distances`.
- **Community observation tier:** AkuTrack (nid, base) counts per territory, collected on Global servers, `_TW_7_3_verified:false`. These are wandering samples and never placements.
- **INFERRED:**
  - "final boss" for every bound body (there is no death record);
  - the stage convention above;
  - role order;
  - that each duty is entered through its MSQ INSTANCEDUNGEON step;
  - the column meanings of the flow values;
  - that DawnContent means Duty Support;
  - that mid bosses are the rank-6 bodies.
- **OPEN** (every duty):
  - the death → clear trigger;
  - the boss spawn (no anchor found in the sources above) and the arrival PopRange;
  - the chest, clear image and sound, exit and return reward;
  - the Duty Finder unlock and the item-level gate;
  - the Duty Support member roster;
  - the companion roster for trials that have no DawnContent row.

## What I ran
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_e27_ew.py --repo D:/Download/remake --out <scratch>/stage/data/original-client/duties/e27-ew` → 16 files, 2 held/open, 8 solo.
- In scratch with `E27_REPO` set:
  - `check_e27_ew.py --selftest` → 16 files, 0 issues, 13/13 mutations detected;
  - with the sheets absent → 0 issues, 11/11;
  - `test_e27_ew.py` → 6/6 OK.
- `make_patch.py` → 19 files. `git apply --check work/e27/lanes/c5-ew-duties/c5-ew-duties.patch` from the repo root → OK.
- I applied the patch to a scratch `git archive HEAD` copy (catalogue, `data/story/msq/quests`, `tools/job_audit`) and ran the in-place test and checker with no env vars → 6/6 OK, 0 issues, 13/13.
- Not run:
  - `tools/job_audit/check_enemy_names.py`: it reads `config/dungeons` and `state/conversion-cache/territories/*/spawns` (MEASURED, lines 65 and 96), not `duties/`. This checker applies the same verbatim-name rule;
  - any .NET build (no code is added);
  - the game, any server, `run-suites.sh`.

## Shortest live measurements
1. For each duty, one run that records the final actor's death (BNpcName, BNpcBase, spawn id) and the quest stage change. Start with:
   - 785: which 阿尼瑪 body dies last;
   - 783: one sister or all three;
   - 787: which name row, 10399 or 10363;
   - 796: 13555 against 13557 and 13558.

   A single record moves a duty from 先留 to 接, or confirms a 接.
2. The stage value at the 5010000 todo in one duty (for example 792 at 70000 seq 1). This confirms the stage convention.
3. The arrival position and the exit, chest and return sequence of one bound dungeon (844). This needs the duty capability on the local server.

## Owner decisions (conservative default taken)
- **8-player trials without a DawnContent row (802, 796, 870, 886, 949, 964):** companions default to generic recruited AI by role. The roster is not authored.
- **Item-level requirement and sync:** recorded, not enforced.
- **AkuTrack:** used only to corroborate a body; nothing is registered on it alone.
- **Solo quest battles:** stay closed until a quest-battle lane owns them.
