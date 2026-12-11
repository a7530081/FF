
## Changelog
- **v2.0.0 (2026-12-08).** `derived-rotations.json` now has a `version` field. The schema is "derived-rotations v2".
  - **Job modules (`jobmod.py`, `jobs/*.py`).** Every combat job except BLU now has a gauge/state-machine module read from its own tooltip and trait text. Each number in a module cites an Action/Trait/Status row or is labelled INF/T3.
    - `jobs/nin.py`: ROG/NIN. Mudras, ninjutsu, 天地人, 忍氣, 分身 shadow hits.
    - `jobs/arcanist.py`: ACN/SMN/SCH. Aetherflow, carbuncle, gems/primals/demis as pet damage, the fairy and its heals.
    - `jobs/healers.py`: CNJ/WHM/AST/SGE. Lilies, cards, Earthly Star, Addersgall/Addersting, Eukrasia, Kardia.
    - `jobs/melee_tanks.py`: MRD/WAR, PGL/MNK, LNC/DRG, DRK, GNB.
    - `jobs/ranged_rpr.py`: ARC/BRD, MCH, DNC, RPR.
    - `jobs/late_jobs.py`: SAM, RDM (both manas charged properly), VPR, PCT. BLU feasibility is in its header: not built, because the loadout is a player choice and needs a loadout optimiser.
  - **Engine (`sim.py`).**
    - Module hooks: `text_ok`, `handles_cost`.
    - `schedule()` for pet and delayed hits.
    - The party 2-minute window.
    - The healer/tank duty model.
    - Sheet gauge costs charged generically.
  - **Parse coverage.** Brackets with an unread fragment fell from 616 to 441; traits with unread text fell from 226 to 84. There are 82 new `extra` kinds. Existing fields are unchanged; `check_skills_stable.py` gives a byte-identical dump without `extra`/`unparsed`.
  - **BLM.** Each BLM bracket has `ui_order_variants.after` and `.before`: the full lists optimised under each Umbral-Ice MP-restore ordering. The default `st_priority` for Lv30-57 is still the robust list. Switch after measuring in the client.
  - **Limit breaks.** `lb-pets/limit-breaks.json` and `limit-breaks-notes.md` now have:
    - an availability rule, with tiers;
    - per-row animation keys for all 31 rows;
    - the client requirements.
- **v1 (earlier on 2026-12-08).** Generic text engine and THM/BLM aspect module. Many jobs were `partial`.

## Party buffs (v2 model, INF)
- **Party window.** Party-mode runs multiply all damage by `party_window.mult` (default 1.15, INF) during t = 7-27 s and every 120 s after that. This stands for the other members' raid buffs.
  - DoTs snapshot the window at application. Pet hits use the window at hit time.
  - The search therefore aligns the job's own 2-minute buffs and burst with the window.
- **Comparison.** `metrics.party_pps_1t_no_window` re-runs the same list with the window off, so it compares with v1 figures.
- **Own party buffs** (Battle Litany, Chain Stratagem, Divination, Embolden, Searing Light, Brotherhood, Arcane Circle, Starry Muse, Technical Finish, Battle Voice/Radiant Finale) count only on the caster's own damage. Several modules use the INF factor ×1.039 for crit/DH-type buffs.
- Cross-job alignment beyond the fixed window is not modelled.

## Duties (v2 model, INF)
- **Healers.**
  - A healing need accrues at `0.15 × (strongest single-target GCD heal without HoT/shield) / 2.5` potency per second.
  - Party-wide heals count 4 targets.
  - oGCD and gauge heals are used first, through the module rules for lilies, Addersgall, Aetherflow, fairy, Kardia and Earthly Star. A GCD heal is cast only when the need covers 80% of the best usable heal.
  - Reported per bracket as `heal_potency_ps` and `shield_potency_ps`. The damage figures already include the GCDs lost to healing.
- **Tanks.** Personal mitigation oGCDs (values from `role-duties.json`) fill free weave slots when no mitigation is active. The engine records coverage. No damage intake is modelled.
- These parameters are guesses for an AI party member, not raid data. Healer pps therefore depends on `DUTY` in `sim.py`.

## Largest INF assumptions per module (v2)
- **DRK.** Darkside blocks MP regeneration. Only the Status 751 text says so. With this switch off, Lv100 pps is 317.7 instead of 305.8.
- **MNK.** Crit rate is 0.20, and 3 other attackers feed chakra. The fight starts with 5 chakra. Nadi never expire.
- **NIN.**
  - Mudras take 0.5 s.
  - 夢幻三段 = 3×180 (T3). If it is 180 in total, Lv100 drops to 363.2.
  - Pre-pull hide.
- **SMN/SCH.**
  - Carbuncle and the fairy are present before the fight.
  - Demi autos fire per Impulse (T3).
  - Chain Stratagem counts as ×1.039.
  - Fairy heals cover most of the heal need, so Seraph, Consolation and Recitation are never cast.
- **Healers.**
  - Lilies and Addersgall start at 0.
  - The shield-break rate equals the heal need.
  - Kardia is pre-applied.
  - Cards are played on self.
- **RDM.**
  - Grand Impact (37006) costs 400 MP by analogy. Action 37006 is missing from skills.json, so the module adds it.
  - The module re-adds 7525/7526. These ids appear in `module_added_action_ids`.
- **VPR / PCT.**
  - VPR combo window is 30 s.
  - PCT canvases start painted.
- **BRD/MCH/DNC/RPR.**
  - Soul Voice, Repertoire and Esprit proc rates.
  - Rook/Queen cadence.
  - Wildfire hit value.
  - Apex Arrow interpolated between its potencies.
- **DRG.** The module patches `kit()` so 幻象衝 (7399) survives a replacedBy data bug at Lv74+.

Brackets below a job's real starting level are dropped (`assemble.START`, T3/INF): SAM/RDM 50, GNB/DNC 60, RPR/SGE 70, VPR/PCT 80, other jobs 30.

## Engine hooks requested by the module authors (not done; each is worked around inside the module)
- Engine calls `replace()`.
- Settable animation lock.
- `pre_apply`.
- Per-cast GCD recast override.
- Per-tick callback.
- Haste keyed by status name, with `s.hastes` available before `init`.
- Guaranteed crit+DH applying both factors.
- Shield key `percentOfHeal`/`percent` mismatch in `build_act`.
- `resourceAtLeast` deferred to the module.
- Search insert moves are evaluated after a reset, which wastes them; this limits SCH Lv70-71 by about 1.3%.

## Condition keys for the implementer (v2)
`condition-keys.json` lists, per job, the `gauge:` keys used in the shipped lists that fall outside the base vocabulary (examples: NIN `MUDRA/TCJ/KASSATSU/TRICK/忍氣`, SAM `SEN/MEIKYO/KENKI`, RDM `DUAL/MINMANA/STACKS`, SMN `DEMI/ATTUNE/RUBY`). Each key's meaning and the rule that updates it are in the job module's `gauge()` / `on_cast()` (`jobs/*.py`). The live engine needs the same state machine; rotation_to_strategy.py does not know these keys yet.
- `derived-rotations.json` v2.0.0 now has 630 brackets for 30 jobs, after dropping brackets below each job's starting level. All of them are labelled simulated.
- `replay_check.py` replays the top and middle bracket of every job; all 60 reproduce the stored pps.
