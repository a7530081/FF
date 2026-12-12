# c5-dt-duties lane (2026-12-12): 黃金遺產 Dawntrail MSQ duties and trials

Engineering data only. Nothing was played in the original client. No game, server or listener was started. Nothing in the main tree was written, and no git write was made. HEAD at the end: `883b2545`. `git apply --check` was rerun there: OK.

## Delivery
- **`c5-dt-duties.patch`** adds 14 new files under `data/original-client/duties/e27-dt/` and touches no existing file (`git apply --numstat`: 14 files, +6136 / -0). `git apply --check` from the repo root: **OK** (writes nothing).
  - **`cfc-{826,824,829,825,827,1008,1027,1028,832,1030,1061}.json`**: 11 duties with a bound final-boss candidate. Each file holds:
    - party size, the companion rule and the Duty Support row with member names;
    - level, level sync, item level and its sync, time limit;
    - the MSQ entry quest with its previous quests;
    - the objective text run;
    - the final body (BNpcName, BNpcBase, ModelChara, rank) and its name sources;
    - helper, mid-boss and other same-name bodies, kept apart and never credited;
    - the death-credit rule;
    - the arena anchor: exit EObj, nearest Treasure, the FaithLayout group, the objects in Bnpc layers and the LGB instance types;
    - the clear step (5010000 in the duty territory, with `acceptedAtSeq` and `advancesToSeq`) and the post-result step (5020000);
    - the flow values and an OPEN list.
  - **`register.json`** (a copy is in this folder) holds the 11 entries, `heldOrOpen` (831, 995, 984) with body candidates and reasons, and `soloBattlesOpen` (5 quest battles). `crossExpansionCredit` is empty: no DT MSQ quest names another expansion's duty (asserted).
  - **`check_e27_dt.py`** is the checker; `--selftest` runs mutations and `replay()` is the offline death-credit reference. **`test_e27_dt.py`** has 12 unittest cases.
- **Lane-only files** (not in the patch): `build_e27_dt.py` (generator; reads local sources only and writes only to `--out`) and `make_patch.py`.
- **HOOKS:** none. Data only.

## Switches
Everything is inert:
- `registered:false`, `enabled:false`, `completion.enabled:false`, `finalDeathBinding:null`, boss `placement.status:"OPEN"`.
- The checker fails if any of these changes.
- Nothing reads `duties/e27-dt` (DutyCatalog reads `duties/index.json`). To turn a duty on, the integrator adds it to the index after a live death record.

## One version (choice)
- **This folder supersedes Codex `work/codex/dt-base/duty-results`.** Do not apply its 14 `cfc-*.patch` in parallel:
  - all of them have `bosses: []` (xrev-黃金-a B1, xrev-黃金-b C1);
  - 6 carry a null `entrance.marker` that the loader throws on (xrev-b C2);
  - they embed private `D:\` paths (C2/C11);
  - they target `proposals/dt-duties`, which would be a second rule set.
- **Format.** Same format and rule as c5-hw-duties and c5-sb-duties: the builder, checker and tests are derived from them.
  - `arenaAnchor` comes from c5-sb-duties. HW and ShB (`build_e27_shb.py`) do not have it yet; it is an additive key.
  - The lanes were re-listed: no other e27 lane writes `duties/e27-dt` or binds these 14 CFCs. The `e27-dt-*` hits elsewhere are c5-dt-currents and c5-dt-jobs, which cover other topics.
  - The x-dt-1/2/3 STATUS files were read: all three list instance-duty as a closed capability (x-dt-2: 70445, 70462; x-dt-3: 70481, 70495, 70782, 70840, 70907).
- **Clear stages.** Codex's 14 stages were re-derived from `data/story/msq/quests` and **all 14 agree** with `completesSeq`: 826→70415 s3, 824→70427 s1, 832→70430 s4, 829→70445 s5, 831→70462 s3, 825→70481 s2, 995→70481 s4, 827→70495 s2, 984→70495 s4, 1008→70782 s4, 1027→70840 s2, 1030→70840 s4, 1028→70907 s2, 1061→70907 s4.
  - **Stage semantics (MEASURED).** `completesSeq` is the sequence in which the todo is active. In `objectives.sequences` of 70427, the 5010000 listener of todo 0 sits in seq 1 and 5020000 sits in seq 2. Every DT clear step was checked the same way.
  - The clear is therefore accepted while the quest is **at** `completesSeq`, and it moves the quest to the next todo's seq (`advancesToSeq`, for example 70427 1→2). This is Codex's "N->N+1" notation, and it is how `DutyQuestResults.cs` reads `clearSequence` (it accepts when `progress.Seq` is in `clearSequence`).
  - `replay()` here implements exactly that.
  - **要改 for the integrator:** the `replay()` in c5-hw-duties and c5-sb-duties credits from `completesSeq-1` to `completesSeq`, one stage early. Their `clearSequence` numbers are right, but their offline reference and tests are off by one. I did not edit their folders.
- **Codex's other candidates** (layout, coffer, exit, entrance) stay clue data. The planmap paths Codex cites were re-opened and checked against TerritoryType (14/14 match).
- **xrev-黃金-a/b boss suggestions** were re-checked:
  - B1's candidate names are confirmed against the sheets.
  - B2: 995 has two `佐拉加` name rows, so it is held.
  - B3: base 9020 (ModelChara 480) is treated as a helper and never credits.
  - B4: ally row 12739 is listed and never credits.
  - B5: name 108 is never used.
  - C4: the quest-battle territories match the CFC rows.

## Decisions (接 11 / 要改 2 / 先留 8)
| CFC | Duty (TC) | Quest → seq | Party / sync / ilvl | Final body | Decision |
|---|---|---|---|---|---|
| 826 | 叢林激流生息河岸 | 70415 → 3 | 4, Lv91/92, iL630/– | 12711 亞巴頓 / 16741 (MC 3952) | 接. 16825 has the same name and MC at rank 0 and never credits |
| 824 | 通天絕壁沃克佐莫山 | 70427 → 1 | 4, Lv93/94, iL635/– | 12705 固伏魯 / 16735 (MC 4084) | 接 |
| 829 | 神聖禁地深空天坑 | 70445 → 5 | 4, Lv95/96, iL640/– | 12728 錘顱巨兵 / 16839 (MC 4085) | 接 |
| 825 | 魂魄工廠創生設施 | 70481 → 2 | 4, Lv99/100, iL650/680 | 12695 實驗體安波羅修 / 16765 (MC 4095) | 接. Stray BossMod Un1Ultima and Aerostat modules are excluded |
| 827 | 記憶幻想亞歷山德里亞 | 70495 → 2 | 4, Lv100, iL670/700 | 12729 清除者 / 16846 (MC 4006) | 接 |
| 1008 | 廢棄據點玉韋亞瓦塔實驗站 | 70782 → 4 | 4, Lv100, iL690/730 | 13610 魯尼皮亞提 / 17996 (MC 4312) | 接 |
| 1027 | 王城遺跡永護塔底 | 70840 → 2 | 4, Lv100, iL705/– | 13749 靈變柱 / 18318 (MC 4423) | 接 |
| 1028 | 永久幽界中央終端 | 70907 → 2 | 4, Lv100, iL720/– | 13974 某些人的記憶 / 18622 (MC 4526) | 接 |
| 832 | 艷翼蛇鳥殲滅戰 | 70430 → 4 | 8, Lv93/94 | 12854 艷翼蛇鳥 / 16661 (MC 3999) | 接 (no sheet link). Same-name 16761 and 16762 use the MC 2751 part model and never credit |
| 1030 | 澤蓮尼亞殲滅戰 | 70840 → 4 | 8, Lv100, iL715/– | 13861 澤蓮尼亞 / 18371 (MC 4411) | 接 (no sheet link). It is the only non-helper body with this name |
| 1061 | 永恆黑暗殲滅戰 | 70907 → 4 | 8, Lv100, iL725/– | 14093 `永恆黑暗 ` (trailing space, verbatim) / 18544 (MC 4497) | 接 (no sheet link). 18757 (MC 526, shared with blank-name 108) and 18865 (MC 2751) never credit |
| 831 | 前哨基地先鋒營 | 70462 → 3 | 4, Lv97/98, iL645 | name 12752 `蟒蛇將 詹德`; rank-2 bases 16670 (MC 3506) and 16826 (MC 4219) | 先留: two rank-2 bodies, terminal body unknown |
| 995 | 佐拉加殲滅戰 | 70481 → 4 | 8, Lv99/100, iLsync 680 | 12881 / 17065 (MC 3605) vs 12882 / 17076 (MC 4029); both read 佐拉加 | 先留: two name rows. BossMod "P2" points to 12882 but is reference tier only |
| 984 | 永恆女王殲滅戰 | 70495 → 4 | 8, Lv100, iL670/700 | 13029; rank-2 16832 (4 rows) vs rank-0 16833 (39), 16834 (14), 16836 (41), each with its own model | 先留. This is stricter than SB 247: the same-name bodies with their own models are seen far more often |
| 828 / 983 / 982 / 998 / 1009 | 一位國王，一位父親 / 為守護笑容而戰 / 友之試煉 / 守護者還是毀滅者 / 王的家人 | 70419 / 70438 / 70444 / 70478 / 70785 (QUESTBATTLE0 = 5068 / 5070 / 5069 / 5075 / 5081) | 1 player; territories 1210 / 1211 / 1212 / 1213 / 1244 | none | 先留: these need the solo scripted-battle capability, not the party duty path |
| Codex duty-results set | | | | `bosses: []` | 要改: superseded by this folder; do not apply |
| c5-hw-duties / c5-sb-duties `replay()` | | | | | 要改: off by one stage (see One version). Lane owners or the integrator should fix it; not edited here |

Counting: 11 bound duties (接), 8 held (3 duties + 5 solo battles; 先留), 2 要改 (the superseded Codex set and the HW/SB replay offset).

**Binding rule.** A duty is bound when:
- at least 2 local sources name the boss;
- exactly one non-helper rank-2 body carries that name; and
- every other same-name non-helper body wears a ModelChara that an unrelated BNpcName also wears (a shared part or placeholder model).

Model test (MEASURED over all AkuTrack rows):
- **Held under the rule:** 984's MC 4157, 4156 and 4145 are worn only by 永恆女王.
- **Not blocking:** 1061's 18757 (MC 526) is shared with blank-name 108 in 1153, 1154 and 1176. MC 2751 is shared with 右翼, 左翼, 腿部, 牢固的魔法障壁 and others.
- **Never-credit:** 826's 16825 shares MC 3952 with the final body itself (2 rows) and is listed as never-credit.

## Evidence labels
- **MEASURED** (read this session):
  - **CFC facts** via `data/original-client/catalogue/duties.json`: name, territory, party, level, sync, ilvl, DawnContent rows. The Duty Support member names were re-read from ENpcResident Column0, and all are equal.
  - **InstanceContent**: Column47 = CFC on all 14 rows. **Column38 = 0 on all 14 rows** (dungeons too, unlike HW). Column39/40 is the text range; Column44 is the time limit.
  - **InstanceContentTextData objective runs**, ending in 38105 打倒固伏魯, 38206 打倒實驗體安波羅修, 38405 打倒亞巴頓, 38605 打倒錘顱巨兵, 38705 打倒清除者, 38805 打倒蟒蛇將詹德, 40905 打倒魯尼皮亞提, 42119 打倒靈變柱 and 42608 打倒某些人的記憶. Battle talk after the run (827: 38745, 38753) is excluded.
  - **BNpcName Column0 and BNpcBase Column3/Column10** for every listed id.
  - **Quest todos** (5010000/5020000) in `data/story/msq/quests/*.json`.
  - **Planmap LGBs** (`nj4h96:scenes/lgb/ex5/0205xx/...`): `source` equals the TerritoryType path for 14/14. Every `*Bnpc*` layer has 0 BattleNpc instances. Each LGB has one 退出點 EObj (2000139), which is within 30 of the boss sample in all 14. The pack's LGB export has no BattleNPC instance type anywhere (types seen across 3000 pack LGBs: BG, Light, SharedGroup, EventNPC, …), so the empty Bnpc layers say nothing about boss placement. The Bnpc layers hold only unnamed ENpcs: 824 `LVD_Boss3_Bnpc` 1048237, at distance 0.0 from the AkuTrack 固伏魯 sample, and 1030 `boss_n_bnpc` 1054075 and 1054076, at distances 20 and 10. Their role is INFERRED as boss-fight event actors; they are not spawns. Dungeons have 7 Treasure instances each. Trials have 1, except 984, which has 0, so its `nearestTreasure` is null. LVD_FaithLayout ENpc groups exist in 824/825/826/827/831/1027/1028/832/995.
- **Reference tier** (`world_evidence.sqlite`): BossMod modules (NameID and record base), Lodestone boss sections, boss_aggro_distances (1061).
- **Community observation tier**: AkuTrack (nid, base) counts per territory. These are collected on Global servers (`_TW_7_3_verified:false`) and are wandering samples, never placements. Mid-boss pairs come from BossMod, and their AkuTrack counts are recorded alongside.
- **INFERRED**:
  - "final boss" for every bound body (no death record exists);
  - that the duty is entered through the MSQ INSTANCEDUNGEON step;
  - the linear stage rule in `replay()`;
  - the column meanings of the flow values (xrev-黃金-a C1: the story schema does not match the 72 columns);
  - DawnContent = Duty Support;
  - FaithLayout = Duty Support actors;
  - the nearest Treasure = the post-boss chest;
  - ModelChara 2751 / 526 = shared part or placeholder models (they appear under unrelated names in other territories).
- **OPEN** (every duty):
  - the death → clear trigger;
  - boss spawn placement and arrival PopRange;
  - chest loot, the clear image and sound, exit and return reward;
  - Duty Finder unlock (CFC.UnlockQuest is empty);
  - item-level gate behaviour;
  - how 3 Duty Support slots are filled when a DawnContent row lists 4, 5 or 7 members (1028 lists 7 for a 4-player dungeon);
  - the companion roster for 984 and 1030, which have no DawnContent row.

## What I ran
All commands used `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`, with scratch at `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/c5dt`.
- `build_e27_dt.py --repo D:/Download/remake --out <scratch>/stage/data/original-client/duties/e27-dt` → 11 files, 3 held, 5 solo.
- With `E27_REPO` set:
  - `check_e27_dt.py --selftest` → 11 files, 0 issues, 18/18 mutations detected.
  - With the sheets absent: 0 issues, 13/13.
  - `test_e27_dt.py` → 12/12 OK.
- `git apply --check c5-dt-duties.patch` from the repo root → OK.
- Applied the patch to a scratch `git archive HEAD` copy (catalogue, `data/story/msq/quests`, `tools/job_audit`) and ran the checker and tests in place with no env vars → 0 issues, 18/18, 12/12 OK.
- Not run:
  - `tools/job_audit/check_enemy_names.py`: it does not scan `duties/`. The checker applies the same verbatim-name rule, including the trailing space on 14093.
  - .NET: no code is added.
  - The game, any server, `run-suites.sh`.

## Shortest live measurements
1. **Death record per duty.** In one run per duty, record the final actor's death (BNpcName, BNpcBase, spawn id) and the quest stage change. Start with:
   - 984: 16832 vs 16833/16834/16836;
   - 995: 12881 vs 12882;
   - 831: 16670 vs 16826.

   Any one record moves a duty from 先留 to 接, or confirms an existing 接.
2. **Dungeon flow for 826.** Record the arrival position, the exit/chest/return sequence and which Duty Support members appear. This needs the local server's duty capability first.
3. **Second duty of a quest.** For one quest that names two duties (70840: 1027 then 1030), confirm that the second duty is offered only at seq 3 and that the return to 1274 follows.

## Owner decisions (conservative default taken)
- **Companions where there is no DawnContent row** (984, 1030): generic recruited AI by role (2 tanks, 2 healers, 4 DPS, minus the player). Where a DawnContent row lists more members than there are free slots, nobody is pre-selected.
- **Item-level requirement and sync**: recorded, not enforced.
- **Base 9020 / ModelChara 480 helpers and the MC 2751 / 526 bodies**: never credit a clear.
- **AkuTrack** (collected on Global servers) only corroborates a base. Nothing is registered on it alone.
- **The 5 solo quest battles** stay closed until a quest-battle lane owns them.
- **984** is held although one rank-2 body exists. This is stricter than SB 247; the owner may relax it after the death record.
