# REVIEW enc-arr-d3 (read-only)

Verdict: integrate

- Applies: `git apply --check` passes. 8 new files, no existing file edited (5 encounter JSON, builder, checker, 1 test).
- Inert: all 5 JSON have registered:false and enabled:false; no true values anywhere in the patch; nothing reads them.
- Paths/network: no user-home paths. The builder and checker hardcode `D:/Download/FINAL FANTASY XIV TC/...` (project install, read-only; minor, acceptable). Only URLs are consolegameswiki as `source` strings; no network code.
- Names: all 13 boss BNpcName ids and all 87 ability Action names match the local TC sheets (BNpcName Column0, Action Name) exactly, checked in full, not only 10.
- Web values: Dzemael and Garuda items carry "web-sourced, to verify" labels; unknown HP, timers and CFC 13 ids are OPEN or 改編 fallback, not invented. STATUS honest (not run in client, no .NET, scope mismatches stated).
- Tests: assert 5 files with 0 issues plus negative controls (flags flipped must be caught). Not run by me (read-only rule).
- Note: integrators must not use CFC 13 as a real script (auto-attack only).
