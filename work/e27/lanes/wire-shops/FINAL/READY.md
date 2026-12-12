# wire-shops FINAL (2026-12-12, base HEAD 26eea7f6)

## Verdict
ready

Engineering only: offline host checks and front replays in scratch. Nothing was run against the client, the live session or any server.
The lane is hardening (a buy-back must name a known shop). Gil shops are already wired end to end at HEAD without it.

## Codex version
None. work/codex/takeover2 has no wire-shops folder. The Codex systems pack (work/codex/systems/shops) was a clue only: its one rule is the one implemented here.
Review fixes from ../REVIEW.md: there were only notes, no must-fix items. I refreshed the base hash and line numbers in FINAL/HOOKS.md. The patch bytes are unchanged: FINAL/wire-shops.patch is byte-identical to ../wire-shops.patch, sha256 9d176282fa6f356f956987807b7002571227ffe27d23b69b80558ccea7ef9e16.

## Files the patch adds (4, all new, nothing modified)
- src/Reimagined.OriginalFront/E27/E27ShopsWire.cs
- src/Reimagined.OriginalFront/E27/E27ShopsChecks.cs
- work/original-client-run/e27_shops_wire.py
- work/original-client-run/e27_shops_replay_test.py (not matched by the `test_*.py` glob, so register it or rename it to test_e27_shops_replay.py)

## Hooks the integrator must add (FINAL/HOOKS.md; FINAL/apply_hooks.py does all 7 on a copy)
- Program.cs, 4 lines:
  - H1: field after the `questHost` field.
  - H2: `E27ShopsWire.Attach` after `questHost = new QuestHost(...)`.
  - H3: a `case "shop-op" when e27Shops?.Guard(m) ...` line before `case "quest-op" or "shop-op" or "aetheryte-op":`.
  - H4: `E27ShopsChecks.Run` in SelfTest after DutyOpeningChecks.
- event_flow.py, 3 lines:
  - F1: optional import.
  - F2: probe at the start of `_shop_request`.
  - F3: probe at the end of `_shop_reply`.
- e27_shops_wire.apply_hooks needs LF text. On the CRLF working tree, normalise first. This is a new finding: on CRLF input it raises "anchor occurs 0 times".
- Suite runners:
  - run-suites.sh: add OF_SHOP_BUYBACK_VALIDATE, OF_E27_SHOPS_PROBE and OF_E27_SHOPS_PROBE_LOG to its unset list with the other OF_* switches.
  - tools/suite/run.py: already strips every `OF_*` variable (run.py:163). It picks front tests only by the `test_*.py` name (py_dependents), so the replay test needs a rename to test_e27_shops_replay.py or an explicit entry in either runner.
  - The 21 host checks need no runner change: they run inside the existing OriginalFront self-test after H4.
- ../HOOKS.md is now marked superseded by FINAL/HOOKS.md.
- Both FINAL helpers were rerun together on a fresh `git archive HEAD` copy. The hooked Program.cs, event_flow.py and bridge_front.py came out byte-identical to the scratch tree that was built and tested.

## Switch names
- OF_SHOP_BUYBACK_VALIDATE (host, exact "1").
- OF_E27_SHOPS_PROBE (front, exact "1").
- OF_E27_SHOPS_PROBE_LOG=<path> (optional JSONL).

All are default off. Unset: Attach and Guard return null, and every probe call returns at once.

## What it makes playable
- New playable quests, duties or items: 0.
- Shops that were already playable stay unchanged. With the switch on, a buy-back for an unknown or empty shop id is refused `unknown-shop`. Through our front that case cannot occur (INFERRED from event_flow.py). Only a synthetic host message reaches it.

Still needs a live measurement, all OPEN (one session with OF_E27_SHOPS_PROBE=1 at 麥森塔, GilShop 262151 購買道具, territory 132):
- U3: the buy carrier, yield 147 or return 710.
- The `[3,index]` buy-back form.
- The 946 EventPlay size: 1048 or 1052.
- LogMessage 1687 shown on buy.
- With OF_SHOP_BUYBACK_VALIDATE=1, a normal buy-back still completes.
- SpecialShop and questGate: content stays closed. They need traced scenes before any code.

## Checks run (scratch tree = `git archive HEAD` of src, top-level work/original-client-run/*.py and data/original-client, plus a stub docs/MASTER-SPEC-V3.1.md; wire-shops and wire-teleport patches and all 14 hooks applied together)
- `git apply --check FINAL/wire-shops.patch` from the repo root at 26eea7f6: OK.
- All 7 anchors were found exactly once in HEAD 26eea7f6 and in the working tree.
- `dotnet build` Reimagined.OriginalFront, hooked, TreatWarningsAsErrors: 0 warnings, 0 errors.
- Harness exe referencing OriginalFront, `E27ShopsChecks.Run("D:/Download/remake", ...)`: **21 PASS, 0 FAIL**. Project data was read-only and saves went to a temp dir. The full OriginalFront self-test and exe were not run.
- `e27_shops_replay_test.py` with REIMAGINED_PROJECT=D:/Download/remake: **9 passed, 0 failed (hooks integrated)**.
- test_event_flow.py, hooked against unhooked: identical PASS/FAIL list. It gives 65 PASS. The 2 FAILs are environment-only (FileNotFoundError: work/e24 data is not in scratch) and occur in both runs.
- Not run: run-suites.sh, other .NET suites, the front, the client, any server.

## Conflicts with other lanes
- sys-shops: same rule and same switch OF_SHOP_BUYBACK_VALIDATE. sys-shops/FINAL/READY.md already says `superseded-by wire-shops`. Integrate only this one.
- No register.json in work/e27/lanes defines a shop id. This lane defines no ids.
- No other lane patch adds a file at the 4 paths above.
- Shared anchor: c5-sys-beast-tribes adds hooks after `questHost = new QuestHost(` and inside `case "quest-op" or "shop-op" or "aetheryte-op":`. That is a different insertion point from H3, which goes before the case label. Both can coexist. The relative order after the questHost line does not matter.

**Final re-check (part of the checks run).**
At HEAD 1e7f4146 (HEAD moved during this pass: 26eea7f6 -> 54c880c4 -> 4dbd7f33 -> 1e7f4146), `git apply --check --whitespace=error` passes for this FINAL patch from the repo root. `git diff 26eea7f6 1e7f4146` shows no change under src/Reimagined.OriginalFront, src/Reimagined.Runs, the hooked or imported front files (event_flow, bridge_front, travel_flow, travel_packets, event_packets), or the data/tools inputs (data/original-client/{travel,items,quests,npcs,duties}, data/story, data/territories, tools/story). The scratch runs above therefore hold at that HEAD.
