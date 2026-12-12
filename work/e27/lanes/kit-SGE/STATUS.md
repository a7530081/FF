# E28 lane kit-SGE: SGE 賢者 complete kit, Lv1-100 (patch lane)

Only this folder was written in the main tree. Every build and run happened in a scratch copy outside the repo
(`%TEMP%/claude/s/190163945200/scratchpad/sge`: `repo` = HEAD copy + Tier A, `repoB` = the same + the four Tier B hooks). Headless engineering evidence only: nothing
here shows client display, client behaviour or human play. Tags: MEASURED = read from a local sheet export / source line; INFERRED = derived by a stated rule; OPEN = not in local data.

## What the patch contains (`kit-sge.patch`, new files only; `git apply --check` from the repo root = see READY.md)

| path | what |
|---|---|
| `data/jobs/e28-kits/SGE/kit-sge.json` | the complete kit per level: 49 actions (id, TC name, level, quest, GCD/oGCD, cast, recast, charges, cost, range, per-level values, engine mapping), 17 traits, gauges, 47 statuses; every row carries its provenance |
| `data/jobs/e28-kits/SGE/{sge-catalog,curated/sge,curated/sge.kit,strategies/sge,spec-rotations/sge}.json` | Tier A data in the shapes `JobData.Apply` loads (job + 32 abilities + build; 49 dispositions; level bindings; gauges; traits; healer-v1 auto-rotation; 18 level-bracketed spec rotations) |
| `data/jobs/e28-kits/SGE/tier-b/...` | the same six files for Tier B (39 abilities) |
| `src/Reimagined.Combat/SageGauges.cs` | Tier B gauge rule (Addersting from a consumed Eukrasian shield), inert without its two call-site hooks |
| `tools/e28_kits/sge/{build_sge_kit.py,tier_b.py,apply_hooks.py}` | generator (reads only `data/jobs/generated/sge/*` and `data/jobs/rotations/sge.json`) and the idempotent hook installer |
| `tests/Reimagined.SgeKit.Checks/` | legality checks on the original-client rules host path (below) |

## Sources used

- MEASURED: `data/jobs/generated/sge/{actions,traits,statuses}.json` (exports of the installed TC Action/Trait/Status sheets, client 2026.11.05.0000.0000; 49 actions, 17 traits, 47 statuses). ClassJob row 40 StartingLevel 70 and unlock quest 69603 `賢者的誓詞` are in the same export's `job` block and `data/jobs/job-quests.json`. The only quest-gated action is 泛輸血 24311 (UnlockLink 69608).
- web-informed ORDER only: `data/jobs/rotations/sge.json` (earlier lane research; its S2-S9 URLs: TC official guide, na.finalfantasyxiv.com/jobguide/sage, The Balance basic and leveling guides, Game8 Lv70/Lv80 pages, Icy Veins). No new web fetch in this lane; every id, potency, recast, cast, cost and unlock level is from the local sheets.

## What was run (scratch copies, 2026-12-12/13)

`Reimagined.SgeKit.Checks <root> A|B`: composes a temp jobs dir (copy of `data/jobs` + overlay + manifest line), loads it with the real `JobData.LoadManifest`, then
`RunService{OriginalKitRuns}` + `CombatRules{MovementInterruptsHardcasts, SpecRotations, OriginalLimitBreak}` + client-timed intents confirmed at once (the route-rotation path), twice per case for determinism, 70 s per run.
Levels 1,9,10,25,26,30,45,46,50,60,66,70,72,74,80,82,86,90,92,94,96,100 x scenarios far dummy / dummy inside 6 m / pack of 3 / attacking enemy + GLA ally (Tier B adds a scripted shield scenario).

Checks: L0 the real loader accepts the overlay; G0 `UnlockJob("SGE")` is refused without quest 69603 (`job-requirements-unmet`) and the job data is promotion 70; K1 the owned set equals the set the data says;
R1 only owned actions, no limit break; R2 sheet unlock level and quest; R3 MP/HP/resources within bounds, MP >= cost at confirm; G1 Addersgall within 0-3, none below Lv45, +1 per 20 s, spenders only with a stack;
G2 Addersting 0-3, none below Lv66, Toxikon only with a stack; R4 GCD spacing (the ability's `gcdSeconds` where it folds a prelude), oGCD recast, charged-action budget; R5 no refused confirm / cancelled cast; R6 acts; R8 deterministic;
F1-F3, F6-F7 family expectations (Dosis against the far dummy; Phlegma inside 6 m; an AoE action against a pack; Eukrasian Dosis refreshed on a 30 s cycle; Eukrasian Dyskrasia against a pack); G3 Addersting gained from a consumed shield.

Results (see READY.md for the final numbers): Tier A = all cases pass on HEAD; Tier B = all cases pass with the four hooks.
Bracket levels 50/60 and 1-69 are reached by granting SGE career experience directly (INFERRED: the engine has no level-sync floor for a job that starts at 70); the real unlock gate is asserted separately (G0).

## MEASURED facts the data relies on (file:line / sheet row)

- SGE is a base-less job: ClassJob StartingLevel 70 (`generated/sge/actions.json` job.startingLevel), `RunService.CreateCharacter` refuses it (`src/Reimagined.Runs/RunService.cs:148`), `UnlockJob` needs `RequiredUnlocks` flag `jobquest.69603` (`RunService.cs:262`).
- Replacement chains are separate action ids (Evolution + `replaces`): Dosis 24283 -> 24306 (Lv72) -> 24312 (Lv82); Phlegma 24289 -> 24307 -> 24313 (2 charges, group 14, 40 s); Dyskrasia 24297 -> 24315 (Lv82); Toxikon 24304 -> 24316 (Lv82); Eukrasian Dosis 24293 -> 24308 -> 24314; Eukrasian Prognosis 24292 -> 37034 (Lv96); Physis 24288 -> 24302 (Lv60); Haima 24305 -> Panhaima 24311 (Lv80, quest 69608).
- Potencies per level come from the generated brackets through `levelBindings` (Dosis 180/250(54)/300(64); Phlegma 230/330(54)/400(64)/490(72)/600(82); Toxikon 240/300(72)/330(82)/380(94); Dosis III 330/380(94); Pneuma 330/380(94) ...), never hand copies.
- Addersgall: trait 370 Lv45, max 3, one per 20 s; spent by 靈橡清汁 24296, 堅角清汁 24298, 寄生清汁 24299, 白牛清汁 24303 (cost type 68 value 1); refilled by 根素 24309 (Lv74). Addersting: trait 373 Lv66, max 3; spent by 箭毒 24304 / 24316 (cost type 69 value 1).
- 神翼 24295, 活化 24300, 消化 24301, 混合 24317, 拯救 24294, 心關 24285 are in `kit-sge.json` and the dispositions but not engine abilities (see "engine lacks").

## INFERRED / OPEN

- INFERRED cost type 68 = Addersgall, 69 = Addersting (no named row in the local ActionCostType sheet: its only column is a boolean); type 70 (the Eukrasian rows, value 4 or 8) has no local meaning: treated as MP x100 like type 3. OPEN.
- OPEN 均衡 (Eukrasia 24290) recast: the sheet says 2.5 s (tier B uses 2.5 + the spell's 1.5 = `gcdSeconds` 4.0); retail Eukrasia is a 1.0 s action (web-informed, earlier lane note). `tier_b.py` `PAIR` is the single constant to change if the owner decides.
- INFERRED Addersgall also accrues out of combat (trait text 「陷入無法戰鬥狀態不影響獲得蛇膽」 does not say; `generationInCombatOnly: false`).
- OPEN Eukrasian shield values: tooltip 125%/230% of the heal below Lv85 and 180%/320% from Lv85 (MEASURED text); the engine takes one `shieldPotency` per status, so Tier B uses the pre-85 values.
- The earlier research flags (kept): Psyche cast type, Lv94 Dosis III/Toxikon II 380 (sheet says 380), 7.3-vs-7.5 numbers (sheet wins).
- Healing order and thresholds for SGE are the WHM healer-v1 thresholds (implementation choices, not SGE-sourced).

## What the rules engine lacks to express this job (each is a hook candidate for the integrator)

1. A job that starts at a level (StartingLevel 70) and level sync for it: `JobDefinition` has `PromotionLevel` + `RequiredUnlocks` only (`src/Reimagined.Runs/Catalog.cs:194`); `CreateCharacter` allows level-1 classes only (`RunService.cs:148`). Companions (`Companions.cs:74`) only advance base class -> job by `BaseJobId`, so an SGE AI companion is never recruited for a healer slot.
2. A status-only action that takes the GCD (均衡): `SpecOffGlobal` (`SpecRotation.cs:32`) and `Gameplay.IsAttack` (`Gameplay.cs:36`) treat any action without potency/healPotency as off-GCD. Tier B folds 均衡 into the Eukrasian spell (`gcdSeconds` = both recasts) and marks DoT-only spells `dotOnly`. A real two-press sequence (均衡 then spell) with the status gating needs a `gcdUtility` rule.
3. Kardia: `attackHealPotency` heals the caster and a radius (`ActorStatusEffects.cs:100`), not a designated ally; so 心關/關心 and 拯救 (x1.7) are not modelled; the AI targets (`SpecTarget`, `SpecRotation.cs:42`) are enemy or self, never "the tank".
4. Shields: one integer `Barrier` per actor (`State.cs:98`) with no source and no per-shield value; Tier B adds the break event only for Addersting. Not expressible: 輸血/泛輸血 re-shield stacks and the end-of-duration heal, 消化 (Pepsis) consuming a shield into a heal, per-level shield step at Lv85, shield stacking rules (均衡診斷 vs 均衡預後 mutual exclusion).
5. Heal multipliers: 活化 (next heal x1.5), 混合 (healing received +20%), 智慧之愛 (healing +20% and a heal-on-hit status), 自生II's healing-received +10%: no healing-received multiplier status.
6. Pneuma (魂靈風息) is a line AoE with a party heal of 600 (`attackHealPotency` radius is the damage radius); modelled as a 5 m circle without the heal. Psyche and Phlegma use target-centred circles.
7. 神翼 dash to an ally or enemy (`gapCloser` is enemy only, `ActorStatusEffects.cs:128`).
8. Role logic for AI healers: the healer-v1 module picks heals by forecast thresholds; in the tank scenario it used Diagnosis only and never Prognosis / Physis / Kerachole / Holos (INFO F4/F5 lines in the run output). Addersgall spenders were used only as off-spec filler (Druochole). Whether this is "best" healing is out of scope for this lane.
9. Positionals: none needed for SGE. Pets: none. Ground targets: none.
10. Hotbar-only rules (均衡 replaces Dosis/Diagnosis/Prognosis/Dyskrasia on the bar): the engine has no action replacement while a status is up; Tier B models the Eukrasian spells as separate abilities the spec chooses.

## Rotation specs (level-bracketed, `spec-rotations/sge.json`)

18 brackets (1-9, 10-25, 26-29, 30-44, 45, 46-49, 50-65, 66-69, 70-71, 72-73, 74-79, 80-81, 82-89, 90-91, 92-93, 94-95, 96-99, 100) in the engine's own `SpecRotationFile` format:
single-target (Phlegma on charge when in 6 m, Pneuma from Lv90, Toxikon at 3 stacks or while moving, Dosis filler), AoE list (aoeMinTargets 3: Phlegma, Pneuma, Dyskrasia, Toxikon, Dosis), oGCD list (Psyche from Lv92, Rhizomata at <=1 Addersgall from Lv74).
Tier B puts the Eukrasian Dosis refresh (`status.target:<I|II|III> remaining<=3`, `target.ttk>=16`) first and Eukrasian Dyskrasia first in the AoE list from Lv82.
The spec format has no opener list (the earlier lane's opener is in `data/jobs/rotations/sge.json`); the engine's observed first casts are in the result JSON of the checks.
