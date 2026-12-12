# Review c5-shb-optional

Verdict: integrate.

- git apply --check passes. The patch adds 16 new files, all under data/original-client/quests/e27-shb-optional/.
- Inert: register.json has registered/enabled/live all false and no quests. The drafts are inactive.
- I found no absolute user paths in the patch. The tests have no network or process code. The builder, which stays outside the patch, uses subprocess only to call git.
- Names: I decoded inventory.json from the patch and compared 16 random ids with the Quest sheet. All 16 match verbatim (leading spaces included), 0 mismatches.
- The patch does not mention work/codex and ships no second rule set. It has no multi-human features.
- The checker and tests assert real conditions (10 planted mistakes are caught, according to STATUS.md).
- STATUS.md is honest: it says nothing was played and that scene dispatch is still open.
- Not re-run here: the checker and tests need the patch applied to the repo, so only the apply check and the name spot-check were done.
- Minor: some quest names carry a leading space. This matches the sheet.
