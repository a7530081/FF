# kit-DNC review (read-only)

Verdict: integrate (minor doc fix optional).

- Applies: `git apply --check kit-DNC.patch` OK; 11 files, all `--- /dev/null` (new only).
- Inert: no manifest entry (D1) and no hooks (H1-H8) in the patch; DancerKit.cs is a `partial class CombatWorld`, so it compiles without hooks, but `dancer` key is rejected until H1. Install order in HOOKS.md is coherent.
- Paths: no absolute user paths or user names in the patch.
- Sheet check against data/jobs/generated/dnc/actions.json: all 46 abilities match on name, unlock level, icon and recast (scripted, 0 mismatches). Potency of 18 non-finish abilities equals a levelBracket value; finishes (360/540/800, 350/540/720/900/1200) match the sheet text `成功K次` conditionalPotency. Spot-checked 12 (15989, 15990, 15991, 15993, 15997, 15998, 16008, 16011, 16013, 25790, 36983, 36985): all match. Statuses 24 ids with names match statuses.json except 2025/2051/3017/3018 (absent from generated statuses; STATUS.md says so, labelled OPEN).
- Traits: kit lists 17 (names/levels match the sheet 17), STATUS/READY say 18: wording error only.
- Web-informed parts: rotation orders labelled per entry (sheet-order / web-informed / inferred), numbers are sheet-only. Inferences (target-centred radius 15, 1.5 s step GCD, fixed step order) are labelled INFERRED. `builds` block is loader filler for the cancelled Roguelike, noted as such.
- Invented: nothing found beyond the labelled inferences; engine gaps (partner, party buffs, crit/DH, step randomness) are listed honestly in STATUS.md.
- Tests: checker has real assertions (Bad() collects failures, exit code 1; ownership by level, uses, determinism, locked-quest case). Results claim 400/400 is engineering only; I did not rerun (read-only).
- STATUS honest: states engineering-only, no client evidence.
- Caveat: the kit stays unusable until D1/D2 and H1-H8 are applied together; H5/H8 anchors are shared with kit-GNB, apply sequentially.
