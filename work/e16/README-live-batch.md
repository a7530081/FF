# E16 live batch (for the next session with a real display)

Status: written and dry-run only (`-WhatIf`). **Never run by E16**: the machine had only the virtual display "WinDisc" and the owner was asleep.

## Use

```
powershell -NoProfile -ExecutionPolicy Bypass -File work\e16\live-batch.ps1 -WhatIf     # plan + static checks; starts nothing
powershell -NoProfile -ExecutionPolicy Bypass -File work\e16\live-batch.ps1             # whole batch, zero input (~30 min)
powershell -NoProfile -ExecutionPolicy Bypass -File work\e16\live-batch.ps1 -Only a4,q1 # subset, batch order kept
```

Before the real run: TV/monitor on and showing the desktop, nothing of the route running (ports 54994-54996 free, no ffxiv_dx11).
The owner's own save `state\original-client` is never used; every run gets `state\original-client-runs\e16-<id>-<stamp>`.

## What it runs (in order)

| id | what | driven by |
|---|---|---|
| a4 | teleport to Aetheryte 53 and Return to home 9: cast-bar frames (redo e15-a4) | TESTAID `travel teleport 53`, `travel sethome 9`, `acs 507 9`, `acs 0x750 1 6 0x10000001` |
| p1 | recruit PLD/SCH/NIN in 141: party list, levels, HP, looks (redo e15-p1) | control line `recruit pld sch nin` |
| cnj, gla | new characters (TESTAID lobby record by `work\e15\inject.py`), auto-fight in 140, `accept_run.py` | none |
| s152a, s152b | E10-S152 party scenario, `OF_PREPULL=0` vs `1`, `accept_run.py` | control line `recruit` at 20 s |
| m1 | M1: `travel evscene 66130 4 0xC01` vs flags 0 | TESTAID |
| q1 | `OF_SCENES_NEW=1`: 65881 accept through the real Talk route (`travel evtalk 1002279 65881`, scene 0 waits for the click), then scene 2 alone | TESTAID |

## Guarantees (implemented in the script)

- Refuses without a physical display (`work\original-client-run\display_check.ps1`: `Screen.AllScreens` must contain `\\.\DISPLAYn`; read-only, never wakes anything). Checked before the batch and before every run.
- `work\e16\dx_watch.py` enumerates the game's windows (read-only) and, on a `#32770` dialog with "DirectX" text, writes `work\e16\live\<run>.flag` and terminates that game process (never clicks the dialog); the batch then stops. It is also the per-game watchdog (Seconds + 120 s).
- `E14_NET_GUARD=1`, `E5_NO_NET_VERIFY=1`; `run_e1.ps1`'s connection watch kills the game on any non-loopback connection; the result counts `NON-LOOPBACK` lines.
- Env flags (`OF_PREPULL`, `OF_SCENES_NEW`, `OF_QUEST_TEST_AID`, `OF_FIELD_NONCE`) are set per run and restored at the end.
- Port 17431 never appears in any argument (static check). After each run: 0 listeners on 54994-54996 and no game process, otherwise the batch stops.
- Optional keep-awake of an already-on display (`work\e13\display_on.py`, execution state only, no input); `-NoKeepDisplayOn` disables it.

## Output

- Frames: `evidence\original-client\e16-<id>-NNN.png` (copies of the PrintWindow captures `logs\e16-<id>-<stamp>-NN.png`).
- Per run: `work\e16\live\e16-<id>-<stamp>.out`, `accept-e16-<id>.json`, logs `work\original-client-run\logs\e16-<id>-<stamp>-*`.
- One page: `work\e16\live-batch-result.md` (run, seconds, DirectX/watchdog, frames, evidence line counts, accept_run, leftovers, state).

All runs are TESTAID-driven or no-input engineering runs, not acceptance play.

## E17 additions (flight / dive / pillion measurements 1-7; written 2026-12-07, never run)

| id | what | switches | driven by |
|---|---|---|---|
| f1 | M1 login InitZone 0x12 -> PlayerState+0x5e9 = 1 in 141; M2 ACS 165 {0}/{1}; M3 ACS 164 set 19 (row 2818308); PlayerSetup UnlockLink 340 | `OF_FLIGHT=1 OF_FLIGHT_TEST_ZONES=141 OF_DIVE=1` | TESTAID `flight canfly 0|1`, `flight current 2818308 19`, `flight state` |
| f4 | M4 player Mount 814 (+0x2354 == 4, +0x1cd2 bit 0); M5 recruited companions' +0x22e8 on the E14 own-mount path | none | `recruit pld sch nin`, `travel unlock-mount 1`, `travel mount 1`, `travel seat`, `travel dismount` |
| f6 | M6 `OF_PILLION=1` board_steps on mount 151 (ExtraSeats 3): passenger +0x2354 == 10, +0x2355 == seat0+1, +0x88 == owner id, seat table 0x29444e8 | `OF_PILLION=1` | `recruit pld sch nin`, `travel unlock-mount 151`, `travel mount 151` (auto-seat), `travel dismount` |
| f7 | M7 ACS 41 {340, 1} -> UIState+0x19e2c bit 340 | `OF_FLIGHT=1` (only to enable the TESTAID route) | TESTAID `dive unlock` |

Each f-run passes `-FlightProbe` to `run_e3.ps1`, which starts `work\e17\flight_probe.py` (read-only: PROCESS_VM_READ, ReadProcessMemory only)
and writes `logs\<run>-<stamp>-flight-probe.txt`; the result table adds `flight-probe lines=<n>`. The env save/clear list now also covers
`OF_FLIGHT`, `OF_FLIGHT_TEST_ZONES`, `OF_DIVE`, `OF_PILLION`. Measurements 8-10 need the owner's own input (docs/original-client-play.md E17).
