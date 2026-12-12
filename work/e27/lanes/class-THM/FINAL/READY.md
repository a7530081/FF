# class-THM FINAL (HEAD f61df076)

Verdict: **ready-data-only** (inert register + checker + tests; nothing playable; engineering checks only, nothing seen in the client)

Version chosen: **ours** (no work/codex/takeover2/class-THM exists). Codex's earlier verification quoted in register.json (work/codex/arr-base/round2-fixes/jobs) was treated as a claim; its corrections are the ones this lane already recorded, and the BNpcName candidate for 65884/65885 seq 4 (1177) is independently found by gap-data-6 and gap-data-1.
Changes vs the lane patch (one line of reason each):
- LF line endings in the three new files (the lane patch carried CR in file content).
- `check_class_thm.py`: `TABLES` can be overridden with env `E27_TABLES` (default stays the read-only install path); no behaviour change by default. Verified: a bogus `E27_TABLES` degrades to "sheet checks SKIPPED", not a crash.
- No REVIEW.md existed; review done here (below).

## Files the patch adds (FINAL/class-THM.patch, sha256 80e9a69f7559077acbd8b34bfb25f9c1af64997bf2e57fece4229a4fa2acb183, new files only)
- data/original-client/quests/e27-class-THM/register.json (register = [], servable = [], per-quest blockers for 65883..65889)
- data/original-client/quests/e27-class-THM/check_class_thm.py
- data/original-client/quests/e27-class-THM/test_check_class_thm.py (8 tests)
Lane-only, not in the patch: gen_register.py (regenerates register.json; run it when SUPPORTED_CAPABILITIES in event_flow.py changes, otherwise the checker fails on purpose with "servedCapabilities ... != front").
register.json is inside the patch; no separate HOOKS.md.

## Hooks the integrator must add: none. Switch: none (nothing reads the folder).

## Makes playable: 0 quests.
All seven (65883 迫近之危 Lv5, 65884/65885 凋零之危 Lv10, 65886 狂猛之危 Lv15, 65887 圍困之危 Lv20, 65888 射向深淵的光 Lv25, 65889 膽小之人的勇氣 Lv30) stay blocked. Each needs, per register.json `exact`: eobj-interact (OF_QUEST_EOBJ), event-enemies (OF_QUEST_EVENT_ENEMIES), quest-battle QB 40-43 (OF_QUEST_BATTLE), emote 哭泣 for 65886 (OF_QUEST_EMOTE), multi-NPC hand-over (OF_QUEST_ALLOW_HANDOVER + OF_QUEST_TRADE_MULTI), plus live measurements: emote packet, scene order of the order-dp steps, EObj click carrier, event-enemy count/respawn rule (STATUS.md questions 1-4). 65884 seq 2 (水蜥 289, ambient spawns/141.json) is servable alone but not the quest.

## Review (done here)
- git apply --check at HEAD f61df076: OK; 3 new files, no existing file touched; no network/process code; no private path other than the project-level read-only install default.
- Names/ids spot-checked against the installed TC sheets in this session (20 entries, all equal to register.json): ENpcResident 1002027 法法弗諾, 1002279 雅雅凱, 1001709 可可比格, 1001708 可可布奇, 1002300 生氣的商人, 1002301 憤怒的商人, 1002302 情緒激動的商人, 1002322 咒術士的屍體, 1002307 可疑的妖異學者, 1004070 蓋布哈德; BNpcName 289 水蜥, 1177 蜥蜴人破壞者, 1213 茉門的傳教魔, 1216 盤旋兀鷲; Emote row 10 哭泣; the seven quest names vs data/story/quests/<id>.json.
- Nothing invented: the unnamed event enemies (BNpcBase 166/1238) are reported as `kill-no-bnpcname` with the 1177 candidate marked INFERRED.
- Tests assert real things: blocker derivation per kind, spawn source resolution, stale-register detection (tampered blockers, kills, status), ids/levels, sheet equality (names, Level rows, BNpcName, Emote).

## Checks run (scratch only; main tree untouched; Python venv -I -B -X utf8)
- `git apply --check --whitespace=error-all` from the repo root: OK. Real apply in an empty scratch git repo: OK.
- check_class_thm.py --root D:/Download/remake (with sheets): "servable quests: none; errors: 0".
- unittest discover in the applied scratch copy (E27_ROOT=repo): 8 tests OK.
- Not run: .NET, any game/server, run-suites.

## Conflicts with other lanes
No shared file path (all 3 paths unique across every lane patch). Same quest ids appear in other lanes' own folders, different paths, all closed/inert: gap-data-6 65884.json, gap-data-1 65885.json, gap-order-3 65887.json (its STATUS flags that head scene 4 of 65887 looks wrong, relevant to the order-dp blocker here), gap-data-3 and gap-order-4 65888.json (+ scenes/65888.json; they pin the seq 5 scene mapping), e27-job-BLM/65889.json (job-BLM and duty-2 both ship it). None registers anything (register arrays empty). If any of them is ever registered, regenerate this lane's register so blocker kinds stay true (the checker will say if it is stale).
