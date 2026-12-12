# REVIEW c5-sys-hunts-0001.patch (read-only review, 2026-12-12)

Verdict: **integrate** (nits below are optional follow-ups, none blocks).

## Checks
- `git apply --check` from repo root: OK. 5 new files, none exist in the tree; paths only `data/original-client/e27-sys-hunts/` and `src/Reimagined.OriginalFront/E27/HuntBills.cs` (E27 dir does not exist yet; no class-name clash, no MobHunt code in src/).
- Inert/default-off: `HuntBills.Attach` returns null unless `OF_E27_HUNTS=1`; nothing in the host references it; `Accept` needs `unlocked: true`, which no host supplies. `check_hunts.py` reports no external references. register.json touches no shared list.
- No network/socket/process code in C#. `check_hunts.py` uses `subprocess` only to rerun its own builder with `sys.executable -I` into a temp file (offline).
- No user-private data: no username or user-profile paths. The only absolute path is the read-only TC export default (`D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, overridable by `EXD_ROOT`), also recorded in `sources[*].path` of hunts-table.json. Same convention as tools/store/exdio.py.
- Names checked verbatim with my own reader (tools/store/exdio.py, not the lane builder): 12 MobHuntTarget BNpcName + PlaceName pairs (targets 1, 4, 50, 75, 97, 155, 332, 375, 405, 549, 597, 667), 4 Fate names, 6 order-type EventItem names, 4 Ishgard quest names and 3 unlock quests 67099-67101 all match the TC sheets. 0 mismatches out of 41.
- Lane checker rerun: `PASS 36 c5-sys-hunts data checks`, inert. C# SelfCheck has 25 real assertions (locks, wrong bill, territory-vs-map trap, kill-key dedupe, cap, reward rows 1/2, FATE refusal, period expiry). I did not compile it.
- Codex: the proposal is listed as replaced, its Python is not copied, and the values it took were re-read from the sheets. No second rule set; it is kept apart from open-hunting-log (MonsterNote), open-grand-company and treasure-hunt.
- No multi-human features. STATUS.md is honest: it claims no client behaviour, keeps O1-O6 open, and says the C# was compiled only in a scratch console.

## Nits (optional)
1. One `Period` string is shared by daily (type 0) and weekly (type 4) bills, so with the default rules a daily reset would also expire a held weekly bill. Before the hook is added, split it into per-order-type periods, or note this under O5.
2. HuntBills.cs has not been compiled inside Reimagined.OriginalFront (ImplicitUsings + Nullable + TreatWarningsAsErrors). The settings match the scratch build, but the first integration build should confirm it.
3. `seenKills` grows without bound (it is in-memory only). This is fine while inert.
