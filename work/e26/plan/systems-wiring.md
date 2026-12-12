# Systems packs and Heavensward proposal: applicability and wiring review

Date 2026-12-12. Main HEAD acecb36 (working tree dirty with other agents' files; no src/tests file was dirty). Read-only review: only `git apply --check` (working tree) and sequential `git apply` in scratch copies under the session scratchpad. Nothing was built or run (no .NET, no suites, no front, no client).
Labels: MEASURED = observed in this review (command result or file:line), INFERRED = read from patch text or docs, OPEN = unknown. Statements in Codex files (base commits, "n/n passed") are Codex claims, not re-measured here.

## 0. Method and headline

- MEASURED: `git apply --check` against current main succeeds for all 8 original system patches, the 3 default-off replacements, `arr-base/round2-duties/result-rule/result-rule.patch`, and the 27 hw-base apply-order patches (applied in order into an empty tree: 27/27 ok).
- MEASURED: sequential apply in a scratch copy of the 3 Quests/Travel files: original teleport -> mounts -> shops: ok; default-off teleport -> mounts -> shops: ok. So the shared `RunService.Travel.cs` and `tests/Reimagined.Travel.Checks/Program.cs` hunks of packs 4 and 5 coexist (matches the pack-order note).
- MEASURED: the 140-patch merged order in work/codex/expansion-handoff/verification.json (ARR result-rule + 5 expansions) applies 140/140 into an empty tree, 234 target files, 0 collide with files existing in main, and only 1 target is under src/ (DutyQuestResults.cs). No patch edits an existing main file apart from packs 3, 4, 5.
- Patch bases are all old (3c5cfe3, 586272e, 9966cff, b9e6691, c4bdf6d, 6bd6413, 17d39ba...). Applying cleanly to acecb36 only means the touched lines did not move. Codex's pass counts (Quests 56/56, Travel 32/32, Crafting 9/9, Gathering 14/14, minion 4/4) were produced on its own copies, not on current main: they must be re-run after merging (OPEN).
- Key structural fact: none of the eight packs has any host or front entry point. The 5 pure-rule packs (housing, gold-saucer, repair are Python; crafting, gathering are C#) are libraries with no caller; packs 3/4/5 modify existing methods that the OriginalFront already calls. Nothing is wired into the front's wire protocol (work/original-client-run) for these systems; the client-side windows/opcodes for them are unverified (OPEN, only live-checklist.md files exist).

## 1. The eight packs (apply-order.md in work/codex/systems/handoff)

Default-off switch convention: there is no config or env switch in any pack. Default-off is "no caller" for new modules, and "bool overload, false by default" for the three default-off variants. The front's existing convention is `OF_*` environment switches unset in work/e14/run-suites.sh (INFERRED from run-suites.sh lines 11-30). Names marked PROPOSED below are my suggestion, not in any Codex file.

### 1 Housing (work/codex/systems/housing)
- Content: rules.patch adds one new file `housing.py` (41 lines) at the repo ROOT: Estate with claim(actor, plot, vacant), travel, place(actor, token, item, position, inventory, catalog, allowed), retrieve. Data: out/catalog.json (116K) from HousingFurniture/HousingYardObject/HousingLandSet; check.py, extract.py, replay.py; spec and live-checklist.
- Applies: yes (new file only).
- Missing hooks: everything. No Python caller, no .NET equivalent, no persistence of owned plots in Career/SaveStore, no client wire for entering a plot or placing furniture; identity, inventory and geometry are supplied by the caller by design (INFERRED, README). Housing area zones are not loaded by territory data (OPEN).
- Switch: none; PROPOSED `OF_HOUSING`.
- Tests shipped: check.py (own Python harness: single owner, catalog, navigation, bounds rejection, inventory conservation, replay). Not run here.
- Risks: new file lands at repo root `housing.py` (name collision / path pollution; relocate to tools/ or a package before applying); Python-only while rules of record are .NET; no purchase price source verified (see round25-prices folder, not reviewed); no client evidence.

### 2 Gold Saucer (gold-saucer)
- Content: rules.patch adds `saucer.py` (135 lines) at repo root: weekly-match, MiniTicket reveal/settle, paired flips, ordered play, BasicMatch (Triple Triad basic rules, solo NPC move). Data out/catalog.json (449 cards). Subfolders activities, cards-tickets, r10-racing, round25-* exist (not reviewed).
- Applies: yes. Missing hooks: no front caller, no card inventory (owned cards) in character state, no ticket/MGP currency, no client wire for the Triple Triad window; payout values in tests are fake (README says real odds unmeasured).
- Switch: none; PROPOSED `OF_SAUCER`.
- Tests: check.py (rules 4/6/8, 9 moves, directions, ties, deterministic NPC). Not run here.
- Risks: root-level file; "settlement uses a one-time transaction" relies on the caller supplying the operation id; real prize rates OPEN; the whole system is far from the 2.0 MSQ priority.

### 3 Shops (shops)
- Content: shops.patch edits `src/Reimagined.Runs/RunService.Quests.cs` (+2) and `tests/Reimagined.Quests.Checks/Program.cs` (+4). Original: buyback validated against a known shop id. Data out/GilShop*.json (1.5M), SpecialShop.json, sample. Special-shop exchange columns still OPEN (README).
- Applies: yes (original and default-off). Default-off (handoff/default-off/shops.patch, 8+/1- and 5+/1-): keeps `ShopBuyback(op, shopId, index)` legacy behaviour and adds overload `ShopBuyback(op, shopId, index, bool validateShop)`; enabled mode uses distinct op kind "shop-buyback-validated" and returns `unknown-shop` / `shops-unavailable`.
- Hook needed: the single existing caller src/Reimagined.OriginalFront/QuestHost.cs:128 must be changed to pass `validateShop` from a host-owned switch (never from client data). The caller already exists, so this is a one-line host change (MEASURED line, change itself OPEN).
- Switch: bool parameter `validateShop`; PROPOSED env `OF_SHOP_BUYBACK_VALIDATE`.
- Tests: Quests.Checks +cases (default keeps `bad-index`; enabled gives `unknown-shop`, gil and buyback row preserved; valid shop completes). Claimed Quests 56/56 on Codex copy. Must be re-run: Quests.Checks is a long suite.
- Risks: LOW. Use the default-off variant, never the original (original changes behaviour for all existing callers). Does not touch real shop windows; client buyback behaviour not verified against the original client.

### 4 Teleport (teleport)
- Content: teleport.patch edits `RunService.Travel.cs` (+2) and `Travel.Checks/Program.cs` (+3): reject an aethernet jump whose source aetheryte is not in the character's current territory. Default-off variant: overload `Aethernet(op, fromId, toId, ctx, bool validateSource)`, op kind "travel-aethernet-validated", error `wrong-source-territory`; uses `ctx.Territory` else `career.TownLocation.TerritoryId`.
- Applies: yes, and stacks with pack 5 (MEASURED, both variants).
- Hook needed: src/Reimagined.OriginalFront/TravelHost.cs:112 (`"aethernet" => runs.Aethernet(op(what), I("from"), I("to"), c)`) must pass the flag. The ctx `c` comes from `Ctx()` (TravelHost.cs:96); whether it carries the real client territory in all states is OPEN (TravelCtx(Territory, InCombat, Indoors) at ClientTravel.cs:119; fallback to TownLocation when 0).
- Switch: `validateSource`; PROPOSED `OF_AETHERNET_VALIDATE_SOURCE`.
- Tests: Travel.Checks +cases; claimed 30/30 (original) / 32/32 combined. Re-run required.
- Risks: LOW-MEDIUM: a stale ctx.Territory could wrongly reject a legal jump in the real client; keep off until a client-side measurement of ctx.Territory at aethernet use.

### 5 Mounts and minions (mounts)
- Content: mounts.patch edits `RunService.Travel.cs` (+8/-1) and `Travel.Checks` (+12); plus check-minions.py (4 minion flow checks), extract.py, out/. Behaviour: entering water dismounts the character's mount and passengers. Default-off variant: overload `Water(op, mode, diveAllowed, fromFlight, bool releasePartyMounts)`; companion independent mounts cleared, released members returned; distinct op kind.
- Applies: yes, with pack 4 (MEASURED).
- Hook needed: TravelHost.cs:121 (`"water" => runs.Water(op(what), mode, diveAllowed, fromFlight)`) must pass the flag; front message "water" and its fromFlight (OF_DIVE=1) path already exist (comment on that line).
- Switch: `releasePartyMounts`; PROPOSED `OF_WATER_RELEASE_PARTY_MOUNTS`.
- Tests: Travel.Checks `swimming_party_mount_release_is_opt_in` (both modes); check-minions.py is Python and calls .NET through its own harness (INFERRED); not run here.
- Risks: LOW; minion visible state and ownership "unowned minion refused" are rule-only; the actual minion UI/summon opcodes are not verified in the client (OPEN). The AI party recruiting model (members join only when content needs a party) means CompanionMounts is rarely populated, so benefit is small.

### 6 Crafting (crafting)
- Content: crafting.patch adds `src/Reimagined.Runs/CraftingRules.cs` (72), new test project `tests/Reimagined.Crafting.Checks` (Program.cs 44 + csproj 12). API: CraftRecipe, CraftAttempt (Phase), CraftingRules(recipes, InventoryRules).Start / Cancel / CompleteNormal (materials, crystals, yield, job check; cancel and failure rollback; once-only credit). Data out/recipes.json: only 3 recipes (ids 1,2,3) (MEASURED, file is 187 lines); the full Recipe table is not extracted.
- Applies: yes.
- Hooks missing: no front/host verb; no CraftAttempt persistence in Career/SaveStore; no recipe loader from data/original-client (no recipe table exists there, MEASURED by `ls data/original-client`); no experience/progress/quality/durability maths (explicitly OPEN: only "normal quality" completion); no client wire for the Synthesis window, crafting actions or crafting log (OPEN). Depends on `InventoryRules`/`ClientInventory` which exist (ClientInventory.cs:112).
- Switch: none; PROPOSED `OF_CRAFT`; host opt-in only.
- Tests: Crafting.Checks 9/9 claimed. New csproj must be added to the suite runner (work/e14/run-suites.sh builds per project; no .sln in the repo root, MEASURED `ls *.sln` empty).
- Risks: MEDIUM-LOW: new project and new file only, no behaviour change; value is limited until the full recipe table, craft actions and a client window are available. Real craft success/quality/exp formulas unknown.

### 7 Repair and materia (repair)
- Content: rules.patch adds `repair.py` (42 lines) at repo root: npc() fee and condition to full, personal() (job level, dark matter stock, target), regular_slot() for materia. Data out/catalog.json (4.3M, equipment/dark matter/materia rows).
- Applies: yes. Hooks missing: no durability (condition) field in the .NET inventory/equipment model checked here (OPEN: not grep-verified), no front caller, no repair or materia window wire, no fee table (price formula unmeasured; "quote, gain, success rates OPEN"). Python only.
- Switch: none; PROPOSED `OF_REPAIR`.
- Tests: check.py (NPC full condition, personal guards, slot capacity); fake inputs. Not run here.
- Risks: root-level file; durability decay (when items lose condition) is not part of this pack, so repair would have nothing to repair until the combat/death side produces it; forbidden-melding cost OPEN.

### 8 Gathering (gathering)
- Content: gathering.patch adds `src/Reimagined.Runs/GatheringRules.cs` (76) plus new test project `tests/Reimagined.Gathering.Checks` (38 + 12). API: GatherPoint, GatherVisit, GatheringJournal (discovered rows), GatheringRules.Open / Select / Resolve; single credit, cancel, depletion, full bag. Data out/points.json: 3 sample nodes (164 lines).
- Applies: yes. The patch notes it preserves `data/original-client/items/items.json`; it expects the item catalog already in main (exists, `items/` folder present).
- Hooks missing: no node spawn/EObj binding in the front (instances come from the caller: `Open(visit, point, instance, territory, toolType, remaining)`), no GatheringJournal persistence, no player job/tool equipped check source, no front verb, no hit-rate/yield/respawn data (OPEN), no client window evidence.
- Switch: none; PROPOSED `OF_GATHER`.
- Tests: Gathering.Checks 14/14 claimed; new csproj, same runner note as pack 6.
- Risks: LOW (additive); real value needs a gathering-point placement table (node positions) which only exists for 3 nodes.

## 2. Heavensward proposal (work/codex/hw-base)

- Contents of apply-order.md: 27 layers, all proposals (data/tools only, enabled=false): 01-definitions (94 quest definitions, 403 stages), 02-post-definitions (44 more, 219 stages; 138 total, ids 67116..67895 range), 03-abilities x10 (tools/hw-quest-observations: scene-order, eobj, event-enemy, quest-battle, instance-duty, data, kill-binding, kill-k2, emote, event-npc), 03-duty-results x14 (CFC 31/34/37/38/39/60/86/88/90/141/169/171/182/219 for 13 MSQ quests; data under data/original-client/proposals/hw-duties), 05-jobs-systems jobs-flight (Machinist 67645->67232, Dark Knight 67646->67589, Astrologian 67659->67548 unlock proposals and six flight zones; tools/hw-jobs-and-flight).
- MEASURED: 27/27 apply in order on an empty tree; 95 new files (data/original-client/proposals/hw-duties 28 files, data/original-client/quests/proposals 3, tools/*); no file collides with main, none edits an existing file, no src change in the 27.
- Hard dependency: the 14 cfc-* layers need ARR `DutyQuestResults.cs` (arr-base/round2-duties/result-rule/result-rule.patch, 47 lines, applies, MEASURED) first; Replay.cs checks against `DutySession` (ClientDuties.cs:80, exists) and `QuestCatalog.Load` (ClientQuests.cs). DutyQuestResults is NOT in main (MEASURED: no match in src).
- Hooks needed (none exist): (a) host loader for data/original-client/quests/proposals/hw-300-definitions.json and the 2nd file: currently `playable.json` is the loaded set and the loader ignores `enabled`, so isolation depends only on the path (README). (b) `ClientQuests.FrontServedCapabilities` (ClientQuests.cs:101) currently lists {guild-join, scene-zone-move, hand-over, cutscene}; AcceptBlock/accept path at ClientQuests.cs:112 refuses any quest whose capabilities are not all in that set, so all 138 HW quests stay blocked even if loaded, which is correct until each capability has front support (88+51 stages unresolved per READMEs). (c) the DutyQuestResults host call where a duty ends (Duty finish in Program.cs); (d) a real-world dungeon scene/instance (CFC) entry that exists in data/original-client/duties: README says the 14 CFC ids are "registered":false in the duty index. (e) job unlock/flight: no flight system, no job change path in the front (OPEN).
- Switch: layers carry per-row `enabled:false`, no global switch. PROPOSED `OF_HW_QUESTS` (load proposals) plus a per-capability allowlist.
- Tests shipped: verify.py (01/02), build.py, observation.py, Replay.cs (14 positive, 86 stage refusals), verified.json bases dced077/6309eb3 (Codex claims; not re-run).
- Not in apply-order, so not covered by the 27: ~25 sibling folders (67153-service, 67171-service, 67205-service, ...-intro, multi-talk, eleven-talks, etc.). They contain `walk.patch`/`plan.patch` that add 23 src/Reimagined.Runs/*.cs files (ObservedWalk.cs, WalkKey.cs, ... Journey.cs) referencing types missing from main (MEASURED absent: StoryDuty, PairedAdmission, PhysicalDuty, DutyTurnIn, DutyObjective, SceneActor, RouteKey, OpeningVisit, WalkPlan). `67153-service/walk.patch` itself applies (new file ObservedWalk.cs, 135 lines) but would not compile alone. The needed types come from work/codex/expansion-handoff patches (duty-admission, duty-physical-entry, duty-turn-in, direct-start, duty-service, duty-evidence...: each `--check` ok on main, MEASURED, INFERRED as the type source). Do not apply these now.
- Risks: HIGH mismatch with priority: current priority is 2.0 MSQ + class quests (memory: priority-2-0-msq-and-class-quests); HW definitions are data-only proposals that cannot run until the capability/duty bridge is built. Names (quest, NPC, enemy) in them were not re-verified here against TC data. Duty CFCs are unregistered in our duty index. Merging 138 quests into the catalog would raise coverage counts without playable evidence (do not count them).

## 3. Recommended order

Principle: wire only what a 2.0 playthrough touches, smallest behavioural surface first, every step flag-off by default and verified in the same change; keep new code out of repo root.

1. Shops (default-off variant) + Teleport (default-off) + Mounts (default-off): all three are tiny overloads on methods the front already calls (QuestHost.cs:128, TravelHost.cs:112/121). Apply the three default-off patches in that order (they stack cleanly), add host switches `OF_SHOP_BUYBACK_VALIDATE`, `OF_AETHERNET_VALIDATE_SOURCE`, `OF_WATER_RELEASE_PARTY_MOUNTS` (unset in run-suites.sh like the other OF_* switches), run Quests.Checks and Travel.Checks once, then a client check of buyback with a stale shop id, an aethernet jump across zones, and entering water while mounted. Do not use the original (non-default-off) variants.
2. Repair (pack 7) and 3. Housing (1), Gold Saucer (2): not before there is a client-verified window and a persistence slot; relocate the three Python files from repo root first. Repair is the only one of the three tied to normal play (equipment condition), so it goes first among them, but only after a durability field and decay source are confirmed (OPEN).
4. Crafting (6) and Gathering (8): additive C#, safe to merge as library plus tests (add the two csprojs to run-suites.sh), but give no user-visible value until the full Recipe table / node placement table, the persistence slot and the client windows exist. Merge only when a vertical slice (one recipe or one node, end to end in the client) is scheduled.
5. Heavensward: defer. If done, first merge ARR result-rule.patch (DutyQuestResults) because the cfc layers need it, then the 27 layers as data-only (still not loaded), then build the loader/capability bridge for one quest as a pilot. Skip the 23 src .cs files until the expansion-handoff duty types are decided. Keep 2.0 MSQ coverage tables unchanged by HW proposals.

Pre-merge checklist for any pack: re-run `git apply --check` on the then-current HEAD; run the touched Checks suite (Quests/Travel/Crafting/Gathering) on main, not on Codex copies; record in docs/tasks.md the coverage as "rule-only, no client evidence" until a live run exists.
