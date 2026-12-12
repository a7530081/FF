# Lane duty2x-b STATUS (2026-12-12)

Scope: 2.4-2.5 dungeons and the 2.x main-story solo/8-player duties that no other duty lane owns.
Nothing in the main tree was touched. Only `work/e27/lanes/duty2x-b/` exists (this file + `duty2x-b.patch`).

## Patch
`duty2x-b.patch`: 11 NEW files, `git apply --check` from the repo root passes. Applied to an empty scratch repo: 8 tests OK, checker 0 issues.
- `data/original-client/duties/e27-2x-b/{26,28,29,30,865,867,885}.json` + `register.json`
- `tools/e27/duty2x_b/build_duty2x_b.py` (regenerates the data from the TC sheets, `quests-index.json` and the evidence pack, read-only)
- `tools/e27/duty2x_b/check_duty2x_b.py` (re-reads CFC / InstanceContent / ContentMemberType / InstanceContentTextData / BNpcName / BNpcBase; `--no-sheets` = structure only)
- `tests/E27Duty2xB/test_duty2x_b.py` (8 tests: clean data, clean sheets, 6 negatives)

## Switches
All inert. Every file: `registered:false`, `completion.status:"OPEN"`, `finalDeathBinding:null`, `registrable:false`. Nothing reads the folder. `tools/job_audit/check_enemy_names.py` does not read it either (same as duty-1); this checker applies the same rule (displayed name == BNpcName Column0, verbatim, including its internal space).

## Selection and overlap
| CFC | TC name | kind | patch | owner |
|---|---|---|---|---|
| 26 | 甦醒遺跡喀恩埋沒聖堂 | dungeon (t367) | 2.4 INFERRED | this lane |
| 28 | 逆轉要害沙斯塔夏溶洞 | dungeon (t387) | 2.4 INFERRED | this lane |
| 29 | 邪念妖地無限城古堡 | dungeon (t189) | 2.5 INFERRED | this lane |
| 30 | 武裝聖域放浪神古神殿 | dungeon (t188) | 2.5 INFERRED | this lane |
| 865 / 867 | 里塔提恩強攻戰 / 拉哈布雷亞討伐戰 | solo IC (t1049/t1052) | 2.0 end | this lane (quests 70057 / 70058) |
| 885 | 皇都伊修加爾德保衛戰 | solo IC (t1068) | 2.55 | this lane (quest 70127) |
| 27, 32 | 披雪大冰壁, 密約之塔 | dungeon | 2.4 / 2.5 | duty-2 lane (not duplicated) |
| 79, 59/60/61, 84 | trials | 8-player | 2.4-2.5 | duty-3 lane |
| 830, 72, 77, 16 | | | | duty-2; 15 duty-1 |
Not taken: 74/75 (奇美拉/海德拉), 76, 81, 82, 85 (8-player but not main story, not dungeons); QuestBattle sheet rows such as QB101 (already `data/original-client/quest-battles/101.json`, other lanes).
The patch numbers are INFERRED: no local sheet has a patch column. Basis: item-level tiers in CFC (80 for 26/27/28, 90 for 29/30/32), CFC row order, and the unlock quests all sit behind 70058 (side quests 65630/65632/65966/65967, categories 摩杜納支線任務). Treat "2.4/2.5" as unverified; the data itself does not depend on it.

## Result
Counts: 7 duties written (registration facts resolved for all 7); 12 of 13 dungeon boss objectives bound to a BNpcName row (the 13th, 29 夜魔人, has two rows); 0 of 7 clear triggers, 0 of 13 boss bases for 7.3 resolved.

MEASURED (sheet row / file):
- CFC rows 26/28/29/30/865/867/885: name (Column0), territory (53), InstanceContent link (54; IC Column47 links back), member type (61 -> ContentMemberType Column3 = 4 for the dungeons, 1 for the solo rows), level 50/50 (66/67), ilvl 80/80/90/90 (55; 56 = 0) and 110 for 885 (56), IC time limit 90 min (dungeons) / 60 (885), win BGM 18 (Column46).
- Unlock quest per dungeon from `data/story/quests-index.json` (decoded quest script): 65632 聖堂中的陷阱 -> IC 26 (+9); 65630 禍起沙斯塔夏 -> IC 28; 65966 古堡凶影 -> IC 29 (+14); 65967 血染古神殿 -> IC 30 (+10). All have previous quest 70058. 885 <- 70127 (QB param 5063), 865 <- 70057 (5060), 867 <- 70058 (5061).
- Native kill-objective list (InstanceContentTextData between IC Column39..Column40) = clear sequence, bound to BNpcName by text equality:
  - 26: 3065 受損的審判化身, 3071 仙人掌怪女皇, final 3075 審理神代言者.
  - 28: 3014 棘刺殼蝦, 3015 麥迪森原船長, 3013 荷爾修緹姆大副, final 2904 克拉肯.
  - 29: 3272 安可哈格, 夜魔人 (two rows 3274 and 3275: OPEN, 3274 is the community BossMod NameID), final 3280 弗迪亞.
  - 30: 3091 折角騎士 寇黑加, 3093 濕皮妖師 佐爾加, final 3095 光鱗兄弟 莫拉加加 (3097 莫拉加加的祭器 is a different row, not bound).
  Note: the sheet name has a space ("折角騎士 寇黑加") that the objective text omits; displayName in the data is the sheet text verbatim.
- Quest objective location rows (TW_QUEST_OBJECTIVE_LOCATION) inside each territory: the clear is the todo slot 2 -> sequence 3 of the unlock quest (slot/sequence meaning INFERRED).

INFERRED:
- Row binding by unique text: 26, 28, 30 all bosses; 29 two of three.
- 28 final boss placement: Sapphire 3.3 legacy row LVD_BOSS_03 (instance 4888166, base 2738, name column 0) lies 8.33 units from the TW quest objective location of 65630 (-314.553, 5.519, 319.737). Legacy tier only; the legacy base id is not valid for 7.3 (renumbering found by duty-1).
- BossMod base candidates (REFERENCE only): 3014 -> base 3258, 3015 -> base 3259, 3274 -> base 3426.
- Party for the dungeons 1/1/1/1 (role column order inferred, as in cfc-4.json). The missing members are filled by recruited AI companions (project amendment); no data is needed for that here.

OPEN (no source found; content stays closed):
- Final-boss death -> clear trigger for every duty (no ContentDirector script or capture locally). Checked: IC/CFC columns, ContentTodo-like texts, BossMod modules (only 28/29 have them), cactbot zone rows (no trigger), ACT-log index (no session for 367/387/189/188).
- BNpcBase for 7.3 of every boss; no native BattleNPC placement (Codex native-audit, not rescanned). 26 and 30 have no BossMod module and no legacy boss group (26: only LVD_BNPC_01-03; 30: no sapphire rows; 188 has 15 tw_client_placement_references with bases 249/250/251, ranks 0 and no name, not bosses).
- Entry position/PopRange, chest tables, exit flow, return reward, clear banner.
- 29: which of 3274/3275 the encounter uses; 28: whether 荷爾修緹姆大副 is a separate boss fight (Lodestone lists Karlabos, Captain Madison, Kraken only).
- 865/867/885: enemies, win/lose condition, allies, entry interaction (msq-c: 885 has no aligned entry interaction; 865/867 only at order-dp). No QuestBattle sheet row exists for them.
- Patch number (inferred only).

## What was run
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8` with `REMAKE_ROOT` = repo: build script (7 duty files), checker (0 issues), tests (8 OK) in a scratch copy; same after `git apply` of the patch in an empty scratch repo.
- `git apply --check work/e27/lanes/duty2x-b/duty2x-b.patch` from the repo root: passes.
- Not run: any .NET build, game, server, run-suites; `check_enemy_names.py` itself. Nothing was checked in the client.
- Read-only sources used: TC sheets under named_tables/exd, `data/story/quests-index.json`, `data/original-client/quest-battles/101.json` (only to confirm overlap), evidence-pack sqlite (mode=ro), duty-1/2/3 and msq2x STATUS files.

## Shortest live measurement for the top open item
Enter 28 (or 26) with a test grant of 70058 and the unlock quest, record in one session: final actor Name/Base/spawn id at the moment of death, the quest step change of 65630 (slot 2 -> sequence 3), and whether the clear banner/chest appear without further input. Then repeat for 29 (record whether 3274 or 3275 dies).
