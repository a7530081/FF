# REVIEW kit-SGE (read-only review, 2026-12-13)

Verdict: **integrate** (Tier A now; Tier B only after its four hooks are rebased and rerun; see items 3 and 9).

Checks
1. Applies: `git apply --check kit-sge.patch` OK. PASS.
2. New files only: 18 `new file mode`, 0 `--- a/` lines. PASS.
3. Inert until hooked: kit data lives under `data/jobs/e28-kits/SGE/`; the four copies and the manifest line are the activation step (HOOKS.md). SageGauges.cs is inert without its call sites. Tier B hooks edit Gameplay.cs/Enemies.cs/EncounterEffects.cs/GameplayKeys.cs and can conflict with other lanes (READY.md notes rotation-PGL). Tier B needs a rerun after rebase; Lv30/82 not rerun after the shield fix. PASS for Tier A.
4. No absolute user paths: grep of the patch finds only the TC guide URL. Test uses `Path.GetTempPath()` (temp dir, fine). PASS.
5. Sheet match: all 49 actions compared programmatically with `data/jobs/generated/sge/actions.json` (name, unlockLevel, cast, recast): 0 mismatches. Spot-checked by eye: Dosis 24283 (Lv1, 2.5 s, 300 MP; 180/250/300 potency by level), Phlegma 24289 (Lv26, 40 s, 2 charges), Phlegma II 24307 (Lv72, 490), Druochole 24296 (Lv45, type 68), Toxikon 24304 (Lv66, type 69), Surecast 7559 (Lv44, 120 s), Rhizomata 24309 (Lv74, 90 s), Panhaima chain, Eukrasian Prognosis II 37034. Same source as the generator, so this confirms transcription, not the sheet.
6. Web-informed parts labelled: STATUS says only rotation ORDER comes from `data/jobs/rotations/sge.json`; MEASURED/INFERRED/OPEN tags are used. PASS.
7. Nothing invented: INFERRED cost types 68/69 (Addersgall/Addersting) and type 70 as MP are marked, as is Eukrasia recast 2.5 s vs 1.0 s retail (OPEN). Healer thresholds reuse WHM healer-v1 and are labelled implementation choices. Minor: Dosis carries healPotency 130 (the Kardia heal) which the engine would apply as a self/radius heal; worth a glance. Kit includes limit-break row 206 from the SGE export. PASS with notes.
8. Tests assert: Program.cs has failing-case checks (L0, G0, K1, R1-R8, G1-G3, F1-F7); result-tierA.json shows `failing: 0` over 22 levels x 4 scenarios. Not re-run here (read-only). Engineering evidence only, no client or human play. PASS.
9. STATUS honest: states headless-only, lists nine engine gaps, admits Tier B partial rerun, base-less Lv70 job has no level-sync floor (levels 1-69 only reachable by harness XP). PASS.

Integrator notes: rerun JobSim goldens/catalog counts after enabling SGE; AI companion recruitment for SGE is not possible yet (gap 1); decide Eukrasia recast (2.5 s sheet vs 1.0 s retail) before Tier B.
