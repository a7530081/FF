# REVIEW adapt-crafting-gathering (read-only review, 2026-12-12)

Verdict: integrate-after-fix (small fixes; everything ships off and refuses all values-dependent steps).

Checked OK
- `git apply --check` passes from the repo root; 6 files, all `new file`, no edits to existing files.
- Default off: `OF_DOH` unset gives `doh-disabled` on every entry. `OpenValues` returns null for every non-sheet number, so Step/Attempt refuse `value-open:*`.
- No absolute user paths, no a7530081, no network. The only subprocess is the test calling its own build script.
- 改編 items IC-DOH-COND-1 / LOSS-1 / HQ-1 / LEVEL-1 each state the original behaviour. DESIGN.md labels MEASURED / INFERRED / OPEN. No prices were invented; shop prices are copied from shops.json.
- No multi-human features. The mail/market NPC idea is explicitly left to other lanes.
- Tests assert real things: sheet-derived facts and an engine replay. The test values are labelled TEST VALUES and sit in the test project only.

Fixes wanted before integration
1. `GatheringStage1.Open` builds a fresh `GatherVisit` each call. Nothing persists node state or respawn. Once a real `IDohValues` exists, re-opening the same GatheringPoint resets attempts, which is an unlimited-yield loop. Require the HOOKS wiring to keep per-point node state with a respawn timer, and note this in HOOKS.md as a blocker. Add a check that a second Open of a depleted point is refused.
2. `CraftingStage1.Finish` removes ingredients one at a time. If a later `Remove` fails (`materials-changed`), earlier ones are already gone and nothing is rolled back. Verify all counts first, then remove.
3. `Attempt` returns `Ok=true, Reason="missed"`, a success flag with an error reason, which is easy to misread at the hook. Rename or add a separate field.
4. The 精修 branch of `Step` restores durability using only CP and never needs values. A synthesis can therefore be extended without bound while CP lasts (bounded only by CP, so no loop once real CP/durability costs exist). Record this in STATUS as a known simplification.
5. IC-DOH-LOSS-1 (nothing is taken on failure or cancel) makes failure free. That is harmless while steps are refused, but the lane must not be switched on for real play until FailureLoss is verified. Add this as an explicit gate in HOOKS.md.

STATUS.md is honest: it separates MEASURED from INFERRED and OPEN, says nothing ran in the game, and claims engineering checks only. I did not re-run the suites, as instructed.
