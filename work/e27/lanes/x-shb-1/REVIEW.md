# Review: lane x-shb-1 (read-only, 2026-12-12)

Verdict: **integrate-after-fix** (the fixes are documentation only; the patch content itself is acceptable as is).

## Checks

| Check | Result |
|---|---|
| `git apply --check` from repo root at HEAD 883b2545 | passes |
| Files | 10 NEW files, all under `data/original-client/quests/e27-x-shb-1/` (6 drafts, register, inventory, checker/check.py, checker/test_check.py); nothing modified or deleted |
| Inert | register and drafts carry `registered/enabled/live=false`; `quests` is empty. No code under `src/` names the folder (quest data is loaded by explicit path such as `playable.json` and `trial/`; the only directory enumerations are in JobData.cs and Territories.cs, unrelated). The checker also scans for this |
| Absolute paths / private data in the patch | none. The checker finds the TC sheets as `root.parent / 'FINAL FANTASY XIV TC'`, a relative path |
| Network / process code in the patch | none (only json/hashlib/re/pathlib/tempfile/shutil). Lane-folder `build_xshb1.py` (not in the patch) uses `subprocess` only for `git rev-parse` |
| Names verbatim (independent spot-check, 32 entries) | 24 ENpcResident issuer/receiver/target names for 8 random quests (68818, 68819, 68821, 68824, 68835, 68838, 68840, 68849), 6 TerritoryType->PlaceName names (156, 351, 813-816), 2 ContentFinderCondition names (CFC 676 殺戮鄉村水灘村, CFC 649 水妖幻園多恩美格禁園): all 32 match the installed TC sheets |
| Nothing invented | boss and BNpcBase enemy names stay OPEN and the checker enforces this; blockers are re-derived from repo data; Codex used only as a clue |
| Checker | rerun by this review on the patch applied into an empty scratch repo against D:/Download/remake: 0 problems |
| Tests | assert real things (baseline plus about 33 negative mutations, each requiring a specific problem text). The 43-pass count was NOT reproduced here because the run takes about 30 min; it was stopped |

## Fixes before integration (STATUS.md only)

1. Section 7 and section 6 ("two info lines") are stale. The checker now prints 4 overlap info lines: it also reports `c5-shb-jobs` (68836, 68837) and `c5-shb-optional` (16 slice ids, including the drafts 68817, 68828 and 68837). The references inspected are prerequisite or list references, not definitions. Record them as non-overlapping after confirming this, or flag them if a definition collides.
2. Section 6 has an absolute user scratch path containing the Windows user name (`C:/Users/<user>/AppData/...`). Replace it with `<scratch>`. `build_xshb1.py` line 3 also hardcodes `D:/Download/FINAL FANTASY XIV TC/...` in its docstring; this is acceptable for a lane tool but should not be committed into the shared tree.

## Notes (no fix required)

- The data `head` field is c9870430 (builder HEAD), which is an ancestor of 883b2545. The checker still passes at 883b2545.
- The checker lives inside the data folder (`checker/`), unlike sibling lanes that use `tools/`. STATUS documents this. The default root `HERE.parents[4]` breaks if the checker is moved.
- All 40 quests are OPEN on 12 unserved territories, so the lane adds no playable content. It is an honest inventory, and STATUS says so.
