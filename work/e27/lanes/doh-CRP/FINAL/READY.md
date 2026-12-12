# doh-CRP READY (2026-12-12)

**Verdict: ready-data-only** (inert definitions + checker; `register.json` has `register: []`; nothing is registerable until P1-P3 below are closed; not claimed playable).

## Version chosen
Ours (unchanged bytes). Codex version: none (no work/codex/takeover2/doh-CRP). The lane had no REVIEW.md, so the review was done here:
- applies cleanly: `git apply --check` OK at HEAD 147766fd; 20 new files, no edits, no CR bytes (LF, repo convention).
- inert/default-off: no loader reads `data/original-client/quests/e27-doh-CRP`; `register: []`, every definition `registrable:false`; no switch exists.
- no network/process code, no user paths; the only absolute path is the read-only install default (env override `DOH_CRP_TC_DIR`, `--root`, `--data` arguments exist).
- names verbatim: 13 of 13 quest names equal data/story/quests; 200 (itemId, name) pairs across all files equal `data/original-client/items/items.json`; 10 random (seed 27) of the 93 (id, name) pairs read straight from the Item sheet through tools/job_audit/local_excel: 10 of 10 verbatim (梣木原木, 棉絨短手套, 胡桃原木, 黑鐵錠, ...). `class:CRP` and the sheet name 木工師 (not the task text 刻木匠) are used and labelled.
- tests assert something: 8 negative mutations (registering 65674, renamed item, dropped/unlabelled blocker, registrable true, drifted served set, changed quantity, stray file) must be refused, plus 4 data assertions.
No fix was needed; one hazard is recorded below (tripwire).

## Files the patch adds (20) - `FINAL/doh-CRP.patch` (same bytes as the lane's 0001-... patch)
- `data/original-client/quests/e27-doh-CRP/{65720,65674,65741,65675,65676,65677,65678,65704,65705,66072,66073,66074,66075}.json`, `register.json`, `inventory.json`, `codex-compare.json`, `scene-dispatch-candidates.json`
- `tools/e27-doh-CRP/{crp_lib.py,check_doh_crp.py,test_doh_crp.py}`
(`build_lane.py`, `make_snapshot.py`, `stage/` stay in the lane folder, they are the generator, not part of the patch.)

## Hooks / switch
- Hooks the integrator must add for this lane: none in the patch. To register anything: P1 class gate (`ClientQuests.ClassJobIds`/`CategoryJobs` need CRP=8 / 木工師: same edit as adapt-crafting-gathering HOOKS A1/A2, take that one), P2 a CRP row in `guild-join-results.json` (the row is supplied as data in `65720.json` under `e27.guildJoinRow`), P3 inventory-aware hand-over (adapt-crafting-gathering HOOKS B2).
- Switch name: none. `OF_QUEST_ALLOW_HANDOVER=1` would be needed for any hand-over.
- TRIPWIRE: `check_doh_crp.py` and `test_doh_crp.py` re-derive the blockers from the live tree (`ClassJobIds` has no CRP, guild-join-results has no CRP, served set), so they FAIL ON PURPOSE once A1/A2 or the guild-join row is merged ("CRP is not in ClassJobIds"). Run them before those hooks, or regenerate data with the lane's `build_lane.py`; do not read that failure as a defect of the data.

## Quests it would make playable, and what each still needs
Playable after integration: **0**. Data-ready (`capabilityClean`, all needed capabilities in the served set {guild-join, scene-zone-move, hand-over, cutscene}, re-verified against ClientQuests.cs:105 and event_flow.py:376 at HEAD 147766fd): 10 = 65720, 65674, 65741, 65675, 65676, 65678, 65704, 66072, 66073, 66074. Not clean: 65677 (two different items to two NPCs in one sequence, no trade-multi row), 66075 (unplaced ENpc 1003074, cutscene order, extra trade args). Out of range: 67533 (蒼天, needs 65964).
Each needs: P1-P3; a way to hold the crafted item (crafting wire; HQ required for 9 items, and the Codex `CompleteNormal` is NQ-only: the lane's MISMATCH list); show-item (查看) steps typed `investigate` by the e25 generator although the target is an ENpc; live measurements: NpcTrade window listing crafted items and its answer (M2), whether show-item consumes the item, scene numbers for 65705 seq 3/4 and 66075.

## Checks run (scratch outside the repo, patch really applied in a fresh git repo; sources read from the repo read-only via `--root`)
- `check_doh_crp.py --root <repo> --data <scratch>`: 17 data files, 0 failures, registered=[].
- `test_doh_crp.py`: 13/13 passed.
- `git apply --check` from repo root: OK. All 11 doh-* FINAL patches applied sequentially in an empty scratch repo: no path collision.
- Not run: .NET, client, server.

## Conflicts with other lanes
- Path collision: none (scan above).
- id overlap (data only): `adapt-crafting-gathering` stage1.json lists 65720/65674/65741/65675/65676 (65675: 楓木方盾 2219 x3 NQ_AND_HQ in both: equal). Its HOOKS A-reg says to register the guild-join/talk pair 65720/65674 from the doh-CRP definitions: use this lane's files for them, register each id from one lane only. `side-shroud` lists all 13 CRP ids under `inventory.json` key `outOfLane` (reference only; no `<id>.json` of these ids in its patch); loose register.json files of other lanes: none; `c5-sys-achievements` mentions 65705 as data. No other register.json defines these quests.
- Hook overlap: P1 = adapt-crafting-gathering A1/A2 (do not add a second ClassJobIds edit).
