# WP level bridge: how a Lv3 character reaches Lv4 on our route

Status: read-only investigation, 2026-12-12. Nothing was built, started or edited except this file and `work/e26/tools/level_bridge_check.py`.
Labels: MEASURED (file:line, or script output = computed from repo data), INFERRED, OPEN. Nothing here claims client behaviour from code; the only client evidence used is the live-2 log (`work/original-client-run/logs/play-1797094550-{front,rules}.log`, owner session, PGL 「測試」) and older E13 screen-confirmed runs, each cited.

Reproduce all numbers: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e26/tools/level_bridge_check.py [--exp N] [--verbose]` (reads only `data/original-client/{quests,spawns,monster-hp-v3.json}`, writes nothing).

## 0. Verdict in five lines

1. Starting state is **Lv3 with 11 EXP**, not 0, after 66130 + 66105 (script section 0 reproduces the live rules-log line `level-shown after quest: Lv2->3 exp 33->11`, rules log line 62). Lv4 needs 300 career EXP (`RunService.CareerExperienceToNext(l)=100*l`, RunService.cs:828), not the original 630.
2. **Kill EXP dominates, not quest EXP.** One Lv3 kill is worth 180 (Lv3 monster) or 264 (Lv4), a Lv1 kill 48; a level-1 class quest pays 190 at Lp3. For all 8 start classes Lv4 arrives **inside the first quest's nine kills** (kill 3 at best, kill 7 at worst; MRD kill 3-4, ACN kill 3-4), before the first turn-in. Both level-1 quests of the chain end at Lv6-Lv8.
3. Field monsters for all these names **already spawn by default** (dataset, `SpawnDataset=true`); no switch is missing. The live-2 front log shows 11 `SPAWN enemy m140.*` and 11 `m141.*` lines.
4. **The actual gap is distance**: the zone-line arrival points are 47.7 m (140) and 51.5 m (141) from the nearest monster, the auto-engage radius is 30 m, so live-2 got `ENGAGE ... no-target-nearby` twice and the owner left after about 5 s each. `-Roam` (opt-in, not set by `Play-Trial.cmd`) is the existing remedy.
5. City side quests at Lv1-3 exist in the TC sheet (58 `Sub*` rows) but none is in the playable set, and they pay 24-48 career EXP each at Lp3, so they are not a practical bridge.

## 1. Exact EXP arithmetic

### 1.1 Rules mirrored (all implementation_choice except the data columns)

| Piece | Formula | Source |
|---|---|---|
| level-up | `exp += gain; while exp >= 100*level: exp -= 100*level; level++` | RunService.cs:834-846 |
| quest EXP original units | `floor(ExpFactor * ScaledQuestXP[Lq] * QuestExpModifier[Lq] / 100)`; Lq=1: 50 and 2 -> EF 400 = **400**, EF 50 = 50, EF 100 = 100; Lq=4: 65*4 -> EF 400 = 1040 | ClientQuests.cs:227-231, quest-exp.json (TC ParamGrow cols 6/14, tier T1, formula shape INFERRED) |
| quest EXP career units | `round(original * 100*Lp / ExpToNext[Lp])`, **Lp = level at turn-in** (Math.Round = banker's, same as Python `round`) | ClientQuests.cs:232-233, RunService.Quests.cs:213-217 |
| kill EXP | `round(expPerKill[Lm] * 3.0 * clamp(1 + 0.1*(Lm-Lp), 0, 1.3))`, table index clamped to 1.., gap uses raw Lm | FieldMonsterHp.cs:81-82, monster-hp-v3.json `expPerKillAtLevel` 1:20 2:40 3:60 4:80 (rule original-front-exp-v3) |
| factor 3.0 | **改編** (owner target "2.0 MSQ ends near Lv50"), `OF_MOB_EXP_FACTOR` overrides, 1 = E20 table | FieldMonsterHp.cs:84-88 |
| Lp for a kill | the run's `PermanentLevelAtEntry`, raised on level-up by `RefreshOriginalKit` only `if run.OriginalKit && Phase==Active` | RunService.cs:450-459, FieldWorld.cs:1612. Whether OriginalKit is true in the field run of this route is **INFERRED yes**; if not, Lp stays at the entry level and kills pay slightly more |
| kill reward only if run is a Field run | `profile.Run is {Mode: Field, Phase: Active}` | FieldWorld.cs:1608 |

Per-kill table (script section 2, MEASURED = computed): Lp3: Lm1 48, Lm2 108, Lm3 180, Lm4 264. Lp4: 42 / 96 / 162 / 240. Lp5: 36 / 84 / 144 / 216.
Kills of one level only, from Lv3 0 EXP to Lv4: Lv1 monsters 7 kills, Lv2 3, Lv3 2, Lv4 2.
Quest turn-in, EF 400 Lq 1: +190 at Lp3, +165 at Lp4, +139 at Lp5, +124 at Lp6. Quests alone (no kills; unreachable in practice because both quests have kill steps) would need both turn-ins from Lv3 0 EXP: 190+190 = 380 >= 300.

### 1.2 Starting state check (script section 0, copied)

```
66130 歡迎來到沙漠之都 (EF 400, Lq 1): original 400; career +133 at Lp 1 -> Lv2 33/200
66105 冒險者入門 (EF 400, Lq 1): original 400; career +178 at Lp 2 -> Lv3 11/300
expected from the log: after 66130 Lv2 exp 33, after 66105 Lv3 exp 11 -> MATCH
```
Gil 103 + 107 = 210 matches intro.md ("等級 3、金幣 210"). The task's "Lv3 0 exp" is therefore a lower bound; `--exp 11` changes no milestone (outputs identical in kill index, end EXP +11).

### 1.3 Chains per start class (all Lq 1, all EF 400; names verbatim from `playable.json` and the dataset `tcName`)

The second quest is reachable for a start-class character only through `Aliases` (`Done()`, ClientQuests.cs:296-297; playable.json `aliases`): the start-class variant (previous `[]`) counts as the join variant that the second quest lists as prerequisite. Level is not a gate (all Lq 1; `AcceptBlock` level check ClientQuests.cs:303).
Step order inside the start-class quest is accept -> talk -> kill -> report; **kills before the talk step are not credited** (`QuestRules.Kill` only looks at the current step, ClientQuests.cs:516-538).

| Start class | Quest 1 (start variant) | Quest 2 | Talk/report NPC | Kill targets (qty) and where they spawn (dataset, levels x placements) |
|---|---|---|---|---|
| 劍術士 GLA | 65789 最強劍術士之路 (露露茨@131), reward 栗鼠肉排 | 65822 持劍在手 (密拉@131), gil 115 | 密拉@131 | 星點栗鼠 3 (140: Lv1x12 Lv2x14; 141: Lv1x24 Lv2x26), 大黃蜂 3 (141: Lv1x22 Lv2x15 Lv3x22 Lv4x33), 猛烈鼩鼱 3 (141: Lv3x30 Lv4x41) |
| 格鬥士 PGL | 66069 疾風迅雷的格鬥士 (伽伽魯納@130), reward 栗鼠肉排 | 66089 一擊 (哈蒙@130), gil 115 | 哈蒙@130 | same three as GLA |
| 咒術士 THM | 65881 瀕臨深淵的咒術士 (雅雅凱@130), rewards 葡萄乾, 楓木方盾 | 65882 釋放破壞的衝動 (可可布奇@130), gil 115 | talk 「和可可比格對話」 (NPC row 可可比格@130), report 「向咒術士行會的可可布奇報告」 (NPC row 可可布奇@130) | same three as GLA |
| 斧術士 MRD | 65847 壓制戰場的斧術士 (布拉烏托塔@128), reward 栗鼠肉排 | 65848 豪邁的大斧 (威爾恩茲恩@128), gil 115 | 威爾恩茲恩@128 | 碼頭溝鼠 2 (134: Lv0x1 Lv1x21 Lv2x19; 135: Lv1x18 Lv2x18), 迷途羔羊 2 (134: Lv3x19 Lv4x15), 花甲蟲 1 (quest 2: 2) (134/135/140/148/154, Lv1-4) |
| 槍術士 LNC | 65559 開拓進取的槍術士 (吉莉安@133) | 65754 第一槍 (伊維因@133), gil 115 | 伊維因@133 | 松鼠 3, 花甲蟲 3, 叢林魔菇 3 (148: 松鼠 Lv1x9 Lv2x17; 花甲蟲 Lv1-4; 叢林魔菇 Lv3x15 Lv4x20) |
| 弓術士 ARC | 65557 百步穿楊的弓術士 (艾塞麗娜@132) | 65755 緊繃的弓弦 (呂西安娜@132), gil 115 | 呂西安娜@132 | same three as LNC |
| 幻術士 CNJ | 65558 融入自然的幻術士 (瑪代勒@133) | 65747 引導之杖 (艾・斯密・雅恩@133), gil 115 | 艾・斯密・雅恩@133 | same three as LNC |
| 巴術士 ACN | 65989 戰場上的謀略 (繆里@129), reward 葡萄乾 | 65990 魔導書與魔紋 (圖比爾蓋姆@129), gil 115 | 圖比爾蓋姆@129 | 碼頭溝鼠 3 (134/135), 海月水母 3 (**135 only**: Lv3x18 Lv4x14), 花甲蟲 3 |

Data oddity kept verbatim (MEASURED, playable.json): the THM chain names the guild master 可可比格 in 65880 and in the talk todo text, 可可布奇 as quest-2 issuer and report target. Same NPC row family (receiver 65881 = 可可布奇, receiver 65880 = 可可比格); which spelling the client shows was not checked here (OPEN, text from two TC rows).
Lv1 targets, `spawnTerritories` bound in playable.json: no kill target lacks a dataset group (script section 3 prints no `NONE`).

### 1.4 Simulated Lv3 -> Lv4 per class (script section 3; start Lv3 0 EXP; kills in todo order, turn-in at current level)

| Start class | Lv4 reached at (lowest / highest / mean spawn level) | State after quest 1 + quest 2, lowest spawns | highest | mean |
|---|---|---|---|---|
| GLA, PGL, THM, LNC, ARC, CNJ | kill 7 (the first 猛烈鼩鼱 / 叢林魔菇, Lv3) / kill 3 / kill 3 | Lv6 467/600 | Lv8 478/800 | Lv8 202/800 |
| MRD | kill 4 (second 迷途羔羊, Lv3) / kill 3 / kill 4 | Lv6 22/600 | Lv7 280/700 | Lv6 337/600 |
| ACN | kill 4 (海月水母) / kill 3 / kill 4 | Lv6 407/600 | Lv8 478/800 | Lv7 340/700 |

The PGL/THM/GLA lowest-spawn run in full (script output, the owner's live character is the PGL row):
```
 kill 1-3 星點栗鼠 Lv1 (+48 each) -> Lv3 144/300      kill 4-6 大黃蜂 Lv1 (+48 each) -> Lv3 288/300
 kill 7 猛烈鼩鼱 Lv3 (+180) -> Lv4 168/400   kill 8 (+162) -> Lv4 330/400   kill 9 (+162) -> Lv5 92/500
 turn-in 66069 (EF 400): original 400, career +139 at Lp 5 -> Lv5 231/500
 kills 10-18 at Lp5 (+36 x6, +144, +126, +126) -> Lv6 343/600     turn-in 66089: +124 at Lp 6 -> Lv6 467/600
```
Reading: the Lv3->Lv4 step costs between 3 and 7 kills; the whole two-quest chain moves a Lv3 character to about Lv6-Lv8 and past the Lv4 MSQ gates (66131 Lq4 etc., which need level 4 and EF 400 at Lq4 = original 1040, career +429 at Lp4). Assumption: spawn level of each killed monster is arbitrary within the listed placements (the roam picks the nearest, not by level). Not simulated: respawn waits, death, quest-1 turn-in travel time.

## 2. Field monsters in 134 / 135 / 140 / 141 / 148 (and 154)

| Question | Answer | Label |
|---|---|---|
| Do dataset monsters spawn by default? | Yes. `Config.SpawnDataset` defaults true, turned off only by `--conversion-spawns`; `Play-Original.ps1` never passes it (it passes `--roam` only with `-Roam`, line 37). Dataset files exist for 134 (369 ambient placements), 135 (390), 140 (384), 141 (627), 148 (631), 154 (437). | MEASURED-static Program.cs:39-59, :284-288; script section 5 |
| Which switch enables them? | None needed. `Play-Trial.cmd` sets only OF_OPENING, OF_SCENES_NEW, OF_QUEST_CUTSCENE_FLAGS, OF_QUEST_INTRO, OF_QUEST_SCENE_FLAGS. | MEASURED Play-Trial.cmd |
| Did the client get them in the live trial? | Yes for 140 and 141: front log `E3 SPAWN enemy m140.3926372 ... BNpcName 262` (line 7872) and `m141.3746616 ... BNpcName 632` (line 10895), 11 enemy spawn lines each, right after `ZONE change -> 140` (line 7785) and `-> 141` (line 10822). | MEASURED (client receipt of packets; no screen evidence of the monsters themselves) |
| 134, 148, 135? | Dataset present and rules loader is territory-generic, but **no run has entered them** (no `SPAWNS 134/135/148` line in any rules log). | INFERRED from code; OPEN live |
| Do kill counters credit them? | Path: `enemy-defeated` event -> `QuestHost.OnEnemyDefeated(BNpcName)` (Program.cs:2641-2643) -> `RunService.QuestKill` -> `QuestRules.Kill` (ClientQuests.cs:516) credits any active quest whose **current step** lists that BNpcName and whose counter is below max. Credit is by BNpcName only, any placement, any territory. Real kills credited THM 65881 in 141: 大黃蜂 8, 星點栗鼠 3, 猛烈鼩鼱 21 kills -> tracker 1/3, 1/3, 2/3 -> report step (e13-q2, docs/original-client-play.md section "E13 ... 3. NPC 與任務（實機）", screen-confirmed; start position and `--roam` were test aids, the kills were not). Under the E26 trial switch set (`Play-Trial.cmd`) **no kill has happened yet**. | MEASURED (E13) / OPEN under trial switches |
| Does automatic combat engage? | `Auto` default true (Program.cs:90). Engage picks monsters within 30 m (`FieldTerritory.TargetRadius`, FieldWorld.cs:267) on the same ground with sight. At both live-2 arrivals: `ENGAGE tick 64273: no-target-nearby` and `tick 72636` (rules log lines 42, 55). Arrival (461.61, 95.874, 158.4) in 140 is **47.7 m** from the nearest monster (花甲蟲 Lv1, dy -6.6), 50.0 m from the nearest quest target (星點栗鼠); arrival (23.515, 17.592, 566.502) in 141 is **51.5 m** from the nearest monster (大黃蜂 Lv2). Without `-Roam` the character does not walk by itself (melee only closes in on an already-engaged monster, Program.cs RoamStep comment E19). | MEASURED (log + script section 4) |
| Does `-Roam` reach them? | Roam picks the nearest idle monster of level >= L-3 within 300 m and vertical 35 m (Program.cs:1043-1045, :1085); from both arrivals 97 (140) / 158 (141) placements are within 300 m, 66 / 158 of them within 35 m vertical. Roam from the same 140 arrival was exercised by e12 (r2-r4, THM Lv6-11, docs section "E12 ... 2. 選角路徑＋`-Roam`"). Not exercised for a Lv3 melee character after the opening. `Play-Trial.cmd -Roam` passes the switch through `%*` (Play-Trial.cmd -> Play-Original.cmd -> `-File ... %*`). | MEASURED-static plumbing; OPEN live |

Territory split to keep in mind: 140 holds only 星點栗鼠 and 花甲蟲 of the Ul'dah targets; **大黃蜂 and 猛烈鼩鼱 exist only in 141** (the latter only Lv3-4). So an Ul'dah start-class chain needs 141 (zone line 131 -> 141 exit 2376287, MEASURED working in live-2 line 10819). Likewise 迷途羔羊 only in 134, 海月水母 only in 135, 叢林魔菇 only in 148.

Open risk on the zone lines (live-2 section 6): the 130 -> 140 jump produced rules `unknown-exit` (`zonejump 2377075: not an exit of 140`) although the front switched; the rules log position at tick 64341 (462.00, 158.69) equals the front arrival, so the rules appear to track the position (INFERRED), but which path owns the territory change is OPEN.

## 3. City side quests, Lv1-4

- Not in our indices: `index-quests.json` groups are only `msq:*`, `class:*`, `unlock:*` (counted from the file). `playable.json` (187 quests) has none at Lv1-3 outside the class/guild/MSQ-intro set.
- They do exist in the TC Quest sheet. I read it read-only once with the repo's reader (`tools/story/_msq_schema.py` on `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, Quest schema `state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml`, columns Id, Name, ClassJobLevel[0], ExpFactor, GilReward, PreviousQuest[0]). Result (MEASURED from the sheet; the probe script is in the scratchpad, not in the repo): 123 rows with Id `Sub*` and level <= 4, of which 58 at level <= 3. By city and level (count, sum of ExpFactor): 烏爾達哈 Lv1 14 (660); 格里達尼亞 Lv1 14 (800), Lv3 4 (400); 利姆薩 Lv1 15 (900); level 4: 21 / 18 / 26 (mostly 100 each, plus the MSQ stations). Examples verbatim: SubWil000 65685 情報的價值 (EF 50, gil 103, issuer 維蒙德 per text file `D:/Download/nj4h96/quests/subwil000_00149.json`), 65686 金錢的去向, 65701 新手劍術士的請求, 65703 歡迎臨時職員; Gridania 65556 以香識人, 65561 除鼠作業 (EF 100); Limsa 65649 正當手續, 65652 高級餐廳的根本 (EF 100).
- Reward size: EF 50 at Lq 1 = original 50 -> **career 24 at Lp3** (EF 100 -> 48). Even all 14 Ul'dah Lv1 side quests (660 original) are about 314 career EXP in total, i.e. one level, versus 190 for a single class quest. Not a practical bridge.
- Playable here: **no**. Missing for each: a definition (steps, NPC and target placements, scene map), none exists in `definitions-e25*.json`/`playable.json`; the builders (`tools/story/build_msq.py` -> `msq-arr.json`, `work/e24/quest-tools/build_playable_general.py`) are scoped to the three groups above. Which of the 58 are talk/deliver/kill-only, and their scene dispatch, is **OPEN** (not decoded; level/prerequisite/EF are the only fields read).
- The Lv4 `Sub*` rows that are in `playable.json` are the MSQ stations (65564, 65737, 65839, 65998, 65999, 66131-type), not side quests.

## 4. Fix list (every item default-off; none applied)

| # | Proposal | Files | Default | Notes |
|---|---|---|---|---|
| F1 | Trial launcher that adds `-Roam`: new `Play-Trial-Roam.cmd` = same `set` lines as `Play-Trial.cmd` + `call Play-Original.cmd -Roam %*`. Alternative: read env `OF_ROAM=1` in `Play-Original.ps1` line 37. Do not change `Play-Trial.cmd`'s behaviour. | new `Play-Trial-Roam.cmd` (or `Play-Original.ps1:37`) | off | Smallest change that turns the measured `no-target-nearby` into walking. No monsters are missing, so "field monsters on by default" is already true. |
| F2 | Quest-aware roam target: when an active quest is on a kill step, prefer idle placements whose BNpcName is in the step; log `ROAM quest target not in this territory (need 141)` if none. | `src/Reimagined.OriginalFront/Program.cs` `RoamStep` (call at :1085 `fields.NearestIdleMonster(...)`), `QuestHost` (expose current kill names) | off via `OF_ROAM_QUEST=1` | Without it roam also kills 花甲蟲 etc. (still pays EXP, never wrong, only slower for counters). Needs .NET build: not done here. |
| F3 | Zone-line arrival near the exit instead of the legacy default `(461.61, 95.874, 158.4)` / `(23.515, 17.592, 566.502)` | front `zone_c.py`/`bridge_front.py` ZONE change; rules `TravelHost.cs` zone-line; data: TERRITORYTYPE/exit destination rows | off via new env | INFERRED: those two points are the old per-territory defaults (same coordinates as the owner save start in e12-b2), not gate arrivals. Verify against the exit rows before using. |
| F4 | Reconcile the 130 -> 140 `unknown-exit` (front changes zone, rules replies `not an exit of 140`) so the rules own the territory | `TravelHost.cs`, live-2 section 6 | off | OPEN root cause. |
| F5 | Missing spawn groups | none | n/a | Script section 3 shows every level-1 start-class kill name has a dataset group in its listed territory. No change. |
| F6 | Optional owner shortcut without code: in-game `/say goto level` (Program.cs:919, "the no-input start rule again from here") or `goto <instance id>` warps next to a monster of the character's level. | none | n/a | It is a test-aid warp (not "natural"); live use not recorded for this route state. Use only if F1 fails. |
| F7 | Add a rules log line at level-up from a kill (`TIMELINE level-shown after kill: Lv3->4 exp a->b`) next to the existing `level-shown after quest` | Program.cs near the quest line that prints it | off via existing log level | Gives the next session a MEASURED Lv3->4 line like the 33->11 one. Optional. |

## 5. Owner steps for the next live session (Lv3 -> Lv4, natural)

Preconditions: back up `state/original-client` (or run with `-State <copy>`); the live character is PGL 「測試」, Lv3 with 11 EXP, has 66069 accepted and its seq 1 talk played (front log lines 6509, 6862 `quest 66069 seq 1 ... plan [3]`); the current quest seq in the save is **OPEN** (not read, owner save).
1. Start `Play-Trial.cmd -Roam` (or F1's file). Auto is on by default. Do not set `OF_TEST_*`.
2. In the 130 quest tracker look at 66069: if it still shows 「和哈蒙對話」, talk to 哈蒙 first (kills do not count before that step). The tracker then shows three kill counters 0/3: 「使用格鬥術討伐星點栗鼠」, 「使用格鬥術討伐大黃蜂」, 「使用格鬥術討伐猛烈鼩鼱」.
3. Go 130 -> 131 (zone line 2377064, MEASURED) -> 141 (zone line 2376287, MEASURED). Arrival is 51.5 m from the first monster; with `-Roam` the character should start walking within a few seconds. Without `-Roam` walk to the nearest monster yourself (about 50 m) and let auto engage (30 m).
4. Watch for, and screenshot: chat 「獲得了 N 點經驗值」 per kill, tracker counters, the level display going 3 -> 4. Expected by this spec: Lv4 after 3-7 of the 9 objective kills (kill EXP Lv1 +48, Lv2 +108, Lv3 +180, Lv4 +264 at Lp3), from 11 EXP so possibly one kill earlier than the table.
5. Finish the nine kills, go back to 130 (aethernet 125 -> 9 worked in live-2 line 11671) and report to 哈蒙; expect the quest EXP at the level you then have (+139 at Lv5, +165 at Lv4) and reward 栗鼠肉排; then accept 66089 「一擊」 (哈蒙, gil 115) for the same three targets.
6. Then try the Lv4 stations (66131 etc.) to prove the gate is open.
7. Return the stamp's `play-<stamp>-front.log` and `-rules.log`. Lines to find: `ENGAGE`, `ROAM`, `quest-kill`/`quest-update`, `level-shown`, `TIMELINE`, `UNKNOWN`, deaths. Known risk: Lv3 PGL HP 85 (stats line in rules log) against Lv3-4 monsters with the E20 strike cap; death handling `OF_DEATH_RETURN` is default on, outcome for this character OPEN.

## 6. Open items

- Whether `OriginalKit` is true for the field run (decides whether kill EXP uses the rising level; changes numbers by a few EXP, not the milestones).
- Current seq of 66069 in the owner save.
- Kill credit and EXP under the trial switch set; PGL melee engage and approach after the opening (e18-gla measured GLA without roam, E19 rule `original-front-melee-close-v1`).
- 134/135/148 live; 可可比格 vs 可可布奇 spelling in the client; side-quest definitions (section 3).
- Original-game parity: the real game pays 630 EXP per level at Lv3 and original monster EXP per kill differs; this route's x3 kill factor and 100*L career curve are project adaptations, recorded as such.

## 7. Script output (default run, `--exp 0`; sections 0, 1, 2, 4, 5 verbatim, section 3 abbreviated here, full text via the command above)

```
=== 0. rule validation against the live-2 rules log
  66130 歡迎來到沙漠之都 (EF 400, Lq 1): original 400; career +133 at Lp 1 -> Lv2 33/200
  66105 冒險者入門 (EF 400, Lq 1): original 400; career +178 at Lp 2 -> Lv3 11/300
  expected from the log: after 66130 Lv2 exp 33, after 66105 Lv3 exp 11 -> MATCH
  => ... Lv3->Lv4 needs 300 career EXP (original game: ExpToNext[3] = 630 )
=== 1. quest EXP (original units -> career units)
  EF 400, Lq 1: original 400 | career at Lp3: 190 | at Lp4: 165 | at Lp5: 139
  side quest EF 50 Lq 1: original 50 career at Lp3: 24 ; EF 100 Lq 1: 100 48
  Lq 4 EF 400 (the level-4 MSQ stations): original 1040 career at Lp4: 429
=== 2. kill EXP per kill (original-front-exp-v3 x MobExpFactor 3.0, 改編)
  Lp\Lm     1     2     3     4     5     6
  Lp3      48   108   180   264   274   273
  Lp4      42    96   162   240   251   252
  Lp5      36    84   144   216   228   231
  kills of Lv1 monsters only, from Lv3 0 EXP to Lv4: 7   (Lv2: 3, Lv3: 2, Lv4: 2)
=== 4. engage radius check (TargetRadius = 30)
  territory 140 arrival (461.61, 95.874, 158.4): nearest quest target 星點栗鼠 Lv1 at 50.0 m; nearest of any 花甲蟲 Lv1 at 47.7 m
  territory 141 arrival (23.515, 17.592, 566.502): nearest quest target 大黃蜂 Lv2 at 51.5 m
=== 5. dataset coverage: 134 369, 135 390, 140 384, 141 627, 148 631, 154 437 ambient placements
```
