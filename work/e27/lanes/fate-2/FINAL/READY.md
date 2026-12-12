# READY: fate-2 (2026-12-12)

**Verdict: ready-data-only.** The lane adds an inert FATE catalogue for Thanalan 140/141/145/146/147, Coerthas 155 and Mor Dhona 156 (182 entries), plus a register and a checker. No code reads them.

**Version chosen:** ours. There is no `work/codex/takeover2/fate-2`. REVIEW lists no must-fix items, so the content is unchanged. The FINAL patch was regenerated from the applied files; only the file order in the patch changed.

## Files
- `FINAL/fate-2.patch`. SHA-256 (LF): `164066d58dd37ae08586dd8c4940d436205be9b641e36fb0d3439bb0b7b1796a`. It contains 3 NEW files under `data/original-client/e27-fate-2/`: `fates.json`, `register.json` and `check_fate2.py`.
- `FINAL/register.json`: a copy. `enabled:false`, `openFates:[]`.

## Hooks the integrator must add
None. Optional: add `python -I -B -X utf8 data/original-client/e27-fate-2/check_fate2.py` to the checks. Run it from the repo root, or pass the root as the first argument.

The expected output is `checked-against-sources {'sheets': True, 'planevent': 182} problems 0`. The checker also exits 0 when its sources are missing; it then prints `'sheets': False, 'planevent': 0`. Treat that output as "not checked".

## Switch
`OF_E27_FATE2`. It is named in register.json only, and no code reads it.

## What it would make playable, and what each still needs
Playable after integration: **0** of the 182 entries. That count includes 3 excluded rows with an empty TC name: 461, 636 and 640.

Binding grades:
- A: 44
- B: 72 (INFERRED from the legacy layer)
- M: 8
- C: 58, which includes 5 conflicts: 447, 483, 553, 638 and 641

What every FATE still needs:
- **Packets:** the FATE packets, which are unknown in our docs. They need a client static read of the FateManager handler or a live capture.
- **Rules and rewards:** goal, duration and rewards. Possible sources are `game_script/fate/fatedirector.luab` in the TC index and wiki pages for samples.
- **Rule meanings and decisions:** the meanings of Rule and TypeToDoValue, and owner decisions on level sync, companions and seasonal variants. The default for all of these is none.
- **Radius convention:** see the conflicts section.

Rule host: c5-sys-fates `FateSession.cs`, keyed by Fate id. Open grade A rows first, then grade B. Never open grade C or excluded rows.

## Checks run (scratch outside the repo; HEAD cd242cec)
- `git apply --check work/e27/lanes/fate-2/FINAL/fate-2.patch` from the repo root: OK.
- Real apply in a scratch tree, then `check_fate2.py D:/Download/remake` (repo read-only for sheets and the planevent layer cache): `fates 182 checked-against-sources {'sheets': True, 'planevent': 182} problems 0`, exit 0.
- The lane `stage/` files (fates.json, register.json, check_fate2.py) are byte-equal to the patch.
- Independent spot-check with `local_excel` Column0: 10 random FATE names and 7 BNpcName names match, 0 mismatches. Row 461 is empty in the sheet too, so it is correctly excluded.
- Not run: .NET, any suite, the game or any server. No client behaviour is claimed.

## Conflicts with other lanes
- **Ids and paths:** no other patch writes `data/original-client/e27-fate-2/` or `OF_E27_FATE2`.
- **c5-sys-fates** shares 71 Fate ids. The names agree for all 71, and every territory is in c5's `observedTerritories`. Split: range and monsters come from here, and the rules from c5's `FateSession.cs`.
- **fate-1:** the ids and territories are disjoint. The schemas differ: here `position.centre/scale/radius`, there `location.position/scale`.
- **Radius conflict:** here `radius = scale.x/2` (INFERRED). fate-1's point distances favour `scale[0]`. Treat the radius as unresolved until it is measured.
