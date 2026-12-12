# Review x-ew-1 (2026-12-12, read-only; scratch apply)
Verdict: integrate (data only).
- git apply --check OK at HEAD 26eea7f6; 12 new files, all under data/original-client/quests/e27-x-ew-1/ (build script, checker, inventory, territories, register, 6 drafts); nothing existing is modified.
- Applied for real in a scratch dir outside the repo and ran the lane checker there against the repo sheets: 0 failures, planted-mistake selftest all caught.
- Inert: register.json registered/enabled/live false; drafts enabled false; quests[] empty; nothing in src/ or work/ reads the folder; no quest of the slice is in playable.json (checker verifies).
- Names: spot-checked 10 inventory entries against data/story quest projections (TC names): 10/10 equal; the checker additionally re-derives all quest names, levels, previous chains and issuer/receiver/step NPC names from the TC Quest / ENpcResident sheets.
- Added lines contain no user paths, network or process code; the only subprocess is read-only git rev-parse in the builder.
- STATUS.md is honest: nothing played, every quest OPEN with named blockers.
