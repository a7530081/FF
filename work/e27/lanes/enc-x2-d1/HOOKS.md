# enc-x2-d1 hooks
Nothing existing is edited by the patch; all 11 files are new. The data is inert: nothing reads `data/original-client/encounters/`.

1. `.gitignore` (REQUIRED for the files to be committed): `/data/**` ignores the whole folder (checked: `git check-ignore -v` names `.gitignore:121`). Add three lines next to the other `original-client` entries:
   - `!/data/original-client/encounters/` (after line 145)
   - `!/data/original-client/encounters/**/` and `!/data/original-client/encounters/**/*.json` (after line 185 block)
   `git apply` itself works without it; a plain `git add` would silently skip the nine JSON files.
2. Runtime (only when the writer wants to consume it, not needed for the data to be valid): a loader reading `data/original-client/encounters/e28-x2-d1/<cfc>.json` per duty. Suggested one-liner in the duty start path: load `trashPacks[].members[]` into the dungeon placements (same fields as `spawns/encounters/<territory>.json` points: instanceId, bnpcBase, bnpcNameId, level, position, rotationRad) and `bosses[].fallback.abilityActionIds` + `bosses[].autoAttack` into the boss kit. Flip `registered`/`enabled` only after the duty has a `duties/cfc-N.json` + index entry (none exists for 17-25).
3. Verification: `python -I -B -X utf8 tools/e27/check_enc_x2_d1.py` and `python -I -B -X utf8 tests/E28EncX2D1/test_check_enc_x2_d1.py` (need the installed TC sheets; `E27_EXD` overrides the root).
