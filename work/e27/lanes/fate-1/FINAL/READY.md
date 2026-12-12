# READY: fate-1 (2026-12-12)

**Verdict: ready-data-only.** The lane adds an inert FATE catalogue for La Noscea and The Black Shroud (207 entries), a packet list, a register and a checker. No code reads them.

## Version chosen: ours, with the REVIEW fixes. The Codex alternative is not used.
Codex `work/codex/takeover2/fate-1/replacement.patch` is the same three JSON files without `check_fate_1.py`. I verified this as follows:
- The parsed content of fates.json, packets.json and register.json is equal to ours. Only the serialisation bytes differ.
- I recomputed Codex's claims from our `fates.json` using the attribution rule stated in its verify.py, without running its script: 207 entries, 193 distinct (territory, instanceId) locations, 170 entries with BNpc rows, 139 `namedWithAttributedPoints` and 14 `unresolvedSharedOnly`. All match, including the exact id lists.

Decision, one fix at a time:
- REVIEW fix 1, the hard-coded raw-exd path. Codex drops the checker. We keep it and make the path optional through `TC_EXD`. Reason: the checker is the only thing that re-reads the Fate and BNpcName sheets and the client markers and runs 8 mutations. Dropping it removes every assertion.
- Data: take ours. It is content-identical to Codex's.
- REVIEW fix 2, the scratch path in STATUS.md: done. The line in STATUS.md now reads "a session scratch directory outside the repo". STATUS.md is not in the patch.

## Changes from the lane patch
Only `check_fate_1.py` changed. `RAW` is now `os.path.join($TC_EXD, 'Fate_0_tc.exd')`, and the raw check is skipped when `TC_EXD` is unset. The docstring and the skip note were updated to match. The data is unchanged.

## Files
- `FINAL/fate-1.patch`. SHA-256 (LF): `485a29b5f0f23a6f354220e756bab9a4ed4b8be98d8525d32905901f50639b1d`. It contains 4 NEW files under `data/original-client/e27-fate-1/`: `fates.json`, `packets.json`, `register.json` and `check_fate_1.py`.
- `FINAL/register.json`: a copy. `enabled:false`, `playable:[]`.

## Hooks the integrator must add
None. Optional: add `python -I -B -X utf8 data/original-client/e27-fate-1/check_fate_1.py` to the checks. Set `TC_EXD` to the read-only named_tables/exd folder to enable the raw byte check.

## Switch
`OF_E27_FATE1`. It is named in register.json only, and no code reads it.

## What it would make playable, and what each still needs
Playable after integration: **0** of the 207 FATEs (134:18, 135:12, 137:20, 138:25, 139:13, 180:15, 148:26, 152:32, 153:29, 154:17).

What every FATE still needs:
- **Packets:** the TC ActorControlSelf 522 categories 2351-2370, the start time and time-limit carrier, and the NpcSpawn fate_id offset. These need a client static read or a live test, starting with Fate 121 in territory 148.
- **Rules:** goal counts and duration, for which there is no local column, and the BNpc roles (all OPEN).
- **Placement:** 68 entries lack a BNpc or its spawn points, and 14 are only in an unresolved shared layer.
- **Circle radius convention:** scale[0] or scale[0]/2 (see the conflicts section).
- **Rewards:** EXP, gil and seals for levels 3-70.
- **Rule 2 turn-ins:** the turn-in NPC and item.

Rule host: c5-sys-fates `FateSession.cs`, keyed by Fate id.

## Checks run (scratch outside the repo; HEAD cd242cec)
- `git apply --check work/e27/lanes/fate-1/FINAL/fate-1.patch` from the repo root: OK.
- Real apply in a scratch tree, then `FATE1_ROOT=D:/Download/remake python -I -B -X utf8 data/original-client/e27-fate-1/check_fate_1.py` (repo read-only for sheets, opcodes and state markers):
  - with `TC_EXD` unset: `fates 207 raw exd skipped (TC_EXD unset or file absent) markers checked 207 mutations 8 errors 0`, exit 0
  - with `TC_EXD` set: `fates 207 raw exd checked markers checked 207 mutations 8 errors 0`, exit 0
- The lane `stage/` JSON files are byte-equal to the patch data.
- Independent spot-check with `local_excel` Column0: 10 random FATE names and 8 BNpcName tcNames match, 0 mismatches.
- Not run: .NET, any suite, the game or any server. No client behaviour is claimed.

## Conflicts with other lanes
- **Ids and paths:** no other patch writes `data/original-client/e27-fate-1/` or `OF_E27_FATE1`.
- **c5-sys-fates** (`e27-sys-fates/fates-2x.json`) shares 80 Fate ids. The names agree for all 80, and every territory is in c5's `observedTerritories`. Split: position and monsters come from here, and the rules from c5's `FateSession.cs`. Col 39/40 is never used as a turn-in item.
- **fate-2:** the Fate ids are disjoint (0 shared) and the territories are disjoint. The schemas differ: here `location.position/scale`, there `position.centre/scale/radius`. The integrator needs an adapter or two readers.
- **Radius conflict:** fate-2 records `radius = scale.x/2` (INFERRED), while fate-1's legacy-point distances favour `scale[0]` (83% of points within scale[0], 52% within scale[0]/2). Treat the radius as unresolved for both until it is measured.
