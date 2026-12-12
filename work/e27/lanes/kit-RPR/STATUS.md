# kit-RPR STATUS (奪魂者 / RPR, ClassJob 39, Lv70-100)

Labels: MEASURED = read from a local sheet export or source line; INFERRED = derived, not in the local sheets; OPEN = not done / engine gap.
Ran (scratch tree = `git archive HEAD` of src, data/jobs, tools/job_audit, tests + this patch + hooks; nothing in the main tree changed; `git apply --check` of `rpr-kit.patch` from the repo root: OK):
- Build of `tests/Reimagined.RprKit.Checks` (Combat + Runs, TreatWarningsAsErrors): 0 warnings, 0 errors.
- Checks, 57 sim cases (24 levels x single/AoE, plus no-quest-69614 cases at Lv80+; 100 s each) + 3 data checks: `RPR KIT 60/60` (`check-output-all-levels.txt`); Lv80/86 at 240 s: 9/9 (`check-output-lv80-86-240s.txt`).
- Engineering check only: not client behaviour, not human play.

## What the patch delivers
- `data/jobs/e28-kits/RPR/`: `rpr-kit.json` (catalog: job RPR, 45 abilities, build), `curated/rpr.json` (47 generated actions dispositioned, 24 draft-pool entries as the loader requires, strategyBrackets 1-100), `curated/rpr.kit.json` (5 resources, level bindings, outline-v1 autoRotation), `strategies/rpr.json` (70-100), `spec-rotations/rpr.json` (brackets 1-49, 50-59, 60-69, 70-79, 80-89, 90-99, 100; st + ogcd + aoe lists, opener = the first pass of the same priority list from the engine's start state).
- `src/Reimagined.Combat/ReaperGauges.cs` + 8 hook lines (HOOKS.md): statusPotencyBonus, gaugePotencyScale, transitionStatus, removesStatuses, fillGauges, boundGauges, gaugeOnDefeat, grantsSourceGauge, ownerDamageTakenMultiplier, fromLevel/toLevel status windows, extendExisting/maxSeconds on target statuses. No ability id appears in the C#.
- `tools/e28-kit-rpr/{build_rpr_kit.py, apply_hooks.py, install_rpr_kit.py}`, `tests/Reimagined.RprKit.Checks`.

## MEASURED (sheet rows, `data/jobs/generated/rpr/*.json` = Action/Trait/Status export of the TC 7.3 sheets)
- ClassJob 39 starts at Lv70, unlock quest 69609 (data/jobs/rotations/rpr.json startLevelBasis; data/story/jobquests/RPR.json). Class-quest gate on actions: only 夜遊魂衣 24394 (Action.UnlockLink 69614 暗殺道); the checker proves it is not owned/used without the flag.
- 47 actions: names, grant levels, cast, recast, ranges, 威力 tables per level bracket, from each Action row (U2 re-reads the tooltip text and compares all 45 abilities, Lv1-100). Limit breaks 200/201/24858 are not-applicable; role actions 7541 7863 7542 7549 7548 7546 kept as rpr.* tactical copies (the melee.* role ids are PGL/LNC/ROG only).
- 靈魂 soul: Trait 379 (Lv50); Blood Stalk/Grim Swathe/Gluttony cost 50; Soul Slice/Scythe give 50; combo and Harpe give 10 (tooltips). Shroud: Trait 384 (Lv80, 69614); +10 per Gibbet/Gallows/Guillotine and Executioner forms; Enshroud costs 50. Lemure: Status 2863 maxStacks 5, cost type 66/82. Void: cost type 67 value 2 (Lemure's Slice/Scythe). Death Sacrifice max 8 (Action 24405 text); Status rows 2592/3204/2600/2601/2972.
- 切割 combo 260/340/420 etc. and 絞決/縊殺 400 (+60 enhanced, 460/560 positional), 團契 1100, 完人 1300 come from the brackets (not typed in by hand where a level table exists: potency, comboPotency, positionalPotency are level-bound).
- BUG in existing research file `data/jobs/rotations/rpr.json`: 夜遊魂切割 24399 and 夜遊魂收割 24400 are swapped against the sheet (sheet: 24399 = single target, replaces 絞決/Blood Stalk line; 24400 = cone). This kit follows the sheet. `generated/resources.json` also labels 死亡之影 24378 as a soul gain; per the tooltips soul comes only from defeating a 死亡烙印 target (+10), which is modelled (gaugeOnDefeat).

## INFERRED
- Gauge caps soul/shroud 100 (not in the local sheets; web-informed, The Balance basic guide), void cap 5, Death Sacrifice stack expiry (30 s) not modelled.
- Plentiful Harvest potency = 720 + 40 per Death Sacrifice stack beyond the first (per-stack figure inferred from the 720-1000 bracket text; engine key gaugePotencyScale).
- Cones and lines (Guillotine, Grim Swathe, Grim Reaping, Lemure's Scythe, Whorl is a circle) approximated as 5 m radius circles; Harvest Moon / Communio / Perfectio as 5 m circles at 25 m.
- Rotation ORDER is web-informed (The Balance Reaper basic/leveling guides as recorded in data/jobs/rotations/rpr.json sources; no new page was fetched in this lane, no private data sent); values are the sheet's. Brackets: Lv1-49 combo only; 50-59 + Blood Stalk at soul>=50; 60-69 + Soul Slice at soul<=50; 70-79 Soul Reaver forms (enhanced form first), Shadow of Death at <=30 s, Arcane Circle on cooldown; 80-89 Enshroud (needs 69614) with Void/Cross Reaping and Lemure's Slice at void>=2, Soul Sow/Harvest Moon, Plentiful Harvest; 90-99 Communio, Sacrificium, Executioner forms; 100 Perfectio. AoE lists mirror this with 3+ targets within 5 m (aoeMinTargets 3).
- Free Enshroud (夜遊魂衣預備) is its own ability rpr.enshroud_ready (same action 24394, no shroud cost); the client names the action, `OwnedAlias` resolves it to the owned ability.

## Findings during the run
- The planner's generic gauge generator (RoleRotation.PlanGaugeGenerator) takes any off-GCD non-attack with `gaugeGain` as a free generator and ignores `gaugeCost`; Enshroud used `gaugeGain` first and was offered with 0 shroud (caught by R5). Fixed with the new `fillGauges` key.
- Test R4 first compared a GCD against the action's own 30 s recast; corrected to the 2.5 s global recast plus per-action charge windows (`chargesByPermanentLevel`).

## OPEN: what the rules engine lacks for this job
1. Action replacement (Blood Stalk -> Unveiled Gibbet/Gallows or Lemure's Slice, Gibbet -> Executioner's Gibbet, Enshroud forms): modelled as separate abilities gated by requiresStatus; the client sees several abilities per source action.
2. Cones / lines / ground-targeted shapes: circles only; Hell's Ingress/Egress and Regress (dash with direction, 回退 on the target) are defined but not used by the spec (Regress manualIntervention).
3. Positionals: potency applies by position but the AI does not seek flank/rear; True North is defined (manualIntervention) but not honoured.
4. Status stack queries: no condition on stack counts (Soul Reaver 2 stacks from Gluttony, Executioner 2 stacks); loop uses present/absent plus the stack accounting check G3.
5. Role actions with no engine behaviour: Bloodbath, Feint, Arm's Length, True North (kept, manualIntervention); Second Wind and Leg Sweep work through existing keys.
6. Party effects: Arcane Circle (+3% party damage, Circle of Sacrifice feeding Death Sacrifice) is modelled for the owner and party statuses only; no party-role logic (healer/tank AI companion duties) was needed or added.
7. Soul Sow instant cast out of combat (hardcast 5 s here); Soul Sow is not auto-used outside combat by the planner.
8. Death Sacrifice 30 s expiry; gaugeOnDefeat counts only the owner's own kills of the owner's own brand.
9. Career model: no per-job starting level (RPR/other level-70 jobs are reached through PGL Lv70 + UnlockJob in the check); soul-crystal / job-unlock event not served (jobquest.69609 flag set by the check).
10. Level sync: below Lv70 the RPR kit is only owned through a sync cap (checked at 1..60); the real route starts the job at 70.
11. Not verified in the original client at all (no game was started); no AI-companion run (companions are exempt from quest gates and use the same kit through the same planner path).
