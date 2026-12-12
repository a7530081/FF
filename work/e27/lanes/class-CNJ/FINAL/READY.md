# class-CNJ FINAL (幻術士 Lv5-30 class quests)

Verdict: **ready-data-only** (8 closed `held` records + register + checker; 0 quests become playable)

Codex version: none exists (work/codex/takeover2/class-CNJ absent). Nine corrections to Codex arr-base/round2-fixes jobs are listed in STATUS.md (e.g. 65584 seq2 is an event enemy after EObj 土之濁, 65977 per-step Level rows 3876178/9/80); the lane's checker rejects the old bindings. Kept: ours.

Review (REVIEW.md was missing; done here): patch = 13 NEW files only (8 quest records, register.json, sheet-snapshot.json, tools/e27-class-CNJ/{build_defs,check_defs}.py, tests/e27-class-CNJ/test_check_defs.py), no hooks, no switch. Inert: records are `status: held`, `registrable: false`, `register: []`; the playable.json loader reads one file; a repo grep found no recursive loader over data/original-client/quests (only tools/story/build_quest_scenes.py rglob over the story pack, unrelated; .NET loaders use fixed files or non-recursive "*.json"). Independent spot-check vs installed TC Quest sheet: 8/8 quest names equal (土之試煉, 風之試煉 x2 (65627/65683), 水之試煉, 希爾菲的試煉, 心為森所惑, 領悟自然, 偉人的後繼者). Checker verifies NPC/EObj/BNpcName rows, Level rows and spawn availability; 13 tests incl. negative cases.

Patch: FINAL/class-CNJ.patch (sha256 66d24b42c8b37ac5405ac63d5e7dd58c354b8ba278074eea0ab56cf1de5a3cdf), unchanged; re-verified against HEAD f61df076. LF only.
Files added: data/original-client/quests/e27-class-CNJ/{65584,65627,65628,65629,65683,65976,65977,66615,register,sheet-snapshot}.json; tools/e27-class-CNJ/{build_defs,check_defs}.py; tests/e27-class-CNJ/test_check_defs.py
Hooks: none. Switch: none.

Playable after integration: **0** (all 8 held).
Capabilities needed: eobj-interact (+ spawn-on-interact) and event-enemies for 65584, 65627/65683, 65628, 65629, 65977; quest-battle for 65627/65683 (QB 54), 65628 (QB 16), 65976 (QB 56), 65977 (QB 17), 66615 (QB 75; prerequisite 66049 outside the chain); use-action (療傷 Action 120 on NPC 1003001) + event item 2000121 for 65628. Live questions (a)-(e) in STATUS.md. Enemy-name binding stays INFERRED (legacy twin); check_enemy_names.py not applicable until registered.

Checks run (scratch = git archive HEAD of data/original-client, work/original-client-run, ClientQuests.cs, tools/job_audit + patch): `git apply --check` from repo root OK; real apply OK; check_defs.py static: 10 event-enemy kills 0 issues; with `--live-tables` (installed TC sheets) 0 issues; tests 13/13 OK.

Conflicts with other lanes: no path collision (own folder e27-class-CNJ). Same ids held elsewhere: gap-data-1 and gap-data-3 and gap-order-1 (65628, own copies in e27-gap-data-1 / e27-gap-order-1; gap-data-1 cites this lane as the source), gap-order-1 (65683), gap-order-4 and gap-cap-2 (65584, gap-order-4 cites class-CNJ), gap-cap-4 (65629, 65976), gap-order-4 (66615). All inert; register each id from one lane only.
