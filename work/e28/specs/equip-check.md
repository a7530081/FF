# E28 spec: equip-check (quests that branch on what the player is wearing)

Date 2026-12-13. Read-only spec writer. Nothing is implemented and nothing has been played. This file is the only output.
Marks:
- **MEASURED** (file:line): read in code or docs at HEAD 740b4dbb.
- **MEASURED-static**: decoded client Lua or TC sheet data read here, with no client run.
- **MEASURED-live**: owner session live3, front log `work/original-client-run/logs/play-1797112684-front.log`, cited as F<line>; rules log `...-rules.log`, cited as R<line>.
- **REFERENCE**: Sapphire in the R10 reference folder. Clue only; every id was re-checked against local data.
- **INFERRED**: best-evidenced guess.
- **OPEN**: unknown.

Writer read:
- work/e28/live3.md (whole), work/e28/plan.md:42, work/e27/lanes/arr-quest-status-v2.json (4 rows), msq-a STATUS.md:118-143, build_e27a.py:83-100, FINAL/READY.md
- data/story/scenes/{65985,66081,66088,66110}.json, data/story/quests/quests/<id>.json, data/story/msq/quests/<id>.json
- data/original-client/{items/items.json, travel/warps.json, travel/room-warps.json, travel/territories.json, quests/scenes/<id>.json, quests/definitions-e25d.json, quests/scene-flags.json}, data/territories/served-index.json
- scene_flow.py, event_flow.py, event_packets.py, inventory_flow.py, bridge_front.py, quest_trial.py, station_flow.py, trade_multi.py, room_warp.py
- QuestHost.cs, ClientQuests.cs, RunService.Quests.cs, RunService.Items.cs, ClientInventory.cs, InventoryHost.cs, SaveStore.cs, Program.cs, QuestTrial.cs, RoomWarpHost.cs
- docs/original-client-{event,inventory}-packets.md, the sibling spec work/e28/specs/qty0-multi-talk.md
- Codex work/codex/hw-base/desert-contacts/Rule.cs.in (read-only), work/codex/takeover2/missing-34
- Sapphire ManFst009.cpp and SubWil129.cpp (reference)

## 0. Defect

- These four quests are closed by the token `equip-check`, and nothing else closes them (arr-quest-status-v2.json, rows 65985/66081/66088/66110: `closedTokens ['equip-check']`; plan.md:42). MEASURED.
- No lane registers them. msq-a lists them as notRegistered with blockerKind equip-check (msq-a FINAL/READY.md:27,43,61). STATUS.md:118-143 says: "That capability does not exist. Playing the 'wearing' scene without checking would be an adaptation." MEASURED.
- definitions-e25d.json carries all four with `capabilities []`, but their scene heads are wrong (order-dp). In data/original-client/quests/scenes/<id>.json:
  - 65985 seq1 艾斯塔娜 has head 5 (the *not-wearing* scene) with completesStep true. Scenes 2, 3 and 4 are unused.
  - 66110 seq1 villagers have heads 12-16 (a mix of wearing and not-wearing scenes). Seq2 has head 20 (that is seq3's head). Scenes 19 and 21 are unused.
  - MEASURED-static. Installing the current maps would advance on the wrong scene.
- Today the front can never play a re-issue NPC: `scene_interaction` skips every seq≠0 interaction whose completesStep is false (event_flow.py:366). It also skips any interaction that contains a fade-out-without-fade-in scene (:370). MEASURED.
- No server code reads the equipped container for a quest. The only precedent is Codex's quest-specific rule for 67884 (work/codex/hw-base/desert-contacts/Rule.cs.in:35-36), which checks `ClientInventory.Get(Equipped,3)==2995 && Get(Equipped,6)==3306`. It is not adopted (see §7). MEASURED.

## 1. What the client does (evidence table)

| # | Fact | Label | Source |
|---|---|---|---|
| E1 | 65985 IsQualified returns `[false, QUALIFICATION_EQUIP]` for SEQ_1, ACTOR1 (艾斯塔娜 1000286) when `IsItemsEquipped(RITEM0)==false`; RITEM0 = 2651 | MEASURED-static | data/story/scenes/65985.json hooks.IsQualified |
| E2 | 66088 has the same shape: ACTOR1 巴薩羅繆 1001821, RITEM0 4196 | MEASURED-static | scenes/66088.json hooks |
| E3 | 66081 and 66110 use `GetNumOfItems(RITEM0, NUM_OF_ITEMS_FILTER_NQ_AND_HQ, false, true)` and return `QUALIFICATION_EQUIP+QUALIFICATION_ITEM`. The decoded comparison reads `not (not … < 0)`; the operand was lost in the decode | MEASURED-static (shape); OPEN (exact operand) | scenes/66081.json, 66110.json hooks.IsQualified |
| E4 | GetListenItems names the items per NPC: 65985 ACTOR2 (貝亞坦) → 2651; 66081 ACTOR1 and ACTOR2 → 3760; 66110 SEQ_1 ACTOR1/ACTOR0 and SEQ_3 ACTOR7/ACTOR0 → 2995 + 3306 | MEASURED-static | hooks.GetListenItems |
| E5 | Branch meaning is in the dialogue. Wearing: ESTAINE_13 "面具都已經戴上了嗎?…", ZANTHAEL_13 "……噢，你穿的是〔…〕！", BARTHOLOMEW_11 "……呀，這耳飾！", KNERL_11 "又有新的貧民…", THANCRED_70 "變裝看起來沒問題了". Not wearing: ESTAINE_11, ZANTHAEL_11/12, BARTHOLOMEW_12/13, KNERL_12 "……是冒險者啊。", THANCRED_65/66 "快把…穿上啊" | MEASURED-static | data/story/quests/quests/<id>.json text |
| E6 | The Sapphire chain for 65985: Actor1 → Scene2. On return, `GearSet0 Head == Ritem0` → Scene3 → Scene4 (FADE_OUT\|CONDITION_CUTSCENE\|HIDE_UI) → warp to the 179 instance, then SeqFinish. Otherwise Scene5 | REFERENCE | ManFst009.cpp:134-146, :152-174 |
| E7 | Sapphire 65985 re-issue: Actor2 → Scene6 → addItem(Ritem0), with the comment "Client handles if you can interact" | REFERENCE | ManFst009.cpp:189-198 (via :64-99) |
| E8 | Sapphire 65985 door: Actor4 → Scene8; result 1 → warp to 205 at (31, 1.6, 25.5), yaw -2.68533 | REFERENCE | ManFst009.cpp:218-230 |
| E9 | Sapphire 66110: Scene1Return grants 2995 and 3306. Each villager: intro → check (Body==2995 && Legs==3306) → wearing scene (UI8AL+1, setBitFlag8) or not-wearing scene. Advance at UI8AL≥5 (reset UI8AL and flags). Re-issue at scenes 18 and 23. Seq3: 20 → check → 21 (3074 flags) or 22 | REFERENCE | SubWil129.cpp:157, :188, :191-195, :207-223, :144-149, :416-424, :447-462, :459, :486-494 |
| E10 | No Sapphire file exists for ManSea009 (66081) or ManWil009 (66088). Their Lua has the same scene numbering (2 head, 3 wearing, 4 cutscene, 5 not wearing, 6 re-issue, 7/8 finish) | MEASURED (file search); INFERRED (same chain) | reference folder; scenes/66081.json, 66088.json |
| E11 | Head scenes have a different opening step from the branch scenes. 65985: scene 2 starts with TurnTo, scenes 3/5 with PlayActionTimeline. 66110: scene 2 starts with TurnTo, 3/4 with PlayActionTimeline (same for 5 vs 6/7 and 20 vs 21/22). This fits "head, then branch" in one event | MEASURED-static | scene step lists |
| E12 | IsAcceptEvent, 65985 SEQ_1 ACTOR1: false once `1 <= UI8AL`. 66110 SEQ_1 ACTOR1..5: false once `5 <= UI8AL`, so credited villagers stay clickable until 5/5 (pattern **S** of qty0-multi-talk) | MEASURED-static | hooks.IsAcceptEvent |
| E13 | The client sends no 766 when IsAcceptEvent is false | MEASURED-live (analogue) | qty0-multi-talk.md:63-64; live3.md:39, :111 |
| E14 | Whether the client sends Talk 766 at all when IsQualified is false | **OPEN**; INFERRED yes (scene 5 exists in the client's own script; E6) | the docs' local-start path is doc :48 |
| E15 | Equipping is client-first. The client moves the item and sends InventoryModify 355; the server answers 836 type 7, then 420/337/521 | MEASURED | docs/original-client-inventory-packets.md:216-231, :300-316 |
| E16 | Live 355s for equipping arrived (F36921 Exchange 3206/0 → 1000/7; F50292 3500/0 → 1000/0; F85641 3203/0 → 1000/4). **All four live inv-ops were refused by the rules host**: R486, R732, R759, R1800 `HANDLE ERROR Stored operation receipt is invalid.` The owner still saw the gloves worn (live3.md:98) | MEASURED-live | front and rules logs; live3.md:170-172, :234 |
| E17 | Cause of E16: operation ids are `of-<what>-<tick>-<++op>` with tick=1 at each session start (Program.cs:77, :586). A new session reuses ids that are already in the save; `SaveStore.Mutate` replays the stored receipt (SaveStore.cs:105/:116), and deserialising it as the wrong outcome type throws (:370-371) | INFERRED (consistent with code; not reproduced) | — |
| E18 | Front mirror: `inv_mirror.apply` runs only for an accepted inv-result (bridge_front.py:2392-2393, :2121-2122, :2325-2334). Quest reward loot is **not** applied to the mirror (`_apply_quest_msg`, event_flow.py:941-968) | MEASURED | — |
| E19 | Items (TC sheet): 2651 默諾阿面具 Head (slot 2), unique, untradable; 3760 飄羽靴 Feet (7), unique; 4196 義士的耳飾 Ears (8), unique; 2995 風化束腰牧衣 Body (3); 3306 風化牧羊褲 Legs (6) | MEASURED-static | data/original-client/items/items.json |
| E20 | Rules equipped container 1000, slots 0..13 = MainHand, OffHand, Head, Body, Hands, Waist, Legs, Feet, Ears, … | MEASURED | ClientInventory.cs:13-21 |
| E21 | The item for 65985/66081/66088 comes from the previous quest's reward: 65984 祭典的準備 → 2651, 66226 紳士淑女的嗜好 → 3760, 66177 籌備晚餐會 → 4196 (all playable-untested). No local source grants 2995/3306 for 66110; Sapphire grants them on accept (E9) | MEASURED-static (rewards); REFERENCE (66110 grant) | quests/<id>.json rewards; arr-quest-status-v2.json |

## 2. Packets (no new opcode in either direction)

Client → server (all existing):
- Talk **766**, 16 B: `+0 u64 target, +8 u32 handler, +0xc u32 0`. Handler = 0x10000 + quest row low part, e.g. 65985 → `c1010100`. MEASURED (doc :47-48, :154; live raw F12312 `d63a3c00010000001502010000000000`).
- Scene return **710** (≤2 params, 16 B) / **486** (≤4 params, 24 B), laid out as `+0 u32 handler, +4 u16 scene, +6 u8 status, +7 u8 count, +8 u32 params[]`. MEASURED (doc :161; F34123, F12331).
  - Head, branch and cutscene scenes return `[0,0]` or empty: MEASURED-live for plain talks (live3.md:45, :79).
  - The door scene returns the YesNo answer: 65985 scene 8 returns decode register `ret#4`, 66081 scene 8 returns `ret#6`; both are the YesNo result (MEASURED-static). It arrives as params[0] = 1 for Yes. INFERRED; Sapphire tests result 1 (E8).
- InventoryModify **355**, 48 B: `+0 ctx, +4 kind (0x16b Move / 0x16c Exchange), +0xc src container, +0x10 src slot u16, +0x14 src qty, +0x18 src item, +0x20 dst container, +0x24 dst slot u16, +0x28 dst qty, +0x2c dst item`. MEASURED (inventory doc :216-231; F36921 hex `020000106c01000000000000860c0000…e8030000070000000100…`). The equip-check reads its *effect*, not a new packet.

Server → client (existing builders, unchanged bytes):
- EventStart **721**, 24 B (event_packets.py:75). EventPlay **502** family, layout `+0 u64 target, +8 handler, +0xc u16 scene, +0x10 u64 flags, +0x18 u8 count, +0x1c params` (event_packets.py:82). EventFinish **177**, 16 B (event_packets.py:95). All MEASURED.
- EventPlay flags for scene 4 (65985/66081/66088) and scenes 1 and 21 (66110) come from scene-flags.json rows: value **3074** = FADE_OUT 0x2 | CONDITION_CUTSCENE 0x400 | HIDE_UI 0x800, the same value as 35 existing cutscene rows. REFERENCE for 65985/4 and 66110/1,21 (E6, E9). For 66081/4 and 66088/4 it is INFERRED by analogy. Applied only under OF_QUEST_SCENE_FLAGS=1, which Play-Trial.cmd:8 already sets.
- UpdateQuest **718**, 24 B (event_packets.py:266): `+0 u8 slot, +4 16-byte entry`. In the entry, `+0 quest u16, +2 seq u8, +0xa..+0xf vars` (doc :238-256). Live example F2063. QuestCompleteFlag **419** (event_packets.py:296; F12338). QuestTracker 820. All MEASURED.
- Item grant (re-issue / accept grant): the existing quest `reward.loot` path, `inv_flow.loot_packets_from` (inventory_flow.py:268-289) → UpdateInventorySlot **835** (64 B, same layout as 416; inventory doc :147) + SystemLogMessage **488** row LOG_OBTAINED_ITEM 750 (inventory_packets.py:131, :214, :239). MEASURED-live on rewards (F34629-F34639).
- Move to a room (door Yes): the existing cross-territory arrival `Program.ArriveTravel` (Program.cs:2016-2046), which already serves RoomWarpHost. Its zone-change sequence is unchanged. MEASURED (code); MEASURED-live for the room-warp precedent per that lane.

## 3. Quest-definition fields (data table + loader)

New table **`data/original-client/quests/equip-check.json`**:
- It is generated by `tools/quest_equip/build_equip_check.py` (with `check_equip_check.py`) from the Lua hooks, items.json and msq popRanges.
- Names are copied verbatim from the TC sheets, and the generator refuses a row whose item slot disagrees with items.json.
- One row per quest:

```json
{ "quest": 65985, "name": "大御靈祭典", "basis": "lua IsItemsEquipped + ESTAINE_11/13 text; REFERENCE ManFst009.cpp:134-146",
  "checks": [ { "seq": 1, "npc": 1000286, "items": [ {"item": 2651, "name": "默諾阿面具", "slot": 2} ], "quality": "nq-or-hq",
                "head": 2, "wearing": [3, 4], "notWearing": [5], "completesOn": "wearing" } ],
  "reissue": [ { "seq": 1, "npc": 1000153, "scene": 6, "items": [2651] } ],
  "acceptGrants": [],
  "arrive": [ { "seq": 255, "npc": 1000460, "scene": 8, "yes": 1, "territory": 205, "popRange": 3877982,
                "position": [42.652, 5.816, 39.552], "yaw": -2.307689905166626, "basis": "warps.json row 131121 + msq popRange" } ],
  "innAfter": { "scene": 4, "territory": 179, "popRange": 4106221, "position": [1.693, 0.0, -4.767] } }
```

The other three rows (all ids, names and scenes are MEASURED-static from the files named in §1 and the NPC placement files):

| Quest | Check (seq, NPC, items, head → wearing / not wearing) | Re-issue | Accept grant | Arrive / inn |
|---|---|---|---|---|
| 66081 後桅塔晚餐會 | seq 1, 1001029 贊特海爾 (129), 3760 飄羽靴 slot 7; 2 → [3,4] / [5] | 1003355 嘉・娜希姆 (129), scene 6, [3760] | — | seq 255, 1001029 scene 8, Yes (V5) → 198 popRange 4146949 (-0.052, 1.0, 7.8), yaw OPEN; inn 177 popRange 4146938 |
| 66088 王宮的晚餐會 | seq 1, 1001821 巴薩羅繆 (131), 4196 義士的耳飾 slot 8; 2 → [3,4] / [5] | 1004093 賽倫蒂碧提 (131), scene 6, [4196] | — | none (reward 1004004 勞班 in 130); inn 178 popRange 4108401 |
| 66110 消失之人的下落 | seq 1, five villagers 1003947 內爾 / 1004325 斯威恩希爾特 / 1004327 奧里爾迪絲 / 1004506 艾爾姆嘉德 / 1004556 阿德爾斯塔恩 (145), items 2995 slot 3 + 3306 slot 6; heads 2/5/8/11/14 → wearing 3/6/9/12/15 / not 4/7/10/13/16, `completesOn: "wearing"`, counted by multi-talk (§4.4). Seq 3, 1004330 桑克瑞德; 20 → [21] / [22] | seq 1: 1003929 伊桑巴德 scene 18; seq 3: 1003929 scene 23; items [2995, 3306] | [2995, 3306] (REFERENCE E9; INFERRED, see V6) | none (reward 1005116 敏菲利亞 in 212, served) |

Corrected scene maps: an in-memory overlay, with the scene files unchanged, following the trade_multi.py:105-151 pattern.
- 65985: seq0 繆恩 0→1 (unchanged). Seq1 艾斯塔娜 playPlan `[2, {when equipped: 3→4}, {when not: 5}]`; 貝亞坦 6 (re-issue, completesStep false). Seq255 寂靜的魔道士 8 (arrive), 嘉恩・艾・神納 7 (reward).
- 66081: seq0 巴德龍 0. Seq1 贊特海爾 `[2, eq: 3→4 | not: 5]`; 嘉・娜希姆 6. Seq255 贊特海爾 8 (arrive), 梅爾維布 7 (reward, in 198).
- 66088: seq0 莫莫蒂 0→1. Seq1 巴薩羅繆 `[2, eq: 3→4 | not: 5]`; 賽倫蒂碧提 6. Seq255 勞班 8 (reward).
- 66110: seq0 伊桑巴德 0→1 (+acceptGrants). Seq1 villagers as in the table; 桑克瑞德 1004324 17 (talk, completesStep false); 伊桑巴德 18 (re-issue). **Seq2 1004324 head 19** (the current map says 20, which is wrong; Sapphire :431-444 agrees with 19), completes. Seq3 1004330 `[20, eq: 21 | not: 22]`; 伊桑巴德 23 (re-issue). Seq255 敏菲利亞 24 (reward).
- MEASURED-static scene content, REFERENCE chain.
- Scene 19 ends with `Transparency TRANS_TYPE_FADE_OUT` on the NPC, not a screen fade, so it must not be flagged fadeOutWithoutFadeIn.
- The overlay sets `fadeOutWithoutFadeIn: false` explicitly for scene 4 (66081/66088 open with FadeOut, then a cutscene) and for scenes 1 and 21. Basis: 33 playable cutscene precedents ("EventFinish fades in", msq-a READY). INFERRED.

Loader additions:
- **ClientQuests.cs**:
  - `QuestStepDef` gets an init prop `EquipCheck` (`EquipCheckStep(IReadOnlyList<EquipNeed> Items, IReadOnlyList<int> Npcs)`, where `EquipNeed(int Item, int Slot)`). It sits next to `TargetEobjs`/`Qty` at :22-40 and is attached at load from the table.
  - `QuestDef` gets `AcceptGrants` (`int[]`) and `Reissue` (`IReadOnlyList<ReissueDef(int Seq, int Npc, int[] Items)>`).
  - Quests without a row are byte-identical.
- **definitions/playable**: the four quests get `capabilities: ["equip-check"]`. The row is the definition source (§8); the remaining step shapes come from definitions-e25d.json.
- 66110 seq1: the definition gets `qty 5` from Lua GetTodoArgs max 5 (MEASURED-static) and is counted through the qty0-multi-talk table row (mode S, need 5, total UI8AL). 桑克瑞德 and 伊桑巴德 are "present" objectives and must be **excluded** from that row's targets.

## 4. State machines

### 4.1 Front (new module `work/original-client-run/equip_check.py`, hooks like trade_multi.py)

```
install(flow, mirror_fn): switch on -> SUPPORTED_CAPABILITIES += {'equip-check'} (event_flow.py:376), station_flow CAP_TOKEN gets
  'equip-check':'equip' (:66), scene overlay (above), flow.equip_state = state_fn
state_fn(qid, seq, npc) -> True/False/None:
  row check for (qid, seq, npc) or None
  source = OF_EQUIP_CHECK_SOURCE: 'rules'  -> inv_mirror.slots[(1000, slot)].item == item for every need   (mirror = rules truth, E18)
                                   'client' -> shadow: every client 355 applied locally whatever the rules answer (E16 fallback)
  any slot unknown -> False (logged 'equip-check: slot (1000,s) unknown -> not wearing')
pre_route(flow, s, step, qid, base, act)   [called next to tm.pre_route, event_flow.py:1012]
  act.seq has a reissue row with npc == base:
      held = count(item) > 0 for every item (mirror: all containers incl. 1000)
      OF_EQUIP_CHECK_REISSUE=missing (default): held -> flow._finish (no scene), note 'reissue: items held'
                                                 else -> _scene_begin(synthetic {playPlan:[scene], completesStep:false, reissue:True})
      'always': always play the scene, grant only the missing ones
      on that scene's return: rules {type:'quest-op', op:'reissue', questId, seq, npc}
  otherwise False (normal routing; the equip branch is done by SceneRun)
```

SceneRun changes (scene_flow.py):
- `_cond_ok` (:110) gets a new op `{"op":"equipped","value":true|false}`. It is evaluated through `self.equip_state(q, seq, npc)`, read once when the head scene returns. `None` (no hook) means the condition is false; then no branch scene plays and nothing advances, so the change is safe when switched off.
- Playplan entries can carry `completesStep`. At the end of the run (:277) the talk op is sent only if the **last played** entry has `completesStep` true. If no entry carries it, today's interaction-level flag is used. As a result the not-wearing path plays scene 5 and finishes with result 1 but sends no rules op.
- The talk op carries `equipClaim: true` when the wearing branch was taken (only on equip rows).
- `scene_interaction` (event_flow.py:366): seq≠0 interactions with `reissue: true` pass the completesStep filter only through equip_check.pre_route.

Event per click (single NPC, e.g. 65985 艾斯塔娜):
```
766 -> 721 + 502(scene 2) -> 710 -> [equip_state] -> wearing: 502(3) -> 710 -> 502(4, flags 3074) -> 710/486 -> rules talk(equipClaim)
                                                     -> answer: 718 (seq 255) + 820 -> 177 result 1 -> innAfter (V3)
                                                  not wearing: 502(5) -> 710 -> 177 result 1 (no rules op, quest unchanged)
rules refusal 'not-equipped' -> 177 result 0 (event_flow.py:737-753), note 'equip-check: rules disagree with front view'
```
Door click (seq 255): `766 -> 721 + 502(8) -> 486 [Yes] -> 177 -> rules {type:'quest-arrive', questId, npc}` is sent after EventFinish (the quest_trial.after_rules pattern, quest_trial.py:137-166). The host answers with the ArriveTravel zone change. On No (141 / CancelEventScene) the event finishes and nothing is sent.

### 4.2 Rules host (new `src/Reimagined.Runs/QuestEquipCheck.cs`; ops in RunService.Quests.cs, all through `store.Mutate`)

```
EquipCheck.On   : env OF_EQUIP_CHECK == "1", read on every call (like TradeMulti.On, QuestTradeMulti.cs:100)
EquipCheck.Source: env OF_EQUIP_CHECK_SOURCE ('rules' default | 'client')
Satisfied(inv, need) : all need.Items: inv.Get(1000, slot)?.ItemId == item   (HQ ignored: same ItemId, ItemStack.Hq flag; E3 'NQ_AND_HQ')
Talk(log,q,npc) [ClientQuests.cs:535-547], step has EquipCheck and npc in its Npcs:
   On false                          -> today's path (row unused; quest is not installed then anyway)
   Source rules  and !Satisfied      -> refuse 'not-equipped'
   Source client and !equipClaim     -> refuse 'not-equipped'   (log 'equip claimed by client view' when accepted on claim only)
   else -> existing Credit (single NPC: Advance; 66110 seq1: multi-talk S rule, already-credited refusal unchanged)
Reissue(op,q,npc): quest active, seq/npc match a ReissueDef else refuse 'not-a-reissue';
   missing = items where inv.Count(item)==0 (Count covers bags, armoury and 1000; unique items never doubled)
   missing empty -> accepted, reason 'already-held', no change
   else rules.Add each (ItemRules, as GrantItem RunService.Items.cs:187) in the SAME Mutate as the check
Accept(...): after the existing accept, for AcceptGrants items with Count==0 -> rules.Add (66110 only); bag full -> accept still
   succeeds, reason note 'grant-bag-full' (re-issue NPC 18 covers it)
Arrive(op,q,npc): quest active, seq 255 (or the row's seq), row arrive npc -> ArriveTravel(territory, position, yaw, 'quest-arrive q')
   unserved territory -> refuse 'not-served'
```

### 4.3 Host protocol (QuestHost.cs:83-125, answer :171-196)

| Request | Answer |
|---|---|
| `{type:"quest-op", ctx, op:"talk", questId, seq, npc, equipClaim?}` | existing `quest-result`; new refusal reason `not-equipped` |
| `{type:"quest-op", ctx, op:"reissue", questId, seq, npc}` (new; currently goes to the `unknown-op` default) | `quest-result` op `reissue`, accepted, reason null or `already-held`. `reward` = `{exp:0, gil:0, items:[…], loot:{type:"inv-loot", source:"quest-reissue", changed:[…]}}`, the same shape as reward loot, so `_apply_quest_msg` sends 835+488 unchanged |
| accept answer for 66110 | existing accept `quest-result` plus `reward.loot` with source `quest-accept-grant` |
| `{type:"quest-arrive", ctx, questId, npc}` (new top-level message, routed like `trial move` Program.cs:911 / :2067-2085) | the ArriveTravel zone change, or `{type:"quest-arrive-result", accepted:false, reason}` |

Front fix in the same change: `_apply_quest_msg` must also apply `reward.loot.changed` to inv_mirror (E18). Without it, `OF_EQUIP_CHECK_REISSUE=missing` sees a stale bag, and the gap is shared with every reward item.

### 4.4 66110 counting (dependency, not re-specified)

- Seq1 is pattern S of work/e28/specs/qty0-multi-talk.md §3.3 (shared counter UI8AL, need 5).
- The equip check runs **before** Credit, so a non-wearing talk never counts.
- A re-click on a credited villager while wearing: `OF_QUEST_MULTI_TALK_REPEAT=scene` plays the head scene, then the wearing scene, with no op. Because the front knows the credited set (`talkDone`), the branch scene is chosen by equip_state while the op is suppressed.
- **Without qty0-multi-talk, 66110 stays closed** with reason `qty0-multi-talk` (Talk would advance after the first villager, ClientQuests.cs:545).

## 5. Switches and variants (one line each in Play-Trial.cmd; Play-Original.cmd unchanged)

| Switch | Values | Play-Trial default | Evidence / why |
|---|---|---|---|
| `OF_EQUIP_CHECK` (front + host) | `0` / `1` | `1` | Capability on/off. Off = the four quests stay `waiting-capability:equip-check` |
| V1 `OF_EQUIP_CHECK_SOURCE` (front + host) | `rules` / `client` | **`client` until the receipt defect E16/E17 is fixed and re-tested; then `rules`** | The rules container is authoritative by design. Live3 shows every equip op refused, so the rules view would read "not wearing" forever. `client` follows what the client's own Lua sees (E1). Implementer: if the receipt fix lands in the same round, set `rules` |
| V2 `OF_EQUIP_CHECK_CHAIN` | `intro` / `direct` | `intro` | `intro` = head scene 2, then the branch (E6, E9, E11). `direct` = skip the head scene and play 3 or 5 at once (the definitions-e25d order-dp reading) |
| V3 `OF_EQUIP_CHECK_INN` | `stay` / `arrive` | `stay` | Sapphire moves to the inn (179/177/178) after cutscene 4 (E6). The inns' bg codes f1ti/s1ti/w1ti are **not served** (served-index.json), so ArriveTravel would refuse. `stay` = EventFinish only (INFERRED, the client fades in as for the 33 precedents). `arrive` only once an inn is served |
| V4 `OF_EQUIP_CHECK_ARRIVE` | `poprange` / `reference` / `off` | `poprange` | 205 point: warps.json row 131121 + msq popRange 3877982 (42.652, 5.816, 39.552), yaw -2.3077 (MEASURED-static) vs Sapphire (31, 1.6, 25.5), yaw -2.68533 (REFERENCE). `off` = no move; the player uses room-warp entry rows (205/198 are `OPEN` in room-warps.json) |
| V5 door Yes value | `OF_EQUIP_CHECK_DOOR_YES` = `1` / `any` | `1` | Yes = params[0]==1 (INFERRED, Sapphire). `any` = any non-cancel return moves. 66081's Lua returns `result 6` and runs CancelEventScene on No, so an empty or cancelled return never moves |
| V6 `OF_EQUIP_CHECK_ACCEPT_GRANT` | `1` / `0` | `1` | 66110 grants on accept: REFERENCE only. `0` = the player gets the clothes from 伊桑巴德 scene 18 (re-issue) |
| V7 `OF_EQUIP_CHECK_REISSUE` | `missing` / `always` | `missing` | GetListenItems suggests the client gates the click itself (E4, E7) |

## 6. Offline tests to write

- Python: `work/original-client-run/test_equip_check.py`. .NET: a block in `tests/Reimagined.Quests.Checks/Program.cs`.
- Use only ephemeral loopback ports and temp save dirs. Never start the game. Never touch state/original-client or careers.json.

1. Off: with OF_EQUIP_CHECK unset, the capability set, scene maps, Talk answers and arr-quest status are byte-identical to today for all four quests.
2. Table check: every item, slot and name matches items.json; every NPC matches data/original-client/npcs/<territory>.json (e.g. 145: 1004330 instance 4102255 handler 66110); every scene exists in data/story/scenes/<id>.json; 66110 seq2 head = 19.
3. SceneRun 65985, wearing: 766 → 502(2) → return → 502(3) → 502(4) with flags 3074 (OF_QUEST_SCENE_FLAGS=1) → one `quest-op talk` with equipClaim → answer 718 seq 255 → 177 result 1. Compare against hex goldens.
4. SceneRun 65985, not wearing: 502(2) → 502(5) → 177 result 1, **no** rules op. Same for 66081/66088 with their items and slots.
5. Chain `direct`: the first EventPlay is scene 3 or 5.
6. Host Talk, `rules` source: an empty slot, the wrong item in the slot, the item in a bag and the item in the armoury are each refused `not-equipped`. HQ (`Hq=true`, same id) is accepted.
7. 66110 needs both pieces: body only and legs only are refused; both are accepted. With qty0-multi-talk on, 5 distinct villagers lead to seq 2 on the 5th, and a repeat villager gets `already-credited` with the counter unchanged. With qty0-multi-talk off, the quest is reported closed with reason `qty0-multi-talk`.
8. Host Talk, `client` source: no claim is refused; a claim is accepted and logged.
9. Re-issue: Count 0 → grant, answer loot changed, and the front emits 835 + 488 row 750 and updates inv_mirror. Item held (bag, armoury or equipped) → `already-held`, no change. `missing` mode with the item held → EventFinish without EventPlay. Wrong seq/npc → `not-a-reissue`.
10. Accept grant 66110: both items are granted once; replaying the operation id returns the stored outcome without a second grant; bag full gives `grant-bag-full` and the accept still succeeds.
11. Arrive: 65985 door Yes leads to a `quest-arrive` after 177 and ArriveTravel to 205 at the V4 point. No (141) sends nothing. A target of 179 (inn, `arrive` variant) is refused `not-served`, with no zone pending.
12. Front state source `client`: a refused rules inv-result still updates the shadow (models E16); `rules` does not.
13. Fast tier: `sh work/e14/run-suites.sh work/e28/w-equip-check fast` passes. Run `tools/job_audit/check_enemy_names.py` only if a spawn source changed (none is expected here).

## 7. Alternatives compared

- Codex `desert-contacts/Rule.cs.in:35-36` (67884, quest-specific `No()` when Body/Legs ≠ 2995/3306; STATUS.md:8 tested only with GrantItem). **Not adopted** as a mechanism: it is one hard-coded quest and has no front branch scene. Its slot numbers agree with E19/E20 and are reused as test data. There is no `work/codex/takeover2/equip-check` folder; takeover2/missing-34 only lists the four states.
- Front-only check (the host trusts the front). Kept as V1 `client` because of E16, not as the default design.

## 8. Quests unblocked and definition source

| Quest | Definition source lane | Still needed after equip-check |
|---|---|---|
| 65985 大御靈祭典 (Lv14, Gridania MSQ) | none registers it. This spec's table + definitions-e25d.json + msq-a analysis (STATUS.md:118-143) | upstream 65983 is not playable (eobj + quest battle). Use `questgrant 65984` until it is. 65984 gives 2651 |
| 66081 後桅塔晚餐會 (Lv14, Limsa MSQ) | same (msq-a) | upstream 66080 (quest-battle). `questgrant 66226` (gives 3760) |
| 66088 王宮的晚餐會 (Lv14, Ul'dah MSQ) | same (msq-a) | upstream 66087 (eobj + quest battle). `questgrant 66177` (gives 4196) |
| 66110 消失之人的下落 (Lv19, all cities) | same (msq-a; mentioned in gap-unlock-1, open-materia) | **qty0-multi-talk** (seq1); prerequisite 66158 waits on eobj-interact |

Downstream, which opens once the above are played (arr-quest-status-v2.json):
- 65808 and 66233 need 66110.
- 66043, 66064 and 66082 need 65985, 66088 and 66081 respectively, and also wait on eobj-interact.

## 9. Live checklist lines (the implementer appends these to work/e28/live-checklist.md)

- INFERRED equip-check 65985: talk to 艾斯塔娜 **without** the mask. Expect scene 2 then the "還沒有準備好" line and no progress. Then wear 默諾阿面具 and talk again: "已經戴上了嗎", then cutscenes 62/63/68, then the journal goes to 嘉恩・艾・神納. If the client never opens the talk while unmasked, note it (E14). Alternative: `OF_EQUIP_CHECK_CHAIN=direct`.
- INFERRED equip-check source: after equipping, check the front log for `INVENTORY … accepted`. If it says `refused: Stored operation receipt is invalid`, keep `OF_EQUIP_CHECK_SOURCE=client`. Alternative: `rules`.
- INFERRED equip-check after cutscene 4: the screen fades back in where you stood (no inn). Alternative `OF_EQUIP_CHECK_INN=arrive`, which works only for a served inn.
- INFERRED equip-check door 65985 寂靜的魔道士 / 66081 贊特海爾: Yes moves you into 芙蓉圓桌 / 提督室 facing the room. No keeps you in place. Alternatives: `OF_EQUIP_CHECK_ARRIVE=reference` or `off`, and `OF_EQUIP_CHECK_DOOR_YES=any`.
- INFERRED equip-check re-issue: drop or store the item, then talk to 貝亞坦 / 嘉・娜希姆 / 賽倫蒂碧提 / 伊桑巴德. You get exactly one copy with the 獲得 line. With the item held: no scene (or the scene and no item with `OF_EQUIP_CHECK_REISSUE=always`).
- INFERRED equip-check 66110: the clothes arrive on accept (`OF_EQUIP_CHECK_ACCEPT_GRANT=0` → get them from 伊桑巴德). The villager counter goes 1/5..5/5 only while both pieces are worn. The disguise check at 桑克瑞德 (seq 3) plays the long scene 21.

## 10. OPEN

- E14: whether an unqualified click sends 766.
- The E3 operand: `GetNumOfItems(…, false, true)` and what its last argument means.
- The per-villager BitFlag8 markers (qty0-multi-talk `OF_QUEST_MULTI_TALK_BITS`, and the quest-var-sync item of plan.md).
- The yaw for 198.
- Whether the quest-layer NPC 1004330 is visible at seq 3 without a layer packet.
- Whether the original sends an event notice after cutscene 4 (Sapphire `sendEventNotice`, E6). None is specified here.
- The receipt defect E16/E17 is live3 defect 11. It is a separate fix; this capability only chooses V1 accordingly.
