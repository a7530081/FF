# Review of gap-unlock-2 (read-only; no suites run)

Verdict: integrate-after-fix (minor)

- Patch: `git apply --check` exit 0. 8 NEW files, all under `data/original-client/quests/e27-gap-unlock-2/`. `enabled:false`, `register: []`, no shared list touched.
- Private data: no user home paths. The build script hard-codes the read-only TC install path `D:/Download/FINAL FANTASY XIV TC/...` (project-known, not private).
- Spot-check (independent read of Quest, ENpcResident, ContentFinderCondition, Level sheets): 14 quests matched verbatim. Checked: 65632, 65894, 65896, 65967, 66211, 66236, 66238, 66406, 66515, 66925, 66947, plus 66572's issuer-less row.
  - Quest names, issuer and receiver names, level, InstanceContentUnlock (10/13/22/20) and the CFC names all agree with the sheets.
  - The 66406 Level rows 4334487 and 4260169 agree on territory, position and object.
  - `data/story/scenes/{66406,66515,66925,66947}.json` exist and contain ScreenImage and LogMessage 3702.
- No monsters involved, so the BNpcName check does not apply.
- Checker: it asserts (selection re-derivation, byte-identical regeneration, sheet rows). It reported 0 errors, 0 warnings; I did not re-run it.
- Not fully confirmed: 66572, 66672 and 66718 were not checked past the quest name.
- Fixes before integration:
  1. STATUS.md says "HEAD 1d5c77b"; the current HEAD is 5525a4fe. Update the line or drop it.
  2. State in STATUS.md that the build script depends on the TC install path.
- Not invented: unconfirmed items (unlock storage, scene-4 interaction, 66718 successor) are labelled OPEN.
