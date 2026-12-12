# Review: side-lanoscea (read-only)
Verdict: integrate.
- git apply --check OK; 375 files, all under data/original-client/quests/e27-side-lanoscea/; no shipped code reads the folder (inert until the HOOKS.md merge).
- No user-private paths. The only absolute path is the read-only install EXD folder constant in check_side_lanoscea.py (reference data, same as other lane checkers). No network/process code in the patch.
- Checker run on stage (read-only, -I -B): 0 errors, 0 notes, sheets=True. It compares every Quest Name, rewards, Item names, PlaceName, issuer ENpcResident and kill BNpcName verbatim against the installed TC sheets, so the 12+ spot-check is covered by exhaustive comparison. Counts 320 = 39+31+232+18 match STATUS.md.
- test_side_lanoscea.py is a mutation test (26 mutations, claimed all detected; not rerun per rules).
- STATUS.md is honest: engineering data only, MEASURED/INFERRED/OPEN labels, 39 register entries never run in client, only 19 reachable.
Minor notes: scene maps are INFERRED (mapper validated on MSQ/class only); register entries must be re-checked live before relying on them.
