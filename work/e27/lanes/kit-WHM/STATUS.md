# Lane kit-WHM: White Mage 白魔道士 kit, Lv30 (job start; Lv1-29 are CNJ-owned) to Lv100

Patch lane; the only main-tree write is this folder. Headless engineering checks only; nothing here shows client behaviour or human play.

## Deliverables
- `kit-WHM.patch` (8 NEW files, `git apply --check` OK at the repo root, 2026-12-13): `data/jobs/e28-kits/WHM/{kit,abilities,spec-rotations}.json`, `src/Reimagined.Runs/E28WhmKit.cs`, `tests/Reimagined.WhmKit.Checks/{Program.cs,.csproj}`, `tools/e28-kit-WHM/{build_whm_kit.py,check_whm_kit.py}`.
- `HOOKS.md` (one line), `READY.md`.

## Content
- `kit.json`: 43 actions (every TC action Lv1-100 incl. CNJ-owned, with level, quest, GCD/recast/cast, MP cost, per-level potency brackets, engine mapping and status implemented / added-by-e28 / gap), 22 traits, upgrade chain (Stone II-III-IV-Glare-Glare III; Aero II-Dia; Holy-Holy III; Medica II-III), gauges (治療百合, 血百合, 閃颯預備, 神愛撫預備), owned action ids per level 1-100.
- `abilities.json`: 7 added abilities 大巨岩 3568 (quest 67257), 超巨岩 7431, 閃耀 16533, 閃灼 25859, 天輝 16532, 豪聖 25860, 閃颯 37009; `whm.presence` re-issued with `gaugeGain {sacredSight:3}`; kit resource 閃颯預備 (max 3, Lv92); per-level values (閃灼 310 to 340 at 94, 天輝 65 to 85, direct and DoT).
- `spec-rotations.json`: 10 brackets 30-44, 45, 46-53, 54-63, 64-71, 72-73, 74-81, 82-91, 92-93, 94-100; each with st / solo / aoe / ogcd lists and a `derivation` block. Opener = DoT first (party) or filler (solo until TTK known); loop = DoT refresh at <=3 s remaining and TTK >= break-even (9-15 s, computed from sheet potencies), Misery at 3 blood lilies (Lv74+), Glare IV while 閃颯預備 >= 1 (Lv92+), filler; moving = instant DoT; AoE = Holy/豪聖 when enemies within 8 m of the caster >= n (n from potency: 2 below Lv72, 3 from Lv72); oGCD = 神速詠唱 on cooldown (TTK >= 10), 法令 on cooldown (Lv56+).

## Evidence
- MEASURED: all ids, names, levels, quest links, MP cost (value x100), cast/recast, potencies (incl. 94 trait changes), trait texts from `data/jobs/generated/{whm,cnj}/{actions,traits}.json` (TC sheet export); the checker re-derives them. Engine behaviours from `src/Reimagined.Combat/{SpecRotation,Kit,Casting,StrategyRunner}.cs` (read).
- web-informed (order only): The Balance WHM basic guide https://www.thebalanceffxiv.com/jobs/healers/white-mage/basic-guide/ : keep Dia up, Glare III filler, Misery at 3 blood lilies, Presence of Mind then 3 Glare IV, Assize on cooldown, Holy III only at about 3+ targets.
- INFERRED: DoT break-even (9-15 s) uses the CNJ lane's formula (ticks every 3 s); Dia refresh at 3 s remaining; aoeMinTargets from potency sums.
- Ran (scratch tree outside the repo, private --artifacts-path, listeners never started): build OK; `check_whm_kit.py` PASS; `Reimagined.WhmKit.Checks` = 33 checks: apply/refuse-second-apply, ownership vs sheet at 21 levels x (all quests / none), gauges, and 30 rotation runs (levels 30,45,54,64,72,74,82,92,94,100 x party/solo/aoe, 120 s each: only owned actions, MP and every gauge within [0,max], GCD spacing incl. 20% haste, oGCD recast, no cancelled casts, DoT not clipped, filler/DoT/Assize/Glare IV expectations). First full run 30/33 (only AoE geometry in my test), fixed (caster at 4 m), AoE cases L30-L92 re-run PASS, L94/L100 AoE not re-run after the fix (they passed before it).
- Not run: the RunService path (route_rotation) for WHM: `CreateCharacter` allows starting classes only and WHM needs promotion 66615; the check mirrors `RunService.GrantOriginalKit` with `RunService.PermanentlyEligible` instead (same helper as lane rotation-CNJ). Any client, server, or suite runner.

## OPEN / engine lacks (to express this job fully)
1. 閃颯預備 30 s expiry: `ResourceDefinition` has no expiry, so the gauge keeps 3 stacks until spent (new key + one UpdateKit hook needed).
2. `SpecGcdList` picks the AoE list by enemies within 5 m of the TARGET; 豪聖/神聖 hit 8 m around the CASTER (entry condition is correct, list selection is not).
3. Not defined (gap in kit.json with reason): 神祝禱 7432, 全大赦 7433, 水流幕 25861, 禮儀之鈴 25862/28509 (ground target, damage-triggered heal), 醫養 37010 (a replacement of a required role ability is re-granted by ReconcileGrantedAbilities), 神愛撫 37011 (status cost type 10), 乙太變移 37008, 營救 7571. Healer role logic (RoleRotation healer-v1) for them is unverified; shields, charges, party buffs of a status that modifies another heal are not expressible.
4. Pets: none for WHM. Positionals: none. Ground targets: only 禮儀之鈴. Party buffs: 全大赦. Role logic for AI companions: heals, raise, Lucid, Thin Air stay in RoleRotation (unchanged); this lane only adds the damage rotation.
5. Gate quests 67256-67261, 67954 for 庇護所/大巨岩/法令/無中生有/神名/全大赦 depend on the host's quest-lock interim rule; with no quest completed the checker asserts they are absent (大巨岩 stays at 中巨岩 until 67257).
6. Replaced-ability removal: Stone III etc. remove their predecessor (as the CNJ evolutions do); `whm.presence` is replaced in the catalog list, so `Apply` must run once, after LoadManifest.
