# Review: open-hunting-log
Verdict: integrate-after-fix (minor)
- git apply --check OK; 4 new files only under data/original-client/e27-open-hunting-log/; register.json touches no shared list; inert (data only, no src reader).
- No network/process code, no user-home paths. Builder/checker default EXD_ROOT to the D:/ TC install (read-only; env-overridable) - acceptable, matches repo convention.
- Spot-check 12 MonsterNoteTarget rows vs BNpcName sheet: 9 non-empty names match verbatim (e.g. 215 群祭食腐獸, 1843 風揚豪放猛士, 398 高地禿鷹, 2265 賽蓮); 3 rows have bnpcNameId 0 / empty name (targets 822, 783, 780, 484) = unused/empty rows listed in d["targets"].
- Checker (87 checks) asserts real structure and re-reads BNpcName; STATUS marks INFERRED/OPEN honestly and states nothing ran in .NET/game.
Fixes: (1) filter or flag the bnpcNameId==0 target rows in hunting-log.json (the checker's name test passes on empty/0 names, so it is weak there); (2) add a check that every referenced name is non-empty; (3) keep Column1/Column6-9 "INFERRED" labels out of any consumer until confirmed.
