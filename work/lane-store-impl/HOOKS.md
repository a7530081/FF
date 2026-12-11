# 水晶商城 (adapted store, 改編): hooks, copy list, switches and live measurements

Lane: work/lane-store-impl (2026-12-08). Status: engineering checks only. Nothing here has run in the client or been played by the owner.
Labels: MS = TC exe static; SHEET = TC sheet value; REF = Kawari (never official); INF = inferred; IC = implementation_choice.

> **DELTA 2026-12-08b (商城 page, owner decision 「盡量在遊戲內處理購買 但不是透過npc」): see section 8.** Sections 0–7 are unchanged and
> still apply. Section 8 adds new files only, plus two edit groups (tools/hooks_page.py). These are anchored on the bridge_front.py and
> launch_mem.py of the real tree as they are now. Everything is behind the new switch OF_STORE_PAGE (default OFF).
>
> **DELTA 2026-12-08c (商城 web front): see section 9.** Section 8 is merged in the real tree. Section 9 adds new files plus tools/hooks_web.py,
> which is anchored on the merged section-8 text. Everything is behind OF_STORE_WEB (default OFF).
>
> **DELTA 2026-12-08d (商城 in-game overlay, owner 「我可以同意去做 但前提是適配能更好」): see section 10.** Sections 8 and 9 are merged in the
> real tree. Section 10 adds new files, replaces store_web.py and store-web-src/ (superset; section-9 tests still pass), and adds
> tools/hooks_overlay.py (one bridge line, one launcher block line). Everything is behind OF_STORE_OVERLAY (default OFF).
>
> **DELTA 2026-12-08e (our own embedded host, owner 「那是不是應該要有一個自己的內嵌頁面比較妥？」): see section 11.** Section 10 is merged. Section 11
> makes our own WebView2 window (store-host.exe) the primary overlay; the section-10 Edge window becomes the first fallback, the browser tab
> the second. No edit to existing front/launcher files; new files, replaced store_overlay.py / store_web.py / store-web-src/, one local build.

## Merge status (re-checked 2026-12-08, late)

The tree owner already merged an EARLIER drop into the real tree:
- the C# files, tests/Reimagined.Store.Checks and data/original-client/store/;
- the State.cs, Program.cs and DutyHost.cs hooks.

The Python front (store_flow.py and the bridge_front / zone_c / launch_mem hooks) is not merged yet.

The drop has changed since then, so re-copy every file in section 2. All of these now differ from the merged copies: ClientStore.cs, RunService.Store.cs, StoreHost.cs, the checks, catalogue.json and unlock-items.json.

The only edit still needed in an existing C# file is the one-line delta in Program.cs (section 1.2 item 3): `OnDutyClear(..., first, key)` → `OnDutyClear(..., d.Cfc, key)`. The new StoreHost will not compile against the old line. `tools/hooks.py` is idempotent: it skips edits that are already present and applies only that delta.

Changes since the merged drop:
- **Held items.** 87 items (hairstyle 15, orchestrion 72) are listed but held, because neither has a usage path yet. Every sold item must function, so `Buy` refuses them and takes nothing. 616 items are on sale.
- **Outfit EquipRestriction is enforced.** It uses SHEET EquipRaceCategory, and gender 0 = male / 1 = female as in StarterGear. A single piece the character cannot wear is refused; inside a set it is skipped.
- **Kill and duty awards.** They now use persisted counters (`ClientStoreState.KillRolls` / `DutyClears`), and first clear uses `ClearedDuties`. The old keys (`placement-generation` and `cfc-instance`) restart every session, so a second session would have been refused as `duplicate-key`. A check now covers two sessions on one save.
- **UnlockLink log parameters.** These now come from SHEET Emote col 23 (UnlockLink). Example: 演技教材・神典石 sends LogMessage 11130 「」「」 with [191 神典石, 295 玩神典石].
- **Refusal row.** Refusals for not for sale, held, or cannot wear send LogMessage 4523 (IC: the closest TC row), so the owner sees a line instead of silence.
- **Store messages** carry `itemLevel: null`, so the front mirror keeps its item level.

## 0. What exists and how it was checked

| Part | Files (drop/ mirrors the final paths) | Engineering check |
|---|---|---|
| Catalogue | drop/data/original-client/store/catalogue.json, catalogue-by-category.md (tools/build_catalogue.py) | 703 listed: 616 on sale, 87 held. 214 sets, 1054 excluded, 0 problems |
| Unlock table (every TC unlock item, sold or not) | drop/data/original-client/store/unlock-items.json | 1923 items, 0 out of the client range; plus glassesRowStyle (480 Glasses rows) |
| Currency rule (IC) | drop/data/original-client/store/currency-rule.json; ClientStore.cs StoreCurrency | rate, idempotence and pace checks |
| Rules | drop/src/Reimagined.Runs/ClientStore.cs, RunService.Store.cs | tests/Reimagined.Store.Checks 23/23 (run with REIMAGINED_STORE_DATA=drop catalogue until the data is re-copied) |
| Host adapter | drop/src/Reimagined.OriginalFront/StoreHost.cs | compiled into the checks; message shapes checked |
| Front flow | drop/work/original-client-run/store_flow.py | test_store_flow.py 60/60 |
| Front hooks | tools/hooks_front.py applied to a copy | test_store_hooks.py 26/26; 12 existing front tests give identical results before and after the hooks |
| C# hooks | tools/hooks.py STATE_CS, hooks_program.py applied to a copy | The hooked Reimagined.OriginalFront builds with 0 warnings. One exception: in the build copy, a foreign in-progress error in Reimagined.Server/PlayerStatPipeline.cs:108 (duplicate local `k`) was renamed to compile; it is not ours, and the real file was not touched. Existing Items checks pass 56/56 on the hooked Runs. |

Reproduce, without touching the real tree:

```
python -B work/lane-store-impl/tools/build_catalogue.py
python -B work/lane-store-impl/tools/make_build.py --front
# then build/run build/tests/Reimagined.Store.Checks and build/src/Reimagined.OriginalFront
python -B work/lane-store-impl/tools/check_front_hooks.py
```

Build with work/engine_route/dotnet and the environment variables used by the other lanes.

## 1. Exact edits to existing files

Every edit is an (anchor, replacement) pair in tools/hooks.py, tools/hooks_program.py and tools/hooks_front.py. Each anchor must occur exactly once. `apply_file` keeps CRLF and BOM, and refuses on drift. To apply them: `python -B work/lane-store-impl/tools/hooks.py --apply <repo>` for the C# files. For the Python files, use the same `apply_file` call with `hooks_front.BRIDGE_PY`, `ZONE_C_PY` and `LAUNCH_MEM_PY`.

### 1.1 src/Reimagined.Runs/State.cs (Career)
After `public ClientQuestLog? ClientQuests { get; set; }`, add the following. It is null until first used, so existing saves are unchanged.
```csharp
[JsonIgnore(Condition = WhenWritingNull)] public ClientStoreState? ClientStore { get; set; }
```

### 1.2 src/Reimagined.OriginalFront/Program.cs
1. Add the field `private StoreHost? storeHost;` next to `travelHost`.
2. Start-up, after `inventory = new InventoryHost(runs, Op, Say);`: when `OF_STORE=1` and `data/original-client/store/catalogue.json` exists, run `runs.AttachStore(StoreCatalog.Load(...))` and `storeHost = new StoreHost(runs, Op, Say)`.
3. After `dutyHost = new DutyHost(...)`: when `OF_STORE_CURRENCY=1`, set `dutyHost.StoreClear` to call `storeHost.OnDutyClear(null, TotalPlayers, LevelSync or LevelRequired, d.Cfc, key)` and Emit the result. MERGED with `first` in place of `d.Cfc`: change that argument (the delta).
4. Message switch: add `case "store-sync" or "store-op"`. It calls `storeHost.Handle(m)`. When the store is off, the answer is refused with "store-disabled".
5. `case "item-use"`: first run `storeHost?.ItemUse(m)`. If that returns null (not an unlock item), the existing potion/food `ItemUse` continues.
6. After the kill loot loop: when `OF_STORE_CURRENCY=1`, call `storeHost.OnEnemyDefeated(level, 1, "<slain>-<generation>")` and Emit the result. The result is an inv-loot message, which the existing `r_inv_loot` handles. The key only de-duplicates within a session; the roll seed is the persisted counter.

These hooks were compiled but have NEVER been executed: no host run, no client.

### 1.3 src/Reimagined.OriginalFront/DutyHost.cs
1. Add the property `public Action<DutyDef, bool, string>? StoreClear`.
2. In `boss-down`, after `var first = Cleared.Add(...)`, add `StoreClear?.Invoke(s.Duty, first, $"{Cfc}-{Instance}")`.

### 1.4 work/original-client-run/bridge_front.py

| # | Edit |
|---|---|
| 1 | Guarded `import store_flow as stf`. |
| 2–4 | `Link.store` / `store_ev`, `Link.request_store()`, and a reader branch for `store-state`. |
| 5 | `on_client_ipc` calls `self._store_client(op, p)` before `_events_client`. It consumes only these packets:<br>- CT 0xF100: only with `OF_STORE_FITTING_PATCH=1` and the window open.<br>- CT 102/103 (minion) and CT 455 (facewear).<br>- Client 352 (mail claim).<br>- Event packets of handler 0xB0014, only while the store runs it. |
| 6 | Chat lines starting with `store` go to `_store_chat`, with the text kept verbatim for TC names. |
| 7–8 | `r_item_result`:<br>- on a refusal it sends the rules' LogMessage, for example 1269;<br>- on acceptance it sends `_store_unlocked`, which is the unlock ACS plus the UnlockLink Data1 log row. |
| 9 | New methods: `_store_on`, `_store_send`, `_store_session`, `_store_client`, `_store_bed`, `_store_chat`, `_store_unlocked`, `r_store_state`, `r_store_result`. |

### 1.5 work/original-client-run/zone_c.py
Before `self.ipc('PlayerSetup', ps)`: when `OF_STORE=1`, run `bf.LINK.request_store(10)`, then `bf.stf.patch_player_setup(ps, state)`. The patch only ORs bits:

| Field | PlayerSetup offset |
|---|---|
| minions | 0x60b |
| glasses | 0x2fd |
| unlock links | 0x363 |
| orchestrion | 0x9dd |
| mounts | 0x2cc |

### 1.6 work/original-client-run/launch_mem.py
Before `for rva,orig,new in E3:`, add the option-B patch, only with `OF_STORE_FITTING_PATCH=1`:
- the cave `(0x1fcdd40, '00'*158, ...)`;
- the jump-table entry `(0xdd6cf0, '8b6bdd00', '40ddfc01')`.

The existing guard asserts the original bytes. The cave was re-checked against the current launch_mem.py on 2026-12-08:
- the last used cave is E10_MOVE at 0x1fcdc80..0x1fcdd1b;
- the page ends at 0x1fce000;
- nothing else in work/ uses 0x1fcdd20..0x1fcdfff.

`0xdd6cf0` reads `8b6bdd00` in the exe copy. The cave lies past the file's raw data, so it is checked at runtime by the zero assert. The optional label patch (0x1fcdde0 / 0x1383b64) is NOT included. Its risk is a crash on window open; test it separately.

## 2. Copy list (drop → final)

| From work/lane-store-impl/drop/ | To |
|---|---|
| src/Reimagined.Runs/ClientStore.cs, RunService.Store.cs | src/Reimagined.Runs/ |
| src/Reimagined.OriginalFront/StoreHost.cs | src/Reimagined.OriginalFront/ |
| tests/Reimagined.Store.Checks/ | tests/Reimagined.Store.Checks/ (add to the solution or run list like Items.Checks) |
| data/original-client/store/*.json, catalogue-by-category.md | data/original-client/store/ |
| work/original-client-run/store_flow.py, test_store_flow.py, test_store_hooks.py | work/original-client-run/ |

These are regenerated by tools/build_catalogue.py: catalogue.json, unlock-items.json, catalogue-by-category.md. Sources are hashed in catalogue.json `sources`.

## 3. Switches (all default OFF)

| Switch | Side | Effect |
|---|---|---|
| OF_STORE=1 | rules + front | Attaches the catalogue. Enables: store-sync/op, PlayerSetup unlock bits at login, item use of unlock items, chat `store ...`, minion (CT 102/103) and facewear (CT 455). |
| OF_STORE_FITTING_PATCH=1 | launcher + front | Writes the option-B patch. The front accepts 0xF100 while the window is open. Enables chat `store open` and the inn-bed route. |
| OF_STORE_CONFIRM=1 | front | The first press quotes the price (LogMessage 1440 and a log line); a second press within 10 s buys. |
| OF_STORE_MAIL=1 | front | Deliveries go to the store mailbox. Claim with client 352 or chat `store mail`. |
| OF_STORE_CURRENCY=1 | rules | 戰利水晶 from kills and duty clears (store-currency-v1). |
| OF_STORE_SALON=1 | front | Aesthetician flow (REF only). Nothing places it yet. |

With every switch off:
- the hooked front and host behave exactly as before;
- 12 existing front test files give identical results;
- Items checks pass 56/56.

## 4. Purchase and use paths (what the owner does)

1. **Earn 戰利水晶** (`OF_STORE_CURRENCY`).
   - About 30/h at level 1, 180/h at level 50 and 300/h at level 90 from field kills.
   - A level 50 dungeon clear gives 80 (160 the first time).
   - It arrives as a normal bag stack with the 「獲得了」 log line.
2. **Buy outfits** in 「幻想試穿」:
   - open it with chat `store open` (or an inn bed, which this route does not have);
   - select an item, a whole set, or one piece of a set;
   - press 購買 (0xF100);
   - receipt: LogMessage 1946.
3. **Buy anything else**: chat `store buy <item id | TC name>`, optionally with ` mail`. The list is data/original-client/store/catalogue-by-category.md. Hairstyle and orchestrion are marked 暫停販售 there.
4. **Use**: use the item from the bag (473 type 2).
   - The rules consume one and record the unlock.
   - The front sends the ACS, so the client prints its own 「學會了」 line; UnlockLink items get their Data1 row.
   - A second copy is refused without being consumed (1269).
5. **After unlock**:

   | Kind | Use |
   |---|---|
   | mount | Existing mount path (473 type 13 → 814). |
   | minion | Minion list → CT 102 → AC 270. |
   | emote | Existing CT 500 echo. |
   | facewear | CT 455 → AC 944. |
   | orchestrion | The roll is in the list. |
   | hairstyle | The link is set (see section 6). |

## 5. Live measurements

Priority: M4 decides whether the 戰利水晶 balance is visible to the owner at all. M2 decides whether the try-on route exists on this map (otherwise everything is bought by chat).


### Zero-input checks (log and memory reads only, OF_STORE=1)

| # | Measure | Pass when |
|---|---|---|
| M1 | Launch with OF_STORE_FITTING_PATCH=1 and read launch-patches.log | Both rvas are listed and no assert fails (cave zero, table entry 8b6bdd00). |
| M2 | Chat `store open` away from a bed | EventStart 0xB0014 + 281 + scene 3 opens 「幻想試穿」. Record the target that works (player game object id). |
| M3 | 281 display ids `04..09` | Category 推薦商品 and gated items appear. Record the payload size the client reads. |
| M4 | 戰利水晶 bag stack | It shows in the bag. Whether the currency window lists it is unknown (CurrencyCrystalInfo 298 untested). |
| M5 | PlayerSetup bits after relog | The bought minion, orchestrion roll, glasses style and emote are listed as learned (minion list, orchestrion list, facewear list, emote list). |
| M6 | Receipt 1946 parameter order | The text reads 「用「戰利水晶」×price 交換了「item」×1」. |
| M7 | ACS log lines | 609 (minion), 610 (mount), 3430 (orchestrion) and 10549 (facewear) are printed by the client. 5211 / 4659 are sent by the server. |

### Click checks (owner)

| # | Action | Pass when |
|---|---|---|
| C1 | Press 購買 on a single item, a whole set, and one piece of a set | The log shows `STORE CT 0xF100 p1/p2/p3/p4` matching the selection; the item arrives and the window stays open. |
| C2 | Use a bought minion, then summon it from the minion list | AC 270 is sent and the minion appears next to the player. Watch whether it survives a zone change: it is not re-sent at zone-in (gap). |
| C3 | Use a facewear item, then put it on from the facewear list | CT 455 → AC 944; the glasses show on the character. |
| C4 | Use an emote item, then perform the emote | It is listed and the existing CT 500 echo plays it. |
| C5 | Use a mount item, then mount | The existing mount path. |
| C6 | Use an orchestrion roll | It is listed (no player object to play it). |
| C7 | Press 購買 with not enough 戰利水晶 | 5282 is shown and nothing changes. |
| C8 | Use a second copy | 1269 is shown and the item stays in the bag. |
| C9 | With OF_STORE_MAIL=1, buy and then send chat `store mail` (or answer the Moogle claim) | The item arrives in the bag. |

## 6. Gaps, ranked (what cannot be made to work yet, and why)

1. **Hairstyle (15 items): held (not on sale). The unlock works; applying the style does not.** The UnlockLink bit and log are sent. Changing the hair needs the aesthetician:
   - REF CmnDefBeautySalon_00148: scenes 0→1→2 (yield 27 customize)→3.
   - BeautySalonFlow and the rules' StoreSetCustomize exist, but no aesthetician or inn-bell placement exists on this route, and the customize override is not yet fed into PlayerSpawn/PlayerSetup.
2. **Try-on window purchase depends on two live measurements.**
   - M1/C1: the patch path is static only.
   - M2: the window has only ever opened from an inn bed. This route has no inn room, so `store open` (server EventStart on the player) is INF.
   - If M2 fails, outfits are still bought with chat `store buy <id|name>`.
3. **Non-gear items have no native list window.** They are bought by chat. A SpecialShop in-memory sheet patch would give a native list; it is documented as future work and not built.
4. **Mail display.** The TC server opcodes for MailboxStatus / MailboxPreview / Letter were not found; 0x925280 is only a UI getter. Without them the client shows no letters.
   - The mailbox itself works rules-side, and claim works through client 352 or chat `store mail`.
   - Default delivery is straight to the bag.
5. **Orchestrion (72 items): held (not on sale). The unlock works; playback does not.** Playback needs an orchestrion object (inn room / housing), and its BGM request is untraced.
6. **Minion persistence across zones.** The summoned minion is not re-sent at zone-in. PlayerSpawn has a companion field that is not filled. Re-summoning works.
7. **Kill rank.** The kill record has no rank (FieldMonsterHpV3.Rank needs the observed HP), so the hook passes rank 1. The rank table exists and is tested.
8. **Outfit restrictions.**
   - EquipRestriction (race/sex) is now enforced at purchase (SHEET EquipRaceCategory).
   - ClassJobCategory (25 pieces with cjc ≠ 1) is not checked at purchase. Those pieces can be bought by any class, and ClientInventory.EquipInto refuses them for a class that cannot wear them.
   - No sold set mixes female-only and unrestricted pieces, so the skip-inside-a-set path has no data case.
9. **Confirm row.** 1440 「正在確認「」的持有數量。」 is the closest TC row for the price quote. The price itself appears only in the front log; the IC choice keeps one press by default.
10. **0xF100 collision.** Accepted only while the store opened the window. Live logging of every CT 119 cmd (C1) will show whether 0xF100 appears elsewhere.

## 7. Evidence index

| Path | Content |
|---|---|
| re/acs_cases.py, re/acs_table.json | Dispatcher 0xa73d80 cases (271 / 903 / 919 / 945 / 41 / 270 / 944). |
| re/acs_ps.py, re/setters.py | PlayerState/UIState setters and log rows per category. |
| re/setup_copy.py | PlayerSetup copy routine 0x9ddf90 (0x2cc / 0x2fd / 0x363 / 0x60b / 0x9dd). |
| re/glasses_reader.py | 0x9e6b70: Glasses sheet 0x4a4, style i16 at +0x22. |
| re/mail_chain.py | Mail UI chain; no server opcode found. |
| work/lane-store-re/ (patch.json, patch-proposal.md, findings.md) | The 0xF100 cave, the 281 handler and the bed Lua. |
| work/lane-store-verify/ | Per-item source verdicts (sell / keep-original-source / unknown). |

---

## 8. DELTA 2026-12-08b: 商城 page (browse, preview, buy without an NPC)

Status: engineering checks only. The page has not been opened in the client. Every runtime claim below is MS (static), REF or INF until P1–P8 are measured.

**Main open question (MS finding, blocking; UNK how to resolve).** The client drops an EventStart whose handler it has not registered:
- 0xb67ff0 first calls 0xb726b0, a lookup only (hash at +0x1f8, list at +0x100; no create).
- On null it calls 0xb75540, which clears the pending-event fields, and exits. The target lookup is never reached.

So the open steps below work only if handler 0x3A000C exists in the client's event framework first. No TC ENpcBase lists 3801100 (SHEET, column scan). 3801098 is listed by 7 ENpcBase rows, among them 1005244 狼印戰績交易員 and 安古斯特, col 82.

Candidate routes, none measured:
- **(i) Hidden registrar.** Spawn one hidden, untargetable EventNpc near the player whose ENpcBase lists the handler, then use it as the EventStart target. The ENpcBase can be TC 1005244 with SHOP_ROW switched to 3801098, or an injected ENpcBase row through the same page mechanism.
- **(ii) Registration path.** Locate the client's handler-registration path (the inserter for 0xb726b0's tables) and whatever packet drives it.

P2 settles this before anything else.

### 8.1 Choice

**Recommended (a) + rows + (c): the client's own InclusionShop window, opened by our server, with in-memory sheet rows.**

- InclusionShop is the only native window with all the browsing parts: a category list (up to 30), a dropdown of series inside each category, and an item list with icon, TC name, cost icon and amount. It also shows how many of the cost item the player owns, so the 戰利水晶 balance is visible on every row (REF ClientStructs AgentInclusionShop: costOwnedCount +0x0C, costItemId +0x3C, costType 0 = item).
- Kawari opens it with EventStart + EventPlay scene 1 (HIDE_HOTBAR). A purchase arrives as EventYield [.., .., SpecialShop row, .., index] and the server replies with EventPlay scene 2 (REF Kawari `inclusion_shop.rs`).
- Every native shop window takes its product list from the sheets (MS/REF; no packet carries a list). So the content has to come from injected sheet rows.
- Rejected:
  - GilShop and SpecialShop: no categories, and SpecialShop is single-currency per row.
  - FreeShop: no prices.
  - FittingRoomStore: outfits only, no price node. It is kept as the fallback.
  - MiragePrism/Dresser: storage, not purchase.
  - The exe has no cash-shop addon (MS: addon-name scan).
- **Strings come from sheet columns, so no ULD change is needed:**
  - title: InclusionShop col 2 ShopName 「商城」;
  - tabs: InclusionShopCategory col 0;
  - dropdown labels: SpecialShop col 0;
  - banner: InclusionShopWelcomText 7/8.
- Option (b) is not needed for the recommended design. It would add a ULD/texture redirect at the resource request `[[0x2df00d8]]+8` (vfunc +8, called from 0x1f55d70 with the path in rdx; MS for exd pages, UNK whether ULD/tex use the same entry). Keep it in reserve for when P4 shows the title is not ShopName.

**Fallback.** The merged FittingRoomStore option B (OF_STORE_FITTING_PATCH; outfits only, sections 0–7), plus `store buy` chat for everything else. Nothing new is needed for it.

### 8.2 Rows (all inside the existing EXH page ranges, so no EXH change; SHEET)

| Sheet / page loaded by TC (language 8 = _tc) | Rows | Was in TC | Now |
|---|---|---|---|
| InclusionShop_3801088_tc.exd | 3801100 | empty (no name, all categories 0) | 「商城」 新製, welcome 4, categories 63..67 |
| InclusionShopCategory_0_tc.exd | 63..67 (68, 69 reserved for 髮型/樂譜 when un-held) | 狼印戰績 categories, used only by 3801098 (shop name is a JP placeholder 「●対人戦績の取引」, but the shop is live: ENpc 1005244 狼印戰績交易員) | 服裝・套裝 / 坐騎 / 寵物 / 情感動作 / 臉部配件 (新製; 臉部配件 is the TC wording of MainCommand 95), ClassJobCategory 0, series = same id |
| InclusionShopSeries_0.exd (subrows) | 63..67 | 狼印戰績 SpecialShop lists | our SpecialShop ids |
| InclusionShopWelcomText_0_tc.exd | 7, 8 | 狼印戰績 banner (welcome 4, used only by 3801098) | 「歡迎光臨商城！」 + body (新製) |
| SpecialShop_1769472_tc.exd | 13 new ids: 1769476..81, 1769488, 1769489, 1769495, 1769498, 1769499, 1769507, 1769508 | no row (79 free ids in the page) | 616 entries, 60 per row; template = TC row 1770588 「戰利水晶（戰鬥精英武器）」, whose cost item is 36656; cost 36656 × catalogue price |
| MainCommand_0_tc.exd (only with --main-command AND the menu hook) | 90 「官方網站」 | opens the official site | 「商城」 (新製) |

- Side effect: the 狼印戰績 InclusionShop 3801098 (狼印戰績交易員) shows our tabs while OF_STORE_PAGE=1. No PvP content is in scope, and the rules never sell wolf-mark items.
- Untouched rows are byte-identical (test).
- The map `data/original-client/store/store-page-map.json` records:
  - source and output sha256 per page;
  - the changed rows;
  - (SpecialShop row, index) → item/price.
- Map digest e10c6c0e…. The launcher and the server both refuse to run on a hash mismatch.
  - After injecting, the launcher writes logs/store-page-injected.json {mapSha256, pid} and deletes any stale copy at every launch.
  - The bridge opens the page only when that marker names the same map. The two sides read OF_STORE_PAGE separately, so a blank TC row cannot be opened by mistake.
- Builder: `tools/store/build_store_pages.py --catalogue … --map … [--out work/original-client-run/store-pages]`. The pages are 8.4 MB and stay local (work/ is git-ignored).

### 8.3 Injection (MS static, own code, install untouched)

- 0x1f55d70 formats `%s_%d_%s.exd` and queues the file. The callback vtable at 0x2416fc8 contains 0x1f56bc0 (completion), which calls 0x1f56190 (page parse).
- At 0x1f561bc, `call [rax+0x20]` returns the page bytes. The 8 bytes at **0x1f561bf** (`mov rbx,rax; mov [rsp+0x48],rax`) become `jmp 0x1fcdec0; nop×3`.
- The cave is 100 bytes at **0x1fcdec0..0x1fcdf23**: the .text page tail, past the E4/E5/E10/store caves.
  - It compares the first 0x28 bytes of the loaded page (EXDF header + first offset entry) with each table entry. On a match it continues with our page.
  - It then replays the two instructions and jumps to 0x1f561c7. No branch in 0x1f56190 targets 0x1f561c0..c6 (MS scan).
  - The fingerprints match no page of any other sheet (test over every exported .exd).
- The row objects point into the page bytes (0x1f4ce00 gets rdi+6, MS). So the launcher writes the table and pages into one `VirtualAllocEx` RW block that it never frees.
- Launcher edit: `tools/hooks_page.py` LAUNCH_PAGE_PY, which goes before the E3 loop. The cave and hook are added to E3, so the existing orig-byte check applies.
- **Risk (INF):** the lookup of new SpecialShop ids inside the page range depends on how 0x1f4ce00/0x1f4cf70 index rows. P5 measures this.
  - If the index is sized from the EXH row count (1427), new ids could miss.
  - Mitigation in that case: overwrite unused TC rows instead of adding (the generator would take a `--reuse` list), or patch the EXH count.

### 8.4 Entry point

| Route | Status |
|---|---|
| Hotbar macro `/s 商城` → bridge chat → page opens | Works with no client patch, once the bridge edit is in (INF: say text reaches the server, P1). Default for now. |
| `store open` chat | Same path. With OF_STORE_PAGE=1 it opens the page instead of the try-on window. |
| System menu 「商城」 (MainCommand 90 repurposed, hotbar-assignable): rows via --main-command + a cave sending CT 0xF101 | **UNK: hook site not located.** UIModule vfunc 206 ExecuteMainCommand (REF ClientStructs). The TC UIModule vtable was not identified (no RTTI). Lead: the ShellExecuteA "open" helper around 0xde700/0xde76c and 0xde790 (called from 0xba5df0). The server side (CT 0xF101, OF_STORE_PAGE_MENU) is done. Do not ship the MainCommand rename without the cave, or the 「商城」 entry opens the official site. |

### 8.5 Assets

- Reused (client UI, unchanged):
  - InclusionShop addon and ULD (frame, title strip, category list, dropdown, item list, scrollbar, cost icon);
  - item icons and names from the TC Item sheet;
  - the cost icon of item 36656;
  - the LogMessage rows of sections 0–7.
- 新製 (strings only, no art):
  - 「商城」;
  - the 5 tab names (+2 reserved);
  - the 13 dropdown labels 「服裝・套裝（n/7）」 etc.;
  - banner title and body;
  - MainCommand name and help (when used).
- Checked for an existing equivalent and found none: InclusionShop, InclusionShopCategory, InclusionShopWelcomText, MainCommand (named_tables/exd).
- No textures were created. A new icon for the menu entry would need (b) and is not proposed.

### 8.6 Live measurements (OF_STORE=1 OF_STORE_PAGE=1)

Zero-input, from logs and memory reads:
- **P0** launch-patches.log lists 0x1fcdec0 and 0x1f561bf. Reading 0x1fcdec0 shows the cave, and the block holds 5 pages.
- **P5** After the first open, read the agent: AgentInclusionShop data +0x188 = 3801100, and its categories carry our names (REF offsets). Also check that SpecialShop 1769476 resolves.

Click checks (owner), one action each:
- **P1** Press a hotbar macro `/s 商城` → the bridge log shows `store page open via chat` and the window appears titled 「商城」.
- **P2** EventStart with the player as target is accepted (0xb67ff0 needs the target in the object table; MS). A failure shows as nothing opening.
- **P3** Buy one cheap item → the log prints the full yield vector (confirms [2] = row and [4] = index; record [0],[1],[3]).
  - Then check that 戰利水晶 decreases, the item is in the bag, receipt 1946 appears, and the window stays open after scene 2.
  - Record which scene the client returns after scene 2. The flow keeps the window on a scene-2 return.
  - Buy with quantity 2 if the window offers it, to find the quantity index. The rules always grant and charge 1.
  - Kawari notes that retail sends ACS 854 after a purchase. The TC dispatcher has case 854 at 0xa78226 (MS); its effect is UNK and it is not sent.
- **P4** Tabs, dropdown labels, banner, and the owned-count column next to the price all show.
- **P6** Refusals:
  - not enough crystals → 5282;
  - owned mount → 1268;
  - bag full with OF_STORE_MAIL=1 → mailbox, using a fresh ctx so the rules do not return the cached refusal; without it → 1780.
  In every case the window stays usable.
- **P7** Close the window → EventFinish, and the player can move again.
- **P8** Right-click an outfit row: record whether 試穿 exists. Hover a mount or minion: record whether the tooltip shows a preview. Both are UNK; no fake preview is added.

### 8.7 Files (new) and copy list

- tools/hooks_page.py: BRIDGE_PAGE_PY (P1–P4 edits) and LAUNCH_PAGE_PY, plus the COPY list.
- tools/check_page_hooks.py: applies the edits to copies under build/page-hooked/, compiles them and drives the hooked bridge (marker gate, reopen, mail retry, scene-2 return). 17 PASS.
- Copy:
  - drop/work/original-client-run/{store_page.py, store_page_cave.py, test_store_page.py} → work/original-client-run/
  - drop/tools/store/{exdio.py, build_store_pages.py} → tools/store/
  - drop/data/original-client/store/store-page-map.json → data/original-client/store/
- Then run `build_store_pages.py` once to create work/original-client-run/store-pages/.
- test_store_page.py: 97 PASS (lane and final layout). It covers:
  - page rebuild identity;
  - untouched rows;
  - entry decode;
  - catalogue coverage (616/616);
  - fingerprint uniqueness;
  - cave disassembly and hook-site bytes;
  - block layout and tamper refusal;
  - the flow (open, yield, mail fallback, every refusal, close).
- Earlier checks are unchanged: test_store_flow 0 failed.

### 8.8 Gaps

0. **Handler registration (blocking, see the top of 8).** Without it, no entry route opens the window.
1. The MainCommand entry hook site is UNK (8.4). Until it is found, the entry is a hotbar macro that sends a chat line.
2. New SpecialShop ids depend on the row index (P5). There is a fallback plan.
3. 試穿 and mount/minion preview inside InclusionShop are UNK (P8). Native try-on remains available through the fallback window for outfits.
4. The owned mark is not shown by InclusionShop (UNK). The rules refuse owned items with 1268/1269 and take nothing.
5. 髮型 and 樂譜 tabs stay off while those categories are held. Rows 68/69 are reserved; rerun the builder with `--include-held` after un-holding.

---

## 9. DELTA 2026-12-08c: 商城 web front (second store front, owner idea 「內嵌網頁來做還原？」)

Status: engineering checks only. The server, API and page ran on loopback in tests and in a browser against a fake backend: tabs, icons, owned badge, confirm and the 5282 refusal toast all appeared, with no console errors. Nothing has run with the game or the rules host.

Section 8.x is merged in the real tree, so this delta is anchored on the merged text.

**Why it matters:** the web front does not depend on the blocking unknown of section 8 (InclusionShop handler registration). The browser talks to our front directly.

### 9.1 What it is
- **Where it runs:** `work/original-client-run/store_web.py`, inside the Python protocol front (the zone_c.py process).
  - The front already holds the rules link and the client connection.
  - A web purchase is the same `store-op buy` (via `web`) as an in-game one. Its `store-result` goes through the bridge's normal `r_store_result`, so the player gets the normal in-game 835 inventory and 1946 receipt packets.
  - No rules or C# change. Stdlib only (`http.server`).
- **Security:**
  - The listener binds 127.0.0.1 only; default port 17480 (env `OF_STORE_WEB_PORT`); 17431 and 54994–54996 are refused.
  - Every URL needs `/s/<token>/`, where the token is a random 24-byte urlsafe value, new per launch, in `logs/store-web.json`.
  - The Host header must be exactly `127.0.0.1:<port>`.
  - Purchases are POST-only and need:
    - Origin `http://127.0.0.1:<port>`, and Sec-Fetch-Site same-origin when the browser sends it;
    - an `X-Store-Token` header;
    - a JSON body of at most 4 KB with `"confirm": true`.
  - Files are served only from a whitelist: `store-web-src/{index.html, app.js, style.css}`, `store-web/data.json` and `store-web/icons/NNNNNN.png`.
  - Responses carry a CSP with only `'self'`, no-store, nosniff, X-Frame-Options DENY and no-referrer.
  - The page makes no external requests: no CDN, fonts or `url()`, checked by test.
- **Page** (layout and CSS 新製, FFXIV-like frame):
  - left tabs 服裝・套裝 / 坐騎 / 寵物 / 情感動作 / 臉部配件, plus 髮型 / 樂譜 shown disabled as 暫停販售;
  - grid with TC icon, TC name and price with the 戰利水晶 icon;
  - balance in the title bar;
  - search, sort (price up/down, name) and hide-owned;
  - 套裝檢視 in the outfit tab;
  - 已持有 badges;
  - detail panel (set pieces with their owned state);
  - buy → confirm dialog → result toast.
- **Messages** are the TC LogMessage texts with item names filled in:
  - 1946 receipt;
  - 5282 not enough;
  - 1780 bag full;
  - 1268 owned;
  - 1269 learned;
  - 4523 unavailable / held / cannot equip.
  New lines (新製): offline 「角色不在線上，無法購買。」, mailbox 「道具已寄送到信箱。」, busy, and timeout. Bag full with OF_STORE_MAIL=1 retries to the mailbox.
- **Owned marks** are display only; the rules decide.
  - Unlock items use the bridge's own keys: minions, glassesStyles, unlockLinks, mountOrders, orchestrion.
  - Outfits count as owned when any copy is in the inventory mirror. This is INF: the armoire and glamour dresser are not seen.
- **Data and icons:** `tools/store/build_web_data.py`.
  - Names and icons come from TC Item (cols 9/10) and the texts from LogMessage col 5 (raw SeString macros parsed).
  - 498 icons, plus the currency icon 065090, were decoded from the installed sqpack through the project's own `work/engine_route/cane-bridge/AssetBridge.dll --texture-batch` (as prepare_status_icons.py does). Source and PNG sha256 are in `store-web/icons/texture-export.json`.
  - Output stays local under work/.
- **Data gap:** item 12066's TC name col 9 starts with 「」。」 and contains a NewLine macro. The page strips control characters. The catalogue has the same text; the cause is UNK.

### 9.2 Entry from the game

| Route | Status |
|---|---|
| Client web links → our page. **MS:** 0xde700 = OpenWebURL(row): 0x7fa450 reads sheet **969 = WebURL** (root.exl) row ecx, and the string goes to `ShellExecuteA(0, "open", url, 0, 0, 5)`. It is guarded by `[obj+0x29e98] != 0` (meaning UNK), and an empty string is skipped. 17 call sites; e.g. 0xdd6b8b passes 19, the FittingRoomStore button whose TC row is `…/link/Store`. Others: 0xd85ff0 → 34/25/24; 0x57e541 → table {28,29,30}; 0x4be086 → 31; 0x4d46ef → 18; 0x8eb8b4 → 17; plus dynamic ones. | `store_web.weburl_page` sets **every WebURL row except 0** (including the TC-empty 28–30 and 32–34) to `http://127.0.0.1:<port>/s/<token>/?from=<row>`. It joins the section-8 page block and cave (same 0x1f561bf hook; the fingerprint is the TC page head). Side effect: no TC web link can reach an official site any more. **Not identified (UNK):** which row MainCommand 90 「官方網站」 uses. Filling every row covers it if it goes through 0xde700; the server logs `opened from WebURL row N` (W2). |
| Chat `store web` | The front calls `os.startfile(<our URL>)` (ShellExecute, like the client). Anything not `http://127.0.0.1:…` is refused (test covers https, localhost, userinfo, 127.0.0.1.evil.com, file:, javascript:, port 54996). |
| The section-8 MainCommand cave | No longer needed for the web front, if W2 shows 官方網站 goes through WebURL. |

### 9.3 Edits (tools/hooks_web.py; apply after the merged section 8)
- **BRIDGE_WEB_PY:**
  - W1 import;
  - W2 `_store_on` attaches the in-world bridge, which starts the server once per front process;
  - W3 chat `store web`, anchored before the merged page check, outside its block;
  - W4 `_store_web_open`.
- **No edit inside r_store_result.** `store_web.attach` wraps the instance's `r_store_result`, because the bridge dispatches through `getattr(self, 'r_'+type)`. The web waiter wakes first and the normal packets follow.
- **LAUNCH_WEB_PY**, anchored on the merged section-8 block:
  - OF_STORE_WEB=1 makes a new session (port + token) and adds the WebURL page to the same block;
  - the page marker is written only when the section-8 pages are in the block.
  - Do not re-apply hooks_page LAUNCH_PAGE_PY after this edit; its block is already merged.
- **Copy:**
  - `drop/work/original-client-run/{store_web.py, test_store_web.py, store-web-src/}` → `work/original-client-run/`
  - `drop/tools/store/build_web_data.py` → `tools/store/`
  - Then run `build_web_data.py --catalogue data/original-client/store/catalogue.json` once; it writes `work/original-client-run/store-web/`.
- **Switch:** OF_STORE_WEB, default OFF. It needs OF_STORE=1. OF_STORE_MAIL enables the mailbox retry.

### 9.4 Tests
| Check | Result |
|---|---|
| test_store_web.py (one listener on a random free port, closed and checked) | 70 PASS (lane and final layout) |
| tools/check_page_hooks.py (hooked copy of the real bridge_front / launch_mem; drives section 8 and a real HTTP purchase through the hooked bridge with a fake rules reply) | 24 PASS |
| test_store_page.py | still ALL PASS |

test_store_web.py covers:
- every security gate, plus traversal and other-file attempts;
- data and icons;
- state and owned marks;
- the accepted receipt text, every refusal text and the mailbox retry;
- timeout, offline and set purchase;
- BridgeBackend ctx matching;
- the loopback guard and the session file;
- the WebURL page.

### 9.5 Live measurements (OF_STORE=1 OF_STORE_WEB=1)
- **W0** launch-patches.log shows the cave and hook. `logs/store-web.json` exists. After login, the front log shows `STORE web on http://127.0.0.1:17480/s/…/`.
- **W1** Click the system menu 官方網站 (and 資訊中心). Expect the system browser to open our page; the front logs `opened from WebURL row N`. Record N for each entry. If nothing opens, the `[obj+0x29e98]` guard is the suspect.
- **W2** Type `store web` in chat. Expect the browser to open the page.
- **W3** Buy one item on the page. Expect:
  - the toast to show the 1946 text;
  - the in-game chat to show the same receipt;
  - the item to be in the bag and 戰利水晶 to decrease.
  Then repeat with not enough crystals, an owned item, and a full bag (with and without OF_STORE_MAIL).
- **W4** Log out while the page is open. Expect browsing to keep working and buying to show 「角色不在線上」.

### 9.6 Design note only: page "inside" the game window (not implemented; owner decides)
- **Approach:** our own small helper process, using the Windows-provided WebView2 runtime (Evergreen; present on Windows 11) through its documented COM API. It would create an owned top-level window (owner = the game's HWND, WS_POPUP, layered for fade) positioned over the client rect, loading the same loopback URL.
  - It follows the game window with a WinEvent hook (EVENT_OBJECT_LOCATIONCHANGE, foreground, minimize).
  - It is toggled by the same entries: WebURL → the helper is told to show, instead of ShellExecute; or chat.
- **Constraints:** no injection into the game process and no DirectX hooking. The helper is our own code, but it needs the WebView2 SDK loader (WebView2Loader.dll, Microsoft redistributable) or a .NET WebView2 package. That is an external binary under the project rules, so the owner must approve it first.
- **Risks:**
  - exclusive full-screen hides any other window, so it only works in windowed or borderless mode;
  - focus and input: while the overlay has focus, the game loses keyboard input, and it must hand focus back on close;
  - DPI scaling and multi-monitor positioning;
  - anti-cheat is irrelevant offline, but the overlay is a second top-level window, so alt-tab ordering may surprise;
  - WebView2 runtime updates come with Windows Update (not pinned);
  - a non-loopback navigation must be blocked in NavigationStarting.
- **Alternative with no new binary:** open the system browser in app mode (`msedge --app=<url>`, a frameless window). It still looks like a separate window, and it starts Edge, an installed system browser, through our own code. The default stays the system browser through ShellExecute, as the client itself does.

## 10. DELTA 2026-12-08d: 商城 in-game overlay (optional mode OF_STORE_OVERLAY, default OFF)

Section 9.6 was a design note. This section replaces it with a working implementation. Status: engineering checks against a dummy
top-level window created by the test. The overlay has not run over the real client and has not been played by the owner.

### 10.1 Chosen option: 1 (system Edge in app mode plus our own helper; no new third-party binary)
- **Edge:** `msedge.exe` from the App Paths registration (read-only; measured Edge 158 at `C:\Program Files (x86)\Microsoft\Edge\Application\`).
  - It runs as `--app=http://127.0.0.1:<port>/s/<token>/?overlay=1` with its own temporary profile under `work/original-client-run/logs/store-overlay/`.
  - Switches: `--no-first-run --no-default-browser-check --disable-sync --disable-extensions --disable-background-mode --disable-component-update --disable-default-apps --disable-features=Translate,…`.
- **Navigation lock:** `--proxy-server=http://127.0.0.1:<sink>` with `--proxy-bypass-list=127.0.0.1`.
  - `<sink>` is a loopback socket that our process holds bound but never listening, so every non-loopback request is refused at once.
  - `--host-rules` was tried first. Edge shows an "unsupported command-line flag" bar for it (measured, screenshot), so it was dropped.
  - The start URL is asserted to be `http://127.0.0.1`.
- **Helper:** `store_overlay.py`, ctypes in the front process. It touches only its own Edge window:
  - Job object with KILL_ON_JOB_CLOSE. Edge is started suspended, assigned to the job, then resumed. All 15 Edge processes were inside the job (measured).
  - Edge window: WS_POPUP with caption and frame removed, WS_EX_TOOLWINDOW (no taskbar or alt-tab entry), owner = the game HWND (GWLP_HWNDPARENT).
  - Window region equal to Edge's web-content child (Chrome_RenderWidgetHostHWND). Edge app mode still draws its own title strip inside its client area. Measured at 288 dpi: margins l,t,r,b = 17,84,15,16 px (a 28 DIP strip). The region cuts the strip and the border away, and the margins are re-read after each placement.
  - Follow thread (30 ms poll, per-monitor DPI v2, physical pixels):
    - rect = centred 1180×760 DIP, clamped to 94 % of the game's client rect;
    - hidden while the game is minimised, another app is in front, or the game runs exclusive fullscreen;
    - closes when the game window is gone.
  - Game window reads only: IsWindow, GetClientRect, ClientToScreen, IsIconic, GetForegroundWindow, GetDpiForWindow, EnumWindows. No message is sent to the game, nothing is injected and no input is synthesised.
- **Page mode `?overlay=1`** (新製): the page fills the viewport, panes scroll inside, and the page scales down (never up) when the game window is small at a high DPI. It has a close button (×) in the title bar. Esc closes the confirm dialog first, then the overlay.
- **WebURL entry without a browser tab:** `overlay-ping.exe` (新製, 6.6 KB). Source `tools/store/overlay-ping/Program.cs`, C# 5.
  - Built by `tools/store/build_overlay_ping.py` with Windows' own .NET Framework compiler (`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`); no SDK, no package.
  - With OF_STORE_OVERLAY=1 the launcher writes the absolute ASCII path of that exe into every WebURL row ≥1 instead of the loopback URL. MS 0xde700 calls ShellExecuteA(0,"open",<row>,0,0,5), so the client itself starts the exe.
  - The exe reads `logs/store-web.json`, calls AllowSetForegroundWindow(ASFW_ANY) on itself, POSTs `{"action":"toggle"}` to `127.0.0.1` (system proxy bypassed; reserved ports refused) and exits. It is a WinExe, with no window or console.
  - Without the built exe, the rows stay loopback URLs (section 9 behaviour).
- **`POST /s/<token>/api/overlay`** `{action: toggle|open|close}` needs X-Store-Token, JSON and one of two caller forms:
  - the page itself: same Origin, Sec-Fetch-Site same-origin;
  - the ping exe: no Origin and no Sec-Fetch-* header, which a browser never sends on a cross-site POST.
  A foreign Origin or a wrong token gets 403 (tested).
- **Fallback:** when the overlay cannot open (exclusive fullscreen, no Edge, no game window, Edge start failure), toggle/open opens the browser tab (section 9), with chat and ping alike.

### 10.2 Acceptance criteria ("fits better")
| Criterion | Status |
|---|---|
| Opens/closes from inside the game: WebURL entry or `store web` toggles the overlay, not a tab | Static + test: ShellExecute(ping exe) → open, again → close (dummy). Hooked-bridge `store web` → overlay action (check). **Live:** which menu entries reach 0xde700 (W1). |
| Esc or close button returns to the game | Test: POST api/overlay close (ping form) closes. Esc/× send the same POST from the page (code; not driven, since we send no input). **Live:** press Esc. |
| No browser chrome; FFXIV-style frame | Test with screenshot: title strip and border cut by the region; only the 新製 frame is visible (`build/overlay-shots/overlay-open.png`). Edge's context menu and zoom keys still exist (IC, harmless). |
| Glued across move, resize, DPI, multi-monitor | Test: move+resize of the dummy is followed within the poll. DPI: physical-pixel layout plus re-measured margins (static). **Live:** a second monitor with a different scale was not available. |
| Never over other apps | Static: owned (not topmost) window plus hidden whenever neither the game nor the overlay is foreground. Test: hidden while the dummy is minimised. **Live:** alt-tab to another app. |
| Focus returns to the game on close, no synthetic input | Test: foreground after close = the dummy (both runs). The overlay is hidden first, then Windows activates its owner. **Live:** confirm with the real client. |
| Windowed/borderless work; exclusive fullscreen → browser | Static: SHQueryUserNotificationState == 3 → fallback/hidden. **Live:** all three display modes in the client. |
| No leftover process or temp profile after exit | Test: after close and after the dummy window is destroyed, no job process alive and the profile is removed. Kill-on-job-close covers a killed front, and stale profiles are cleaned on the next start (static). |
| Loopback-only and token-protected | Test: non-loopback start URL refused; proxy sink refuses; api/overlay checks token/origin. The page CSP is unchanged ('self'). |

### 10.3 Edits (tools/hooks_overlay.py; on top of the merged sections 8 and 9)
- **O1** (bridge_front.py `_store_web_open`): `stw.open_in_browser(srv.url())` → `stw.open_store(srv)`. That gives the overlay toggle with OF_STORE_OVERLAY=1 and the unchanged browser path otherwise.
- **L1** (launch_mem.py page block, replacing the merged `PG=PGP+[...]` line):
  - `SW=store_web.new_session()`;
  - `OVT=store_web.overlay_ping_target(OVERLAY_PING)`, only with OF_STORE_OVERLAY=1 and an existing exe;
  - `weburl_page(SW,target=OVT)`;
  - `store_web.note_game_pid(pi.pid)`: the front finds the game window from this pid.
- **No edit for the server side:** `store_web.ensure_started` calls `store_overlay.install(server)` itself when OF_STORE_OVERLAY=1.

### 10.4 Copy list (drop → final)
- `drop/work/original-client-run/store_overlay.py`, `test_store_overlay.py`
- `drop/work/original-client-run/store_web.py` and `store-web-src/`: replace the section-9 copies. Superset: overlay endpoint, `?overlay=1` mode, ping target, pid note, dark scrollbars.
- `drop/tools/store/overlay-ping/Program.cs`, `drop/tools/store/build_overlay_ping.py`
- Then build locally (keep it out of Git): `python -I -B tools/store/build_overlay_ping.py` → `work/original-client-run/overlay-ping/overlay-ping.exe`, plus `overlay-ping.build.json` with the source and output sha256. The lane build is source 6a24bdfd…, output 448bd8e0…, 6656 bytes.
- Switches: `OF_STORE=1 OF_STORE_WEB=1 OF_STORE_OVERLAY=1` for the launcher and the front.

### 10.5 Tests (engineering only)
- `test_store_overlay.py --ping <exe> [--shot DIR]`: 26 PASS. It uses a dummy window and one loopback server on a random port, and starts Edge in a job twice. Afterwards no process or profile is left; this was checked by command line as well.
- `tools/check_page_hooks.py`: 32 PASS. It covers:
  - sections 8/9 present;
  - section 10 applies once and is idempotent;
  - overlay-on with no game window falls back to the browser;
  - api/overlay ping form and wrong token;
  - overlay-off keeps the browser path;
  - launcher pid note and ping rows.
- `test_store_web.py`: 70 PASS (section 9, with the new store_web.py).

### 10.6 Live measurements (OF_STORE=1 OF_STORE_WEB=1 OF_STORE_OVERLAY=1, ping exe built)
- **V1** The 官方網站 menu entry opens the overlay over the client, with no browser tab. The same entry again closes it. Record the front log `STORE overlay toggle -> …`.
- **V2** `store web` in chat toggles the overlay. Esc and × close it, and keyboard focus is back in the game (chat input works without a click).
- **V3** Move and resize the game window, change the game's resolution, move it to another monitor, and alt-tab to another app. Expect the overlay to stay on the client area and never to sit over the other app.
- **V4** Windowed, borderless and full-screen modes. In full screen, expect the browser tab instead.
- **V5** Quit the game with the overlay open. Expect no `msedge.exe` with `store-overlay` in its command line, and `logs/store-overlay/` empty.

### 10.7 Options 2 and 3 (not used)
- **Option 2:** the installed WebView2 runtime 158.0.4370.61 hosted without the loader.
  - `EBWebView/x64/EmbeddedBrowserWebView.dll` exports `CreateWebViewEnvironmentWithOptionsInternal` and `CreateSharedWebViewEnvironmentInternal` (MS, export table read).
  - Their signature is not documented (UNK). It is what open-source loader re-implementations call. Hosting it means COM vtables (environment, controller, NavigationStarting handler) from our own code.
  - Feasible but fragile across runtime updates, and option 1 already meets the criteria, so it was not built.
- **Option 3:** `WebView2Loader.dll` from the NuGet package `Microsoft.Web.WebView2`, `https://www.nuget.org/api/v2/package/Microsoft.Web.WebView2/<version>`, path `runtimes/win-x64/native/WebView2Loader.dll`.
  - Expected: about 150–200 KB, Authenticode-signed by Microsoft. Record the package version, the SHA-256 of the .nupkg and the DLL, and the signature at download time.
  - Not downloaded.

### 10.8 Risks
- Edge is the user's system browser and updates by itself. A future Edge could change the app-mode strip or the content child class. The region falls back to the full window if the child is not found, which shows the strip but still works.
- A managed Edge policy (organisation) could block `--app` or the proxy switch (INF; not the case here).
- While the overlay has focus, the game gets no keyboard input. That is intended; Esc/× hand focus back.
- Exclusive fullscreen detection relies on SHQueryUserNotificationState. If a mode is misreported, the overlay hides and the browser fallback is not offered until the next toggle.
- overlay-ping.exe is a local build without Mark-of-the-Web, so no SmartScreen prompt is expected (INF). If an antivirus quarantines it, the WebURL rows point at a missing file and the client's ShellExecute fails silently. Without OF_STORE_OVERLAY the rows stay loopback URLs.

## 11. DELTA 2026-12-08e: our own embedded page window (store-host.exe) as the primary overlay

Status: engineering checks against a dummy top-level window created by the test. It has not run over the real client and the owner has
not played it. Behind OF_STORE_OVERLAY (default OFF), like section 10.

### 11.1 What it is
- **store-host.exe** (新製, about 19 KB). Source `tools/store/store-host/Program.cs`, C# 5, x64, WinForms.
  - Built by `tools/store/build_store_host.py` with Windows' own .NET Framework csc (no SDK, no restore).
  - It references the owner-approved Microsoft.Web.WebView2 1.0.4370.26 net462 DLLs that the main line downloaded and verified (`third-party/webview2/SOURCE.md`). The build re-checks their SHA-256 and copies them, the x64 `WebView2Loader.dll` and the licence/notice next to the exe.
  - Rendering uses the installed WebView2 Runtime (158.0.4370.61, Evergreen).
- **Window:** one borderless window that we create and own.
  - WS_POPUP, WS_EX_TOOLWINDOW; owner = the game HWND, set on our own window.
  - No caption, no window region and no cropping (tested: GetWindowRgn = none; the window belongs to the store-host.exe process).
  - One WebView2 control fills it. The FFXIV-style frame, title and × are drawn by the page (`?overlay=1`, 新製).
- **Lock-down** (CoreWebView2Settings):
  - turned off: dev tools, default context menu, status bar, zoom control, pinch zoom, swipe navigation, password autosave, general autofill, browser accelerator keys, host objects, default script dialogs, built-in error page;
  - new windows are refused, downloads cancelled, permissions denied.
  - Browser arguments: `--disable-background-networking --disable-component-update --disable-sync --no-pings`, with features msSmartScreenProtection, Translate and AutofillServerCommunication disabled.
- **Navigation lock** (replaces the section-10 proxy trick):
  - NavigationStarting and FrameNavigationStarting are cancelled unless the URL's origin is exactly `http://127.0.0.1:<port>` with no userinfo.
  - A WebResourceRequested filter on `*` answers every other-origin request with 403.
  - The page CSP ('self') stays as the first layer.
- **Front contract** (`store_host.HostOverlay`, same interface as the Edge `Overlay`):
  - args: `--game <hwnd> --udf <per-launch temp dir> --origin http://127.0.0.1:<port>`.
  - stdin line 1: `url <url with token>`. The token is never on the command line (tested). Later lines: `close`.
  - stdout events: `hwnd/ready/shown/hidden/nav-blocked/req-blocked/closed <reason>/error`.
  - Before sending the URL, the front puts the host into a Job object (KILL_ON_JOB_CLOSE). The host waits for that line before creating anything, so every WebView2 process is in the job.
  - stdin EOF (front gone) → the host closes itself.
- **Behaviour (same contract as section 10):**
  - follows the game client rect (30 ms timer, per-monitor DPI v2, 1180×760 DIP clamped to 94 %);
  - hidden when the game is minimised, not in front, or in exclusive fullscreen;
  - closes when the game window is gone;
  - Esc/× in the page call `chrome.webview.postMessage('close')` straight to the host;
  - on close it hides first (Windows activates the owner, so no synthetic input), disposes WebView2, deletes the user data folder and exits.
  - Game window: reads only (IsWindow, IsIconic, GetClientRect, ClientToScreen, GetDpiForWindow, GetForegroundWindow, GetAncestor).
- **Chain** (`store_overlay.install`): store-host → Edge app-mode overlay (section 10) → browser tab (section 9).
  - No game window or exclusive fullscreen go straight to the tab.
  - Stale `store-host-*` / `store-overlay-*` folders under `logs/store-overlay/` are removed when the front starts.
- **Page:** a 新製 FFXIV-style scrollbar (dark groove, gold-edged rounded thumb, no arrows; `::-webkit-scrollbar`, with `scrollbar-color` removed so Chromium uses it). The host close path is added. The section-9 tests still pass (70).

### 11.2 Criteria
| Criterion | Status |
|---|---|
| Own window, no title-strip hack or cropping | Test: window of store-host.exe, popup + tool window, owner = dummy, no region; screenshots `build/overlay-shots/host-open.png`, `host-scrolled.png` |
| Lock-down settings | Static (Program.cs). The context menu, dev tools and zoom keys cannot be exercised without input. |
| Only our exact origin | Test: other-origin navigation and window.open cancelled (`nav-blocked`), navigation request 403 (`req-blocked`), other-origin fetch/img stopped (CSP first), trap listener got 0 requests, page still on our origin |
| Toggle via /api/overlay, ping exe, chat | Test: POST api/overlay close → closed. Chain check: the host is first when the exe is beside the front; no game window → browser. The ping exe path is unchanged from section 10. **Live:** V1/V2 |
| Follows move/resize/DPI | Test: move+resize followed. DPI and multi-monitor: static (physical px, per-monitor v2). **Live:** V3 |
| Hidden when minimised / not in front; never over other apps | Test: hidden while minimised and shown again. Static: owned, not topmost, hidden when neither the game nor the host is foreground. **Live:** alt-tab |
| Esc/× close; focus returns without synthetic input | Test: an Esc DOM event inside our page closes the host; the foreground after close is the dummy |
| Closes when the game window is gone or the front tells it | Test: WM_CLOSE to the dummy → `closed game-gone`; `close` line → closed |
| Token not on the command line; lifetime tied to the front | Test: args have no token. stdin EOF → the host exits by itself and removes its folder. All host + WebView2 processes are in the job (7). |
| No leftover processes or temp dir | Test: no store-host/msedgewebview2 process with our folder after the run; no `store-host-*` folder |
| Exclusive fullscreen → fallback | Static (SHQueryUserNotificationState == 3 in front and host). **Live:** V4 |

### 11.3 Tests (engineering only)
- `test_store_host.py --host <dir> [--shot DIR]`: 34 PASS. It uses a dummy window, a store server and a trap listener on random loopback ports, and runs 4 host launches (Esc, API close, stdin EOF, game gone).
- `tools/check_page_hooks.py`: 31 PASS.
  - Sections 8/9/10 are present in the real tree as merged.
  - Overlay chain: the host is first when present; no game window falls back to the browser.
  - The ping and the wrong-token API, and the overlay-off browser path.
- `test_store_overlay.py` (section 10, Edge fallback): 26 PASS. `test_store_web.py`: 70 PASS.

### 11.4 Copy list and build (tools/hooks_host.py)
- Copy:
  - `drop/tools/store/store-host/Program.cs` → `tools/store/store-host/`
  - `drop/tools/store/build_store_host.py` → `tools/store/`
  - `drop/work/original-client-run/store_host.py`, `test_store_host.py` → `work/original-client-run/`
  - replace `store_overlay.py`, `store_web.py`, `store-web-src/`
- Build locally: `python -I -B tools/store/build_store_host.py` (default out `work/original-client-run/store-host/`, default package dir `work/lane-store-impl/third-party/webview2`).
  - The output holds store-host.exe plus the 3 DLLs, the licence/notice and `store-host.build.json` (source, output and DLL sha256).
  - Lane build: source 578e063e…, exe 42d6da74…, 18944 B.
- `work/` is git-ignored as a whole, so the exe and the third-party DLLs never enter Git. Only the C#/Python sources go under `tools/`.
- No edit to bridge_front.py or launch_mem.py.

### 11.5 Live measurements (OF_STORE=1 OF_STORE_WEB=1 OF_STORE_OVERLAY=1, host and ping built)
These are V1–V5 of section 10.6, with the front log expected to say `STORE web overlay open (host)`. Also:
- **H1** Right-click, Ctrl+Shift+I, F12, Ctrl+wheel and Ctrl+P in the page: nothing happens.
- **H2** Kill the front process with the overlay open: store-host.exe and its msedgewebview2.exe disappear, and the stale folder is removed at the next front start.

### 11.6 Risks compared with the Edge path
- **Better:**
  - the window is ours (no title strip, no region, no class-name dependence on Edge's UI);
  - real per-request origin filtering instead of a proxy;
  - no profile or first-run state of the user's browser;
  - the token stays off the command line;
  - Esc/× close inside the process.
- **New:** a third-party binary (Microsoft, signed, pinned 1.0.4370.26, hashes checked at build) and a dependence on the WebView2 Runtime being installed. Without the runtime or the exe, the chain falls back to Edge, then to the tab.
- **Same as Edge:**
  - The runtime updates itself (Evergreen). The loader API is stable, but a future runtime could change behaviour; pin with a fixed-version runtime only if that happens.
  - The game has no keyboard input while the host has focus (intended).
  - Exclusive-fullscreen detection relies on SHQueryUserNotificationState.
- **Runtime-internal traffic** is not covered by WebResourceRequested; it is reduced by the browser arguments above (INF; not measured with a network monitor).
- **Price review (asked with this delta; no change made):** see the store pricing note in the final report and section 11.7.

### 11.7 Price distribution (catalogue.json, owner rule check)
- Every category has one IC price: outfit piece 80, mount 1000, minion 200, emote 400, facewear 100, hairstyle 200 (held), orchestrion 120 (held).
- Sold: outfit pieces 386 (all 80), mounts 70, minions 111, emotes 42, facewear 7. Try-on sets: 214, priced as the sum of their sold pieces = 80–480 (400 ×79, 240 ×65, 320 ×41, 160 ×24, 80 ×4, 480 ×1).
- **Why:** the owner's rule (docs/original-client-store.md 改編設計 4 and line 68):
  - gift/promo items take the average price of their category, which is that single price;
  - other items would use their real store price tier if local data has one. It has none: line 30 says 「本機沒有任何商城價格」, and a re-search of docs, lane-store* and the world evidence pack found no Mog Station price.
- **Coarseness, from local data (SHEET EquipSlotCategory):** of the 386 pieces, 356 occupy one slot, 20 also block one more slot, and 10 are one-item full outfits blocking 3 more slots (e.g. 敏菲利亞套裝, 伊達衣裝, 首席機工師套裝). Those cost 80, while a 5-piece set costs 400.
- **Proposed IC refinement (not applied; owner decides):** outfit price = 80 × slots covered (slots + blocked), so 30 items rise to 160/320. Sets keep summing their pieces. Gift items keep using the category average, which then becomes the mean of that category.
