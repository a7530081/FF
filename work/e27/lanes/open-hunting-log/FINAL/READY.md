# READY: open-hunting-log (2026-12-12, HEAD cd242cec)

**Verdict: ready-data-only** (4 inert new files; no consumer, no hook, nothing playable).

**Version chosen: Codex takeover2 `open-hunting-log-0002.patch` (full replacement of our 0001; never apply both, they add the same paths).**
Per-fix decisions:
- Empty-name target rows (REVIEW fix 1 and 2): TAKE Codex. I re-read the sheets: MonsterNoteTarget has 850 rows; 641 have BNpcName id > 0 with a non-empty TC name, 208 (plus row 0) do not. Our 0001 listed those 208 with id 0 / empty name (our checker passed them); Codex removes them and its checker rejects id 0 and blank names. 10 random kept targets re-checked verbatim against BNpcName (e.g. 736 妖紅花, 368 灘齒魚人, 591 風揚迷霧術士): all equal.
- pagesFullySpawnable: TAKE Codex (counts empty pages out): 9 class logs 50 each, 黑渦團/雙蛇黨/不滅隊 22/22/21 (ours claimed 42/42/41; only 30 pages are populated per GC log).
- Checker strength: TAKE Codex (re-reads MonsterNote/MonsterNoteTarget/BNpcName, no skipped sheet check, requires EXD_ROOT). KEEP ours for nothing else: the Codex builder only refreshes names/coverage from our reviewed snapshot (aborts on identity drift), the page/unlock snapshot is ours.
- REVIEW fix 3 (INFERRED Column1 / Column6-9 stay out of consumers): already enforced by Codex `consumerPolicy.enabled=false` and the checker asserts the INFERRED labels remain.
Codex's counts were re-derived, not trusted.

## Files in FINAL
`open-hunting-log-final.patch` (byte-identical to Codex 0002; `git apply --check` OK at HEAD cd242cec), `register.json` (the one the patch adds), `READY.md`.

## Files the patch adds (4, new only)
`data/original-client/e27-open-hunting-log/`: `hunting-log.json` (641 targets, 12 logs x 50 pages, 17 unlock quests), `build_hunting_log.py`, `check_hunting_log.py`, `register.json`.

## Hooks / switch
None. No code reads these files. No switch name (register has `sharedListsTouched: []`). Integrator adds nothing.

## Playable after integration: 0
Quests: the 17 class unlock quests (65557 ARR ... 66069 PGL etc.) are already in playable.json; this lane changes none. The hunting log itself needs: (1) the packet or unlock-state that opens the Monster Note window (OPEN, needs a live login capture), (2) a per-character kill tally on FieldKillView.BNpcNameId + persistence, (3) page unlock/rank rule and reward formula (Column1/6-9 INFERRED), (4) GC enlistment for the GC logs. All need live measurement or sources.

## Checks run (scratch apply of the FINAL patch, `git -c core.autocrlf=false apply --whitespace=error-all`, REPO_ROOT=repo, EXD_ROOT=TC named_tables/exd)
- `git apply --check` from repo root: OK.
- `check_hunting_log.py`: "Static target identities verified" (raises on any mismatch).
- `build_hunting_log.py` (no --write): idempotent (no diff vs committed JSON).
- Independent: 641 valid / 208 invalid targets recounted; 10 random names; pagesFullySpawnable list read back.
- Not run: .NET, game, server, live client. No client behaviour claimed.

## Conflicts with other lanes
No path or id collision (grep of all lane patches and register.json for `e27-open-hunting-log`: only this lane). Topic overlap: open-grand-company (GC enlistment, owns the GC mapping that hunting-log's 1000001/2000001/3000001 groups depend on; mapping stays INFERRED here); c5-sys-hunts is the Hunt-bill lane (different sheets).
