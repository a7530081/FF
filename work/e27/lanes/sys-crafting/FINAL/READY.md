# READY: sys-crafting (2026-12-12, checked at HEAD 4dbd7f33)

## Verdict
**superseded-by adapt-crafting-gathering.** Do not integrate `crafting.patch`. FINAL carries no patch on purpose.

## Why
- Owner decision 2026-12-12: crafting is as in the original (manual steps in the client's own synthesis window, server judges each step). `CraftingRules.CompleteNormal` finishes a craft in one call, which is the opposite. It is NQ only (no HQ) and has three sample recipes.
- `adapt-crafting-gathering` (FINAL verdict ready, 47 of 47 checks) already took the parts worth keeping (validation order: class, level, materials, bag space; default-off pattern) and replaced the rest with stepwise `CraftingStage1` over 26 recipes with RecipeLevelTable values.
- `wire-crafting` has no hard dependency on this lane: its rules port is null and it compiles without `CraftingRules.cs` (its STATUS: "part B" is the rules this lane or adapt supplies).

## Codex version
**None.** `work/codex/takeover2/sys-crafting/` does not exist. The rules file inside `crafting.patch` is Codex's own crafting pack plus a gate; nothing to merge.

## Fixes applied / decisions
- REVIEW said integrate as inert pack; that stands only if adapt is not taken. Superseded, so no fix was applied.
- Leave `crafting.patch` in the lane folder for reference. If adapt-crafting-gathering is rejected later, this patch still applies at HEAD and its checks pass.

## Files the (not integrated) patch adds
`tools/systems_pack/crafting/{CraftingRules.cs, recipes.sample.json, register.json, ENTRY-SPEC.md}`, `tests/Reimagined.Crafting.Checks/{Program.cs, .csproj}`. Nothing under src/.

## Hooks / switch
None for this lane. The switch name `OF_CRAFT` is used by wire-crafting (host and front); adapt-crafting-gathering uses `OF_DOH`. If both rules packs are ever combined, one wiring must read both or `OF_CRAFT` must be mapped to the `CraftingStage1` entry (a decision for the integrator).

## What it would make playable
**0.** Superseded; adapt-crafting-gathering also makes 0 by itself (needs crafting packets, the Synthesis window evidence and a verified `IDohValues`).

## Checks run (scratch)
- `git apply --check` from the repo root: OK; apply in an empty scratch repo: OK.
- Scratch build of `tests/Reimagined.Crafting.Checks` (git archive HEAD of Runs and items, TreatWarningsAsErrors): 0 warnings, 0 errors; run with OF_CRAFT unset and with OF_CRAFT=1: **CRAFTING CHECKS 12/12** both.
- Name check against TC sheets: the 3 sample recipes, 9 distinct items (15 result and material rows) equal the Item sheet; craft type 1 = 鍛造 equals the CraftType sheet. 0 mismatches.
- Not run: anything live, run-suites.sh.

## Conflicts with other lanes
- Same switch name `OF_CRAFT` as wire-crafting (intended). Same namespace `Reimagined.Runs` for `CraftingRules` as nothing else; adapt uses `Reimagined.Doh`. No path collision with any lane patch.
