# sys-shops lane (patch lane; main tree untouched; NOT queued for integration)

## Finding first
- MEASURED: gil shops are already live in main. QuestHost.cs `shop-op` (buy / sell / buyback / list) -> RunService.Quests.cs ShopBuy / ShopSell / ShopBuyback; catalog loaded in OriginalFront/Program.cs:181 from data/original-client/items/shops.json. The Codex pack (work/codex/systems/shops) only adds one hardening: buy-back refuses an unknown shop id. Special-shop (exchange) is NOT implemented anywhere.
- Must exist first before this is worth integrating: nothing blocks it technically (the caller exists); value is low until a live check of buy-back with a stale shop id. Special shop needs the TC SpecialShop column order (OPEN) before any code.

## Files
- sys-shops-0001.patch: 5 NEW files, `git apply --check` OK on HEAD bdae5af (MEASURED).
  - src/Reimagined.Runs/RunService.ShopGuard.cs: partial RunService.ShopBuybackChecked(op, shopId, index, validateShop). false = exactly ShopBuyback. true = "shops-unavailable" / "unknown-shop" refusal (own op kind "shop-buyback-validated", gil and list untouched) else the unchanged ShopBuyback.
  - src/Reimagined.OriginalFront/ShopSwitch.cs: host-owned switch, env OF_SHOP_BUYBACK_VALIDATE, only the exact value "1" enables.
  - tests/Reimagined.ShopGuard.Checks/ (csproj + Program.cs, 6 checks).
  - data/original-client/e27-sys-shops/register.json: switch, files, open items for the integrator.
- sys-shops-0002-hook-reference.patch: edits QuestHost.cs (shop-op buyback call -> ShopBuybackChecked(..., ShopSwitch.BuybackValidate)). Reference for the integrator, not part of the new-file set. `git apply --check` OK alone and after 0001 (MEASURED). Written from HEAD's QuestHost.cs; the working tree copy is dirty, re-check at merge.
- Default-off: until 0002 is applied nothing calls the new method; after it, unset env = legacy behaviour.

## Packets involved (what our docs know)
- Shop window is event handler 0x4xxxx (GilShop 262144..263290, 1107 rows): docs/original-client-event-packets.md:180, 276 (6b). Sell returns [2, container, slot] on EventReturn 486 (MEASURED play-1796683808 per code comment, event_flow.py ~1089). Buy [1,index,qty]; buyback [3,index] is REFERENCE (Kawari) / INFERRED. Carrier for buy/sell reply (yield 147-family vs return 710-family, resume vs EventPlay) is U3, OPEN (event-packets.md:365). Log row 1687 "以Gil的價格買入了「」×" (event-packets.md:286). Gil/item updates reuse docs/original-client-inventory-packets.md (835, 836 type 6, 596, 464, 488 family).

## Evidence
- MEASURED: the call sites and the catalog are as stated above (file:line from this session). Codex README claims Quests.Checks 47/47 on its copy; the Codex default-off patch applies to HEAD (`git apply --check` OK).
- INFERRED: buy-back list shared across valid shops mirrors the original ("one list for every gil shop", code comment in RunService.Quests.cs); not client-verified.
- OPEN: SpecialShop (1427 rows; provided schema 2052 cols vs TC EXH 2051 cols, recipe/currency/quality/condition unproven; exchange must not deduct), questGate enforcement (only a note, IC-SHOP-GATE-1), 39 GilShopItem lines with unresolved price, durability on buy-back (restored as new), client behaviour of buy-back with a stale shop id.

## Ran / not ran
- RAN (scratch copy outside the repo, HEAD src/Reimagined.Runs + the 5 new files, bundled dotnet, private artifacts path, project data read-only via REIMAGINED_PROJECT): ShopGuard.Checks 6/6 PASS (default env off, legacy path, unknown-shop refusal keeps gil/list, valid shop completes, bad-index, shops-unavailable, idempotent refusal). Engineering only.
- NOT RAN: Quests.Checks / any existing suite, QuestHost hook compile (0002), the client, run-suites.sh. The new csproj must be added to the suite runner by the integrator.

## Live-session questions
1. Does the client send buy-back [3,index] with the shop id of the open window, and what does it show after "unknown-shop"?
2. Is the buy-back list really shared across shops and cleared on area change?
3. Which carrier does the shop reply need (U3)?
