# REVIEW replay-msq-3 (read-only review, 2026-12-12)

Verdict: integrate.

- `git apply --check` passes. 104 diff entries, all `new file mode`, no `--- a/` edits.
- Inert: new paths only (tests/fixtures/e28-replay/, tools/replay-msq-3/), no hooks needed.
- No absolute user paths (grep for Users/Download/a7530081: 0 hits). No socket/urllib/http/subprocess imports.
- Names: 15 spot-checked (quest, item, NPC names) all found verbatim in data/original-client/catalogue/msq.json or data/story/msq/quests/*.json.
- Web-sourced values (Garland BNpcName bindings) are labelled in nameEvidence/evidence fields; INFERRED items labelled in ops.
- Tests: 14 test functions with assertions; the checker validates against catalogue and data/story.
- STATUS is honest: engineering only, 70058 partial, format is own (e28-replay-quest/1), open items listed.
- Not re-run: the test suite (read-only review).
- Minor: 39 fixtures embed lane definitions; rebuild after definition merges (HOOKS.md item 3).
