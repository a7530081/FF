# Review x-ew-4 (read-only)
Verdict: integrate.
- git apply --check OK; 18 new files, all under data/original-client/quests/e27-x-ew-4/; modifies nothing.
- Inert: register.json quests empty, 15 drafts enabled:false/registered:false; no true flags; no src reference.
- No absolute user paths/private data in patch (grep 0); build script only uses git subprocess, no network.
- Spot-check vs TC sheets: 11 quest names (70071,70128,70133,70206,70213,70272,70284,70287,70289,70209,70280) and 24 NPC names in ENpcResident all verbatim.
- Checker has selftest (9 planted mistakes) with real assertions; STATUS honest (0 registered, 38 open, nothing run in client). Not re-run per read-only rules.
- Minor nit: build_xew4.py docstring names D:/ sheet path (lane folder only, not in patch).
