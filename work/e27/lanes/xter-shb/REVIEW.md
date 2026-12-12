# REVIEW xter-shb (read-only review, no suites run)

Verdict: INTEGRATE (data only, nothing becomes served).

- Applies: `git apply --check` OK; sha256 a1cba2da...507a matches READY.md; 13 new files, all `new file`, no edits to existing files.
- Inert: spawn files load only once a pack is baked (HOOKS 3, 5); served-index rows are `served: null`; merge script is an explicit manual step (HOOKS 2).
- Paths: no user-profile paths. Two tools (build/check) hardcode `D:/Download/FINAL FANTASY XIV TC/.../exd` (read-only install), same convention as tools/original-client/build_spawns.py; acceptable.
- Spot-check (12): one random ambient group per two draws for each of 813-818 re-read from BNpcName sheet (ids 8508, 8502, 8529, 8538, 8544, 8545, 8587, 8572, 8604, 8611, 8619, 8634): 12/12 names equal the TC sheet text; levels fall inside the stated per-territory bands. No potencies/recasts/unlock levels in this lane (not applicable).
- Labelling: Mappy sightings tagged `teamcraft_mappy_live`, tier `observation_cluster`; invented values (instanceId, rotation, pop/wander/aggro) are declared implementation_choice in `fieldProvenance`; STATUS says sightings are not spawn anchors and every monster is passive.
- Tests: checker re-derives from sheets (65884 checks claimed), 6 mutation tests assert rejection; not re-run here.
- STATUS honest: states nothing seen in client, no .NET load run, blockers listed.
- Notes for integrator: apply after blk-npcs-shb supplements; rerun gen_bnpc_models.py (HOOKS 6); all-passive monsters are a known simplification.
