# side-lanoscea FINAL (2026-12-12, against HEAD 26eea7f6)

## Verdict
**ready-data-only.** The patch adds inert data plus its checker. Nothing reads the folder until the HOOKS.md merge. This is engineering data only: nothing was observed in the client.

## Version chosen
No Codex version exists (`work/codex/takeover2/side-lanoscea` is absent), so the lane's own version is used. REVIEW verdict was "integrate" with no must-fix items. The only change in this pass is the narrower cross-lane scan in `check_side_lanoscea.py`.

## Files the patch adds
`FINAL/side-lanoscea.patch`, sha256 94050830...98dc. It has 375 new files, all under `data/original-client/quests/e27-side-lanoscea/`:
- `<questId>.json` x302
- `scenes/<questId>.json` x70
- `register.json`
- `check_side_lanoscea.py`
- `test_side_lanoscea.py`

It is the lane patch with one change in this pass: the checker's cross-lane scan is narrower (see Conflicts). The other 374 files are byte-identical to the lane patch (`diff -rq`). The patch has LF content and 0 CR bytes, and `git apply --check` from the repo root passes at HEAD.

An earlier regeneration came out with CRLF content (global core.autocrlf=true) and was discarded. This one was built with autocrlf=false. `FINAL/register.json` and `FINAL/HOOKS.md` are copies.

## Hooks the integrator must add (HOOKS.md)
1. Append the 39 `register[].file` definitions to `data/original-client/quests/playable.json`. Drop the extra `e27SideLanoscea` key if a consumer is strict. Recompute `order`, `needsTestGrant` and `prerequisitesInList`.
   - **Do not use `work/e24/quest-tools/merge_install.py` as-is.** It takes no lane register as input. It merges only E24's own `out/playable.json` (122) with its 32-quest backup. Measured against the installed list (187), it would drop 64 installed quests.
   - Merge order between the 2.0 side lanes (WAVE4-SUMMARY): side-thanalan, then side-shroud, then side-north, then side-lanoscea (last).
2. Copy `scenes/<id>.json` to `data/original-client/quests/scenes/` and rewrite `sceneMapFile` to `scenes/<id>.json`.
3. After step 1, run `check_side_lanoscea.py --post-merge`.
4. Front switch `OF_QUEST_ALLOW_HANDOVER=1` for the hand-over entries.

## Switch
None of its own (`register.json` `switches`: none, inert). Hand-over steps need `OF_QUEST_ALLOW_HANDOVER=1`.

## Playable after integration
**19 of the 39 registered.** I recomputed this transitively against the current playable.json (187 quests). It matches STATUS.

| Quest | Territory | Steps |
|---|---|---|
| 65649 正當手續 | 129 | hand-over |
| 65651 關稅包圍網 | 129 | hand-over |
| 65653 肖像畫的作用？ | 128 | hand-over |
| 65655 暗記失蹤的人 | 128 | |
| 65657 打撈夢想的漁船 | 129 | |
| 65859 輾轉於商會間 | 129 | hand-over |
| 65947 孤獨的燈塔守衛 | 135 | kill + hand-over |
| 66020 壯觀的風車群 | 135 | |
| 66271 方便的午飯 | 139 | |
| 66500 船舶墓場 | 138 | kill |
| 66569 好吃的海蜂刺身 | 138 | kill |
| 66570 難吃的海蜂刺身 | 138 | kill |
| 66678 黑渦團新兵很興奮 | 138 | kill |
| 66679 黑渦團新兵很焦躁 | 138 | kill |
| 66680 黑渦團新兵很氣餒 | 138 | |
| 66681 蝙蝠的啟示 | 138 | kill |
| 66682 母親的信 | 138 | |
| 66684 對付魚人的戰術 | 138 | kill |
| 66685 防波堤兄弟 | 138 | hand-over |

The other 20 registered quests are blocked by a previous quest that is not playable: 66010 needs 66002; 66013 and 66022 need 66012; 66023 needs 66005; 66199 needs 65645; 66372, 66377 and 66378 need 66368; 66394 and 66396 need 66393; 66553 needs 66551; 66556 needs 66555; 66565 and 66566 need 66563; 66568 needs 66567; 66687 needs 66686; 69379 needs 66644.

Each of the 19 still needs one live run:
- Scene maps are INFERRED (the mapper was validated on MSQ/class quests only).
- Kill counters should be read on the nameplate.
- Shortest path: 65655 (accept + report), then 65649 (hand-over).

## Checks run
Run in scratch outside the repo, with venv python -I -B -X utf8 and `--repo-root D:/Download/remake` read-only.

| Check | Result |
|---|---|
| `git apply --check` of the lane patch and of the FINAL patch from the repo root | OK / OK |
| Real apply in an empty scratch git repo | 375 files |
| `check_side_lanoscea.py --defs <scratch> --repo-root <repo>` (sheets on: Quest names, rewards, Item, PlaceName, ENpcResident and BNpcName compared verbatim with the installed TC sheets; other-lane scan live) | First run: 0 errors, 0 notes; inventory 320 = register 39 + conditional 31 + closed 232 + crossLane 18 |
| Lane checker rerun after lane blk-exp-route appeared (22:41) | 10 errors, 20 notes, all naming blk-exp-route (false positives, see Conflicts) |
| FINAL checker (narrowed scan) on the LF apply of the FINAL patch | **0 errors, 0 notes**, same counts |
| Negative control for the narrowed scan: a temporary fake patch and register.json in another lane folder of mine, deleted afterwards | 66500 found in a `quests/…/register.json` patch section and 66570 found in a `register.json` were both reported as claims; 66569 in a `progression/` section was ignored |
| `test_side_lanoscea.py` on the FINAL checker | 26 mutations, 0 undetected |
| `test_side_lanoscea.py` | 26 mutations, 0 undetected |
| Reachability recomputed | 19 of 39 |

Not run: client, front, any server, dotnet.

## Conflicts with other lanes
- **Register ids:** no `register.json` under `work/e27/lanes/*` (including `FINAL/` and subfolders) contains any of the 302 defined ids.
- **blk-exp-route (false positive in the checker):** this new lane's `data/original-client/progression/e27-blk-exp-route/exp-route.json` lists 66394, 66396, 66500, 66553, 66556, 66565, 66566, 66568, 66569 and 66570 (plus 20 conditional or closed ids) as `"questId"` entries inside EXP-route `closedBy` gates (`system: side-quest`). Those are mentions, not definitions: its patch adds nothing under `quests/`.
  - The lane checker matched any `"questId":` in any lane JSON or patch, so it reported them as claims.
  - FINAL fix: a `"questId"` now counts as a claim only inside quest data, meaning a file or patch section under `/quests/` or a `register.json`. A `quests/e27-*/<id>` path counts anywhere.
  - blk-exp-route depends on these quests becoming playable; it does not compete for them.
- **Cross-lane ids:** 18 ids are left to other lanes (no file here): open-levequest, open-guildhest, open-retainer, doh-BSM/ARM/CUL/FSH, open-grand-company, and side-thanalan for 65702 and 66689.
- **Checker scan:** it walks every other lane folder recursively and skips only its own. The `FINAL/` copies added by other lanes therefore count under their own lane name, so they cannot create a false clash.
- **side-north:** the only shared id is 67017, which is a prerequisite here and a definition there.
