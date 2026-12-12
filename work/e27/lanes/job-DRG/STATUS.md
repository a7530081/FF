# Lane job-DRG: 龍騎士 (DRG) job quests Lv30-50

Patch lane. Nothing outside `work/e27/lanes/job-DRG/` was written. Labels: MEASURED (file / sheet field read), INFERRED, OPEN. Everything here is static data; no client, server or game checks were run, so nothing claims client behaviour.

## What it delivers
- `patch/0001-job-DRG-quest-definitions.patch` (11 new files, `git apply --check` from the repo root: OK; also applied into an empty scratch repo and re-checked there: 365 checks pass):
  - `data/original-client/quests/e27-job-DRG/<questId>.json` x9: the e25d definition object of each quest (byte-equal fields, same shape as `definitions-e25d.json` / `trial/*.json`) plus one added key `e27` with: requirement detail, rewards detail incl. granted actions / other reward / items with TC names and ids, unlockParams, step types, needed and unserved capabilities, exact blockers (each labelled), quest-battle and duty ids, sources.
  - `data/original-client/quests/e27-job-DRG/register.json`: `register` is EMPTY (see below), `held` (9 rows, blocker codes), `outsideRangePrerequisites` (4 rows).
  - `tests/e27-job-DRG/check_job_drg.py`: 365 checks (names/levels/NPC ids verbatim against `class-LNC-DRG.json`; base fields equal `definitions-e25d.json`; reward actions equal `evidence/jobs/quest-locked-actions.json`; kill names equal `kill-bindings-e25d.json`; unserved capabilities = needed minus the served set read from BOTH `ClientQuests.cs:105` and `event_flow.py:374`; nothing registered that is not fully served; every blocker labelled; only expected files in the folder). A mutation (renamed 龍眼) fails it.
- `build_lane.py` (regenerates `stage/` from the repo data; read-only on the repo), `stage/` (the exact tree the patch adds).

## Switches
None. The files are not referenced by any loader, `playable.json` or `OF_*` flag (inert). They are inventory + blocker data. The integrator may read `register.json`; its `register` list is empty on purpose.

## Why nothing is registerable
FrontServedCapabilities = {cutscene, guild-join, hand-over(needs OF_QUEST_ALLOW_HANDOVER=1), scene-zone-move} (MEASURED ClientQuests.cs:105, event_flow.py:374). Every one of the 9 quests needs at least one more: event-enemies, eobj-interact, quest-battle or instance-duty (MEASURED `capabilities` in definitions-e25d). A lane may not edit shared lists, so no `playable.json` rows were authored.

## Inventory (TC names verbatim; chain order from `class-LNC-DRG.json` previousQuests, MEASURED)
Chain: 65974 功勳卓越之人 (Lv25, outside range) -> 65975 -> 66603 (also needs MSQ 66049 青葉的思考 Lv20) -> 66604 -> 66605 -> 66606 -> 66607 -> 66608 -> 66658 / 67225.
`classJobRequiredId` (MEASURED): 65975 and 66603 need LNC (4); 66604 onward need DRG (22). 66603 `classJobCategory1` is null (no second-class requirement in this sheet).

| id | name | Lv | issuer -> receiver | steps (seq:type) | capabilities needed (unserved) | rewards (client-sheet) |
|---|---|---|---|---|---|---|
| 65975 | 勇氣的證明 | 30 | 伊維因 (133 格里達尼亞舊街) -> 伊維因 | 0 accept; 1 interact-eobj 傷痕累累的長槍 (2000924, 中央林區); 2 talk 追趕富爾克 (北部林區); 2x quest-battle (QB 9, QB 10); 255 report | eobj-interact, quest-battle | 白鋼長槍 (1845); choose 巨蟾蜍革皮甲 3100 / 白鋼角盔 2753 / 巨蟾蜍革護臂 3597 / 巨蟾蜍革腿甲靴 3827 / 亞拉戈銀幣 x3 (5825); action 猛槍 (85); expFactor 400 |
| 66603 | 龍眼 (job unlock) | 30 | 伊維因 -> 雅伯里克 (155 庫爾札斯中央高地, 1006748) | 0 accept; 1 talk 雅伯里克; 2 talk 洛熱當雷爾 (1007564); 3 talk 伊德里斯唐 (1006375, 北部林區); 4 talk 洛熱當雷爾; 5 kill (event enemy 翼蜥母體) + 篝火 eobj; 255 report | event-enemies | action 跳躍 (92); otherReward 龍騎士之證 (13); unlockParams UNLOCK_IMAGE_CLASS 57, HOW_TO_CLASS_CHANGE 10, HOW_TO_JOB 94, UNLOCK_IMAGE_JOBCHANGE 1207; expFactor 400 |
| 66604 | 戰神之槍 | 35 | 雅伯里克 -> 雅伯里克 | 1 kill+talk 布呂斯蒙 (1007856; event enemy 馴養的死亡凝視); 2 talk 布呂斯蒙; 255 report | event-enemies | action 迴避跳躍 (94); expFactor 400 |
| 66605 | 無法抹消的爪痕 | 40 | 雅伯里克 -> 雅伯里克 | 1 kill+talk 厄絲蒂安 (1007857; 流浪禍蛛蠍 + 流浪靈蛛蠍); 2 talk 厄絲蒂安; 255 report | event-enemies | action 死天槍 (86); expFactor 400 |
| 66606 | 雙龍邂逅 | 45 | 雅伯里克 -> 雅伯里克 | 12 steps: 1 wait-at-location (指定地點 2002423, area row radius 103); 2 talk; 3/5/7 kill+talk 布呂斯蒙/厄絲蒂安/布呂斯蒙 (無言劍士, 巨人囚徒, 基迦囚徒); 4/6/8 gear hand-outs; 9 talk; 10 kill+eobj (灰酌雷蛟); 255 report | eobj-interact, event-enemies | expFactor 200 only |
| 66607 | 邪龍之聲 | 45 | 雅伯里克 -> 雅伯里克 | 1 kill+interact-eobj (指定地點 2002425; 太古龍鳥); 255 report | event-enemies | action 龍翼滑翔 (36951); expFactor 200 |
| 66608 | 蒼天之龍騎士 | 50 | 雅伯里克 -> 雅伯里克 | 1 enter-area (和艾斯蒂尼安會合, area row radius 203); quest-battle QB 72 (territory 316, 雅伯里克 ally layout); 255 report | eobj-interact, quest-battle | 騰龍戰鎧 (3223), 真龍裝備箱（品級90） (20645); action 龍炎衝 (96); expFactor 400 |
| 66658 | 復甦的上古武器（穿心槍蓋博爾格） | 50 | 蓋羅爾特 (1003075, 北部林區) -> 蓋羅爾特 | 19 steps: eobj 寶箱; 7 deliver-item steps; 6 instance-entry steps (cfc 74 死化奇美拉討伐戰, 14 邪教駐地無限城古堡, 75 海德拉討伐戰, 59 真 伊弗利特殲滅戰, 61 真 迦樓羅殲滅戰, 60 真 泰坦殲滅戰, all as DRG); counted kill 風揚豪放猛士 / 風揚敏捷戰士 / 風揚迷霧術士 x8 each; talk 羅薇娜 (摩杜納) | eobj-interact, hand-over, instance-duty | 穿心槍蓋博爾格 (1885) |
| 67225 | 飛躍極限 | 50 | 雅伯里克 -> 雅伯里克 | 1 kill+talk 負傷的龍騎士 (1013437; event enemy 部落高速飛龍); 255 report | event-enemies (scene-zone-move is served) | gil 702, expFactor 400 |

Skills granted by this chain (MEASURED `evidence/jobs/quest-locked-actions.json`, `class-LNC-DRG.json` rewards): 猛槍 85 (65975), 跳躍 92 (66603), 迴避跳躍 94 (66604), 死天槍 86 (66605), 龍翼滑翔 36951 (66607), 龍炎衝 96 (66608). 迴避跳躍 and 龍翼滑翔 have `catalogAbilities: []` (not in the engine catalog; no spec use). The same file also lists 龍炎昇 36953 (Lv92) with quest 66608 (Action.UnlockLink, MEASURED); that is a Lv92 action tied to a Lv50 quest, kept as an OPEN note, not acted on.

## Exact blockers (all in each file's `e27.blockers`, labelled)
- capability-not-served: event-enemies (66603, 66604, 66605, 66606, 66607, 67225), eobj-interact (65975, 66606, 66608, 66658), quest-battle (65975 QB 9/10, 66608 QB 72), instance-duty (66658, six duties). MEASURED.
- scene-map-order-dp: scenes of steps listed per quest are aligned by order alone (66603 steps 1-5, 255; 66606; 66607; 66658 step 1; 67225). INFERRED alignment, measure in the client.
- eobj-placement-unknown: EObj ids without a Level row (66603 2002421 [used in every step] / 2002420 篝火 / 2002422; 66606 2002423, 2002424; 66607 2002425; 66608 2002426; 66658 寶箱 2002494; 67225 2005704; 65975 2001842, 2001843). OPEN.
- enemy-name-inferred: all event-enemy BNpcName pairings are T3 community (Garland sole pairing) or legacy-layout INFERRED, not a quest-sheet link: 1928 -> 翼蜥母體, 58 -> 馴養的死亡凝視, 11 -> 流浪禍蛛蠍, 1931 -> 流浪靈蛛蠍, 1932 -> 無言劍士, 1933 -> 巨人囚徒, 1934 -> 基迦囚徒, 1929 -> 灰酌雷蛟, 1930 -> 太古龍鳥, 4478 -> 部落高速飛龍; 66658 counted kills 748/749/750 INFERRED. Names are verbatim from the TC sheet via the existing bindings; placements are not client-verified (AGENTS.md rule: check the displayed name in the client).
- quest-battle: QB 9, 10, 72 entry placement unknown, enemy skill schedule / waves / win-lose / timer not in any source; the `quest-battles/*.json` layouts are Sapphire reference candidates (adapted). OPEN.
- npc-placement-missing: 67225 ENpc 1013437 負傷的龍騎士 has no Level row (INFERRED id).
- event-items-unresolved: scene maps list event item ids (66606 2000814, 2000815; 66607 2000824; 66658 seven ids); the 〔…〕 macro names are not resolved to Item rows. OPEN.
- job-or-equip-condition (66658 steps 4, 7, 10, 12, 15-17): "as DRG" / "equipped X" conditions; how the server must check them is not decoded. OPEN.
- hand-over-needs-switch (66658): served only with OF_QUEST_ALLOW_HANDOVER=1.
- 66606 step 1 wait-at-location has no capability of its own in the front (maps to eobj-interact in the definitions); 66607 step 1 "吹〔…〕" (blow ...) use-item/emote not identified. OPEN.

## Outside range, still prerequisites (register.json `outsideRangePrerequisites`)
65974 功勳卓越之人 Lv25 (eobj-interact, event-enemies; tier A); 66049 青葉的思考 Lv20 (MSQ, cutscene; data-ready); 65964 希望的燈火 Lv50 (MSQ, cutscene; prerequisite of 67225); 66241 傳說中的武器工匠 (prerequisite of 66658): OPEN, not in `definitions-e25d.json` or `index-quests.json`, name only from the 66658 previousQuests entry.

## Notes for the integrator
- 66608 already has a row in `playable.json` (tier D, listed-held, eobj-interact + quest-battle); the lane file adds detail only, do not add a second row.
- `evidence/jobs/quest-lock-interim.json` marks 65975, 66603, 66605, 66608 as interimSatisfied (skills not blocked meanwhile); this lane did not change that.
- When one of these capabilities becomes served, rerun `build_lane.py` then the checker: `capabilitiesUnserved` shrinks and any quest whose capabilities are all served is flagged by the checker ("would be servable: move it to register").

## Ran / could not run
Ran: `build_lane.py`, `check_job_drg.py` (365 pass; mutation check fails as expected), `git apply --check` on the real repo, real apply into an empty scratch repo (CRLF from autocrlf is tolerated by the checker).
Did not run: any .NET build or test, `tools/job_audit/check_enemy_names.py`, any client/server. No client evidence exists for any of these quests.

## Questions only a live session can answer
1. What do EObj 2002421 (present at every step of 66603) and 2002422 do, and where are they?
2. Do the eventually served event enemies show the TC names above on the name plate (all pairings are INFERRED)?
3. For 66608/65975, how does the YesNoQuestBattle entry appear and what are the QB 72 / 9 / 10 waves and timers?
4. How are the "as DRG / equipped" conditions of 66658 enforced by the original client, and which event items are granted at 66606 steps 4/6/8?

## FINAL pass
FINAL pass 2026-12-12: see FINAL/READY.md. build_lane.py now derives the ClientQuests.cs / event_flow.py line labels from the files. The event_flow.py label is now 376 (was 374). The only data change is the 66658 blocker label. Checker 365/365 after a real apply in scratch.
