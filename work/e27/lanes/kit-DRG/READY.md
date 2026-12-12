# READY: kit-DRG (2026-12-13, HEAD 312b42e2)

**Verdict: ready to integrate** (engineering evidence only; no client or human-play evidence).
Apply `kit-DRG.patch` (10 new files, `git apply --check` OK), then the nine one-line hooks of HOOKS.md (`apply_hooks.py <root>`).
Without the hooks the patch is inert (nothing references data/jobs/e28-kits, E28Kits or the new rule methods).

**Switch**: `RULES_E28_KITS=0` returns to the shared DRG files (curated/drg*.json, spec-rotations/drg.json, lancer-starter.json as-is). Default on.

**Unblocks**: DRG Lv1-100 automatic rotation for the player and AI companions (single target + AoE, 28 brackets, every action/trait/gauge of
the TC 7.3 sheets except the two movement actions), quest-gated per Action.UnlockLink; 天龍眼 gauge; 紅蓮龍血 window (死者之岸/墜星衝/渡星衝);
generic loader (E28Kits) for other per-job kit lanes; generic keys comboPositionalPotency / requiresCombo / status fromLevel…endsWith.
Playable above Lv50 only once blk-level-cap (EXP/stats/gear/monster HP) lands.

**Checks to rerun after integration**: `tests/Reimagined.DrgKit.Checks` (106/106 in scratch), `check_drg_kit.py --selftest` (PASS, 10/10),
tools/suite route_rotation (45/45 in scratch with hooks).

**Conflicts with other lanes**
- rotation-LNC 01: adds lnc.life_surge + 櫻花怒放 positional to lancer-starter.json and regenerates spec-rotations/drg.json. Compatible: the e28
  catalog replaces abilities by id (its life_surge copy adds only the Lv88 charges) and, while the switch is on, drg.spec.json supersedes
  the regenerated DRG spec (LNC spec untouched). Rerun build_kit.py after rotation-LNC lands so the kit copies its exact definitions.
- rotation-PGL 02: different hook lines, no overlap. Any lane editing curated/drg.json or drg.kit.json: rerun build_kit.py (it copies them).
- job-DRG (quest definitions) and c5-*-jobs ability tables: inert data, no conflict; this kit uses the same Action/Quest ids.
- Status row for 龍劍: this kit 2175 (generated candidate), rotation-LNC 116: OPEN, pick one at integration.
