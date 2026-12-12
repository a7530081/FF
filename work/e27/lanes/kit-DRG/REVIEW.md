# Review: kit-DRG (read-only, 2026-12-13)

Verdict: **integrate** (one nit; no blocking defect found).

Checks
- Applies: `git apply --check kit-DRG.patch` OK on current tree. 10 files, all `new file mode` (no modifications). Hooks H1-H9 are separate (apply_hooks.py); patch alone is inert (nothing references E28Kits / e28-kits / new rule methods until hooked). Switch RULES_E28_KITS=0 documented.
- Absolute paths: only `check_drg_kit.py` line ~1048 defaults EXD to `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` (env DRG_EXD overrides; install folder read-only use). No user-profile paths. Nit: acceptable, matches project convention.
- Sheet spot-check (12+, via tools/job_audit/local_excel on local TC Action sheet; all 26 abilities listed): name, ClassJobLevel and Recast100ms match for all 26 (e.g. 跳躍 30/30s, 龍炎衝 50/120s, 戰鬥連禱 52/120s, 武神槍 60/60s, 墜星衝 80/30s, 天龍點睛 90/10s, 渡星衝 100). Potencies plausible vs 7.x values (武神槍 200, 死者之岸 600, 墜星衝 720, 天龍點睛 420, 龍炎昇 550, 渡星衝 1000, 雲蒸龍變 380); low-level brackets (貫通刺 100/250 at Lv4) come from the sheet bracket tables per STATUS, not re-derived by me.
- Web-informed parts: rotation ORDER only, labelled with The Balance URL and read date in STATUS; thresholds (13 s branch choice, 龍劍 status 2175) marked INFERRED/OPEN.
- Nothing invented: unmodelled mechanics (crits, positionals movement, line AoE shape, jumps, gauge wire) listed as OPEN, not faked.
- Tests: Program.cs has 106 asserting cases (legality, GCD spacing, opener vs reference model, AoE, status gates, determinism); checker has 10 selftest mutations; one hook mutation shown. I did not rerun them (forbidden).
- STATUS honest: engineering-only, no client/human evidence, notes level cap blocker (>Lv50 not reachable until blk-level-cap).

Notes for integrator: rerun build_kit.py after rotation-LNC lands; only one E28Kits.cs/H1-H4 across kit lanes; client DRG gauge not wired.
