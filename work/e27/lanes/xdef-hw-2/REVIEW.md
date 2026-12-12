# REVIEW xdef-hw-2 (read-only review, 2026-12-13)

Verdict: INTEGRATE (data-only; apply after blk-npcs-hw).

Checked
- sha256 of 0001-e28-xdef-hw-2.patch matches STATUS (9c50b3f1...). `git apply --check` passes. 74 diffs, all new files (35 definitions, 35 scene maps, register.json, 3 tools). No edits, renames or deletions.
- Inert: no file under src/, tools/ or tests/ references e28-xdef-hw-2; the patch only adds data plus its own tools; every definition has order -1 and is labelled "DEFINITION ... never played; not an offer list".
- Absolute user paths: none in data. The only match is the checker's own "absolute path" mutation string. No URLs, so nothing web-informed to label; the lane claims sheet and decoded-script sources only.
- Slice boundaries: x-hw-1 FINAL ids run 67116..67150 (35), x-hw-3 FINAL starts 67182 (34 ids), this lane is 67151..67181 (35). Disjoint and contiguous.
- Spot check of 12 quests (67151 67153 67159 67166 67168 67169 67170 67171 67174 67177 67180 67181) against the TC Quest sheet and ENpcResident: name, previous quest and issuer name all match. Levels and CFC/quest-battle ids (CFC 86 for 67152, QB 109 for 67175, QB 107 for 67180, CFC 34 for 67176) are as the definitions state; I did not re-derive the duty ids from the scripts myself, and I did not recheck Level rows or EObjName rows.
- Tests: the checker re-reads the sheets independently of the builder. The selftest has 14 mutations (rename quest, wrong Level row, unbound kill, dropped kill, duplicate and unknown scene, invented token, dropped duty token, absolute path, wrong previous, slice boundary, removed row, changed NPC name). Each asserts a detection. I did not run it, per the no-suites rule. The 0 errors / 14/14 result is the lane's own claim.
- STATUS is honest. It separates MEASURED from INFERRED, states that nothing was played, and lists open gaps exactly (27 kill BNpcName bindings, 3 missing NPC rows in 67166, CFC 86 and QB 107/109 data, scene dispatch ids for order-dp interactions).

Notes for the integrator
- Apply work/e27/lanes/blk-npcs-hw first (territories 398 400 401 419 428 433 462), otherwise the checker needs --npcs-extra.
- Kill steps carry no BNpcName binding. They must stay unplayable until blk-qb-enemies or another source supplies it. Run check_enemy_names.py then.
- order-dp scene interactions are INFERRED and unconfirmed. They need a live check before any quest is offered.
- The selftest passes absolute-path mutation text through the checker; that string is intended, not a leak.
