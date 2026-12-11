# Items lane: hook-up instructions (NOT applied)

Status: engineering check only. Nothing here was run against the original client. All paths are relative to the repo root `D:\Download\remake`.
Everything produced lives under `work/lane-items/`. Nothing outside it was edited. Items marked `implementation_choice` have no verified source.

## 1. Files to copy into the live tree (all new except State.cs)

| From `work/lane-items/changed/` | To (same path in repo) |
|---|---|
| `src/Reimagined.Runs/ItemCatalog.cs` | new |
| `src/Reimagined.Runs/ClientInventory.cs` | new |
| `src/Reimagined.Runs/StarterGear.cs` | new |
| `src/Reimagined.Runs/RunService.Items.cs` | new (partial class RunService) |
| `src/Reimagined.Runs/State.cs` | REPLACES the live file; only change is one `Career.ClientInventory` property after `Gil` (see baseline hashes). If State.cs changed since, apply that single property by hand instead. |
| `src/Reimagined.OriginalFront/InventoryHost.cs` | new |
| `tests/Reimagined.Items.Checks/` | new test project (53 checks); add it to the solution/test runner |
| `work/original-client-run/inventory_flow.py` | new |
| `work/original-client-run/test_inventory_flow.py` | new (49 checks) |
| `work/original-client-run/test_inventory_hooks.py` | new (13 checks, needs the patched bridge_front.py) |

Baseline hashes of the originals are in `work/lane-items/baseline.sha256`. Note: zone_c.py was edited by another agent while this lane ran; the recorded hash is the live one at patch-build time (`33b82d7da29d...`), so `zone_c.py.patch` applies to that text. Re-run `python build/make_py_patches.py` (reads the live files read-only, asserts each anchor occurs exactly once) if they change again.

Apply: `git apply --check work/lane-items/Program.cs.patch` etc. (paths in the diffs are `a/<repo path>`; the two python patches use `a/work/original-client-run/...`).

## 2. Rules host: src/Reimagined.OriginalFront/Program.cs (`Program.cs.patch`)

1. Field: `private InventoryHost? inventory;` next to `private bool playerDown;`.
2. `Load()`, right after `runs = new RunService(...)`: `ItemCatalog.Load(<data/original-client/items/items.json>)`, then `runs.AttachItems(itemData, StarterData.Load(project), OF_NO_LOOT=="1" ? null : LootTable.Load(<loot.json>, itemData), testKit: OF_INV_TEST_KIT=="1")`, then `inventory = new InventoryHost(runs, Op, Say)`.
3. `Handle()` switch, before `case "command"`: `case "inv-sync": Emit(inventory.Sync())` and `case "inv-op": Emit(inventory.Operate(m))`.
4. `RunCommand`, before `case "recruit"`: commands starting `grant ` or `gil ` call `inventory.TestGrant(text)` (test aid; `grant <itemId> [qty]`, `gil <delta>`), and Emit a non-null result.
5. `Diff()`, after `foreach (var e in events) { Translate(e, snap); NoteStatusEvent(e); }`: for each `e.Kind == "enemy-defeated"` find the corpse in `v.Monsters` and Emit `inventory.OnEnemyDefeated(corpse.BNpcNameId, $"{slain}-{corpse.Generation}")` (null means no drop; same kill key never pays twice).

Env flags: `OF_INV_TEST_KIT=1` puts level-1 test gear (IC-GEAR-1, implementation_choice) in the armoury for the equip walk-through; `OF_NO_LOOT=1` disables monster loot.

JSON contract (rules host to Python front; one JSON per line, all numeric ids are ints, model words are decimal strings):
- request `{"type":"inv-sync"}` answered by `{"type":"inv","slots":[{c,s,item,qty,hq,cond,primary}],"gil":n,"itemLevel":n,"equipped":[{slot,item,main,sub,hq}],"job":"THM","level":n}`.
- request `{"type":"inv-op","ctx":<client ctx>,"op":"move|exchange|split|merge|discard","srcC","srcS","srcQ","srcItem","dstC","dstS","dstQ","dstItem"}` answered by `{"type":"inv-result","ctx","op","accepted","reason","changed":[slot],"truth":[slot],"equippedChanged","itemLevel","equipped","job","level","gil"}`. Refused: `changed` empty and `truth` holds the server truth of the touched slots. `primary:false` slots are side effects (displaced items).
- unsolicited `{"type":"inv-loot","source":"kill|grant|gil","bnpcName","accepted","reason","drops":[{item,qty}],"changed":[slot],"itemLevel","gil"}`.
Sample messages written by the checks: `work/lane-items/build/tmp/contract/*.json`.

## 3. Python front: work/original-client-run/bridge_front.py (`bridge_front.py.patch`)

Where the 355 request is parsed: `BridgeConn.on_client_ipc` already dispatches by opcode; add `elif op == ip.OP_INVENTORY_MODIFY: self._on_inventory_modify(p)` after the `'recruit'...'goto '` command branch. `_on_inventory_modify` decodes with `ip.decode_item_operation`, handles kind 0x167 (container request: ContainerInfo batch, no ack), builds the message with `flow.rules_message(op)`, parks the op in `self.inv_pending[ctx]`, and sends `inv-op` via `self.link.send(**msg)`. No mirror, unmodelled kind or no link: `flow.reply_without_rules` acks locally so the client slot never stays locked.
What comes back: `Link._reader` already dispatches `r_<type>` through `BridgeConn.on_rules`: `r_inv_result` pops the parked op, applies the change to `InventoryMirror`, and sends `flow.reply_to_result` (835 per changed slot, 596 plus 464 for discard under a fresh server ctx from `CtxAllocator`, 836 type 7 ack, ModelEquip 420 and ACS 521 when `equippedChanged`). `r_inv_loot` sends 835 plus SystemLogMessage 750/751. `r_inv` replaces the mirror.
Other hunks: import `inventory_flow`/`inventory_packets`; `Link.inventory`, `Link.inv_ev`, `Link.request_inventory(timeout)`; a `_reader` branch for `inv` (never forwarded to a zone connection); `start_link` and `select_character` call `LINK.request_inventory()`; `BridgeConn.__init__` adds `inv_pending/inv_mirror/inv_alloc`; `after_spawn` sends the real item level (ACS 521).

## 4. Python front: work/original-client-run/zone_c.py (`zone_c.py.patch`)

- `ZoneConn.burst_a`: when `bridge` is on and the link answers `request_inventory(10)`, send `flow.login_batches(inv, CONTAINERS)` (416 / 103 / 298) instead of the 23 empty ContainerInfo and call `self.e3.set_inventory(inv)`. Otherwise the old empty containers go out unchanged (fallback).
- `ZoneServer.select`: after `bf.select_character(...)`, override `z['gear_main']`, `z['gear_off']`, `z['gear_list']` from `flow.spawn_models(LINK.inventory['equipped'])` so the spawn wears the inventory.

## 5. Not done on purpose

- Synthetic starter ids (`starter.cnj.cane`, `starter.mrd.axe`, `starter.thm.staff`) are NOT renamed in data/jobs: `tests/Reimagined.Runs.Checks` asserts `starter.mrd.axe` and `SelectCharacter` looks the id up in encounters.Equipment. The inventory side already uses the real rows (CNJ 1995, MRD 1749, THM 2055) through `LegacyItemIds`. Renaming the data is a separate change that must update that check.
- `state/server-v31/careers.json` untouched. `Career.ClientInventory` is created lazily on first use (migrating Career.Equipment/OwnedEquipment/Inventory once).

## 6. Implementation choices and gaps (no verified source)

implementation_choice: armoury capacity 25 per container; equipment goes to its armoury first, then bags; displaced items go to source slot, armoury, bag; equipping into a slot blocked by an equipped item is refused; item level = average of 12 gear slots, two-hander counted twice; sub weapon model = off-hand ModelMain else main hand ModelSub; HQ encoded as item id + 1,000,000 with flag 1 (inferred); loot rule IC-DROP-1 (at most 1 equipment and 2 drops, deterministic seed, qty 1; chances absent from every source); test kit IC-GEAR-1; equip-touching ops refused during a non-field run ("career-change-during-run").
Gaps: per-race starter outfit is only Body/Hands/Legs/Feet from charamake-tc.json; opening rings 4423-4426 are an opening choice; ROG has no starter weapon; no starting gil source; gender `restrict` values 4/5 not mapped (not validated); 355 split quantity field (src vs dst qty) unknown, code takes DstQty else SrcQty; ItemInfo crafter, spiritbond, glamour, materia, stain not filled; PlayerStats 337 from gear not computed; weapon or soul crystal of another class is refused, job change is never an equip effect; quest-reward items are only migrated once, no ongoing reward-to-bag path; `FieldWorld.Reward` still awards synthetic loot into Career.Inventory (separate store, no double award); loot relations are community Global data.

## 7. Verification state (engineering checks only)

.NET Items.Checks 53/53 (run by `work/lane-items/run-checks.sh` in an isolated copy under `build/`), `test_inventory_flow.py` 49/49, `test_inventory_hooks.py` 13/13 (patched copy, fake conn and link, no sockets). The Program.cs hunk compiles in the build copy. No client, no sockets, no live behaviour.

## 8. 老闆實機驗收清單（8 步，需先套用以上修改；設 OF_INV_TEST_KIT=1 可在武具庫看到測試裝備）

1. 開背包：登入後按背包（預設 I），四個背包分頁與格數正確顯示，client 不當機。
2. 看到起始裝備：角色身上穿著該職業真實起始武器與種族起始衣物（CNJ 1995、MRD 1749、THM 2055），裝備欄與外觀一致，道具名稱為繁中原名。
3. 移動物品：在背包內把一件物品拖到空格，再拖到另一堆同物品（合併）、分割堆疊，重新整理後位置不變；拖到已占用格為交換。
4. 從武具庫裝備：開啟武具庫，把測試裝備拖到裝備欄（等級不足或職業不符應被拒絕並還原）；外觀、道具等級（ACS 521）隨之更新；雙手武器會把副手擠回武具庫。
5. 卸下裝備：把裝備欄的物品拖回背包或武具庫，外觀即時還原，格子沒有卡住。
6. 丟棄：把背包物品丟棄，物品消失且不當機；試丟已裝備或不可丟棄的物品應被拒絕。
7. 怪物掉落：擊倒有掉落表的怪物，背包出現物品並顯示系統訊息（750/751）；同一隻怪不重複給；沒有掉落表的怪物什麼都不給。可用 `grant <id> [數量]`、`gil <數量>` 輔助。
8. 重新登入保存：登出再登入（或重啟伺服器後登入），背包、裝備欄、金幣、武具庫內容與離線前完全一致。

以上全部為工程檢查設計，尚未經實機驗收；請逐項記錄實際畫面結果。
