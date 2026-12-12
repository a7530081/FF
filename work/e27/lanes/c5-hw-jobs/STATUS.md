# Lane c5-hw-jobs: Heavensward (蒼天) job quest chains and the abilities each job gains in Lv51-60 (new jobs Lv1-60)

Patch lane. Nothing outside `work/e27/lanes/c5-hw-jobs/` was written (scratch trees were under the session scratchpad, outside the repo). Static data only: no game, server, listener or .NET build was started, so nothing here claims client behaviour. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result in five lines
- `c5-hw-jobs.patch`: **117 NEW files, modifies nothing**; `git apply --check` from the repo root passes (HEAD 58ece803 at the last run; also applied into an empty scratch repo, byte-identical modulo CRLF, and both checkers and both mutation suites pass on the applied tree).
- Quests: the Heavensward job set is **166 ids** (Quest sheet `Expansion==1` inside the 42 `data/story/jobquests` chains). Decisions: **接 0, 要改 2, 先留 154** (95 draft definitions minus the 2, plus 55 crafter/gatherer and 6 BLU held without a file), **10 left to other lanes**; plus 3 lead-in drafts (先留). `register` is **empty on purpose**.
- Abilities: 13 per-job tables, **135 action rows** (62 of them Lv51-60), 26 traits; **15 rows already exist in the combat catalog or kit (接), 120 do not (先留; no rule code in this lane)**.
- Checkers: `check_hw_jobs.py` (98 drafts) and `check_hw_abilities.py` (135 rows) re-read the Quest and Action sheets; 10 + 10 mutations are all caught.
- Top open item: the HW job quests have no e25d playable-entry definition (steps/interactions undecoded) and MCH/DRK/AST are not jobs the rules know (`ClassJobIds` stops at NIN 30).

## What the patch adds (all new, inert)
| Path | Content |
|---|---|
| `data/original-client/quests/e27-hw-jobs/<id>.json` x98 | 95 draft definitions + 3 lead-in drafts. Flags `registered:false`, `enabled:false`, note "do not load". Not the definitions-e25d shape. Fields: Quest-sheet block (Name, level, Expansion, JournalGenre, previous), issuer/target with served territory, reward, unlocks, todos with targets, per-sequence listeners, quest battles, instances, quest params, scene-map summary, `e27{decision, capabilitiesNeeded, capabilitiesUnserved, servedOnly, structuralBlockerCodes, blockers[{code,detail,label}]}` |
| `.../e27-hw-jobs/register.json` | `register: []`, `held`, `leadIns`, `servedOnlyCandidates`, `ownedElsewhere`, `alreadyInRepo`, `heldNoDefinition` (crafter/gatherer 55, BLU 6), sibling lanes checked, Codex comparison, ids per job |
| `.../e27-hw-jobs/check_hw_jobs.py`, `test_check_hw_jobs.py` | checker and 10 mutation tests |
| `data/original-client/e27-hw-abilities/<JOB>.json` x13, `index.json` | PLD MNK WAR DRG BRD WHM BLM SMN SCH NIN (Lv51-60) and MCH DRK AST (Lv1-60; rows below the job start level 30 are labelled `start-kit`) |
| `.../e27-hw-abilities/check_hw_abilities.py`, `test_check_hw_abilities.py` | checker and 10 mutation tests |

No HOOKS.md: this lane contains no code that needs a hook. **Switches: none.** The folders are inert: the checker greps `src`, `work/original-client-run` and `tools` for the folder names and for recursive enumeration of `data/original-client` and finds none (MEASURED at build; the checker re-asserts it).

Lane-folder extras (not in the patch): `build_hwjobs.py <stage dir>` (regenerates every data file from repo data and the TC sheets, read-only), `make_patch.py`, `stage-src/` (the four .py files the patch carries).

## One version, not two (Codex comparison)
- Codex `expansion-handoff/job-quests`, `job-eligibility`, `job-battle-steps`, `job-item-steps`, `job-stage-catalog` and `hw-base/05-jobs-systems` were read as CLUES only; nothing under `work/codex` was run (their generators write under work/codex).
- Id sets: Codex `hw-base/routes/jobs.json` has the same **166** Heavensward job ids as this lane (0 only-in-Codex, 0 only-in-ours); Codex `job-quests/scope.json` MCH/DRK/AST rows with sheet expansion 1 = **45**, equal to our 42 chain quests + 3 lead-ins (67645, 67646, 67659). MEASURED by `build_hwjobs.py` (register.json `codexComparison`).
- **This lane's inventory wins for the value source** (Quest sheet + `data/story/jobquests` + `data/story/quests` + `data/story/scenes`, every fact re-checked against the sheet by the checker). Codex's job-quests data patch, scope.json and `proposals/new-job-definitions.json` must NOT also be merged for MCH/DRK/AST, or there would be two inventories. Codex's `job-eligibility` (an `AcceptBlockForNativeJob` rule extension) is rules code, not an inventory: it is the possible fix for the `category-unrestricted` blocker below and does not conflict with this lane. Owner/integrator decision.
- ARR job lanes already own the Lv50 first quest of several chains; this lane writes no second file for them (see Ownership).

## Quests: scope and ownership (MEASURED)
- 166 = 95 draft definitions + 10 other-lane/already-in-repo + 55 crafter/gatherer + 6 BLU (3 of the 55 are also other-lane; `register.json` partitions them and the checker proves the partition).
- Ownership scan of `work/e27/lanes/*` patches plus `definitions-e25d.json`: 65771 (gap-order-5, in e25d), 66121 (job-WAR), 67207 (job-SCH), 67214 (job-BLM, duty-2; also in playable.json), 67225 (job-DRG), 67249 (job-BRD), 67255 (gap-cap-4, gap-order-3), 67562 (job-MNK), 67568 (job-PLD), 67636 (job-SMN; also in playable.json) and the crafter first quests 67574 (doh-ARM), 67606 (doh-GSM), 67616 (doh-MIN). Not duplicated here.
- Crafter/gatherer chains (CRP BSM ARM GSM LTW WVR ALC CUL MIN BTN FSH, 5 quests each): held without a file, same reason as WAVE2-SUMMARY section 0 item 3 (no producer model: none of the 11 jobs is in `ClassJobIds` or `CategoryJobs`, so any combat job could accept).
- BLU (6 quests): limited job, pending in the project (`quest-lock-interim`, sibling lane c5-sys-blue-mage); its rows' Quest `Expansion` is not the job's introduction version (Codex says the same; local data has no introduction field: OPEN).
- Sibling lanes checked for overlap: `c5-hw-currents`, `c5-hw-duties` (main-story duties only), `c5-sys-blue-mage`, `x-hw-1..4` (main story; no job quest ids).
- Lead-ins 67645 如何成為機工士, 67646 暗黑騎士的傳言, 67659 如何成為占星術師 (Lv50, previous 65964 希望的燈火): sheet-only drafts (they are not in any chain file).

## Decisions per item
| Group | Count | Decision | Reason |
|---|---|---|---|
| Draft definitions, served capabilities + no structural blocker | 2 (67213 WAR 若隱若現的希望 Lv56, 67227 DRG 騎士的誓言 Lv52) | 要改 | capabilities and territories served, scene map complete (67213 only by order, MEASURED `inferred-order`). Remaining work is data authoring: run the e25d step decoder over them, level cap, measure the scene order. Both sit behind an unserved predecessor (67213 <- 66132 <- 66124 <- 66122; 67227 <- 67226), so they are unreachable today |
| Draft definitions with an unserved capability or a structural blocker | 93 | 先留 | see histogram below |
| Lead-ins | 3 | 先留 | job not modelled |
| Crafter/gatherer | 55 | 先留 | no producer model |
| BLU | 6 | 先留 | limited job pending |
| Other lanes | 10 (13 incl. crafter first quests) | not mine | no second file |
| Quests registered | 0 | n/a | none can be registered at this HEAD (the checker would flag a registered quest with an unserved capability or structural blocker) |

Blocker histogram over the 95 drafts (a quest has several; MEASURED by the builder, re-derived by the checker where it can be):
- no-e25d-definition 95 (no definitions-e25d object or `scenes/<id>.json`; the e25d builder covers ARR only; inventing step types would be a guess)
- capability-not-served 83 (event-action-undecoded 74, event-enemies 43, eobj-interact 40, quest-battle 39, event-item-undecoded 27, instance-duty 1 = 67219 BLM via a content-result target). Served set = guild-join, scene-zone-move, hand-over, cutscene (MEASURED ClientQuests.cs:105 and event_flow.py:376). The need is INFERRED conservatively from the jobquests objectives (any enemy or EObj target counts), not from decoded step types
- level-above-list-cap 69 (MEASURED `MAX_LEVEL = 50` in work/e25d/tools/build_playable_e25d.py:80; whether the character cap is 60 is OPEN)
- scene-map-incomplete 47, scene-map-unassigned 43, scene-map-order-only 35 (MEASURED scene.map; order-only = INFERRED alignment)
- enemy-name-unbound 43 (BNpcBase with no BNpcName candidate: names stay OPEN, none invented), enemy-name-reference-only 3
- job-not-modelled 42 and category-unrestricted 42 (MCH 16, DRK 12, AST 14 are not in `ClassJobIds` ARR 1-30 or `CategoryJobs`), job-grant-not-modelled 3 (67232, 67589, 67548)
- event-items-unresolved 27, territory-not-served 11, quest-battle 39 quests (no measured entry/waves/win-lose; reference layouts exist for some ids in `data/original-client/quest-battles`)

## Abilities (MEASURED unless noted)
- Row set: Action sheet `ClassJobLevel` in range (existing jobs 51-60; MCH/DRK/AST 1-60), limit breaks excluded, taken from `data/jobs/generated/<job>/actions.json` and verified row by row against the Action sheet (id, name, level, cast, recast, cost type/raw value, cooldown group, charges, range, `UnlockLink`, role/player flags) by `check_hw_abilities.py`; the builder found 0 generated-vs-sheet mismatches. Values are the TC **7.3** sheet, not the 3.x kit.
- Cost: `cost.type` / `rawValue` are sheet values; `mp = rawValue x 100` only for type 3 (MEASURED comment in `tools/job_audit/check_kit_action_sheet.py`); other cost types are left uninterpreted.
- Potency is **parsed from the description text** at the named level bracket (`potencyAtUnlockBracket`, `potencyAtLv60Bracket`, with from/to levels and confidence); it is not a sheet column.
- `combat.implemented` (the "does `src/Reimagined.Combat` already do it" column) = the action id is a `sourceActionIds` entry of a catalog ability of that job in `data/jobs/catalog-manifest.json`, or an actionId in the job's `data/jobs/curated/<job>.kit.json` `levelBindings`; the files are cited per row. This is data presence, not a measured rule or a played result. MCH, DRK, AST have no curated kit and no catalog ability: 0 of 85 rows.
- Per job (rows / player actions / implemented / Lv51-60 rows / granted by a quest in this lane / traits): PLD 5/5/1/5/4/3, MNK 8/4/0/8/8/2, WAR 4/4/2/4/4/2, DRG 4/4/0/4/4/1, BRD 5/5/4/5/4/0, WHM 6/6/5/6/5/2, BLM 3/3/3/3/3/2, SMN 7/4/0/7/7/2, SCH 5/5/0/5/5/1, NIN 3/3/0/3/3/1, MCH 26/24/0/5/9/4, DRK 25/24/0/4/8/1, AST 34/27/0/3/6/5 (totals 135 / - / 15 / 62 / 70 / 26).
- Traits are listed with level and unlock quest only; whether a Combat modifier exists was not assessed (`implemented: not-assessed`).
- Role actions (親疏自行, 退避, 沉穩詠唱, 營救) appear in the rows of the jobs whose action list carries them (`roleAction:true`); non-player rows (`playerAction:false`, pets and follow-ups) are kept and flagged.
- The Lv50 rows of existing jobs are not listed (ARR range); they come from the ARR job lanes.

## Ran
`build_hwjobs.py` (twice, the second after the last edit), `make_patch.py`, `check_hw_jobs.py` (OK, 98 drafts; notes: register empty, 要改 = 67213, 67227), `check_hw_abilities.py` (OK, 13 jobs, 135 rows), both mutation suites (baseline passes, 10/10 and 10/10 caught), `git apply --check` on the real repo (OK), real `git apply` into an empty scratch repo plus both checkers and suites there. Python was `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.
Not run: any .NET build or test, `tools/job_audit/check_enemy_names.py`, any client or server, any Codex script. No enemy name was written that is not already in a local data file; blank names stay OPEN.

## Shortest live measurement for what is unresolved
1. Whether the original client dispatches 67213 and 67227 in the inferred scene order: accept 67227 after 67226 is granted and watch the scenes (needs the predecessor chain served first, so this is not yet runnable).
2. EObj and `EVENT_ACTION_*` step types (74 quests): decode `questParams` per quest (offline), then one live interact per type.
3. Quest battles (39 quests): measure the entry prompt, waves and win/lose for one HW job quest battle.

## Decisions that belong to the owner (conservative default taken)
1. Level cap for Heavensward content (list builders stop at 50; default: the 69 quests above Lv50 stay held).
2. Whether MCH, DRK and AST (job ids 31-33, soul crystal/job quests) should become selectable jobs; default: no, `job-not-modelled`.
3. Whether to take Codex's `job-eligibility` layer to cure `category-unrestricted`; default: not taken, no rule code in this lane.
4. Crafter/gatherer HW quests: held until a producer model exists (same default as the doh-* lanes).
5. BLU stays out of the Heavensward lane until its introduction version is established locally.
6. Ability values follow the 7.3 sheet and text; if the project wants the original 3.0 numbers that is a separate data pass (no local 3.0 source exists).
