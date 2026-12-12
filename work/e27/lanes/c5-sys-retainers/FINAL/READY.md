# READY: c5-sys-retainers (2026-12-12)

**Verdict: ready-data-only** (data + inert Python rules; no hook exists to add and no packet is documented, so nothing is reachable in the client).

**Version chosen:** ours (`e27_retainers_rules.py` + full venture catalogue, with Codex's task-1/Normal-1 values re-measured and kept). Codex `solo-round2/retainers/rules.patch` is replaced (class eligibility from the ClassJobCategory sheet, duration = MaxTimemin, host `fits()` predicate instead of an item count). Codex `housing/round25-staff` (yard staff on `retainers.Retainer`) not adopted; no takeover2 folder exists for this lane, so no Codex alternative to merge. Codex pass counts were not used; values re-read from the sheets.

## Files in FINAL
`c5-sys-retainers-0001.patch` (`git apply --check` OK at HEAD f61df076; content unchanged), `HOOKS.md`, `STATUS.md` (private scratch path removed, HEAD note updated), `register.json` (copy of the one the patch adds), `READY.md`. Review items handled: REVIEW nit 1 and 2 applied; nit 3 needs no action.

## Files the patch adds (5, new only, LF)
- `data/original-client/e27-sys-retainers/ventures.json`
- `data/original-client/e27-sys-retainers/register.json` (`playable: false`, nothing reads it)
- `work/original-client-run/e27_retainers_build.py`
- `work/original-client-run/e27_retainers_rules.py`
- `work/original-client-run/e27_retainers_test.py`

## Hooks / switch
No hook now (HOOKS.md). The integrator adds only `OF_E27_RETAINERS` to the suite runner unset list. Switch `OF_E27_RETAINERS=1` (default off; `Ventures()`/`inferred_tier()` raise PermissionError when off; nothing imports the module).

## What it would make playable
Playable-after-integration count: **0**. Catalogue only: 1104 RetainerTask rows, of which 176 are rule-open (168 in 戰鬥精英 魔法導師 category 34, 8 in 漁師 category 19; none for 採掘師/園藝師) and 928 closed with a reason (incl. 125 random ventures, 801 rows with unmeasured condition columns). Needs: the CustomTalk 720905 desk flow, retainer-maker/693 RetainerInformation payloads, the retainer container 10000..10006 flow, venture accept/result packets, a roster store with persistence, and the hire gate (open-retainer OPEN 1). Shortest measurement ladder in STATUS (3 rungs).

## Checks run (scratch only)
- `git apply --check` repo root: OK; real apply to an empty scratch git repo: OK.
- `e27_retainers_test.py` in scratch with `tools/store` copied: `986 checks, 0 failed` (reads the TC named_tables EXD via the builder and compares with `D:/Download/nj4h96/tables`; asserts rebuild == committed file).
- Own name check: all 946 item names in ventures.json compared to `data/original-client/items/items.json` (derived from the TC Item sheet): 0 differences, 0 missing; 12 random samples printed OK (e.g. 5118 金礦, 36523 毛栗蟹, 12882 庫爾札斯茶葉). REVIEW additionally checked 17 entries directly against the TC sheets and 993 names against nj4h96.
- No .NET, suite runner, server or game.

## Conflicts with other lanes
None. `open-retainer` owns the unlock quests, desks and items under `data/original-client/e27-open-retainer/` and the tool path `tools/original-client/e27-open-retainer/`; this lane uses `e27-sys-retainers` and `work/original-client-run/e27_retainers_*` (different paths, no shared id definitions: open-retainer only lists RetainerTask sheet shapes as "column meaning OPEN"; this lane supplies the column values). Integrate open-retainer first or either order; register.json lists it under `dependsOn`. No other lane references `OF_E27_RETAINERS`, `e27_retainers_*` or `Retainer*` rules.
