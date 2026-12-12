# E27 lane side-north (庫爾札斯中央高地 155 與 摩杜納 156 的 2.0 支線任務) - STATUS

Labels: MEASURED = read from a local file or installed TC sheet row (file or sheet given); INFERRED = reasoning from those; OPEN = needs a live session or a design decision.
Nothing was run in the client, no server or listener was started, no .NET build, `work/e14/run-suites.sh` not run. The main tree was not touched; only `work/e27/lanes/side-north/` was written (scratch work lived outside the repo).

## Result in one line
Inventory 91 quests -> **76 defined here** (21 registrable, 55 held with exact blockers) + **15 already defined by other lanes** (listed, not duplicated). `register.json` registers 21; nothing in the repo reads the folder, so it is inert until an integrator merges it.

## Files
`side-north.patch` (112 new files, LF; `git apply --check work/e27/lanes/side-north/side-north.patch` from the repo root PASSES, writes nothing). Everything is under `data/original-client/quests/e27-side-north/`:
- `<id>.json` x76 (the playable.json plan shape from the vendored pipeline, plus an `e27` block: hub, blockers, prerequisites with status, NPC presence per territory file, report-scene trades, kill candidates, reference enemies, Lua event items, open items). Rewards: gil, ExpFactor, `originalExp`, items, optional (choice) items, `sheetRewards` (the whole decoded reward block).
- `scenes/<id>.json` x21 (scene maps, only for registrable quests; `mappedForPlay` true for all 21, checked).
- `register.json` (schema e27-side-north-register/1: `register` 21 playable-shaped entries, `registerSceneFiles`, `held` 55, `overlaps` 15, `servedCapabilities`, counts), `inventory.json` (all 91 rows grouped by hub), `sheet-snapshot.json` (every sheet value the checker re-verifies).
- `build_defs.py` (needs the TC install; `--repo --work --out`; regenerates everything byte for byte, verified modulo Windows CR), `check_defs.py` (no TC install), `test_check_defs.py` (22 tests: baseline + 21 negative mutations), `pipeline/` (vendored copies of work/quest-data builder, work/lane-scenes scene mapper, work/e24 plan builder; `PIPELINE-DIFF.txt` lists every changed line: paths from `E27SN_REPO` / `E27SN_OUT` / `E27SN_TC`, `side:` group admitted, plan() kept for blocked quests, `.get` for kills without BNpcName).
- `make_patch.py` is next to this file, not in the patch.

## Selection (MEASURED: data/story/quests-index.json = decoded TC Quest sheet)
issuer territory in {155, 156} AND expansion 新生艾奧傑亞 AND level <= 50 AND not in the main scenario AND section not 職業任務. Result 91: 庫爾札斯支線任務 44, 摩杜納支線任務 34, 第七星曆編年史：水晶塔 8, 武器強化支線任務 3 (黃道武器), 第七星曆編年史：蠻神 1, 支線劇情任務 1 (67017). The 8+1 chronicle quests and the 3 Zodiac quests are non-main, non-class quests, so they are in. MSQ (inMsq) quests of these territories are not (other lanes).
Hubs: the quest sheet has no sub-area; hub = nearest named TC MapMarker (PlaceName verbatim; region-travel markers, 接待室, 塞爾法特爾溪谷, 陸行鳥欄 excluded) to the issuer Level row. World->pixel = +1024 (SizeFactor 100, offsets 0) is INFERRED but checked against the aetheryte marker (1.0 px and 0.0 px away, `mapCheck`).

| 領地 | hub | quests | registrable | held | overlap |
|---|---|---|---|---|---|
| 155 | 白雲崖前哨 | 14 | 3 | 11 | 0 |
| 155 | 巨龍首營地 | 11 | 5 | 6 | 0 |
| 155 | 阿德內爾占星台 | 6 | 1 | 4 | 1 |
| 155 | 天火堡壘群 | 4 | 1 | 3 | 0 |
| 155 | 大審門 | 3 | 2 | 1 | 0 |
| 155 | 披雪大冰壁 | 3 | 1 | 2 | 0 |
| 155 | 女巫崖 | 2 | 0 | 2 | 0 |
| 155 | 秘石塔 | 1 | 0 | 1 | 0 |
| 156 | 第七天堂 | 22 | 2 | 9 | 11 |
| 156 | 聖寇伊納克調查地 | 15 | 4 | 11 | 0 |
| 156 | 羅薇娜會館 | 10 | 2 | 5 | 3 |

## Registrable (21): capabilities all served, no blocker, scene map mappedForPlay, kills have a BNpcName + UI8 counter + spawn dataset group
Served = `cutscene, guild-join, hand-over, scene-zone-move` (event_flow.py:376 = ClientQuests.cs:105; the checker re-reads both). `free` = no previous quest or previous already in playable.json; `chain` = previous quest is held / blocked elsewhere, so the quest is unreachable until that is resolved (prerequisite status is in each file).
Free now (7): 66454 空腹的對龍弩砲, 66526 聖寇伊納克財團, 66528 可恨的駿鷹, 66846 冬日的活動, 66957 身著幻影的男人, 66465 古板的神殿騎士 (after 66460), 66470 獄中的異端 (after 66460).
Chain (14): 66431 (after held 66430), 66435 (after 66426), 66436 (after 66435), 66441 (after held 66440), 66449 (after 66448), 66466 (after held 66464), 66468 (after held 66467), 66482 (after 66477), 66483 (after 66482), 66532 (after held 66527), 66534 (after held 66525), 66739 (after held 66738), 67017 (after 70058), 67094 (after 66235, unlisted).
Hand-over quests (deliver-item step, one event item, switch `OF_QUEST_ALLOW_HANDOVER=1`): 66470, 66532, 66957. 67017 has a trade inside its report scene and its receiver 利斯弗洛 is in another territory; 66431, 66435, 66441, 66449, 66468, 66534 trade inside the report scene as well (same shape as 32 quests already in playable.json, tier A there; `e27.reportTradeScenes`; the NpcTrade answer carrier is OPEN, M2).
Kill quests: 66435 雪地白狼幼獸, 66436 微火, 66466 短尾雕, 66468 毛絲栗鼠, 66483 駿雕, 66528 駿鷹, 66534 泥沼蠑螈 (names read from the quest listener ConditionType 1 value as BNpcName id, label INFERRED as in the repo's own convention; verified verbatim against the BNpcName snapshot; placement = spawn dataset group in 155/156, not a per-quest Level row).

## Held (55) and why (a quest can have several blockers)
| blocker | quests | note |
|---|---|---|
| scene-unmapped | 23: 65552 65553 65554 65700 66424 66428 66434 66437 66438 66467 66471 66479 66480 66481 66484 66486 66525 66535 66536 66736 66737 66844 66845 | step has no scene mapping from the scene mapper |
| scene-order-dp | 14: 66434 66437 66464 66471 66478 66479 66484 66487 66523 66736 66737 66738 67010 67245 | mapped by order alone; measure in the client first |
| capability-eobj-interact | 21 (65700 66031 66424 66428 66434 66437 66438 66464 66467 66471 66478 66481 66484 66487 66523 66525 66535 66536 66736 66737 66738) | EObj / investigate / wait steps: rules have them, the front does not serve them |
| kill-unbound + kill-counter | 21 (66427 66430 66437 66439 66440 66450 66451 66452 66469 66472 66479 66485 66521 66523 66524 66529 66530 66531 66533 66737 67245) | kill BNpcBase has no BNpcName in the quest sheet; see kill candidates below |
| instance-duty | 6 (66030 66738 66844 66845 67010 67095) | instance-entry steps; duties are owned by duty2x-* / duty-* lanes |
| capability-hand-over-multi | 5 (66429 66527 66531 66736 67245) | more than one event item to hand over; trade-multi.json lists only 66207 / 65856 |
| capability-emote | 2 (66424 66847) | |
| class-category-unmodelled | 2 (66958 66959) | ClassJobCategory 33 / 35 (能工巧匠 / 大地使者): CategoryJobs has no crafter or gatherer, so any job could accept |
| unknown-step-type + gate | 65552 | the typer found an unclassifiable step |
| npc-placement | 65968 | receiver 指定地點 (2005120) is not in the placement files |

Kill candidates (INFERRED clue only; rule L2 of work/e25c/tools/kill_bindings.py: legacy layout spawn groups with the same BNpcBase, names verbatim from BNpcName; never opens a quest): a unique name exists in the issuer's territory for 66430 野生巨鱷, 66437 紅角食人魔, 66439/66440 鳥人野爪劍士 + 鳥人彈翼勇士, 66469/66479 蜻蜓飛蜥, 66485 冰元精, 66524 夜蟾蜍, 66529 基迦巨人沙門. No spawn group in the issuer's territory for 66427, 66450, 66451, 66452, 66472, 66521, 66523, 66530, 66531, 66533, 66737, 67245. Every held quest file lists its candidates and the reference-tier (Sapphire capture) enemy pairing separately.

## Overlaps with other lanes (15, not defined here; evidence = that lane's patch file or register.json)
gap-unlock-1: 65630 65893 65966 66677 66752 (its `register`) 66946 67062. gap-unlock-2: 66515 66947 (files) 65632 65894 65896 65967 67061 (held entries, no file). gap-data-2: 66751. Related only (the quest stays defined here): 65552-65554 (open-levequest leve-unlock-table), 66957/66958 (open-glamour dossier, no definition file there), 67094 (open-dye), 66030 66737 66738 66739 66844 66845 67010 67095 (duty2x-c clear sequences), 66528 (c5-sys-hunts), 67017 / 65968 / 66031 (c5-sys-achievements), 65700 (leve lanes). The sibling quest lanes side-shroud, side-lanoscea and side-thanalan define none of our ids; they only name 66441 (side-shroud), 67017 (side-lanoscea, quest 67019 follows it) and 66454 (side-thanalan) as prerequisites of their own quests, and all three are registrable here (66441 and 67017 chain-blocked, 66454 free).

## Rewards (MEASURED from the quest sheet; sums are over the 76 defined quests)
gil 93,490 in total; per quest in `inventory.json`. ExpFactor is the sheet value; `originalExp` = floor(ExpFactor x ScaledQuestXP(Lq) x QuestExpModifier(Lq) / 100) from data/original-client/quest-exp.json (ParamGrow columns MEASURED, formula shape INFERRED community datamining, the same rule RunService.Quests.cs applies; the rules then rescale by career). Item and choice-item (`optionalItems`) names are verbatim TC; the checker compares them with the decoded Quest sheet. Zero-reward quests (66957/66958 give prisms and an item, 67094 gives dyes as choices) are as in the sheet.

## Switches
None. INERT by construction. Enumeration check (grep, not a run): the only recursive scan touching quest files is tools/story/build_quest_scenes.py:260 (rglob over the story pack tables); `AllDirectories` in src has no quest hit; nothing reads data/original-client/quests/e27-*. Registration = merge `register.register` into playable.json with work/e24/quest-tools/merge_install.py (recomputes order / needsTestGrant / prerequisitesInList) and copy `scenes/*.json` to data/original-client/quests/scenes/. `OF_QUEST_ALLOW_HANDOVER=1` is needed on the front for 66470 / 66532 / 66957.

## What I ran (all outside the repo except reading)
1. Vendored pipeline copy -> `build_defs.py --repo D:/Download/remake --work <scratch> --out <scratch>`: 91 records, 91 scene maps, plan() for all, 76 files. Regenerated twice (also from the patch applied in an empty git repo): byte identical modulo Windows CR (core.autocrlf=true writes CRLF on apply).
2. `check_defs.py --repo D:/Download/remake`: 0 issues (re-derives the selection from quests-index.json, compares name / level / issuer / gil / ExpFactor / items / previous with the Quest sheet decode AND the snapshot, kill names with BNpcName, event items with EventItem, hub = nearest marker, exp recomputation, register = file bytes, served literal vs event_flow.py and ClientQuests.cs, NPC placement + Quest handler in npcs/*.json, overlap lane folders, partition counts).
3. `test_check_defs.py`: 22/22 (baseline + 21 mutations: level, gil, exp, name, kill name, unbound kill on a registrable quest, unserved capability, blocker on registrable, held without blocker, held in register, overlap defined here, missing lane, missing inventory row, wrong hub, missing scene, counts, served drift, register drift, snapshot drift, two event items in a delivery, inert flag).
4. `git apply --check` of the patch from the repo root: passes.
Not run: `tools/job_audit/check_enemy_names.py` (it reads main-tree generated sources; the kill names are checked against the BNpcName snapshot instead), any .NET suite, the client.

## OPEN and the shortest live measurement
- Whether the client offers and completes these quests: nothing was played. Shortest: grant the prerequisites with `questgrant` and walk one free quest end to end, e.g. 66454 (accept + report, no prerequisite) at 巨龍首營地, then 66528 (kill 駿鷹) at 聖寇伊納克調查地; `OF_SCENES_NEW=1` is needed.
- Kill binding for the 21 kill-unbound quests: run work/e25d/tools/kill_evidence.py rules over this scope (or one live kill of each candidate NPC and read the BNpcName in the target bar).
- 67017: its report receiver 利斯弗洛 is in another territory and the report scene trades an item; does the front hand-over carrier cover a report-scene NpcTrade (M2, same open point as 32 quests in playable.json).
- Report-scene trades (66431 66435 66441 66449 66468 66534): same M2 point.
- Crafter quests 66958 / 66959: needs a design decision on crafter classes (same as the doh-* lanes).
- `+1024` pixel mapping for hubs is INFERRED (aetheryte check only); hubs are a grouping aid, not a rule input.
- Duty quests (instance-duty) wait for the duty lanes; 66030 / 66738 / 67010 chain into 66739 (registrable, chain-blocked).
