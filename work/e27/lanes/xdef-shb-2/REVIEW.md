# REVIEW xdef-shb-2 (read-only, 2026-12-13)
Verdict: integrate-after-fix (minor).

- Applies: `git apply --check` OK from repo root. 81 new files only (39 defs + 39 scenes + register/check/test_check), all under data/original-client/quests/e28-xdef-shb-2/; no edits to existing files.
- Inert: register.json enabled/live false per READY/HOOKS; nothing loads the folder. check.py reads the live front/rules capability set, so it fails while the main-tree writer is mid-edit (quest-var-sync); integrator should rerun checks after that settles.
- Paths: patch has no user-profile paths. Defaults to D:/Download/FINAL FANTASY XIV TC exist in check.py (--exd) and the builder (E27SN_TC); overridable by env/arg, project-local install path, acceptable.
- Sheet spot-check (39/39 vs data/story/msq/chain.json, which is built from the installed TC sheets): name, level, issuer id, target id, orderKey all match, 0 mismatches. Spot-read 68873, 69156, 68861, 69147, 68858, 68876 (names, NPC ids 1029242/1029244/..., CFC 651 / instance 66 for 68876, QB 5032 flagged no data file). No potencies/recasts/unlock levels are in this lane. Raw Quest/BNpcName exd are binary; I did not decode them independently.
- FIX NEEDED: every definition has groups ["msq:heavensward"] (builder line 598) but these are Shadowbringers (genre 漆黑反叛者, expansion 漆黑反叛者). Inherited copy-paste label; change to the shb group id used elsewhere (or drop) and make check.py assert it.
- Web-informed / invented: none found. Kill-name candidates (e.g. 荒漠兀鷲 8450) are explicitly left unbound; open items (83 scene-pin, 9 kill-name) are listed per file instead of guessed; QB 5031/5032 not invented.
- Tests: test_check.py is a mutation suite (26 cases, each must be detected, real data must pass); meaningful assertions. I did not run it (read-only rule).
- STATUS honest: states engineering-only, nothing played, .NET and check_enemy_names.py not run, 5 complete / 34 open. Small note: STATUS says checker once reported 1 problem due to capability drift, matches READY.
