# REVIEW: c5-dt-optional (2026-12-12)

The lane had no REVIEW.md (WAVE5 section 0.1). This review was done before FINAL was produced.

**Verdict:** integrate-after-fix (data only, inert). The fix is applied in `FINAL/`.

## Checks
- `git apply --check c5-dt-optional.patch` at HEAD 5e744f74: OK. The patch adds 376 new files, all under `data/original-client/quests/e27-dt-optional/`, and changes no existing file.
- **Inert.**
  - `registered`, `enabled` and `live` are false in register.json and in every definition.
  - `quests` is empty.
  - Nothing in `src/` or `work/original-client-run/` names the folder. The checker walks the code; I reran that walk against the real repo.
- **Paths and process code.**
  - No user-profile or private paths are in the patch.
  - The only absolute path is the default TC sheet folder, derived from the parent of the repo root.
  - The only process call is `git rev-parse` in the builder (read-only). There is no network code.
- **Names.** I used a second reader (`tools/store/exdio`, not the lane's `_msq_schema`) and spot-checked 10 random definitions: 70663, 70575, 70700, 70520, 70533, 70803, 70544, 70685, 70827, 70525.
  - The quest names match Quest col 0, including the leading U+E0BE glyph.
  - The issuer names match ENpcResident col 0.
  - 5 random territory place names match TerritoryType col 5 → PlaceName col 0.
  - Result: 0 mismatches.
- **Nothing invented.** Custom deliveries, Occult Crescent, Arcadion and Echoes of Vana'diel stay closed and are marked OPEN. Codex is used as an id-set comparison only.
- **Tests assert something.** The original tests have 1 clean pass and 11 planted mistakes, and each mistake is caught. The checker exits 1 on any failure.

## Must-fix (applied in FINAL)
1. **Duplicate definitions with c5-dt-jobs.**
   - All 47 c5-dt-jobs quests (35 role + 12 VPR/PCT) also had a definition file here. WAVE5 named only 3 of them: 70358, 70363 and 70384.
   - Rule (WAVE5 0.4): the jobs lane wins, and the optional lane's same-id files are not integrated.
   - FINAL keeps all 371 quests in the inventory and marks the 47 with `ownedBy: c5-dt-jobs`. They get no definition file, so 324 definition files remain.
   - The checker asserts the ownership, and asserts that the e27-dt-jobs ids equal it once that lane is applied.
   - The tests were retargeted from 70384/70358 to 70575, and 4 ownership mutations were added.
   - As a consequence, this lane's 要改 count becomes 0, because its 3 要改 quests are jobs-lane quests.
2. **Sheet folder override (nit, needed for scratch verification).** The checker now honours `E27_TABLES`.

## Not changed
- The `byBlockerKinds` counts still cover all 371 quests, because the inventory is unchanged; `counts.definitionsHere` gives 324.
- Old docstring nit: the builder said it writes `inventory.md`, but it never did. The FINAL docstring is corrected.
