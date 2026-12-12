# Lane kit-BLM: Black Mage 黑魔道士 kit, Lv30 (promotion, quest 66609) to Lv100; THM 咒術士 Lv1-29 inventoried, rotation owned by rotation-THM

This is a patch lane. Its only write to the main tree is this folder. All evidence here is headless engineering checks. Nothing here shows client behaviour or human play.

## Deliverables
- `kit-BLM.patch` (sha256 105234f5cacd…). It adds 10 NEW files and modifies none. `git apply --check` passes at the repo root (HEAD 182ae008, 2026-12-13).
  - `data/jobs/e28-kits/BLM/kit.json`: inventory, gauge rules, owned actions per level 1-100, gaps.
  - `data/jobs/e28-kits/BLM/abilities.json`: 2 re-issued passives.
  - `data/jobs/e28-kits/BLM/spec-rotations.json`: 19 brackets, Lv30-100.
  - `src/Reimagined.Runs/E28BlmKit.cs`: the loader and its validation.
  - `src/Reimagined.Combat/BlackMageGauges.cs`: the gauge-rule oracle.
  - `tests/Reimagined.BlmKit.Checks/{Program.cs,.csproj}`
  - `tools/e28-kit-BLM/{build_blm_kit.py,build_blm_spec.py,check_blm_kit.py}`
- `HOOKS.md` (one line per host), `READY.md`.
- Evidence files: `run-final.txt` (112 PASS), `run-baseline-negative-control.txt` (the same checks against today's data: 75 FAIL), `damage-baseline-vs-e28.txt`.

## Content
- **kit.json** lists 39 actions: every THM/BLM action from Lv1 to 100, including role actions and 悖論 25797.
  - Per action: level, quest, GCD/cast/recast, charges, cost type and value, ranges, the per-level tooltip text and potency, the engine ability, and its status.
  - All 39 map to catalog abilities, with level and quest equal to the sheet.
  - 25 traits are listed.
  - Gauge rules: elements 1/2/3 at Lv1/20/35; 靈極心 3 at Lv58; 天語 at Lv56 (quest 67217); 通曉 1/2/3 at Lv70/80/98 (quest 68128); 悖論 at Lv90; 星極魂 6 at Lv100, Astral Fire only; 火苗 at Lv42; MP 10000.
  - `ownedByLevel` gives Lv1-100 with all quests and with no gate quest.
- **abilities.json** re-issues `blm.enochian` with requiredQuestId 67217 (Trait 460) and `blm.polyglot` with 68128 (Trait 174). The catalog had left both ungated.
- **spec-rotations.json** replaces the BLM brackets Lv30-100. The brackets are 30-34, 35-39, 40-44, 45-49, 50-51, 52-57, 58-59, 60-63, 64-65, 66-69, 70-71, 72-79, 80-81, 82-85, 86-89, 90-91, 92-97, 98-99 and 100. Each has an st, aoe and ogcd list; solo falls back to st.
  - **Opener:** enter Fire at MP >= 9600, otherwise Ice.
  - **Astral Fire loop:**
    1. Flare Star at 6 soul.
    2. Firestarter Fire III to reach AF3.
    3. Paradox.
    4. Fire IV, or Fire below Lv60, while MP >= 2400 so Despair keeps its 800.
    5. Despair (Lv72+); Flare as the single-target finisher at Lv50-71.
    6. Manafont clip, guarded.
    7. Blizzard III.
  - **Umbral Ice:** Blizzard III to UI3, then Blizzard IV until 3 hearts, then Paradox, then Fire III at MP >= 9600.
  - **Thunder:** refresh on Thunderhead at <= 3 s remaining when ttk >= 9.
  - **Polyglot:** spend at the level cap, or when ttk < 10.
  - **Amplifier** only in AF or UI and below the cap. **Ley Lines** in AF when ttk >= 20.
  - **Transpose** only where the kit lacks an entry spell: below Lv35, without quest 66610, or in AoE.
  - **AoE at 3+ targets:**
    1. Freeze in Umbral Ice I, then Fire II / High Fire II to AF3.
    2. Flare while MP >= 800, then Flare Star.
    3. Transpose to ice when Freeze is owned; otherwise Blizzard II.
  - Each entry is labelled "web-informed" (order) or "e28-derived".

## Evidence
- **MEASURED** from local data:
  - Action and Trait rows in `data/jobs/generated/{thm,blm}/{actions,traits}.json`, the TC 7.3 sheet export. `check_blm_kit.py` and the kit_json check re-derive them.
  - Gauge layout and client trait gates in `data/original-client/gauge-wire.json` (classjobs 7/25).
  - Engine behaviour from reading `src/Reimagined.Combat/{ElementalRotation,Casting,JobResources,SpecRotation,StrategyRunner,Decision}.cs` and `Planning.cs:188`. The spec runs first and PlanElemental is the fallback.
- **web-informed (order only):** https://www.thebalanceffxiv.com/jobs/casters/black-mage/basic-guide/, read 2026-12-13. Summary:
  - AF: Fire III, six Fire IV, Paradox, Flare Star, Despair.
  - UI: Blizzard III, Blizzard IV, Paradox.
  - High Thunder under about 3 s; Polyglot never overcapped; Manafont late in AF; Amplifier when it does not overcap.
  - AoE: Freeze in UI1, Flares, Flare Star, Transpose, Foul.
- **INFERRED:**
  - The 2400 MP Fire IV floor: 1600 + 800 from sheet costs.
  - Thresholds taken from existing data: 9600 (curated 0.96), ttk 9/15/20 (curated / the generated spec), aoeMinTargets 3.
- **What I ran:**
  - Scratch tree from `git archive HEAD` (src, data/jobs, data/original-client, route_rotation), built with work/engine_route/dotnet and a private `--artifacts-path`. No listeners and no game were started.
  - `Reimagined.BlmKit.Checks` drives the host path, the same one as tools/suite/tests/route_rotation:
    - RunService { OriginalKitRuns }, CreateCharacter THM, then EXP, jobquest.66609, UnlockJob and SelectJob BLM, then EnterFieldRun.
    - CombatRules(MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak), with a client-timed player and ConfirmIntent.
    - The companion case is server-timed autopilot.
  - Coverage: 22 levels × 5 modes (st boss, aoe 4 targets, solo non-boss, companion, no gate quests), 90 s each, every case run twice.
  - Assertions:
    - only owned actions, at or below the sheet unlock level and with their quest;
    - MP at least the cost;
    - every gauge within the sheet rules (oracle), on every tick;
    - GCD at least the sheet recast (×0.85 in Ley Lines);
    - one-charge oGCDs not reused before their recast (Trait-adjusted 魔泉 100 s at Lv84, 即刻詠唱 40 s at Lv94);
    - no refused confirm and no cancelled cast;
    - deterministic;
    - bracket expectations (signature actions used, no idle over 3 s).
  - Results:
    - Patched clean copy: 112/112 PASS. `check_blm_kit.py` PASS, and its mutation (Fire IV at Lv30) is caught (3 FAIL).
    - Negative control, the same checks on today's data without Apply (`KIT_BLM_APPLY=0`): 75 FAIL. Two defects surface:
      - (a) BLM Lv90-95 with a client-timed player never acts for 90 s. The generated spec offers 詳述 in neutral, the confirm is refused (requires-elemental-aspect), and it repeats every tick.
      - (b) Without the gate quests, Lv72-96 stalls after 6 actions (78 s idle) in neutral with no MP. There is also 天語/通曉 without quest 67217/68128.
    - Damage per second against the dummy (generated → e28):
      - st: L90 0→312, L100 317→344, L72 259→266, L50 155→166.
      - aoe: L70 426→484, L100 581→605.
      - Lower: L90-92 aoe -4% (552→531), L56-70 none -13% (170→148), L100 none 209→177. L35-40 st and aoe are within 1-2%.
- **Not run:** route_rotation itself (it has no BLM case; starting classes only), Server.Checks, JobSim goldens, run-suites, the client.

## OPEN / what the rules engine lacks for this job
1. Ley Lines is a ground circle you must stand in. Between the Lines 7419 and Retrace 36988 are manualIntervention, so neither the player's automatic casting nor companions reposition into the circle. The engine buff is "within 3 m of the cast point".
2. Movement logic was not exercised: the test dummy is stationary. Swiftcast and Triplecast spec entries fire only while `moving`. The instant-cast choice for Blizzard III in UI1 via Transpose plus Swiftcast (web-informed) is not expressed, because the engine has no "next hard cast" plan.
3. Party utility for AI companions: 昏亂 Addle (party mitigation on raidwides), 催眠 Sleep, 沉穩詠唱, 魔法護盾 and 乙太步 are manualIntervention, so no AI role logic exists. BLM has no pets, positionals or party buffs.
4. Trait 174 carries two effects behind one quest (通曉 and 天語 10%). The engine applies the Lv70 天語 bonus once 67217 is done, even without 68128.
5. The "none" (no gate quest) variant at Lv56-71 is 13% below the generated spec, which spends Fire III more. It is rare while the interim quest-lock rule is on, and a better order is OPEN.
6. Thunderhead and Firestarter last forever in this engine. The sheet says 永久 for 火苗. Thunderhead's duration is not in local sheets (OPEN).
7. With all quests and the interim rule on (the default route), the two re-issued passive gates change nothing, because 67217 and 68128 are not playable and count as satisfied. They take effect when those quests become playable.
