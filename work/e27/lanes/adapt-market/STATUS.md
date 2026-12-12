# adapt-market STATUS

**Lane:** NPC-simulated market board (改編, owner decision 2026-12-12). This is an engineering-check result. Nothing here ran against the original client, and no client behaviour is claimed.

## Deliverables

All deliverables are in `work/e27/lanes/adapt-market/`.

**`e27-adapt-market-1-core.patch`** (7 new files, LF, standalone, `git apply --check` from the repo root: OK):
- `data/original-client/e27-adapt-market/market-items.json`
  - 16,412 rows of ids and numbers only (468 KB).
  - Each row: [id, ItemSearchCategory, StackSize, PriceMid, PriceLow, CanBeHq, lowest GilShop price].
  - Also holds the seller label (Addon 532 「僱員」) and source sha256 values.
- `tools/original-client/e27-adapt-market/build_market_items.py`: builder. `--check` confirms that a rebuild equals the committed file.
- `src/Reimagined.Runs/E27AdaptMarket.cs`: pure rules.
  - Contents: catalogue loader, pricing bands, the deterministic generator (FNV-1a seed plus SplitMix64), board, history, buy/list/withdraw/reprice/collect, simulated buyers, and the `E27MarketState` persistence class.
  - It has no clock, no I/O beyond the loader, and no inventory access.
- `tests/Reimagined.E27AdaptMarket.Checks/`: offline replay, 13 checks.
- `work/original-client-run/e27_adapt_market_flow.py`: front chat parser and result-to-packet steps, using the existing 835 and SystemLogMessage builders.
- `work/original-client-run/test_e27_adapt_market_flow.py`: 16 checks.

**`e27-adapt-market-2-glue.patch`** (4 new files; `git apply --check`: OK). Both source files are under `#if E27_ADAPT_MARKET`, so the patch is also inert without hooks. Hooks H1a to H1c turn it on.

Commit a071209f already holds an earlier draft of this folder. The two patch files above are the revised versions: status op, the damaged-gear refusal, `#if` guards, the live shops.json check, and the prune / last-tick fixes.
- `src/Reimagined.Runs/RunService.E27AdaptMarket.cs`: receipted operations. Each one changes gil, bag and market state together in a single `store.Mutate`.
- `src/Reimagined.OriginalFront/E27AdaptMarketHost.cs`: the `market-op` / `market-result` JSON contract and the LogMessage row mapping.
- `tests/Reimagined.E27AdaptMarket.Glue.Checks/`: 5 checks against a real save, including reload, receipt replay and the status op.

**Docs:** `DESIGN.md` (Traditional Chinese, decisions first, 改編 marked), `HOOKS.md` (10 one-line hooks: H1a–c, H2–H8), this file.

## Switches (all default off)

| Switch | Effect |
|---|---|
| `OF_E27_MARKET=1` | Host attaches market-items.json (`E27AdaptMarketHost.Attach`). The front imports `e27_adapt_market_flow` (H5). The chat `market ...` path is live. |
| `OF_E27_MARKET_VIRTUAL_RETAINER=1` | 改編. One virtual retainer, so listing and selling can be played before the retainer system exists. Off means browse and buy only, and listing is refused with LogMessage 491. |

## Evidence

### MEASURED

- **Item sheet source columns.** The builder asserts the schema names for columns 9, 16, 20, 22, 25, 26 and 27. Example values: 4551 治療劑 PriceMid 28 / PriceLow 1 / CanBeHq; 5057 黑鐵錠 68/1; 2 火之碎晶 ItemSearchCategory 58.
- **Market board script.** `data/story/scenes/custom/cmndefmarketboardgridania_00039.json`: CustomTalk 720935, scene 0 calls `isEnableMarketBoard` and then `ItemSearchWidget`. The gate applies only to EObj 2010285 with quest 68817.
- **Retainer scripts.**
  - `cmndefretainermarketregister_00581.json` (CustomTalk 721477): MarketRegister and OnScene_MarketSellTaxRate. Its tax text is 「出售道具時交納的稅金為成交價格的<n>%」.
  - `cmndefretainerbell_00544.json`: OpenMarketFromPlayer and OpenMarketFromRetainer.
- **Tax text.** HowToPage_0_tc.exd: 「賣出道具時，成交價格的5%會作為稅金上繳。」. Addon purchase dialog strings in order: 數量 / 單價 / 個 / 合計 / 間接稅（%）/ 確定.
- **Addon labels.** 532 「僱員」, 548 「市場」, 1956 「僱員名」, 1977 「市場中最近的交易履歷」.
- **LogMessage rows.** 384–399, 420, 462–468, 490–499, 734/735, 742, 745/748, 746, 4249, 4526, 4578, 5756. Texts are quoted in DESIGN.md §6.
- **Server opcodes.** See the packet table below.
- **Vendor sell price.** `RunService.ShopSell` pays PriceLow for NQ and HQ (src/Reimagined.Runs/RunService.Quests.cs:316, 335).
- **Eorzea time formula.** work/original-client-run/weather_front.py:10-20.

### INFERRED

- Only items with ItemSearchCategory > 0 are marketable.
- A purchase buys the whole listing.
- 20 listings per retainer.
- Sale proceeds go to the retainer's gil. This one is supported by the LogMessage 4578 text.
- The LogMessage parameter order.

### IC (implementation_choice)

- IC-MKT-PRICE-1: the price formula.
- IC-MKT-ASK-1: generator counts, HQ share, quantity bands.
- IC-MKT-SALE-1: buyer probabilities, daily demand, the 1400 s tick, the 432-tick catch-up.
- Tax is rounded down.
- A withdrawn stack returns at full condition.

### OPEN

- The buyer-side 間接稅 rate (default 0).
- City tax reductions (GetMarketSellTaxRates).
- Retainer names. CharaMakeName is a candidate but its use is unverified, so the neutral label 「僱員」 is used.
- Buyer names in the history (left empty).
- Crafting arbitrage. There is no recipe data; daily demand caps it.
- The EObj placements of the market boards.
- 1,977 marketable rows are not in items.json. The board lists them, but buying them is always refused as unknown-item.
- Crystals (container 2001) cannot be listed: listing reads bag slots only (containers 0–3).
- HQ bids can exceed the NQ gil-shop price. This is no loop today, because gil shops add NQ only (RunService.Quests.cs:305). It becomes one to check when crafting can turn NQ inputs into HQ.
- History shows 20 rows: the player's own entries first, then up to 20 simulated rows.

## Market-board packets

TC 7.3 server packets, from data/original-client/opcodes-tc-7.3.json. Each is labelled "verified" by name and dispatcher slot, but every `recorded_payload_size` is null.

| Opcode | Name | Line | Layout |
|---|---|---|---|
| 146 | MarketBoardPurchase | 499 | OPEN |
| 362 | MarketBoardItemListing | 2146 | OPEN |
| 381 | ItemMarketBoardInfo | 2279 | OPEN |
| 493 | MarketBoardItemListingHistory | 3149 | OPEN |
| 923 | MarketBoardItemListingCount | 6541 | OPEN |
| 993 | MarketBoardSearchResult | 7097 | OPEN |
| 693 | RetainerInformation | 4716 | OPEN; nothing answers it (docs/original-client-features.md:233) |
| 16 / 23 | UpdateRetainerSlotsReply / DistRetainerInfo | 61 / 64 | 23 is sent as 536 zero bytes by the lobby (open-retainer STATUS) |

TC client packets:

- **544** MarketBoardPurchaseHandler (lines 8346 and 8357): two send sites, 8 bytes each. The label is a conflict, since Kawari BuyMarketBoardItem is 40 B. Lead (INFERRED): the two 8 B sends match Kawari's two 8 B item/offers requests (ReuqestMarketBoardItem 237/8, RequestMarketBoardOffers 205/8), not the purchase.
- **896** (work/feature-audit/cand.txt:15): the only 136 B client opcode, a size-only match for Kawari RequestMarketBoardItems. INFERRED.
- **188** SetSearchInfoHandler: also 8 B; not market.
- **Not found in TC:** the search request, the buy request and the purchase answer are OPEN.

Kawari reference (Global opcodes, not TC; names and sizes only, from work/original-client-study/web/kawari_opcodes.yml; `marketboard.rs` is named in kawari_tree.json but not present locally):

| Kawari name | Opcode / size | yml line |
|---|---|---|
| MarketBoardItems | 349 / 176 | 530 |
| MarketBoardOfferings | 355 / 1448 | 790 |
| MarketBoardHistory | 986 / 968 | 786 |
| MarketBoardHits | 680 / 8 | 794 |
| BoughtMarketBoardItem | 363 / 16 | 818 |
| RequestMarketBoardItems | 350 / 136 | 1091 |
| BuyMarketBoardItem | 337 / 40 | 1239 |
| RetainerInfo | 197 / 80 | 630 |
| RetainerInfoEnd | 274 / 24 | 634 |

Inventory: operation kinds 0x170..0x194 are the "retainer, market, gearset, armoury and housing" paths and are not named (docs/original-client-inventory-packets.md:246). No packet builder was written: nothing is sent to the client except the existing 835 and SystemLogMessage.

## What I ran

All runs used scratch `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/mkt`, the venv Python with `-I -B -X utf8`, and dotnet through work/engine_route with a private `--artifacts-path`.

- **Builder.** Wrote the data file. In a clean copy, after `git apply` of patch 1: `--check` → `market-items rebuild == committed: True`.
- **Clean copy, both patches, no hooks.**
  - `dotnet build src/Reimagined.OriginalFront`: 0 errors, 0 warnings.
  - Core checks: `13 checks, 0 failed`. They cover:
    - every row's band invariants;
    - the NQ bid against all 14,237 priced lines of the live shops.json;
    - 5,446,621 generated listings over 60 days inside their bands;
    - 331,256 adversarial cycles (tax 0), none profitable, best −1 gil;
    - reroll and demand caps;
    - 5% seller tax;
    - no-retainer browse and buy;
    - JSON round trip and replay;
    - limits, including damaged gear (746);
    - catch-up.
  - Python: `16 checks, 0 failed`.
- **Same copy, after H1a to H4.**
  - OriginalFront builds with 0 errors and 0 warnings.
  - Core checks: `13 checks, 0 failed`.
  - Glue checks: `5 checks, 0 failed`. They cover buy with receipt replay, refusals changing nothing, list → reload → sell → collect, withdraw, and the host JSON with LogMessage rows and the status op. The glue run read the repo's data read-only; saves went to scratch.
  - bridge_front.py with H5 to H7: `py_compile` OK.
- **Repo.** `git apply --check` of both patches: OK.
- **Not run:** the suite runner, the game, any listener, any install or download.

## Live measurements needed

Shortest path to the original window:

1. **Open the board.** With the opcode recorder on, walk to a city market board and talk to it (CustomTalk 720935). Record whether the client needs an EventStart/EventPlay answer before `ItemSearchWidget` opens.
2. **Search one category, then one item.** Record the client opcodes and sizes (check 544 ×2 and 896), and every server opcode the client waits for. This fixes the layouts of 923, 362 and 493 (and 993 for search).
3. **Press buy on a listing.** Record the client request and size, and what the client waits for (146, 381, or inventory kinds 0x170..).
4. **Check what the client shows.** Confirm that LogMessage 734/735 and the 835 gil update display correctly from the chat path: parameter order and the gil counter.
5. **Retainer side, after the retainer system exists:** MarketRegister (CustomTalk 721477) and OpenMarketFromRetainer at the bell.

## Top open item

The TC layouts of the market-board server packets (923/362/493/146) and the client requests (544, 896?) are not measured. Until they are, the market is reachable only by chat and not through the original window.

## 2026-12-12 FINAL pass (HEAD f61df076)
- **Review.** REVIEW.md was written. Verdict: integrate, with no code change.
- **Patches.** The `FINAL/` patches are byte-identical to the lane-root patches and apply cleanly at HEAD.
- **Hook applier.** `FINAL/apply_hooks.py` was added; it reads the hook lines from `FINAL/HOOKS.md`.
- **Rerun in an LF scratch copy of HEAD.** Results:
  - builder `--check`: True;
  - core 13/13, glue 5/5, Python 16/16;
  - build with and without hooks: 0 warnings, 0 errors.
- **Built together with adapt-mail.** Clean.
- **Live display item (REVIEW R1).** LogMessage 398 and 399 take a `Town` sheet parameter, which the host leaves empty.
