# c5-sys-hunts FINAL / READY (2026-12-12, HEAD f61df076)

Verdict: ready-data-only (data table + inert default-off C# rules; no hook required now; nothing playable until the board/bill packets are measured)
Codex version chosen: none. No takeover2/c5-sys-hunts exists (Codex's own proposal is solo-round2/hunts; its Python Bill is not used: it reads only subrow 0 of bill 1, ignores the two FATE marks per daily bill, has an unsourced `unlocked` flag, and would be a second rule set outside .NET). Its checked values re-matched the sheets and are covered by the lane table.

Fixes applied (REVIEW nit 1, inside the FINAL patch): HuntBills.cs split the shared reset key into `Period` (daily board, order type 0) and `WeeklyPeriod` (weekly elite board, order type 4); a daily reset no longer expires a weekly bill. SelfCheck grew from 25 to 28 checks (daily reset keeps the weekly bill, daily bill replaced, weekly reset allows a new weekly bill). register.json text updated. REVIEW nit 2 (compile inside Reimagined.OriginalFront) done below. Nit 3 (seenKills growth) left: in-memory, inert, noted for the first caller.

Files the patch adds (5, all new, LF):
- data/original-client/e27-sys-hunts/build_hunts_table.py
- data/original-client/e27-sys-hunts/check_hunts.py
- data/original-client/e27-sys-hunts/hunts-table.json (22 order types, 316 bills, 810 targets, 267 ARR lines)
- data/original-client/e27-sys-hunts/register.json
- src/Reimagined.OriginalFront/E27/HuntBills.cs (compiles into Reimagined.OriginalFront through the SDK glob; nothing calls it)

Hooks the integrator must add: none now. The deferred Program.cs kill-listener hook is in FINAL/HOOKS.md; do not add it before packets O1/O2 are measured (it would count kills for nobody). If added later, set both Period and WeeklyPeriod.
Switch: OF_E27_HUNTS=1 (default off; HuntBills.Attach returns null otherwise, checked: attach-off=True). No run-suites.sh unset-list entry is needed while nothing reads the switch outside Attach; add it with the Program.cs hook.

Playable after integration: 0 (316 bills are data only; ARR boards 0 and 4 only served by the rules; no client packet carries bill/progress state; FATE marks refused; weekly elites have no spawn groups).
Capability / live measurement still needed: client->server "take bill" and server->client held-bill/progress packets after `MobHuntBoard` (O1, O3); unlock state for IsMobHuntOrderTypeUnlocked (quests 67099-67101, Lv50 + GC rank 9, GC rank not served at all) (O2); CurrencyReward id 8/20/100 to currency item (O4); reset boundaries (O5); FATE credit and weekly elite spawns (O6). Depends on c5-sys-grand-company/open-grand-company (rank gate) and a FATE system (c5-sys-fates) for the 100 FATE lines.

Checks run (scratch tree = git archive HEAD + FINAL patch applied, autocrlf off; .NET via work/engine_route/dotnet, DOTNET_CLI_HOME/NUGET_PACKAGES set, MSBuildEnableWorkloadResolver=false, private --artifacts-path in scratch):
- git apply --check from repo root: OK.
- dotnet build of the whole src/Reimagined.OriginalFront project with the patch (TreatWarningsAsErrors, Nullable, ImplicitUsings): 0 warnings, 0 errors; the built dll contains WeeklyPeriod. (REVIEW nit 2 closed.)
- C# SelfCheck through a scratch console compiling only HuntBills.cs: PASS 28 hunt-bill replay checks; attach-off=True.
- check_hunts.py (REPO_ROOT = real repo, read-only; lane files from the scratch tree): PASS 36 c5-sys-hunts data checks, no references outside the lane files (inert).
- Independent name spot-check: 12 random MobHuntTarget rows, BNpcName name and PlaceName name vs the TC sheets with tools/job_audit/local_excel.py: 12/12 verbatim (REVIEW did 41 more with tools/store/exdio.py).
- Not run: the game, any server/front, run-suites.sh, web research.

Conflicts with other lanes: none. No other patch adds these paths or a HuntBills class; open-hunting-log (MonsterNote / 討伐筆記) is a different system under data/original-client/e27-open-hunting-log; takeover2/open-hunting-log is a Codex alternative of that lane, not of this one. register.json defines no ids shared with any other lane's register.json (grep of MobHunt in all lane register.json: none besides this lane).
