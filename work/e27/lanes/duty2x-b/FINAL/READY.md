# READY: duty2x-b (2026-12-12)

**Verdict: ready-data-only.** The lane adds inert duty data, a checker and tests. Nothing reads the folder.

**Version chosen:** ours. There is no `work/codex/takeover2/duty2x-b`.

## Changes from the lane patch
The data is unchanged. Two tool edits:
1. `check_duty2x_b.py` and `build_duty2x_b.py`: `TABLES` can be overridden with the `TC_EXD` environment variable. The default is still the read-only TC `named_tables/exd` path, which follows the repo convention (c5-sys-leves, c5-sys-glamour).
2. `check_duty2x_b.py`: the command line no longer passes silently when the TC tables are missing. Before, it printed "0 issues" without checking the sheets. It now exits 2 unless `--no-sheets` is given, and it prints which sources were checked. `check()` itself and the tests are unchanged.

## Files
- `FINAL/duty2x-b.patch`. SHA-256 (LF): `ed18e152a2c47fdaed5c50ad76cb13af180444b0dc0908960f990d99804ff0b2`. It contains 11 NEW files and touches no existing file:
  - `data/original-client/duties/e27-2x-b/{26,28,29,30,865,867,885}.json` and `register.json`
  - `tools/e27/duty2x_b/build_duty2x_b.py` and `tools/e27/duty2x_b/check_duty2x_b.py`
  - `tests/E27Duty2xB/test_duty2x_b.py`
- `FINAL/register.json`: a copy of the data-folder register. `registered:false`.

## Hooks the integrator must add
None. Optional bookkeeping: add `tests/E27Duty2xB/test_duty2x_b.py` to the Python test list. No loader reads `duties/e27-2x-b/`. ClientDuties.cs reads `duties/index.json`, and duty_flow.py / duty_director.py open `duties/cfc-%d.json` explicitly. A grep found no recursive enumeration of `duties/`.

## Switch
None. Every file has `registered:false`, `completion.status:"OPEN"`, `finalDeathBinding:null` and `registrable:false`, and the checker enforces these values.

## What it would make playable, and what each still needs
Playable after integration: **0**.

| CFC | TC name | Needs |
|---|---|---|
| 26 | 甦醒遺跡喀恩埋沒聖堂 | instance-duty capability; a clear trigger (final death of 3075 審理神代言者, live capture); 7.3 BNpcBase and placement of 3 bosses; entry PopRange; chest, exit and reward |
| 28 | 逆轉要害沙斯塔夏溶洞 | same; final 2904 克拉肯 (placement only from a legacy 3.3 row); whether 3013 荷爾修緹姆大副 is a separate fight |
| 29 | 邪念妖地無限城古堡 | same; which of BNpcName 3274 or 3275 (both 夜魔人) is used |
| 30 | 武裝聖域放浪神古神殿 | same; no BossMod or legacy boss rows exist |
| 865 / 867 / 885 | 里塔提恩強攻戰 / 拉哈布雷亞討伐戰 / 皇都伊修加爾德保衛戰 | scripted solo quest-battle capability; enemy roster, allies, win and loss conditions (all OPEN) |

Shortest live measurement: enter 28 with a test grant of 70058 and 65630. Record the final actor's Name, Base and spawn id at death, the quest step change, and the clear banner and chest. Then do the same for 29, noting whether 3274 or 3275 dies.

## Checks run (scratch outside the repo; HEAD cd242cec)
- `git apply --check work/e27/lanes/duty2x-b/FINAL/duty2x-b.patch` from the repo root: OK at cd242cec, and earlier at 5e744f74.
- Real apply in a scratch tree containing copies of `tools/job_audit`, `data/story/quests-index.json`, `data/story/{quests,msq}/quests` and the HEAD `data/original-client/duties`: applied cleanly.
- With the in-repo path (no `REMAKE_ROOT`), `check_duty2x_b.py`: `sources: sheets=checked, quests-index=checked`, 0 issues, exit 0. With `--no-sheets`: 0 issues. With `TC_EXD` pointing at a missing folder: exit 2, as intended.
- `python -I -B -X utf8 tests/E27Duty2xB/test_duty2x_b.py`: 8 tests OK, 6 of them negatives.
- Rebuild: `build_duty2x_b.py <scratch>` with `REMAKE_ROOT` set to the repo for read-only access gives output identical to the patch data, apart from line endings. On Windows `write_text` emits CRLF, and the patch is LF.
- Independent spot-check against the TC sheets (`local_excel.read_sheet`, Column0): 7 CFC names and 12 bound BNpcName rows match verbatim, 0 mismatches. This includes the internal space in 折角騎士 寇黑加.
- Not run: .NET, any suite, the game, any server, or `check_enemy_names.py`, which does not read `duties/`.
- Local-only inputs: `data/story/quests-index.json` is gitignored. The checker skips the quest checks when that file is absent and now prints that it did.

## Conflicts with other lanes
- No other patch defines CFC 26, 28, 29, 30, 865, 867 or 885. The other lanes only reference them: c5-hw-optional, gap-unlock-1/2 (quest instances), gap-cap-4 (QB 5063 → CFC 885) and c5-sys-weather-time. c5-ew-duties FINAL explicitly excludes 865, 867 and 885 to "ARR lane", which is this lane.
- **Topic overlap with tracked files:** `data/original-client/quest-battles/5060.json`, `5061.json` and `5063.json` already describe the quest-battle entry for quests 70057, 70058 and 70127, the same battles as CFC 865, 867 and 885. There is no path collision because they are keyed by QB param and these files by CFC. Integrator: keep `quest-battles/50xx.json` as the owner of entry and flow, and use `e27-2x-b/865|867|885.json` only for the CFC registration facts (party 1, level and ilvl sync, time limit, native texts).
- CFC 27 and 32 belong to duty-2 and trials to duty-3/duty2x-c. This lane does not duplicate them.
