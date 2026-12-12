# E27 blocker lane blk-exp-route: EXP route of the eight starting classes, Lv1-50

This is a patch lane with data and a checker only. Nothing outside this folder was changed. HEAD at run: 63f09595. No game, server or listener was started.

## Deliverables (this folder)

`blk-exp-route.patch` creates two NEW files. Both are checked: `git check-ignore` does not ignore them, and `/data/**` would ignore a `.py` under `data/`.

- `data/original-client/progression/e27-blk-exp-route/exp-route.json` (7.1 MB). It holds:
  - the rules with code references;
  - ParamGrow rows 1-60 and the kill table;
  - input hashes;
  - per class: the walked route, every gate, nearby monsters, the FATE and leve lists, 7 runs and a `gateSummary`.
- `tools/e27-blk-exp-route/check_exp_route.py`: the checker.

Lane tools (not part of the patch):

| File | Purpose |
|---|---|
| `build_exp_route.py` | regenerates `stage/`; reads sheets and repo data only |
| `check_exp_route.py` | lane copy of the checker |
| `report.py` | prints the gate table |
| `make_patch.py` | builds the patch |
| `READY.md` | verdict (also in `FINAL/`, with the patch) |

## Method

**Route per class.** Membership and order are MEASURED:
- MSQ: `data/original-client/quests/msq-arr.json` `routes[city]`, up to 70058 超越幻想，究極武器.
- Class/job chain: `data/original-client/quests/class-*.json` `order`.
- These values are re-read from the TC Quest sheet (04c6… schema): Name, ExpFactor, ClassJobLevel[0], PreviousQuest[0..2], PreviousQuestJoin (2 = any, else all), ClassJobUnlock, ClassJobCategory0.

**City.** MEASURED. It is the route that holds the 冒險者入門 variant whose ClassJobUnlock equals the class. GLA, PGL and THM → uldah. LNC, ARC and CNJ → gridania. MRD and ACN → limsa.

**Start variants and unwalked quests.**
- A quest with ClassJobUnlock ≠ 0 is walked only for its own class. msq_exp.py counted the other classes' 冒險者入門, which adds 2 extra quests on the uldah route.
- Not walked, listed in `unreachablePrerequisites`:
  - guild-join quests and the non-start chain;
  - the Lv50 quests after 66241/65964.

**Jobs.** GLA→PLD, PGL→MNK, MRD→WAR, LNC→DRG, ARC→BRD, CNJ→WHM, THM→BLM, ACN→SMN. The extra walk `ACN+SCH` does both job chains on the shared ACN level.

**Order.** INFERRED. An eligible class/job quest goes first, otherwise the next MSQ quest. Eligible means ClassJobLevel[0] ≤ player level and the prerequisites are done.

**Gate.** The next MSQ quest, or the next class/job quest with its prerequisites done, needs a higher level, and nothing else is eligible.

### Units: the server's own rules

Code references are MEASURED; values are T1 unless stated.

| Rule | Formula | Source |
|---|---|---|
| Level | 100 × level career EXP per level | `src/Reimagined.Runs/RunService.cs:828`, `:838-846` |
| Quest | original = floor(ExpFactor × ScaledQuestXP(Lq) × QuestExpModifier(Lq) / 100); career = Math.Round(original × 100 Lp / ExpToNext(Lp)) | `src/Reimagined.Runs/ClientQuests.cs:269-275`, used at `RunService.Quests.cs:223`. The formula shape is INFERRED. The checker asserts the published anchors 65564 Lv4 = 1,040 and 66057 Lv46 = 25,300 (T3). |
| Duty clear | same conversion, paid on every clear | `src/Reimagined.OriginalFront/DutyHost.cs:147-150`, `RunService.cs:228-241` |
| Kill | round(expPerKillAtLevel(Lm) × MobExpFactor × clamp(1 + 0.1 (Lm − Lp), 0, 1.3)); factor default 3.0 | `src/Reimagined.Server/FieldMonsterHp.cs:81-89`. Table `data/original-client/monster-hp-v3.json`, implementation_choice. The server takes Lp at field-run entry (`FieldWorld.cs:1612`); the walk uses the current level (INFERRED). |
| MSQ kill steps | as `work/e21/msq-exp/gap.py`; monster level = quest level | INFERRED |

ParamGrow columns are bound by byte offset against `schema7_3/ParamGrow.yml`, and the checker asserts the binding: 0 ExpToNext, 16 HuntingLogExpReward, 24 ScaledQuestXP, 38 QuestExpModifier.

Duty EXP is computed in three modes:
- **`server`**: what the server pays today. ClearExp is loaded only from `data/original-client/duties/clear-exp.json` (`src/Reimagined.OriginalFront/Program.cs:253`, `DutyHost.cs:37-48`). That file has rows for CFC 1, 2, 3, 4, 56 and 66 only, so the route's 名門府邸靜語莊園 (6), 休養勝地布雷福洛克斯野營地 (8) and 對龍城塞石衛塔 (11) pay 0. MEASURED.
- **`proposed`**: `server` plus InstanceClearExp for CFC 11, 13 and 5 only.
- **`sheet`**: InstanceClearExp of every duty. Where that is 0, the BossExp sum is used, the same fallback as `LoadClearExp`.

### Runs per class

All seven runs are in the file and replayed by the checker.
- `plain-{server,proposed,sheet}` and `plain-server-x1`: gates are closed by field kills.
- `remedy-{server,proposed,sheet}`: each gate is closed by original systems. Four options are walked from the same state:
  1. hunting log only: MonsterNote rows `<ClassJob id>×10000+nn`, in entry order. An entry is available at the highest field level of its targets, read from the spawn data of the target's PlaceNameZone territories.
  2. side quests only, highest EXP first.
  3. duty clears only: an unlocked dungeon with ClassJobLevelRequired ≤ Lp ≤ ClassJobLevelSync. Its unlock side quest (Quest.InstanceContentUnlock) is taken first when eligible.
  4. all three.

  Residual EXP is closed with field kills. The chosen option is the one with the fewest activities among those that close the gate without kills (implementation_choice).

## Result

**Quest EXP alone ends at Lv42 for every class.** This reproduces `work/e21/msq-exp/msq-exp.json` endLevel 42.

**Gates.** From `plain-server`, 9-13 per class. Kills are against the nearest suitable group, x3 / x1. `*` = stall: more than 20 kills at x3 (implementation_choice).

| Gate | Blocked quest | GLA, PGL, THM (uldah) | MRD, ACN (limsa) | LNC, ARC, CNJ (gridania) |
|---|---|---|---|---|
| 3→4 | first city-to-field MSQ (66131 / 65998 / 65564) | 1/2 嗜食盲頭蟹 Lv5, 西薩納蘭 | 1/2 哥布林漁師 Lv5, 中拉諾西亞 | 1/2 叢林魔菇 Lv4, 黑衣森林中央林區 |
| 8→9, 9→10 | 65856 成功的兩面, then the Lv10 class quest | 4/11 蜥蜴人強擊手 Lv6; 2/4 水蜥 Lv10, 中薩納蘭 | none | none |
| 37→38 | 66446 洗清嫌疑 | 4/12 | 7-8/21 | 6/16 高地古卜 Lv35, 庫爾札斯中央高地 |
| 38→39 | 66460 冷淡的前哨 | 14/41 駿雕 Lv40 | 13-14/39-41 | 13/39 |
| 39→40 | 66474 異端審問官的側面 | 18/52 冰元精 Lv40 | 18/52-54 | 18/54 |
| 40→41 | 66488 石衛塔霸主 | 15/43 毛絲栗鼠 Lv39 | 15-16/44-46 | 16/46 |
| 41→42 | 66496 停滯的航船 | 11/33 礁棘魚人 Lv44, 西拉諾西亞 (~508 m from the issuer) | 11/32-33 | 11/32 |
| 42→43 | 69406 最後的偏屬性水晶 | 13/38 | 13/38 | 13/38 |
| 43→44 * | 66055 暴虐風神迦樓羅 | 30/90 | 30/90 | 30/90 |
| 45→46 | 66540 奪取魔導裝甲 | 5/14 夜蟾蜍 Lv44, 摩杜納 | 5/13-14 | 5/13 |
| **46→49 *** | **70057 賢者行軍行動 (Lv49), directly after 66058 (Lv46)** | **166/491 離子電 Lv45, 摩杜納** | **166/491** | **166/491** |
| 49→50 * | the job Lv50 quest (66596 / 66602 / 66614 / 66590 / 66632 / 66608 / 66626 / 66620); MSQ 69409 南方堡死戰 is also Lv50 | 38/114 土元精 Lv49, 北薩納蘭 | MRD 38/113 第二大隊繩鬥士 Lv49, 東拉諾西亞; ACN 38/114 土元精 | 46/137: LNC 冰元精 Lv47 (庫爾札斯中央高地); ARC and CNJ 巨虻 Lv47 (黑衣森林南部林區) |

The kill counts keep one group at its fixed level across the whole gap; the level clamp decays as the player levels. They are a nearby-group figure, not a minimum.

**Field kills to Lv50, with nothing else:**

| Class | x3, `server` | x3, `proposed` | x3, `sheet` | x1, `server` |
|---|---|---|---|---|
| GLA, PGL, THM | 321 | 301 | 273 | 1,026 |
| MRD | 319 | 299 | 268 | 1,027 |
| ACN | 318 | 298 | 268 | 1,026 |
| LNC, ARC, CNJ | 325 | 305 | 276 | 1,050 |
| ACN+SCH | 295 | 275 | 248 | 952 |

**Smallest faithful remedy (remedy runs). All of them reach Lv50 with 0 extra kills.**

| Gate | `server` (today's data) | `proposed` (+ CFC 11, 13, 5) | `sheet` (all InstanceClearExp) |
|---|---|---|---|
| 3→4, 8→10 | hunting log, 1-3 entries | same | same |
| 37→41 | side quests, 2-15 per gate | side quests, 2-15 per gate | gone, except 39→40 (and 40→41 for ACN+SCH): 2 activities |
| 42→43, 43→44 | side quests / hunting log; 43→44 takes 25-29 entries, mostly lower-rank catch-up | 1 clear of 對龍城塞石衛塔 each | 1-2 clears |
| 46→49 | combined hunting log + side quests, 29-56 activities; side quests alone ~150 | **7 activities** | 7 activities |
| 49→50 | combined, 12-23 activities | 2 clears of 毒霧洞窟黃金谷 | 2 clears |
| Total | HL 49-50, side 92-116 | side 33-43, 9 clears | side 3-5, 9-10 clears; end Lv51 |

The 7 activities for 46→49: take 66515 調查澤梅爾要塞 (unlocks 山中戰線澤梅爾要塞, CFC 13, Lv44-46, 99,600) and clear it once. Then take 66550 黃金之谷 (unlocks 毒霧洞窟黃金谷, CFC 5, Lv47-49, 114,700) and clear it four times.

`sheet` additionally used the clear EXP of these duties below Lv50:
- the route clears of 6 and 8;
- the repeats 11, 12 and 13, plus 5.

12 is 流沙迷宮樵鳴洞, unlocked by side quest 66457.

FATEs and leves are listed per gate and never counted:
- `fates[]`: 2-8 FATEs at level in the gate territory. Names are checked against the Fate sheet.
- `leves[]`: 0-8 battle leves at level from the home town. Names are checked against the Leve sheet.
- Their EXP is OPEN: no ARR local value; the leve lane shows ExpReward 0 in every row.

### Verdict and proposal

Owner bounds: x3 kept, end near Lv50, at most 2-3 levels over.

1. **There is one real stall, Lv46→49** (70057 賢者行軍行動 after 66058 Lv46). Normal play does not cross it: 166 kills at x3, about 490 at x1. The 43→44 and 49→50 stalls cost 30-46 kills.
2. **Faithful fix with no new multiplier.**
   - Add `clear-exp.json` rows with the sheet InstanceClearExp for CFC 11, 13 and 5.
   - Make the two TC 7.3 side quests 66515 and 66550 and duties 13 and 5 playable. Today no `data/original-client/duties/cfc-13.json` or `cfc-5.json` exists.
   - Result (`proposed`): the 43→50 gates close with 1-7 activities and 0 kills, and the route ends at Lv50.
   - Also paying the route's own 6 and 8 (`sheet`) removes the Lv37-41 gates, with the end at Lv51.
3. **Alternative without new duties: hunting log + side quests.** This also needs 0 extra kills, end Lv50. It requires two things:
   - the class hunting log (MonsterNote is not implemented, per fate-1 STATUS line 66);
   - about 92-116 ARR side quests, whose server availability is OPEN per quest.
4. **FATEs and leves** fill the 46→49 field gap in the original (摩杜納 FATEs are listed). They count only once a source for their EXP is found.

## MEASURED / INFERRED / OPEN

**MEASURED** (sheet rows or file:line, re-checked by the checker):
- ExpFactor, ClassJobLevel[0], prerequisites and ClassJobUnlock of every walked quest.
- ParamGrow rows 1-60 by offset.
- InstanceContent clear EXP and CFC names.
- MonsterNote name and Reward, MonsterNoteTarget → BNpcName and PlaceNameZone.
- All monster, FATE and leve names, verbatim by id.
- Nearby groups present in `data/original-client/spawns/<t>.json` at the stated level.
- Every killsToClose and stall flag, recomputed.
- The code rules at the lines above.

**INFERRED:**
- The quest EXP formula shape (two published anchors match).
- Walk order.
- MSQ kill count and level.
- MonsterNote row = ClassJob id × 10000 + entry (name prefix verified for all eight classes).
- Hunting-log entry order and availability.
- A duty data file means the duty is hostable.
- The kill clamp at the current level.
- Side-quest eligibility: level, ClassJobCategory0, ClassJobUnlock and prerequisites only. GC, beast tribe, festival, repeatable and delivery quests are excluded.

**OPEN:**
- Original per-kill EXP: no local table (hp-v3.md section 8). Every kill count is a project-rule number.
- FATE and leve EXP.
- HuntingLogExpReward (2,500 / 10,000 / 20,000 / 30,000 / 40,000 at Lv1 / 10 / 20 / 30 / 40): probably a rank bonus; not used.
- Per-mob EXP inside duties.
- Each side quest's server availability.
- Pay above ClassJobLevelSync: not used.
- The option checks: only the chosen option is replayed; the other options' activity counts are not recomputed by the checker.
- Nothing was played, and no client behaviour is claimed.

## What I ran

- `build_exp_route.py`: 9 walks × 7 runs. Output: msq 166/165, class/job 18/19/27, quest-only Lv42, plain-server end Lv50.
- Checker, staged copy: `OK: 117264 checks, 9 class walks, 63 runs`. The lane copy gives the same result.
- `make_patch.py`, then `git apply --check work/e27/lanes/blk-exp-route/blk-exp-route.patch` from the repo root: OK.
- Real apply in a new git repo outside the tree (`…/scratchpad/apply2`), then the checker there with `--root D:/Download/remake`: OK.
- Negative test on a scratch copy. Seven mutations: a monster name, an ExpFactor, a field-kill count, a hunting-log Reward, a ParamGrow value, a FATE name and a killsToClose value. All were caught, exit 1. Single killsToClose mutation: `x1 kills 490 vs 491`, exit 1.
- A changed input prints STALE and does not fail, because the remedy itself edits `clear-exp.json`.
- `msq_exp.py` was not run, because it rewrites `quest-exp.json`.
