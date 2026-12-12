# READY: adapt-market (2026-12-12, HEAD f61df076)

## Verdict
**ready.** This is the owner-decided 改編: an NPC-simulated market board. It is default-off and reachable through chat `market ...` only. The original market window needs packets that are still OPEN.

## Codex version
**None.** `work/codex/takeover2/adapt-market/` does not exist. Codex's `takeover2/c5-sys-market/STATUS.md` confirms that c5-sys-market is superseded by this lane and offers no alternative rules. Its old `solo-round3/market` is reference only, and nothing was taken from it.

## Files the patches add
Apply in order. Neither patch edits an existing file.

**`FINAL/e27-adapt-market-1-core.patch`** (7 new files, sha256 015637aa…8741):
- data/original-client/e27-adapt-market/market-items.json
- src/Reimagined.Runs/E27AdaptMarket.cs
- tests/Reimagined.E27AdaptMarket.Checks/{Program.cs, Reimagined.E27AdaptMarket.Checks.csproj}
- tools/original-client/e27-adapt-market/build_market_items.py
- work/original-client-run/e27_adapt_market_flow.py
- work/original-client-run/test_e27_adapt_market_flow.py

**`FINAL/e27-adapt-market-2-glue.patch`** (4 new files, sha256 42949b69…b9fa):
- src/Reimagined.OriginalFront/E27AdaptMarketHost.cs
- src/Reimagined.Runs/RunService.E27AdaptMarket.cs
- tests/Reimagined.E27AdaptMarket.Glue.Checks/{Program.cs, .csproj}

## Hooks the integrator must add (FINAL/HOOKS.md; `FINAL/apply_hooks.py <tree>` inserts them)
- **Rules side:**
  - H1a: `Career.E27Market` in State.cs.
  - H1b and H1c: `DefineConstants E27_ADAPT_MARKET` in the Runs and OriginalFront csproj files. Apply H1a–H1c together.
  - H2: the `marketHost` field.
  - H3: `Attach`.
  - H4: the `market-op` case.
- **Front side:** H5 (import), H6 (chat `market`) and H7 (`r_market_result`).
- **Optional:** H8, adding the switches to the unset list in run-suites.sh.

## Switches
Both are default off.
- **`OF_E27_MARKET=1`**: turns the feature on.
- **`OF_E27_MARKET_VIRTUAL_RETAINER=1`**: 改編. Adds one virtual retainer so you can list and sell. Without it you can browse and buy only.

## What it makes playable after integration
No quests or duties. It adds **1 chat-driven system**, for 16,412 marketable item rows, which are listed on the board.
- **What you can do:** browse, buy, list, withdraw, reprice and collect through chat `market ...`.
- **Rows the board lists but you cannot buy:** 1,977 marketable rows are missing from items.json, and buying them is refused as `unknown-item`.
- **Rows you can buy:** 14,435.
- **What it still needs:**
  - A live check that the result reaches the client: LogMessage 734/735 parameter order, the 835 gil and bag update, and what 398/399 display, given that their Town parameter is empty (REVIEW R1).
  - For the original market window: the TC layouts of 923, 362, 493, 146 and 993, and the client requests (544, 896?). These come from STATUS live steps 1–3.
  - For retainer-side listing: the retainer system (MarketRegister, CustomTalk 721477).

## Checks run
Everything ran in a scratch copy of `git -c core.autocrlf=false archive HEAD`. Nothing ran in the game or on a server.
- `git apply --check` from the repo root passes for core, for glue on its own, and for glue after core. A real apply in scratch also passes.
- `build_market_items.py --check`: `rebuild == committed: True`. (An archive extracted with CRLF changes the shops.json sha and makes this False, so check it on an LF tree.)
- Without hooks: `dotnet build src/Reimagined.OriginalFront` gives 0 warnings and 0 errors.
- With H1a–H7 applied: OriginalFront, the core checks and the glue checks all build with 0 warnings and 0 errors.
- Test results:
  - **Core: 13 checks, 0 failed.** This includes 5.4M generated listings within their bands and 331k adversarial cycles, none of them profitable.
  - **Glue: 5 checks, 0 failed.** Saves went to scratch.
  - **Python `test_e27_adapt_market_flow.py`: 16 PASS, 0 failed.**
- bridge_front.py with H5–H7 applied: `py_compile` OK.
- Spot checks against the TC sheets:
  - 10 random market rows against Item columns 16, 20, 25, 26, 27 and 22: 10/10 match.
  - Addon 532 and 548: both match.
  - The 18 LogMessage rows the host maps: all match.
- Not run: work/e14/run-suites.sh, the game and the servers.

## Conflicts with other lanes
- **c5-sys-market.** Superseded by this lane; do not integrate it. There is no register.json or id overlap with other lanes.
- **File paths.** No other lane patch adds these 11 paths. This was an exact, case-insensitive scan of every lane's `diff --git` paths.
- **Hook anchors shared with other lanes.** All are one-line inserts.
  - **adapt-mail was built together with this lane** in one scratch HEAD copy. Both lanes' patches and all three appliers were applied. Results:
    - OriginalFront, the glue checks, the mail checks and the store checks build with 0 warnings and 0 errors;
    - glue 5/5, mail 11/11, store 23/23;
    - Python tests OK;
    - bridge `py_compile` OK.
  - **The other lanes listed here were not built together with this one:**
  - adapt-mail H1 after the ClientStore line, H2 after `storeHost`, and B3 before the store chat line;
  - c5-sys-chocobo-companion, wire-crafting and wire-gathering after `storeHost`.
- **Retainers.** c5-sys-retainers and open-retainer will own the retainer roster. Once one lands, `E27MarketRetainers` should come from it (REVIEW R2).
- **Mail.** adapt-mail is not used for market proceeds. They stay on the retainer (RetainerGil) and are moved with `market collect`.
