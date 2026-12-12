# Review: msq-b 0001-e27-b-msq-definitions.patch
Verdict: integrate-after-fix.
- Applies at HEAD (git apply --check OK); 6 new files only (e27-b/*, tools/quest_e27b/*); inert (nothing reads e27-b/); no network/process code; no private data.
- Re-ran in scratch: check_e27b 0 errors (7 NPC placements vs TC sheets), test_e27b 17 OK. Names 橋上的證言, 希希巴魯, 悠閒/散漫/多話的商人, 鮭魚粉染劑 verbatim in definitions; expAmount null (honest, not invented). STATUS.md matches what I saw.
- Fix 1: check_e27b.py hard-codes INSTALL_EXD = D:/Download/FINAL FANTASY XIV TC/... (absolute path); make it env/arg overridable.
- Fix 2 (caveat): the scene remap 5/6/7 -> 2/4/6 is INFERRED (speaker-pair), unplayed; integrate only with a live check; shared rule gap (qty 0 ends the step after one merchant) must be fixed or 66284 acknowledged as ending early.
- Quest is unreachable until 66283/66282 chain exists (needs questgrant); 14 OPEN quests are only documented in register.json, which is fine.
