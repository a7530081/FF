# READY: gap-order-4 (2026-12-12, HEAD 875044fd)

## Verdict
**ready-data-only.** Inert proposal data; 0 quests playable after integration. CAVEAT for the integrator: the changed rows carry the label `order-exact` (rank 2, passes the e25d order gate) although the basis is static (INFERRED / equivalence); every one of the 10 quests stays closed on a capability gate, so nothing becomes servable, but do not treat the label as live-confirmed. I kept the label because the lane's checker defines gate clearance through it (changing it changes the lane's meaning), and decided it as hook H2. The wave note "integrate-after-fix, fix truncated" was searched for and not recoverable (places searched: WAVE3-SUMMARY.md lines 10, 74-79, 95-96; work/codex/PROGRESS.md and REPORT.md (only: 65665 and 65888 divergences stay OPEN); work/codex/takeover2/gap-order-4/STATUS.md; work/e27/*.md and work/e27/lanes/*.md; no work/codex/wave*/ folder exists), so I reviewed the lane myself.

## Codex version
**No.** `work/codex/takeover2/gap-order-4/` is an audit-only patch (one evidence JSON under `data/original-client/proposals/takeover2/gap-order-4/`, inert), not an alternative of the data. Per point:
- 66 changes in 10 quests (relabel 26, rebind 29, new 8, chain-trim 3): matches our build; Codex adds nothing to take, so keep ours.
- Codex's cross-lane comparison (65665 / 65888 against gap-data-3, 65697 against gap-data-2) is correct and I re-derived it myself (see Conflicts); keep ours, take Codex's finding as a live-check note.
- Codex's own status says "OPEN, do not clear gates" and its `verify.py` for this lane no longer reproduces `audit.json` at the current tree (the gap-order-6 one does). Not used; optional evidence only, not in FINAL.

## Files the patch adds (24, nothing edited)
Under `data/original-client/quests/e27-gap-order-4/`: `register.json`; `<id>.json` x10 (65603 65665 65697 65824 65872 65888 66216 66246 66518 66603); `scenes/<id>.json` x10; `build_gap_order_4.py`, `check_gap_order_4.py`, `test_check_gap_order_4.py`.
`FINAL/gap-order-4.patch` is REGENERATED from the applied scratch tree (the original `gap-order-4.patch`, SHA-256 709c3e5755fababc5367a0dc7ecac43a10de8fb77f7b207b3245d7a33385d168, is kept beside it). Only change: `check_gap_order_4.py` compares the rebuild output newline-insensitively. Applies at HEAD 875044fd.

## Hooks the integrator must add
None to merge as data. If the bindings are merged see `FINAL/HOOKS.md`: scene-map OVERRIDES in `work/lane-scenes/build_scenes.py`; changed rows carry label `order-exact` (rank 2, static basis only); one lane per quest id; chain-trim revert rule.

## Switch
None. `register.json` has `quests: []` and `enabled/registered/live = false`.

## Quests / duties / items made playable
**0.** Order gate cleared (static) for 10: 65603 (needs eobj-interact), 65665 (quest-battle), 65697 (hand-over, quest-battle), 65824 (eobj-interact, event-enemies, quest-battle; counter policy and UI8 gates open), 65872 (quest-battle), 65888 (hand-over, quest-battle), 66216 (quest-battle, scene-zone-move), 66246 / 66518 / 66603 (event-enemies). `SUPPORTED_CAPABILITIES` today = guild-join, scene-zone-move, hand-over (needs OF_QUEST_ALLOW_HANDOVER=1), cutscene. Each quest then still needs one live walk of the first step to confirm the scene number (see STATUS.md tables). 9 quests stay OPEN with a shortest live measurement; 10 are covered by msq/class/job lanes (verified: a `<id>.json` exists in job-BRD, job-SCH/SMN, class-PGL/job-MNK, job-WAR, job-MNK, class-CNJ/job-WHM, job-SMN, job-MNK, job-SCH, job-PLD).

## Checks I ran (scratch outside the tree, autocrlf false)
- `git apply --check` at HEAD 875044fd: OK; real apply in scratch: OK (24 files).
- `check_gap_order_4.py <repo> <scratch lane folder>`: quests checked 10, notes 0, issues 0 (sheets read). `test_check_gap_order_4.py <repo>`: all tests passed (positive + 13 negative; they assert that mutated copies are rejected). Both with autocrlf=true and false.
- Own sheet check: 60 unique NPC/EObj refs against ENpcResident / EObjName: 0 mismatches. Scene content spot checks consistent.
- Coverage claims (10 covered quests) verified by grepping `+++ b/.../<id>.json` over all lane patches: all 10 present.

## Conflicts with other lanes defining the same ids
- 65665 with gap-data-3: ours seq 2 1000740 -> 18 and seq 3 1000740 -> 19 (chain [18,19] trimmed to [19], label order-exact); gap-data-3 keeps seq 3 head 18 with chain [18,19] (label structure) and 1000512/1000513.. rows listed in a different order. Real difference only in the seq 3 chain.
- 65888 with gap-data-3 (measured from both patches): seq 4 chain [13,14] equal; seq 5 differs only for EObj 2001757 (ours head 21, gap-data-3 head 20) and the seq 5 actor rows carry the same scenes 15-19 under different labels (ours join / order-exact, gap-data-3 `e27-inferred`).
- 65697 with gap-data-2: same seq 3 -> scene 5 binding (Codex counted 12 identical rows; not re-counted by me).
- Owners (`arr-quest-status-v2.json`, confirmed in the sibling FINAL registers at handback): 65665 and 65888 definition = gap-data-3, scene map = gap-order-4 (this lane); 65697 definition = gap-data-2, scene map = gap-order-4. So take the definition from gap-data and the scene bindings from this lane, but only after the chain-trim live question is answered (does 18 still play before 19 at 65665 seq 3); until then register nothing from this lane. gap-cap-4 FINAL also lists 65697.
- Other STATUS mentions only (no definition): 65769 gap-cap-4, 66057 / 66995 gap-data-5, 65603 class-ARC.

## Line endings (checked)
The repo has `core.autocrlf=true`, no `.gitattributes`, and existing data files are committed as CRLF (`git ls-files --eol`: i/crlf w/crlf). Applying the patch under autocrlf=true writes CRLF files, which made the original rebuild-vs-shipped comparison fail. `check_gap_order_4.py` now compares newline-insensitively; the FINAL patch was applied in scratch under autocrlf=true and false and the checker and tests were run in both (same result).
