# REVIEW c5-sys-blue-mage (read-only review, 2026-12-12)

**Verdict: integrate**

| Check | Result |
|---|---|
| `git apply --check` from repo root (current HEAD, dirty tree) | OK |
| New files only | 7 new files, no existing file modified: `src/Reimagined.OriginalFront/E27/BlueMageBook.cs`, `work/original-client-run/e27_blue_mage_{build,front,test}.py`, `data/original-client/e27-sys-blue-mage/{spells,pairs,register}.json` (the usual E27 lane locations) |
| Inert / default off | `Attach` returns null unless `OF_E27_BLUE_MAGE=1`; `merge_unlock_links` returns an unchanged copy when off; nothing constructs or imports these files; HOOKS.md adds no hook now |
| Absolute paths / private data | Only the read-only TC install path `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` (same constant as `tools/store/exdio.py:5`); no user profile paths, names or ids |
| Network / process code | None (no socket, http, subprocess); test is offline and only calls `zone_c.p_player_setup` in-process |
| Names verbatim (independent spot-check) | Read Action/AozAction/BNpcName with `tools/store/exdio.py` in scratch: 16 spells (numbers 29, 122, 2, 51, 84, 4, 18, 106, 69, 17, 47, 75, 3, 117, 20, 89) match on name, UnlockLink, ClassJob 36 and AozAction→Action; full sweep of all 124 names and UnlockLinks: 0 mismatches; BNpcName 3047 = 奧爾特羅斯 |
| Invented / copied from work/codex | Codex rules.patch not applied; rewrite adds job check and catalogue refusal. Pair (3047, 3130) is used only as a labelled SYNTHETIC fixture inside `Replay`; shipped pairs.json is empty |
| Duplicate rule set | None: no other lane owns AozAction/BLU; c5-shb-jobs explicitly defers BLU to this lane. 0x363 keeps its single writer (zone_c) |
| Multi-human features | None; companions default to non-BLU |
| Checks assert something | Test: re-derivation equality, invariants, guide text, empty pairs, exact PlayerSetup byte diff; `Replay`: 20 rule assertions |
| STATUS.md honesty | Consistent with the code; MEASURED/INFERRED/OPEN labelled; nothing claimed as client-verified |

Notes (non-blocking):
- When registering, add `OF_E27_BLUE_MAGE` to the suite runner's unset list (HOOKS.md already says this).
- The build script repeats the TC path instead of importing `exdio.EXD` for the hash step; harmless.
- The test prints NOTE and skips (not fail) when sheets or `zone_c` are unavailable; acceptable for portability, but a suite run should confirm the PlayerSetup check actually ran.

Not run by this review: the lane test, suites, dotnet build, any host/server/client.
