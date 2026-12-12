# REVIEW kit-WHM (read-only review, 2026-12-13)

Verdict: integrate-after-fix (small fixes; nothing blocking the opt-in hook).

## Checks
- Applies: `git apply --check` OK at repo root. 8 new files, no existing file touched. PASS.
- Inert: only `E28WhmKit.Apply` activates it; the data folder is unused until hooked. HOOKS.md matches the class signature. PASS.
- No absolute user paths in patch (grep for C:/D:/Users: none; tests take the repo root as an argument). PASS.
- Spot check 12 against data/jobs/generated/{whm,cnj}/actions.json (id, name, level, cast, recast, MP, potency): 巨岩 119, 中巨岩 127, 大巨岩 3568 (Lv54, 220, 300 MP, quest 67257), 超巨岩 7431 (260), 閃耀 16533 (290), 閃灼 25859 (310 then 340 at Lv94 via trait 651), 天輝 16532 (65 then 85), 大神聖 25860 (150), 神聖 139, 閃颯 37009 (640), 醫治 124, 大療傷 131, 復活 125, 法令 3571 (400), 神祝禱 7432, 水流幕 25861, 醒夢 7562, 神速詠唱 136 (quest 66615). All match the sheet. PASS.
- Web-informed parts: labelled (Balance guide for rotation order only); break-even and refresh thresholds labelled INFERRED. PASS.
- Nothing invented: unsupported actions are listed as gaps with reasons rather than faked. PASS.
- Tests assert: 33 checks (apply and second-apply refusal, ownership vs sheet, gauges, 30 rotation runs with MP/gauge bounds, GCD spacing, oGCD recast, DoT clipping, filler/DoT/Assize/Glare IV expectations). Real assertions. I did not run them (read-only).
- STATUS honest: states headless engineering only, lists the L94/L100 AoE cases not re-run after the test fix, the RunService path not run, and 8 open gaps. PASS.

## Fixes to make before or with integration
1. Naming slip: summary, READY and STATUS call 大神聖 "豪聖"; the sheet and the abilities.json name is 大神聖 (25860). Correct the text.
2. `E28WhmKit.Apply` mutates the catalog (ReplaceAbilities, AddRange, resources, level values) before the final validation, so a failure after that point leaves a half-applied catalog although the comment says it never half-applies. Validate first or work on a copy.
3. Test line `Spec.For(20) is not null && ... || true` asserts nothing; remove it or make it real.
4. Rerun the L94/L100 AoE rotation cases (STATUS says they were not re-run after the geometry fix) and the full suite once in the real tree before enabling `OF_E28_WHM_KIT`.

## Known limits (accepted, documented in STATUS)
閃颯預備 30 s expiry, AoE list selection radius around target vs caster, and 8 undefined WHM actions (神祝禱, 全大赦, 水流幕, 禮儀之鈴, 醫養, 神愛撫, 乙太變移, 營救) are open gaps, not defects of this patch.
