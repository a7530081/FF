# Lane job-WHM: 白魔道士 job quests Lv30-50

Result: inventory + inert per-quest definition files for the 7 quests of the WHM job chain; register.json is EMPTY (nothing is safe to register). Everything is DATA ONLY; nothing was run in the client or a server.

## Deliverables (this folder)
- `job-WHM.patch`: 11 new files, no edits to existing files. `git apply --check` from the repo root: OK. Also applied into an empty scratch repo and the checker passed there.
  - `tools/e27-job-WHM/build_whm_quests.py` (derives the data files from existing local data; deterministic)
  - `tools/e27-job-WHM/check_whm_quests.py` (checker)
  - `data/original-client/quests/e27-job-WHM/{65977,66615,66616,66617,66618,66619,66620}.json` (schema `e27-job-whm-quest/1`)
  - `data/original-client/quests/e27-job-WHM/register.json` (`quests: []`, `held` = blockers per quest) and `inventory.json` (12 rows: the 7 authored + 5 external)
- Switches: every quest file has `enabled:false, registered:false, live:false, registerEligible:false`; nothing reads the folder. Nothing to turn on until the integrator merges a non-empty register.

## Quest inventory (MEASURED = class-CNJ-WHM.json from the TC Quest/Action sheets, label client-sheet)
Chain (previousJoin all): 65977 -> 66615 -> 66616 -> 66617 -> 66618 -> 66619 -> 66620.

| id | TC name | Lv | issuer -> receiver | steps | action granted | blocker summary |
|---|---|---|---|---|---|---|
| 65977 | 領悟自然 | 30 | 艾・斯密・雅恩 @133 -> same | kill x3, talk, quest-battle 17 (t235) | 135 中療傷 | event-enemies, quest-battle; needs 65976 |
| 66615 | 偉人的後繼者 | 30 | 艾・斯密・雅恩 @133 -> 拉雅・奧・神納 @153 | talk, quest-battle 75 (t319) | 136 神速詠唱; unlocks WHM + 白魔道士之證 (otherReward 15, soul crystal 4547) | quest-battle; needs 65977 + 66049; job-change rule |
| 66616 | 森林的哀嘆 | 35 | 拉雅・奧・神納 @153 -> same | kill (慍怒元精) | 137 再生 | event-enemies |
| 66617 | 角尊的榮譽 | 40 | same | talk 阿・盧恩・神納 @152, kill | 131 大療傷 | event-enemies; BNpcBase 1938 unnamed |
| 66618 | 偉人的足跡 | 45 | same | eobj-interact x3 (祈禱), talk, deliver-item | none (ExpFactor 200) | eobj-interact; order-dp scenes |
| 66619 | 惡徒的報應 | 45 | same | talk x2, kill (紅腹盜墓蜂兵) | 139 神聖 | event-enemies |
| 66620 | 鎮撫的儀式 | 50 | same | eobj-interact, quest-battle 76 (t320) | 140 天賜祝福; 白癒長袍, 白宗裝備箱（品級90） | eobj-interact, quest-battle |

External rows in `inventory.json` (no definition file): 65629, 65976 (CNJ lane), 66049 青葉的思考 (MSQ, prerequisite of 66615), 66660 復甦的上古武器（酒神杖） (relic, also needs 66241), 67255 不淨之物 (follows 66620, also needs 65964). Per-quest NPC ids, positions, territories, todo texts, rewards (items, choices, ExpFactor, gil) and quest-battle references are in the JSON.

Action ids 135/136/137/131/139/140 agree with `progression/CNJ.json` clientGates.questGated unlockLink (checker asserts it).

## Why register.json is empty (MEASURED)
- `ClientQuests.FrontServedCapabilities` (parsed by the checker from the source; same at HEAD and in the working tree) = guild-join, scene-zone-move, hand-over, cutscene.
- Capabilities needed: event-enemies (65977, 66616, 66617, 66619), quest-battle (65977, 66615, 66620), eobj-interact (66618, 66620). No WHM job quest is within the served set, and the chain is serial, so none is reachable.
- Upstream also blocks: 65629 (event-enemies), 65976 (quest-battle 56), 66049's prerequisites reach 66216-66218 (quest-battle).

## Evidence labels
- MEASURED: quest ids, names, levels, prerequisites, issuer/receiver, rewards, actions, todo texts, quest-battle sheet rows (class-CNJ-WHM.json, coverage-arr-e25d.json, progression/CNJ.json, quest-battles/{17,75,76}.json).
- INFERRED: kill names 污濁的土元精 (BNpcName 134), 慍怒元精 (2043/2045), 紅腹盜墓蜂兵 (2046/2047/2048) come from Garland sole-pairing (kill-bindings-e25d.json, tier T3 INFERRED), not from a TC-sheet placement; journal text SEQ mapping (INFERRED per source).
- REFERENCE only: quest-battle enemy/ally names (Sapphire legacy layout, name read by id from the TC sheet); win/lose/waves are 改編.
- OPEN: BNpcBase 1938 (66617) name; 〔…〕 macro texts in todos; EXP amount (ParamGrow); contents of 白宗裝備箱（品級90）; the packet that sets the client quest-completed flag for client-gated actions 135/136/137/131/139/140; how the WHM job change itself is granted (66615; `ClassAdvance.cs` is untracked at HEAD, not inspected for dependency).

## Ran / could not run
- Ran: build script, checker (PASS; also fails as expected when a file is made enabled), `git apply --check`, apply into an empty scratch repo plus checker there. Python only, read-only on the repo; scratch under the session scratchpad.
- Not run: .NET (no C# change), any server, any client, scene/dispatch verification.

## Questions only a live session can answer
- Which packet sets the quest-completed flag that unlocks 中療傷/神速詠唱/再生/大療傷/神聖/天賜祝福 on the original client.
- 66615: entry prompt and win/lose of quest battle 75; whether the class change is granted by quest reward or server logic.
- 66618: emote 祈禱 at the three 墓碑 (eobj) and the 鎮撫裝束 hand-over order.
- Displayed enemy names for 66616/66617/66619 in the client (rule: verify displayed name).
