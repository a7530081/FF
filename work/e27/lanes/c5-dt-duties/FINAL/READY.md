# READY: c5-dt-duties (2026-12-12)

**Verdict: ready-data-only**

## Version chosen
- **Codex version: none.** There is no `work/codex/takeover2/c5-dt-duties/`, and no takeover2 wave or waves45 STATUS names this lane.
- **Ours is used.** It supersedes Codex `work/codex/dt-base/duty-results`. Do not apply its 14 `cfc-*.patch` files, for these reasons:
  - every one has `bosses: []`;
  - 6 have a null `entrance.marker`, which the loader throws on;
  - they contain private `D:\` paths;
  - they would be a second rule set under `proposals/dt-duties`.
- **Codex's 14 clear stages agree with ours.** We re-derived them from `data/story/msq/quests`, and all 14 match.

## Fix applied
The only change from the lane's old patch is the review nit: the checker docstring now names `check_e27_dt.py` instead of `check_e27_sb.py`. Everything else was rebuilt byte-identical with `build_e27_dt.py --repo D:/Download/remake`.

## Patch
`c5-dt-duties.patch`. `git apply --check` from the repo root passes. The patch adds 14 new files under `data/original-client/duties/e27-dt/`:
- `cfc-{824,825,826,827,829,832,1008,1027,1028,1030,1061}.json`
- `register.json`
- `check_e27_dt.py`
- `test_e27_dt.py`

`register.json` in this folder is a copy of the patched register. `src/` holds the FINAL checker, tests and make_patch.

## Hooks the integrator must add
None are needed to apply the patch: the data is inert. To turn a duty on later, these are required:
1. **Add the duty to `data/original-client/duties/index.json`**, the file that DutyCatalog and ClientDuties read. Do this only after a live death record for that duty.
2. **Change `DutyQuestResults` to key on (cfc, quest).** Today it keys on cfc alone; this is a shared-code change (WAVE5 0.4). It does not affect DT ids directly, but the DT duties go through the same table.
3. **Fix the off-by-one in `replay()` in c5-hw-duties and c5-sb-duties.** They credit from `completesSeq-1`, one stage early. This lane implements the correct accept-at-`completesSeq` → `advancesToSeq` rule. Fix it in those lanes or at integration, so that one reference rule remains.

**Switch:** none. Every item stays off: `registered:false`, `enabled:false`, `completion.enabled:false`, `finalDeathBinding:null`, and placement `OPEN`. The checker fails if any of these changes.

## Playable after integration: 0
11 duties have a bound final-boss candidate, and none is playable yet. Each one needs:
- the local server's party-duty capability: entry, arena placement, Duty Support recruitment and the death → clear trigger;
- one live death record of the final actor (BNpcName, BNpcBase, spawn id) and the quest stage change.

| CFC | Duty | Quest → seq | Final body (BNpcName / BNpcBase) |
|---|---|---|---|
| 826 | 叢林激流生息河岸 | 70415 s3 | 12711 亞巴頓 / 16741 |
| 824 | 通天絕壁沃克佐莫山 | 70427 s1 | 12705 固伏魯 / 16735 |
| 829 | 神聖禁地深空天坑 | 70445 s5 | 12728 錘顱巨兵 / 16839 |
| 825 | 魂魄工廠創生設施 | 70481 s2 | 12695 實驗體安波羅修 / 16765 |
| 827 | 記憶幻想亞歷山德里亞 | 70495 s2 | 12729 清除者 / 16846 |
| 1008 | 廢棄據點玉韋亞瓦塔實驗站 | 70782 s4 | 13610 魯尼皮亞提 / 17996 |
| 1027 | 王城遺跡永護塔底 | 70840 s2 | 13749 靈變柱 / 18318 |
| 1028 | 永久幽界中央終端 | 70907 s2 | 13974 某些人的記憶 / 18622 |
| 832 | 艷翼蛇鳥殲滅戰 | 70430 s4 | 12854 艷翼蛇鳥 / 16661 |
| 1030 | 澤蓮尼亞殲滅戰 | 70840 s4 | 13861 澤蓮尼亞 / 18371 |
| 1061 | 永恆黑暗殲滅戰 | 70907 s4 | 14093 `永恆黑暗 ` (trailing space, verbatim) / 18544 |

Held items, with no file in the patch:
- **831, 995 and 984** each have two candidate bodies or two name rows. Each needs a death record.
- **The 5 solo quest battles** (828, 983, 982, 998, 1009) need a solo scripted-battle capability.

## Checks run
All checks used the Python venv with `-I -B -X utf8`, in a scratch copy made with `git archive HEAD data src tools` outside the repo.
- **Rebuild.** `build_e27_dt.py --repo D:/Download/remake --out <scratch>` produced 11 files, 3 held/open and 5 solo. The diff against the old patch is the docstring line only.
- **Real apply of the FINAL patch in scratch, no env vars.**
  - `check_e27_dt.py --selftest`: 11 duty files (sheets read), 0 issues, 18/18 mutations detected.
  - `test_e27_dt.py`: 12 tests OK.
- **Independent spot-check with `tools/store/exdio`** (the earlier review used `local_excel`), 0 mismatches:
  - 11 ContentFinderCondition names (col 43) match `tcName`;
  - 11 BNpcName names (col 0) match `displayName`, including the trailing space on 14093;
  - BNpcBase rank 2 for all 11 final bodies.
- **Not run:** `tools/job_audit/check_enemy_names.py`, because it does not scan `duties/`. The lane checker applies the same verbatim-name rule.

## Conflicts with other lanes
- **No other lane writes `duties/e27-dt` or binds these CFCs to a boss.** I scanned all `work/e27/lanes/*/register*.json` and `*.patch`.
- **These lanes reference the same CFCs and are complementary:**
  - **x-dt-2 and x-dt-3** quest definitions list them as instance-duty steps, and the sequences agree. For example, x-dt-3 lists 70481 → 825 at seq 2 and 995 at seq 4, which matches `completesSeq` here.
  - **c5-sys-weather-time** lists weather per CFC, which is a different topic.
- **Shared-rule conflicts** are listed under hooks 2 and 3: the hw/sb `replay()` off-by-one and the `DutyQuestResults` key.

## Final recheck
At HEAD 147766fd, `git apply --check` passed for all four c5-dt FINAL patches. Since f61df076 only `work/codex/` has changed. All four FINAL patches were applied together in one scratch tree and every lane checker passed there: currents fails 0, optional FAIL 0, jobs 0 problems, duties 0 issues.
