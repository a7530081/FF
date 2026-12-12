# READY kit-BLM

**Verdict: ready as an opt-in patch.** It adds data, two C# classes, checks and builder tools. Nothing changes until the one-line hook in HOOKS.md is added.
- `git apply --check` passes at HEAD 182ae008.
- A patched clean copy builds with 0 warnings and 0 errors.
- `check_blm_kit.py` passes, and `Reimagined.BlmKit.Checks` passes 112/112.

**Switch:** `E28BlmKit.Apply(catalog, jobsDirectory)`, gated by `OF_E28_BLM_KIT=1`. To revert, remove the line.

**What it unblocks**
- **BLM Lv90-95 automatic casting on the client-timed host path.** Today it never acts: the generated spec offers 詳述 in neutral, and the confirm is refused on every tick (MEASURED in `run-baseline-negative-control.txt`). With the kit the same case casts a full cycle at 312 dps.
- **No stall without gate quests.** Today, without the gate quests, Lv72-96 stops after 6 actions. With the kit it keeps a Transpose/Blizzard cycle.
- **Quest gates on 天語/通曉.** They now follow their Trait rows (67217/68128).
- **Single target** is equal or better at every bracket.
- **AoE** is better from Lv50, with Freeze → Flare → Flare Star.
- **Full kit inventory and gauge rules.** These are for the integrator and for companion work (`kit.json`).

**Conflicts with other lanes**
- **rotation-THM** (`SpecOverlay`, `overlays/blm.json`, BLM Lv40-49): superseded for BLM by this lane, which replaces Lv30-100. Its THM brackets are untouched. No file collides.
- **job-BLM and class-THM** (quest definitions 66609-66614, 65886/65889): no file overlap. Once those quests become playable, the interim rule stops satisfying them, and the kit then needs them completed. That is the intended behaviour, and the "none" mode tests it.
- **blk-level-cap:** relevant only to BLM beyond the current cap. The rules side already levels to 100.
- **Other kit-* lanes:** separate `e28-kits/<JOB>` folders and class names, so no overlap.

**Known regressions, accepted and listed in STATUS OPEN:**
- AoE at Lv90-92: -4%.
- The no-gate-quest variant at Lv56-71: -13%.
