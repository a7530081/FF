# sys-shops FINAL (2026-12-12, base HEAD 26eea7f6)

## Verdict
superseded-by wire-shops

Both lanes implement the same rule (buy-back must name a known shop, else `unknown-shop` / `shops-unavailable`) behind the same switch `OF_SHOP_BUYBACK_VALIDATE`, and WAVE4-SUMMARY.md picks wire-shops. wire-shops adds new files only. sys-shops needs an edit to an existing file (QuestHost.cs) and a new test project in the suite runner. Integrate exactly one of the two. This folder is a working fallback if the integrator prefers the Runs-side version.

The earlier hold reason ("QuestHost.cs has uncommitted edits") is stale: `git status` shows src/ clean at 26eea7f6, and 0002 applies to HEAD (MEASURED).

## Codex version
Not used. work/codex/takeover2/sys-shops/proposal.patch only edits the shared `work/e14/run-suites.sh`, which is the integrator's file. Codex's own STATUS says HOLD and that it was generated from an uncommitted runner. The runner entry is listed below as an integrator hook instead.

## Files the patch adds (sys-shops-0001.patch, sha256 75d6e1e7...550c)
- data/original-client/e27-sys-shops/register.json
- src/Reimagined.OriginalFront/ShopSwitch.cs
- src/Reimagined.Runs/RunService.ShopGuard.cs
- tests/Reimagined.ShopGuard.Checks/Program.cs
- tests/Reimagined.ShopGuard.Checks/Reimagined.ShopGuard.Checks.csproj

sys-shops-0002-hook-reference.patch (sha256 ec26394e...37a0) EDITS one line of src/Reimagined.OriginalFront/QuestHost.cs. It is a reference for the hook, not part of the new-file set.

## Hooks the integrator must add (only if this lane is chosen instead of wire-shops)
1. QuestHost.cs `shop-op` buyback: `runs.ShopBuyback(...)` -> `runs.ShopBuybackChecked(..., ShopSwitch.BuybackValidate)` (= 0002).
2. Add tests/Reimagined.ShopGuard.Checks to the build and run lists of work/e14/run-suites.sh, and add `OF_SHOP_BUYBACK_VALIDATE` to the runner's unset list.

## Switch
`OF_SHOP_BUYBACK_VALIDATE` (env, host). Only the exact value "1" enables it. Unset = legacy ShopBuyback.

## Playable after integration
0 quests, duties or items. Gil shops are already live in main. This is hardening that our own front cannot trigger, because a buy-back always carries the open window's handler (wire-shops STATUS, INFERRED). Still needed:
- Live: does the client send buy-back `[3,index]` with the open window's shop id, and what does it show after an `unknown-shop` refusal?
- Live: the U3 carrier for buy/sell replies.
- SpecialShop columns and questGate enforcement remain OPEN.

## Checks run (scratch tree = `git archive HEAD` outside the repo, bundled dotnet, private artifacts path, project data read-only via REIMAGINED_PROJECT)
- `git apply --check` from the repo root: 0001 rc 0, 0002 rc 0 (MEASURED, unpiped).
- `git apply` 0001 + 0002 in scratch: ShopGuard.Checks build has 0 errors, and the run is **6/6 PASS** (switch default off, legacy path, unknown-shop refusal keeps gil and the list, bad index, shops-unavailable, idempotent refusal).
- OriginalFront build with 0002 applied: 0 warnings, 0 errors (TreatWarningsAsErrors).
- NOT run: run-suites.sh, Quests.Checks, OriginalFront --self-test, the client.

All of these are engineering checks only. No client behaviour has been observed.

## Conflicts with other lanes
- wire-shops: same switch `OF_SHOP_BUYBACK_VALIDATE`, same refusal codes. Mutually exclusive: do not integrate both.
- No other lane's register.json defines a shop id or this switch (grep of work/e27/lanes/*/register.json and */*/register.json).
- This lane introduces no TC display names or ids, so no name spot-check applies.
