# REVIEW kit-MNK (read-only review, 2026-12-13)

Verdict: INTEGRATE (after rotation-PGL FINAL 02; then HOOKS.md H1-H6). Nits below are optional.

Checked
- `git apply --check kit-mnk.patch`: OK. 8 files, all `new file mode`; no edits to existing files (hooks are outside the patch, in HOOKS.md / apply_hooks.py).
- Inert: loader E28KitMnk.cs and kit data load only when OF_E28_KITS names MNK; hooks are separate. checks-output.txt shows 17/0 (scratch run, not re-run here).
- No absolute user paths (D:\, C:\, /Users) in the patch, HOOKS.md, READY.md or apply_hooks.py.
- Sheet spot-check against data/jobs/generated/mnk (actions/traits.json): all 29 abilities.json entries match on action id, Chinese name, unlock level, cast and recast (0 mismatches). Traits 364-367 (GCD 2.375/2.25/2.125 = 5/10/15 % of 2.5), 431 (Lv84, 3 charges), 432, 433, 578, 579 match name and level. Potency values (e.g. 1200 tornado, 800 elixir, 600 celestial, 1400 fires reply, 260/340/310 leaping/raptor/coeurl) match sheet brackets.
- Web-informed parts are labelled: rotation order (`basis` fields), 必殺技 resolution and crit handling marked INFERRED; OPEN list in STATUS.md is honest (no crit model, no positionals, front gauge_wire/25764 unresolved, Lv51-99 stat rows). Nothing invented that I could find; role actions deliberately not defined.
- Tests assert real things (17 checks: ownership by level/quest, GCD spacing, gauge caps, blitz preconditions, determinism, switch-off).

Nits (non-blocking)
- abilities.json note says "Loaded only by src/Reimagined.Runs/E28Kits.cs"; the actual loader is E28KitMnk.cs (stale text).
- abilities.json carries first-bracket potency (forbidden_chakra 310, six_sided_star 710, phantom_rush 1400); Lv100 sheet values are 400/780/1500. Levelbindings key potency from the sheet so runtime should use the right value, but no check asserts the Lv100 numbers.
- Mutation note in STATUS: chakraCap mutation not caught at Lv60 (G2 weak).
- Evidence is engineering-only (scratch copy), no client evidence, as the STATUS says.
