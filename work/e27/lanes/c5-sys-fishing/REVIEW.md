# REVIEW c5-sys-fishing (2026-12-12, read-only review)

Verdict: **integrate**

## Checks
- `git apply --check` from repo root: OK. Applied into an empty scratch dir (outside repo): 4 new files only
  (`data/original-client/e27-sys-fishing/{register,spots}.json`, `work/original-client-run/e27_fishing_{data,replay_test}.py`),
  the same placement convention as the other c5-sys-* lanes. No existing file modified.
- Inert: register.json `enabled:false`, `switch:null`, `consumers:[]`; spots.json `enabled:false`; checker refuses `enabled:true`.
  grep of src/, tests/, work/original-client-run for `e27-sys-fishing|e27_fishing`: no consumer.
- No network/process code (no socket/subprocess/http). No user name or private data. Only absolute paths are env-overridable
  defaults to the read-only TC sheet folder (same pattern as ~80 other lane patches); reads only.
- Tests: 9 unittest cases ran OK in scratch (E27_REPO=repo, venv python -I -B -X utf8); `check` OK incl. byte-identical
  regeneration from the TC sheets. Tests assert real things (default-off refusal, name-mismatch refusal, empty-candidate refusal,
  Codex sample replay, unplaced row 1 excluded, regeneration).
- Names: independent spot-check of 86 entries against TC Item/PlaceName/Action sheets via tools/job_audit/local_excel.py,
  0 mismatches (8 random spots with all candidates + place names, 6 FSH actions e.g. 289 拋竿 / 296 提鉤 / 288 選餌,
  4 baits e.g. 2585 沙蠶, all 11 quest fish e.g. 4870 羅敏薩鯷魚, 5033 沙鯰魚). ClassJob 18 = 漁師 confirmed.
- Codex: only the candidate source idea is taken; rows rebuilt from sheets, the Codex Cast/reel rule is explicitly not adopted
  (STATUS #2). No invented rates/bait links; catch selection left OPEN. No second rule set, no rule at all.
- No multi-human features. STATUS.md is honest: client behaviour not claimed, INFERRED/OPEN labelled, out-of-scope default recorded.

## Nits (not blocking)
- `sys.path.insert(... job_audit)` is done twice in build(); harmless.
- check_file silently skips the items.json name cross-check if items.json lacks `rows`; currently works (test_name_mismatch_rejected passes).
