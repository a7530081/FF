# kit-RPR review (read-only)

Verdict: integrate-after-fix (minor, non-blocking items below).

- Applies: `git apply --check` from repo root OK. 11 files, all new (`--- /dev/null`); nothing existing is touched by the patch itself.
- Inert: only becomes active through 8 hook lines (apply_hooks.py, anchor-checked) plus a catalog-manifest line (install_rpr_kit.py). Hooks are key lookups, no-op without RPR abilities.
- Paths: no absolute user paths in the patch; only the TC guide URL as reference.
- Sheet spot-check (12 of 45 abilities against data/jobs/generated/rpr/actions.json): names, source ids, unlock levels (8,70,76,12,82,5,86,65,25,74,15,80), cast (Harpe 1.3), range, and potencies (Gibbet 400, Gluttony 520, Harvest Moon 600, Waxing 100, Lemure's Scythe 100, Soul Scythe 180, Spinning 120, Harpe 200) all match. Recast is not stored in the ability gameplay block (checked sheet side only); verify the 2.5 s/GCD and cooldown values come from the build script, not hand-typed.
- Labels: STATUS separates MEASURED / INFERRED / OPEN. Web-informed parts (gauge caps, rotation order, Plentiful Harvest per-stack, circle approximations of cones) are labelled INFERRED.
- Honesty: STATUS states engineering checks only, never client-verified; 11 OPEN engine gaps listed. Consistent with the evidence files.
- Fix before integration: (1) curated/rpr.json carries 24 "draft-pool entries" for the loader; the Roguelike draft is cancelled, so mark them as loader placeholders only and keep them out of any offer path. (2) Confirm the hook anchors still match after other lanes touch Casting.cs, Kit.cs and GameplayKeys.cs. (3) data/jobs/rotations/rpr.json has 24399/24400 swapped (flagged by the lane); fix it separately rather than copying.
- Not invented: Death Sacrifice 30 s expiry is not modelled, and Soul Sow, positional and True North behaviour are listed as gaps, not faked.
