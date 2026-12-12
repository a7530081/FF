# kit-VPR READY

Verdict: READY for integration as data + tests. Tier A loads and passes 81/81 on the unmodified engine; tier B (5 hook lines + ViperRules.cs) passes 81/81 and is the fuller kit (combo gating, 猛襲/venom boosts, free Reawaken, 疾速). Engineering checks only, no client or human play.
Switch: manifest line + copying 4 files (HOOKS.md steps 1-3); until then nothing loads.
Unblocks: VPR 1-100 automatic rotation (26 level brackets, ST + AoE, openers) for the player and AI companions once VPR is reachable (needs a Lv80 start/quest-70384 flag, quest MAX_LEVEL, ClassJobIds - not in this lane).
Conflicts: shared GameplayKeys.cs/Casting.cs/Kit.cs lines (insertions only, Vpr-prefixed); possible overlap with c5-dt-jobs VPR ability tables and the catalog-manifest line; ViperRules.cs is a partial CombatWorld like the PGL/other kit lanes (names prefixed Vpr).
