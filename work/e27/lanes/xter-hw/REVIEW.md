# xter-hw review (read-only, 2026-12-13)

Verdict: integrate (data/tool files); spawns 397-402 integrate gated (OF_E27_XTER_HW=1) only.

Checked
- `git apply --check` OK; 19 diffs, all `new file mode`; none tracked at HEAD; inert until H0/H1/H1b/H2 (HOOKS.md) are done by the integrator.
- Absolute paths: none in data files; tools hardcode `D:/Download/remake` and the TC exd folder (same as sibling lanes; nit, tools only).
- Spot-check vs installed TC sheets (independent read via local_excel): 13 territories x 8 fields (bg, PlaceName id, map, aetheryte row, BGM, WeatherRate, intended use, CFC) = 104 checks, 0 mismatches; 13 PlaceName names equal sheet text; 179/179 spawn groups' BNpcName text equal BNpcName column 0; 21 aetheryte ids/names/territories plausible (not re-read against Aetheryte sheet text columns).
- Tests: test_check.py has 14 mutation cases; check.py re-reads sheets (consistent with my result). Did not run suites (read-only).
- STATUS is honest: separates MEASURED/INFERRED/OPEN, says nothing was run in client.

Concerns (not blockers)
- STATUS says "no item is web-informed", but spawn positions/levels/HP come from Mappy/Teamcraft community observations (labelled `observation_cluster`/`teamcraft_mappy_live` inside the files, so labelled; STATUS wording should say so).
- Spawn respawn 60 s, wander 6 m, passive aggro, 40 m leash, level cap 60, synthetic instance ids are implementation_choice (labelled), not game data. Single-observation clusters kept (36 of 209 groups pre-filter); quest/FATE actors seen 3+ times may still be in ambient (STATUS OPEN). Placements are not layout anchors.
- H0 (served-index rerun) is global: changes 15 entries incl. 5 non-HW maps; run suites after it. 7 listed ids have no pack (recorded, not served).
- Entry points for 428/636 and 400/402 neighbours are inferred/OPEN (labelled).
