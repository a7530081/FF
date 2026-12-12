# Review: e27 x-hw-3 (READ-ONLY review, 2026-12-12)

Verdict: **integrate** (no fixes required).

- Patch: `git apply --check` passes. It adds 7 new files and modifies none. All are under data/original-client/quests/e27-x-hw-3/ or tools/original-client/quests/e27_x_hw_3/.
- Inert: nothing is registered. register.json and the 3 drafts carry registered/enabled false. The loader reads no e27-x-hw-3 subfolder.
- No absolute user paths, private data or network/process code in the patch. The checker/test imports are stdlib only, and the tests use a temp copy. build_xhw3.py is not in the patch and holds a D: path to the TC data, which is acceptable.
- Names: 20 ENpcResident names and 8 TerritoryType place names (401, 402, 478, 463, 1111, 513, 433, 428) were all found verbatim in the local TC sheets. The checker re-derives quest names, levels, previous quests and order from the sheets.
- Nothing invented: unresolved quests are listed with their blockers. The three drafts are labelled as drafts and no scene dispatch is guessed. The checker has real assertions (0 problems) and 21 negative mutation tests.
- STATUS.md is honest: it says nothing was played, labels MEASURED/INFERRED/OPEN, and gives a shortest-measurement plan. I did not rerun the checker or tests (read-only rule). The 7-file count and slice facts match the patch.
- Minor, not blocking: the slice split into 4 consecutive slices of 35, 35, 34, 34 is a stated convention, not data.
