# rotation-CNJ FINAL (2026-12-12, regenerated against HEAD cd242cec)

## Verdict
**ready**. Apply 0001 (new files only) and 0002 (one default-off hook line).

All evidence here is engine-only, from a scratch copy. Nothing was run in the client, on the host, or in a party. The lane has no row in any WAVE*-SUMMARY.md.

## Version chosen
- No Codex version exists. `work/codex/takeover2/rotation-CNJ` is absent, and `work/codex` never mentions this lane.
- The lane's own version is used. REVIEW.md had no must-fix items, and its two caveats are carried below:
  - client acceptance of 136 / 139 (UnlockLink);
  - the test project is not in the suite list.
- Content is unchanged. 0002 was regenerated, because HEAD moved the hook point from line 136 to 137. The lane copy applied only with an offset; the FINAL hunk matches exactly.
- A fresh HEAD tree with FINAL 0001 + 0002 applied is identical to the tested tree.

## Files the patch adds
`0001-cnj-whm-spec-overlay-and-checks.patch` adds new files only:
- `data/jobs/spec-overlays/cnj.json`
- `data/jobs/spec-overlays/whm.json`
- `src/Reimagined.Runs/CnjSpecOverlay.cs`
- `tests/Reimagined.CnjRotation.Checks/Program.cs`
- `tests/Reimagined.CnjRotation.Checks/Reimagined.CnjRotation.Checks.csproj`

`0002-optional-originalfront-hook.patch` adds one line in `src/Reimagined.OriginalFront/Program.cs` (Bridge.Load, line 138), after `catalog = JobData.LoadManifest(...)`.

## Hooks the integrator must add
1. Apply 0002. It is the only caller of `CnjSpecOverlay.Apply`.
   - `src/Reimagined.Server/Program.cs:27`, the historical Godot server, would need the same line if wanted. Not needed for the original-client route.
2. Optional: add `tests/Reimagined.CnjRotation.Checks` to the suite list. Run it as `dotnet <dll> <root>`; it should report 15/15.
3. After any `tools/job_audit/spec_rotations.py` regeneration or a change to `data/jobs/generated/{cnj,whm}/actions.json`, rerun:
   `python -I -B -X utf8 work/e27/lanes/rotation-CNJ/gen_overlay.py <root> <root>`

## Switch
- `OF_CNJ_SPEC_OVERLAY=1`, default off. It is read once in Bridge.Load.
- It only acts when `OF_SPEC_ROTATION != "0"` (the default).

## What it would make playable
**0 quests, 0 duties, 0 items.**

It changes the automatic damage rotation of CNJ 幻術士 (Lv1-50) and WHM 白魔道士 (Lv30-50) for the player and for AI party members. Healing and role duties are unchanged. The changes:
- the DoT 勁風 / 中勁風 waits for a time-to-kill gate (12 / 15 / 9 s);
- the instant DoT is used while moving;
- 神聖 counts 2 or more enemies within 8 m of the caster;
- 神速詠唱 waits for ttk ≥ 10.

Each of these still needs a live check:
1. Does the client accept 神速詠唱 136 and 神聖 139 after quests 66615 / 66619? The quest-complete flag packet is UNKNOWN; see `progression/CNJ.json` clientGates.
2. Field pacing for a solo CNJ/WHM in 148 / 152 compared with the e18-e20 numbers.
3. Client DoT tick timing. The engine ticks relative to application; the original uses a server-wide 3 s clock, which is OPEN.
4. 勁風 casts while walking, with no "cannot cast while moving" error, and the 勁風 → 中勁風 hotbar replacement at Lv46.
5. Whether the 神聖 stun and the 8 m radius are visible.

## Checks run
Scratch: %TEMP%/claude/s/190163945200/scratchpad/rdy4-rrh-acn-arc-cnj. Base is HEAD cd242cec.

| check | result |
|---|---|
| `git apply --check` from the repo root: 0001, 0002, then both | OK |
| fresh HEAD tree + FINAL 0001+0002, compared with the tested tree | identical |
| build CnjRotation.Checks and Reimagined.OriginalFront with the hook | 0 errors |
| Reimagined.CnjRotation.Checks | **15/15 PASS** |
| negative control (overlay folder renamed) | 8/15; the 7 overlay checks fail as expected |
| gen_overlay.py regenerated from HEAD `data/jobs/generated` | cnj.json and whm.json identical |
| sheet spot-check against the TC Action rows (read-only exd) | 6/6 match: 119 巨岩 L1, 121 勁風 L4, 127 中巨岩 L18, 132 中勁風 L46, 136 神速詠唱 L30 (UnlockLink 66615), 139 神聖 L45 (UnlockLink 66619) |
| sibling-hook merge tree (MRD / GLA / ARC / THM hooks with CNJ 0001 files), every switch off | the CNJ spec loaded by JobData is identical to the generated file. The CNJ overlay never goes through JobData. |

Not run: Combat.Checks, JobEngine.Checks and JobSim. With the switch off they cannot change: nothing but the 0002 line calls Apply. **No existing suite has ever run with the overlay on.** JobSim roles and the Combat conjurer checks load through `JobData.LoadManifest`, so they never see a Bridge.Load hook. Only CnjRotation.Checks exercises the overlay. Server.Checks (needs host state), run-suites.sh (forbidden), and any game, server or listener were not run either.

## Conflicts with other lanes
- **`data/jobs/spec-overlays/`** is shared with rotation-GLA, which writes `gla.json` / `pld.json`. There is no file collision, and the loaders cannot cross:
  - CnjSpecOverlay reads only CNJ and WHM and has its own `overlayRange` schema;
  - GlaSpecOverlay reads only gla and pld.
- **`src/Reimagined.OriginalFront/Program.cs`:** the only other lane hunks are wire-gathering FINAL `hooks-reference.patch` (lines 98 and 227, plus others). None is adjacent to line 137, so both apply with an offset. replay-real-host only adds new files.
- **Design note:** rotation-ARC and rotation-THM hook their overlays in `JobData.LoadManifest`, so they reach every host. This lane hooks in Bridge.Load, so it reaches only the original-client front. Unifying the overlay mechanism is a later refactor, not a blocker.
- **Ids:** no `register.json` defines CNJ/WHM ability ids, and no other patch touches `spec-rotations/cnj.json` / `whm.json`, `conjurer-starter.json` or the cnj/whm kits.
