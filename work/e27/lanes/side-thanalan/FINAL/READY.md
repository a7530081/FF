# READY: side-thanalan (2026-12-12, checked at HEAD 4dbd7f33)

## Verdict
**ready-data-only.** Inert data, 390 new files. Nothing reads `quests/e27-side-thanalan/`. Playable only after an integrator merges definitions and scene maps (steps in `register.json` `note`) and the live checks below.

## Codex version
**None.** `work/codex/takeover2/side-thanalan/` does not exist. The only Codex file touching one of its quests is `takeover2/quest-66241` (a proposal for 66241 that registers nothing). Our 66241 stays, see conflicts.

## Fixes applied (the FINAL patch differs from side-thanalan.patch in 4 files)
1. My own finding, not in REVIEW: 68554 (美與幻影的秘笈) was REGISTERED. Its category is 能工巧匠 (ClassJobCategory 33) and `ClientQuests.CategoryJobs` has no entry for it (the rule lets any job accept an unknown category), its prerequisite 68553 is itself held (HELD-UNLOCK), and open-glamour / open-dye list it as closed there. It is now HELD-OWNER. Edited in `register.json` (41 to 40 entries), `blockers.json` (held 18 to 19), `inventory.json` (counts), `68554.json` (status and statusNote). Checker and mutation tests pass on the result.
2. REVIEW notes: the STATUS example "65699 in 中薩納蘭" is wrong (its hub is 130-1, 烏爾達哈現世回廊); STATUS counts 41 / 18 are now 40 / 19. Neither is inside the patch. Errata are appended to STATUS.md.

## Files the patch adds (390, all under data/original-client/quests/e27-side-thanalan/)
193 definition files, 188 `scenes/<id>.json`, `register.json`, `blockers.json`, `inventory.json`, `check_side_thanalan.py`. sha256 of FINAL/side-thanalan.patch: 13919bf097485bc68a6ee375256f4de9f45b218067e0213beda27ce9664b210a. Patch has no `index` lines; it applies with `git apply`.

## Hooks the integrator must add
None to apply the patch. To register a quest: merge its `definition` into the definition list, copy `scenes/<id>.json` into the scene directory (drop the `e27-side-thanalan/` prefix from `sceneMapFile`), add it to the playable list in order.

## Switch
None.

## What it would make playable and what each still needs
- 40 REGISTERED (all gates of the quest builder pass, served capabilities only), 26 of them reachable from the installed playable list through prerequisites. Candidate playable count after integration: **26** (14 more wait for a prerequisite no list offers).
- Of those 26, 12 have no event-item hand-over (65685, 65686, 65687, 65930, 65931, 66161, 66162, 66169, 66171, 66286, 66290, 66360). 14 involve an event item that the quest must have seeded by a kill or an earlier scene. The same open question is G3 in side-shroud (who grants the event item and opens the trade window); shroud blocks such quests, this lane registers them. Measure G3 first (one quest, for example 65875) before treating those 14 as playable.
- Each kill quest still needs the live check that defeating the field monster credits the counter (kill names are INFERRED, `nameEvidence: INFERRED`; 51 of 212 kill rows carry a verified BNpcName id, the rest are in blocked quests).
- 66241 additionally needs prerequisite 70058, which is in no playable list.
- Held (not registered): 7 HELD-UNLOCK, 5 HELD-ORDER (measure order-only scene mapping in the client), 7 HELD-OWNER (beast tribe 5, relic 1, 68554). 134 blocked, 11 skipped (already in definitions-e25d).

## Checks run
- `git apply --check FINAL/side-thanalan.patch` from the repo root: OK. Real apply in an empty scratch repo: OK. Applied tree equals the edited stage tree (identical modulo CR).
- `check_side_thanalan.py --root <repo>` run from the applied scratch tree: 204 quests, registered 40, held 19, blocked 134, skipped 11, files 193, scene maps 188, kills 212, sheets re-read: PASS.
- `test_mutations.py` on the edited tree: baseline passes, all 8 mutations fail the checker as required.
- Independent spot check: 10 random registered quests, quest, issuer and receiver names equal TC Quest and ENpcResident sheets (0 mismatches); all 51 bound kill names equal the TC BNpcName sheet (0 mismatches).
- Not run: .NET rules, front, any client session.

## Conflicts with other lanes
- 66241: also named by job-BLM, job-BRD, job-DRG, job-MNK, job-PLD, job-SCH and duty2x-c, but only as a prerequisite entry; job-DRG register says "not in definitions". The real second definition is Codex `takeover2/quest-66241` (different folder, empty register). Take one: ours is the registered, checked one; Codex's 66241 notes (the 債權書 hand-over timing is not known) confirm the event-item caveat above.
- 66235 (HELD-UNLOCK here): open-dye lists a held definition here and owns it later. 68554: open-glamour and open-dye register it as closed; this lane now holds it too.
- c5-sys-beast-tribes, c5-sys-hunts, c5-sys-leves, open-dye mention 65685, 66960, 65686/65687/65699/65701, 66162/66290/66295 in test scripts or as leve `dataId`; no definition collision. Key leves by Leve id, not `dataId`.
- 66960 (開花結果終有時) is registered here and appears in c5-sys-hunts only as an `expCap` number: no conflict.
- No path collision with any other lane patch.
