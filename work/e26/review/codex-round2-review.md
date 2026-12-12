# Review of Codex unapplied 2.0 deliveries (read-only)

Reviewer scope: work/codex/arr-base/round2-handoff (25 patches), round3-jobs, layers 12-14 of apply-order.md.
Main HEAD at review: 81fbe5a. Handoff base per round2-handoff/verified.json: 132b596 (386 commits behind HEAD; apply-order.md instead says 333027d - the two documents disagree, INFERRED stale text).
Method: `git apply --numstat`, `git apply --check` against HEAD, then all 25 patches applied in handoff order inside a scratch copy (git archive of duties/, encounters 1040+1041, outside the repo) - every patch applied cleanly in sequence, no `--ignore-space-change` needed there. Nothing was built, run or written to the repo. No compile and no client run was done: all "OK" below means textual apply only (MEASURED by git apply), not behaviour.

## Findings that hold for the whole set
- MEASURED: no patch touches a file changed on main since 132b596. `git diff 132b596 HEAD --stat` over data/original-client/duties, data/original-client/spawns and src/Reimagined.Runs/ClientDuties.cs is empty. The other agent's files (event_flow.py, bridge_front.py, scene_flow.py, docs/original-client-play.md, work/e26/live/*.md) are not touched by any patch.
- MEASURED: 17 CFC patches only ADD two new files each (data/original-client/duties/cfc-N.json and duties/result-contracts/N.json). Loader ClientDuties.cs:27 reads duties/index.json, and the patches do not edit index.json, so the new cfc files are inert data (INFERRED from loader code; test_duty_flow/duty_director read named files, no directory glob found by grep). Result contracts all say registered:false, finalDeathBinding:null.
- MEASURED (grep of added lines): no network, subprocess, socket or process-start code in any patch. Only absolute path text: 6 patches (cfc-27/32/72/77/79/84) embed `"source": "D:\\Download\\nj4h96\\scenes\\lgb\\..."` inside data JSON (private local conversion-pack path; read-only data, harmless at runtime but should be normalised to a relative/pack-relative path before commit).
- Test code is NOT inside the patches. Checks.cs, Program.cs, verify.py, build.py live only under work/codex; after applying, the C# classes (DutyQuestResults, DutyFinalBindings) have no callers and no tests in the repo.
- round2-handoff/apply.py and round2-trials/verify.py clone the repo (`git clone --shared`) and run the project dotnet (work/engine_route/dotnet/dotnet.exe) via subprocess: local only, no network, but they spawn processes and write under work/codex; do not run them from the review lane.
- Enemy names: duty JSON carries BNpcName ids (bosses: 6=422 阿芒迪娜女士, 8=1279 阿傑特, 11=1680 足枷冰龍, 57=1801 泰坦; other 13 duties list `bosses: []`). Counts of distinct BNpcName ids per duty file: 6:17, 8:24, 57:3, 11:10, 58:3, 15:27, 16:31, 830:7, 27:20, 32:27, 72:7, 77:2, 79:3, 59:2, 60:4, 61:6, 84:7. Rule in AGENTS.md requires tools/job_audit/check_enemy_names.py after source generation: not run here (OPEN).

## Table 1 - 17 duty candidate patches (round2-duties/cfc-N/cfc-N.patch)
All: default-off (not in index.json, registered:false), additive-only, `git apply --check` OK on HEAD, no collision. Quest = native quest id in result contract; clear seq = stage(s) accepting the duty clear.

| # | Patch | Territory | Quest / clear seq | Party | Files added | Verdict | Notes / reason |
|---|---|---|---|---|---|---|---|
| 1 | cfc-6 | 1040 | 66337 / [2] | 4 | duties/cfc-6.json (3799 l), result-contracts/6.json | apply OK | Final 422 base conflict: legacy 255 vs observed 14504 (fixed only by modern-binding) |
| 2 | cfc-8 | 1041 | 66368 / [3] | 4 | cfc-8.json (8303 l), contracts/8.json | apply OK | 3 same-name legacy finals, >1 observed base |
| 3 | cfc-57 | 1046 | 66393 / [2] | 4 | cfc-57.json, contracts/57.json | apply OK | Titan 1801 two bases; arrival PopRange 0 (terrain gap) |
| 4 | cfc-11 | 1042 | 66488 / [3] | 4 | cfc-11.json, contracts/11.json | apply OK | five same-name final candidates |
| 5 | cfc-58 | 1047 | 66055 / [2] | 4 | cfc-58.json, contracts/58.json | apply OK | Garuda 1644 two bases; native final link empty; bosses [] |
| 6 | cfc-15 | 1043 | 69409 / [2] | 4 | cfc-15.json, contracts/15.json | apply OK | multi-stage; terminal actor unproven |
| 7 | cfc-16 | 1044 | 70058 / [2] | 4 | cfc-16.json (7805 l), contracts/16.json | apply OK | name repeats across stages; shares quest 70058 with cfc-830 |
| 8 | cfc-830 | 1048 | 70058 / [4] | 4 | cfc-830.json, contracts/830.json | apply OK | no territory runtime encounter; shares quest 70058 with cfc-16 |
| 9 | cfc-27 | 1062 | 65611 / [4] | 4 | cfc-27.json, contracts/27.json | apply OK | embeds D:\Download\nj4h96 source path |
| 10 | cfc-32 | 1063 | 65902 / [3] | 4 | cfc-32.json, contracts/32.json | apply OK | same path note |
| 11 | cfc-72 | 281 | 66897 / [1] | 8 | cfc-72.json, contracts/72.json | apply OK | same path note; 8-player, needs recruited NPC fill |
| 12 | cfc-77 | 374 | 69421 / [5] | 8 | cfc-77.json, contracts/77.json | apply OK | same path note; 8-player |
| 13 | cfc-79 | 377 | 65620 / [4] | 8 | cfc-79.json, contracts/79.json | apply OK | same path note; 8-player |
| 14 | cfc-59 | 292 | 65899 / [] | 8 | cfc-59.json, contracts/59.json | apply OK, data weak | clearSequence empty and objectives 0: cannot progress a quest; shares 65899 with 60 and 61 |
| 15 | cfc-60 | 293 | 65899 / [] | 8 | cfc-60.json, contracts/60.json | apply OK, data weak | same as 14 |
| 16 | cfc-61 | 294 | 65899 / [] | 8 | cfc-61.json, contracts/61.json | apply OK, data weak | same as 14 |
| 17 | cfc-84 | 426 | 65905 / [3] | 8 | cfc-84.json, contracts/84.json | apply OK | same path note; 8-player |

Duty ids registered if later added to index: 6, 8, 57, 11, 58, 15, 16, 830, 27, 32, 72, 77, 79, 59, 60, 61, 84 (CFC). Territories 1040-1044, 1046-1048, 1062-1063, 281, 292-294, 374, 377, 426. Quest ids touched: 66337, 66368, 66393, 66488, 66055, 69409, 70058 (x2), 65611, 65902, 66897, 69421, 65620, 65899 (x3), 65905. None of these duties become playable by applying the patch (OPEN: needs index.json entry, host integration, live proof).

## Table 2 - rule and binding patches
| # | Patch | Files | Default-off? | Verdict | Notes |
|---|---|---|---|---|---|
| 18 | round2-duties/result-rule/result-rule.patch | NEW src/Reimagined.Runs/DutyQuestResults.cs (47 l) | Dead code: no caller | apply OK (needs build check) | Reads contract dir; requires result==5010000 and single-territory match. Uses System.Text.Json only; no I/O beyond reading *.json. Compile on HEAD unmeasured |
| 19 | cfc-6/modern-binding/modern-binding.patch | MODIFIES data/original-client/spawns/encounters/1040.json (+106/-5) and duties/cfc-6.json | NO - encounters/<territory>.json is read by OriginalFront Program.cs:273-287 whenever an instance map with that file is entered, independent of index.json | needs rebase? no, apply OK after #1 and #18; flag as live-data change | Changes boss base 255 -> 14504 (tier INFERRED) and adds observation clusters (aku:* ids). Encounter 1040.json unchanged since base, so no collision. Apply with/without --ignore-space-change both worked in scratch (README says use it: CRLF risk on a real checkout) |
| 20 | cfc-8/modern-binding/cfc8-modern-binding.patch | MODIFIES encounters/1041.json (+74/-5), duties/cfc-8.json | NO, same as #19 | apply OK after #2 | same |
| 21 | final-binding/final-binding.patch | NEW src/Reimagined.Runs/DutyFinalBindings.cs (37 l); MODIFIES duties/cfc-57.json (adds final boss 1801) | code dead; data inert | apply OK after #3, #19, #20 | Hard-codes bosses 6/8/11/57 (names 422/1279/1680/1801, bases 14504/14533/1455/246, placements 3632938/3977791/4001014/4039257). Depends on DutyDef.Bosses/Role/BNpcNameId, DutySession.Phase/Duty/BossDown: all present in ClientDuties.cs at HEAD (MEASURED by grep). Note 57 base 246 is flagged as ambiguous (two bases) in cfc-57 result.json yet bound here - OPEN contradiction |
| 22 | hw-base/01-definitions/01-definitions.patch | NEW data/original-client/quests/proposals/hw-300-definitions.json (22390 l) | Yes: header says "Disabled proposal only. Never load as a playable catalog" | apply OK | 94 Heavensward quests ids 67116-67532 (schema e25c-quest-definitions/1). Directory proposals/ does not exist on main; weak text scan found no overlap with existing quests/*.json (INFERRED). Not 2.0 scope (HW); lowest priority |

## Table 3 - layers 12-14 (round2-trials)
All three: new tools/quest-trials/ (dir absent on main), additive, `git apply --check` OK on HEAD, no imports, every row `"enabled": false` (MEASURED: k2 2 false/0 true, emote 13/0, event_npc 3/0), no I/O. They are offline evaluators with no wiring into event_flow, so applying has zero runtime effect (INFERRED).

| Layer | Patch | Files | Quests registered (rows) | Verdict |
|---|---|---|---|---|
| 12 | k2.patch | tools/quest-trials/k2.py, k2.json | 66002 seq2 (actors 1002641-43, counter UI8AL), 66154 seq1 | apply OK |
| 13 | emote.patch | emote.py, emote.json | 65792, 65996, 66002, 66057, 66251, 66476, 66540, 66541, 69393, 69408 (13 rows) | apply OK |
| 14 | event_npc.patch | event_npc.py, event_npc.json | 65883 seq4, 66391 seq0/255 (3 rows) | apply OK |
Caveat: apply-order.md says 12-14 have "only OPEN inventories, no formal patch" while round2-trials contains the patches - docs are inconsistent; the patches exist. Also unrelated same-numbered hw-base/03-abilities/08-kill-k2, 09-emote, 10-event-npc patches exist (HW base); not reviewed.

## Round3-jobs
No patches. Contents: README.md, check.py, open.json (184 rows = 144 job + 40 other quests, all OPEN, ordered by native prerequisites), first-five.json/.md (19 job codes, 95 first-five stations). Verdict: data/evidence only, safe to read; nothing to apply. check.py (grep: no subprocess/network) reads local data. One recorded discrepancy: quest 66060 issuer 1034221 vs unlocks projection 1006657. Treat as a test plan for job-quest live runs, not code. Round3-cities not in scope.

## Recommended apply order (single list)
1. Prepare: confirm tree is clean for these paths (other agent is not touching them); fix the six `D:\Download\nj4h96` source strings (or accept them as private data) before commit.
2. result-rule.patch (#18) - code only, first so the build check isolates it.
3. cfc-6, cfc-8, cfc-11, cfc-57 (the four with boss bindings) - data only.
4. final-binding.patch (#21) - code + cfc-57 boss edit.
5. cfc-58, cfc-15, cfc-16, cfc-830, cfc-27, cfc-32 (4-player, remaining).
6. cfc-72, cfc-77, cfc-79, cfc-84 (8-player).
7. cfc-59, cfc-60, cfc-61 (empty clearSequence; optional, may be skipped until objectives exist).
8. HOLD modern-binding (#19) and cfc8-modern-binding (#20): they change live encounter data for 1040/1041 and are INFERRED-tier; apply only together with live duty verification (needs cfc-6/8 + result-rule + final-binding already in). If applied, final-binding's validity (6 and 8) depends on them, so decide #4/#8 as a pair.
9. Layers 12-14: k2, emote, event_npc (inert).
10. hw-base 01-definitions last (HW proposal, inert).
Caveat: the handoff README orders result-rule after the 17 and final-binding after the modern-bindings; the list above deviates deliberately (code first, hold live-data patches). The patches are order-independent except #19 -> after #1, #20 -> after #2, #21 -> after #3 (cfc-57.json) and for full 4-boss consistency after #19/#20.

## Checks to run after each group (not run by me)
- Every group: `git apply --check` immediately before apply on the then-current HEAD; `git status` shows only the listed new/changed files; no file under work/original-client-run changed.
- Groups 2 and 4 (C#): build Reimagined.Runs only (the other agent's tree must be quiet); compile DutyQuestResults/DutyFinalBindings; write or port Codex's Checks.cs from work/codex/arr-base/round2-duties/final-binding/ into the repo tests (patches ship none) and run it.
- Groups 3, 5-7 (data): JSON parse of every new file; duty_flow/duty_director unit tests (test_duty_flow.py, test_duty_director.py) still pass unchanged, proving the new cfc-N.json files stay out of index.json; `python tools/job_audit/check_enemy_names.py` for BNpcName names (AGENTS.md rule); confirm ClientDuties catalogue count unchanged.
- Group 8 (if ever): rerun encounters tests for territories 1040/1041, check the boss displayed name (阿芒迪娜女士 / 阿傑特) in the real client, and verify boss death -> quest 66337 / 66368 stage change, re-send and wrong-instance negatives, withdraw/retry (needs live run, MEASURED only then).
- Group 9: run round2-trials/verify.py equivalents on a copy; confirm rows remain `enabled:false`; no loader in event_flow reads tools/quest-trials.
- Group 10: confirm nothing reads quests/proposals/ (grep loaders) and the 94 ids do not collide with live catalogue.
- Before accepting any duty as playable: real-client run from the normal entrance (entry, final boss death, clear sound/image, chest, exit, return reward), per AGENTS.md. Nothing in this delivery proves client behaviour.

## Top risks
1. modern-binding patches change live spawn data (encounters/1040,1041) with INFERRED-tier base values and are not default-off.
2. final-binding hard-codes cfc 57's Titan base 246 while the same delivery's cfc-57 result.json records two bases for 1801 (contradiction), and 13 of 17 duties still have no confirmed final boss (bosses: []).
3. Patches carry no tests, the C# files have no callers and were not compiled by me; docs disagree on base (132b596 vs 333027d) and on whether 12-14 patches exist.
