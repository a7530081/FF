# kit-PCT review (read-only)

Verdict: integrate (after the two notes below are acknowledged; no fix required).

## Checks
- `git apply --check kit-PCT.patch`: OK. 11 files, all `new file mode`; none modifies an existing file.
- Inert until hooked: the data files sit under `data/jobs/e28-kits/PCT/` and are not in `catalog-manifest.json`. They go live only after `pct_install.py` copies them and adds the manifest line. `PictomancerGauges.cs` is `partial class CombatWorld` and its `Pct*` members are called only from the 10 insert-only hooks in HOOKS.md. Without the hooks, the file compiles but is never called.
- Absolute user paths: none in the patch. The only drive/path regex hit is an installer error-message string.
- Sheet match, programmatic: all 42 catalog abilities (sourceActionIds) compared with `data/jobs/generated/pct/actions.json`. Name, unlock level, cast time, and potency (matched against the sheet's parsed potency brackets) agree in all 42; 0 mismatches. Printed samples:
  - 火焰之紅 34650: Lv1, potency 250, cast 1.5, recast 2.5, MP 300.
  - 中暴雪之藍青: Lv60, potency 270, cast 2.3, GCD 3.3.
  - 中雷電之品紅: Lv60, potency 310, cast 2.3, GCD 3.3.
  - 天星棱光: Lv100, potency 1100, cast 0, GCD 2.5.
  - 尖牙彩繪: Lv96, cast 3.0, GCD 4.0.
  - 翅膀構想: Lv30, potency 400, recast 40 s.
  - 馬蒂恩懲罰: Lv96, potency 1100, recast 30 s.
  - 重錘掠刷: Lv86, potency 560.
  - 坦培拉塗層: Lv10, recast 120 s.
  - 醒夢: Lv14, recast 60 s.
  - 中勁風之綠: Lv35, potency 140.
- Statuses and traits:
  - Stack counts 3674=3, 3680=3, 3688=5 match `statuses.json` maxStacks.
  - Status names are verbatim TC.
  - Trait 537-541 names and levels match `traits.json`.
- Web-informed parts are labelled in STATUS.md under INFERRED/OPEN, with the URLs:
  - palette max 100;
  - rotation order, from The Balance (7.4 page; STATUS says the local 7.3 text wins where they differ);
  - the Gamer Escape MP cross-check (the value itself comes from the local column).
- Nothing invented: the unknowns are listed as INFERRED or OPEN. They are:
  - hammer stack mapping;
  - 減色混合 duration modelled as lasting until spent;
  - white paint amount per spell;
  - 彩虹點滴 shortened recast kept at the sheet value.
  The 14 engine gaps are stated openly.
- Tests: `PctKit.Checks` has 31 `Check(` call sites; the 106 figure is runtime instances, since several checks run per level and per scenario. They assert via thrown failures: legality per tick, ownership vs sheet, gauge ranges, GCD gaps, determinism. I did not rerun them (read-only instruction).
- STATUS honesty: it says engineering checks only, with no client or human-play evidence. It reports the existing-job comparison honestly (Combat 114/2 identical in both trees, 2 failures from missing scratch files). The composition with MCH is measured; with other lanes it is stated as INFERRED. I did not re-measure these figures.

## Notes for the integrator
1. Playable unlock still needs quest 70390 / ClassJob 42 mapped in `QuestCatalog.ClassJobIds` (it stops at NIN). This is stated in READY.md.
2. The hooks share anchors with the MCH and DRG/VPR/WAR lanes. They are insert-only; the MCH order was measured both ways. Re-run `pct_install.py --check` after the other lanes land.
3. The PCT rotation requires the `SpecRotations` rule; the default outline loop plays a reduced kit (gap 14).
4. The `stage/` directory and the helper scripts in the lane folder are not part of the patch; do not copy them.
