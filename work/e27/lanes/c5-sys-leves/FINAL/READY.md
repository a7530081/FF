# c5-sys-leves FINAL / READY (2026-12-12, HEAD f61df076)

Verdict: ready (default-off; rules in C# not called by anything; one inert front note; no playable content yet)
Codex version chosen: none. No takeover2/c5-sys-leves exists. Codex solo-round1/leves (leves.py, leves.patch) stays not integrated (targets proposals/systems/, would be a second Python rule set; report() returned ExpReward/GilReward although ExpReward is 0 on all 191 battle rows; cancel closed the instance forever without evidence). Related but a DIFFERENT lane: takeover2/leve (lane `leve`, data-only battle-leves.json / levemetes.json under data/original-client/e27-leve/). It was not taken for this lane: its paths do not collide, but it duplicates data this lane (leve-journal.json: 191 battle leves, 20 levemetes) and open-levequest (levemete-table.json, 19 shared levemetes) already ship; the integrator should pick one battle-leve data source, not all three.

Fixes applied: REVIEW listed none beyond the stale HEAD hash in STATUS.md (refreshed to note the re-check at f61df076). Patch left byte-identical; it applies at f61df076.

Files the patch adds (7, all new):
- data/original-client/e27-sys-leves/build_leve_journal.py
- data/original-client/e27-sys-leves/check_leve_journal.py
- data/original-client/e27-sys-leves/leve-journal.json (191 battle leves, 37 GuildleveAssignment gates, 20 levemetes, 17 text rows)
- data/original-client/e27-sys-leves/register.json (enabled:false, capabilities:[])
- src/Reimagined.OriginalFront/E27/LeveJournal.cs
- work/original-client-run/e27_leves_talk.py
- work/original-client-run/e27_leves_replay.py

Hooks the integrator must add: 2 front hooks in event_flow.py (F1 import before the "constants" divider, shared with c5-sys-grand-company and wire-teleport; F2 inside `if route is None:` of EventFlow.on_talk). event_flow.py is CRLF: insert with CRLF (harness/apply_hooks.py does). Do NOT remove GuildleveAssignment from SCENE_UNSAFE_KINDS. Add OF_E27_LEVES to the unset list of work/e14/run-suites.sh. No host hook.
Switch: OF_E27_LEVES=1 (only the literal "1"; default off). On: one extra log note on a levemete talk; the 721/177 packets are identical (replayed).

Playable after integration: 0. Battle leves (191) are catalogued with rules for accept cap 16, running-leve abandon refusal, fail/retry, eligibility; no window, accept trigger, director 0x8001, spawn layout or reward flow exists, and ExpReward is 0 on every battle row (EXP formula OPEN).
Capability / live measurement still needed: levemete window fill (LeveWork +0xE28, allowances +0xFA8 reference offsets) and the menu returns of scene 0 of 0x60001; Journal accept/abandon/retry/difficulty client opcodes; director 0x8001 InitDirector + DirectorVars 834 (todo and timer); allowance stock/regeneration (owner decision); leve monster positions (project choice, none now).

Checks run (scratch tree = git archive HEAD subset + data/docs read-only copies + FINAL patch, autocrlf off):
- git apply --check from repo root: OK; real apply in scratch: OK.
- check_leve_journal.py (REPO_ROOT = real repo, reads the TC sheets read-only): 2822 ok, 0 failed.
- e27_leves_replay.py: before hooks 14 passed + 1 skipped; after harness/apply_hooks.py (CRLF-aware): 22 passed, 0 failed, 0 skipped.
- test_event_flow.py with hooks, OF_E27_LEVES=0 and 1: 65 passed, 2 failed both times; the same 2 fail without hooks (data/story missing in scratch, FileNotFoundError), so no regression is shown, but those 2 were not exercised.
- dotnet build of the whole Reimagined.OriginalFront project with the patch: 0 warnings, 0 errors (TreatWarningsAsErrors). Scratch harness LeveJournal.SelfCheck: OK, rows 191, cap 16, switch default off.
- Independent name spot-check: 12 random Leve rows (names) vs the TC Leve sheet via tools/job_audit/local_excel.py: 12/12 verbatim (REVIEW did 88 comparisons incl. 20 levemete names and 17 text rows).
- Not run: the game, any server/front, run-suites.sh.

Conflicts with other lanes: no path or id collision (data/original-client/e27-sys-leves vs e27-open-levequest vs e27-leve). Overlap in topic only: open-levequest owns unlock quests, levemete placement and Lv1-15 objectives (REVIEW integrate; levemete/handler pairs agree for all 19 shared levemetes, per STATUS); lane `leve` and its takeover2 version overlap the battle-leve list. No other lane's register.json lists GuildleveAssignment or levemetes.
