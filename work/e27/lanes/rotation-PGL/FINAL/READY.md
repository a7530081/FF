# READY: rotation-PGL (2026-12-12, HEAD cd242cec)

## Verdict
**ready.** It goes live as soon as it is applied. There is no switch, and reverting the patch is the way to turn it off.

Apply exactly **one** of these:
- **`FINAL/02-pgl-mnk-gauges-engine.patch`**: recommended.
- **`FINAL/01-pgl-mnk-data.patch`**: the fallback, if the integrator refuses the four one-line engine hooks.

02 is a superset of 01, and the two cannot be stacked. See ../REVIEW.md.

## Codex version
**None.** There is no `work/codex/takeover2/rotation-PGL/`. The takeover2 wave STATUS tables and the WAVE2-5 summaries have no rotation row.

## Files
Both FINAL patches are byte-identical to the lane's:
- 01 sha256 53f2cd8b…
- 02 sha256 921f557a…

**New files** (02):
- src/Reimagined.Combat/PugilistGauges.cs
- tests/Reimagined.PglRotation.Checks/Program.cs
- tests/Reimagined.PglRotation.Checks/Reimagined.PglRotation.Checks.csproj

01 adds only the two test files.

**Edited existing files** (both patches):
- data/jobs/pugilist-starter.json
  - adds 鐵山靠 `pgl.steel_peak` (both);
  - adds 鐵山鬥氣 `pgl.steeled_meditation` (02 only);
  - adds the 疾風迅雷 `gcdSeconds` values.
- data/jobs/curated/pgl.json, mnk.json, pgl.kit.json, mnk.kit.json
  - kit resource `chakra` 鬥氣;
  - in 02 also the gauges `raptorFury` 盜龍功力, `coeurlFury` 猛虎功力 and `opoFury` 魔猿功力.
- data/jobs/spec-rotations/pgl.json and mnk.json (generated).
- tests/Reimagined.JobSim/starters-golden.txt: the 6 PGL/MNK sections.

## Hooks the integrator must add
- **Code hooks:** none beyond what 02 already contains. 02 carries its own one-line hooks in Casting.cs (x2), Kit.cs, RoleRotation.cs and GameplayKeys.cs, each marked `E27 rotation-PGL hook`.
- **After applying:** rerun `tools/job_audit/spec_rotations.py` to refresh evidence/jobs/spec-rotation-coverage.json.
- **starters-golden.txt:** this file is shared. If another lane changes it, merge by section.
- **register.json:** none needed, since no quest, duty or item ids are defined.

## Switch
**None.** The rotation changes need `OF_SPEC_ROTATION` (on by default). The trait GCD values act on every path.

## What it would make playable
**0 quests, duties or items.** It changes the rotation behaviour of 格鬥士 Lv1-50 and 武僧 Lv30-50:
- the 疾風迅雷 GCD at 2.375 / 2.25 / 2.125 s;
- 鐵山靠 at 5 鬥氣, after 66094 鬥魂不再;
- with 02: 功力 bonuses on 正拳 / 崩拳 / 連擊, and 鐵山鬥氣 filling the gauge before the pull.

Still needed live:
1. The front encoder `work/original-client-run/gauge_wire.py` has no MNK table. 鬥氣 and 功力 are therefore not sent to the client gauge. The MonkGauge.Chakra offset is MEASURED-static; the 功力 offsets are OPEN.
2. Client enable/grey-out of 鐵山靠 and 鐵山鬥氣 once the 66094 flag is sent.
3. The client recast display at Lv1, Lv20 and Lv40.

OPEN, not guessed:
- in-combat 鐵山鬥氣 gain;
- 鬥氣 from crits;
- 空鳴拳, 震腳, 輕身步法 and 真言;
- the melee role actions.

## Checks run
All checks ran in scratch from `git archive HEAD`. Nothing ran in the game, on a server, or through run-suites.

**Apply checks**
- From the repo root, `git apply --check` passes for 01 and for 02.
- It also passes for 02 together with the FINAL patches of rotation-GLA, rotation-MRD and rotation-LNC.

**01, really applied**
- PglRotation.Checks: 13/13 (data-only mode).
- JobSim:
  - validate ok (19 jobs, 167 level tables);
  - starters 27/0 with the patched golden;
  - roles 26/0;
  - rotation 12/0.

**02, really applied**
- PglRotation.Checks: 13/13 (功力 mode).
- JobSim: validate ok; starters 27/0; roles 26/0; rotation 12/0.
- spec_rotations.py reproduces pgl.json and mnk.json byte-identically.

**Combined tree** (GLA, MRD, LNC and PGL-02 FINAL patches, plus the GLA and MRD hooks)
- All four checkers pass with the switches at 0 and at 1.
- JobSim: validate ok; starters 27/0.
- Regenerating every spec file gives identical output.
- Reimagined.Combat.Checks: 114 passed / 2 failed, identical to HEAD base (114/2). The same 2 checks fail in both: the totorak checks that need `config/dungeons/totorak-study.json` and `state/` conversion cache, which were not copied.

**Names and values**
- Names: verbatim for 11 Action, 1 Status, 3 Trait and 3 Quest rows.
- Values: 25761, 36940 and traits 364-366 match the generated TC data (REVIEW.md).

## Conflicts with other lanes
- **Engine files:** no other lane patch touches Casting.cs, Kit.cs, RoleRotation.cs, GameplayKeys.cs, pugilist-starter.json, curated pgl/mnk or spec-rotations pgl/mnk.
- **Ids:** no other lane defines `pgl.steel_peak`, `pgl.steeled_meditation`, `chakra`, `raptorFury`, `coeurlFury` or `opoFury`.
- **Melee role ids:** the shared `melee.*` ids in pugilist-starter.json (PGL/LNC/ROG) are untouched.
