# Review sys-housing
Verdict: integrate-after-fix
- Patch applies (git apply --check OK), but it ALSO adds a stray repo-root `patch.diff` (nested older copy of the patch, test differs from the real one). Regenerate the patch with only the 4 files under tools/systems_pack/housing/.
- Otherwise OK: gated by OF_HOUSING (default off), no network/process/abs paths, no invented values (item ids 6601/6686 are labelled fixtures), test asserts real behavior, STATUS honest. Housing opcode doc lines (inventory-packets:246, travel-packets:72) and systems-wiring.md:12-24 verified.
- Names: no TC display names in patch; scene ids warp_warphousingenterhouse verified at data/story/scenes/system/ (exit scene and zone ids 339/340/341/641/979 not re-checked).
