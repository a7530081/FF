# Spec: hand-over-multi (E28 capability order 22, v2 token, status partial)

Date 2026-12-13. Read-only spec writer. Nothing was built, run or played for this file. Code read at HEAD 740b4dbb plus the working tree.

**Labels**
- **MEASURED-live** (F-line): a client line in live3 session B, `work/original-client-run/logs/play-1797112684-front.log`, cited as `F<n>`. The quoted line text is in work/e28/live3.md.
- **MEASURED-static** (file:line): code or local data read now.
- **INFERRED**: best evidence, not measured in the client.
- **OPEN**: unknown.
- **REF**: the reference folder `D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10` (via work/codex/reference/index.md). It is clue only. Every id below was re-checked against local data.

**Sources used**
- `LUA-W025` = `D:/Download/nj4h96/scripts_readable/game_script/quest/006/subwil025_00671.txt` (66207).
- `LUA-W066` = `.../quest/003/subwil066_00320.txt` (65856).
- `LUA-G509` = `.../quest/007/gaiusa509_00761.txt` (66297).
- `SAP` = REF `modules/quest_dispatch/source/sapphire/src`.

Capability token: `hand-over-multi` (work/e28/capabilities.json:60; work/e28/plan.md:45). Siblings that touch the same code:
- `trade-single-retry` (work/e28/specs/trade-single-retry.md) owns the `mode: single` branch of `pre_route` and `HandOverMulti`. This spec changes only `per-npc` rows. Both switches are independent.
- `quest-var-sync` (no spec file yet) owns the generic marker and quest-variable transport for every multi-target step. This spec supplies the per-NPC flag data and the rules hook for trade steps. When quest-var-sync lands, it should read the same `flagVar` / `bitFlag8` field names (section 5).

---

## 0. Summary

The per-NPC trade machine works live on 66207: three guards, counts 1/2/3, seq 255 after the third, report and reward, no early completion, and no double credit (F37026-F50129). Four defects remain.

- **D1, markers stay.** The guards' quest markers stay after delivery (live3.md:68, :73).
  - Cause, MEASURED-static from the client Lua: `IsAnnounce` hides guard n's marker only when its own flag is set. That flag is a per-NPC nibble (UI8AL / UI8BH / UI8BL) **or** BitFlag8 bit n (LUA-W025:232-297).
  - The rules set only the shared counter UI8AH and the item nibble (QuestTradeMulti.cs:118-119).
- **D2, re-talk is silent.** `pre_route` finishes a credited guard's event with no scene (trade_multi.py:153-165; F38591, F38641, F38675).
  - The Lua has a dedicated "already delivered" line per guard: scenes 3/6/9 at seq 1 (LUA-W025:64-66, :90-92, :113-115).
  - It also has one at seq 255: scenes 11/12/13 (LUA-W025:132-142).
- **D3, 65856 is not finishable past seq 2.**
  - gap-data-5 FINAL (READY exists) supplies the seq-3 scene 16 and the corrected seq-4 mapping.
  - The quest also stays closed by `quest-battle` and `eobj-interact`. This keeps review S7 satisfied (work/e27/review-stuck-and-honesty.md:27).
- **D4, 66297 completes early.** 66297 外來者的奮鬥 is already in playable.json with `hand-over` and a three-NPC `deliver-item` step. Under the legacy `HandOver` it advances at the **first** NPC (ClientQuests.cs:561).
  - Today it is closed only because Play-Trial/Play-Original do not set `OF_QUEST_ALLOW_HANDOVER`.
  - Turning hand-over on in Play-Trial without a trade-multi row for 66297 would ship a quest that completes early. It must get a row in the same change, plus the derived front offer gate of section 5.1. That gate stops it from sticking when only `OF_QUEST_ALLOW_HANDOVER` is set.

**Correction to live3.** live3.md:66 says "the planned UI8CH 3 is not in the packet". The log cannot show that.
- zone_c.py:206 logs only `b[:0x28 + 0x30]`, the first 88 bundle bytes. That is 40 bundle + 16 segment + 16 IPC header + **16 payload bytes**.
- So only UpdateQuest payload +0 .. +0xf is visible: slot u32 + entry +0 .. +0xb. Entry var bytes 2-5 (+0xc .. +0xf, nibbles C/D/E/F and the presumed BitFlag8 byte) are **never** in the front log.
- The client did offer 黃昏捲餅 2000463 in the trade window (confirm params `[1, 2000463, 1]`, F38344). At seq 1 its only event-item source is `GetEventItems` -> `GetQuestUI8CH` (LUA-W025:150-153).
- The owner also reported 「黃昏捲餅 x3」 as normal right after the accept (live3.md:66).
- So UI8CH > 0 (3 at accept) reached the client. INFERRED, strongly. The seed is not a defect.
- **The implementer must add a full-entry log line** (section 3.4). Otherwise no var fix can be verified live.

---

## 1. Evidence

### 1.1 Live (session B; MEASURED-live)

| Fact | Lines |
| --- | --- |
| Accept 66207 at 帕帕夏恩: Talk 766 handler 0x1029f, return op 486 `[1,0,0]` (+2-dword tail), UpdateQuest seq 1 | F37026, F37190, F37193 |
| Cancel at a guard: op 710 16 B `9f020100 0400 00 02 00000000 00000000`, i.e. handler, scene 4, status 0, count 2, `[0,0]`. Then EventFinish, no credit | F38159-F38160 |
| Confirm at guard 1004600: op 702 40 B `9f020100 0400 00 06 01000000 4f861e00 01000000 ...`, i.e. scene 4, count 6, `[1, 2000463, 1, 0, (tail 2)]` | F38343-F38344 |
| UpdateQuest after the confirm: entry +0xa = 0x10 (UI8AH = 1). Then EventPlay scene 5 (thanks) | F38347 |
| Esc on the thanks scene: op 710 status 0, scene 5 -> EventFinish, credit kept, no hang | F38421-F38422 |
| Re-talk at a credited guard: the client sends Talk 766 every time. Front: `already delivered ... finished without a scene` | F38591, F38641, F38675, F40659, F42890, F42930 |
| Guard 1004599: confirm scene 1, count 2 (+0xa = 0x20). Guard 1004601: confirm scene 7, UpdateQuest seq 255 | F40462-F40466, F46446-F46450 |
| Report: Talk at 帕帕夏恩, reward return op 486 `[1, 1681]`, QuestCompleteFlag, level-up set | F49678, F50113, F50116, F50129 |
| Owner photo: the in-progress marker stays over each guard after delivery | live3.md:68, :73 |
| Return layout: +0 handler u32, +4 scene u16, +6 status u8 (non-zero = client abort: 0x32 cancel, 0x38 interrupted, 0x39 refused), +7 count u8, +8 u32 params. The quest handler appends 2 tail dwords | event_packets.py:139, :195-201; event_flow.py:851-862; F55756, F59750 |

### 1.2 Client Lua (MEASURED-static, the local decode of the installed TC scripts)

66207 (LUA-W025). Actors from data/story/scenes/66207.json `defines`:
- ACTOR0 1003995 帕帕夏恩
- ACTOR1 1004599 嚴肅的銀胄團衛兵
- ACTOR2 1004600 認真的銀胄團衛兵
- ACTOR3 1004601 忠實的銀胄團衛兵
- ITEM0 2000463

| Hook | Content | Lines |
| --- | --- | --- |
| GetEventItems | seq 0 -> UI8BH, seq 1 -> **UI8CH**, seq 255 -> UI8CL | 143-160 |
| IsTodoChecked / GetTodoArgs | ToDo 0 = UI8AH, max 3; ToDo 1 = UI8AL, max 0 | 162-182, 300-314 |
| IsAcceptEvent | seq 1: ACTOR1/2/3 -> true, with **no flag check** (so a re-talk sends Talk, which matches F38591). Seq 255: ACTOR0-3 -> true | 197-230 |
| IsAnnounce (marker) | seq 1, ACTOR1: false if `UI8AL >= 1`, else `not BitFlag8(1)`. ACTOR2: `UI8BH >= 1` or `BitFlag8(2)`. ACTOR3: `UI8BL >= 1` or `BitFlag8(3)`. Seq 255: only ACTOR0 true | 232-297 |
| Scenes | 1/4/7 = NpcTrade(EVENT, ITEM0, 1). 2/5/8 = thanks. 3/6/9 = repeat line of GINCHUA/B/C (text keys `_000_13`, `_000_25`, `_000_33`). 10 = reward. 11/12/13 = the same three repeat lines (same text keys) | 46-142 |

Note: data/story/scenes/66207.json `hooks.IsAnnounce` lost the BitFlag8 branch in the static decode: it shows `return [true]`. Use the readable Lua, not that JSON, for flags.

65856 (LUA-W066). Actors:
- ACTOR1 1002947 維斯坦
- ACTOR2-5 1002948 / 1002949 / 1002950 / 1002951 貧窮的小孩
- ACTOR6 1002955 維斯坦
- ITEM0 2000239 可愛的生薑餅乾
- QUESTBATTLE0 18
- EOBJECT0 2001851
- CUT_SCENE_02-04 190/191/192

| Hook | Content | Lines |
| --- | --- | --- |
| GetEventItems | seq 1 -> **UI8BH**, seq 2 -> **UI8CL** | 499-537 |
| GetTodoArgs | ToDo 1 (seq 2) = UI8AH, max 4. The other ToDos are UI8AL/AH with max 0 | 857-897 |
| IsAcceptEvent | seq 2: child ACTOR2 false if `UI8AL >= 1` or BitFlag8(1); ACTOR3 `UI8BH` / BF8(2); ACTOR4 `UI8BL` / BF8(3); ACTOR5 `UI8CH` / BF8(4); ACTOR1 (維斯坦) true. **No SEQ_3 branch.** Seq 4: ACTOR6 `UI8AL` / BF8(1); ACTOR7-12 and EOBJECT0 true | 631-742 |
| IsAnnounce | the same flags as IsAcceptEvent for seq 2 and ACTOR6 at seq 4; ACTOR1 false at seq 2 | 744-855 |
| Scenes | 3/6/9/12 = NpcTrade item-loop form (`GetNpcTradeItemInfo`, ITEM0 x 1). 4/7/10/13 = thanks, then `walk_out` and fade-out (child runs home). 5/8/11/14 = empty. 15 = 維斯坦 reminder. 16 = 維斯坦 + 銅刃團衛兵 staging ("孩子們已經回家去了", ends "就來希拉狄哈遺跡吧"). 17 = `YesNoQuestBattle(QUESTBATTLE0)`. 26 = cutscenes 190-192. 27 = 維斯坦 farewell. 28 = 莫莫蒂 reward + inn/leve unlock images + LogMessage 3701 | 89-497 |

66297 (LUA-G509):
- IsAcceptEvent / IsAnnounce seq 1: ACTOR1 1006702 `UI8AL` / BF8(1), ACTOR2 1006703 `UI8BH` / BF8(2), ACTOR3 1006704 `UI8BL` / BF8(3) (lines 197-298).
- ToDo 0 = UI8AH, max 3 (299-314).
- Items: seq 1 UI8CH, seq 255 UI8BH (142-160).
- Trades: scenes 2/4/6, item-loop form (46-120). Thanks: 3/5/7. Reward: 8.

### 1.3 Reference (REF, clue only)

- SAP `common/Common.h:716-790`: QuestData union. The six var bytes are named `UI8A..UI8F`, nibbles `UI8xL` (low) and `UI8xH` (high), and **`BitFlag8` is the 6th var byte (= UI8F)**, BitFlag16 the 5th, ... BitFlag48 the 1st.
- SAP `world/Quest/Quest.cpp:20-24, 312-319`: `BitFlag8(index)` = bit `1 << (8 - index)`. So index 1 = 0x80, index 4 = 0x10, index 5 = 0x08, index 8 = 0x01.
  - Our entry puts the six var bytes at +0xa .. +0xf (event_packets.py:247-256), so BitFlag8 = +0xf. INFERRED: Sapphire's struct is an older 11-byte layout. Only the var order is borrowed.
  - In our nibble names this is: index 1-4 = UI8FH values 8/4/2/1; index 5-8 = UI8FL values 8/4/2/1.
- SAP `scripts/quest/subquest/thanalan_central/SubWil025.cpp` (66207):
  - accept sets seq 1 and `UI8CH = 3` (145-151);
  - each thanks-scene return sets the guard's nibble **and** its BitFlag8: 1004599 `UI8AL=1, BF8(1)` (176-180); 1004600 `UI8BH=1, BF8(2)` (216-220); 1004601 `UI8BL=1, BF8(3)` (256-260);
  - then `UI8AH += 1`, `UI8CH -= 1`, and seq 255 when all three are set, plus `sendEventNotice(quest, 0, 2, UI8AH, 3)` (117-134);
  - onTalk plays 1/4/7 if the flag is 0, else 3/6/9; at seq 255 it plays 11/12 (55-112; Sapphire omits 13 for ACTOR3 at seq 255, while the TC Lua accepts it).
- No Sapphire script exists for 65856 or 66297 in REF.

### 1.4 Local data and lanes (MEASURED-static)

- data/original-client/quests/trade-multi.json: rows 66207 (seq 1, counter UI8AH, need 3, itemVar UI8CH, scenes 1/2, 4/5, 7/8, seeds seq 1 UI8CH=3 and seq 255 UI8CL=0) and 65856 (seq 2, counter UI8AH, need 4, itemVar UI8CL, scenes 3/4, 6/7, 9/10, 12/13, seeds **seq 1 UI8BH=4** and seq 2 UI8CL=4). There are no flag fields.
- definitions-e25d.json 65856 seq 3: talk 1002947, no interaction. Seq 4 maps 1002955 to [15] and 1002952 to [16, 17] (QB 18). This is wrong per the Lua text.
- gap-data-5 FINAL corrects it (work/e27/lanes/gap-data-5/STATUS.md:35; FINAL/READY.md:46): seq 3 維斯坦 1002947 -> 16; seq 4 維斯坦 1002955 -> 17 (QB 18); seq 2 repeat -> 15; 1002952 -> 18. It also adds `eobj-interact` (REVIEW.md:66-73). There is no Codex version (READY.md:5).
- The patch adds `data/original-client/quests/e27-gap-data-5/65856.json` and `scenes/65856.json`.
- `ClientQuests.cs:483-488` `InitCounters` clears **all** counters on every Accept/Advance; `TradeMulti.Seed` runs after it (:428, :478).
- v2 status (work/e27/lanes/arr-quest-status-v2.json):
  - 66207 `waiting-capability:hand-over-multi`. Upstream 66131 is playable and reachable.
  - 65856 `waiting-capability:hand-over-multi,quest-battle`, definitionLane gap-data-5. Upstream 65843 is `waiting-capability:event-enemies`. Downstream 66159 and 65864 are in playable.json but unreachable because of 65856.
  - 66297 `playable-untested`, with `hand-over` in playable.json.

---

## 2. Packets (payload after the 0x10 IPC header)

There is no new opcode. All of these exist and are MEASURED. The changes are in the **contents** of UpdateQuest and in **which scene** is played.

| Dir | Op | Size | Layout | Use here |
| --- | --- | --- | --- | --- |
| C->S | 766 Talk | 16 | +0 u32 target instance (low dword of 0x1xxxxxxxx), +4 u32 type 1, +8 u32 handler (0x10000 + quest row), +0xc u32 0 | start at an NPC (F38201) |
| S->C | 721 EventStart | 24 | +0 u64 target, +8 handler, +0xc u8 type 1, +0xd flags, +0x10 arg (event_packets.py:75-79) | as today |
| S->C | EventPlay 502 | 40 | +0 u64 target, +8 handler, +0xc u16 scene, +0x10 u64 flags, +0x18 u8 count, +0x1c params (event_packets.py:82-93) | trade / thanks / **repeat** scene |
| C->S | 710 / 486 / 702 return | 16 / 24 / 40 | +0 handler, +4 u16 scene, +6 u8 status, +7 u8 count, +8 u32 x count (event_packets.py:139, :195-201). Quest handlers add 2 tail dwords (event_flow.py:858-862) | cancel = 710 `[0,0]`-tail, status 0. Confirm = **702** `[1, itemId, qty, 0]` + tail. A repeat scene returns 710 (INFERRED: plain talk, as scene 3 of 66003 F23634 did) |
| S->C | 718 UpdateQuest | 24 | +0 u8 slot, +4 16-byte entry: +0 u16 quest-0x10000, +2 seq, +3 flags, +4 accept classjob, +6/+8 marker ids, **+0xa..+0xf var bytes A..F**, low nibble = `UI8xL`, high nibble = `UI8xH` (event_packets.py:247-274; ClientQuests.cs:291-301) | carries counter, item and **new per-NPC flags** |
| S->C | 177 EventFinish | 16 | +0 handler, +4 type, +5 result, +8 arg (event_packets.py:95-99) | as today |

**Var byte map after each 66207 delivery, variant `both`.** Byte A..F = entry +0xa..+0xf. The order of guards is free; shown here as 1004600, 1004599, 1004601.

| After | A (+0xa) AL/AH | B (+0xb) BL/BH | C (+0xc) CL/CH | F (+0xf) BitFlag8 | Note |
| --- | --- | --- | --- | --- | --- |
| accept (seq 1) | 0x00 | 0x00 | 0x30 (CH 3) | 0x00 | seed, INFERRED (SAP 150) |
| 1004600 | 0x10 (AH 1) | 0x10 (BH 1) | 0x20 | 0x40 (#2) | +0xa 0x10 MEASURED-live F38347; the rest INFERRED |
| 1004599 | 0x21 (AH 2, AL 1) | 0x10 | 0x10 | 0xc0 | |
| 1004601 -> seq 255 | 0x00 | 0x00 | 0x00 | 0x00 | Advance clears all counters (ClientQuests.cs:426-428). Seq 255 IsAnnounce ignores the guard flags (LUA-W025:283-297), so the clear is harmless |

Today's +0xa values (0x10, then 0x20) do not include AL. Variant `nibble` / `both` changes the second delivery's +0xa from 0x20 to 0x21, which the client reads as AL = 1 for guard 1004599. ToDo 0 stays UI8AH = 2 (high nibble), so the journal count is unchanged.

65856 seq 2 (variant `both`):
- per child, the flag nibble 1002948 AL, 1002949 BH, 1002950 BL, 1002951 CH, plus F bits #1-#4 (0x80, 0x40, 0x20, 0x10);
- counter AH 1..4;
- items CL 4 -> 0.

None of these share a nibble. The generator must assert that (section 5.2).

**EventNotice.** Sapphire sends a quest progress notice (`EventNotice2`, args `[UI8AH, 3]`, SAP SubWil025.cpp:133). No TC 7.3 opcode for it is known locally: none in docs/original-client-*-packets.md, event_packets.py or the logs. **OPEN. Specify no packet.** The journal count already updates from UpdateQuest (F38347, owner saw counts). Record the gap in the live checklist: does the original show a "1/3" toast?

---

## 3. Front design (work/original-client-run)

### 3.1 Switches

All are read from the environment on every call, never cached. Every new one is a no-op unless `trade_multi.ready()` is true (`OF_QUEST_TRADE_MULTI=1` + `OF_QUEST_ALLOW_HANDOVER=1` + `OF_SCENES_NEW=1`, trade_multi.py:38-46). Unset means today's behaviour, byte for byte.

| Switch | Values (exact, lowercase) | Effect | Where |
| --- | --- | --- | --- |
| `OF_QUEST_TRADE_FLAGS` | unset / any other value = off (today); `both`; `nibble`; `bitflag` | rules: which per-NPC flags are written at a credit (section 4). Front: which flags count as "delivered" when it reads the mirror entry | both ends; one parse rule |
| `OF_QUEST_TRADE_RETALK` | unset / other = off (today: silent finish, trade_multi.py:161-165); `scene` | the front plays the row's `doneScene` (step active) or `laterScenes[seq]` (after the step) for a credited NPC | front only |

Parse rule, identical on both ends; add a unit test on each side:
- Python: `v = os.environ.get(name, ''); return v if v in VALUES else None`.
- C#: `Environment.GetEnvironmentVariable(name) is "both" or "nibble" or "bitflag" and var v ? v : null`.
- A third switch, `OF_QUEST_TRADE_SEED` (value `early` or off), is rules only and selects the 65856 seed variant of section 5.1. It uses the same parse rule.
- Add all three names to the unset lists in `work/e14/run-suites.sh` (next to line 20) and `tools/suite/run.py`.

There is no switch for credit timing or the seq-3 scene. Reasons:
- Credit at confirm (op 702) is MEASURED-live working (F38343-F38422, Esc on thanks safe). Sapphire's credit at the thanks return would lose the credit on Esc. Keep ours.
- 65856 seq 3 has one candidate only (scene 16 on 1002947, gap-data-5). A "chain" alternative would make the child speak 維斯坦's lines (scene 16 uses the event target as speaker), so it is not offered.
- If live shows no Talk at 1002947 in seq 3, that is a checklist finding (section 7).

### 3.2 trade_multi.py changes

1. **`delivered(row_trade, npc, entry_vars, done_set)`** (new). True if `npc in done_set`, which is the `tradeDone` path today. Also true when `OF_QUEST_TRADE_FLAGS` is on and the mirror entry's var bytes show the NPC's flag:
   - `flagVar` nibble >= 1 (when the mode is `both` or `nibble`), or
   - its `bitFlag8` bit (when the mode is `both` or `bitflag`).
   - Bit math: byte F = `vars[5]`, bit = `0x80 >> (k - 1)`, the MSB-first order of SAP Quest.cpp:22.
   - This also fixes the loss of `trade_done` across zones: `install()` resets it at trade_multi.py:129, and `apply_sync` never refills it (trade-single-retry.md:19-20). The vars come back in every QuestActiveList / UpdateQuest.
2. **`pre_route`** (trade_multi.py:153-165). For a `per-npc` trade at the current seq, when `delivered(...)`:
   - `OF_QUEST_TRADE_RETALK=scene` and `npc.doneScene` is not None: start a one-scene SceneRun. Interaction = `{sequence: seq, actor: {id: npc}, scenes: [record], playPlan: [{scene: doneScene, playAfter: None, when: None}], completesStep: False, handsOverItems: False, tradeItems: []}`.
     - Where the record comes from (MEASURED-static data/original-client/quests/scenes/66207.json): scenes 3/6/9 are in `unusedScenes` only, as `{"scene": 3, "role": "talk"}`, without the other keys.
     - So build the full record: `{scene, role: 'talk', isCutscene: False, cutscenes: [], handsOverItems: False, reward: False, offer: False, accepted: False, completed: False, startsQuestBattle: None, fadeOutWithoutFadeIn: False}`. `SceneRun._play` / `on_return` index `isCutscene`, `handsOverItems` and `reward` directly (scene_flow.py:160-166, :230), so a short record would raise KeyError.
     - No rules op. EventFinish on the return. Note `trade-multi: NPC %d already delivered: repeat scene %d`.
   - Otherwise: today's silent finish. That is also the case for a `mode: single` row, which trade-single-retry owns.
3. **`post_route`** (new; call it from event_flow.py before the `nothing to do with NPC` finish at :1040-1043, and only when `act` is not None). It needs no new data for 66207.
   - The scene map already holds seq-255 interactions for the three guards: 1004599 [11], 1004600 [12], 1004601 [13] (MEASURED-static scenes/66207.json `interactions`). event_flow.py:1035 does not reach them because `who` = definitions `targetEnpc` of seq 255 = 帕帕夏恩 only.
   - The rule applies when RETALK is `scene`, the quest has a trade-multi row, the NPC was a `per-npc` NPC of an earlier trade seq, and the scene map has an interaction `(sequence == act['seq'], actor == base)`. Then play it through `_scene_begin` with a copy whose `completesStep` is forced False. That way no `talk` op can advance the quest.
   - Otherwise return False (today).
   - `laterScenes` in the table (section 5.1) is only an override for a quest whose scene map lacks such interactions. 66207 does not need it.
4. **`install()`** (:125-150): log one line with the two new switch values.
5. **`apply()`** (:79-102): unchanged. The token is removed in memory only when `ready()`. Served-list changes are in section 6.

### 3.3 State machine (one per-npc trade NPC, quest at the trade seq; switches on)

```
IDLE --Talk 766 (npc in trade.npcs)--> delivered?
  no : EventStart + EventPlay tradeScene --> WINDOW
  yes: RETALK=scene & doneScene -> EventStart + EventPlay doneScene --> REPEAT ; else EventStart+EventFinish (today) --> IDLE
WINDOW --710 status 0, params [0,0]--> EventFinish(1), no rules op --> IDLE                              (MEASURED F38159)
WINDOW --702 [1,item,qty]--> rules {quest-op hand-over npc seq raw} (wait 'rules')                       (MEASURED F38343)
   rules accepted -> UpdateQuest(entry) [+QuestTracker] ; EventPlay afterScene --> THANKS               (MEASURED F38347)
   rules refused  -> EventFinish(0) --> IDLE   (event_flow.py:737-744 `_scene_rules_answer`, today)
WINDOW --return status != 0--> EventFinish(0) --> IDLE (event_flow.py:851-855)
THANKS --any return (710 [0,0] or Esc)--> EventFinish(1) --> IDLE ; if entry.seq advanced the next step is live (MEASURED F38421)
REPEAT --any return--> EventFinish(1) --> IDLE (no rules op)
seq > trade seq, Talk at a former trade NPC: RETALK=scene & scene-map interaction (seq, npc) [or laterScenes override] -> one scene, completesStep False; else today's 'nothing to do' finish
```

### 3.4 Logging (required for live verification)

In `event_flow._apply_quest_msg` (:948-951), after `entry_from_msg`, log the following. This is not gated by any switch, because it is a log line only:

```
QUESTVARS quest <id> seq <s> vars <12 hex chars of entry[0xa:0x10]> flags <mode or off>
```

zone_c.py:206 truncates the bundle dump at 88 bytes, so this is the only way to see bytes C..F.

---

## 4. Rules-host design (src/Reimagined.Runs, src/Reimagined.OriginalFront)

### 4.1 QuestTradeMulti.cs

- `TradeNpc` gains `string? FlagVar`, `int? BitFlag8`, `int? DoneScene`, `IReadOnlyDictionary<int,int>? LaterScenes`. Only the rules use `FlagVar` / `BitFlag8`. They are parsed so the loader can validate the whole row.
- `TradeTable.Load` (:61-88) validation; any failure gives `InvalidDataException` and the table issue (:84-87):
  - `FlagVar` must be in `QuestCatalog.CounterNames` (ClientQuests.cs:93).
  - `BitFlag8` must be 1..8.
  - Within one trade step, the flag nibbles and the BitFlag8 numbers must be distinct per NPC.
  - No `FlagVar` may equal the step's `Counter`, `ItemVar`, or a seed var of the same seq.
  - The BitFlag8 nibble (UI8FH for 1-4, UI8FL for 5-8) may not equal `Counter`, `ItemVar`, or any `FlagVar` of the step.
- `public const string FlagsSwitch = "OF_QUEST_TRADE_FLAGS"; public static string? Flags => …` (parse rule in section 3.1; read per call).
- `HandOverMulti` (:108-122): after `p.Credited.Add(npc)` and before the counter lines, add:

```csharp
if (Flags is { } f)
{
    if (f is "both" or "nibble" && n.FlagVar is { } fv) p.Counters[fv] = 1;
    if (f is "both" or "bitflag" && n.BitFlag8 is int k and >= 1 and <= 8)
    {
        var nib = k <= 4 ? "UI8FH" : "UI8FL";
        p.Counters[nib] = p.Counters.GetValueOrDefault(nib) | (8 >> ((k - 1) % 4));
    }
}
```

  The advance at the last NPC (:120) then clears everything through `Advance -> InitCounters` (ClientQuests.cs:423-428). That is correct for 66207, 65856 and 66297: no later seq reads those flags (section 1.2).
- `Seed` (:125-130): unchanged.

### 4.2 Protocol (QuestHost.cs)

- The `hand-over` op is unchanged (QuestHost.cs:116-118). The answer keeps `tradeDone` (:183-189). The entry `vars` / `counters` already carry the flags (`QuestEntry`, ClientQuests.cs:322, :341).
- There is no new op. The repeat scenes are front-only and send nothing to the rules.
- One startup line next to the existing TRADE-MULTI line: `TRADE-MULTI flags <mode|off>`.

### 4.3 Persistence

`QuestProgress.Counters` is already persisted (careers clientQuests). The flags survive a relog and reproduce through `VarBytes`. A save made before this change has no flags. After reload the front's `delivered()` still works from `Credited` / `tradeDone` for that session. The marker comes back only after the next delivery. Accepted: trial data only.

---

## 5. Quest-definition fields and data

### 5.1 trade-multi.json (generator work/e26/tools/build_trade_multi.py)

New per-NPC fields:
- `flagVar` (string or null);
- `bitFlag8` (int or null);
- `doneScene` (int or null);
- `laterScenes` (object `{"<seq>": scene}` or absent);
- `flagEvidence` (the Lua file:lines).

The generator must take them from the readable Lua `IsAnnounce` / `IsAcceptEvent` pattern `a3 == a0.ACTORn` -> `GetQuestUI8xx` / `GetQuestBitFlag8(r, k)`. The JSON scene decode drops the BitFlag8 branch (section 1.2 note). A scratch extractor that does this was used for this spec. Re-implement it in the generator, reading `D:/Download/nj4h96/scripts_readable/...`, read-only.

| Quest | Seq | NPC | flagVar | bitFlag8 | trade/after | doneScene | laterScenes | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 66207 | 1 | 1004599 嚴肅的銀胄團衛兵 | UI8AL | 1 | 1/2 | 3 | (scene map seq 255: 11) | LUA-W025:232-297, :64, :132; SAP 72-79 |
| 66207 | 1 | 1004600 認真的銀胄團衛兵 | UI8BH | 2 | 4/5 | 6 | (scene map seq 255: 12) | LUA-W025, :90, :136; SAP 88-95 |
| 66207 | 1 | 1004601 忠實的銀胄團衛兵 | UI8BL | 3 | 7/8 | 9 | (scene map seq 255: 13) | LUA-W025, :113, :140 (SAP lacks 13 at 255; the TC Lua accepts ACTOR3 at seq 255, LUA-W025:226-227) |
| 65856 | 2 | 1002948 貧窮的小孩 | UI8AL | 1 | 3/4 | null | - | LUA-W066:631-742 |
| 65856 | 2 | 1002949 貧窮的小孩 | UI8BH | 2 | 6/7 | null | - | same |
| 65856 | 2 | 1002950 貧窮的小孩 | UI8BL | 3 | 9/10 | null | - | same |
| 65856 | 2 | 1002951 貧窮的小孩 | UI8CH | 4 | 12/13 | null | - | same |
| 66297 (new row) | 1 | 1006702 奧斯里克 | UI8AL | 1 | 2/3 | null | - | LUA-G509:197-298 |
| 66297 | 1 | 1006703 雅雅茲凱 | UI8BH | 2 | 4/5 | null | - | same |
| 66297 | 1 | 1006704 安古里・里瓦 | UI8BL | 3 | 6/7 | null | - | same |

- 65856 `doneScene` is null on purpose. IsAcceptEvent returns false for a delivered child (LUA-W066:636-695), so a re-talk is not expected. INFERRED that the client then sends no Talk. If it does, the front falls back to the silent finish. Scenes 5/8/11/14 are empty and could serve, but that is not adopted without evidence.
- 66297 is likewise null.

New 66297 row:
- `mode: per-npc`, `counter: UI8AH`, `need: 3`, `itemVar: UI8CH`, `perTrade: 1`. The item id comes from the 66297 scene map's `tradeItems` (the generator resolves ITEM0 from data/story/scenes/66297.json `defines`; do not hand-type it).
- Seeds: seq 1 UI8CH=3, INFERRED by analogy with SAP SubWil025.cpp:150. Seq 255: no seed; GetEventItems reads UI8BH there, 0 after Advance.
- `trial: false`, because the quest is already in playable.json.
- `confidence` per NPC: from definitions-e25d (`structure`).
- `perTrade: 1`: MEASURED-static, `GetNpcTradeItemInfo` seq 1 ACTOR1 -> `{ITEM0, 1, false, ...}` (LUA-G509:329-340).

**Off-state rule for 66297 (required).** Do **not** add the token to 66297 in playable.json. That would change `Reachable(66297)` and the interim skill lock under Play-Original (ClientQuests.cs:116; RunService.cs:927-934; eobj-interact.md §0 item 4).
- The problem: once the row exists, QuestCatalog attaches it, and QuestHost.cs:116 refuses every hand-over with `trade-multi-off` while `OF_QUEST_TRADE_MULTI` is unset. With `OF_QUEST_ALLOW_HANDOVER=1` alone, which is what Play-Trial has when its TRADE_MULTI line is removed, the front would still offer 66297 and the quest would stick at seq 1.
- The fix is a **derived offer gate on the front**. In `event_flow._available` (:398-402, next to the hand-over gate), a quest with a `per-npc` row in trade-multi.json is unavailable unless `trade_multi.ready()`. It gets the note `quest %d needs OF_QUEST_TRADE_MULTI=1 (per-npc trade)`.
- Result by state:
  - Play-Original (neither switch set): unchanged. Hand-over quests are not offered there today (event_flow.py:400), and Play-Original.cmd sets neither variable (MEASURED-static, no `HANDOVER` / `TRADE` line in it).
  - ALLOW_HANDOVER only: 66297 is not offered, instead of sticking.
  - Both switches: served.
- Rules side: `Reachable` stays static, as today. Update the check at tests/Reimagined.TradeMulti.Checks/Program.cs:92 from "no playable.json quest has a trade row" to "only 66297 (and 66207 once appended) of playable.json has a row". Keep :101-104, the reachable snapshot and interim lock list identical off vs merged, as the off-state proof.

65856 seed change: remove `{seq 1, UI8BH, 4}`, or set its count to 0. Keep `{seq 2, UI8CL, 4}`. INFERRED.
- SubWil025 seeds only the trade seq's item var at the moment the items are handed out (SAP :150).
- 65856's cookies are handed over by 維斯坦 in scene 2, the end of seq 1 (LUA-W066:76-88, text "請你把這個「可愛的生薑餅乾」分給他們").
- UI8BH at seq 1 would show the cookies before he gives them.
- The cleared UI8BH matters: UI8BH is child 1002949's seq-2 flag. InitCounters clears it on the advance either way (ClientQuests.cs:485). The test of section 6 pins this.
- Alternative (old value 4): keep the seed in the row as `{"seq": 1, "var": "UI8BH", "count": 4, "variant": "early"}`. `TradeMulti.Seed` applies a seed with `variant` only when `OF_QUEST_TRADE_SEED` equals that value (same parse rule, values `early`; unset = the default without it). Use it if live shows no cookies after 維斯坦's scene 2, or if the client expects them at accept.

### 5.2 65856 beyond seq 2 (definition source lane gap-data-5, FINAL with READY)

| Seq | Step | Scene(s) | Capability | State |
| --- | --- | --- | --- | --- |
| 0 | accept 茲茲梅達 1001578 (141) | 0, 1 | - | data ok. Scene 0 shows the 「需要先放棄進行中的主線任務」 SystemTalk when 65863 is accepted (LUA-W066:41-50). Front: OPEN whether our offer path handles a scene 0 that returns cancel |
| 1 | talk 維斯坦 1002947 | 2 | - | data ok |
| 2 | 4 children per-npc | 3/4, 6/7, 9/10, 12/13; 維斯坦 repeat 15 | **hand-over-multi** (this spec) | |
| 3 | talk 維斯坦 1002947 | **16** (gap-data-5) | - | INFERRED mapping (text match). Fixes S7's "stops at seq 3" |
| 4 | 維斯坦 1002955 -> YesNoQuestBattle QB 18 | 17 | quest-battle (qb-entry-ct9003) | closed |
| 4/5 | EObj 2001851 cutscenes 190-192 | 26 | eobj-interact | closed |
| 5 | quest-battle step | - | quest-battle | closed |
| 6 | talk 維斯坦 1002947 | 27 | - | |
| 255 | 莫莫蒂 1001353 (130) | 28 (reward, inn/leve unlock images, LogMessage 3701) | - | the unlock side effects are owned by login-unlock-state / other specs |

Rule: removing `hand-over-multi` from 65856's closed list is correct only together with the gap-data-5 scene map. `quest-battle` and `eobj-interact` keep it unoffered until those land (the S7 guard). The checker of section 6 asserts that 65856 is not offered with only the trade switches on.

---

## 6. Serving the capability, and Play-Trial

1. **Served sets.** Add `hand-over-multi` to the effective served set when `TradeMulti.On`, on both ends, using the same effective-set mechanism as work/e28/specs/eobj-interact.md §4.1. Do not edit the static literal: per eobj-interact.md §0 item 4 that literal also feeds `Reachable`, the interim lock, the generator and `EventEnemiesEnabled`, so editing it would change Play-Original. `Reachable` / `QuestPlayable` must consult the effective set only while the switch is on.
   - Python: event_flow.py:376 `SUPPORTED_CAPABILITIES` becomes a function or a computed set that adds the token when `trade_multi.ready()`.
   - C#: ClientQuests.cs:105 `FrontServedCapabilities` plus an `EffectiveServed()` that adds it when `TradeMulti.On`. Keep the static four for the existing check at tests/Reimagined.TradeMulti.Checks/Program.cs:93.
   - Update tools/claude/check_capabilities.py so that both lists agree under each switch state.
2. **playable.json.** Append 66207 (from data/original-client/quests/trial/66207.json, keeping capabilities `["hand-over", "hand-over-multi"]`), after 66131. With the switch off it is never offered (token closed) and never reachable (ClientQuests.cs:116), so Play-Original is unchanged.
   - Do not append 65856 until quest-battle and eobj-interact are served. Install its gap-data-5 definition and scene map now as data (READY.md "Hooks" 1-3), with the closed tokens.
3. **Play-Trial.cmd.** Add after line 8:
   ```
   rem E28 hand-over-multi (MEASURED-live 66207 live3 F37026-F50129); per-NPC flags + repeat scenes INFERRED, see work/e28/live-checklist.md
   set OF_QUEST_ALLOW_HANDOVER=1
   set OF_QUEST_TRADE_MULTI=1
   set OF_QUEST_TRADE_FLAGS=both
   set OF_QUEST_TRADE_RETALK=scene
   ```
   - The base per-npc flow is MEASURED-live, so the first two lines need no INFERRED label. The flags and the repeat scenes are INFERRED and get checklist lines.
   - **`OF_QUEST_ALLOW_HANDOVER=1` opens every `hand-over` quest of playable.json** (15 today). It also opens the single-trade quests that trade-single-retry covers. Land this together with that spec's default, or accept its documented M1 risk.
   - The 66297 row of section 5.1 must be in trade-multi.json in the same change. Otherwise 66297 completes at the first NPC (ClientQuests.cs:561).
   - Play-Original.cmd: no change.

---

## 7. Live-checklist lines (for work/e28/live-checklist.md, one per INFERRED piece)

- `hand-over-multi flags` (66207, Play-Trial): after delivering to one guard, its quest marker disappears while the other two keep theirs. Front log `QUESTVARS ... vars` shows that guard's nibble and the F bit. If the marker stays, try `OF_QUEST_TRADE_FLAGS=nibble`, then `bitflag`, one session each. If neither clears it, BitFlag8 is not at +0xf (OPEN) and the result belongs to quest-var-sync.
- `hand-over-multi retalk` (66207): talking again to a guard who has his 黃昏捲餅 plays one short line (1004599 「帕帕夏恩閣下，請看！…」, 1004600 「中薩納蘭，沒有異常！」, 1004601 「唔，話雖如此……天氣還是好熱！」) and ends normally. At seq 255 the same lines play. `OF_QUEST_TRADE_RETALK` unset restores the silent finish.
- `hand-over-multi items` (66207): the key-item count of 黃昏捲餅 goes 3 -> 2 -> 1 -> 0 (UI8CH; INFERRED it is shown from the vars). No switch; report a mismatch.
- `hand-over-multi notice` (66207): does the original-style "1/3" progress notice appear after a delivery? We send none (EventNotice opcode OPEN). Report only.
- `hand-over-multi 66297` (Lv25 外來者的奮鬥, Play-Trial): three deliveries are needed. Each NPC's marker clears after his own delivery, and a delivered NPC cannot be talked to again (IsAcceptEvent false, INFERRED). If a Talk does arrive, the log shows `already delivered`.
- `hand-over-multi 65856` (only after quest-battle and eobj-interact are served): each child runs off and fades after its cookie. Whether the child stays hidden afterwards is OPEN. A delivered child accepts no further talk. After the 4th, talk to 維斯坦 1002947: scene 16 must end with 「就來希拉狄哈遺跡吧」 and the journal must move to 「再次和維斯坦對話」 (gap-data-5 STATUS.md:71).

---

## 8. Offline tests (no client; temp save dirs; ephemeral loopback ports only)

**Python, extend work/original-client-run/test_trade_multi.py**
- P1, parse rule: `OF_QUEST_TRADE_FLAGS` accepts `both|nibble|bitflag` exactly. `BOTH`, `1` and `` are off. The value is read per call (set and unset inside one test).
- P2, `delivered()` from vars:
  - entry vars `10 10 20 00 00 40` with 1004600 gives True under `both`, `nibble` and `bitflag`;
  - vars `10 00 20 00 00 40` gives True only under `both` / `bitflag`;
  - vars `10 10 20 00 00 00` gives True only under `both` / `nibble`;
  - off gives False unless the NPC is in `trade_done`.
- P3, re-talk with `RETALK=scene`: a credited guard's Talk yields EventStart + EventPlay(doneScene 6) on the same handler/target. Return 710 `[0,0]` + tail -> EventFinish result 1 and **no rules message**. With RETALK unset: today's EventStart+EventFinish, compared byte-equal against a recorded expected.
- P4, post_route: quest at seq 255, Talk at 1004601 -> scene 13. Talk at an NPC not in any trade -> today's `nothing to do` finish.
- P5, zone change: a new EventFlow (`trade_done` empty) with the mirror holding the flagged entry still treats the guard as delivered (flags on).
- P6, `QUESTVARS` log line: emitted with 12 hex chars for every UpdateQuest built from a rules entry.
- P7, the 65856 row: no NPC has `doneScene`, and the seq-1 seed of UI8BH is absent or 0.
- P8, regression: all existing test_trade_multi.py tests pass unchanged with both new switches unset, and also with them set (the per-npc order tests of the existing file).

**C#, extend tests/Reimagined.TradeMulti.Checks/Program.cs**
- C1, loader: the real trade-multi.json loads with no issue. Each of these mutations sets `Issue`: a duplicate `bitFlag8` in a step; `flagVar` equal to the counter; `flagVar` equal to itemVar; `bitFlag8` 9; an unknown `flagVar`.
- C2, 66207 under `both`, all 6 delivery orders: after each delivery `VarBytes()` equals the section 2 table for that order, and seq 255 comes only at the third. Under `nibble`, byte F stays 0. Under `bitflag`, byte A low and byte B nibbles stay 0 (except the AH counter). Off: bytes are identical to today's (current checks at :130-166).
- C3, 65856 in every order (24): no flag nibble collides with AH or CL. At the 4th delivery seq becomes 3 and **every counter is 0, UI8BH included** (Advance clears it). The seq-1 UI8BH seed is not applied (the new data).
- C4, 66297 in every order: no advance before the third NPC. Before this change the legacy path advanced at the first, which is the regression guard for D4.
- C4b, 66297 off-state: `Reachable(66297)` and the interim lock list are identical with and without the table file. Python P9: with `OF_QUEST_ALLOW_HANDOVER=1` and `OF_QUEST_TRADE_MULTI` unset, `_available(66297)` is False with the per-npc note. With both unset, the result is the same as today. With both set, it is True.
- C4c, the seed variant: `OF_QUEST_TRADE_SEED=early` applies 65856 seq-1 UI8BH=4; unset does not apply it; the value is read per call.
- C5, host round trip (as `host_on_three_deliveries...` :263-290): the save after two deliveries reloads with the flags in `Counters` and the same `vars` in the next entry.
- C6, served sets: with `OF_QUEST_TRADE_MULTI=1` + `OF_QUEST_ALLOW_HANDOVER=1`, `EffectiveServed()` contains `hand-over-multi`, 66207 is `Reachable`, and 65856 is still not reachable (quest-battle and eobj-interact closed). Off: the static four, unchanged (:93).
- C7, switch read per call: set and unset `OF_QUEST_TRADE_FLAGS` inside one process.

**Checkers**
- tools/claude/check_capabilities.py: both lists agree in the off, trade-on and trade+flags states.
- `check_gap_data_5.py --root .` after installing the 65856 data.
- tools/job_audit/check_enemy_names.py: not affected (no spawn source changes). Run it only if the integrator also lands 65856's quest-battle data.

**Suite.** `sh work/e14/run-suites.sh work/e28/w-<stage> fast`, with the new switches in the unset list.

---

## 9. Variants (summary)

| Ambiguity | Default in Play-Trial | Alternative (switch value) | Evidence |
| --- | --- | --- | --- |
| Which var the client reads for the per-NPC marker | `both` (nibble + BitFlag8) | `nibble`, `bitflag`, unset = off (OF_QUEST_TRADE_FLAGS) | The Lua checks both (MEASURED-static); BitFlag8 position REF only |
| Re-talk at a delivered NPC | `scene` (doneScene / laterScenes) | unset = silent finish (OF_QUEST_TRADE_RETALK) | Lua scenes 3/6/9, 11/12/13 text keys; SAP onTalk |
| 65856 cookies at seq 1 | no UI8BH seed | `OF_QUEST_TRADE_SEED=early` (seed variant UI8BH=4 at seq 1) | SAP SubWil025 seeding pattern; scene 2 text |
| 66297 offered with hand-over but trade-multi off | not offered (derived front gate) | none (the alternative, a stuck quest, is a defect) | QuestHost.cs:116 |
| Credit timing | at confirm (op 702) | none (Sapphire's after-thanks timing rejected: it loses credit on Esc) | MEASURED-live F38343-F38422 |

## 10. OPEN

- The BitFlag8 byte position in the TC 7.3 QuestWork. INFERRED +0xf from the Sapphire union order.
- Whether a delivered 65856 / 66297 NPC stays hidden or reappears after the fade-out scene (no local evidence; ENpc visibility rules unknown).
- The EventNotice opcode and payload in 7.3 TC.
- 69393 伊達 report not offered (live3.md:115). This belongs to quest-var-sync and emote, not here.

## 11. Quests

**Unblocked by this capability (v2 token `hand-over-multi`)**

| Quest | Kind | Level | After this spec | Definition source |
| --- | --- | --- | --- | --- |
| 66207 美味的慰勞品 | MSQ Ul'dah | 4 | **playable** with the trade switches; naturally reachable after 66131 (playable, reachable). Sole closed capability | definitions-e25d.json via data/original-client/quests/trial/66207.json (no lane) |
| 65856 成功的兩面 | MSQ Ul'dah | 9 | the hand-over part is complete. **Still closed** by quest-battle (QB 18) and eobj-interact (2001851). Upstream 65843 waits on event-enemies; downstream 66159 / 65864 wait on 65856 | **gap-data-5 FINAL** (`data/original-client/quests/e27-gap-data-5/65856.json`, `scenes/65856.json`) |

**Fixed by the same change, without the token (regression, D4)**
- 66297 外來者的奮鬥 (MSQ Lv25): it is in playable.json with `hand-over` and completes at the first of three NPCs under the legacy path.

**Other 2.0 multi-NPC trade steps.** These are closed by other tokens today. Add their rows when those tokens are served; the flag data was extracted the same way.

| Quest | Seq | NPCs | Counter | Per-NPC flags | Closed by |
| --- | --- | --- | --- | --- | --- |
| 66463 炊事前線 (MSQ 39) | 3 | 1006449 / 1006450 / 1006451 | UI8AH /3 | UI8AL+BF8#1, UI8BH+#2, UI8BL+#3 (gaiusb904_00927.txt:348-512) | event-enemies |
| 66883 異邦的來訪者 (MSQ 50) | 6 | 1001966 / 1001968 | none (two ToDos) | 1001966 UI8BH+#1, 1001968 UI8AL+#2 (gaiuse203_01347.txt:833-1330). A per-NPC ToDo: `counter: null`, need 2 | eobj-interact |
| 66996 艾奧傑亞的守護者 (MSQ 50) | 2 | 1009141-1009148 | UI8AL /8 | **BitFlag8 #1-#8 only** (UI8AL is the counter; IsAnnounce also hides all at UI8AL >= 8; gaiuse319_01460.txt:678-875). Needs `bitflag` or `both` | needs-live-measurement |
| 65889 膽小之人的勇氣 (BLM 30) | 1 | 1004070 / 1004096 / 1004094 | UI8AH /3 | UI8AL+#1, UI8BH+#2, UI8BL+#3 (clsthm300_00353.txt:657-982) | event-enemies, quest-battle (job-BLM) |
| 65799 蠢動的黑暗 (PLD 20) | 4 | 1001285 / 1004140 per definitions | - | the Lua has no seq-4 branch for 1004140 (clsgla200_00263.txt:652-845). The definitions pairing looks wrong; do not add a row until job-PLD settles it | eobj-interact, quest-battle |
