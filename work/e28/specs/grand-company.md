# E28 spec: capability `grand-company` (大國防聯軍: membership, rank, seals, officer / quartermaster, quest gate)

Spec only, from a read-only spec writer (2026-12-13). This file is the only file written. No build, test, server, listener or game was started.
The exe reads below are static disassembly of the local exe copy (work/original-client-study/ffxiv_dx11.exe, sha256 d0a0673b..., the same bytes as
work/original-client-run/game/ffxiv_dx11.exe) with work/lane-flight/_lf.py. The scratch scripts are under the session scratchpad and are not
project files. Sheet reads used tools/story/_msq_schema.py with the pinned Quest schema (state/test-work/story-schemas/04c6c083...Quest.yml) on the
installed TC named_tables, read-only.

Labels:
- **MEASURED-static (rva)**: an exe instruction or a decoded local Lua script (data/story/scenes/...), read in this session.
- **MEASURED-sheet**: a TC sheet row read in this session.
- **MEASURED-live (file:line)**: a live client log. live3 (work/e28/live3.md) has **no** GC observation, so nothing GC-specific is MEASURED-live.
- **INFERRED**: a rule over measured facts. **REFERENCE**: R10 folder / Kawari / FFXIVClientStructs (clue only, re-checked locally where stated).
- **OPEN**: needs a live observation. **ADAPTED**: a deliberate deviation from the original, labelled for the owner.

Nothing here claims client behaviour. Each INFERRED client effect has a line in §11 for work/e28/live-checklist.md.

---

## 0. Decisions in one paragraph

In the original, the client's own Lua joins the player to a company. `GrandCompanyAssignment(gc)` in scene 2 of 66219/66220/66221 sends an
EventYield (yield id 0xE6, one param = gc) and waits. The client's membership and rank live in PlayerState+0x2c0..0x2c3. Server opcode
**566** writes them (MEASURED-static). PlayerSetup (483) does not, and 566 is the only carrier found (INFERRED, E3). Seals are container 2000 slots 1/2/3. The officer CustomTalk 720969 (menu, promotion,
ScreenGC), supply CustomTalk 720971 and the quartermaster GCShop 0x160001-3 read that state client-side.

So the capability is: (1) a persisted GC state on the host career (single rule owner = C#); (2) 566 at login, zone-in and every change;
(3) seal slots in the 2000 container batch and 835 updates; (4) answering yield 0xE6 with 566 + EventResume; (5) GC, rank and QuestLock fields
in the quest definitions and AcceptBlock; (6) the officer and quartermaster event flows. All of it sits behind `OF_GC=1`, with sub-switches for
every unmeasured fork. The token alone fully unblocks **none** of the 9 quests: §10 gives the residual per quest. The token is still required
first: without it, 66219-21 never enlist, so no GC quest can ever be offered.

---

## 1. Evidence (new in this spec unless stated)

| # | Fact | Label / source |
|---|---|---|
| E1 | Server opcode **566 (0x236)**: main dispatch case 0x17c2e06 `lea rcx,[rdi+0x10]; call 0xa8b8f0`. Handler 0xa8b8f0: `u8 p[0]` → active GC (negative → 0) via 0x9e2be0 (`mov [PlayerState+0x2c0], dl`); then for gc = 1..3 `u8 p[gc]` → 0x9e2ca0 (`mov [PlayerState+0x2c1+gc-1], r8b`); then a UI notify (0xb60ef0 → 0xb69f70, id 0xc0). opcodes-tc-7.3.json lists 566 (slot 252) with no name, not obfuscated. | MEASURED-static (rva 0x17c2e06, 0xa8b8f0, 0x9e2be0, 0x9e2ca0) |
| E2 | PlayerState base 0x2940648 (TW); +0x2c0 GrandCompany, +0x2c1/2/3 rank of GC 1/2/3. | MEASURED-static (lea at 0xa8b903); field names REFERENCE ffcs_tw/PlayerState.cs:69-71 and R10 player_state_reward_selectors.json (TW +0x2c0) |
| E3 | (a) The body of PlayerSetup copy routine 0x9ddf90 writes PlayerState +0x2c4 onwards (home aetheryte, +0x2d4 …) and has no write at +0x2c0..0x2c3. (b) Setter 0x9e2be0 (`+0x2c0 = dl`) has exactly one direct caller, the 566 handler (0xa8b912). (c) A `[reg+0x2c0..3]` write scan of 0x9d0000-0x9f0000 found 0x9e2be0, the reset 0x9e6db0 (zeroes +0x2c0..; caller 0xa4f360 ← 0x5d1d74, a global reset, not the 483 handler) and four 16-byte `movups` at +0x2a0/+0x2b8 in 0x9d4b10 and 0x9d5980. The store at +0x2b8 spans +0x2c0..0x2c7; these two functions were **not examined**. Rip-relative writers outside that range were not enumerated. Kawari's PlayerSetup has no GC field. So "566 is the only carrier of GC state" is **INFERRED**. The design does not depend on it: 566 is sent after 483 and on every zone-in. | (a)(b) MEASURED-static; (c) partial scan; conclusion INFERRED |
| E4 | 566 payload: Kawari `GrandCompanyInfo {u8 active, u8 maelstrom, u8 adders, u8 flames, pad 4}` = 8 bytes. The handler reads 4 bytes. GC numbering 1 黑渦團 (Maelstrom), 2 雙蛇黨 (Twin Adder), 3 不滅隊 (Immortal Flames). | layout MEASURED-static (E1); size 8 REFERENCE (kawari core/src/ipc/zone/server/mod.rs:468-478); numbering MEASURED (GrandCompany sheet, gc-table.json; officer Lua defines MAELSTROM 1 / ORDER_OF_TWIN_ADDER 2 / IMMORTAL_FLAMES 3) |
| E5 | `GetCompanySeals(gc)` 0x8406d0: container **0x7d0 = 2000**, slot = gc (1→1, 2→2, 3→3). `GetMaxCompanySeals(gc)` 0x840750: GrandCompanyRank row (via 0x7faad0) of PlayerState rank. | MEASURED-static (rva 0x8406d0, 0x840750; FFCS signature `E8 ?? ?? ?? ?? 0F B7 4E 6C` hit 0x9b5355) |
| E6 | Seal items 20 黑渦團軍票, 21 雙蛇黨軍票, 22 不滅隊軍票 (stack 200000). | MEASURED-sheet (open-grand-company gc-table.json) |
| E7 | Lua binding `GrandCompanyAssignment` → 0xb534b0. It reads arg 2 (gc). If handler+0x90 bit 1 is clear it calls 0xa6cb30 (the EventYield builder) with handler = [h+0x20], scene = [h+0x78], **yield id 0xE6 (230)**, 1 param = gc, then sets bit 1 and yields the Lua thread (0x5bef10). | MEASURED-static (rva 0xb534b0-0xb53548; registration 0xb50847/0xb50850) |
| E8 | EventYield family 147/335/... and the EventResume family 399/958/...: layouts. The resume is accepted only while bit 1 is set and the scene matches. | MEASURED-static (docs/original-client-event-packets.md:42-44, :62, :97, :163; event_packets.py:61, :102 `event_resume`) |
| E9 | 66219/66220/66221 scene 2 = `GrandCompanyAssignment(ORDER_OF_TWIN_ADDER / MAELSTROM / IMMORTAL_FLAMES)` if not `IsInRedo()`, then `ScreenGC(GetGrandCompany(), GetGrandCompanyRank(..), JINGLE)`, ScreenImage, HowTo 45/89/87, returns []. Our scene map lists scene 2 as **unused** (data/original-client/quests/scenes/66219.json `unusedScenes [{scene 2}]`; plans are accept [0,1], report [3,4]). Its `sapphireReferenceChain` is `{"0":[1],"1":[2],"3":[4]}`: scene 2 follows scene 1 (the accept cutscene that calls `QuestAccepted`). | Lua MEASURED-static (data/story/scenes/66219.json scenes[2]); placement after scene 1 INFERRED (REFERENCE Sapphire chain + QuestAccepted in scene 1) |
| E10 | Officer CustomTalk 720969 `ComDefGrandCompanyOfficer_00073` (data/story/scenes/custom/comdefgrandcompanyofficer_00073.json): scene 0 greeting returns 0 (no GC), 1 (member of this NPC's GC), 2 (member of another GC). Scene 1 = Menu 「有什麼事？」 [籌備任務, 晉升, 關於任務和軍票, 取消]. Scene 2 = promotion: checks `GC_RANK_MAX`=9, `GetGcRankUpCondition`, quest / 討伐筆記 lines, then `GrandCompanyRankUp()` and returns [1] or [0]. Scene 3 = explanation. Scene 4 = `ScreenGC(gc, rank, jingle)`, `RefreshMonsterNote()`, returns 1..4 for rank rewards (IsRankReward 6 supply / 5 Lv30 leve / 8 Lv45 leve / 9 GC change). Scenes 5/6/9/10 = rank-reward talks (5 supply HowTo 90, 6 and 9 LogMessage 1616, 10 LogMessage 1617 + HowTo 115/143). Scene 7 = transfer (out of scope). Scene 8 = ScreenGC re-show. | MEASURED-static (decoded Lua) |
| E11 | `GetGcRankUpCondition(gc, rank)` 0x1945880 reads GrandCompanyRank row **rank+1** (0x7faad0(rank+1)) and returns (row u32 +0x14/+0x18/+0x1c chosen by gc = the quest column, row byte +0x22). By value, +0x22 is the column the lane calls `flagCol10` (1 on row 5, 2 on row 9). The Lua prints 「…達成「討伐筆記」裡的<20>級大國防聯軍項目」 for those rows. So promotion **into** rank 5 needs GC hunting-log rank 1, into rank 9 needs rank 2 plus quest 66667-9, and into rank 8 needs quest 66664-6. | binding MEASURED-static; row-keyed quest MEASURED (resolves the lane's OPEN); +0x22 = Column10 INFERRED (value pattern); hunting-log meaning INFERRED (Lua text) |
| E12 | GrandCompanyRank Column0 (cap) / Column1 (promotion seals 2000..10000 rows 1-9). | MEASURED-sheet (gc-table.json); meaning INFERRED (open-grand-company) |
| E13 | Quest sheet: 66219/66220/66221 `CurrencyReward 21/20/22, CurrencyRewardCount 300`, gil 1025, PreviousQuest 66216/66217/66218. 66236/66237/66238 `GrandCompany 2/1/3`, `QuestLock [66237,66238] / [66236,66238] / [66236,66237]`, QuestLockJoin 2, Reward 6001 ×1, SystemReward[1] 17, level 20, no previous quest. 66664/66665/66666 `GrandCompany 1/2/3, GrandCompanyRank 7, CurrencyReward 0, CurrencyRewardCount 1265`. 66667/66668/66669 `GrandCompany 1/2/3, GrandCompanyRank 8, CurrencyReward 0, CurrencyRewardCount 1366, PreviousQuest 66664/66665/66666`. Also 66640 (獄中鬥狼, GC 1) has CurrencyReward 0 / count 1438. | MEASURED-sheet (this session) |
| E14 | 66236-8 scene 1 = NpcTrade of RITEM0 (6018 雙蛇黨陸行鳥券 / 6017 黑渦團陸行鳥券 / 6019 不滅隊陸行鳥券), scene 4 = `NameMyChocobo(...)` with `CancelEventScene` when it returns false, scene 6 = QuestReward + HowTo 85. The quartermaster list GCScripShopItem has 6017/6018/6019 at **200 seals, rank 1**. | Lua MEASURED-static (data/story/scenes/6623x.json); price MEASURED (c5-sys-grand-company gc-shop.json, subrow sheet read) |
| E15 | NpcTrade confirm = op 702 `[1, itemId, qty]`, cancel = op 710 flag 0x02. Reward choice = op 486 `[1, item]`. | MEASURED-live (work/e28/live3.md:60-61, B F34123-F34639) |
| E16 | A quest the client's own state does not allow gets neither a marker nor a Talk 766. | MEASURED-live (live3.md:39-41) - applies to every GC-gated offer |
| E17 | Yields are ignored today: `EventFlow.on_yield` (event_flow.py:882) serves only GilShop / scene-run; `SceneRun.on_yield` (scene_flow.py:283) logs "ignored". A yielded client waits (cf. the CT 9003 hang, live3.md:82-86). | MEASURED-static (code) |
| E18 | Served capability sets are mirrored: event_flow.py:376 `SUPPORTED_CAPABILITIES` and src/Reimagined.Runs/ClientQuests.cs:105 `FrontServedCapabilities`. Neither knows `grand-company`. `AcceptBlock` (ClientQuests.cs:347) has no GC, rank or QuestLock check. `QuestDef` has no such field. | MEASURED-static |
| E19 | Container 2000 holds one slot on both sides: front inventory_flow.py `capacity()` returns 1 for GIL_CONTAINER (:50-51); host `InvContainers` `c == Gil ? 1` (ClientInventory.cs:29). EquipContext.GrandCompany is always 0 and GC gear is refused (`grand-company-restricted`, ClientInventory.cs:60, :255). | MEASURED-static |
| E20 | GCShop handler type 0x16 (rows 1441793-1441795 = 0x160001-3). What the client sends when buying in that window is **not traced**: the addon thunk for 「GrandCompanyExchange」 at 0x11b62c7 was found, but no send site. | type MEASURED (gc-table.json, REFERENCE FFCS EventHandler.cs:470); carrier OPEN |
| E21 | Supply CustomTalk 720971 scene 0: no GC or rank 0 → return [-1]; else `GCSupply()` window, then `NpcTrade` of the chosen item (`SetIsOnlyNonStackItemNpcTrade`), `GCSupplyReward(...)`, a seal-over YesNoAddon (`GetMaxCompanySeals < GetCompanySeals + reward`), and return `[1, ret#2[1..]]` (the chosen supply entry's fields). | MEASURED-static (decoded Lua comdefgcsupplyduty_00075.json) |
| E22 | `GrandCompanyRankUp` binding → 0x16c7da0 = `jmp [[agent+0x1e8]+0x250]` (opens the GrandCompanyRankUp addon, thunk 0x11b8420). Its return value is the scene's `ret#78`. No network send was found in it. | MEASURED-static; what the window sends, if anything, is OPEN |

Codex and lanes: work/codex/takeover2 has **no** grand-company folder (`ls` 2026-12-12: 49 folders, none GC). The only Codex proposal is
solo-round1/company/company.py. c5-sys-grand-company STATUS rejected it with reasons, and I keep that decision. The GC data comes from the lanes
`open-grand-company` (FINAL, ready-data-only: gc-table.json, gc_rules.py, checker) and `c5-sys-grand-company` (FINAL: gc-shop.json,
e27_grand_company_wire.py, OF_E27_GC). This spec **supersedes the c5 lane's F2 hook** (enlist on quest completion, front-session state). E7/E9
show the original enlists mid-scene by yield, and the lane's state is not persisted. Its `OF_E27_GC_SEAL_SLOTS` measurement is answered
statically by E5.

---

## 2. Single rule owner and state

**Owner: the C# rules host** (new `src/Reimagined.Runs/GrandCompany.cs`). Four reasons:
- the state must persist on the career, next to `ClientQuests` and `ClientInventory`;
- `AcceptBlock` and the quest rewards are C#;
- seal debit and credit must share one inventory transaction with the voucher grant;
- the front must stay stateless across reconnects.

`gc_rules.py` (open-grand-company) stays as the **reference oracle** for an offline cross-check test (§9 H8). It is not called at runtime. The
C# reads the same `data/original-client/e27-open-grand-company/gc-table.json` and `data/original-client/e27-sys-grand-company/gc-shop.json`, so
one table serves both. Integrate both lane patches first (manifest #99, #100 data files only). The c5 lane's F1/F2 front hooks are **not**
added.

```csharp
// State.cs, Career (null until first enlist, so old saves keep their bytes)
[JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
public ClientGrandCompany? ClientGrandCompany { get; set; }

public sealed class ClientGrandCompany {
    public int Active { get; set; }                    // 0 none, 1 黑渦團, 2 雙蛇黨, 3 不滅隊 (E4)
    public int[] Rank { get; set; } = [0, 0, 0];       // index gc-1; 0 = never enlisted there
    public int[] Seals { get; set; } = [0, 0, 0];      // index gc-1; container 2000 slot gc (E5)
    public SortedSet<int> RankRewardsShown { get; set; } = [];   // ranks whose scene-4 reward scene was played (IC-GC-4)
}
```

Rules (C#, `GrandCompanyRules`). Every value is from gc-table.json unless stated:
- `Enlist(gc)`: refused if `Active != 0 && Active != gc` (transfer is out of scope, refused as in gc_rules). Same gc again: idempotent OK
  (a replay or resend). Otherwise `Active = gc; Rank[gc-1] = max(Rank, 1)`. Rank 1 is INFERRED (gc_rules FIRST_RANK, the Kawari
  `set_grand_company` default 1, and scene 2's redo branch `ScreenGC(.., GC_RANK_01, ..)`, which is MEASURED Lua).
- `SealCap(rank)` = Column0. `AddSeals(gc, n)` is clipped to `min(cap(Rank[gc-1]), 200000)` and returns the amount applied (INFERRED, as gc_rules).
- `PromotionCost(rank)` = Column1 of row `rank` when `OF_GC_PROMO_BASIS=current` (default), of row `rank+1` when `target`. Rows ≥10 cost 0
  and are refused (3.0+, out of scope).
- `CanPromote`: active; rank < 9 (`GC_RANK_MAX` 9, Lua define); the quest of row rank+1 for this gc is completed (E11); seals ≥ cost;
  the hunting-log condition of row rank+1 Column10 is met (see `OF_GC_HUNTLOG`).
- `Promote`: debit the cost, rank+1.
- `QuestGate(q)`: `q.GrandCompany != 0 → Active == q.GrandCompany`; `q.GrandCompanyRank != 0 → Rank[Active-1] >= q.GrandCompanyRank`
  (E13: 66664 needs 7, which matches the officer line "need the 認定任務" for row 8).
- `QuestCurrency(q)`: if `CurrencyReward != 0` → that item; else if `CurrencyRewardCount != 0 && q.GrandCompany != 0` → seal item
  `19 + q.GrandCompany`. INFERRED: E13 66664 GC 1 count 1265 with CurrencyReward 0; the same pattern on 66640. The alternative
  `OF_GC_QUEST_SEALS=active` uses the player's active GC instead (identical for these quests, because the gate forces Active == q.GrandCompany).

---

## 3. Packets

All server payloads exclude the 0x20 segment/IPC header (front convention).

### 3.1 S→C 566 GrandCompanyInfo (new; `gc_packets.grand_company_info`)

```
+0 u8 active GC (0..3)      -> PlayerState+0x2c0   MEASURED-static E1
+1 u8 rank of GC 1 (黑渦團)  -> +0x2c1
+2 u8 rank of GC 2 (雙蛇黨)  -> +0x2c2
+3 u8 rank of GC 3 (不滅隊)  -> +0x2c3
+4 u32 0                     (pad; size 8 REFERENCE Kawari, INFERRED)
```

When it is sent:
- (a) the login burst, right after PlayerSetup 483 (zone_c.py burst, next to `p_player_setup`). Ordering relative to 483 is free (E3).
- (b) every zone-in when `OF_GC_INFO_RESEND=zone` (default). It is cheap and guards against an unmapped reset (0x5d1d74 caller OPEN).
  `login` sends it at login and on change only.
- (c) every GC state change, **before** any packet that makes the client read the state (a resume after yield 0xE6, EventPlay of officer scene 4).

Send nothing when `Active == 0` and all ranks are 0: the client default is 0 already, so a save without GC stays byte-identical.
`OF_GC_INFO_SIZE=4` sends 4 bytes (alternative if the client rejects 8; OPEN whether the forwarder checks size).

### 3.2 Seals: container 2000 slots 1..3

- Login batch (inventory_flow.login_batches): for each gc with `Seals[gc-1] > 0` **or** `Rank[gc-1] > 0`, emit
  298 CurrencyCrystalInfo `{ctx, 2000, slot gc, qty, item 19+gc}` inside the 2000 batch (layout MEASURED, inventory_packets.py:142).
  The 103 count includes them.
- A change emits 835 UpdateInventorySlot `{ctx, 2000, gc, item 19+gc, new total}` (MEASURED immediate, docs/original-client-inventory-packets.md §4.5 item 1).
  When gained by a quest reward or supply, also send SystemLogMessage 751 「獲得了「軍票」×n」 (row 751 MEASURED; using it for seals is INFERRED, the same as for loot).
- Required edits: front `capacity(GIL_CONTAINER)` 1 → 4 (inventory_flow.py:50-51) and host `InvContainers` slot count for 2000 → 4 (ClientInventory.cs:29),
  **only for slots 1..3 with items 20-22**. Any other item in 2000 slot ≥1 stays refused. Host `AddItem(20|21|22)` routes to
  `GrandCompanyRules.AddSeals` (like gil → Career.Gil, ClientInventory.cs:317-332), and the snapshot `slots` list carries `(2000, gc)`.
- `OF_GC_SEAL_SLOTS=s1,s2,s3` overrides the slots (default `1,2,3` from E5). Kept only as the escape hatch the c5 lane proposed.

### 3.3 C→S EventYield id 0xE6 (enlist), answered by 566 + EventResume

Client (E7/E8): 147 `{u32 handler = quest 0x1????, u16 scene 2, u8 yield id 0xE6, u8 count 1, u32 gc}`; decoded already by
event_packets (`kind 'yield'`, :198), routed to `EventFlow.on_yield`.

Server answer, in this order:
1. rules `gc-op enlist {gc, questId, via:'yield'}` → `gc-result`;
2. on accepted: 566 (§3.1);
3. EventResume 399 `{handler, scene 2, resume id 0xE6, count n, params}`. Params by `OF_GC_RESUME`:
   - `one` (default) = `[1]`;
   - `empty` = `[]`;
   - `gc` = `[gc]`.

   The Lua return value is consumed. comdefgrandcompany_00046 (the Gridania signup NPC) gates `ScreenGC` on `ret#39` right after
   `GrandCompanyAssignment`, so a non-nil value is needed (MEASURED Lua). An empty resume gives nil → the ScreenGC/HowTo branch is skipped
   (INFERRED). That 1 is the right value is INFERRED.
4. on refused (e.g. another GC active): still resume, but with the **empty** resume (count 0 → the Lua call returns nil, which is falsy),
   so the client is never left yielded and the ScreenGC branch is skipped. Do not use `[0]`: Lua treats 0 as true (INFERRED: params are
   pushed as integers). Note it.

Watchdog: if neither the resume (3) nor an EventFinish has gone out 3 s after the yield (rules timeout), send the empty resume and log
`GC yield 0xE6 unanswered`. This is the generic lesson of live3 defect 1/3.

### 3.4 Enlistment scene placement (66219/66220/66221)

`OF_GC_ENLIST`:
- `scene2` (default, INFERRED from E9): in the accept interaction of seq 0 (issuer = 人事負責人 1002394/1002388/1002391), the play plan
  becomes [0, 1, 2]. Scene 2 plays after scene 1 returns, with the same EventStart, flags as scene 1's table row (or 0). The yield 0xE6
  arrives during scene 2 (§3.3). Scene 2 returns `[]` → EventFinish. Data change: add `{scene 2, playAfter 1, when null}` to the accept
  interaction's playPlan of the three quests in playable.json, and move scene 2 out of `unusedScenes` in scenes/6621x.json with
  `"evidence": "INFERRED sapphireReferenceChain 1->[2]; Lua scene 2 GrandCompanyAssignment"`.
- `complete` (fallback): scene 2 is not played. The rules enlist on the quest's completion (the c5 lane's F2 semantics, moved to the host),
  and 566 is sent with the completion packets. The client then never runs ScreenGC or the GC HowTos (ADAPTED).
- `report`: scene 2 is played after scene 3/4 at the report NPC 1005012 instead. This is the alternative placement, in case the client
  refuses scene 2 at the officer.

Ordering rule for every variant: **enlist before the currency grant.** `AddSeals` applies 0 when not enlisted (the rank-0 cap is 0), so
the 300 seals of the 66219-21 reward would be lost.
- With `scene2`, enlistment happens at accept, long before the report. This is a further reason for it as the default.
- With `complete`, the host enlists inside the completion transaction **before** `QuestCurrency`.
- With `report` (plan [3,4,2]), the reward scene 3 comes first, so the host must enlist on the completion message when the quest is a
  66219-21 enlist quest, before the currency. The later yield 0xE6 then hits the idempotent same-gc path.

H5 runs once per variant.

When the rules see that quest 66216/17/18 is not completed (these quests are still behind quest-battle, §10), nothing changes: the gate is
the quest chain, not GC.

### 3.5 Officer CustomTalk 720969 (handler 0xB0049) - `GcOfficerFlow` (front, modelled on store_flow.InnBedFlow)

- C→S Talk 766 with handler 0xB0049 on 人事負責人 1002388 (128), 1002394 (132) and 1002391 (130). The carrier is MEASURED-live for other
  handlers (live3.md:53). That the client picks 0xB0049 for this NPC's menu entry is INFERRED.
- EventStart(target, 0xB0049, Talk) → EventPlay scene 0 `[]`.

| scene returned | params | server action |
|---|---|---|
| 0 | [0] non-member / [2] other GC | EventFinish |
| 0 | [1] member | EventPlay scene 1 (menu) |
| 1 | [1] 籌備任務 (supply) | EventFinish, then the client opens 720971 itself? OPEN; in this spec: EventFinish + log (supply is §3.8) |
| 1 | [2] 晉升 | `OF_GC_PROMOTE=scene` (default): EventPlay scene 2 `[]`; `direct`: rules `gc-op promote` → on OK: 835 seals, 566, EventPlay scene 4; on refusal: EventPlay scene 2 (the client explains its own reason) |
| 1 | [3] 關於任務和軍票 | EventPlay scene 3 |
| 1 | [4] 取消, [0] or Esc | EventFinish |
| 2 | [1] (rank-up confirmed, E10/E22) | rules `gc-op promote {via:'scene2'}` → OK: 835 (seals), 566, then EventPlay scene 4. Refused: log the reason, EventFinish (the client showed a confirm; mismatch is a defect to log) |
| 2 | [0] | EventFinish |
| 3 | [] | EventPlay scene 1 again (INFERRED loop) or EventFinish (`OF_GC_MENU_LOOP=0`) |
| 4 | [1] / [2] / [3] / [4] | play reward scene 5 / 6 / 9 / 10 once per rank, recorded in `RankRewardsShown` (IC-GC-4: the Lua decides by `IsRankReward`; the server only maps return → scene: 1→5, 2→6, 3→9, 4→10) |
| 4 | [] / [0] | EventFinish |
| 5, 6, 9, 10 | [] | EventFinish |
| 7, 8 | – | not played (transfer is out of scope) |

The menu index → meaning comes from the Menu argument order [籌備任務, 晉升, 關於任務和軍票, 取消] (MEASURED Lua). The value is
**1-based**: in the same script, scene 7's Menu (call id 10, answers [想要申請調動, 取消]) gates the transfer branch on `ret#10 == 1`, so
answer 1 is the first option (MEASURED-static, decoded Lua). That the Menu's value reaches the EventReturn params unchanged is INFERRED (the
E21 guild-join finding: the scene map's `{result N}` is "result of Lua call #N", event_flow.py:96-97). What Esc returns (0 or 4) is OPEN;
both finish. `OF_GC_MENU_BASE=0` is the alternative (0-based) mapping.

The client-side condition in scene 2 (E11) also checks the hunting log, which we never send (open-hunting-log: the Monster Note state
packet is OPEN). So with `scene`, promotion **into rank 5** will be refused by the client's own Lua (INFERRED). That is why `direct` exists:
- `OF_GC_PROMOTE=direct` + `OF_GC_HUNTLOG=waive` (ADAPTED: the server skips the 討伐筆記 condition, labelled);
- `OF_GC_HUNTLOG=enforce` (default) uses a server tally of the GC hunting-log rank-1/2 targets (open-hunting-log data). Until that tally
  exists, enforce means "refuse", with the reason `hunting-log-unserved`.

### 3.6 Quartermaster GCShop 0x160001-3 (補給負責人 1002387 / 1002393 / 1002390) - `GcShopFlow`

The carrier is OPEN (E20). Best-evidenced variant: the same shape as the GilShop path, whose sell was MEASURED-live on EventReturn 486
(event_flow.py:1131-1134).
- Talk 766 handler 0x16000g → EventStart → EventPlay scene 0 `[]` with `SCENE_FLAG_SHOP` (OF_GC_SHOP_SCENE, default `0`; alt `10`, the GilShop window scene).
- Any return (486/710 family) or yield (147 family) on this handler while open is decoded as `[mode, index, qty]`, or as a list containing an
  item id of gc-shop.json for this gc. Choose with `OF_GC_SHOP_CARRIER`:
  - `both` (default) accepts the first that decodes as a valid entry;
  - `return` / `yield` accept only one family.
- rules `gc-op buy {gc, item, qty}` checks, in order: the gc matches the handler row; `Rank[gc-1] >= entry.requiredRank`;
  `Seals >= entry.seals*qty`; bag space. Then it debits the seals and adds the item (one inventory transaction) → 835 ×2, LogMessage 1946
  (receipt, store_flow LOG_RECEIPT; INFERRED for GC) → then the reply in the same family as the request (resume `[1,100]` / EventPlay scene
  `[1,100]`, the GilShop shape).
- Every unmatched client packet in the session is logged verbatim (`GCSHOP probe ...`) for the live measurement.
- TEST AID (OF_QUEST_TEST_AID=1, never acceptance): chat `gc buy <item>` runs the same rules op without the window, so the chocobo quests can
  be played even if the window stays unserved. It is labelled TEST AID in the log.

### 3.7 Quest offer and hand-in (66236-8, 66664-9)

- Client gate: the client decides the marker and Talk from its own state (E16), so 566 must be correct before the player approaches.
  INFERRED: the client compares Quest.GrandCompany / GrandCompanyRank with PlayerState+0x2c0..3 (the reads of +0x2c0 in the quest agent at
  0xa04368/0xa0440d are MEASURED-static to exist; their exact role is INFERRED).
- Host gate: `AcceptBlock` adds, after `class`:
  - `"grand-company"` when QuestGate fails;
  - `"quest-lock"` when any `QuestLock` id is completed **or active**. QuestLockJoin 2 is read as "any" (INFERRED; the same code covers
    66216-8 and 66236-8). `OF_GC_QUESTLOCK=active-or-done` (default) or `done` (completed only).
- Voucher hand-in (66236-8 seq 1): NpcTrade 702 `[1, 6018|6017|6019, 1]`. INFERRED: live3 measured the 702 shape only for **key
  items** (2000347, 2000463), and the voucher is a normal bag Item, so the item id may arrive differently (e.g. with a container/slot). The
  front logs the raw 702 and accepts the voucher id anywhere in params[1..]; GC-9 checks it. RITEM0 is an **Item**, not an EventItem, so the
  trade row is `{itemId 6018, qty 1, container: bags}`. It goes in trade-multi.json / the hand-over table. The definition's
  `eventItemId: null` is filled with `itemId`, MEASURED from the decoded defines (E14).
- Rewards: `QuestCurrency(q)` adds seals on completion, in the same reward transaction as gil and items (QuestRewards / RunService.Quests.cs:234).
  The packets are 835 on 2000/gc plus the log line.

### 3.8 Supply CustomTalk 720971 (handler 0xB004B) - phase 3, `OF_GC_SUPPLY=1` (default off in trial)

E21 gives the shape. The client computes the list (GCSupply) and the reward (GCSupplyReward) from sheets, so the server must recompute.
GCSupplyDuty/Reward column meanings are OPEN (open-grand-company supply note).
- EventPlay scene 0. During it the NpcTrade 702 arrives (E15 shape).
- The return `[1, f1..f13]` → rules `gc-op supply {fields}` → accept only if the item matches a GCSupplyDuty row for this rank/class/level.
  Seals and exp come from GCSupplyDutyReward by the item's level (INFERRED column use; refuse if not derivable).
- Out of scope this round apart from the definition of the op. It is only needed as a seal income for promotions (§10).

---

## 4. Rules-host protocol additions (front ↔ host JSON lines, Program.cs dispatch next to `case "quest-op" or "shop-op" or "aetheryte-op":` :776)

```
front → host
{"type":"gc-sync"}                                                     // login / reconnect
{"type":"gc-op","op":"enlist","gc":2,"questId":66219,"via":"yield"|"complete","ctx":n}
{"type":"gc-op","op":"promote","via":"scene2"|"direct","npc":1002394,"ctx":n}
{"type":"gc-op","op":"buy","gc":2,"item":6018,"qty":1,"shop":1441794,"via":"return"|"yield"|"testaid","ctx":n}
{"type":"gc-op","op":"supply","fields":[...],"ctx":n}                 // phase 3
{"type":"gc-op","op":"grant-seals","gc":2,"amount":n}                  // TEST AID only (OF_QUEST_TEST_AID=1)

host → front
{"type":"gc-state","active":2,"rank":[0,1,0],"seals":[0,300,0]}       // answer to gc-sync, and unsolicited after any change
{"type":"gc-result","op":"...","accepted":true|false,"reason":null|"other-gc"|"max-rank"|"seals"|"quest-<id>-not-done"|"hunting-log-unserved"|"rank"|"bag-full"|"cost-not-in-sheet",
 "state":{...gc-state...},"changed":[{c:2000,s:2,item:21,qty:100},{c:0,s:5,item:6018,qty:1}],"ctx":n}
```

Also:
- `quest-sync` adds `"gc": gc-state` when `OF_GC=1`.
- The inventory snapshot `slots` includes (2000, gc) seal slots.
- `quest-result` for completions adds `currency:{item,count,applied}`.
- The host logs `GC enlist 2 rank 1 via yield (quest 66219)` and `GC promote 2: 4->5 cost 5000 basis current`, for live reading.

## 5. Quest-definition fields (playable.json records, generator `tools/story/build_msq.py` / definitions-e25d.json shape)

```json
"requirements": { ..., "grandCompany": 2, "grandCompanyRank": 0, "questLock": [66237, 66238], "questLockJoin": "any",
                  "evidence": "client-sheet" },
"rewards":      { ..., "currency": {"itemId": 21, "count": 300, "rule": "sheet"|"gc-of-quest"} },
"capabilities": [..., "grand-company"]
```

- Generator rule: `grand-company` is added when `Quest.GrandCompany != 0 || Quest.GrandCompanyRank != 0`, or when scene Lua calls
  `GrandCompanyAssignment` (66219-21). In the current lane records the gate is only a string in `gates` / `e27.gates`
  ("grand company requirement"), so the integrator maps that string to the token when copying a definition into playable.json.
- `QuestDef` gains `GrandCompany`, `GrandCompanyRank`, `QuestLock`, `QuestLockJoin`, `Currency` (`init`, default 0/empty, so records
  without the fields behave as today).
- The served sets: `"grand-company"` is added to both lists when `OF_GC=1`. These are event_flow.py:376 (a module-level set: add at import
  when the env is on) and ClientQuests.cs:105 (turn the static set into one built once from the env, as QuestHost.EventEnemiesEnabled reads
  it). tools/claude/check_capabilities.py learns the token.

## 6. State machine (one character)

```
NONE --(66219/20/21 scene 2 yield 0xE6, gc)--> MEMBER(gc, rank 1, seals 0)   [566; resume]
MEMBER --(66219-21 reward)--> seals += 300 (CurrencyReward)                    [835 2000/gc]
MEMBER --(GCShop buy voucher 200)--> seals -= 200, bag += 6017|6018|6019       [835 x2]
MEMBER --(66236-8 accept: gate GC == q.GC, no QuestLock)--> quest active
MEMBER(rank r) --(officer 晉升: CanPromote)--> rank r+1, seals -= cost(r)    [835, 566, scene 4 (+5/6/9/10 once)]
MEMBER(rank 7) --(66664-6 accept)-->  ... instance-duty ...  --> complete, seals += 1265 --> CanPromote(7->8) needs 66664-6 done
MEMBER(rank 8) --(66667-9 accept, prev 66664-6)--> ... instance-duty ... --> seals += 1366
```

Refusals never leave the client yielded or inside an event: every refused path ends with a resume or an EventFinish (§3.3 watchdog).

## 7. Variant switches (all read per call; every one is inert unless OF_GC=1)

| Switch | Default (Play-Trial) | Alternatives | Fork it covers | Evidence of default |
|---|---|---|---|---|
| `OF_GC` | `1` in Play-Trial.cmd, unset in Play-Original.cmd | `0`/unset = byte-identical today | master | – |
| `OF_GC_ENLIST` | `scene2` | `complete`, `report` | when/where the client runs GrandCompanyAssignment | INFERRED (E9) |
| `OF_GC_RESUME` | `one` ([1]) | `empty`, `gc` | resume params after yield 0xE6 | INFERRED (E7 + 00046 ret#39) |
| `OF_GC_INFO_RESEND` | `zone` | `login` | resend 566 on zone-in | INFERRED (E3) |
| `OF_GC_INFO_SIZE` | `8` | `4` | payload size | REFERENCE Kawari |
| `OF_GC_SEAL_SLOTS` | `1,2,3` | any list | seal slot per GC | MEASURED-static (E5) |
| `OF_GC_PROMOTE` | `scene` | `direct` | client RankUp window vs server-side promotion | MEASURED Lua (scene) / ADAPTED (direct) |
| `OF_GC_HUNTLOG` | `enforce` | `waive` (ADAPTED) | 討伐筆記 condition for ranks 5 and 9 | INFERRED (E11) |
| `OF_GC_PROMO_BASIS` | `current` | `target` | Column1 row of cost | INFERRED (REFERENCE web: 2000 for 1→2 = row 1) |
| `OF_GC_MENU_BASE` | `1` | `0` | officer menu index base | MEASURED Lua (scene 7 `ret#10 == 1`); wire pass-through INFERRED |
| `OF_GC_MENU_LOOP` | `1` | `0` | scene 3 back to menu | INFERRED |
| `OF_GC_QUESTLOCK` | `active-or-done` | `done` | QuestLockJoin 2 meaning | INFERRED |
| `OF_GC_QUEST_SEALS` | `quest` (seal of Quest.GrandCompany) | `active` | currency item when CurrencyReward 0 | INFERRED (E13) |
| `OF_GC_SHOP` | `1` | `0` | serve GCShop handler | – |
| `OF_GC_SHOP_SCENE` | `0` | `10` | window scene | INFERRED (GilShop analogy) |
| `OF_GC_SHOP_CARRIER` | `both` | `return`, `yield` | buy carrier | OPEN (E20) |
| `OF_GC_SUPPLY` | unset | `1` | supply duty 720971 | phase 3 |

All new names go into the unset list of work/e14/run-suites.sh (the shared list) and into Play-Trial.cmd's block of E28 switches, one line each.
Play-Original.cmd stays unchanged until a live session confirms.

## 8. Files to touch (implementer)

Front (work/original-client-run):
- `event_packets.py` `HANDLER_TYPE` (:13-17) gains `'GCShop': 0x16`. Today `handler_kind(0x160001)` returns `'type0x16'`, so the
  `GCShop` entry in SCENE_UNSAFE_KINDS never matches (type MEASURED, E20);
- new `gc_packets.py` (566 builder, seal 298/835 helpers);
- new `gc_flow.py` (GcOfficerFlow, GcShopFlow, the yield-0xE6 handler);
- `event_flow.py`:
  - `on_yield` (:882): route yield id 0xE6 on a quest handler to gc_flow **before** the `run` branch;
  - also `SceneRun.on_yield` callers: the scene-run path must forward 0xE6 to gc_flow instead of "ignored";
  - SUPPORTED_CAPABILITIES (:376);
  - SCENE_UNSAFE_KINDS (:77) keeps CustomTalk generally unsafe, but handlers 0xB0049 / 0x16000g are served when OF_GC=1;
- `inventory_flow.py` `capacity()` (:50) and login_batches (:98);
- `zone_c.py` login burst (566 after 483);
- `bridge_front.py`:
  - zone-in resend;
  - Talk 766 dispatch to the GC flows (the same place as store_bed :2226);
  - chat `gc buy` / `gc seals` under OF_QUEST_TEST_AID.

Host:
- new `src/Reimagined.Runs/GrandCompany.cs` (state + rules, reads both lane tables);
- `State.cs` (Career.ClientGrandCompany);
- `ClientQuests.cs`:
  - QuestDef fields and parsing;
  - AcceptBlock `grand-company` / `quest-lock`;
  - FrontServedCapabilities;
- `ClientInventory.cs` (2000 slots 1-3, AddItem 20-22, EquipContext.GrandCompany = Active);
- `RunService.Quests.cs` (currency reward);
- `src/Reimagined.OriginalFront/Program.cs` (`gc-sync`/`gc-op` cases, `quest-sync` gc field);
- rebuild with `sh work/original-front-build.sh`.

Data:
- apply open-grand-company FINAL then c5-sys-grand-company FINAL (data and tests only; not hooks F1/F2);
- playable.json / scenes: 66219-21 scene 2 placement (§3.4);
- trial or playable records for 66236/66237 (lanes gap-order-1, gap-unlock-1) and 66664/66666/66668 (gap-unlock-1), with the new
  requirement fields;
- 66238/66665/66667/66669 from definitions-e25d.json (generator output, no lane definition; regenerate with the same builder, fields from E13);
- no spawn source changes. If a later step touches spawns, run tools/job_audit/check_enemy_names.py.

## 9. Offline tests (ephemeral loopback ports, temp save dirs; never state/original-client or state/server-v31)

Front (`work/original-client-run/test_gc_flow.py`, picked up by run-suites `test_*.py`):
- T1 `grand_company_info(2, [0,1,0])` = `02 00 01 00 00000000` (8 B). With OF_GC_INFO_SIZE=4 → 4 B. All-zero state → no packet.
- T2 Yield 0xE6: build a 147 payload `{0x102AB (66219), scene 2, 0xE6, 1, [2]}`; feed `EventFlow.on_yield` with an open quest session at
  scene 2. Assert:
  - the rules message `gc-op enlist gc 2 via yield`;
  - on `gc-result accepted`, the packets are exactly [566, EventResume 399 {handler, 2, 0xE6, 1, [1]}], in this order;
  - with OF_GC_RESUME=empty → count 0;
  - refused → empty resume (count 0), no 566;
  - no answer within the watchdog → empty resume + note.
- T3 Login batch with state seals [0,300,0]: the 2000 batch holds 298 slot 0 (gil) and slot 2 item 21 qty 300, and the 103 count is 2.
  capacity(2000) = 4 only with OF_GC=1.
- T4 Officer flow: scene 0 [1] → scene 1; menu [2] (晉升, 1-based) → scene 2 (scene mode) / rules promote (direct mode); menu [3] → scene 3; [4]/[0] → EventFinish; with OF_GC_MENU_BASE=0 the same with [1]/[2]/[3]; scene 2 [1] + accepted → 835,
  566, EventPlay scene 4; scene 4 [2] → scene 6 once, a second time → EventFinish; [0]/Esc → EventFinish. Every path ends in EventFinish.
- T5 GC shop: a return `[1, idx(6018), 1]` → `gc-op buy item 6018`; accepted → 835 ×2 + reply; an unknown params list → probe note, no buy;
  OF_GC_SHOP=0 → the handler is finished at once (today's behaviour).
- T6 Switch-off identity: with OF_GC unset, a recorded login + 66219 accept produces byte-identical packets to HEAD (golden from the current
  tests).
- T7 66219-21 plan with OF_GC_ENLIST=scene2 = [0,1,2], complete → [0,1] + enlist at completion, report → [3,4,2].

Host (`src/Reimagined.Server.Checks` or the Runs tests used by run-suites):
- H1 Enlist / idempotent / other GC refused; rank 1; seals 0.
- H2 AddSeals clips at Column0 of the rank and at 200000; grant via AddItem(21, 300) lands in Seals[1].
- H3 Promotion: costs 2000/3000/... with basis current (target shifts by one); rank 7→8 refused until 66664 done for gc 1 (66665 for gc 2);
  rank 4→5 refused `hunting-log-unserved` under enforce, allowed under waive; rank 9 → `max-rank`.
- H4 AcceptBlock: 66236 with Active 0 → `grand-company`; Active 2 → null; Active 2 + 66237 completed → `quest-lock`; 66664 with gc 1 rank 6 → `grand-company`, rank 7 → null.
- H5 Reward: completing 66219 → seals +300 in gc 2; 66664 → +1265 in gc 1 (rule gc-of-quest).
- H6 Buy voucher: rank 1, 300 seals → OK (100 left, bag +6018); 150 seals → `seals`; wrong gc handler → refused.
- H7 Persistence: round-trip a career through SaveStore JSON with and without ClientGrandCompany (null → field absent; old save bytes unchanged).
- H8 Oracle: for ranks 1..9 and both bases, C# PromotionCost/SealCap equal gc_rules.py's (run the Python oracle on the same gc-table.json,
  compare JSON).
- Checkers: open-grand-company `check_open_grand_company.py` (OK 30) and c5 `test_e27_grand_company_wire.py` (OK 28). If the c5 adapter is
  not hooked, its test still passes standalone. Then the fast tier `sh work/e14/run-suites.sh work/e28/w-gc fast`.

## 10. The 9 quests: what this capability changes, and what still blocks each

| Quest | Name (TC Quest sheet, verbatim) | Definition source lane | GC part served by this spec | Still blocking after it |
|---|---|---|---|---|
| 66236 | 我的專屬陸行鳥（雙蛇黨） | gap-order-1 FINAL (`e27-gap-order-1/66236.json`, held) | GC 2 gate, QuestLock, voucher purchase (shop or TEST AID), seals | (a) chain: GC 2 needs 66219, whose prerequisite 66216 is still `quest-battle`-closed; (b) scene 4 `NameMyChocobo` (text prompt; carrier OPEN, likely a string yield 895/775/454, which is not traced); (c) reward 陸行鳥笛 6001 + QuestRewardOther 17 (open-chocobo: mount unlock ACS 903 known); (d) GC shop carrier OPEN (E20) |
| 66237 | 我的專屬陸行鳥（黑渦團） | gap-unlock-1 FINAL (`e27-gap-unlock-1/66237.json`, CLOSED) | same, GC 1 | same (prereq 66217 has no definition at all) + 3 order-dp scenes (live measurement) |
| 66238 | 我的專屬陸行鳥（不滅隊） | **none** (definitions-e25d.json generator record only; gap-order-3 lists it as open) | same, GC 3 | same as 66236 (prereq 66218) + needs a definition |
| 66664 | 來自北方的協助請求（黑渦團） | gap-unlock-1 FINAL | GC 1 rank ≥7 gate, +1265 seals, promotions 1→7 | `instance-duty` (CFC 13 山中戰線澤梅爾要塞; the finder is locked client-side, live3 defect 2); seal income for 27000 seals (only 300 from 66219-21 + supply/FATE/leve, none wired; the supply op is phase 3); rank 5 hunting-log condition (enforce → blocked; waive = ADAPTED) |
| 66665 | 來自北方的協助請求（雙蛇黨） | **none** (definitions-e25d.json; gap-unlock-2 spec only) | GC 2, same | same + definition |
| 66666 | 來自北方的協助請求（不滅隊） | gap-unlock-1 FINAL | GC 3, same | same |
| 66667 | 黃金谷掃蕩作戰（黑渦團） | **none** (definitions-e25d.json; gap-unlock-2 spec only) | GC 1 rank ≥8, prev 66664, +1366 seals, promotion 7→8 with quest 66664 | `instance-duty` (CFC 5 毒霧洞窟黃金谷) + definition + the above |
| 66668 | 黃金谷掃蕩作戰（雙蛇黨） | gap-unlock-1 FINAL | GC 2, same | same |
| 66669 | 黃金谷掃蕩作戰（不滅隊） | **none** (definitions-e25d.json) | GC 3, same | same + definition |

Not in the 9, but changed by this capability:
- **66219/66220/66221** (playable-untested today) start to enlist (scene 2). They now produce GC + 300 seals instead of nothing.
- GC gear starts to be equippable (EquipContext).
- 66640-2 (獄中鬥狼, GC 1/2/3) and 67063-5, 67099-101, 67925-7 also carry Quest.GrandCompany (gc-table gcGatedQuests); they get the same gate
  for free.

Counting:
- After this spec, **0** of the 9 become naturally playable.
- 66236-8 become finishable with `questgrant 66219` (TEST AID) + `gc buy` (TEST AID) once NameMyChocobo is served.
- 66664-9 also need `instance-duty`.

This is not a reason to skip the capability. It is the shared prerequisite of every residual above, and of the enlistment quests' own
scene 2. The work is ordered: (1) 566 + yield + state; (2) gate + rewards; (3) officer promotion; (4) shop; (5) supply.

## 11. Lines for work/e28/live-checklist.md (implementer appends; one per INFERRED client effect)

- GC-1 INFERRED: after login with a GC save, the character window shows the company and rank name (e.g. 二等牙兵). If blank: OF_GC_INFO_SIZE=4; if lost after a zone change: check the resend (OF_GC_INFO_RESEND=zone).
- GC-2 INFERRED: 66219 accept at 雙蛇黨人事負責人 plays scene 2 after the cutscene. Front log `yield 0xE6 gc 2` → 566 → resume → the GC rank screen (ScreenGC) and HowTo pages appear, then free movement. If stuck after the yield: OF_GC_RESUME=empty, then gc. If scene 2 is refused at the officer: OF_GC_ENLIST=report; last resort: complete.
- GC-3 INFERRED: the currency window shows 雙蛇黨軍票 300 after the 66219 reward (slot 2 of 2000). If it shows under another company: set OF_GC_SEAL_SLOTS.
- GC-4 INFERRED: with GC 2 the 66236 offer marker appears over 沃爾賽勒 (and not with GC 0). If the marker is missing with GC 2: record the client's Talk/CT lines at that NPC.
- GC-5 OPEN: talk to 雙蛇黨補給負責人: record which scene/window opens with OF_GC_SHOP_SCENE=0 (alt 10) and the exact packet sent when buying 雙蛇黨陸行鳥券 (`GCSHOP probe` lines). Switch OF_GC_SHOP_CARRIER=return|yield by what arrives.
- GC-6 INFERRED: officer menu 「晉升」 with rank 1 and ≥2000 seals: the rank-up window shows cost 2000 (basis current; if it shows 3000: OF_GC_PROMO_BASIS=target). Confirm → rank screen with the new rank. If the menu choice opens the wrong scene (e.g. 晉升 opens the explanation): OF_GC_MENU_BASE=0.
- GC-7 INFERRED: promotion 4→5 under OF_GC_PROMOTE=scene: the officer says the 討伐筆記 line (client-side refusal). The only way through today is OF_GC_PROMOTE=direct OF_GC_HUNTLOG=waive (ADAPTED).
- GC-9 INFERRED: 66236 seq 1 hand-over of 雙蛇黨陸行鳥券 at 辛格爾: record the raw op 702 params (live3 measured 702 only for key items). If the voucher id is not at params[1], the front's lenient match logs where it was; fix the trade row from that line.
- GC-8 INFERRED: GC gear (e.g. a 雙蛇黨 item) equips when GC 2 is active and is refused with another GC.

## 12. Open questions (none blocks starting the implementation)

- O1 The 566 size check at the forwarder (8 vs 4 bytes). O2 The resume param value after yield 0xE6. O3 The GC shop window scene and buy
  carrier. O4 What GrandCompanyRankUp sends, if anything, besides the scene 2 return. O5 The Monster Note state packet the client's
  promotion check reads (open-hunting-log). O6 The NameMyChocobo carrier (open-chocobo). O7 GCSupplyDuty/Reward column meanings.
  O8 Whether 0x5d1d74 (the PlayerState reset) runs on zone change (it decides whether OF_GC_INFO_RESEND=zone is needed).
