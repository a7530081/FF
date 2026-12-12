# gap-unlock-1 READY

**Verdict: ready-data-only** (inert data; the 5 ids in `register[]` are advice for the integrator only, nothing reads the file; WAVE3-SUMMARY decision 0-3 and section 5.1: merge the data, do not register until the owner decides on the duty-unlock effect).
**Version chosen:** ours (no work/codex/takeover2/gap-unlock-1). REVIEW.md: "integrate", no must-fix; optional note (INSTALL_EXD constant in build/check) kept: same convention as tools/story/build_msq.py.
**Patch:** `FINAL/gap-unlock-1.patch` (regenerated against HEAD e8c0de7e from a scratch tree; identical to the lane patch except full-length index lines) sha256 e1e37b6940790cfca1521ef1ffca8450374443d6a84b11a6d655660e55a3ad8f; `FINAL/register.json` = the register inside the patch. No HOOKS.md in this lane.

## Files the patch adds (23, all under data/original-client/quests/e27-gap-unlock-1/)
20 quest files: 65630 65893 65895 65966 66060 66233 66237 66300 66457 66550 66664 66666 66668 66671 66677 66744 66752 66946 67060 67062; `register.json`; `build_gap_unlock_1.py`; `check_gap_unlock_1.py`.

## Hooks / switch
- Switch: none. Nothing in src/ or work/original-client-run/ reads the folder (re-checked at e8c0de7e: ClientQuests.cs loads playable.json and quest-exp.json only). `register.json` has no `enabled` key, its `switch` field says "none: data only".
- Hooks needed only to make the quests useful (none to stay inert): (1) a duty-unlock consumer: DutyHost.Unlocked (src/Reimagined.OriginalFront/DutyHost.cs) reads only `DutyDef.UnlockQuest`; it needs an any-of list filled from Quest.InstanceContentUnlock, plus duty files for the CFCs that have none; (2) the cleared-duty gate (`Quest.InstanceContent[]`) for 65966 66671 66946; (3) the GC gate for 66664 66666 66668 66237 (open-grand-company); (4) instance entry for the instance-duty quests. If registering: copy the top-level record without the `e27gu1` key into playable.json.
- Checker inputs outside Git: the TC sheets at `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` and the untracked `state/test-work/story-schemas/*.yml` (Quest, InstanceContent, ContentFinderCondition).

## Quests it would make playable (now: 0)
| quest | state | still needs |
|---|---|---|
| 66300 埋在聖堂中的疑惑, 66550 黃金之谷 | CANDIDATE, no previous quest | owner decision to register; duty unlock CFC 9 / CFC 5 has no consumer; live: report-scene packets and unlock image (UNLOCK_IMAGE_DUNGEON etc.) |
| 66233 日影地修練所的邀請 | CANDIDATE | previous 66110 not listed (test grant); CFC 7 unlock pending |
| 66744 魅惑航路的歌聲, 66752 逝於銅鈴銅山 | CANDIDATE | previous 70058 not listed (test grant); CFC 17 / 18 unlock pending |
| 66671, 66946 | closed: duty-clear-gate | cleared CFC 5 / CFC 7 state |
| 65630 65893 65895 65966 66060 66457 66664 66666 66668 66677 67060 67062 66237 | closed | instance-duty, eobj-interact, GC gate, trade event item, order-dp (per-quest list in register.json `held[]`) |
Potential after owner decision: 5 (each can be finished with served capabilities, but finishing unlocks no duty until hook 1 exists). Item/mount: 66237 陸行鳥笛 + QuestRewardOther 17 stays closed.

## Checks run (2026-12-12)
- `git apply --check` from the repo root on FINAL/gap-unlock-1.patch: OK. Applied in a fresh scratch git repo outside the project (23 files).
- `check_gap_unlock_1.py --repo-root D:/Download/remake` from the scratch-applied copy (repo read-only; its inputs data/, src/, work/codex/arr-base are clean against HEAD): **0 errors**, 20 quests. Notes "NOW SERVABLE by capability" for 66233 66237 66300 66550 66671 66744 66752 66946 are expected (tokens served; 66237 66671 66946 are still blocked by open items).
- `build_gap_unlock_1.py` at HEAD into scratch: content identical to the patch files (only CRLF vs LF line endings, Windows write).
- Served sets at HEAD unchanged: host and front = cutscene, guild-join, hand-over, scene-zone-move.
- Not run: run-suites, game, servers, check_enemy_names.py (0 enemy rows; it also writes into the tree).

## Conflicts with other lanes
- 66060: gap-data-6 also defines it (data/original-client/quests/e27-gap-data-6/66060.json) as a RETIRED variant (issuer 1034221 unnamed; successor 70058) and found receiver 敏菲利亞 1006692 at Level 4259227, which this lane records as unplaced. Different folders, so no apply conflict; merge only gap-data-6's record and never offer 66060 (WAVE3 decision 4).
- 66237: open-chocobo register `blockedQuests` owns the chocobo system; this lane only holds data. Do not register it from here.
- No other patch or register defines the remaining 18 ids (scan of every work/e27/lanes/**/*.patch file header and every register.json / READY.md for the bare ids; side-lanoscea only cites 66744 as a previous quest).
