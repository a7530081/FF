# STATUS kit-DRK (labels: MEASURED = read from a local file/sheet or run in scratch; INFERRED; OPEN)

## Run
- Generator `tools/e28-kits/drk/build_drk_kit.py` reads data/jobs/generated/drk/{actions,traits}.json, data/story/jobquests/DRK.json, data/jobs/curated/pld.kit.json (thresholds) read-only; emitted 45/45 dispositions, 41 abilities, 23 spec brackets.
- Scratch tree (src copy + hooks of HOOKS.md applied) built with work/engine_route/dotnet, private --artifacts-path: 0 warnings 0 errors. `Reimagined.KitDRK.Checks` run result: see "Result" below. `git apply --check` of 01-kit-drk.patch from the repo root: OK (10 new files only).

## Kit (MEASURED, data/jobs/generated/drk/actions.json sheet rows)
- Start Lv30 (data/original-client/progression/later-jobs.json), unlock quest 67589. Levels/recast/MP/potency of every ability come from the sheet (generator asserts recast == sheet, no cooldown on GCDs). Ledger: data/jobs/e28-kits/DRK/ledger.json (per action: id, level, questLock, replacement level; 15 traits from traits.json; quest chain).
- Quest gates: 16466 Q67590, 3625 Q67591, 16467 Q67592, 3638 Q67594, 3639+25755 Q67596, 36926 Q67597, 3641 Q67598, 3643 Q67600, 7393 Q68455 (ApplyQuestLocks fills them from UnlockLink; test confirms absence without quests).
- Gauge 暗血 (max 100, from Lv62; +20 on Souleater/Stalwart Soul combo, +10 per hit under 嗜血 from Lv66): trait text MEASURED; max 100 INFERRED/recall.
- Evolutions: 暗黑波動->暗影波動, 暗黑鋒->暗影鋒 (Lv74), 嗜血->血亂 (Lv68). Lv96 chain 血紅亂/報應/戮山/刺穿 (conditionalOnly rows) carried as statuses, Lv100 掠影的蔑視 needs 預備 (from 掠影示現).

## Web-informed (order/amounts only; not from local sheets)
- https://www.thebalanceffxiv.com/jobs/tanks/dark-knight/basic-guide : Edge/Flood cost 3000 MP, Darkside +30 s cap 60 s, natural regen 200 MP/3 s, enter Delirium with <=70 Blood.
- https://www.thebalanceffxiv.com/jobs/tanks/dark-knight/advanced-guide : Blood Weapon 600 MP per GCD hit, Salted Earth total 300, Esteem order (Abyssal Drain 420, Shadowbringer 570, Edge 420, Bloodspiller 420, Disesteem 620).
- https://na.finalfantasyxiv.com/jobguide/darkknight/ : no MP amounts.

## OPEN / INFERRED
- OPEN: combo MP restore (Syphon Strike/Stalwart Soul), Delirium per-hit MP, Carve/Abyssal/Torcleaver MP amounts (no local number); Dark Arts duration (30 s INFERRED); 暗黑 "no auto MP regen" local status text vs 200 MP/3 s (200 used).
- INFERRED: Esteem modelled as 1 hit + 4 DoT ticks with averaged potency (457.5 Lv90-99 / 507.5 Lv100); line/ground AoEs as 5 m circles; mitigation single multipliers (Dark Mind 0.8, Missionary 0.9, Oblation 0.9, Shadow Wall 0.7, Vigil 0.6); enmity multipliers on Unleash/Unmend copied from GLA values.
- Not asserted by tests: TBN shield-break -> Dark Arts path (code in DarkKnightGauges.cs, unmeasured), Living Dead heal condition, mitigation use under damage (no enemy attacks in the dummies).

## Engine cannot express (list requested)
combos through preservesCombo actions (worked around with statuses); line/cone/ground persistent AoE (Salted Earth field, Shadowbringer/Edge line); pets/Esteem scripted attack sequence and its Shadowbringer/Disesteem; phys vs magic mitigation split; ally-targeted TBN/Oblation planning; delayed conditional heals (影衛, Living Dead full-heal condition); cooldown reduction on hit (trait 422 Unmend -> 暗影步 -5 s); party buffs/Dark Missionary party shape; tank role logic for AI companions beyond tank-v1 (no co-tank swap, no invuln-on-ally); positionals not needed (none for DRK).

## Result
MEASURED: 95/95 PASS in 5 parallel runs (levels 30,35,40,50,52,56,60,62,64,66,68,70,74,80,86,90,92,94,96,100; 30 s boss + 30 s 4-mob pack each, boss rerun determinism; plus Lv30 loop, Lv68 Delirium/Bloodspiller, Lv100 Scarlet chain order and burst set, Lv100 pack AoE). Engineering check, headless; not client behaviour.
