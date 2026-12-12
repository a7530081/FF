# gap-cap-4 READY

**Verdict: ready-data-only** (8 closed, inert quest records; the other 17 authored files were removed as duplicates).
**Version chosen: merge of Codex's scope with our tooling.** Codex takeover2 (`work/codex/takeover2/gap-cap-4/replacement.patch`, sha256 0b2d4be1...) ships 8 quests and drops our builder/checker. Verified against local data: its 17-id exclusion list is exactly right (my own scan of every lane patch confirms each owner: gap-cap-1 {65879 65915 65954 66055 66895}, gap-cap-2 {65620 65899 66274}, gap-cap-3 {66346}, gap-data-3 {65589 70127}, gap-data-5 {65682}, gap-data-6 {65798 65993 69398}, gap-order-3 {67255}; 65660 is in playable.json), its verify.py passes and the SHA256SUMS match, and its 8 quest files are JSON-identical to ours. Reason for a merge rather than taking Codex whole: ours keeps build.py + check.py + gc4_lib.py so the 8 files stay re-derivable from the local sheets and checkable (Codex's patch has no checker for the JSON itself). Reason for not keeping ours whole: 17 duplicate definitions would collide with other lanes.
No REVIEW.md existed; review done here (REVIEW.md written in the lane folder). Wave-3 "fix content truncated" item = the overlap dedupe, now applied.

## Changes made vs the original lane patch
1. Removed the 17 duplicate quest files; `register.json` now has `quests` (8), `covered` (16, class/job lanes) and new `deferred` (17, each with ownerLane/ownerFile/reason); `sliceIds` unchanged (41 = 8 + 16 + 17).
2. `selection.json` authored list trimmed to 8 (+ deferred). `build.py` regenerates the 8 files and register.
3. `check.py`: slice check is now authored + covered + deferred with no overlap; deferred playable.json entry is verified still listed.
**Patch:** `FINAL/gap-cap-4.patch` sha256 a54a9150aeb52e326bbe87e6de2501dbd2139e68188b9347dbbaa923e6d8963c, LF, applies to HEAD 39ef0c3f (git apply --check rc 0). `FINAL/register.json` copy.

## Files the patch adds (13, under data/original-client/quests/e27-gap-cap-4/)
Quests 65749 65769 66154 66322 66422 66477 66540 69419, `register.json`, `selection.json`, `build.py`, `check.py`, `gc4_lib.py`.

## Hooks / switch
No hooks, no switch. Loader hazard (INFERRED, ClientQuests.cs): a kill row with no counter, no `eventEnemy.levelRow` or null bnpcNameId would break QuestCatalog.Load if registered; none of the 8 retained files has it (the only one in the slice was 65589, now deferred to gap-data-3: do NOT merge it until BNpcBase 3566 has a name).

## Quests it would make playable (now: 0)
| quest | closed tokens | live need |
|---|---|---|
| 65749 刃與心, 65769 心與行, 66477 對抗巨龍的歷史 | eobj-interact quest-battle | QB 96 / 99 / 61 entry at order-dp scenes |
| 66540 奪取魔導裝甲 | emote eobj-interact quest-battle | emote id, QB 63 |
| 66154, 66322, 66422 | eobj-interact event-enemies | spawn/kill rules, K2 kill requirement, order-dp |
| 69419 手握武器的人們 | event-enemies | 5 enemy rows, displayed names via check_enemy_names.py |
Potential after capability + live measurement: 8. Playable after integration now: 0.

## Checks run
- `git apply --check` from repo root: rc 0; applied in a fresh scratch repo: `check.py --root D:/Download/remake`: files 8, issues 0 (full rebuild from sheets equals stored files). Negative tests: renamed quest -> 2 issues; dropped deferred entry -> 1 issue.
- Codex `verify.py` default mode: passes. Independent spot check (own script, original 25 files): 25 quest names, 81 NPC ids, 30 BNpcName ids: 0 mismatches.
- Not run: run-suites, game, servers, `check_enemy_names.py` (regenerates evidence).

## Conflicts with other lanes
Resolved by this FINAL (see deferred list). gap-data-3 / gap-data-6 have takeover2 alternatives for the same ids: whichever version of those lanes is integrated owns those ids; this lane no longer cares. The group predicate of this lane (164 ids, mod 4 == 3) differs from gap-cap-1..3 (84 ids), so ids outside cap-1..3 slices (e.g. 65749) are not otherwise covered.
