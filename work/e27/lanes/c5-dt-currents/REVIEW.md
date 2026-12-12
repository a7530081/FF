# Review: c5-dt-currents

Verdict: integrate (data only, inert).

- `git apply --check` OK. The patch adds 2 new files, both under `data/original-client/e27-dt-currents/`. Nothing registered (`register.json` has enabled=false). No absolute paths, network or process code. No multi-human features.
- Names: 36 entries re-read from the local TC sheets with `tools/store/exdio`: 6 PlaceName, 30 Quest names, and the EObjName values. 0 mismatches.
- The checker has real asserts (structure, sheet hash and sheet re-derivation, comparison with Codex and flight-e17, 132 replay cases, mutation self-tests). I did not run it, because the review was read-only and no suites were allowed.
- No second rule set: the per-zone all-of rule is labelled a proposal, and Codex's flight-currents.patch is not applied.
- STATUS.md is honest. It records that the 24 non-MSQ quests are undefined in other lanes and that nothing ran in the client.
- Not checked: whether the 30 quest ids exist in the repo's quest data. Take that up when the quest lane is integrated.
