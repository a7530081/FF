# wire-crafting FINAL (2026-12-12, base HEAD 26eea7f6)

## Verdict
ready

The patch adds new files only, is default-off and is inert until the hooks are added. With `OF_CRAFT=1` the host still refuses every craft op with `crafting-rules-not-attached`, because the rules port is unbound (HOOKS.md part B).

## Codex version
None. work/codex/takeover2/wire-crafting does not exist.

## Fixes applied (REVIEW.md nits)
1. CraftingWireChecks.cs stub: the crystal slot `FireShard - 2` is now the literal `0`. The value is the same, so all checks are unchanged.
2. STATUS.md: the absolute scratch path containing the user name is now `<scratchpad>/wc`.
3. HEAD reference: FINAL is based on 26eea7f6.
4. Not in REVIEW, found here: P1 is now a guarded import (`try/except ImportError -> e27c = None`), and P2-P4 test `e27c is not None` first. This follows the bridge_front convention for optional modules and is the same issue WAVE4 asked wire-teleport to fix. `harness/apply_hooks.py` was updated to match.

## Files the patch adds (FINAL/wire-crafting.patch, sha256 5eae2292...cfc7)
- src/Reimagined.OriginalFront/E27/CraftingWire.cs
- src/Reimagined.OriginalFront/E27/CraftingWireChecks.cs
- work/original-client-run/e27_crafting_flow.py
- work/original-client-run/e27_crafting_replay.py

## Hooks the integrator must add
These are in FINAL/HOOKS.md, by anchor text:
- A1-A4 in Program.cs: field, construct, `craft-sync`/`craft-op` dispatch, and self-test.
- P1-P4 in bridge_front.py: guarded import, control command, and the `r_craft_result` / `r_craft_state` methods.

Part B is blocked: the rules port adapter needs an atomic RunService craft settle, a Recipe table and persisted attempt keys.

Optional: add `e27_crafting_replay.py` to the suite list. It is not named `test_*`.

## Switch
- `OF_CRAFT=1` on the host and the front (default unset = off). This is the same name as the sys-crafting rules gate.
- `OF_CRAFT_LOG_LINES=1` on the front (default off): candidate SystemLogMessage rows.

## Playable after integration
0 quests, duties or items. Crafting stays closed: every enabled start is refused until part B exists. Still needed:
- Capability: part B (atomic settle, full Recipe / RecipeLevelTable extract, attempt-key persistence, and a CraftType / level source). The rules can come from sys-crafting (`OF_CRAFT`) or from adapt-crafting-gathering's DohStage1Rules (`OF_DOH`). The integrator picks one owner.
- Live: the client request that starts a synthesis (crafting log -> 開始製作) and each craft action.
- Live: what the server must send to open the Synthesis window, and the progress packets (CraftingLog 109 layout).
- Live: whether chat rows 1150/1156/1161 come from the server or the client.
- Live: rule values (progress, quality, durability, CP, failure loss, HQ).

## Checks run (scratch `git archive HEAD` tree outside the repo; bundled dotnet with a private artifacts path; venv python -I -B -X utf8)
- `git apply --check FINAL/wire-crafting.patch` from the repo root: rc 0. A real `git apply` in scratch: OK.
- All 8 anchors occur exactly once at HEAD. `apply_hooks.py` found each once.
- OriginalFront build with patch + hooks: 0 warnings, 0 errors (TreatWarningsAsErrors).
- Host checks (harness Runner): **CRAFTING WIRE CHECKS 21/21**.
- `e27_crafting_replay.py` with the installed TC exd: **30/30**. The texts of LogMessage rows 1134/1144/1150/1151/1156/1157/1161 were read from the sheet.
- `hookcheck.py` on the hooked bridge_front: OK. With the switch off, calls go to `r_unknown`. With it on, the command and `r_craft_result` path work.
- Guard check: with e27_crafting_flow.py and e27_gathering_wire.py removed, the hooked bridge_front still imports, and `r_craft_result` / `r_craft_state` fall back to `r_unknown`.
- Combined: crafting and gathering hooks applied together in one tree. The OriginalFront build has 0 warnings and 0 errors, and crafting 30/30 and hookcheck still pass.
- Name spot-check against the installed TC sheets (tools/job_audit/local_excel.py), all verbatim:
  - Item 2 火之碎晶, 5056 青銅錠, 5106 銅礦, 5107 錫礦
  - CraftType 0 木工, 1 鍛造, 7 烹調
  - LogMessage 1150 開始製作「」。, 1156 製作「」成功！, 1161 中止了製作作業。

  That is 10 entries. The earlier REVIEW checked 32.
- NOT run: the OriginalFront `--self-test` (A4 adds 21 lines), the in-process Bridge driver, run-suites.sh, the client, and any server.

All of these are engineering checks only. No client behaviour has been observed.

## Conflicts with other lanes
- **Program.cs anchors:** wire-gathering hooks the same three anchors (`storeHost` after, `case "inv-sync":` before, `TrialMoveChecks.Run` after). Both sets were inserted together and built cleanly. Insert by anchor text and do not stack diff-form hook patches.
- **Switch:** `OF_CRAFT` is shared on purpose with sys-crafting. No other register.json defines `OF_CRAFT` or `craft-op` (grep).
- **Rules owner:** adapt-crafting-gathering (FINAL ready, `OF_DOH`) lists "B4: crafting wire" as its own future hook. Our host is that wire. Its port should be bound to one rules pack only: sys-crafting or DohStage1Rules.
- **Paths:** no other lane patch adds `E27/CraftingWire*` or `e27_crafting_*` (grep of work/e27/lanes patches).
