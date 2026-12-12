# Review rotation-CNJ
- 0001: applies; new files only (2 overlay json, CnjSpecOverlay.cs, test project); no abs paths/network/process code found by grep; inert until Apply called. Names 巨岩/勁風/中巨岩/中勁風/神聖/神速詠唱/風屬性持續傷害/巨岩精通/勁風精通 verified in data/jobs/generated/{cnj,whm} and progression/CNJ.json; ids 119/121/127/132/136/139 present. Potencies cited to sheet rows; break-evens are labelled INFERRED. 15 checks assert behaviour; STATUS is honest (no suites, no client run; DoT tick model open).
- 0002: one-line hook, env OF_CNJ_SPEC_OVERLAY=1, default off. Applies.
- Verdict: 0001 integrate; 0002 integrate. Caveat: client acceptance of 136/139 (UnlockLink) unverified; test project not in suite list.
