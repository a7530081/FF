# Review: x-shb-4

Verdict: integrate-after-fix (documentation only; the data and tooling are sound)

- `git apply --check` from the repo root passes.
- The patch has 7 new files, all under data/original-client/quests/e27-x-shb-4/ and tools/original-client/quests/e27_x_shb_4/. It has no edits to existing files.
- All flags are `registered/enabled/live = false`, and nothing reads the lane name, so it is inert.
- The patch has no absolute paths, no network or process code, and no private data.
  - The checker reaches the sheets through `root.parent / 'FINAL FANTASY XIV TC'`, which is a relative path.
  - build_xshb4.py is not in the patch. Its docstring names the D: path, which is acceptable for a lane tool.
- I did not run the checker or tests; I read them. The checker re-reads the Quest, ScenarioTree, JournalGenre, ENpcResident, TerritoryType and PlaceName sheets. test_check.py contains mutation tests.
- Name check against the local TC sheets:
  - All 39 quests matched on Name, level and PreviousQuest (39 of 39).
  - Issuer and receiver names matched ENpcResident for 38 of 39. The exception, 69312, has an EObj issuer ("從未見過的水晶"), which is not an ENpc row. That is expected.
  - That is more than 12 entries spot-checked.
- Nothing is invented. The unresolved quest-battle ids 5038/5041/5042/5044 are recorded as OPEN. The 3 resolved drafts carry caveats.

Fix before integrating (docs only):
1. STATUS.md says all 39 quests have journal 末日序曲 (JournalGenre 10). inventory.json gives 拂曉回歸 for 69299, so the journal wording is inaccurate for part of the slice. Correct it, or state that genres 8, 9 and 10 are included.
