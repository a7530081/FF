# Lane job-BRD (吟遊詩人 job quests Lv30-50 plus prerequisites) - STATUS

Result: DATA-ONLY patch. 11 per-quest definition files + register.json + builder + checker. Nothing is registered: **0 of 11 quests need only served capabilities** (front serves `cutscene, guild-join, hand-over, scene-zone-move`; MEASURED work/original-client-run/event_flow.py:374). Nothing was run in a client or server.

## Files
- `job-BRD.patch` (14 new files, no edits to existing files; `git apply --check` from repo root: OK)
  - `data/original-client/quests/e27-job-BRD/<questId>.json` x11: top level = the playable-shaped record copied verbatim from `definitions-e25d.json`, plus one extra key `e27` (full class-file reward incl. action / 吟遊詩人之證 / unlockParams, prerequisite names, step table, quest battles, instances, kill bindings with evidence tier, skill gates, missing capabilities, blockers). QuestCatalog reads named properties only, so the extra key is inert (INFERRED from ClientQuests.cs LoadCore; not loaded here).
  - `data/original-client/quests/e27-job-BRD/register.json`: `enabled:false`, `register: []`, `held: [11 entries with missing capabilities]`.
  - `tools/e27-job-brd/build_job_brd.py` (regenerates the data from the repo files; read-only on sources) and `check_job_brd.py`.
- Switches: none. Files are not referenced by playable.json, the front or the host, so they are inert until the integrator merges an entry.

## Chain inventory (sources: class-ARC-BRD.json "class file", definitions-e25d.json "defs"; labels MEASURED unless noted)
Prerequisite outside the lane: 66049 青葉的思考 (MSQ, in playable.json), 65964 希望的燈火 (MSQ Lv50, in playable.json), 66241 傳說中的武器工匠 (Lv50, issuer ENpc 1005021; absent from index-quests/definitions; present in items/quest-rewards.json and job-quests.json catalogue only).

| id | TC name | Lv | issuer -> receiver (territory) | previous | steps (types) | battle / duty | reward (class file) | caps missing |
|---|---|---|---|---|---|---|---|---|
| 65606 | 射向黑暗之箭 | 20 | 呂西安娜 -> 呂西安娜 (132) | 65604 | accept, talk 巴斯卡隆(153), eobj x3, wait-at-location, eobj, talk, quest-battle, report | QB 5 | 高速榆木短弓 + choice (5 items) | eobj-interact, quest-battle |
| 65607 | 霧中的歧路 | 25 | same | 65606 | accept, talk 西爾瓦爾, talk 蕾伊・阿里亞珀, wait-at-location(153), talk 蕾伊(148), QB, report | QB 4 | 革裝榆木長弓 + choice | eobj-interact, quest-battle |
| 65612 | 毫無迷惘的眼瞳 | 30 | same | 65607 | accept, talk 西爾瓦爾(153), eobj 指定地點 (骨製警笛), QB x2, report | QB 2, 3 | 梣木騎兵弓 + choice; action 風蝕箭 (113) | eobj-interact, quest-battle |
| 66621 | 詩與弓交織的旋律 (job unlock) | 30 | 呂西安娜 (132) -> 讓泰爾 1006750 (153) | 65612 AND 66049 | accept, talk 讓泰爾, talk 普庫諾・珀奇 (153), eobj 被盜的貨箱, investigate, report | none | no items; action 賢者的敘事謠 (114); QuestRewardOther 吟遊詩人之證 (14, soul crystal item 4546); unlockParams HOW_TO_CLASS_CHANGE 10, HOW_TO_JOB 94, UNLOCK_IMAGE_CLASS 58, UNLOCK_IMAGE_JOBCHANGE 1207; unlocksJob BRD | eobj-interact |
| 66622 | 弓兵的戰歌 | 35 | 讓泰爾 -> 讓泰爾 (153) | 66621 | accept, kill (event enemies 徘徊之魂 x3 Level rows, terr 137), report | none | action 光陰神的禮讚凱歌 (3561) | event-enemies |
| 66623 | 光陰神的境地 | 40 | same | 66622 | accept, kill (公洞山羊 / 母洞山羊, terr 145), report | none | action 軍神的讚美歌 (116) | event-enemies |
| 66624 | 罪孽深重的愚者 | 45 | same | 66623 | accept, eobj 指定地點 2002367 (terr 154), QB 77, report | QB 77 (terr 321) | action 死亡箭雨 (117); ExpFactor 200 | eobj-interact, quest-battle |
| 66625 | 渴求淨罪之地 | 45 | same | 66624 | accept, eobj 舊麻袋 x4 (terr 138/153/147/152), report | none | ExpFactor 200, no action | eobj-interact |
| 66626 | 生命的讚歌 | 50 | 讓泰爾 (153) -> 讓泰爾 1007891 (155) | 66625 | accept, eobj 指定地點 (155), QB 78, report | QB 78 (terr 322) | 詠詩襯衫, 賦詩裝備箱（品級90）; action 戰鬥之聲 (118) | eobj-interact, quest-battle |
| 66661 | 復甦的上古武器（月神之弓） | 50 | 蓋羅爾特 1003075 (154) | 66626 AND 66241 | 19 steps: eobj, deliver-item x7, instance-entry x6, kill x3 (胖嘟嘟的莫古利 context), talk 羅薇娜(156) | duties cfc 74, 14, 75, 59, 61, 60 | 月神之弓 (1955), ExpFactor 0 | eobj-interact, hand-over(served), instance-duty |
| 67249 | 一路向西 | 50 | 讓泰爾 (153) -> 桑松 1014208 (418) | 66626 AND 65964 | accept, talk x3 (132/204), kill+rescue 桑松 (152), talk x2, report | none | gil 714, ExpFactor 400 | event-enemies (+ cutscene served) |

EXP amounts are not recovered (class file `expAmountNote`: ParamGrow formula); only ExpFactor is a sheet value.

## What the data says about skills (MEASURED evidence/jobs/quest-gates-applied.json + class file jobQuest)
brd.mages_ballad <- 66621, brd.wardens_paean <- 66622, brd.armys_paeon <- 66623, brd.rain_of_death <- 66624, brd.battle_voice <- 66626; arc.windbite <- 65612. The checker verifies each reward action id equals the jobQuest unlockAction and the gate table.

## Blockers (per quest in each file's `e27.blockers`; summary)
1. `eobj-interact`, `quest-battle`, `event-enemies`, `instance-duty` are not served by the front (OPEN: no live test of any of them on this route). Registering any quest now would stall it (the front keeps unserved capabilities off the offer list).
2. Scene dispatch is order-dp or ambiguous for most steps (class file completeness / playable-blocked-e25d). Needs a live session to measure.
3. Kill binding evidence: 66622 (徘徊之魂 2051) and 67249 (古橡樹妖 4074) are T3 community pairings (kill-bindings-e25d.json, INFERRED); 66623 names rest on legacy layout spawn groups. AGENTS.md demands BNpcName with placement evidence -> held.
4. 66621 job unlock: the grant of the 吟遊詩人之證 / job change from `otherReward` has no verified rules hook (ClassAdvance.cs only has ids to ARC Lv15; OPEN).
5. 67249: receiver NPC 桑松 (1014208, territory 418) has no placement file entry. 66661: duties not built, 66241 not indexed.
6. Quest battles 2-5, 77, 78: layout rows exist (pack-reference) but enemy skill schedules, waves, win/lose, timers are in no source.

## Ran / could not run
Ran: `build_job_brd.py` and `check_job_brd.py` (OK, 11 quests, register 0, held 11), a tamper test (renamed quest -> checker FAILED as expected), `git apply --check` (OK). Python = venv with -I -B -X utf8. No .NET build was needed (no C# touched), none started.
Could not run: any client/server/front test; QuestCatalog load of the new files (not tried, so "inert extra key" is INFERRED).

## Questions only a live session can answer
- Which scene plays per interaction in 66621 steps 2-4 and 66661 (order-dp / shared scenes).
- Whether the front can serve EObj `指定地點` triggers and the 吟遊詩人之證 job grant on this route.
- Actual kill counts and spawn behaviour of the event-enemy ambushes (66622, 66623, 67249).

## Integrator note
When a capability becomes served, rerun `build_job_brd.py`: quests whose missing list is empty appear in `register.json` `register`; merge their top-level record (without `e27`) into playable.json.
