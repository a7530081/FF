# READY: kit-SGE (賢者 SGE, Lv1-100)

**Verdict: READY for the data tier (Tier A); Tier B READY behind four one-line hooks.** Engineering checks only (headless rules host path); nothing here is client display or human play.

## Switch
- Tier A (no engine edit): HOOKS.md steps 1-2 (copy four data files + one manifest line). Result: `Reimagined.SgeKit.Checks` tier A, 22 levels x 4 scenarios = **88/88 cases pass** on HEAD + patch (`result-tierA.json`; includes the real loader, the unlock gate, owned-set equality at every level, action/recast/MP/gauge legality, determinism).
- Tier B: `python tools/e28_kits/sge/apply_hooks.py .` + the `tier-b/` data. Result: **10/10 cases pass at Lv66 and Lv100** including the scripted Eukrasian-shield scenario (Addersting gained, Toxikon then used) (`result-tierB-L66-L100.json`). An earlier full-level Tier B run (Lv30/66/82/100, `run-tierB-first.txt`) passed every case except the then-broken shield script (fixed afterwards; Lv30/82 not rerun after the fix).
- Patch: `kit-sge.patch` (18 new files, `git apply --check` from the repo root OK at 2026-12-13).

## What it unblocks
- SGE as a job in the catalog with every one of the 49 TC actions dispositioned, 17 traits, Addersgall gauge (Lv45, +1/20 s, spenders) and Addersting (Lv66), the quest gate (泛輸血 69608), the unlock gate (69603, Lv70) and 18 level-bracketed automatic rotations (single target / AoE / oGCD) that the original-client rules host runs through `SpecRotations`.
- Observed first casts (engine trace, not a guide): Lv30 far `dosis` every 2.5 s; near `phlegma, phlegma, dosis...`; Lv82 near `phlegma_iii, rhizomata, phlegma_iii, dosis_iii...`; Lv100 far `pneuma, rhizomata, dosis_iii, psyche, dosis_iii...`.
- Tier B adds the 30 s Eukrasian DoT cycle, Eukrasian Dyskrasia on packs, Eukrasian Diagnosis/Prognosis shields and Addersting.

## Known gaps (details and file:line in STATUS.md)
Starting-level/level-sync rule for a Lv70 job, status-only GCD (均衡) without folding, Kardia ally link and Soteria, heal multipliers (活化/混合/智慧之愛), shield re-apply/consume (輸血, 消化), line-AoE Pneuma with its party heal, ally dash (神翼), SGE AI-companion recruitment, healer-module choices (only Diagnosis/Druochole/Rhizomata observed), Eukrasia recast 2.5 vs retail 1.0 (OPEN), cost type 70 meaning (OPEN).

## Conflicts with other lanes
- `rotation-PGL` patch 02 also edits `src/Reimagined.Runs/GameplayKeys.cs` (three keys after the `mitigationDurationMultiplier` row); `apply_hooks.py` anchors on the `damageReduction` row line, so both can apply in either order (verify the anchor still matches after other lanes' edits).
- Any lane that also edits `Gameplay.IsAttack` (Gameplay.cs:36) or the two `actor.Barrier -= blocked;` lines conflicts with Tier B hooks only (Tier A has none).
- Adding the SGE job changes catalog-wide counts: JobSim goldens / catalog counts need a rerun after integration; `data/jobs/curated/sge*.json`, `strategies/sge.json`, `spec-rotations/sge.json` are new names (no existing file overwritten). Other kit lanes (RPR/VPR/PCT/DNC...) face the same base-less-job rule: SGE defines `promotionLevel 70` + `requiredUnlocks ["jobquest.69603"]`; keep them consistent.
- Ability ids are `sge.*` (own role-action copies `sge.swiftcast` etc., because `healer.*` abilities are `jobIds ["CNJ"]` and SGE has no base class).
