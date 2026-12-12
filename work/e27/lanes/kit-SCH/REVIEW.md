# kit-SCH review (read-only, 2026-12-13)

Verdict: integrate-after-fix (small items below); no blocker found.

## Checked
- `git apply --check kit-SCH.patch`: OK. 11 files, all `new file mode`; no existing file touched.
- Inert: the loader is behind `OF_E28_KIT_SCH=1` through hook H0. H1-H3 are no-ops for kits without `e28Rules` (per HOOKS.md and the golden cmp in STATUS; not re-run here). Without the hooks the patch only compiles.
- Absolute user paths: none in added lines. The only matches are the two thebalanceffxiv.com URLs.
- Sheet spot-check: all 48 rows of kit-table.json compared with data/jobs/generated/sch/actions.json (id, name, unlock level, cast, recast, unlock quest). 0 differences. Hand-read: 毀滅 17869 Lv1 150; 中毀滅 17870 Lv38 140 to 220; 破陣法 16539 Lv46 150/165; 連環計 7436 Lv66 120 s; 蠱毒法 16540 Lv72 70 to 80; 死炎法 16541 Lv72 255; 極炎法 25865 Lv82 295/320; 毒化 17864 Lv2; 中度毒化 17865 Lv26; 鼓舞激勵之策 185 Lv30 gated by quest 66633. That is 10 or more consistent.
- Web-informed parts are labelled: sources.json, and STATUS marks INFERRED values (AoE threshold 2, 6 s window, 75 % party threshold, the 異想乙太 +10 and 0.9 damage taken tooltip values, status 1895).
- Tests assert something: 73/73 hooked run with real Fail conditions (ownership vs quest, a single filler, a single DoT line, 士氣高揚之策 replaced at 96). Run not repeated here.
- STATUS is honest: engineering only, with the party tools, JobSim under the switch, and the client listed as OPEN.

## Fix before integrating
1. The kit-table values are generated from generated/sch, not re-read from the TC sheet. Checks 2 and 5 show a copy of the generated files only. A sheet-vs-generated diff is not included.
2. 蠱毒法 carries a `potency: 1` workaround, not a sheet value (disclosed). Add a comment at the integration site.
3. Healing and mitigation tools (不屈不撓之策, 野戰治療陣, 生命回生法, 意氣軒昂之策, 熾天附體) have no party case. Do not describe them as verified.
4. Conflict with rotation-ACN (the same SCH data): take only one lane. The overlay throws "already exists" on id collisions.
5. Re-run JobSim with the switch on and regenerate the SCH goldens before turning it on.
