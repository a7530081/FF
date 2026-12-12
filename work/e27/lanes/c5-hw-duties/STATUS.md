# c5-hw-duties lane (2026-12-12): 蒼天 Heavensward MSQ duties and trials

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing in the main tree was written, and no git write was made.

## Delivery
- `c5-hw-duties.patch`: 12 NEW files under `data/original-client/duties/e27-hw/`. It touches no existing file. `git apply --check` from the repo root: **OK** (writes nothing).
  - `cfc-{37,39,34,31,38,90,171,182,219}.json`: 9 duties with a bound final-boss candidate. Each file holds the facts below.
    - Party size and roles, the companion rule, the Duty Support row.
    - Level, level sync, item-level requirement and sync, time limit.
    - The MSQ entry quest with its previous quests.
    - Final body (BNpcName + BNpcBase + ModelChara + rank), with name sources listed. Helper bodies with boss names, mid bosses and other rank-2 bodies are kept apart.
    - Death-credit rule.
    - Clear sequence (5010000 step in the duty territory) and post-result step (5020000).
    - Flow sheet values and an OPEN list.
  - `register.json` (copy in this folder) holds:
    - the 9 file entries;
    - `heldOrOpen` (86, 169, 88, 141), each with body candidates and the reason;
    - `soloBattlesOpen` (167, 194, 222);
    - `excluded` (CFC 60);
    - `crossExpansionCredit` (CFC 60 for 67881, seq 8).
  - `check_e27_hw.py` is the checker. `--selftest` runs mutations, and `replay()` is the offline death-credit reference. `test_e27_hw.py` holds 6 unittest cases.
- Lane-only (not in the patch): `build_e27_hw.py` (generator: local sources only, writes only to `--out`) and `make_patch.py`.
- HOOKS: none. Data only.

## Switches
Everything is inert:
- `registered:false`, `enabled:false`, `completion.enabled:false`, `finalDeathBinding:null`, boss `placement.status:"OPEN"`.
- The checker fails if any of these changes.
- Nothing reads `duties/e27-hw` (DutyCatalog reads `duties/index.json`). To turn a duty on, the integrator would add it to the index after a live death record.

## One version (choice)
- **This folder supersedes Codex `work/codex/hw-base/03-duty-results` + `duty-candidates`.** Do not apply those cfc patches in parallel:
  - every one has `bosses: []` (xrev-蒼天-a C1);
  - they embed private `D:\` paths (C8);
  - they target `proposals/hw-duties`, a second rule set.
- Codex's 14 clear steps were re-derived here from `data/story/msq/quests` and **all 14 agree**: 86→67152 s3, 37→67153 s3, 39→67170 s2, 34→67176 s3, 88→67183 s4, 31→67196 s4, 38→67205 s3, 90→67205 s5, 141→67768 s3, 171→67780 s5, 169→67781 s2, 182→67878 s3, 60→67881 s8, 219→67890 s6.
- Codex's layout, coffer, exit and entrance candidates stay clue data and are not adopted.
- xrev-蒼天-a C2/C3 boss suggestions were re-checked and mostly confirmed. Exceptions:
  - CFC 90 is bound here, because 4211 is the only rank-2 body.
  - CFC 86 and 169 stay held: several rank-2 bases.
  - CFC 88 stays open, because its BossMod base 3832 is never observed.
- No other e27 lane covers HW duties. The x-hw-* lanes are quest slices that list "instance-duty" as a closed capability.

## Decisions (接 9 / 要改 2 / 先留 7)
| CFC | Duty (TC) | Quest → seq | Party / sync / ilvl | Final body | Decision |
|---|---|---|---|---|---|
| 37 | 天山絕頂索姆阿爾靈峰 | 67153 → 3 | 4, Lv54, iL105/– | 3798 刁曼 / base 3734 (MC 977, rank 2) | 接 |
| 39 | 邪龍王座龍巢神殿 | 67170 → 2 | 4, Lv56, iL110/– | 3458 尼德霍格 / 14794 (MC 338) | 接 |
| 34 | 聖教中樞伊修加爾德教皇廳 | 67176 → 3 | 4, Lv58, iL115/– | 3642 聖騎士沙里貝爾 / 4182 (MC 1250) | 接 (4142 殘忍無情 沙里貝爾 on the same base: OPEN, never credits) |
| 31 | 學識寶庫迦巴勒幻想圖書館 | 67196 → 4 | 4, Lv60, iL120/150 | 3930 永世珍本 / 3716 (MC 925) | 接 |
| 38 | 蒼天聖戰 魔科學研究所 | 67205 → 3 | 4, Lv60, iL142/180 | 3823 至尊無影 / 15783 (MC 1047) | 接 |
| 90 | 圓桌騎士殲滅戰 | 67205 → 5 | 8, Lv60, iL142/– | 3632 騎神托爾丹 / 4211 (MC 1067) | 接 (no sheet link; BossMod + aggro + Lodestone + only rank-2 body) |
| 171 | 天龍宮殿憶罪宮 | 67780 → 5 | 4, Lv60, iL200/– | 4954 赫拉斯瓦爾格 / 15639 (MC 3800) | 接 |
| 182 | 險峻峽谷塞爾法特爾溪谷 | 67878 → 3 | 4, Lv60, iL210/– | 5272 晴天霹靂 托佐爾・法托特爾 / 6050 (MC 1582) | 接 (1644 迦樓羅 / 6052, rank 2, kept apart, never credits) |
| 219 | 堅牢鐵壁巴埃薩長城 | 67890 → 6 | 4, Lv60, iL230/– | 5564 鐵面公卿 伊爾伯德 / 6461 (MC 1804) | 接 |
| 86 | 真 羅波那殲滅戰 | 67152 → 3 | 8, Lv54 | name 3660 羅波那; bases 3764 / 4609 (MC 976) / 4917 (MC 1087), all rank 2 | 先留: terminal body unknown |
| 169 | 尼德霍格征龍戰 | 67781 → 2 | 8, Lv60, iL205 | name 3458; bases 5855 / 5856 (rank 2, two phases per text 12605) | 先留 |
| 88 | 真 俾斯麥殲滅戰 | 67183 → 4 | 8, Lv58 | 3649 only on helper 3833; rank-2 bodies seen: 3657 俾斯麥的核心 / 4424, 3656 角質甲殼 / 4423 | 先留: which death clears it is unknown |
| 141 | 星海空間顛倒塔 | 67768 → 3 | 4, Lv60, iL180 | 4813 卡爾克布莉娜 / 5378 vs 4811 卡爾克 / 5379, 4812 布莉娜 / 5380; BossMod gives both 5378 and 5379 | 先留 |
| 167 / 194 / 222 | 四國聯合軍演 / 糾纏不清的宿命 / 加爾提諾平原遭遇戰 | 67775 / 67885 / 67894 (QUESTBATTLE0 = IC 5001/5003/5004) | 1 player, Lv sync 60, scripted allies | none (IC Column38 4739 勞班 / 3818 雷古拉 are allies) | 先留: needs the solo scripted-battle capability, not the party duty path |
| 60 (ARR) | 真 泰坦殲滅戰 for 67881 呼喚土神之聲 → 8 | | | defined in duties/cfc-60.json | 要改: the registry is keyed by CFC alone (DutyQuestResults, xrev C10). The integrator must key it by (cfc, quest) before the HW credit can coexist with ARR 65899. No second file here |
| Codex 03-duty-results set | | | | `bosses: []` | 要改: superseded by this folder; do not apply |

## Evidence labels
- **MEASURED** (read this session):
  - ContentFinderCondition facts through `data/original-client/catalogue/duties.json`: name, territory, party, level, sync, ilvl, DawnContent row.
  - InstanceContent Column47 = CFC; Column38 = 3798/3458/3642/3930/3823/4954/5272/5564 for the dungeons and 0 for trials 86/88/90/169/141. Column44 time; Column45/46 BGM/win BGM.
  - InstanceContentTextData objective rows: 8702 打倒刁曼, 8202 打倒沙里貝爾, 7702 打倒永世珍本, 8604 打倒至尊無影, 12402 打倒赫拉斯瓦爾格.
  - BNpcName Column0 for every listed id. BNpcBase Column3/Column10 for every listed base.
  - Quest todos (5010000/5020000) in `data/story/msq/quests/*.json`.
- **Reference tier** (`world_evidence.sqlite`): BossMod modules (NameID and record base), Lodestone boss sections, boss_aggro_distances.
- **Community observation tier**: AkuTrack `battle_npc_observations.jsonl.gz` (nid, base) counts per territory. These are Global-collected, `_TW_7_3_verified:false`, wandering samples and never placements.
- **INFERRED**: "final boss" for every bound body (no death record); role order; that the duty is entered through the MSQ INSTANCEDUNGEON step; the linear stage rule in `replay()`; column meanings of the flow values; DawnContent = Duty Support.
- **OPEN** (every duty):
  - the death → clear trigger;
  - boss spawn placement and arrival PopRange;
  - chest, clear image and sound, exit and return reward;
  - Duty Finder unlock (CFC.UnlockQuest is empty, and no quest reward unlocks these duties);
  - item-level gate behaviour;
  - Duty Support member roster (member list not in the rows read);
  - companion roster for the 8-player trials (no DawnContent row).

## What I ran
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_e27_hw.py --repo D:/Download/remake --out <scratch>` → 9 files, 4 held/open, 3 solo.
- In scratch, with `E27_REPO` set: `check_e27_hw.py --selftest` → 9 files, 0 issues, 10/10 mutations detected. With the sheets absent → 0 issues, 8/8. `test_e27_hw.py` → 6/6 OK.
- `git apply --check c5-hw-duties.patch` from the repo root → OK.
- Applied the patch to a scratch `git archive HEAD` copy holding catalogue, `data/story/msq/quests` and `tools/job_audit`, then ran the in-place test and checker with no env vars → 6/6 OK, 0 issues, 10/10.
- Not run:
  - `tools/job_audit/check_enemy_names.py`: it does not scan `duties/`, and this checker does the same name rule.
  - Any .NET build: no code is added.
  - The game, any server, `run-suites.sh`.

## Shortest live measurements
1. For each duty, in one run: the final actor's death record (BNpcName, BNpcBase, spawn id) and the quest stage change. Start with 88 (core vs Bismarck), 141 (Calca/Brina/Calcabrina), 86 (3764/4609/4917) and 169 (5855/5856). A single record moves a duty from 先留 to 接, or confirms 接.
2. The arrival position (PopRange) and the exit, chest and return sequence of one bound dungeon (37). This needs the duty capability on the local server first.
3. 34: the nameplate text of the final boss (3642 聖騎士沙里貝爾 or 4142 殘忍無情 沙里貝爾).

## Owner decisions (conservative default taken)
- Companions for the 8-player trials, which have no DawnContent row: generic recruited AI by role (2 tanks, 2 healers, 2 melee, 2 ranged minus the player). The roster is not authored.
- Item-level requirement and sync: recorded, not enforced, until the owner decides whether a solo player with AI companions should be gated.
- AkuTrack (Global-collected) is used only to corroborate a base. Nothing is registered on it.
- The 7.x reworked territories (1064 to 1114, `_re`) are used, as named by the 7.3 CFC rows. The original 3.0 layouts are not targeted.
- Solo scripted battles 167/194/222 stay closed until a quest-battle lane owns them.
