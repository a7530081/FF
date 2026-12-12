# REVIEW gap-data-5 (2026-12-12, read-only on the main tree)

**Verdict: integrate-after-fix (minor).** The fixes are already applied in `FINAL/` by `FINAL/finalize_gap_data_5.py`.

## Applies cleanly
- `git apply --check` passes from the repo root at HEAD 5e744f74, for both the lane patch and the FINAL patch.

## New files only
- The lane patch adds 18 files and FINAL adds 17. All are under `data/original-client/quests/e27-gap-data-5/`.

## Inert, default-off
- No loader reads the folder:
  - the C# loaders read named files;
  - `JobEngine.Checks` recurses only `data/jobs`;
  - no `tools/` glob recurses into `quests/`.
- `register.json` sets `enabled`, `registered` and `live` to false, and `register` is empty.
- Every record has `e27.status` held and `registrable` false.

## Names are verbatim
I spot-checked independently with `tools/job_audit/local_excel.py` against the TC exd. All match:

| sheet | entries checked |
|---|---|
| Quest | the 10 quest names |
| BNpcName | 3182 憎恨異端者, 3166 帝國陰影, 3332 黑市商人的護衛, 3333 黑市商人的護衛隊長 |
| ENpcResident | 1010237 賈可, 1002947 維斯坦, 1006562 畢格斯, 1006416 烏爾利內, 1009087 狄蘭達爾家的騎兵, 1010849 伊爾伯德, 1004621 佩恩特德・梅薩, 1006646 艾德爾斯坦 |
| EObjName | 2004932 指定地點 |

- 1034221 has an empty name, as claimed.

Level rows, also checked independently. Every row agrees with STATUS:

| Level row | Object | territory | type |
|---|---|---|---|
| 5040708 | 726 | 155 | 9 |
| 5327295 | 2004932 | 134 | 45 |
| 5580513 | 1010849 | 145 | 8 |
| 5589283 | 363 | 145 | 9 |
| 5589286 | 2844 | 145 | 9 |
| 5330180 | 3572 | 134 | – |
| 5330175 | 3573 | 139 | – |
| 5330179 | 3572 | 180 | – |

## Nothing invented
- I diffed each record against the current `definitions-e25d.json`. Differences are confined to `gates`, `steps`, `receiver` and `sceneMapFile`, in exactly the sequences listed in `e27.corrections` and `e27.resolved`.
- I diffed the 6 scene maps against the current `quests/scenes/<id>.json`:
  - `readinessBefore` equals today's repo readiness for all 6;
  - only the corrected sequences differ.
- The HEAD change to definitions-e25d at b6b1cf8f touches only 65939 (EObj 2001260), not this slice.

## Tests assert something
- The checker passes, and `--self-test` catches all 3 mutations.
- `--aku` re-matches every cited AkuTrack row.

## Fixes applied in FINAL
1. **The checker had no drift check.** Nothing tied the copied records and scene maps to the current base. FINAL adds `check_drift`, which checks against the current definitions-e25d.json and quests/scenes:
   - `gatesBefore` and the untouched fields and steps;
   - uncorrected scene-map sequences and `readinessBefore`;
   - capabilities, as base plus eobj-interact only.

   I mutation-tested it with three changes: an untouched todo, an untouched scene-map interaction, and a removed or extra capability. All were caught.
2. **The retired variant 66672 had a full definition file.** WAVE3-SUMMARY item 4 says retired variants are never offered and are out of scope. gap-unlock-2 lists 66672 as retired with no definition. FINAL drops `66672.json` and keeps its evidence in `register.json` `retired`:
   - the 1034221 facts;
   - the ToDo notice;
   - successor 69409.

   The checker re-verifies these from the sheets. A mutated successor was caught.
3. **Closing-only capability.** These five records have interact-eobj interactions but lacked `eobj-interact`:
   - 65682
   - 65856
   - 66196
   - 66448
   - 66995

   FINAL adds the capability to all five, labelled INFERRED via `e27.capabilityNote`. This is the same rule as the gap-data-6 FINAL, which took it from Codex's takeover2 and gap-cap-4. It is stricter than the base convention, so it can only keep a quest closed.
4. **The TC path is now overridable.** Use `E27_TC_TABLES` (`--tables` already existed).

## Notes, not blocking
- Two INFERRED scene hypotheses conflict with another lane's register: gap-order-4's Sapphire and block reading for 66057 and 66995. Both lanes give the same live step to settle it. See FINAL/READY.md.
- `build_gap_data_5.py` does not reproduce the FINAL edits. Run `finalize_gap_data_5.py` after it.
