# REVIEW: c5-ew-currents (read-only review, 2026-12-12, HEAD 5e744f74)

Verdict: **integrate** (data only), after the one fix below, which is already applied in FINAL/.

## Checks
- `git apply --check` of the original patch and of FINAL/c5-ew-currents.patch from the repo root: OK. Both add only 2 new files under `data/original-client/e27-ew-currents/`; no existing file is changed.
- Inert: nothing in src/, tools/ or work/original-client-run reads `e27-ew-currents`; register.json `enabled:false registered:false`.
- No network, subprocess or absolute-path code in the checker. It reads sheets through `tools/store/exdio.py`, and it reads Codex's `native.json` only for comparison. If either is missing it skips that step and prints a note.
- Independent name spot-check (my own script via tools/store/exdio, not the lane checker): 6 zone names = PlaceName col0; 12 currents (quest id = AetherCurrent col0, quest name = Quest col0, field currents have Quest 0). 18 checked, 0 mismatches. MountFlyingCondition rows {0:65536, 1:65536, 2:66060, 3:65536}. AetherCurrent 2818308 = 70058. Quest 66060 and 70058 have the same name, 超越幻想，究極武器.
- Tests assert something: the checker re-derives every current, slot, quest, EObj and Level row from the sheets. It runs 96 offline replay cases and 4 structure mutations. A planted Level change gives 2 failures. In FINAL, a planted 70057 mount-gate quest gives 1 failure.
- No invented values. The unlock rule is labelled a proposal, and all client behaviour is OPEN.

## Fix applied (must-fix from WAVE5-SUMMARY section 0.4)
- The lane proposed 66060 as the flying-mount gate. WAVE3 records 66060 as a retired version that is never offered, with successor 70058. It is also not in data/story/msq/chain.json (MEASURED by the builder: `sheetRowQuestInMsqChain:false`). FINAL keeps the sheet value verbatim and adds `mountGateProposal` (proposed 70058, label INFERRED). The checker verifies it against the sheets. This is the same fix as c5-hw-currents H1, and the owner confirms it.
