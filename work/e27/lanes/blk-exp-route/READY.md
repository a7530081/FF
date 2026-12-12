# READY: blk-exp-route

**Verdict: READY (data + checker).** The lane registers nothing, has no runtime code and changes no rule.

## Apply

- The patch is `work/e27/lanes/blk-exp-route/blk-exp-route.patch`. It adds two new files, and neither is git-ignored:
  - `data/original-client/progression/e27-blk-exp-route/exp-route.json`
  - `tools/e27-blk-exp-route/check_exp_route.py`
- `git apply --check` passes at HEAD 63f09595.
- To check after applying, run:
  `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e27-blk-exp-route/check_exp_route.py`
  It prints `OK: 117264 checks` or exits 1. If an input changed after the build, it prints STALE lines; rebuild with `work/e27/lanes/blk-exp-route/build_exp_route.py`.

## Findings

The route was walked in the server's own EXP units for all eight starting classes, plus ACN with SCH.

- **Quest EXP alone ends at Lv42.**
- Today's server data (mob factor x3) reaches Lv50 only with about 320 field kills: 9-13 gates per class.
- Three gates stall:

| Gate | Blocking quest | Kills x3 | Kills x1 |
|---|---|---|---|
| 43→44 | 66055 | 30 | – |
| **46→49** | **70057 賢者行軍行動** | **166** | **491** |
| 49→50 | job Lv50 quest + MSQ 69409 | 38-46 | – |

## What it unblocks

1. **Duty lanes and clear-exp.** This is the smallest faithful fix and needs no new multiplier.
   - Add `data/original-client/duties/clear-exp.json` rows with the sheet InstanceClearExp for:
     - CFC 11 對龍城塞石衛塔: 94,200
     - CFC 13 山中戰線澤梅爾要塞: 99,600
     - CFC 5 毒霧洞窟黃金谷: 114,700
   - Make 13 and 5 playable, including their TC 7.3 unlock side quests 66515 調查澤梅爾要塞 and 66550 黃金之谷.
   - Result: 43→44 closes with 1 clear, 46→49 with 7 activities, 49→50 with 2 clears. No extra kills; the route ends at Lv50.
   - Paying every InstanceClearExp, including the route's 6 and 8, also removes the Lv37-41 gates; the route then ends at Lv51.
   - Current state: CFC 13 and 5 have no duty data file yet, and clear-exp.json pays CFC 1/2/3/4/56/66 only. ClearExp is loaded only from that file (Program.cs:253), and DutyHost pays on every clear (DutyHost.cs:147-150).
2. **Alternative: hunting log (MonsterNote) + side quests.** This also needs no extra kills and ends at Lv50.
   - It uses 50 class entries per class, with sheet Reward and zone-bound targets, plus 92-116 ARR side quests. Ids are listed per run.
   - Needs: a MonsterNote implementation and side-quest availability.
3. **FATE and leve EXP research.** Each gate lists the FATEs and leves at its level, with names checked against the sheets. Their EXP is OPEN, so they are not counted.

## Not claimed

- Original per-kill EXP is OPEN. Kill counts use the project rule original-front-exp-v3 × 3.
- Nothing was played, and no client behaviour is claimed.
