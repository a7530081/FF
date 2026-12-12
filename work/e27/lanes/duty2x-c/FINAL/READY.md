# READY: duty2x-c (2026-12-12)

**Verdict: ready-data-only.** The lane adds inert data for 2.x trials and raid entries, a generator, a checker and a test. Nothing reads the folder.

**Version chosen:** ours. There is no `work/codex/takeover2/duty2x-c`.

## Changes from the lane patch
The data is unchanged. One edit, the optional fix named in REVIEW: `check_e27_2x_c.py` and `build_e27_2x_c.py` now accept the `TC_EXD` environment variable as an override for the TC tables path. The default is the read-only `named_tables/exd` path. `os` was also added to the generator's import line.

## Files
- `FINAL/duty2x-c.patch`. SHA-256 (LF): `ac81ee3d644f53b0579a47dd8ec1cad37362ad72581ab5c18c0710f419109235`. It contains 19 NEW files, all under `data/original-client/duties/e27-2x-c/`:
  - `cfc-{63,64,65,67,68,73,74,75,76,78,80,81,82,85}.json`
  - `raid-entries.json` (CFC 92-111)
  - `register.json`
  - `build_e27_2x_c.py`, `check_e27_2x_c.py` and `test_e27_2x_c.py`
- `FINAL/register.json`: a copy of the register. `registered:false`, `enabled:false`.

## Hooks the integrator must add
None. Optional: add `python -I -B -X utf8 data/original-client/duties/e27-2x-c/test_e27_2x_c.py` to the Python test list. Run it as a file, because `-m unittest test_e27_2x_c` fails to import under `-I`.

The question REVIEW left open is closed: no loader reads the subfolder. `Reimagined.Runs/ClientDuties.cs` reads `duties/index.json`. `duty_flow.py` and `duty_director.py` open `duties/cfc-%d.json` explicitly in the top folder. `tools/check_duty_data.py` reads `index.json`. A grep of `src` for GetFiles, EnumerateFiles or SearchOption found nothing on `duties/`.

## Switch
None. `registered=false`, `enabled=false`, `clear.trigger="OPEN"` and `finalDeathBinding=null` in every file, and the checker enforces these values.

## What it would make playable, and what each still needs
Playable after integration: **0**.
- Trials 63, 64, 65, 68, 74, 75, 76 and 78 have a corroborated boss name and base candidate. Each needs the trial capability for an 8-player party with recruited AI companions, a death-to-clear trigger (live capture), a 7.3 base and placement, the arrival PopRange, and the chest, exit and return reward.
- 67 also needs to know which of the 8 bosses ends the fight. 73 needs a choice between body 2802 and 2804, the same conflict as CFC 72. 80, 81, 82 and 85 have no base and need the boss identity first.
- The 20 raid entries (Crystal Tower, Coil, Second Coil Savage) carry boss names as candidates only. Every turn needs bosses, clears and the 24-player alliance capability.

Shortest live measurement: at the final death of 73, 67 and 80, record the actor Name, Base and spawn id and the quest step change. Then check in the Duty Finder whether these entries are listed and gated by item level.

## Checks run (scratch outside the repo; HEAD cd242cec)
- `git apply --check work/e27/lanes/duty2x-c/FINAL/duty2x-c.patch` from the repo root: OK.
- Real apply in a scratch tree with copies of `tools/job_audit`, `data/story/{quests,msq}/quests` and the HEAD `data/original-client/duties`: applied cleanly. The in-repo path, with no `E27_REPO` and the root taken from the file location, had not been tested before. It now passes: `check_e27_2x_c.py` reports "checked 14 trials + 20 raid entries, 0 issues" and exits 0.
- `check_e27_2x_c.py --selftest`: 8 of 8 negative controls detected.
- `test_e27_2x_c.py`, run as a file: 3 tests OK.
- Rebuild: `build_e27_2x_c.py D:/Download/remake <scratch>` (read-only) gives 16 files, all identical to the patch data apart from line endings.
- Independent spot-check with `local_excel.read_sheet` Column0: the 14 trial CFC names and 10 random BNpcName pairs (1482, 3046, 2824, 1468, 2550, 3047, 2792, 3197, 3304, 887) all match, 0 mismatches. REVIEW had already checked 75 pairs.
- Not run: .NET, any suite, the game or any server.
- Local-only input: the checker reads the untracked `data/story/quests/quests/*.json`. It also needs the TC tables and fails loudly if they are missing.

## Conflicts with other lanes
- No other patch defines CFC 63-85 or 92-111 as a duty. duty-2 lists 74 and 75 only as quest `instances` references. job-*, side-north, side-thanalan and c5-sys-weather-time only reference them.
- duty2x-b explicitly does not take 74, 75, 76, 81, 82 or 85, so there is no overlap. CFC 6, 8, 11, 15, 16, 27, 32, 57-61, 72, 77, 79, 84 and 830 are excluded here, being owned by duty-1/2/3 or already in the tree.
