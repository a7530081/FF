# REVIEW kit-DRK (read-only review, no suites run)
Verdict: integrate (minor notes only)

- Applies: `git apply --check 01-kit-drk.patch` OK from repo root. 10 new files only (6 json, DarkKnightGauges.cs, test project 2 files, build script). No existing file edited.
- Inert: data sits in data/jobs/e28-kits/DRK until HOOKS.md copies/manifest line are done. 3 Kit.cs hooks verified against current Kit.cs (UpdateKit line 250, GaugeRestriction 416, GaugeTransactions 430; gapCloser row exists in GameplayKeys.cs line 41). DarkKnightRestriction returns false unless ability has DRK key; DarkKnightTick iterates statuses only.
- Paths: no absolute user paths in patch (grep for drive letters / user name clean).
- Sheet match: all 41 catalog abilities compared against data/jobs/generated/drk/actions.json: name, unlock level, cast, and non-GCD recast 41/41 match, 0 missing. Potency spot-checked 12 (Hard Slash 150, Syphon 100, Unleash 120, Unmend 150, Bloodspiller 500, Edge of Darkness 300 / Shadow 460, Carve and Spit 510, Shadowbringer 600, Disesteem 1000, Salted Earth 50, Abyssal Drain 240, Scarlet Delirium 620): all equal sheet text.
- Web-informed values (MP amounts, Darkside cap, Esteem order) are labelled in STATUS.md with URLs; OPEN/INFERRED items (Dark Arts 30 s, mitigation multipliers, Esteem averaging, 5 m circles) listed, nothing presented as sheet data.
- Tests: Program.cs has 13 Check blocks with Require assertions (ownership vs ledger, quest-gate absence, bracket ownership, rotation order at Lv30/68/100, pack AoE preference), not smoke-only. Not rerun here; STATUS claims 95/95 headless engineering checks and says so (not client behaviour).
- STATUS honest: states engine limitations and unasserted paths (TBN shield-break, Living Dead).
- Notes: add DRK=32 to QuestCatalog.ClassJobIds if job-quest flow needs it; do not merge Codex DRK job-quest data twice; hand-add test project to suite list.
