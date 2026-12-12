# REVIEW adapt-market (2026-12-12, HEAD f61df076)

This is a read-only review. Everything was rerun in a scratch copy of `git -c core.autocrlf=false archive HEAD`.

**Verdict:** integrate. No code change is needed. One display item is added to the live list (R1 below).

## Checked OK
- **Applies cleanly.** Both patches pass `git apply --check` from the repo root. They add new files only: 7 in core and 4 in glue, with no edits. Glue also applies after core.
- **Inert and default-off.**
  - Core adds a pure file to Runs that nothing calls.
  - Glue's two source files are wrapped in `#if E27_ADAPT_MARKET`, which only H1b and H1c define.
  - The host attaches only when `OF_E27_MARKET=1`.
  - Without it, `market-op` gets the `Disabled` reply (H4).
  - The front module is imported only when `OF_E27_MARKET == '1'` (H5).
  - The H1a property is `WhenWritingNull`.
- **Hook anchors.** All 9 occur exactly once, both at HEAD and in the working tree. H1b/H1c use `TreatWarningsAsErrors`, which appears once per csproj.
- **Every price comes from the sheet or is a labelled IC formula.**
  - `market-items.json` holds ids and numbers only. The builder `--check` gives `rebuild == committed: True`, rebuilt from the TC Item sheet and the HEAD `shops.json` (sha 770929…, LF).
  - The band formula is IC-MKT-PRICE-1 (改編, DESIGN.md). Its inputs are PriceMid (col 25), PriceLow (col 26) and the lowest GilShop price.
- **Spot check of 10 random rows** (seed 27) against Item columns 16, 20, 25, 26, 27 and 22:
  - 44379 風景畫：乾燥聖地
  - 24300 管弦樂琴樂譜：決戰σ
  - 25679 白麻治癒騎兵褲
  - 16643 重合金禦敵手鎧
  - 5551 蝙蝠的翅膀
  - 5270 銀沙
  - 21155 風景畫：魔窟離島
  - 29429 伊修加爾德新型制敵上衣
  - 21106 海濱空白隔離牆
  - 34121 伽迦象革游擊坎肩

  All 10 equal the sheet, and none is untradable.
- **Text rows are verbatim.**
  - Seller label: Addon 532 「僱員」. Addon 548 「市場」.
  - Every LogMessage row the host maps was re-read from the TC sheet: 734, 735, 392, 388, 389, 468, 387, 386, 398, 491, 4526, 742, 746, 490, 399, 495, 4249 and 4578. Each text equals the host comment and DESIGN.md.
- **No gil loop.** Selling to a vendor pays at most PriceLow. The simulated NQ bid stays below the cheapest gil-shop price. Buying from the board and relisting loses at least 5%. The core checks run 331,256 adversarial cycles and none is profitable.
  - HQ-from-crafting arbitrage is recorded as OPEN, and crafting is not wired (adapt-crafting-gathering refuses every step).
- **Receipted and atomic.** Each glue operation works on copies and commits gil, bag and market state together in one `store.Mutate`. The glue checks cover refusals changing nothing, receipt replay and reload.
- **No multi-human feature.** Retainer and buyer names are left neutral or empty, because no name source exists (OPEN), so nothing is invented.

## Findings
- **R1 (live check, not a code bug).** LogMessage 398 「開始在〔…〕市場出售物品」 and 399 「停止在〔…〕市場出售物品」 take integer parameter 1 as a row of the `Town` sheet. The raw macro is `02 28 0a ff 05 'Town' e8 02`.
  - The host sends these two rows with an empty `logParams`, so the client will show Town row 0 or nothing in the city slot.
  - Which town to pass needs the market board placement, and the EObj placements are OPEN.
  - Do not invent a city. Check the display live, and pass the Town row of the player's current city once that mapping is verified.
- **R2 (note).** `E27MarketRetainers` is a host-set integer: 1 with `OF_E27_MARKET_VIRTUAL_RETAINER=1`, otherwise 0. When the retainer system (c5-sys-retainers or open-retainer) lands, read the count from its roster and retire the virtual retainer switch.

## Codex
- `work/codex/takeover2/c5-sys-market/STATUS.md` agrees that c5-sys-market is superseded by adapt-market. It brings no alternative rules, and its old `solo-round3/market` is kept as reference only.
- Its doc pointers repeat what STATUS already cites:
  - original-client-features.md :147, :231 and :233;
  - original-client-protocol.md :107, the 544 size conflict;
  - original-client-inventory-packets.md :246.
- So nothing is taken from Codex.
