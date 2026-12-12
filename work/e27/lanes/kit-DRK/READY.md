# READY kit-DRK
Verdict: READY for integration of data + 3 hooks; engineering checks only (headless CombatWorld), no client behaviour verified.
Switch: DRK is dormant until the manifest line and the 4 file copies in HOOKS.md are done; no existing behaviour changes (the 3 new gameplay keys are inert for other jobs).
Unblocks: DRK Lv30-100 original-kit run (45/45 sheet actions dispositioned, 40 owned abilities + role copies, quest gates 67590/91/92/94/96/97/98/67600/68455), auto rotation by spec brackets, tank-v1 duties.
Conflicts: touches GameplayKeys.cs and Kit.cs (3 one-line hooks) - same files as lane rotation-PGL hooks (different lines; order independent). Codex job-quest data for DRK must not be merged twice. QuestCatalog.ClassJobIds has no DRK.
