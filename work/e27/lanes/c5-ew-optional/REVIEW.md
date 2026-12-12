# REVIEW: c5-ew-optional (read-only review, 2026-12-12, HEAD 5e744f74)

Verdict: **integrate-after-fix**. The fix is applied in FINAL/.

## Checks
- `git apply --check` of the original `c5-ew-optional-0001.patch` from the repo root: OK. It adds 174 new files only, under `data/original-client/quests/e27-ew-optional/`, and modifies nothing.
- Inert: `register.json` has `enabled:false live:false`, and every definition has `enabled:false clientEvidenceComplete:false`. Nothing in src/, tools/ or work/original-client-run names the folder. The 3 `register[]` candidates are not added to playable.json.
- No network or subprocess code. The checker reads sheets through tools/story `_msq_schema`, and the Quest.exh hash is pinned to tools/story/tc-layout.json.
- Independent name spot-check (my own script via tools/store/exdio, seed 7, 12 random definitions): quest name = Quest col0, issuer and receiver names = ENpcResident col0, previous-quest names = Quest col0. 0 mismatches. This includes the private-use glyph prefix on 70305.
- The 3 candidates were re-read:
  - 70200: issuer and receiver are both 1044501.
  - 70201: issuer 1044501, receiver 1044508.
  - 70185: 1043777 at territory 130, then 1043778 at 131.
  - The only capability for each is `cutscene`, and 1044501 is in data/original-client/npcs/156.json.
  - STATUS row 1 merges the receivers of 70200 and 70201. The data is correct and the wording is a nit.
- Tests assert something: the checker re-derives the id set, names, levels, genres, previous lists, NPCs, territory-served claims, scene-map facts and inertness, and the selftest catches 12 planted mistakes.

## Must-fix found (applied in FINAL)
- **Duplicate definitions with c5-ew-jobs.** This lane wrote the 34 role quests (genres 219-224: 69638-69667, 70115-70118), and c5-ew-jobs defines the same 34 ids. My scan of every lane patch found no other quest id that two lanes define. Rule: WAVE5-SUMMARY 0.4 says the jobs lane wins. The c5-ew-jobs drafts are also stricter, because they mark all 34 先留 while the class gate is unenforced; this lane marked 7 of them 要改.
- **Fix:** genres 219-224 are removed from `TAKE_GENRES`/`TAKE` and recorded as `owned:c5-ew-jobs` (34) in `notDefinedElsewhere`. The checker gains a test that fails when a definition belongs to an owned-elsewhere genre (planted 69638: 2 FAIL). The data was regenerated at HEAD. The 136 remaining definitions are byte-identical to the lane's, ignoring CRLF. Decisions are 接 3 / 要改 59 / 先留 74, which was 3 / 66 / 101 before minus 7 要改 and 27 先留.
