# REVIEW xdef-hw-1 (read-only, 2026-12-13)

Verdict: integrate (after blk-npcs-hw, per HOOKS.md; do not also apply x-hw-1's 67136).

- Applies: `git apply --check` OK at the working tree. 73 `new file mode 100644` entries, all under data/original-client/quests/e28-xdef-hw-1/ (35 defs, 35 scenes/, register.json, check.py, test_check.py). Nothing modified or deleted.
- Inert: register.json says registered/enabled/live false. Nothing reads the folder, and no code or switch is touched.
- Paths: no user paths (no C:/Users, no a7530081) in the patch. The only absolute path is check.py's default `--exd` (the read-only TC install folder), which `--exd`/`E28_EXD` can override. Acceptable.
- Spot-check, independent re-read of the TC sheets (not check.py): 12 sampled quests (67119 67120 67122 67123 67124 67128 67130 67131 67132 67136 67140 67146). Name, level, PreviousQuest and IssuerStart all match the Quest sheet, and issuer names are plausible. Kill names 3893 冰柱元精, 3471 深瞳, 3479 多毛犛牛 and 3570 清水南加 (67148/67150) match BNpcName verbatim. Emote 30 is 激勵 (67129). Potencies, recasts and unlock levels do not apply (quests, not skills).
- Labelling: STATUS marks MEASURED / INFERRED / OPEN. isAcceptPin is explicitly INFERRED and not validated, and confidence is left unchanged, so the front gate does not admit it. Web: not used, and that is stated.
- Nothing invented: unresolved data (30 scene pins, 18 kill names, 13 eobj placements) is recorded as open items rather than guessed. 5 QuestBattle ids (104 105 106 108 111) are referenced by id only.
- Tests: test_check.py has 36 cases (real data plus about 35 mutations), each expecting a specific check.py message, so it asserts real behaviour. I did not run it (suites were out of scope), so STATUS's "0 problems / 0 failures" is unverified here, but the code review found no contradiction.
- STATUS honesty: good. It says never seen in the client, "complete" means no missing datum rather than playable, and it lists play gates and conflicts.
- Notes for the integrator: (1) the 26 isAcceptPin pins are untested in the client, so keep them gated. (2) The checker needs the blk-npcs-hw tables, otherwise it reports about 400 mismatches. (3) Scene maps carry extra e28IsAcceptPin fields (additive).
