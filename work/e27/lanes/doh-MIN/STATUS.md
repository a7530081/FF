# Lane doh-MIN (採掘師 MIN class quests to Lv50) - STATUS

Date 2026-12-12. Patch lane: nothing in the main tree was edited; everything is in this folder. Nothing was run in the game or a server; no client behaviour is claimed.
Labels: MEASURED = read from a project data file (path) or an installed TC sheet row by `check_doh_min.py` in this session; INFERRED; OPEN.

## Result
- `doh-MIN.patch` (17 NEW files, 0 edits, `git apply --check` from the repo root: OK) adds `data/original-client/quests/e27-doh-MIN/`: `register.json`, 14 definition files (`<questId>.json`), `check_doh_min.py`, `test_check_doh_min.py`.
- Servable on today's served capabilities (guild-join, scene-zone-move, hand-over, cutscene): only **65728 如何加入採掘師行會** (guild-join) and **66133 採掘師阿達爾博塔女士** (plain talk/report, no capability). Their definition files are in the e25d shape (steps/interactions/rewards/capabilities) with `sceneMapFile: null` (no scenes/<id>.json was generated; scene-map facts are inlined). Data only: nothing reads the folder until an integrator merges it into playable/definition lists.
- The other 12 (66135 .. 66182 = class quests Lv1-50, plus 67616 Lv50 Heavensward hand-off as the boundary) are BLOCKED. Their definition files carry `status: inert` and capabilities `hand-over, inventory-item-hand-over, inventory-item-count-todo, gather-node`, so `QuestCatalog.Reachable` can never make them offerable. Item requirements are recorded (below).
- Switches: none. No default-off flag is needed because no existing code or list references the new folder.

## Why the hand-over quests are blocked (MEASURED lua-static, data/story/scenes/<id>.json)
Each of 66135-66182 asks for a gathered BAG item: `GetTodoArgs` = `GetNumOfItems(RITEM0, NUM_OF_ITEMS_FILTER_NQ_OR_HQ, ...)` vs a constant, and the report scene calls `NpcTrade(NPC_TRADE_INVENTORY_MODE_NORMAL, ..., RITEM0 / GetNpcTradeItemInfo)` (66135 has the literal `RITEM0, 10`). The served hand-over (`QuestRules.HandOver`, ClientQuests.cs ~553) only models event items ("nothing is removed") and never checks the bag; and no served path produces the item (no gathering nodes). Letting the capability name `hand-over` through would let a player skip the gathering, so the definitions use the unserved names above.

## Required items (RITEM0 from questParams; quantity from the Lua constant, equals the journal text; names/stack/gathering from the Item/Gathering* sheets)
| quest | Lv | item (id) | qty | node bases (type, base GatheringLevel) -> territories with real GatheringPoint rows | Recipe use (ingredient/result) |
|---|---|---|---|---|---|
| 66135 紅銅色的寶物 | 1 | 銅礦 5106 | 10 | base 153 (採掘, 5) -> 141 (4 pts), base 154 (採掘, 5) -> 140 (4 pts) | 10/0 |
| 66136 獸死留骨 | 5 | 骨片 5432 | 10 | base 157 (採掘, 5) -> 141 | 11/0 |
| 66138 古代黑刃 | 10 | 黑曜石 5124 | 10 | base 156 (採掘, 10) -> 140 | 2/0 |
| 66139 朱紅色的岩石因緣 | 15 | 朱砂 5519 | 10 | base 159 (碎石, 15) -> 140 | 1/0 |
| 66140 先人的智慧和新人的設想 | 20 | 1級碳化黑暗物質 5599 | 15 | base 164 (碎石, 20) -> 134 ; also base 35 (採伐, 20) -> 138 (BTN, not MIN) | 0/0 |
| 66141 產生氣泡的天然水 | 25 | 氣泡水 5491 | 15 | base 47 (採掘, 25) -> 153 | 8/0 |
| 66142 黑龍騰起風雲變 | 30 | 飛龍黑曜石 5125 | 15 | base 168 (採掘, 30) -> 145 | 15/0 |
| 66179 精誠所至 | 35 | 紫水晶原石 5138 | 20 | base 178 (採掘, 35) -> 148 | 2/0 |
| 66180 玉石之差 | 40 | 翡翠原石 5168 | 20 | base 180 (採掘, 40) -> 155 | 2/0 |
| 66181 琥珀色的悔意 | 45 | 綠金礦 5115 | 20 | base 186 (採掘, 45) -> 139 | 6/0 |
| 66182 峽谷深處的陽光 | 50 | 玄鐵礦 5121 | 3 | base 222 (採掘, 50) -> 155 point 31010 only (Type 2, Count 6; hidden node, 1 AM); bases 418/432 (Lv60) have template rows only | 4/0 |
Territory-level agreement with the journal text (e.g. 66181 石綠湖 -> 139, 66180 巨龍首 -> 155, 66179 中央林區 -> 148) is INFERRED by reading text vs sheet; the sheet itself gives territory ids and PlaceName only. Rows with TerritoryType <= 1 / empty PlaceName are counted as `templatePointRows` (INFERRED to be unplaced). Placement coordinates of nodes: not in any repo data (OPEN).
Rewards (MEASURED, data/story record): see register.json `rewards` per quest (gil, expFactor, items, optional choices, unlockParams). 66133 gives 風化十字鎬 2519; UNLOCK_IMAGE_CLASS_MIN / UNLOCK_IMAGE_GATHER_BOOK / GEARSET_UNLOCK are side effects not modelled by the rules host (OPEN).

## Codex pack check (work/codex/systems/{gathering,crafting}, apply-order rows 6 and 8) against local sheets
- MEASURED no data mismatch: the 3 gathering samples (30012, 30013, 32843) and 3 recipe samples (1, 2, 3) equal the local sheets field by field.
- Mismatches / gaps for MIN (details: register.json `codexComparison.mismatchesAndGaps`):
  - G1 none of the samples is a MIN-quest point (32843 = 重建用的鐵礦 only); `suggestedGatheringSamples` gives one real GatheringPoint id per quest item (e.g. 5106 -> 30409, 5432 -> 30425, 5124 -> 30421, 5121 -> 31010) for extract.py.
  - G2 gathering rule checks `GatheringType` (toolType) only; no ClassJob, so MIN -> {採掘 0, 碎石 1} is not enforced (mapping INFERRED).
  - G3 no level input (GatheringLevel 5 for the Lv1 copper quest; whether Lv1 may open it is OPEN).
  - G4 玄鐵礦 point 31010 has pointType 2 / Count 6, outside the pack's ordinary-point (Type 1) scope.
  - G5 no node placement/instance data exists, so `Open(... instance ...)` has no source.
  - C1 recipe sample 1 uses 銅礦 and sample 3 uses 骨片 (the quest items of 66135/66136); crafting deducts NQ only while the quest counter accepts NQ or HQ.
  - C2 MIN has no craft (CraftType rows are the 8 DoH crafts).
  - P1 (project, not Codex) 65728 `Quest.ClassJobUnlock` = 0 and `ClassJob 16 UnlockQuest` = 0 (THM 65719 = 7): joining the MIN guild does not admit the class through the existing ClassJobUnlock path; who grants ClassJob 16 is OPEN (66133's reward scene shows UNLOCK_IMAGE_CLASS_MIN; questParams CLASSJOB 16).

## Checker and what I ran
- `check_doh_min.py [--root DIR] [--no-sheets] [--json]` re-derives every register/definition fact from data/story + data/original-client (+ sheets via tools/job_audit/local_excel.py, columns validated against the local EXH offsets/types) and fails on stale data, on a blocked quest marked servable, on a servable quest with an unserved capability, and when ClientQuests.cs and event_flow.py disagree on the served set.
- Ran: `git apply --check doh-MIN.patch` (repo root): OK. Applied into a scratch dir (outside the repo), `E27_ROOT=D:/Download/remake ... -m unittest discover`: 10 tests OK (29 s with sheets); checker: `servable quests: [65728, 66133]`, `errors: 0`.
- Not run: .NET build/tests (no C# touched), any game/server, the writer's suites. The checker reads the working-tree ClientQuests.cs/event_flow.py: when the writer adds a served capability, `servedCapabilities` fails on purpose - regenerate with `gen_register.py` (this folder, not in the patch; needs `stage/`), then rebuild the patch.
- Folder helpers kept here for reproduction (not in the patch): `gen_register.py`, `sheets_min.py`, `dump_cols.py`, `cols.json`, `codex_cmp.py`, `probe2.py`, `stage/`.

## Questions only a live session can answer
1. NpcTrade mode NORMAL with a bag item: is the answer carrier the same as the measured event-item trade (cancel `[]`, confirm `[1]`, docs/original-client-play.md:4458), and who removes the stack?
2. Does the client send Talk 766 (or its own opcode) when a gathering node is used; how are node instances laid out in the installed layout?
3. Can a Lv1 MIN open GatheringLevel 5 nodes; which tool (十字鎬 vs 碎石錘) the client demands.
4. Scene order of 66139/66142/66179-66182 (speaker-join/inferred-order) and which scene is the trade window.
5. What actually adds ClassJob 16 on 65728/66133.
