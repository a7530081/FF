# leve lane (理符任務, battle leves; patch lane, main tree untouched)

HEAD at run: c8be4ac6. Deliverable: `leve-0001.patch` (7 NEW files, all under `data/original-client/e27-leve/`); `git apply --check` from the repo root: OK.
`stage/` = the same files unpacked (builder/checker run from there with `REPO_ROOT=<repo>`). `make_patch.py` regenerates the patch. No runtime code, no hooks (no HOOKS.md needed).

## Result table
| Item | Count | Label |
|---|---|---|
| Battle leves (Leve.DataId 65536-131071) with full dossier (territory, start circle, level, rule, objectives, slots, rewards) | 191 / 191 | MEASURED (sheets re-read by the checker) |
| Levemetes (issuing NPCs) with leve lists | 20 (18 placed in client layout; 格瑞斯芙・尚 1003888 and 艾洛因 1011208 not placed) | MEASURED sheet / layout |
| Monster slots bound to a TC BNpcName (displayed name verbatim) | 576 slots, 239 distinct BNpcName ids | MEASURED |
| Non-monster slots (EObj 39, parameter-only 10) | 49 | MEASURED; meaning OPEN |
| Spawn evidence per monster slot: A (same name has ambient points in start territory) / B (observation cluster or other layer) / C (same base only) / none | 44 / 129 / 175 / 228 | candidate data, NOT 7.3 client truth |
| Leves whose every slot has A or B evidence | 36 (5 worst-tier A, 31 worst-tier B) | candidate |
| Leves with no spawn evidence for at least one slot | 121 (worst tier none) | OPEN |
| Entries opened | 0 (register `enabled:false`, `openLeves:[]`) | by design |
| Checker | 7,913 comparisons, 0 failures; a 3-mutation scratch test caught 2 of 3 (name mutation hit a non-monster slot) | engineering only |

Rule classes (BattleLeveRule): Sweep 20 (kill-only), Drop 18 (kill + event-item roll), other 153 need rule mechanics (Pursuit 24, Search 24, Conciliate 23, Round 21, Guide 21, Detect 15, Orb 15, Hunt 10). Levels 1,5,10,15,20,25,30,35,40,45,50 (ARR) and 52,54,56,58 (Ishgard, territory 418 levemete, start territories 397-401). Per town: 格里達尼亞 64, 利姆薩・羅敏薩 49, 烏爾達哈 48, 伊修加爾德 30.

## Files (patch)
- `battle-leves.json`: per leve: ids, rule + variant, objective texts, class/level, time limit, allowance cost, max difficulty, town, client, levemete (npc id, name, title, handler, Level row, territory, position, layout placement), start (Level row Type 51: territory, position, radius), slots (slotKind, BNpcName id + displayName, base id, enemy level, ToDoNumberInvolved/Param/Sequence, NumOfAppearance waves, event item, drop rate, spawnEvidence), rewards (ExpFactor, ExpReward, gil, reward-item groups with probabilities and item names), overlap flag, closedReasons.
- `levemetes.json`: the 20 levemetes with leve ids, level bands, start territories.
- `build_e27_leve.py` (reads work/lane-leves/leves.json + data/original-client/spawns + npcs; writes only next to itself), `check_e27_leve.py` (re-reads Leve, BattleLeve, BNpcName, Level, LeveRewardItem, BattleLeveRule from the installed TC EXD through tools/story/_msq_schema), `register.json` (inert).
- Switches: none. Nothing reads these files; register `enabled:false`, `capabilities:[]`.

## Overlap with other lanes (checked their folders)
- `open-levequest`: Lv1-15 table of 88 leves + unlock quests + 53 levemetes (incl. craft/gather). Overlap is exactly those 88 (flag `overlap.inOpenLevequestLv1to15`); this lane extends to all 191 and adds per-slot spawn evidence, rewards groups and the per-levemete battle lists. Unlock quests (65756/66223/66229 and 13 camp quests) are NOT redefined here: use open-levequest.
- `c5-sys-leves`: journal/accept/cancel rules (`LeveJournal.cs`), GuildleveAssignment gates, text rows. Not redefined; this lane is data only and does not touch its register or switch `OF_E27_LEVES`.
- `c5-sys-fates`: FATE catalogue (151 FATE rows) and `FateSession.cs`. FATEs are out of this lane; see its STATUS.

## What exists in our server today (confirmed by grep)
- `grep` over src/, work/original-client-run/*.py, tools/ for HuntingLog / MonsterNote / GuildleveAssignment / LeveWork / BattleLeve / FateContext / FateSession (main tree): only `GuildleveAssignment` as a handler-kind name in `event_packets.py:14` and in `event_flow.py:77` `SCENE_UNSAFE_KINDS` (levemete talk is explicitly not served), plus `fate` as ObjectSpawn field (`event_packets.py:127-132`, docs/original-client-event-packets.md:126). No leve, FATE or hunting-log rules or packets exist. docs/original-client-features.md:200,219,234 mark FATE/hunt markers, hunting log and FATE window UNTESTED / ignore. CONFIRMED: not implemented.
- Reusable today: kill credit, EXP/gil/item packets (E13), AI companions recruited per content, field combat. Missing: a private leve instance, per-slot spawn controller, timer, reward menu.

## Rules-side design (proposal; implementation_choice unless marked)
1. Accept: levemete talk (handler 0x6xxxx, scenes per `guildleveassignment`) -> window lists leves with `ClassJobLevel <= player level` for the NPC's town/category -> accept costs `AllowanceCost` (open-levequest/c5-sys-leves rules: +3 per 12 h, cap 100, <= 16 accepted).
2. Start: warp is not needed for ARR leves (start territory == levemete territory, 161/191 here; 30 Ishgard leves go to territories 397-401). Run inside the LevelStart circle (Level Type 51, radius 4 m on all 191 rows, per-entry `start.radiusM`); player must be inside the circle to begin (client rule is INFERRED, not measured).
3. Spawn per slot: BNpcName verbatim (AGENTS enemy rule), BNpcBase from the slot, level `EnemyLevel`, `NumOfAppearance[0..7]` = enemies per wave (8 waves; wave trigger semantics INFERRED from the column name only). Positions: tier A/B candidates from data/original-client/spawns; C/none need a server choice labelled newly created, placed around the start circle after the owner approves (leves without any evidence stay closed).
4. Objectives: `ToDoNumberInvolved` per slot is the kill/collect target; 381 of 576 monster slots have a target different from the sum of `NumOfAppearance` (so kill target and spawned count must not be conflated; kill credit counts to the target). Sweep = kill target only; Drop = target is event items, each kill rolls `ItemDropRate` (INFERRED from variable use in earlier lane notes). Time limit `Leve.TimeLimit` (20 min on all 191 rows).
5. Reward: item groups with probabilities from LeveRewardItem; gil is 0 on 161 of 191 (sheet), EXP: see OPEN.
6. Party: recruit companions only for the run (AGENTS amendment); same auto-cast rules.
7. Difficulty (`MaxDifficulty` 0-4) and the non-recommended-level penalty: factors UNKNOWN, stay disabled.

## Packets needed vs our packet docs
| Need | Known in our docs? |
|---|---|
| EventStart/EventPlay/EventReturn for handler 0x06 (GuildleveAssignment 393216..393252) | Event framework known (docs/original-client-event-packets.md, handler table :182); the leve scenes are not served |
| Window state: LeveWork[16], allowance count/time, completed bitset (REF offsets 0xE28, 0xFA8, 0xFB0 in work/lane-leves) | NO packet identified (no named opcode in data/original-client/opcodes-tc-7.3.json) |
| InitDirector (ACS 100) with 0x8001<<16 \| leve id, CT 801 reply, DirectorVars 834 (24 B recorded), start/result/return notices | Chain measured for 0x8003 and 0x8006 (docs/original-client-play.md:2050, :3022, :4569; `qb_director.py`); 0x8001 (BattleLeveDirector) UNMEASURED |
| Journal triggers (accept from window, start, abandon, retry, difficulty) | NO client opcodes known |
| Kill credit / enemy spawn / HP | Known (NpcSpawn 198, combat packets, E13) |
| Reward (EXP ACS 7/43, gil, items) | Known for kills/quests; leve reward menu (`GuildleveRewardMenu`) unmeasured |
| Leve target mark on enemies (HowTo 530) | NO packet known |
| FATE start/progress/end, hunting-log update | NO packet known (only ObjectSpawn fate u16) |

## OPEN (not claimed)
- O1 ExpReward = 0 on every battle row: formula unknown (ExpFactor 0.6-2.4 only). Local data search: nothing besides ExpFactor; lane-leves/rules.md section 7 proposal (ExpFactor x base of the same-level craft leve) is a proposal, not used here. Next research: ARR leve EXP tables on the official guide / 灰機 Wiki leve pages (per research-sources).
- O2 Monster placement for 121 leves (and 228 slots) has no evidence; 5 start territories 397-401 (Ishgard) have no spawn dataset; 39 EObj slots have no placement source.
- O3 Meaning of the 10 parameter-only slots (slot 4, `ToDoParam[1]` = 789.. in leves 572, 573, 579, 580, 587, 588, 602, 615, 621, 634) and of the Hunt/Search/Detect/Orb/Round/Guide/Conciliate/Pursuit mechanics (153 leves).
- O4 Levemete 1003888 格瑞斯芙・尚 (West Thanalan, 12 leves) and 1011208 艾洛因 (Ishgard) are not in the client NPC layout export (open-levequest notes the same for 1003888).
- O5 Window/director/journal packets as listed above.
- O6 Rows whose TC sheet text is Japanese (verbatim from the sheet, not edited): leves 514 `獲得任務：装飾用の羽`, 531 `討伐任務：ウルダハ近郊の害虫駆除`, 562 `懐柔任務：発破代わりのボム`. Kept verbatim per the names rule.
- Spawn tiers use the Sapphire 3.3 legacy export and Mappy observations; neither is verified for 7.3.

## What I ran
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 stage/data/original-client/e27-leve/build_e27_leve.py` (REPO_ROOT=repo) -> summary above.
- Same python, `check_e27_leve.py` -> `checks: 7913, failures: 0`; scratch mutation copy (outside the repo) -> failures reported for a moved start position and a changed reward probability.
- `make_patch.py`; `git apply --check work/e27/lanes/leve/leve-0001.patch` from the repo root -> OK (writes nothing).
- Not run: .NET, the game, any server/listener, the live client. Nothing here is client behaviour; no client check was made.

## Shortest live measurements for the open items
1. Levemete talk (one NPC, e.g. 蒂爾尼 1000105 in 148): record EventStart + the packets the client requests before it draws the GuildLeve window; this identifies the LeveWork/allowance packet (O5).
2. After accept, start from the Journal and capture the client opcodes; reply InitDirector 0x8001<<16|541 and read CT 801 / the director-var layout (O5).
3. EXP: one real-play record or guide page for leve 541 (Lv10 battle leve at player level 10): the EXP shown at completion fixes the formula for O1.
