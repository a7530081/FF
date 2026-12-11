# Events lane: hook-up instructions (NOT applied)

Status: engineering check only. Nothing here was run against the original client, no socket was opened, no server was started. All paths are relative to the repo root `D:\Download\remake`.
Everything produced lives under `work/lane-events/`; nothing outside it was edited. Tiers: client-sheet = TC sheet read once (verified); REFERENCE = emulator source (Sapphire/Kawari, never "official"); INFERRED = deduced; `implementation_choice` = no source.
Details of the packets: `docs/original-client-event-packets.md`. First quests: `work/lane-events/FIRST-PLAYABLE.md`.

## 1. What this lane delivers

| Path under `work/lane-events/changed/` | Copy to (same path in repo) | Note |
|---|---|---|
| `data/original-client/npcs/<territory>.json` (22 files, 5.9 MB) | same | NPC/aetheryte/EObj placements, 22 ARR territories incl. 128 129 130 131 132 133 134 140 148 |
| `data/original-client/quests/playable.json`, `playable-blocked.json` | same | 13 playable quests (+ blocked list with reasons) |
| `work/original-client-run/event_flow.py` | same | pure functions on `event_packets.py` builders (no duplication) |
| `work/original-client-run/test_event_flow.py` | same | 33 checks |
| `work/original-client-run/test_event_hooks.py` | same | 18 checks, needs the patched `bridge_front.py` |
| `src/Reimagined.Runs/ClientQuests.cs` | new | catalog, log, rules (availability, accept, talk, kill credit, turn-in checks) |
| `src/Reimagined.Runs/RunService.Quests.cs` | new | atomic operations, rewards, aetheryte attune, shop buy/sell (partial class) |
| `src/Reimagined.Runs/ShopCatalog.cs` | new | GilShop lines + items.json sell prices |
| `src/Reimagined.Runs/State.cs` | REPLACES the live file | see section 2 |
| `src/Reimagined.OriginalFront/QuestHost.cs` | new | JSON adapter (contract in section 5) |
| `tests/Reimagined.Quests.Checks/` | new check project | 19 checks |
| `tools/` (generators and checks) | optional | `build_enpc_data.py`, `build_playable.py`, `check_events_data.py` (34 checks), `make_patches.py`, `build_run_checks.sh`, `build_full.sh`, `make_first_playable.py` |

The diffs are in `work/lane-events/patches/` (section 3), built from the live text; hashes of the texts they were built against are in `patches/base-hashes.sha256` and `patches/after-items/base-hashes.sha256`.

## 2. Existing file that was copied and edited (baseline hashes in `baseline.sha256`)

- `src/Reimagined.Runs/State.cs`: live sha256 `07fbca8c…` (unchanged since this lane started). The items lane ALSO replaces this file (it adds `Career.ClientInventory`). `changed/src/Reimagined.Runs/State.cs` (sha256 `6e84fa72…`) is the items-lane copy (`ee481e7d…`) plus ONE property, `Career.ClientQuests` of type `ClientQuestLog?` (nullable, omitted from JSON while null, so existing saves load and `state/server-v31/careers.json` is never touched). If State.cs changed since, add just these three lines after `ClientInventory` by hand:

```csharp
    /// <summary>Quest log, completed ids and attuned aetherytes of the original-client route (ClientQuests.cs). Null until first used.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientQuestLog? ClientQuests { get; set; }
```

No other existing file was modified in place. Reuse of existing state: `Career.RewardedQuestIds` is the paid marker (a quest the older StoryQuests path already paid is never paid again), `Career.Gil`, `Career.Progress`.

## 3. Hook points (diffs, NOT applied)

DEPENDENCY: `RunService.Quests.cs` uses `ItemRules()`, `InventoryOf()` and `ClientInventory` of the items lane (`work/lane-items`). Apply that lane FIRST. The `QuestHost` quest rewards and shop purchases return refusals (`items-unavailable`) if `AttachItems` was not called.

Apply order and files (all with `git apply --check <patch>` first; paths in the diffs are repo paths):

| Live file (hash built against) | Items lane applied? | Diff |
|---|---|---|
| `src/Reimagined.OriginalFront/Program.cs` (`58d7ceda…`) | no | `patches/Program.cs.patch` (does NOT compile alone: needs the items lane files) |
| same, after `work/lane-items/Program.cs.patch` (built against live + items lane patch = `3230e205…`) | yes | `patches/after-items/Program.cs.patch` |
| `work/original-client-run/bridge_front.py` (`ee49dc01…`) | no | `patches/bridge_front.py.patch` |
| same, after `work/lane-items/bridge_front.py.patch` | yes | `patches/after-items/bridge_front.py.patch` |
| `work/original-client-run/zone_c.py` (`06c3f4cd…`) | either | `patches/zone_c.py.patch` (note: `work/lane-items/zone_c.py.patch` no longer applies to the live zone_c.py, whose hash is now `06c3f4cd…`; that lane must rebuild its own) |

Verified (engineering): `git apply --check` + `git apply` of both lanes' patches in an isolated copy (`build/compose*`), and the whole `Reimagined.OriginalFront` project compiles with both lanes' files and the composed `Program.cs` (`tools/build_full.sh`, `build/full`). The .NET checks and the Python tests use the same files.

### 3.1 `Program.cs` (4 hunks)
1. Field after `private bool playerDown;`: `private QuestHost? questHost;`
2. In `Load()` right after `runs = new RunService(...)`: when `data/original-client/quests/playable.json` exists and `OF_NO_QUESTS` is not `1`, `runs.AttachQuests(QuestCatalog.Load(...), ShopCatalog.Load(shops.json, items.json))` and `questHost = new QuestHost(runs, Op, Say)`.
3. In `Handle()` before `case "command"`: `quest-sync` (Emit `questHost.Sync()`; when no quest data is attached it logs and answers an empty `quest-state`, so the front still spawns NPCs), `quest-op` / `shop-op` / `aetheryte-op` (Emit `questHost.Handle(m)`, or `QuestHost.NotAttached(m)` = `accepted:false, reason quests-not-attached`), `quest-grant` only when `OF_QUEST_TEST_AID=1`, and a `teleport` case that only logs (see gaps).
4. In `Diff()` after `foreach (var e in events) { Translate(e, snap); NoteStatusEvent(e); }`: for each `enemy-defeated`, find the corpse in `v.Monsters` and Emit every `questHost.OnEnemyDefeated(corpse.BNpcNameId, $"{slain}-{corpse.Generation}")` (a `quest-update` per changed quest; the same key never counts twice).

### 3.2 `bridge_front.py` (9 hunks)
- `import event_flow as evf` (guarded: without the file the front runs unchanged).
- `class _SpawnAlloc` before `class BridgeConn`: spawn index and entity id come from `BridgeConn.free` / `next_id`, the pools the rules actors use.
- `BridgeConn.__init__`: `self.evflow = None; self.evmirror = None`.
- `after_spawn`: after `self.link.send(type='sync')` call `self._events_start()` (sends `quest-sync`).
- `on_client_ipc`: right after `super().on_client_ipc(op, p)` call `self._events_client(op, p)` (EventFlow.on_client decodes 766, the 710/147 families, the 119 teleport trigger; everything else returns None).
- chat test aid: `questgrant <ids>` (only when `OF_QUEST_TEST_AID=1`) sends `quest-grant`.
- new methods `_events_on/_start/_build/_spawn/_apply/_client/_rules/_reset` before `command()`; new `r_quest_state`, `r_quest_result`, `r_quest_update`, `r_shop_result`, `r_aetheryte_result` before `r_unknown` (`Link._reader` already dispatches `r_<type>` through `BridgeConn.on_rules`).
- `zone_change`: `self._events_reset()` (the actors are deleted there; the next `after_spawn` builds a new flow).

Order after login: `quest-sync` -> rules answers `quest-state` -> front sends 398 (active list), 503 (complete mask), 820 (tracker) -> NPC spawn batch (budget 60, nearest first) -> Talk 766 -> EventStart 721 / EventPlay / EventFinish 177. After every `quest-result` / `quest-update` the spawn batch runs again so quest-gated NPCs that became visible appear (the budget caps the NPCs of the connection, it is not per call; NPCs that should disappear are NOT despawned: gap). After a completed quest the front sends `quest-sync` again so its level and log mirror are fresh (the answer resends 398/503/820).

### 3.3 `zone_c.py` (1 hunk)
Adds the event opcodes to `CLIENT_HANDLED` (silences the "UNHANDLED" log; routing is done in `bridge_front.on_client_ipc`).

## 4. Env flags (all optional)

| Flag | Default | Effect |
|---|---|---|
| `OF_EVENTS=0` | on | the front sends/handles nothing of this lane |
| `OF_NO_QUESTS=1` | off | rules host does not attach quests/shops |
| `OF_NPC_SPAWN=0` | on | no NPC spawn batch (flows still run for client-placed NPCs, U1) |
| `OF_NPC_BUDGET` | 60 | max NpcSpawn per batch (spawn indices are shared with monsters/allies; >= 100 may not render) |
| `OF_NPC_RADIUS` | none | metres around the player; nearest first |
| `OF_NPC_SUPPRESS_BASE` | none | comma list of ENpcBase ids to skip (ones the client already shows itself) |
| `OF_NPC_AETHERYTE=1` / `OF_NPC_EOBJ=1` | off | also spawn aetherytes / quest EObjs (the live round showed the client places the aetheryte itself, U1) |
| `OF_NPC_DECOR=1` | off | also spawn `decor` placements (festival-like standing NPCs) |
| `OF_ENPC_EVENTID=1` | off | put the primary handler id into the spawn packet's event id field (U2) |
| `OF_SHOP_REPLY=resume` | `play` | answer a shop request with the resume family instead of a new EventPlay (U3) |
| `OF_QUEST_TEST_AID=1` | off | enables `quest-grant` (chat `questgrant 65881`) to mark quests completed without rewards; TEST AID, never part of acceptance play |

## 5. JSON message contract (one JSON object per line over the existing loopback link)

front -> rules:
- `{"type":"quest-sync"}` -> `{"type":"quest-state","active":[entry],"completed":[ids],"attuned":[ids],"level":n,"job":"THM","jobId":7}`
- `{"type":"quest-op","ctx":n,"op":"accept|talk|complete","questId":n,"npc":n,"choice":n}` -> `{"type":"quest-result","ctx":n,"op","questId","accepted","reason","slot","entry","cleared","completeFlag","reward":{"exp","gil","items":[{item,qty}],"loot":<inv-loot message, source "quest">}}`
- `{"type":"shop-op","ctx":n,"op":"buy|sell","shopId":n,"index":n,"qty":n,"via":"return|yield"}` -> `{"type":"shop-result","ctx","op","accepted","reason","shopId","item","qty","total","changed":[slot],"gil"}`
- `{"type":"aetheryte-op","ctx":n,"op":"attune","id":n}` -> `{"type":"aetheryte-result","ctx","accepted","reason","newlyAttuned","id"}`
- `{"type":"teleport","aetheryte":n,"ticket":bool,"territory":n|null}` -> (no answer; only logged, gap G6)
- `{"type":"quest-grant","quests":[ids]}` (test aid) -> `quest-state`

rules -> front, unsolicited: `{"type":"quest-update","entry":entry}` after an `enemy-defeated` moved a counter.
`entry` = `{"slot","quest","seq","flags","acceptJob","vars":[6 bytes],"counters":{"UI8AL":n,...}}`. `slot` object = `{c,s,item,qty,hq,cond,primary}` (same as the items lane). Every refusal is `accepted:false` with a `reason` (`internal-error` for any non-rules exception, `quests-not-attached`, `wrong-npc`, `already-active`, `already-completed`, `level`, `prerequisite`, `class`, `quest-log-full`, `not-ready`, `not-active`, `bad-reward-choice`, `reward-bag-full`, `not-enough-gil`, `bag-full`, `bad-index`, `bad-quantity`, `empty-slot`, `no-sell-price`, `untradable`, `unresolved-price`, `unknown-quest`, `unknown-shop`, `career-change-during-run`, ...), never an unanswered request. Packet order of a quest answer: 718 (entry), for completion 718 clear, 419, reward packets (835 per slot, 750/751 lines), 820, then 177.
Samples are produced by `tests/Reimagined.Quests.Checks` (`host_json_contract...`).

## 6. Rules summary (what the .NET side does)

- Availability: level >= quest level of the SELECTED job's track, previous quests (`all`/`any`), start-class variant must match `Career.OriginalClass`, "咒術士" category quests only for THM/BLM, at most 30 active (the client's QuestWork), issuer NPC must match. Variants of one quest satisfy each other's prerequisite (alias list, `implementation_choice` IC-QUEST-ALIAS: 65880 join variant <-> 65881 start variant).
- Counters: 4-bit nibbles named `UI8AL..UI8FH`, packed low nibble first into the six bytes (REFERENCE Sapphire `QuestData.b`; consistent with TC Lua counter maximum 3). An unmapped name is an error. Kill credit: every defeat counts (IC-Q-KILL-1), capped at the step quantity; when every target of the step is full the sequence advances and the counters reset.
- Turn-in is all-or-nothing: rewards (gil, fixed items, the chosen optional item: `choice` is a 0-based index OR the item id, both accepted, IC-Q-CHOICE-1) are applied to a copy of the inventory; a full bag refuses with `reward-bag-full` and nothing changes. Experience is `ToNext(level) x ExpFactor / 1000` to the selected job's track (IC-QEXP-1, `implementation_choice`; the sheet only has `ExpFactor`).
- Shop: buy index = position in the shop's GilShopItem list (INFERRED), price per unit from `shops.json`; sell index = bag container x 35 + slot (INFERRED, U6), unit price from `items.json` `sell` (client-sheet); 39 shop lines have no resolved price and are refused. `questGate` of 60 shops is NOT enforced (IC-SHOP-GATE-1).
- Quest, shop and attune changes are allowed on a field visit and refused (`career-change-during-run`) during a dungeon run, like the other client-route operations. Duplicates are prevented by state, not by operation receipts: the host mints a fresh operation id per call, so the save store's receipts do not dedupe repeats. What protects a repeat is the rules state (`already-active`, `already-completed`, `not-active`), `Career.RewardedQuestIds` for rewards, and the in-memory kill key per defeat (lost on a host restart; a repeated key after a restart could count once more).

## 7. Gaps and open questions (nothing below was verified in the client)

- U1 client-placed ENpcs: the live round showed the aetheryte and one NPC from the client itself; which ENpcs the client places on its own is unknown. Talk to those arrives as target base id, type 1, which `NpcTable.resolve_target` also accepts. Use `OF_NPC_SUPPRESS_BASE` for duplicates.
- U2 kind 3 (EventNpc) spawn acceptance, and whether the spawn packet's event id field is needed (`OF_ENPC_EVENTID`).
- U3 shop buy/sell carrier (yield vs return family, and whether the reply is an EventPlay or a resume); U4 EventFinish result byte (1 used); U5 shop scene sequence (0 then 10); U6 sell index meaning.
- The offer scene is assumed to return `[1]` for "accept" and the reward scene `[1, choiceIndex]`; both INFERRED from the sheet structure, unmeasured.
- Quest-gated NPC visibility (`spawn.policy quest-gated`) is an `implementation_choice`: layer-set ids are not interpreted. 66130 (the opening quest) has its NPCs only in territory 182 (opening layer) and cannot be placed in Ul'dah.
- Quest battles and cutscenes are not supported (no flow); `FIRST-PLAYABLE.md` lists the blocked quests and why. Scene mappings marked "inferred" there come from speaker-join matching only (65881 seq 1 talk scene 3, 69388 seq 1 talk scene 2).
- G6 teleport: `aetheryte-op attune` and the menu work in the flow; the rules side has no travel command, so `teleport` is only logged. Aetheryte attunement is stored (`ClientQuestLog.Attuned`) and shown to the flow, but the client-side attunement list packet (ACS 509 / teleport list) is REFERENCE only.
- Exp amount of quests, kill-credit policy, reward-choice index base, alias list, `questGate` enforcement and the 60-NPC budget are `implementation_choice`.
- Many Limsa/Gridania standing NPCs depend on the derived resident-layer rule (`QST_ENPC01` style layers treated as resident); Ul'dah is the checked case.
- NPCs that should vanish after a quest changes are not despawned; no quest-gated NPC is despawned when its quest is done.
- AI companions have no quest log (human character only); recruit/disband is unaffected.
- G7 the quest packets 398/503/820 are sent right after PlayerSpawn (when the rules answer arrives), not inside the login burst; whether the client accepts them that late is unmeasured. The front has no timeout for a rules answer that never comes (the host now answers every request, but a dead link leaves the event open until the zone changes).
- G8 the front's level mirror refreshes on `quest-state`; after a completed quest it asks again, but a level-up from kills between quests is only seen at the next `quest-state`.
- `state/server-v31/careers.json` was not touched.

## 8. Verification state (engineering checks only)

- `tools/check_events_data.py`: 34 checks (names equal the TC sheets, structure, customize/gear packing against `appearance-tc.json`, quest names and kill targets, placement of issuers/receivers).
- `test_event_flow.py`: 33 checks (variable packing, login packets, spawn batches, accept/decline/refusal/progress/kill/turn-in, shop buy/sell/resume/bad request, aetheryte, repeat talk, `release_all`, the 721/177 pairing invariant, wire-byte decode, plan sanity of the 13 quests).
- `test_event_hooks.py`: 18 checks (patched `bridge_front.py`, fake connection and link, no sockets; scratch data under `build/tmp`, removed at exit).
- `tests/Reimagined.Quests.Checks`: 19 checks, run by `tools/build_run_checks.sh` in an isolated copy under `build/` (live Runs + items lane files + this lane's files).
- Whole OriginalFront project compiles with both lanes' files (`tools/build_full.sh`).
- No client, no sockets, no live behaviour. Do not read these as acceptance.

## 9. 老闆實機驗收清單（需先套用 items lane 與本 lane 的修改，並把 data 檔複製進 `data/original-client/`）

1. 在城裡看到 NPC：登入烏爾達哈（territory 130）後，廣場上出現衛兵、商人、居民等 NPC（名稱為繁中原名）；水晶（以太之光）仍由用戶端自己顯示，不重複。若出現重複 NPC，用 `OF_NPC_SUPPRESS_BASE` 排除。
2. 對話：走近 NPC 按確認，會出現對話視窗並正常結束，操作沒有被卡住；沒有任務的路人說預設對話。
3. 接任務：對「雅雅凱」（咒術士起始任務 65881「瀕臨深淵的咒術士」的發布者）對話，出現任務內容，按接受後任務日誌多一筆，畫面上出現任務進度。
4. 對話／打怪更新日誌：接任務後先與「可可比格」對話（第 1 步，必須先做），日誌推進後再去擊倒星點栗鼠、大黃蜂、猛烈鼩鼱各 3 隻（計數器隨擊倒更新；對話前擊倒的怪不計），完成後順序推進到回報。
5. 交任務拿獎勵：回到「可可布奇」交付，出現獎勵畫面，確認後任務自日誌消失、背包出現獎勵道具（4728 x5、2219 x1）與經驗值，同一任務不會重複領取。
6. 買東西：對有 GilShop 的商人對話（例如烏爾達哈的商店 NPC），開啟商店視窗，買一件道具：金幣扣除、背包增加並顯示系統訊息；錢不夠時被拒絕、視窗不會卡住。（賣出同理，但賣出索引為推定。）

以上全部為工程檢查設計，尚未經實機驗收；請逐項記錄實際畫面結果，特別是 U1 到 U6 的未知項。

## 10. Rebuilding the diffs

The other agent keeps editing the live tree (Program.cs changed twice while this lane ran). `tools/rebuild_patches.sh` rebuilds all diffs from the current live text (every anchor must occur exactly once), re-verifies them with `git apply --check` in isolated copies, and `tools/build_full.sh` recompiles the whole OriginalFront project with both lanes. Hashes at the last build: Program.cs `58d7ceda…`, bridge_front.py `ee49dc01…`, zone_c.py `06c3f4cd…`, State.cs `07fbca8c…`.
