# E27 lane x-hw-4: Heavensward main story (蒼天), slice 4 of 4 (stations 105-138, 67769 to 67895)

Engineering data only. Nothing was played in the original client. No game, server or listener was started; git was used read-only. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result in four lines

- Scope: stations **105-138** of the 138-quest Expansion 1 main story, 34 quests, 67769 藏悲痛於心中 to 67895 命運的止境 (all Lv60; JournalGenre 4 龍詩戰爭終章 x15 = 67769-67783, genre 5 龍詩戰爭尾聲 x19 = 67877-67895). None is in playable.json or definitions-e25d.json (MEASURED).
- **2 quests registered** (new definition + scene-map files): 67886 靈魂繼承者 and 67891 路易索瓦的得意門生. Each needs only talk/report steps in served territories, and no assigned scene ends faded out; every dispatch is derived from data (see section 3), none was played. 67889 四國會談 and 67892 出人意料的幫手 were registrable by count/name but are kept OPEN by the fade rule (section 3b).
- **32 stay OPEN**, each with its exact blockers in `register.json` `notRegistered` (checker-verified): scene dispatch not derivable 27x, closed capability 21x, unserved territory 19x, duty 5x, quest battle 3x, scene feature 4x, objective 1x (a quest can have several).
- **Territories not served by our server (17 TerritoryType rows, listed once in section 5)**: the Ishgard/Coerthas west and Dravania rows 397, 419, 433, 398, 400, 428, 463, plus duty/event rows. 397 庫爾札斯西部高地 alone blocks 8 quests. Walking the slice from its start stops at st105 (67769, territory 397/463).

## 1. Order and slice

- **Order (MEASURED):** Quest rows with Expansion 1, JournalGenre 3/4/5, present in ScenarioTree, sorted by (ScenarioTree.Column6, id) = 138 quests. `build_x_hw_4.py` reads the installed TC sheets (Quest, ScenarioTree) directly and asserts that the order, names, levels and PreviousQuest of all 34 slice quests equal the projections in data/story/quests/quests. Same method and result as work/codex/hw-base/routes/main.json (that file's 138 ids are identical; only used as a cross-check, the order was re-derived).
- **Split (INFERRED convention):** `divmod(138, 4)` gives sizes 35, 35, 34, 34, the first slices take the extra quest (same rule as lane x-hw-3, work/e27/lanes/x-hw-3/build_xhw3.py:58-61). Slice 4 = positions 105-138. Previous slice's last quest: **67768** (position 104, the last quest of slice 3).
- **Chain (MEASURED, checked):** inside the slice each quest's PreviousQuest is exactly the station before it (join "all"). Stations 105-119 are genre 4 (67769 to 67783), then 67877 requires 67783, genre 5.
- Station numbers are 1-based positions in the 138-order. They are not the ARR station numbers of work/e26/plan/msq-c.md.

## 2. Patch

`0001-e27-x-hw-4.patch`: NEW files only, sha256 `12246184207b7784772707804ef0aec15b421c3f11ff4aa8b756065106cd88ef`. `git apply --check` from the repo root: **exit 0 for all files (git apply --check from the repo root, HEAD 71cdfea5)**.

| File | Content |
|---|---|
| `data/original-client/quests/e27-x-hw-4/{67886,67891}.json` | Playable-entry-shaped definitions (shape of work/e25c/tools/build_playable_e25c.py plan(), validated against playable.json entries). `needsTestGrant` and `prerequisitesInList` set; `order` NOT set (the integrator sets it); extra key `e27` with status and sources. |
| `.../scenes/{67886,67891}.json` | NEW scene maps in schema original-client-quest-scenes/1 (SceneDocs reads only `quests/scenes/<id>.json`, so the integrator copies them). |
| `.../register.json` | `quests[]` (2), `installed[]` (0), `notRegistered[]` (30 with `blockerKinds` and `blockers`), `unservedTerritories[]` (17 TerritoryType rows from the sheets), `duties[]` (5), `questBattleIds[]` (3), `merge` steps. |
| `tools/original-client/quests/e27_x_hw_4/{core,check,test_check}.py` | The data logic (core.py), the read-only checker and 19 plain-assert checks (11 negative mutations). Same folder convention as lanes msq2x-21-23 and x-hw-3. |

**Switches / inertness:** no switch is added; the folder is inert until merged. MEASURED by the checker and test (`inert`): no `.cs` or `.py` under src/ or work/original-client-run/ names `e27-x-hw-4`. Once merged, the quests need `OF_SCENES_NEW=1` like the other post-2.0 quests (their multi-target steps have empty `scenes[]` that are filled from `interactions[]` only in that mode, event_flow.py QuestPlans).

**Merge steps** (also in register.json `merge`): append the two files to playable.json and set `order`; copy `scenes/<id>.json` to `data/original-client/quests/scenes/`; run `check.py --merged` and `test_check.py`. Regenerating playable.json from definitions-e25d.json drops the merge.

**Hazards for the integrator (MEASURED by reading, not by running the client):**
- Confidence values are `structure` (QuestOffer/QuestReward scene) and `order-exact` (SceneDocs rank 2, scene_flow.py SceneDocs.interaction). No rank below 2 is used.
- `sceneDispatch` is `inferred` (an existing playable.json value; no value `order-exact` exists there). `groups` is `['msq:heavensward']` by analogy with the `msq:<city>` strings of lane msq2x-21-23 (x-hw-3 registers no definition with a group, so no sibling value exists); INFERRED naming.
- `readiness.mappedForPlay` is true but `mappedButUnconfirmed` is true: no scene was observed.
- 67891 and 67886 have previous quests that are not in the list (a duty and a quest battle): grants `67890` (for 67891) and `67885` (67886).
- `todos[].counter` is `UI8AL`/`counterMax 0` as in the ARR talk steps; the Lua counter of these quests was not read (INFERRED).
- Level: the front refuses a quest while mirror level < 60 (event_flow.py _available); the level ramp to 60 is OPEN as in msq-c.

## 3. Evidence for the registrations (67886, 67891)

**Method (core.py `validate_alignment`)** - all MEASURED-static, nothing run in the client:
1. Slots are the Quest sheet listener rows (projection `objectives.sequences`, in row order; cross-checked against work/codex/hw-base/abilities/quests.json raw rows: same actor ids, same spawn sequences for every row of the four quests).
2. Candidate scenes are the decoded script's scenes (data/story/scenes/<id>.json) that have talk lines and are neither QuestOffer nor QuestAccepted, in numeric order. Cutscene-only and empty scenes are not candidates.
3. **Rows == candidate scenes in count, paired in order** - this is exactly the mapper's own `order-exact` rule (work/lane-scenes/scene_mapper.py header). Where the IsAcceptEvent hook lists the same rows (same count, actor values and sequences: 67886, 67891, 67892) that is recorded as extra corroboration; for 67889 the hook omits the two middle rows (it lists 4 of 6) and the rows still equal the scenes (6 = 6).
4. Every pair is checked against the scene's speaker keys: a key whose script.speakers entry is joined by data to the row's name = `name`; a scene whose only keys have no data join = `unjoined` (order only); named speakers that exclude the row = `conflict` (none occurs). Counts (name / unjoined / conflict over all rows incl. chatter): 67886 18 / 11 / 0; 67891 11 / 2 / 0.
5. The seq-255 target must land on the scene that calls QuestReward (structure). Accept = scenes 0 (QuestOffer) and 1 (QuestAccepted) (structure).
6. The scene-record constructor (`core.scene_record`) equals 4381 of 4566 HEAD records of role offer/accepted/reward/talk/empty-handler without trade scenes (the differences are speaker keys and fade flags of the older decoder; none of the four quests' assigned scenes contains popup_message, log_message, yes_no, equip, trade, staff_roll or gimmick; MEASURED by the checker's blocker rules).

| Quest | Steps / dispatch (seq: actor -> scene, confidence) | Weakest link (INFERRED) | OPEN |
|---|---|---|---|
| 67891 路易索瓦的得意門生 | accept 阿爾菲諾 (152, Level 6471038) scenes 0/1; R 阿莉塞 (351, 6472113) scene 7 (structure, QuestReward); 12 chatter rows scenes 2-6, 8-14 | none: both completing scenes are structural | reward item 管弦樂琴樂譜：永遠的離別; nothing else |
| 67886 靈魂繼承者 | accept 阿爾菲諾 (146) 0/1; seq 1 阿莉塞 (146) scene 5; seq 2 帕帕力莫 (146) scene 7; seq 3 阿爾菲諾 (351) scene 10; R 阿爾菲諾 (351) scene 16 (structure) | scene 7 mixes PAPALYMO (no data join) with ALPHINAUD/YDA/GUNDOBALD: order only | cutscene scenes 11 (after scene 10?) and 17 (after the reward) unassigned; reward item 迷你穆恩布瑞達; 25 chatter rows recorded only |

Rules probe against the HEAD rules (`git archive HEAD src` of commit f353b0fe into scratch, the lane dotnet; `git diff --stat f353b0fe 6c1f9cba -- src data/original-client/quests work/original-client-run` is empty, so it is also the rules of 6c1f9cba; uncommitted working-tree edits of the writer agent are not covered; 0 warnings, 0 errors; `smoke-dotnet/`, output in `probe-output.txt`): QuestCatalog.Load accepts the two entries; AcceptBlock gives `prerequisite` before the previous quest, `level` at Lv59, `ok` at Lv60; Talk on the wrong NPC gives `wrong-npc`; the talk targets advance the sequence (67886 1 -> 2 -> 3 -> 255); completing at the receiver is `ok`. `Reachable` is False for all (previous quests not installed), as expected. This is engineering output, not client behaviour.

```
== 67891 路易索瓦的得意門生 L60 steps=0:accept,255:report caps=[] prev=[67890] reachable=False
  accept without prev: prerequisite
  accept lv59: level
  accept lv60: ok
  accepted seq=255
  complete at receiver: ok
== 67886 靈魂繼承者 L60 steps=0:accept,1:talk,2:talk,3:talk,255:report caps=[] prev=[67885] reachable=False
  accept without prev: prerequisite
  accept lv59: level
  accept lv60: ok
  accepted seq=1
  seq 1: receiver talk too early -> ok=False reason=wrong-npc
  talk 1017768 ok=True reason= seq=2
  seq 2: receiver talk too early -> ok=False reason=wrong-npc
  talk 1017771 ok=True reason= seq=3
  seq 3: receiver talk too early -> ok=False reason=wrong-npc
  talk 1017775 ok=True reason= seq=255
  complete at receiver: ok
```

## 3b. Fade rule and why 67889 and 67892 are OPEN (MEASURED on the decoded scripts; client behaviour not observed)

Rule (core.blockers, enforced by check.py and one negative test): a quest is not talk-only if (a) an assigned scene ends with a FadeOut (its last `fade` step), and the next scene number is a cutscene scene that the dispatch leaves undispatched (shape of msq-c st122 66056, a stall); or (b) an assigned scene fades out without a fade-in (the mapper's needsFadeOrZoneMove, build_playable_e25c.py:179 -> capability scene-zone-move); or (c) the quest has TERRITORYTYPE params. HEAD precedent: 2 of 842 played scenes in playable.json have shape (a), 99 end in FadeOut with no undispatched cutscene after.

| Quest | assigned scene (fade flags) | undispatched cutscene | POPRANGE / TERRITORYTYPE | decision |
|---|---|---|---|---|
| 67891 | 0, 1, 7: fadeOutWithoutFadeIn False, scene 7 has FadeOut+FadeIn pairs, last fade FadeOut with no cutscene scene in the script | none | none / none | registered |
| 67886 | 0, 1, 5, 7, 10, 16: fadeOutWithoutFadeIn False; scene 7 ends FadeOut but scene 8 is a talk scene | 11 (follows scene 10, which has no fade), 17 (follows the reward) | POPRANGE0/1 (the decoded scenes do not reference POPRANGE; role unknown) / none | registered; cutscenes 11, 17 and the POPRANGE role OPEN (live check below) |
| 67892 | scene 1 (accepted) ends FadeOut; scene 3 hasFade False | 2 (follows scene 1) and 4 | POPRANGE0/1 / none | OPEN: scene 1 ends faded out, cutscene 2 not dispatched |
| 67889 | scene 4 ends FadeOut | 5 (follows scene 4) | POPRANGE0 / none | OPEN: scene 4 ends faded out, cutscene 5 not dispatched; also 4 choice reward items (蒼天蛋奶酒, 嫩炒蛋, 煙燻肉蛋醬拌麵, 亞拉戈銀幣) and no choice window |

The dispatch of both OPEN quests is otherwise derived the same way as 67886 (rows == scenes; speaker-name checked), recorded in `register.json` `notRegistered[].blockers`. If the live check shows the front plays an unassigned cutscene after a FadeOut correctly, remove the rule hit and register them.

## 4. Inventory of the 34 quests

Columns: station = 1-based position in the 138-order; steps = seq:kind[targets] (R = seq 255 report; kinds from ToDo target roles: `talk` ENpc target, `area` Level type 51 marker, `interact-eobj`, `kill`, `standby`, `deliver-item`, `equip-objective`); territories with `*` are not served (no data/original-client/npcs/<t>.json, MEASURED); caps = capabilities the quest needs (closed ones in bold; served set = guild-join, scene-zone-move, hand-over, cutscene = ClientQuests.cs:101 and event_flow.py:370 at HEAD). `cutscene` appears when the script has PlayCutScene; a served capability alone does not make a quest registrable here (the cutscene scenes are not dispatched).

| st | id | TC name | Lv | issuer -> receiver | steps (seq:kind[targets]) | territories (*=not served) | caps (closed in bold) | duty / QB | status |
|---|---|---|---|---|---|---|---|---|---|
| 105 | 67769 | 藏悲痛於心中 | 60 | 阿爾菲諾@463 -> 露琪亞@397 | 1:talk[神殿騎士團的衛兵] R:talk[露琪亞] | 397 庫爾札斯西部高地*, 418 伊修加爾德下層, 463 瑪托雅的洞穴* | cutscene [zone-move hints: POPRANGE x1; scenes ending FadeOut [6]] | - | OPEN: scene-dispatch, unserved-territory |
| 106 | 67770 | 嚮往和平 | 60 | 露琪亞@397 -> 阿圖瓦雷爾@397 | 1:talk[平民男子/羅思/雷德沃爾德] R:talk[阿圖瓦雷爾] | 397 庫爾札斯西部高地* | - [zone-move hints: scenes ending FadeOut [23]] | - | OPEN: scene-dispatch, unserved-territory |
| 107 | 67771 | 不許偷懶！ | 60 | 艾馬內蘭@397 -> 艾馬內蘭@397 | 1:area+kill 2:talk[艾馬內蘭] 3:area R:talk[艾馬內蘭] | 397 庫爾札斯西部高地* | **eobj-interact**, **event-enemies** | - | OPEN: scene-dispatch, unserved-capability, unserved-territory |
| 108 | 67772 | 愉快的宴會 | 60 | 艾馬內蘭@397 -> 桑克瑞德@397 | 1:talk[桑克瑞德] 2:talk[女性工匠/若斯盧/貴族男子] R:talk[桑克瑞德] | 397 庫爾札斯西部高地* | cutscene, scene-zone-move [zone-move hints: POPRANGE x1; fade-out-no-in scenes [1, 2]; scenes ending FadeOut [1, 2]] | - | OPEN: scene-dispatch, unserved-territory |
| 109 | 67773 | 於事無補 | 60 | 桑克瑞德@397 -> 桑克瑞德@397 | 1:talk[露琪亞] 2:area R:talk[桑克瑞德] | 397 庫爾札斯西部高地* | cutscene, **eobj-interact** [zone-move hints: scenes ending FadeOut [6]] | - | OPEN: scene-dispatch, unserved-capability, unserved-territory |
| 110 | 67774 | 心靈的選擇 | 60 | 桑克瑞德@397 -> 桑克瑞德@418 | 1:standby+talk[艾默里克] 2:talk[桑克瑞德] 3:talk[露琪亞] 4:deliver-item+talk[希爾妲] 5:area 6:talk[神殿騎士團的衛兵] R:talk[桑克瑞德] | 397 庫爾札斯西部高地*, 418 伊修加爾德下層, 419 伊修加爾德上層*, 428 神殿騎士團總騎士長室* | cutscene, **eobj-interact**, **event-npc**, hand-over, scene-zone-move [zone-move hints: POPRANGE x2; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 428, 'name': '神殿騎士團總騎士長室', 'bg': 'ex1/01_roc_r2/evt/r2e3/level/r2e3'}]; scenes ending FadeOut [4, 24]] | - | OPEN: scene-dispatch, unserved-capability, unserved-territory |
| 111 | 67775 | 四國聯合軍演 | 60 | 露琪亞@418 -> 桑克瑞德@155 | 1:talk[艾馬內蘭] 2:talk[艾馬內蘭] 3:area 4:talk[勞班] R:talk[桑克瑞德] | 155 庫爾札斯中央高地, 418 伊修加爾德下層, 533 庫爾札斯中央高地* | cutscene, **eobj-interact**, **quest-battle**, scene-zone-move [zone-move hints: TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 533, 'name': '庫爾札斯中央高地', 'bg': 'ffxiv/roc_r1/fld/r1f1/level/r1f1'}, {'instruction': 'TERRITORYTYPE1', 'territoryId': 155, 'name': '庫爾札斯中央高地', 'bg': 'ffxiv/roc_r1/fld/r1f1/level/r1f1'}]] | QUESTBATTLE0 5001 | OPEN: quest-battle, scene-dispatch, unserved-capability |
| 112 | 67776 | 向著光明的未來 | 60 | 艾默里克@155 -> 阿爾菲諾@397 | 1:talk[阿爾菲諾] 2:talk[阿圖瓦雷爾] R:talk[阿爾菲諾] | 155 庫爾札斯中央高地, 397 庫爾札斯西部高地*, 418 伊修加爾德下層 | cutscene, scene-zone-move [zone-move hints: POPRANGE x1; fade-out-no-in scenes [1]; scenes ending FadeOut [1, 27]] | - | OPEN: scene-dispatch, unserved-territory |
| 113 | 67777 | 命運的齒輪 | 60 | 阿爾菲諾@397 -> 阿爾菲諾@419 | 1:interact-eobj[指定地點] 2:talk[阿爾菲諾] R:talk[阿爾菲諾] | 395 接待室, 397 庫爾札斯西部高地*, 419 伊修加爾德上層* | cutscene, **eobj-interact** [zone-move hints: scenes ending FadeOut [5]] | - | OPEN: scene-dispatch, unserved-capability, unserved-territory |
| 114 | 67778 | 深處的靈魂 | 60 | 福爾唐家的騎兵@419 -> 阿爾菲諾@418 | 1:talk[阿爾菲諾] 2:talk[可露兒] R:talk[阿爾菲諾] | 418 伊修加爾德下層, 419 伊修加爾德上層*, 433 福爾唐伯爵府* | cutscene [zone-move hints: POPRANGE x2; scenes ending FadeOut [2]] | - | OPEN: scene-dispatch, unserved-territory |
| 115 | 67779 | 決戰前的準備 | 60 | 阿爾菲諾@418 -> 維德弗尼爾@398 | 1:talk[艾默里克] R:talk[維德弗尼爾] | 398 德拉瓦尼亞山麓地*, 418 伊修加爾德下層 | cutscene, scene-zone-move [zone-move hints: POPRANGE x3; fade-out-no-in scenes [1]; scenes ending FadeOut [1, 4, 7]] | - | OPEN: scene-feature, unserved-territory |
| 116 | 67780 | 聖龍的試煉 | 60 | 阿爾菲諾@398 -> 阿爾菲諾@400 | 1:talk[艾默里克] 2:interact-eobj[指定地點] 3:talk[艾默里克] 4:talk[美麗的飛龍] 5:area 6:area R:talk[阿爾菲諾] | 398 德拉瓦尼亞山麓地*, 400 德拉瓦尼亞雲海*, 1112 憶罪宮* | cutscene, **eobj-interact**, **instance-duty**, scene-zone-move [zone-move hints: POPRANGE x2; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 400, 'name': '德拉瓦尼亞雲海', 'bg': 'ex1/02_dra_d2/fld/d2f3/level/d2f3'}]; fade-out-no-in scenes [20]; scenes ending FadeOut [3, 19, 20]] | 天龍宮殿憶罪宮 (CFC 171, IC 44, 迷宮挑戰) | OPEN: instance-duty, scene-dispatch, unserved-capability, unserved-territory |
| 117 | 67781 | 詩的終章 | 60 | 艾默里克@400 -> 阿爾菲諾@418 | 1:area 2:area 3:area R:talk[阿爾菲諾] | 400 德拉瓦尼亞雲海*, 418 伊修加爾德下層, 559 雲廊*, 569 雲廊* | cutscene, **eobj-interact**, **instance-duty**, scene-zone-move [zone-move hints: POPRANGE x2; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 569, 'name': '雲廊', 'bg': 'ffxiv/roc_r1/evt/r1e3/level/r1e3'}, {'instruction': 'TERRITORYTYPE1', 'territoryId': 418, 'name': '伊修加爾德下層', 'bg': 'ex1/01_roc_r2/twn/r2t1/level/r2t1'}]; fade-out-no-in scenes [3]; scenes ending FadeOut [3, 4]] | 尼德霍格征龍戰 (CFC 169, IC 20039, 討伐殲滅戰) | OPEN: instance-duty, scene-dispatch, unserved-capability, unserved-territory |
| 118 | 67782 | 英雄們的時間 | 60 | 阿爾菲諾@418 -> 艾默里克@None | 1:talk[露琪亞] 2:area R:area | 418 伊修加爾德下層, 433 福爾唐伯爵府* | cutscene, **eobj-interact**, scene-zone-move [zone-move hints: TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 433, 'name': '福爾唐伯爵府', 'bg': 'ex1/01_roc_r2/evt/r2e4/level/r2e4'}]] | - | OPEN: scene-dispatch, unserved-capability, unserved-territory |
| 119 | 67783 | 絕命怒嚎 | 60 | 艾默里克@418 -> 阿爾菲諾@433 | 1:talk[艾默里克] 2:talk[艾默里克] R:talk[阿爾菲諾] | 418 伊修加爾德下層, 419 伊修加爾德上層*, 433 福爾唐伯爵府* | cutscene [zone-move hints: POPRANGE x2; scenes ending FadeOut [1, 7]] | - | OPEN: scene-feature, unserved-territory |
| 120 | 67877 | 伊修加爾德假日 | 60 | 福爾唐家的騎兵@419 -> 阿爾菲諾@433 | 1:talk[博雷爾家的總管] 2:area R:talk[阿爾菲諾] | 419 伊修加爾德上層*, 433 福爾唐伯爵府* | cutscene, **eobj-interact**, scene-zone-move [zone-move hints: POPRANGE x2; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 433, 'name': '福爾唐伯爵府', 'bg': 'ex1/01_roc_r2/evt/r2e4/level/r2e4'}]; scenes ending FadeOut [1]] | - | OPEN: scene-dispatch, unserved-capability, unserved-territory |
| 121 | 67878 | 險峻溪谷 | 60 | 阿爾菲諾@433 -> 阿爾菲諾@155 | 1:talk[阿爾菲諾] 2:talk[耿直的騎兵] 3:area 4:area R:talk[阿爾菲諾] | 155 庫爾札斯中央高地, 433 福爾唐伯爵府*, 1113 塞爾法特爾溪谷* | cutscene, **eobj-interact**, **instance-duty**, scene-zone-move [zone-move hints: POPRANGE x1; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 155, 'name': '庫爾札斯中央高地', 'bg': 'ffxiv/roc_r1/fld/r1f1/level/r1f1'}]; scenes ending FadeOut [1]] | 險峻峽谷塞爾法特爾溪谷 (CFC 182, IC 46, 迷宮挑戰) | OPEN: instance-duty, scene-dispatch, unserved-capability, unserved-territory |
| 122 | 67879 | 萊韋耶勒爾家的雙胞胎 | 60 | 阿爾菲諾@155 -> 布魯艾丁@180 | 1:talk[艾默里克] 2:talk[阿爾菲諾] 3:area R:talk[布魯艾丁] | 155 庫爾札斯中央高地, 180 拉諾西亞外地, 212 砂之家, 418 伊修加爾德下層 | cutscene, **eobj-interact**, scene-zone-move [zone-move hints: POPRANGE x3; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 212, 'name': '砂之家', 'bg': 'ffxiv/wil_w1/evt/w1e6/level/w1e6'}]; scenes ending FadeOut [7, 8]] | - | OPEN: scene-dispatch, unserved-capability |
| 123 | 67880 | 地靈族的騷動 | 60 | 布魯艾丁@180 -> 阿爾菲諾@180 | 1:talk[阿爾菲諾] 2:area 3:area 4:area 5:area R:talk[阿爾菲諾] | 180 拉諾西亞外地 | **eobj-interact** [zone-move hints: scenes ending FadeOut [19]] | - | OPEN: unserved-capability |
| 124 | 67881 | 呼喚土神之聲 | 60 | 嘎埠@180 -> 阿爾菲諾@180 | 1:talk[嘎埠] 2:interact-eobj[召喚用水晶] 3:interact-eobj[召喚用水晶] 4:interact-eobj[指定地點] 5:deliver-item+talk[阿爾菲諾] 6:talk[阿莉塞] 7:talk[阿爾菲諾] 8:area R:talk[阿爾菲諾] | 180 拉諾西亞外地, 293 歐・葛莫羅火口神殿* | cutscene, **eobj-interact**, hand-over, **instance-duty** [zone-move hints: scenes ending FadeOut [18, 29, 49]] | 真 泰坦殲滅戰 (CFC 60, IC 20005, 討伐殲滅戰) | OPEN: instance-duty, scene-dispatch, unserved-capability, unserved-territory |
| 125 | 67882 | 繁星之下 | 60 | 阿爾菲諾@180 -> 阿莉塞@146 | 1:talk[布魯艾丁] 2:talk[阿爾菲諾] 3:area 4:area 5:talk[阿爾菲諾] R:talk[阿莉塞] | 146 南薩納蘭, 180 拉諾西亞外地, 212 砂之家 | cutscene, **eobj-interact**, scene-zone-move [zone-move hints: POPRANGE x3; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 212, 'name': '砂之家', 'bg': 'ffxiv/wil_w1/evt/w1e6/level/w1e6'}]; scenes ending FadeOut [11, 15]] | - | OPEN: scene-dispatch, unserved-capability |
| 126 | 67883 | 思鄉之民 | 60 | 阿爾菲諾@146 -> 阿爾菲諾@146 | 1:area 2:talk[阿爾菲諾] 3:talk[古恩德巴爾德] 4:talk[阿爾菲諾] R:talk[阿爾菲諾] | 146 南薩納蘭 | cutscene, **eobj-interact** [zone-move hints: POPRANGE x1; scenes ending FadeOut [29]] | - | OPEN: scene-dispatch, unserved-capability |
| 127 | 67884 | 真正的革命者 | 60 | 帕帕力莫@146 -> 阿爾菲諾@146 | 1:deliver-item+talk[泰爾博特] 2:talk[泰爾博特/阿爾菲諾] 3:equip-objective+talk[泰爾博特/阿爾菲諾] R:talk[阿爾菲諾] | 146 南薩納蘭 | cutscene, hand-over | - | OPEN: objective, scene-dispatch |
| 128 | 67885 | 糾纏不清的宿命 | 60 | 阿爾菲諾@146 -> 阿爾菲諾@146 | 1:talk[阿莉塞] 2:talk[阿爾菲諾] 3:area R:talk[阿爾菲諾] | 146 南薩納蘭, 592 炎帝陵* | cutscene, **eobj-interact**, **quest-battle**, scene-zone-move [zone-move hints: POPRANGE x1; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 592, 'name': '炎帝陵', 'bg': 'ffxiv/wil_w1/fld/w1fa/level/w1fa'}, {'instruction': 'TERRITORYTYPE1', 'territoryId': 146, 'name': '南薩納蘭', 'bg': 'ffxiv/wil_w1/fld/w1f4/level/w1f4'}]; scenes ending FadeOut [2]] | QUESTBATTLE0 5003 | OPEN: quest-battle, scene-dispatch, unserved-capability |
| 129 | 67886 | 靈魂繼承者 | 60 | 阿爾菲諾@146 -> 阿爾菲諾@351 | 1:talk[阿莉塞] 2:talk[帕帕力莫] 3:talk[阿爾菲諾] R:talk[阿爾菲諾] | 146 南薩納蘭, 351 石之家 | cutscene [zone-move hints: POPRANGE x2; scenes ending FadeOut [7]] | - | REGISTERED |
| 130 | 67887 | 來自基拉巴尼亞的消息 | 60 | 塔塔露@351 -> 露琪亞@418 | 1:interact-eobj[指定地點] R:talk[露琪亞] | 156 摩杜納, 351 石之家, 418 伊修加爾德下層 | cutscene, **eobj-interact**, scene-zone-move [zone-move hints: POPRANGE x2; fade-out-no-in scenes [4]; scenes ending FadeOut [3, 4, 7]] | - | OPEN: scene-dispatch, unserved-capability |
| 131 | 67888 | 伊修加爾德使節團 | 60 | 露琪亞@418 -> 艾默里克@132 | 1:interact-eobj[指定地點] 2:talk[艾默里克] R:talk[艾默里克] | 132 格里達尼亞新街, 155 庫爾札斯中央高地, 418 伊修加爾德下層 | **eobj-interact** [zone-move hints: POPRANGE x2; scenes ending FadeOut [3, 7]] | - | OPEN: scene-dispatch, unserved-capability |
| 132 | 67889 | 四國會談 | 60 | 艾默里克@132 -> 阿莉塞@156 | 1:talk[寂靜的魔道士] 2:talk[阿爾菲諾] R:talk[阿莉塞] | 132 格里達尼亞新街, 133 格里達尼亞舊街, 156 摩杜納 | cutscene [zone-move hints: POPRANGE x1; scenes ending FadeOut [4, 6]] | - | OPEN: scene-feature |
| 133 | 67890 | 終結來臨 | 60 | 阿莉塞@156 -> 伊達@152 | 1:area 2:talk[阿爾菲諾] 3:talk[阿爾菲諾] 4:talk[雙蛇黨斥候] 5:talk[阿爾菲諾] 6:area 7:area R:talk[伊達] | 152 黑衣森林東部林區, 156 摩杜納, 351 石之家, 1114 巴埃薩長城* | cutscene, **eobj-interact**, **instance-duty**, scene-zone-move [zone-move hints: POPRANGE x3; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 351, 'name': '石之家', 'bg': 'ffxiv/lak_l1/evt/l1e1/level/l1e1'}, {'instruction': 'TERRITORYTYPE1', 'territoryId': 152, 'name': '黑衣森林東部林區', 'bg': 'ffxiv/fst_f1/fld/f1f2/level/f1f2'}]; scenes ending FadeOut [3, 11, 18, 21, 22, 29]] | 堅牢鐵壁巴埃薩長城 (CFC 219, IC 48, 迷宮挑戰) | OPEN: instance-duty, scene-dispatch, unserved-capability, unserved-territory |
| 134 | 67891 | 路易索瓦的得意門生 | 60 | 阿爾菲諾@152 -> 阿莉塞@351 | R:talk[阿莉塞] | 152 黑衣森林東部林區, 351 石之家 | - [zone-move hints: scenes ending FadeOut [7]] | - | REGISTERED |
| 135 | 67892 | 出人意料的幫手 | 60 | 阿莉塞@351 -> 阿爾菲諾@133 | 1:talk[寂靜的魔道士] R:talk[阿爾菲諾] | 133 格里達尼亞舊街, 351 石之家 | cutscene [zone-move hints: POPRANGE x2; scenes ending FadeOut [1]] | - | OPEN: scene-feature |
| 136 | 67893 | 稀客來訪 | 60 | 阿爾菲諾@133 -> 尼祿@351 | 1:talk[希德] 2:talk[希妲] 3:talk[希德] R:talk[尼祿] | 132 格里達尼亞新街, 133 格里達尼亞舊街, 156 摩杜納, 351 石之家 | cutscene [zone-move hints: POPRANGE x3; scenes ending FadeOut [4, 13]] | - | OPEN: scene-dispatch |
| 137 | 67894 | 啟動歐米茄 | 60 | 伊達@351 -> 希德@132 | 1:talk[希德] 2:area 3:standby+talk[希德] R:talk[希德] | 132 格里達尼亞新街, 156 摩杜納, 351 石之家, 633 加爾提諾平原周邊遺跡群*, 636 歐米茄控制室* | cutscene, **eobj-interact**, **event-npc**, **quest-battle**, scene-zone-move [zone-move hints: POPRANGE x3; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 633, 'name': '加爾提諾平原周邊遺跡群', 'bg': 'ffxiv/lak_l1/pvp/l1p1/level/l1p1'}, {'instruction': 'TERRITORYTYPE1', 'territoryId': 636, 'name': '歐米茄控制室', 'bg': 'ffxiv/lak_l1/evt/l1e3/level/l1e3'}]; scenes ending FadeOut [1]] | QUESTBATTLE0 5004 | OPEN: quest-battle, scene-dispatch, unserved-capability, unserved-territory |
| 138 | 67895 | 命運的止境 | 60 | 阿爾菲諾@132 -> 阿莉塞@351 | 1:standby+talk[嘉恩・艾・神納] 2:standby+talk[阿爾菲諾] 3:talk[雅・修朵拉] R:talk[阿莉塞] | 132 格里達尼亞新街, 152 黑衣森林東部林區, 205 芙蓉圓桌, 351 石之家 | cutscene, **event-npc**, scene-zone-move [zone-move hints: POPRANGE x3; TERRITORYTYPE [{'instruction': 'TERRITORYTYPE0', 'territoryId': 205, 'name': '芙蓉圓桌', 'bg': 'ffxiv/fst_f1/evt/f1e5/level/f1e5'}]; fade-out-no-in scenes [22]; scenes ending FadeOut [1, 5, 22]] | - | OPEN: scene-dispatch, unserved-capability |

Per-quest NPC placements (Level rows) and the blocker texts are in `register.json` and the table in section 6.

## 5. Not served by our server (once per slice)

TerritoryType rows read from the installed sheets (Name = PlaceName, territoryName = TerritoryType.Name, Bg = TerritoryType.Bg); "needed by" = the quest issuer, receiver or a ToDo Level row is in that territory.

| TerritoryType | PlaceName | Name | Bg | needed by |
|---|---|---|---|---|
| 293 | 歐・葛莫羅火口神殿 | s1fa_2 | `ffxiv/sea_s1/fld/s1fa/level/s1fa` | 67881 |
| 397 | 庫爾札斯西部高地 | r2f1 | `ex1/01_roc_r2/fld/r2f1/level/r2f1` | 67769, 67770, 67771, 67772, 67773, 67774, 67776, 67777 |
| 398 | 德拉瓦尼亞山麓地 | d2f1 | `ex1/02_dra_d2/fld/d2f1/level/d2f1` | 67779, 67780 |
| 400 | 德拉瓦尼亞雲海 | d2f3 | `ex1/02_dra_d2/fld/d2f3/level/d2f3` | 67780, 67781 |
| 419 | 伊修加爾德上層 | r2t2 | `ex1/01_roc_r2/twn/r2t2/level/r2t2` | 67774, 67777, 67778, 67783, 67877 |
| 428 | 神殿騎士團總騎士長室 | r2e3 | `ex1/01_roc_r2/evt/r2e3/level/r2e3` | 67774 |
| 433 | 福爾唐伯爵府 | r2e4 | `ex1/01_roc_r2/evt/r2e4/level/r2e4` | 67778, 67782, 67783, 67877, 67878 |
| 463 | 瑪托雅的洞穴 | d2e3 | `ex1/02_dra_d2/evt/d2e3/level/d2e3` | 67769 |
| 533 | 庫爾札斯中央高地 | ec001 | `ffxiv/roc_r1/fld/r1f1/level/r1f1` | (scene/duty territory only) |
| 559 | 雲廊 | r1fe | `ffxiv/roc_r1/fld/r1fe/level/r1fe` | 67781 |
| 569 | 雲廊 | r1e3 | `ffxiv/roc_r1/evt/r1e3/level/r1e3` | 67781 |
| 592 | 炎帝陵 | ec003 | `ffxiv/wil_w1/fld/w1fa/level/w1fa` | (scene/duty territory only) |
| 633 | 加爾提諾平原周邊遺跡群 | ec004 | `ffxiv/lak_l1/pvp/l1p1/level/l1p1` | (scene/duty territory only) |
| 636 | 歐米茄控制室 | l1e3 | `ffxiv/lak_l1/evt/l1e3/level/l1e3` | 67894 |
| 1112 | 憶罪宮 | d2d6_re | `ex1/02_dra_d2/dun/d2d6/level/d2d6` | 67780 |
| 1113 | 塞爾法特爾溪谷 | r2d3_re | `ex1/01_roc_r2/dun/r2d3/level/r2d3` | 67878 |
| 1114 | 巴埃薩長城 | f1da_re | `ffxiv/fst_f1/dun/f1da/level/f1da` | 67890 |

Served territories used by this slice (MEASURED, npcs files exist): 132, 133, 146, 152, 155, 156, 180, 205, 212, 351, 395, 418. (Presence of an npcs file is the same proxy as work/codex/hw-base/abilities/audit.py; it says nothing about field geometry or client behaviour.)

Duties (all 5 CFC rows re-read from ContentFinderCondition; names equal the quest projection; no `data/original-client/duties/cfc-<id>.json` is tracked for them at HEAD; an untracked cfc-60.json exists in the working tree):

| quest | CFC | IC | territory | Lv | type | duty file |
|---|---|---|---|---|---|---|
| 67780 | 171 天龍宮殿憶罪宮 | 44 | 1112 | 60 | 迷宮挑戰 | absent at HEAD |
| 67781 | 169 尼德霍格征龍戰 | 20039 | 559 | 60 | 討伐殲滅戰 | absent at HEAD |
| 67878 | 182 險峻峽谷塞爾法特爾溪谷 | 46 | 1113 | 60 | 迷宮挑戰 | absent at HEAD |
| 67881 | 60 真 泰坦殲滅戰 | 20005 | 293 | 50 | 討伐殲滅戰 | absent at HEAD |
| 67890 | 219 堅牢鐵壁巴埃薩長城 | 48 | 1114 | 60 | 迷宮挑戰 | absent at HEAD |

The three "quest battle" ids are NOT QuestBattle sheet rows (MEASURED: id absent from the QuestBattle sheet). They are InstanceContent ids that ContentFinderCondition rows carry in their Content column, so they run through the duty path (confirms the xrev-蒼天-a review item C4; re-checked here from the sheets):

| quest | QUESTBATTLE0 arg | in QuestBattle sheet | ContentFinderCondition row with Content = arg |
|---|---|---|---|
| 67775 | 5001 | NO | CFC 167 四國聯合軍演 (territory 533) |
| 67885 | 5003 | NO | CFC 194 糾纏不清的宿命 (territory 592) |
| 67894 | 5004 | NO | CFC 222 加爾提諾平原遭遇戰 (territory 633) |

## 6. OPEN quests and exact blockers (30)

Source of truth is `register.json`; the checker recomputes every row. "scene-dispatch" means rows, hook entries and candidate scenes do not agree in count (so no mapping is invented). Closest to registrable: 67779 (only territory 398), 67880 (only closed capability eobj-interact: four 指定地點 area ToDos), 67893 (only dispatch: 14 rows, 15 candidate scenes, 13 hook entries).

| id | TC name | kinds | blockers |
|---|---|---|---|
| 67769 | 藏悲痛於心中 | scene-dispatch, unserved-territory | no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地, 463 瑪托雅的洞穴 / hook chain / listener rows / scenes: count-mismatch: 13 hook entries, 13 listener rows, 11 candidate scenes |
| 67770 | 嚮往和平 | scene-dispatch, unserved-territory | no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地 / hook chain / listener rows / scenes: count-mismatch: 28 hook entries, 28 listener rows, 25 candidate scenes |
| 67771 | 不許偷懶！ | scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, event-enemies / no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地 / hook chain / listener rows / scenes: count-mismatch: 40 hook entries, 47 listener rows, 25 candidate scenes |
| 67772 | 愉快的宴會 | scene-dispatch, unserved-territory | no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地 / hook chain / listener rows / scenes: count-mismatch: 45 hook entries, 45 listener rows, 46 candidate scenes |
| 67773 | 於事無補 | scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact / no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地 / hook chain / listener rows / scenes: count-mismatch: 20 hook entries, 20 listener rows, 19 candidate scenes |
| 67774 | 心靈的選擇 | scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, event-npc (event-npc here = INFERRED mapping of a ToDo standingBy flag; work/e25d/tools/build_playable_e25d.py:291 assigns event-npc for Level-row-only placements, a different trigger) / no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地, 419 伊修加爾德上層, 428 神殿騎士團總騎士長室 / hook chain / listener rows / scenes: count-mismatch: 39 hook entries, 39 listener rows, 40 candidate scenes |
| 67775 | 四國聯合軍演 | quest-battle, scene-dispatch, unserved-capability | closed capability: eobj-interact, quest-battle / QUESTBATTLE0 5001: no QuestBattle sheet row with this id (territoryIds []) / hook chain / listener rows / scenes: count-mismatch: 37 hook entries, 39 listener rows, 33 candidate scenes |
| 67776 | 向著光明的未來 | scene-dispatch, unserved-territory | no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地 / hook chain / listener rows / scenes: count-mismatch: 37 hook entries, 38 listener rows, 33 candidate scenes |
| 67777 | 命運的齒輪 | scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact / no data/original-client/npcs/<t>.json for: 397 庫爾札斯西部高地, 419 伊修加爾德上層 / hook chain / listener rows / scenes: count-mismatch: 2 hook entries, 4 listener rows, 3 candidate scenes |
| 67778 | 深處的靈魂 | scene-dispatch, unserved-territory | no data/original-client/npcs/<t>.json for: 419 伊修加爾德上層, 433 福爾唐伯爵府 / hook chain / listener rows / scenes: count-mismatch: 7 hook entries, 7 listener rows, 6 candidate scenes |
| 67779 | 決戰前的準備 | scene-feature, unserved-territory | no data/original-client/npcs/<t>.json for: 398 德拉瓦尼亞山麓地 / assigned scene 1 ends in FadeOut and the cutscene 2 that follows is not dispatched (msq-c stall shape, e.g. st122 66056); assigned scene(s) [1] fade out without a fade-in (zone move) |
| 67780 | 聖龍的試煉 | instance-duty, scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, instance-duty / no data/original-client/npcs/<t>.json for: 398 德拉瓦尼亞山麓地, 400 德拉瓦尼亞雲海, 1112 憶罪宮 / duty 天龍宮殿憶罪宮 (CFC 171, IC 44, territory 1112, 迷宮挑戰); duty file data/original-client/duties/cfc-171.json absent at HEAD / hook chain / listener rows / scenes: count-mismatch: 18 hook entries, 21 listener rows, 18 candidate scenes |
| 67781 | 詩的終章 | instance-duty, scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, instance-duty / no data/original-client/npcs/<t>.json for: 400 德拉瓦尼亞雲海, 559 雲廊, 569 雲廊 / duty 尼德霍格征龍戰 (CFC 169, IC 20039, territory 559, 討伐殲滅戰); duty file data/original-client/duties/cfc-169.json absent at HEAD / hook chain / listener rows / scenes: count-mismatch: 55 hook entries, 58 listener rows, 23 candidate scenes |
| 67782 | 英雄們的時間 | scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact / no data/original-client/npcs/<t>.json for: 433 福爾唐伯爵府 / hook chain / listener rows / scenes: count-mismatch: 10 hook entries, 11 listener rows, 10 candidate scenes |
| 67783 | 絕命怒嚎 | scene-feature, unserved-territory | no data/original-client/npcs/<t>.json for: 419 伊修加爾德上層, 433 福爾唐伯爵府 / assigned scenes contain: yes_no [2] |
| 67877 | 伊修加爾德假日 | scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact / no data/original-client/npcs/<t>.json for: 419 伊修加爾德上層, 433 福爾唐伯爵府 / hook chain / listener rows / scenes: count-mismatch: 5 hook entries, 6 listener rows, 5 candidate scenes |
| 67878 | 險峻溪谷 | instance-duty, scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, instance-duty / no data/original-client/npcs/<t>.json for: 433 福爾唐伯爵府, 1113 塞爾法特爾溪谷 / duty 險峻峽谷塞爾法特爾溪谷 (CFC 182, IC 46, territory 1113, 迷宮挑戰); duty file data/original-client/duties/cfc-182.json absent at HEAD / hook chain / listener rows / scenes: count-mismatch: 16 hook entries, 18 listener rows, 16 candidate scenes |
| 67879 | 萊韋耶勒爾家的雙胞胎 | scene-dispatch, unserved-capability | closed capability: eobj-interact / hook chain / listener rows / scenes: inconsistent: slot 5 scene 8: row content/battle result (pseudo listener), speakers ['尤里安傑', '阿爾菲諾', '阿莉塞'] |
| 67880 | 地靈族的騷動 | unserved-capability | closed capability: eobj-interact |
| 67881 | 呼喚土神之聲 | instance-duty, scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, instance-duty / no data/original-client/npcs/<t>.json for: 293 歐・葛莫羅火口神殿 / duty 真 泰坦殲滅戰 (CFC 60, IC 20005, territory 293, 討伐殲滅戰); duty file data/original-client/duties/cfc-60.json absent at HEAD / hook chain / listener rows / scenes: count-mismatch: 34 hook entries, 43 listener rows, 32 candidate scenes |
| 67882 | 繁星之下 | scene-dispatch, unserved-capability | closed capability: eobj-interact / hook chain / listener rows / scenes: inconsistent: slot 12 scene 15: row content/battle result (pseudo listener), speakers ['尤里安傑', '桑克瑞德', '阿爾菲諾', '阿莉塞'] |
| 67883 | 思鄉之民 | scene-dispatch, unserved-capability | closed capability: eobj-interact / hook chain / listener rows / scenes: count-mismatch: 27 hook entries, 27 listener rows, 30 candidate scenes |
| 67884 | 真正的革命者 | objective, scene-dispatch | a ToDo asks the player to equip items (text with 裝備); no front or rules path / hook chain / listener rows / scenes: count-mismatch: 16 hook entries, 16 listener rows, 18 candidate scenes |
| 67885 | 糾纏不清的宿命 | quest-battle, scene-dispatch, unserved-capability | closed capability: eobj-interact, quest-battle / QUESTBATTLE0 5003: no QuestBattle sheet row with this id (territoryIds []) / hook chain / listener rows / scenes: count-mismatch: 10 hook entries, 12 listener rows, 10 candidate scenes |
| 67887 | 來自基拉巴尼亞的消息 | scene-dispatch, unserved-capability | closed capability: eobj-interact / hook chain / listener rows / scenes: count-mismatch: 6 hook entries, 7 listener rows, 8 candidate scenes |
| 67888 | 伊修加爾德使節團 | scene-dispatch, unserved-capability | closed capability: eobj-interact / hook chain / listener rows / scenes: count-mismatch: 9 hook entries, 10 listener rows, 11 candidate scenes |
| 67889 | 四國會談 | scene-feature | assigned scene 4 ends in FadeOut and the cutscene 5 that follows is not dispatched (msq-c stall shape, e.g. st122 66056) |
| 67890 | 終結來臨 | instance-duty, scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, instance-duty / no data/original-client/npcs/<t>.json for: 1114 巴埃薩長城 / duty 堅牢鐵壁巴埃薩長城 (CFC 219, IC 48, territory 1114, 迷宮挑戰); duty file data/original-client/duties/cfc-219.json absent at HEAD / hook chain / listener rows / scenes: count-mismatch: 30 hook entries, 33 listener rows, 29 candidate scenes |
| 67892 | 出人意料的幫手 | scene-feature | assigned scene 1 ends in FadeOut and the cutscene 2 that follows is not dispatched (msq-c stall shape, e.g. st122 66056) |
| 67893 | 稀客來訪 | scene-dispatch | hook chain / listener rows / scenes: count-mismatch: 13 hook entries, 14 listener rows, 15 candidate scenes |
| 67894 | 啟動歐米茄 | quest-battle, scene-dispatch, unserved-capability, unserved-territory | closed capability: eobj-interact, event-npc, quest-battle (event-npc here = INFERRED mapping of a ToDo standingBy flag; work/e25d/tools/build_playable_e25d.py:291 assigns event-npc for Level-row-only placements, a different trigger) / no data/original-client/npcs/<t>.json for: 636 歐米茄控制室 / QUESTBATTLE0 5004: no QuestBattle sheet row with this id (territoryIds []) / hook chain / listener rows / scenes: count-mismatch: 25 hook entries, 27 listener rows, 25 candidate scenes |
| 67895 | 命運的止境 | scene-dispatch, unserved-capability | closed capability: event-npc (event-npc here = INFERRED mapping of a ToDo standingBy flag; work/e25d/tools/build_playable_e25d.py:291 assigns event-npc for Level-row-only placements, a different trigger) / hook chain / listener rows / scenes: count-mismatch: 39 hook entries, 39 listener rows, 38 candidate scenes |

## 7. Clues re-checked (never used as data)

- work/codex/hw-base/routes/main.json: same 138 ids in the same order as the sheet derivation (MEASURED equality of the last 34). abilities/quests.json: listener rows used only as a cross-check of the projection (ids, spawn sequences equal for the four registered quests). `02-post-definitions` (hw-post-definitions.json) is a disabled proposal with `unresolved` steps and no scene dispatch; nothing was copied from it, and every name and id in this lane comes from the local projections and sheets.
- work/e27/lanes/xrev-蒼天-a/REVIEW-FOR-CODEX.md C4 (QUESTBATTLE0 5001/5003/5004 are InstanceContent ids of CFC 167/194/222): reconfirmed from the sheets, section 5.
- Overlap: no other lane's register.json lists a slice-4 id (checker scan of work/e27/lanes/*/register.json and data/original-client/quests/e27-*/register.json). Neighbour lane x-hw-3 has the same slice rule.

## 8. What I ran / did not run

Placement note: the lane's checker and tests live under tools/original-client/quests/e27_x_hw_4/ (new files, same convention as lanes msq2x-21-23 and x-hw-3); data is only under data/original-client/quests/e27-x-hw-4/. The lane folder's stale core_hook.py and core_scene.py were tracked at HEAD (another process committed them); they are deleted in the working tree, delete them in the commit. `smoke-dotnet/Smoke.csproj` only resolves when placed beside an archived `src/` (`git archive HEAD src`), as in lane msq2x-21-23.

Ran (Python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8; scratch = the session scratchpad):
1. `build_x_hw_4.py D:/Download/remake <scratch>/out`: order check against the Quest/ScenarioTree sheets, facts, blockers, 2 definitions + 2 scene maps, register.json, inventory.md, tools copy. All asserts passed.
2. `check.py` on the build tree: 0 problems. `test_check.py`: **20 checks, 0 failed** (12 negatives, one of them the fade rule for 67892 and 67889: name, head scene, confidence, swapped scenes, scene record, blocked quest registered, registrable quest listed OPEN, false blocker, missing and spurious territory, reordered slice; plus post-merge, inert, constructor and overlap checks).
3. The patch was applied with `git apply` into an empty directory and the checker (0 problems) and tests (20 checks, 0 failed) re-run there.
4. .NET rules probe (section 3).
5. `git apply --check` from the repo root: exit 0 for all files (git apply --check from the repo root, HEAD 71cdfea5).

Not run: the game, any server or listener, work/e14/run-suites.sh, the repo's own suites, tools/job_audit/check_enemy_names.py (no enemy appears in the registered quests). No web access (all sources are local).

## 9. Shortest live measurements for what is unresolved

1. 67891 (simplest): `questgrant 67890`, character at Lv60, OF_SCENES_NEW=1: 阿爾菲諾 at 黑衣森林東部林區 (territory 152) offers it (scene 0/1); talk 阿莉塞 in 石之家 (351) and check that scene 7 plays the reward, the item 管弦樂琴樂譜：永遠的離別 and 848 gil arrive. Also see which chatter scene plays when talking to 伊達 first.
2. 67892 and 67889 (OPEN): after accepting, does the screen stay black after the accept scene (67892 scene 1) or after 寂靜的魔道士 (67889 scene 4)? The original plays cutscene 2 / 5 there. 67886: do cutscenes 11 and 17 play by themselves, and what do POPRANGE0/1 trigger?
3. 67886: grant 67885; the seq-2 talk in 67886 (帕帕力莫, scene 7) is the weakest mapping: confirm the scene that plays is the 21-line one with 帕帕力莫, 阿爾菲諾, 伊達, 古恩德巴爾德.
4. Territory 397/419/433/398/400: whether the server needs a field before any of the 19 quests that reference them can run; unserved rows are listed in section 5.
