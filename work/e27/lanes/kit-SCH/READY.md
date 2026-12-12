# kit-SCH READY

- Verdict: READY for integration as an opt-in overlay (engineering checks 73/73 with hooks; no client/human-play evidence).
- Switch: `OF_E28_KIT_SCH=1` (read by ScholarKitOverlay through hook H0). Off = current SCH unchanged; H1-H3 are no-ops for kits without
  `e28Rules`.
- Apply: `git apply work/e27/lanes/kit-SCH/kit-SCH.patch` (new files only) + the 4 one-line hooks in HOOKS.md.
- Unblocks: SCH (player and AI companion) auto-combat Lv30-100 with the full damage kit (Broil line, Biolysis, Art of War II, Energy Drain,
  Dissipation, Chain Stratagem/Baneful Impaction, Ruin II on the move, Lustrate/Physick self heals); the Lv50-100 party tools are
  defined and owned but NOT exercised by a party case yet (see STATUS); fixes the missing 鼓舞激勵之策 grant and the Manafont-style full-MP Aetherflow while on.
- Conflicts:
  - rotation-ACN edits data/jobs/arcanist-starter.json / spec-rotations/sch.json for the same SCH gaps; take one of the two. This lane
    edits nothing existing (it replaces sch.aetherflow/lustrate/swiftcast/succor in memory), so if rotation-ACN lands first, re-run
    `build_sch_kit.py` and the checker; ids that rotation-ACN adds (for example sch.broil) would make the overlay throw "already exists".
  - job-SCH (quest wrappers 66633-66638, 67207-67212, 68463) is independent; the strict-quest mode here assumes those flags as
    `jobquest.<id>`.
  - Other kit-* lanes: H0-H3 anchors are shared lines; a second lane adding its own hook on the same anchor needs its line next to this one
    (no textual conflict in the patch itself).
