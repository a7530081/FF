# E27 lane msq2x-24-25: main story 2.4 to 2.55 (stations 180-221)

Engineering data only. Nothing here was played in the original client. No server, listener or game was started, and no git write was made. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result

- Range: **42 quests, stations 180-221** of the msq-arr.json `convergenceSuffix` (same numbering as work/e26/plan/msq-c.md section 0: station N = N-th quest of the common suffix; station 1 = 65781).
  - MEASURED: the Quest Id (`nativeId`) of these 42 is `GaiUse4nn`/`XxaUse4nn` (stations 180-197), `GaiUse5nn`/`XxaUse5nn` (198-205), `GaiUse6nn`/`XxcUse6nn` (206-221). Stations 142-179 carry Use1nn-Use3nn; station 179 66996 is GaiUse319, station 180 65588 is GaiUse401.
  - INFERRED: the digit after `Use` is the patch: 4 = 2.4, 5 = 2.5, 6 = 2.55. The sheets have no patch field.
- Status: **16 installed** (already in playable.json), **1 registered by this lane** (65588 抄寫師的陰影), **25 OPEN** with exact blockers (23 closed capability, 2 scene dispatch).
- 65588 was blocked only by the generator gate "steps [2] have no scene mapping". The decoded script resolves it (see below). It needs only `cutscene`, which is served.
- No other uninstalled quest in the range uses only served capabilities, except 65614 and 65963. Both stay OPEN because their scene dispatch is not determined by the data (see the table).

## Patch

`0001-e27-msq2x-24-25.patch`: 6 NEW files, nothing existing is modified. `git apply --check -v` from the repo root passed at HEAD b0fb1bd (MEASURED, 2026-12-12; working tree dirty from other lanes, none of these paths exist).

| File | Content |
|---|---|
| `data/original-client/quests/e27-msq2x-24-25/65588.json` | playable.json-shape quest: the definitions-e25d.json record with (a) the seq-1 interaction of the unnamed ACTOR3 1009960 (scene 6, order-dp) removed, (b) a completing seq-2 interaction 伊爾伯德 1009959 -> scene 6 (cutscene 606) added, confidence `order-exact` + `e27Basis`, (c) seq-2 `scenes` set to `[]`: it was `[8]`, the 阿爾菲諾 repeat scene. The front would have played that for 伊爾伯德. (d) `gates` [], `needsTestGrant` [66996], `prerequisitesInList` false. Provenance is in the `e27-msq2x-24-25` block. `order` is not set; the integrator sets it. |
| `data/original-client/quests/e27-msq2x-24-25/scenes/65588.json` | Scene map: a copy of scenes/65588.json with the same two interaction changes. The listenerRow of the new seq-2 interaction comes from QuestListenerParams. noScene/readiness are updated, and the old values are kept in the provenance block. |
| `data/original-client/quests/e27-msq2x-24-25/register.json` | `quests[]` (1 entry: previous [66996], next 65589, needsTestGrant [66996], switches []), `open[]` (25, kind + blocker), `installed[]` (16), `inventory[]` (42 rows: station, nativeId, inferred patch, caps, closed caps, gates, previous, duties with data-file presence, QBs, cutscene count). |
| `tools/quest_e27_msq2x_24_25/build_msq2x_24_25.py` | Rebuilds the three data files from repo data. It writes only to `--out`. |
| `tools/quest_e27_msq2x_24_25/check_msq2x_24_25.py` | Read-only checker. Usage: `--defs <folder> --repo-root <repo> [--merged] [--json]`. Exit 0 = no error. |
| `tools/quest_e27_msq2x_24_25/test_msq2x_24_25.py` | 24 unittest cases. Env: `E27M2425_REPO_ROOT`, `E27M2425_DEFS`, `E27M2425_MERGED=1`. |

Switches: none. The folder is **inert until merged**: nothing in src/ or work/original-client-run/ names it (test `Inert`). The front reads only playable.json and scenes/<id>.json, and the rules read only playable.json (QuestCatalog.Load).

Merge steps: (1) append `e27-msq2x-24-25/65588.json` to playable.json `quests` and set `order`; (2) **replace** `data/original-client/quests/scenes/65588.json` with `e27-msq2x-24-25/scenes/65588.json` (SceneDocs reads only scenes/<id>.json); (3) update the derived lists that still call 65588 blocked (playable-blocked-e25d.json, scenes/index.json, coverage files if kept); (4) rerun the checker with `--merged` and the tests with `E27M2425_MERGED=1`. Hazard: regenerating playable.json from definitions-e25d.json drops this merge.

### Checker coverage (against local data, not against the copied definition)

- Quest sheet row (via tools/story/_msq_schema.py, same reader as build_msq.py and the e27 msq-b checker): Name verbatim, Id, ClassJobLevel[0], PreviousQuest/Join, IssuerStart/IssuerLocation, TargetEnd, GilReward, ExpFactor, Reward/OptionalItemReward + counts, item names (Item Column9), categoryName (ClassJobCategory Column0).
- Every NPC: ENpcResident Singular verbatim. Its Level row Object/Territory/position must agree within 0.01. Every step target must be a QuestListenerParams listener of its sequence. ToDo texts must equal TEXT_<native>_TODO_nn.
- Scenes:
  - every scene id exists in data/story/scenes/<id>.json;
  - definition and scene map have the same (seq, actor) interactions, the same head scene, playPlan, completesStep and confidence;
  - a prefilled step `scenes` must equal the completing interaction;
  - each non-accept step has a completing interaction for its target.
- **Event order:** the IsAcceptEvent true branches (script order) must map 1:1 onto the non-offer scenes, with exactly equal counts. Each interaction must use its mapped scene. A single-speaker scene's speaker name must equal the actor's ACTORn define name.
- Served: capabilities are within FrontServedCapabilities, parsed from ClientQuests.cs. Step types are only accept/talk/report. No kills, EObj, trade, QB, duty, order-dp or gates remain.
- Chain: each previous quest is in playable.json, registered earlier, or in needsTestGrant, and prerequisitesInList must agree.
- OPEN entries: no definition file, name verbatim, not in playable.json. The kind must be backed by data: `capability` needs a closed capability in definitions-e25d; `scene-dispatch` needs an event order that is not exact and no closed capability.
- Inventory: name/nativeId verbatim, inPlayable current, and inventory = quests + open + installed.

## 65588 scene-dispatch evidence

- MEASURED (data/story/scenes/65588.json, decode of game_script/quest/000/gaiuse401_00052.luab):
  - The IsAcceptEvent true branches, in order, are: SEQ_1 ACTOR1 阿爾菲諾, ACTOR0 敏菲利亞, ACTOR2 伊爾伯德, ACTOR3 1009960; SEQ_2 ACTOR2, ACTOR3, ACTOR1; SEQ_FINISH ACTOR4 勞班, ACTOR2, ACTOR5 艾莉娜・羅阿耶. That is 10 branches.
  - The non-offer scenes are 2..11, also 10.
  - Speaker keys agree wherever a scene has one: 2 ALPHINAUD, 3 MINFILIA, 4 ILBERD, 8 ALPHINAUD, 10 ILBERD, 11 ROAILLE. Scene 9 has QuestReward (勞班 report, cutscene 607). Scenes 5 and 7 are empty handlers (ACTOR3). Scene 6 is cutscene 606 (CUT_SCENE_N_01).
- MEASURED (text sheet quest/000/GaiUse401_00052): ALPHINAUD_000_040/041 (scene 8) repeat 035/036 (scene 2), which fits a seq-2 repeat talk. SEQ_02 journal: "和石之家的伊爾伯德談談". TODO_01 "和伊爾伯德對話".
- MEASURED (scenes/65588.json): the e25c refinement had already proposed seq 2 ACTOR2 -> 6 and ACTOR3 -> 7 / 5 (`e25cCandidate`, basis e25c:lua-event-order:all). That agrees with this mapping.
- INFERRED: seq 2 伊爾伯德 plays scene 6 (cutscene 606) and completes the step. The generator's seq-1 1009960 -> 6 (order-dp) was wrong.
- OPEN: 1009960 (ENpcResident without Singular) is not served: no verbatim name, IsAnnounce false, empty scenes 5/7.

## What I ran (repo read-only; scratch = C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/m2425)

1. Survey of the range from msq-arr.json, definitions-e25d.json, playable.json and the decoded scripts. This included the event-order analysis for 65588 / 65614 / 65963 and the text-sheet read for 65588.
2. `build_msq2x_24_25.py --repo-root D:/Download/remake --out <lane stage>`, then `check_msq2x_24_25.py`: `1 registered, 25 OPEN, 16 installed`, 0 errors (MEASURED).
3. `test_msq2x_24_25.py`: **24 tests OK**, run twice: on the lane stage, and on a scratch directory made by `git apply` of the final patch into an empty folder.
   - 17 are negative mutations. Each must produce its own error: quest name, NPC name, Level row, head scene back to the generator's 8, order-dp, gate, closed capability, completesStep off, scene-map disagreement, wrong prefilled scene, wrong previous, missing grant, unnamed actor served, OPEN quest with a definition file, OPEN name, wrong OPEN kind, and registering 65614 from its generator record (fails "not an exact count match" and "gates remain").
   - Builder reproduction: byte-equal JSON.
   - Front consumer: event_flow.QuestPlans(scenes_new=True) plus scene_flow.SceneDocs on the lane map. unsupported_capabilities = []. scene_interaction(seq 2) = 伊爾伯德 head 6, and step scenes become [6]. No scenesBlocked. _available is False without 66996, True with 66996 at Lv50, and False at Lv49.
   - Inertness check.
4. .NET rules smoke (`smoke-dotnet/`):
   - Build: src/Reimagined.Runs/*.cs copied to scratch and built with work/engine_route/dotnet, -m:1 and a private --artifacts-path: 0 warnings, 0 errors.
   - Load: `QuestCatalog.Load` on playable.json + 65588 gives steps 0:accept,1:talk,2:talk,255:report, caps [cutscene].
   - Accept: `prerequisite` before 66996, `level` at Lv49, ok at Lv50.
   - Talks: 伊爾伯德 at seq 1 gives wrong-npc. 阿爾菲諾 moves to seq 2, and 阿爾菲諾 again gives wrong-npc. 伊爾伯德 moves to seq 255.
   - Completion: wrong-npc at 伊爾伯德, ok at 勞班. `Reachable` = False (66996 is not installed).
5. `git apply --check -v` from the repo root: 6 files OK, exit 0.

Not run: the game, any server/listener, work/e14/run-suites.sh, the repo's own test suites, tools/job_audit/check_enemy_names.py (no enemies involved), pytest (not used).

## Per-quest inventory (stations 180-221)

"n/i" = previous quest not installed. Caps marked * are closed on the front (FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene; ClientQuests.cs, parsed by the checker). The duty data file note refers to data/original-client/duties/cfc-<id>.json: "untracked in working tree only" means another lane created it after HEAD. instance-duty is still not served either way.

| st | id | nativeId | patch (INFERRED) | TC name | Lv | previous | status | caps (closed*) | duty / QB | exact blocker |
|---|---|---|---|---|---|---|---|---|---|---|
| 180 | 65588 | GaiUse401_00052 | 2.4 | 抄寫師的陰影 | 50 | 66996(n/i) | REGISTERED (this lane) | cutscene | - | none by static check; needsTestGrant 66996 (previous not installed) |
| 181 | 65589 | GaiUse402_00053 | 2.4 | 第四分隊的危機 | 50 | 65588 | OPEN (capability) | event-enemies* | - | closed capability: event-enemies; gate: steps [2] have no scene mapping; gate: steps [5] are mapped by order alone (order-dp): measure in the client first; gate: kill: event enemies + talk target (K2): kill requirement OPEN; gate: kill target BNpcBase 3566 has no BNpcName; gate: kill target BNpcBase 3566 has no BNpcName; gate: kill target BNpcBase 3566 has no BNpcName |
| 182 | 65590 | GaiUse403_00054 | 2.4 | 來自皇都的特使 | 50 | 65589(n/i) | installed | cutscene | - | installed; chain cut: previous [65589] not installed |
| 183 | 65593 | GaiUse404_00057 | 2.4 | 生還者的證言 | 50 | 65590 | installed | - | - | installed; previous installed or registered |
| 184 | 65598 | GaiUse405_00062 | 2.4 | 嚴寒中的合作 | 50 | 65593 | installed | - | - | installed; previous installed or registered |
| 185 | 65605 | GaiUse406_00069 | 2.4 | 追蹤內鬼 | 50 | 65598 | OPEN (capability) | eobj-interact* | - | closed capability: eobj-interact; gate: steps [4] are mapped by order alone (order-dp): measure in the client first |
| 186 | 65610 | GaiUse407_00074 | 2.4 | 剿滅特別行動隊 | 50 | 65605(n/i) | OPEN (capability) | eobj-interact*,event-enemies* | - | closed capability: eobj-interact, event-enemies; gate: steps [2] are mapped by order alone (order-dp): measure in the client first; gate: kill target BNpcBase 724 has no BNpcName; gate: kill target BNpcBase 726 has no BNpcName; gate: kill target BNpcBase 725 has no BNpcName; gate: kill target BNpcBase 724 has no BNpcName; gate: kill target BNpcBase 725 has no BNpcName |
| 187 | 65611 | GaiUse408_00075 | 2.4 | 別有洞天 | 50 | 65610(n/i) | OPEN (capability) | cutscene,instance-duty* | CFC 27 凜冽洞天披雪大冰壁 | closed capability: instance-duty; duty 凜冽洞天披雪大冰壁 (CFC 27, t1062; data file untracked in working tree only) |
| 188 | 65613 | GaiUse409_00077 | 2.4 | 雪原追擊 | 50 | 65611(n/i) | OPEN (capability) | cutscene,eobj-interact*,event-enemies* | - | closed capability: eobj-interact, event-enemies; gate: steps [3] are mapped by order alone (order-dp): measure in the client first; gate: kill target BNpcBase 726 has no BNpcName |
| 189 | 65614 | GaiUse410_00078 | 2.4 | 交織的陰謀 | 50 | 65613(n/i) | OPEN (scene-dispatch) | cutscene | - | seq 3 寂靜的魔道士: event order gives scene 6 (YesNo + CancelEventScene on No) followed by scene 7 (cutscenes 615/616/617) inside one talk; no installed quest has a YesNo talk scene chained to a cutscene, the Yes answer of a bare `return` is unmeasured, and with when "any" a No would still play scene 7 and advance (scene_flow.SceneRun._next). Also SEQ_4 is absent from IsAcceptEvent, so the order is not an exact count match (generator gate: steps [3] order-dp).; gate: steps [3] are mapped by order alone (order-dp): measure in the client first |
| 190 | 69422 | XxaUse411_03886 | 2.4 | 隱蹤匿跡 | 50 | 65614(n/i) | installed | cutscene | - | installed; chain cut: previous [65614] not installed |
| 191 | 69423 | XxaUse413_03887 | 2.4 | 抄寫師捕捉作戰 | 50 | 69422 | installed | cutscene | - | installed; previous installed or registered |
| 192 | 65618 | GaiUse414_00082 | 2.4 | 賢人穆恩布瑞達 | 50 | 69423 | OPEN (capability) | eobj-interact* | - | closed capability: eobj-interact |
| 193 | 65620 | GaiUse415_00084 | 2.4 | 冷若霜雪的冰神濕婆 | 50 | 65618(n/i) | OPEN (capability) | instance-duty* | CFC 79 真 濕婆殲滅戰 | closed capability: instance-duty; duty 真 濕婆殲滅戰 (CFC 79, t377; data file untracked in working tree only) |
| 194 | 65622 | GaiUse416_00086 | 2.4 | 銀白的女神殿騎士 | 50 | 65620(n/i) | installed | cutscene | - | installed; chain cut: previous [65620] not installed |
| 195 | 65623 | GaiUse417_00087 | 2.4 | 雲開霧散 | 50 | 65622 | installed | - | - | installed; previous installed or registered |
| 196 | 65624 | GaiUse418_00088 | 2.4 | 大鬥將的末路 | 50 | 65623 | OPEN (capability) | cutscene,quest-battle*,scene-zone-move | QB101 | closed capability: quest-battle; quest battle QB101; gate: steps [2] have no scene mapping |
| 197 | 65625 | GaiUse419_00089 | 2.4 | 寒冰的幻想 | 50 | 65624(n/i) | installed | - | - | installed; chain cut: previous [65624] not installed |
| 198 | 65899 | GaiUse501_00363 | 2.5 | 艾奧傑亞的支柱 | 50 | 65625 | OPEN (capability) | cutscene,instance-duty* | CFC 59 真 伊弗利特殲滅戰; CFC 60 真 泰坦殲滅戰; CFC 61 真 迦樓羅殲滅戰 | closed capability: instance-duty; duty 真 伊弗利特殲滅戰 (CFC 59, t292; data file untracked in working tree only); duty 真 泰坦殲滅戰 (CFC 60, t293; data file untracked in working tree only); duty 真 迦樓羅殲滅戰 (CFC 61, t294; data file untracked in working tree only) |
| 199 | 65900 | GaiUse502_00364 | 2.5 | 黑市交易 | 50 | 65899(n/i) | OPEN (capability) | eobj-interact*,event-enemies* | - | closed capability: eobj-interact, event-enemies; gate: receiver has no placement; gate: kill target BNpcBase 363 has no BNpcName; gate: kill target BNpcBase 2844 has no BNpcName; gate: kill: event enemies + talk target (K2): kill requirement OPEN |
| 200 | 65901 | GaiUse503_00365 | 2.5 | 收繳來的武器 | 50 | 65900(n/i) | OPEN (capability) | eobj-interact*,hand-over | - | closed capability: eobj-interact; gate: steps [1] are mapped by order alone (order-dp): measure in the client first |
| 201 | 65902 | GaiUse504_00366 | 2.5 | 前往密約之塔 | 50 | 65901(n/i) | OPEN (capability) | instance-duty* | CFC 32 幻龍殘骸密約之塔 | closed capability: instance-duty; duty 幻龍殘骸密約之塔 (CFC 32, t1063; data file untracked in working tree only); gate: steps [5] are mapped by order alone (order-dp): measure in the client first |
| 202 | 69424 | XxaUse505_03888 | 2.5 | 穆恩布瑞達的秘策 | 50 | 65902(n/i) | installed | cutscene | - | installed; chain cut: previous [65902] not installed |
| 203 | 65904 | GaiUse506_00368 | 2.5 | 帝國軍迎擊作戰 | 50 | 69424 | OPEN (capability) | event-enemies* | - | closed capability: event-enemies; gate: steps [2] have no scene mapping; gate: kill target BNpcBase 3566 has no BNpcName; gate: kill target BNpcBase 3566 has no BNpcName |
| 204 | 65905 | GaiUse507_00369 | 2.5 | 迎戰尊嚴王 | 50 | 65904(n/i) | OPEN (capability) | cutscene,instance-duty* | CFC 84 那布里亞勒斯討伐戰 | closed capability: instance-duty; duty 那布里亞勒斯討伐戰 (CFC 84, t426; data file untracked in working tree only) |
| 205 | 65965 | GaiUse508_00429 | 2.5 | 犧牲與誓言 | 50 | 65905(n/i) | OPEN (capability) | eobj-interact*,scene-zone-move | - | closed capability: eobj-interact; gate: steps [1] are mapped by order alone (order-dp): measure in the client first |
| 206 | 65906 | GaiUse601_00370 | 2.55 | 伊達的決心 | 50 | 65965(n/i) | installed | hand-over | - | installed; chain cut: previous [65965] not installed |
| 207 | 65907 | GaiUse602_00371 | 2.55 | 來自伊修加爾德的請求 | 50 | 65906 | installed | - | - | installed; previous installed or registered |
| 208 | 65908 | GaiUse603_00372 | 2.55 | 邪龍狂嘯 | 50 | 65907 | installed | cutscene | - | installed; previous installed or registered |
| 209 | 65909 | GaiUse604_00373 | 2.55 | 投身戰場 | 50 | 65908 | installed | - | - | installed; previous installed or registered |
| 210 | 65927 | GaiUse605_00391 | 2.55 | 召集義勇兵 | 50 | 65909 | installed | - | - | installed; previous installed or registered |
| 211 | 65954 | GaiUse606_00418 | 2.55 | 交錯的思緒 | 50 | 65927 | OPEN (capability) | event-enemies* | - | closed capability: event-enemies |
| 212 | 70127 | XxcUse607_04591 | 2.55 | 皇都伊修加爾德保衛戰 | 50 | 65954(n/i) | OPEN (capability) | cutscene,quest-battle* | QB5063 | closed capability: quest-battle; quest battle QB5063; gate: quest battle 5063: no entry interaction aligned; gate: steps [2] have no scene mapping; gate: steps [1, 3] are mapped by order alone (order-dp): measure in the client first |
| 213 | 65956 | GaiUse608_00420 | 2.55 | 塔塔露的憂鬱 | 50 | 70127(n/i) | OPEN (capability) | eobj-interact* | - | closed capability: eobj-interact |
| 214 | 65957 | GaiUse609_00421 | 2.55 | 進擊的塔塔露 | 50 | 65956(n/i) | OPEN (capability) | eobj-interact* | - | closed capability: eobj-interact; gate: steps [3] are mapped by order alone (order-dp): measure in the client first |
| 215 | 65958 | GaiUse610_00422 | 2.55 | 大家都愛塔塔露 | 50 | 65957(n/i) | OPEN (capability) | event-enemies* | - | closed capability: event-enemies |
| 216 | 65959 | GaiUse611_00423 | 2.55 | 臨時護衛 | 50 | 65956(n/i) | OPEN (capability) | event-enemies* | - | closed capability: event-enemies; gate: kill target BNpcBase 130 has no BNpcName; gate: kill target BNpcBase 130 has no BNpcName |
| 217 | 65960 | GaiUse612_00424 | 2.55 | 乙太學者的再次調查 | 50 | 65959(n/i) | OPEN (capability) | eobj-interact* | - | closed capability: eobj-interact; gate: steps [1, 2] are mapped by order alone (order-dp): measure in the client first |
| 218 | 65961 | GaiUse613_00425 | 2.55 | 慶功會為誰而開 | 50 | 65958(n/i),65960(n/i) | installed | cutscene | - | installed; chain cut: previous [65958, 65960] not installed |
| 219 | 65962 | GaiUse614_00426 | 2.55 | 廢棄月臺的偶遇 | 50 | 65961 | OPEN (capability) | cutscene,eobj-interact* | - | closed capability: eobj-interact; gate: steps [4] are mapped by order alone (order-dp): measure in the client first |
| 220 | 65963 | GaiUse615_00427 | 2.55 | 漫長的慶功會 | 50 | 65962(n/i) | OPEN (scene-dispatch) | cutscene | - | event order has 8 entries but scenes 2..12 are 11: scene 2 (cutscenes 713/714) has no owner in IsAcceptEvent, seq 1 娜娜莫的侍女 owns a YesNo scene 3 plus scene 4 with 18 cutscenes (715..750), seq 2 皮平 scenes 7/8 (talk + cutscenes 751/752); which scene each talk plays, and whether a zone move follows, is not in the data (generator gate: steps [1, 2] order-dp).; gate: steps [1, 2] are mapped by order alone (order-dp): measure in the client first |
| 221 | 65964 | GaiUse616_00428 | 2.55 | 希望的燈火 | 50 | 65963(n/i) | installed | cutscene | - | installed; chain cut: previous [65963] not installed |

### Findings from the inventory (MEASURED from the table data)

- The walk is cut at many points even among installed quests. 8 installed quests have a previous quest that is not installed: 65590, 69422, 65622, 65625, 69424, 65906, 65961, 65964. So a normal walk from station 179 reaches only 65588 (once registered and 66996 granted) and then stops at 65589 (event-enemies).
- 2.55 is not linear. 65956 塔塔露的憂鬱 opens two branches, 65957 -> 65958 and 65959 -> 65960. 65961 慶功會為誰而開 (installed) requires both 65958 and 65960 (PreviousQuest join from msq-arr requirements). All four branch quests are OPEN (eobj-interact / event-enemies).
- Duties in range: CFC 27, 79, 59/60/61, 32, 84; QBs 101 and 5063. All are behind closed instance-duty / quest-battle. QB5063 has no entry interaction aligned, 0 enemies and no territory (msq-c.md section 7).
- No installed quest in the range has the qty-0 / counterMax>1 talk gap reported by lane msq-b (scan of the 16 installed todos).

## Open items (top first)

1. **65589 第四分隊的危機 (station 181) is the next wall.** It needs event-enemies (K2 kill + talk) and BNpcBase 3566 without BNpcName, and its steps 2 and 5 have scene gates. Until it is served, 65588 is a dead end and 65590..65598 stay cut.
2. 65614 交織的陰謀: YesNo talk chained to a cutscene (scenes 6 -> 7). A rule is needed for the Yes carrier of a bare \`return\` after YesNo with CancelEventScene on No. With a 'when any' plan a No would still play the cutscene and advance. SEQ_4 is absent from IsAcceptEvent.
3. 65963 漫長的慶功會: the owners of 3 of the 11 scenes are not in the data: scene 2 (cutscenes 713/714), the YesNo scene 3 and its 18-cutscene scene 4, and scene 8 (751/752). A zone move after the banquet is possible but unrecorded.
4. 65588 rewards: 4 optional (choice) items. No front path for the choice window is measured (same as lanes msq-a/msq-b).
5. Cutscene EventPlay flags (M1) for scene 6 / 9: the default flags are 0, and CUTSCENE_FLAGS_CANDIDATE is not the default.

## Questions only a live session can answer

1. 65588, with 66996 granted at Lv50 and OF_SCENES_NEW=1: does talking to 伊爾伯德 at seq 2 (石之家) play cutscene 606 via scene 6, and does the journal move to "和不滅隊作戰總部的勞班對話"? Does 阿爾菲諾 at seq 2 play the repeat scene 8?
2. 65588: is 1009960 (ACTOR3, no name) visible or targetable in 石之家 at seq 1/2, and what is it? Its scenes 5/7 are empty.
3. 65588 report: does scene 9 (cutscene 607 + QuestReward) show the 4-item choice window, and which return index carries the choice?
4. 65614 seq 3: after YesNo "Yes" in scene 6, what does the client return (empty, or [1])? After "No" (CancelEventScene), does the client send a scene return at all?
5. 65963: which talk or area trigger plays scene 2 (cutscenes 713/714), and does scene 4 end with a zone change?
