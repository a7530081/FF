# REVIEW: wire-teleport (read-only review, 2026-12-12)

Verdict: **integrate-after-fix** (one small fix to the hooks, F1/F3; the patch itself can go in as it is).

## Checked
| Item | Result |
|---|---|
| `git apply --check wire-teleport-0001.patch` at repo root (HEAD c8be4ac6 + current working tree) | OK |
| New files only | 3 new files (`src/Reimagined.OriginalFront/E27/TeleportWire.cs`, `work/original-client-run/e27_teleport_wire.py`, `test_e27_teleport_wire.py`). Everything else (HOOKS.md, STATUS.md, harness/, stage/) is inside the lane folder. No existing line is changed. |
| Inert / default off | Host: `Attach` returns null unless `OF_E27_TELEPORT=1`, H3 is `e27Teleport?.Before(...)`. Front: F2/F4 test `e27tp.on()`. Nothing runs before HOOKS.md is applied. Exception: the F1/F3 imports, see fix 1. |
| Hook anchors | All 7 anchors occur exactly once in the current working tree (Program.cs, bridge_front.py, event_flow.py). |
| Referenced APIs exist | `TravelCatalog.Aetherytes`, `TravelAether.Territory/Group`, `TravelOutcome.No` (a record, so `with` works), `TravelHost.Result`, `travel_flow.Step/client_message/teleport_reply_steps`, `travel_packets.acs_teleport_reply/S_ACTOR_CONTROL_SELF/C_CLIENT_TRIGGER/C_ACTION_REQUEST`, `event_packets.decode_client`, `bridge_front._tsteps`, and `meta['testaid']`. F2 returns early only on the non-testaid reply path, which already ended in `return`, so nothing is skipped. |
| Absolute paths / private data | None in the patch, the harness or the .md files (the scratch paths are given as `%TEMP%/...`). |
| Network / process | None. No socket, subprocess or HTTP. The tests are offline replays with a stub rules host. |
| Names verbatim in TC sheets | All **68** rows of `data/original-client/travel/aetherytes.json` were checked against the installed `Aetheryte` and `PlaceName` sheets (named_tables/exd): every `name` equals the PlaceName text of Column14 (town/field aetheryte) or Column15 (aethernet shard), and every `territory` equals Column16 (offset 44 = +0x2c, as the lane says). That includes 9 烏爾達哈現世回廊 / 130, 34 咒術士行會前 / 130, 35 劍術士行會前（鬥技場） / 131, 38 娜娜莫新門（西薩納蘭方面） / 140 and 39/40 in 141. The test asserts only one name literally (34 咒術士行會前), and it matches. |
| Nothing invented | Code 4 for the refusal and the "host territory 0 = pass" rule are labelled implementation choices. The client codes (0xa1cb50), the 0 means self-cast behaviour (0xa1cc68) and the packet layouts are cited to existing docs. Open items are listed as OPEN. |
| Tests assert something | Yes. They check exact ACS 203 bytes (522, 32 B, {203, 0, 9, 0}), the clamp table, the op sequence, the finish-before-warp order, the e14-b2 not-attuned case, a no-false-refusal sweep over all grouped rows, and C#/Python constant parity. The C# SelfCheck also covers every grouped row. Not re-run by this review (read-only). |
| STATUS.md honest | Yes. It records what was run, keeps "never run live" and the 5 OPEN items with live measurements, and lists the suites it did not run. One stale detail: it cites HEAD 70e562f3, but the check also passes on the current HEAD. |

## Fixes before integration
1. **F1 / F3: the imports are unconditional, so they are not inert.** `bridge_front.py` deliberately keeps working when `travel_flow` / `travel_packets` are missing (`try: ... except ImportError: tfl = tpk = None`). F1 adds a plain `import e27_teleport_wire` right after that block, and that module imports `travel_flow`/`travel_packets` at import time. If those modules are missing, the front then fails to start even with the switch off. F3 does the same in `event_flow.py`, which bridge_front also imports inside a try block. Fix: wrap both in `try: import e27_teleport_wire as e27tp` / `except ImportError: e27tp = None`, and change the F2/F4 guards to `e27tp is not None and e27tp.on()`. Update `harness/apply_hooks.py` to match.

## Nits (no block)
- `aethernet_precheck` puts `wrong-source-territory` last. The host guard (H3) actually runs before the rules, so when the source territory is wrong and another check also fails, the host answers `wrong-source-territory` while the front note predicts the other reason. The note is diagnostic only. Either move the check first or mention this in the docstring.
- Because H3 runs before the rules, a wrong-source jump during combat or a run is refused as `wrong-source-territory` rather than with the rules' own gate reason. This is harmless, but it is worth one line in STATUS.
- Update the HEAD reference in STATUS/HOOKS (70e562f3) to the HEAD at integration time.
- As the lane says, apply only one of this lane and `sys-teleport/ref-default-off-teleport.patch`.
