# doh-GSM FINAL / READY (2026-12-12, HEAD 5e744f74)

**Verdict: ready-data-only** (inert data + checker; nothing becomes playable from this patch alone).
**Codex version:** none (no work/codex/takeover2/doh-GSM). The Codex crafting/gathering packs 6 and 8 were compared against the sheets in STATUS.md (0 value diffs; coverage gaps only).
**Patch:** `FINAL/doh-GSM.patch` (sha256 prefix bd89b40e6996e8bf), regenerated against HEAD; content identical to the reviewed `doh-GSM.patch` except real `index` blob hashes. No must-fix item existed (REVIEW.md: integrate, caveats only), so nothing was changed.

## Files the patch adds (22, all new, 0 edits)
- `data/original-client/quests/e27-doh-GSM/register.json` (`register: []`), `<id>.json` x14 (65723 66144 66146 66147 66149 66150 66151 66152 66153 66191 66192 66193 66194 67606), `65723.playable.json`, `66144.playable.json`, `scenes/65723.json`, `scenes/66144.json` (hand-set alignment = INFERRED), `recipes-gsm.json` (24 Recipe rows)
- `tools/e27/check_doh_gsm.py`, `tools/e27/test_check_doh_gsm.py` (8 tests)
`FINAL/register.json` = copy of the shipped register.

## Hooks the integrator must add: none for the patch (nothing reads the folder).
To make anything playable later: (1) class model: GSM missing from `ClassJobIds` / `CategoryJobs` (see adapt-crafting-gathering HOOKS A1/A2 which add 金工師 -> GSM = 11); (2) merge the two `*.playable.json` entries + their scene files into the playable list; (3) crafting/hand-over/gather capabilities for 66146+.
**Switch name:** none.

## Would make playable
- From this patch alone: 0.
- Candidates after the hooks above: 2 (65723 如何加入金工師行會, 66144 金工少女賽倫蒂碧提), talk-only. Still needs live measurement: the client's join answer for 65723 (YesNo result 1), class-change/gear-set prompts, reward scene for 66144, ClassJob 11 admission (no ClassJobUnlock on 65723).
- 66146-66194 (11 craft-item quests) and 67606: blocked (need crafting synthesis, real item hand-over that reads the bag, gathering nodes, HQ; sources of 黑蝶貝, 羚羊角, 狼之牙 OPEN).

## Checks run (scratch overlay outside the repo, venv python -I -B -X utf8)
- `git apply --check FINAL/doh-GSM.patch` from repo root: OK; real apply into empty scratch git dir: OK.
- `check_doh_gsm.py` (no sheets): PASS 0 failures; with `--sheets --tc "D:/Download/FINAL FANTASY XIV TC"`: PASS 0 failures.
- `unittest` test_check_doh_gsm: 8 tests OK.
- Independent spot-check by me: 14 quest names == data/story/quests/quests/<id>.json name (0 bad); 90 item id/name pairs == Item sheet (col 9) (0 mismatch); NPCs 傑麥姆 1002280, 賽倫蒂碧提 1004093 == ENpcResident (0 bad).
- No client, server, .NET run.

## Conflicts with other lanes (same ids)
- adapt-crafting-gathering `stage1.json` lists 如何加入金工師行會, 金工少女賽倫蒂碧提, 打銅要趁熱, 向衝鋒項環衝鋒, 銀胄團的請求 (first five GSM quests) as stage-1 data: same quests, separate folders (data/original-client/systems/doh-stage1 vs quests/e27-doh-GSM), no file collision. Register only one source per quest.
- c5-hw-jobs lists 67606 無形之物 (GSM, Lv50) in its coverage tables: listing only, no definition file collision.
- doh-LTW `recipes` rows for 鞣革 302 / 硬革 322 overlap the LTW rows copied into `recipes-gsm.json` (same sheet rows).
