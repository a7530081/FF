# READY: c5-arr-post (2026-12-12, HEAD f61df076)

## Verdict
**ready-data-only.** This lane is a reconciled station table (2.1–2.55, stations 142–221, 80 quests) plus a checker. It defines no quest, no switch and no code path.

## Codex version
**None.** `work/codex/takeover2/c5-arr-post/` does not exist. The lane compares Codex `work/codex/arr-post/scope.json` and `work/codex/arr-base/quest-status.json` as data only. Every name, order and previous quest is re-derived from the TC sheets, and Codex `FiveSages.cs` is not adopted (it would be a second rule set).

## Files the patch adds
`FINAL/0001-e27-c5-arr-post.patch` adds 4 new files (sha256 7ab2f330…aa16):
- data/original-client/quests/e27-arr-post/stations.json
- data/original-client/quests/e27-arr-post/register.json (`FINAL/register.json` is a copy; `quests: []`, `switches: []`)
- tools/original-client/quests/e27_arr_post/arr_post.py
- tools/original-client/quests/e27_arr_post/test_arr_post.py

## Fixes applied (REVIEW.md nits)
1. **Clean-clone failure.** The checker needed the untracked `state/test-work/story-schemas/04c6….Quest.yml`. It now falls back to the tracked, byte-identical `work/lane-leves/schemas/Quest.yml`.
   - Both are pinned to SHA-256 014d8b64…d6ce. Line endings are normalised to LF before hashing, so a `core.autocrlf=true` checkout matches. Any other content is refused.
   - A test was added, covering CRLF, a wrong hash and a missing file.

   **Merge-step fix.** After the documented 65963 drop from msq2x-24-25 `open[]`, the shipped table failed its own check with `quest 65963 otherLanes … lanes {}`.
   - The checker now ignores the superseded duplicate listing in that comparison. Any other lane change is still reported.
   - The conflict test accepts `[65963]` before the merge step and `[]` after it.
   - A test was added.
2. **Fixed install path.** `--exd` (env `E27AP_EXD`) now overrides the hard-coded TC install path.
3. **Owner decisions.** These remain owner items, listed under hooks below; nothing was decided here.

## Hooks the integrator must add (FINAL/HOOKS.md)
No code hooks.
- **Merge step.** When msq2x-24-25 is merged, drop 65963 from `e27-msq2x-24-25/register.json` `open[]`.
- **Re-check.** After the three msq2x lanes are merged, rerun `arr_post.py check --merged`.
- **Shared-rule queue (owner decision).** 66711 拂曉之所在 is installed and advances seq 1 after the first of its five qty-0 talks (ClientQuests.cs:545 and :419). The proposed fix is option A, a shared rule for multi-target talks with qty 0. It is not patched here.

## Switch
None.

## What it makes playable after integration
**0.** This lane adds no quest; the 4 quests registered in the table come from their own lanes:
- 69415 and 66993 from msq2x-21-23.
- 65588 from msq2x-24-25.
- 65963 from msq2x-255. It is reachable only with a test grant, because 65962 is OPEN.

Measurements still needed for this range:
- **66711 (installed today).** The rule probe `Accept(66711)` then `Talk(1007533)` is predicted to report seq 255. In the client, check whether the journal keeps the other four ToDos after 雅・修朵拉.
- **65963.** The msq2x-255 live questions: scene 2 after accept, the YesNo status, and the position after scenes 4 and 8.
- **The natural walk stops at 69410 追星** (st143, event enemies). The external start 70058 is not installed either.
- **The other OPEN quests.** The table records each one's exact blocker in `laneDetail`.

## Checks run
All checks ran in scratch on `git -c core.autocrlf=false archive HEAD`. That copy has no `state/`, so it is the clean-clone case. Lane registers came from `git apply` of the three msq2x patches.
- `git apply --check FINAL/0001-e27-c5-arr-post.patch` from the repo root: OK. A real apply into a fresh copy also works.
- `arr_post.py build --lanes …`: counts installed 37, registered 4, open 39. The rebuilt `stations.json` and `register.json` are **byte-identical** to the shipped files at HEAD f61df076.
- `arr_post.py check` and `unittest test_arr_post.py` (23 tests: 21 earlier plus 2 new):

  | Mode | check | unittest |
  |---|---|---|
  | No lanes | 0 errors | OK, 3 skipped |
  | Lanes, before the 65963 drop, not merged | 0 errors | OK |
  | Lanes, before the drop, `--merged` | 0 errors | OK, 2 skipped |
  | Lanes, after the drop, not merged | 0 errors | OK |
  | Lanes, after the drop, `--merged` | 0 errors | OK, 2 skipped |

- **Clean clone with CRLF.** In a plain `git archive HEAD` copy (`core.autocrlf=true`, no `state/`) with the FINAL patch applied: check gives 0 errors and the unittests are OK.
- Names: REVIEW.md read 16 rows against Quest Name and ScenarioTree Column4, and all matched. The rebuild re-derives all 80 names from the TC sheet and is identical.
- Not run: run-suites.sh, the game, the servers.

## Conflicts with other lanes
These were found by scanning every lane's `register.json`, both lane-root and FINAL patches, for the 80 station ids.
- **Owners.** msq2x-21-23, msq2x-24-25 and msq2x-255 are the owners recorded in the table. The only overlap among them is 65963 (24-25 vs 255), resolved to 255 with the merge step above.
- **Later lanes register quests this table marks OPEN.** If they are merged, those rows' `laneStatus` / `laneDetail` become stale.
  - The checker does not catch this, because it reads only the three msq2x registers.
  - Rebuild `stations.json` after those merges, or treat it as a HEAD + msq2x snapshot.

  | Lane | Quests it registers |
  |---|---|
  | msq-c | 65614 |
  | gap-cap-4 FINAL | 69419 |
  | gap-data-4 | 66992 |
  | gap-data-6 (no FINAL) | 65624, 65904 |
  | gap-order-2 | 65589, 66894, 69419 |
  | gap-order-3 | 65610, 66992 |
  | gap-order-5 | 65960 |
  | gap-order-6 | 65605, 65901, 65962, 66883 |

  That is 13 distinct quests.
- **Double registrations between other lanes.** These are not this lane's ids, but they surfaced in the same scan. Pick one version of each:
  - 69419 is registered by both gap-cap-4 FINAL and gap-order-2 FINAL.
  - 66992 is registered by both gap-data-4 FINAL and gap-order-3 FINAL.
