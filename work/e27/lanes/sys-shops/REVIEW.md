# Review sys-shops
Verdict: hold (low value; optional integrate-after-fix).
- Both patches `git apply --check` OK on current dirty tree. 5 new files only + 0002 one-line QuestHost edit; default-off (env must be exactly "1"; nothing calls new method until 0002); no network/process code; no absolute paths/private data; Program.cs reads env/temp only.
- Symbols verified in HEAD: shopCatalog, ShopCatalog.Find, ShopOutcome ctor, ShopBuyback (RunService.Quests.cs:360). Checks assert real values (gil, list count, reasons).
- No TC display names or game values are introduced, so name spot-check N/A; no invented values.
- Gaps: client behaviour with stale shop id unmeasured; I did not run the suite. STATUS.md honest (scratch run 6/6, others not run).
- Fixes if integrated: add csproj to run-suites.sh; apply 0002 against dirty QuestHost.cs; consider having ShopBuyback itself validate (it already refuses unknown-shop at line 293 for buy, check buyback duplicates) rather than a wrapper.
