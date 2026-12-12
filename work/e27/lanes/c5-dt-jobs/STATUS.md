# E27 lane c5-dt-jobs: Dawntrail (金曦 / 黃金遺產) job quests and abilities

Engineering data only. Nothing was played in the original client. No game, server or listener was started, .NET was not needed (no rule code), no git write, nothing outside this lane folder was changed. Labels: MEASURED (file:line / sheet row / command output), INFERRED, OPEN.

## Result

`c5-dt-jobs.patch` (HEAD `95e2d89a`): **72 NEW files, 0 deletions**, `git apply --check` from the repo root = OK (nothing written).

| Files | Content |
|---|---|
| `data/original-client/quests/e27-dt-jobs/<id>.json` x47 + `register.json` | one inert draft per Dawntrail job-quest row; `register.quests` is EMPTY |
| `data/original-client/e27-dt-abilities/<JOB>.json` x21 + `index.json` | per-job ability table (level, action id, TC name, cast/recast/cost/range from the Action sheet, parsed potency, unlock quest, Combat implemented?) and trait list |
| `tools/original-client/quests/e27_dt_jobs/check.py`, `test_check.py` | read-only checker + 16 negative mutation tests (all rejected) |

Lane folder extras (not in the patch): `build_dtjobs.py <repo> <stage>` (rebuilds everything, read-only on the repo), `make_patch.py --stage <stage>`, `src/`.

Decision counts: quests **接 0 / 要改 7 / 先留 40**; abilities: table only, **0 of 180 rows implemented in Combat** (decision for every row: 先留, no rule code in this lane).

## 1. Scope (which quests)

MEASURED: Quest sheet rows with `Expansion = 5` (黃金遺產) and JournalGenre in {193 毒蛇劍士任務 6, 194 繪靈法師任務 6, 225-229 role quests 防護/治療/近戰/遠程物理/遠程魔法職能任務：黃金之章 6 each = 30, 230 職能劇情任務：黃金之章 5} = **47 quests** (70353-70395 and 70724-70727; the 35 role quests are Lv90-100, the 12 new-job quests Lv80-90). Existing jobs have NO per-job Dawntrail job-quest chain (`data/story/jobquests` has no row of an existing job with Lv >= 90 and the Quest sheet has no other job-class genre in Expansion 5); their Dawntrail content is the role-quest chain above plus the action list in section 4.
Out of scope and recorded in `register.outOfScopeSameExpansion`: genre 90 幻影武器 (5, relic content), genres 35/36/37/38 (not job-specific by genre name; OPEN, not read).

Single version (no two rule sets): ours, built from the local sheets and `data/story/*`. Codex `dt-base/routes/job-quests.json` (12 ids: VPR 6 + PCT 6) matches our genre 193/194 ids exactly, 0 name mismatches (MEASURED `register.codexClue`); Codex has no role quests, which are ours only. No value was taken from work/codex. Other lanes: no lane patch owns any of the 47 ids (`register.ownedByOtherLane` = {}); the main-story lanes x-dt-1..3 own 70396+ only. 70353's previous is 70418 罐之試煉 (MSQ, outside this lane).

## 2. Quest decisions

| Decision | Quests | Reason |
|---|---|---|
| 接 | none | every draft keeps `no-e25d-definition`: no definitions-e25d object, step types and scene dispatch are not decoded (MEASURED definitions-e25d.json has none of the 47) |
| 要改 (7) | 70384 自稱毒蛇劍士的男人 (Lv80), role quests 70358 人與人之間, 70360 海都毒果風波, 70363 面對毒素，忍耐者與祛除者, 70367 海域之爭, 70368 兩個騙子, 70376 間諜！盜賊團的大陰謀！ | all derived capabilities are served (cutscene / talk), no quest battle or duty; they still carry the blockers below, so they need only a scene decoder + model changes, not a new capability |
| 先留 (40) | the rest | closed capability (needs: eobj-interact 38, event-enemies 18, event-item-undecoded 10, quest-battle 10, emote 2; cutscene 38 and hand-over 8 are served) and/or unserved territories; per-quest list in `register.json` `held` |

Blockers (all MEASURED unless stated; per quest in `<id>.json` `e27.blockers`):
- **Job model**: `ClassJobIds` ends at NIN=30 (`ClientQuests.cs:86-87` at HEAD): VPR (41) / PCT (42) and every Dawntrail jobs in a role category (VPR, PCT and every post-NIN job) are unknown, so `job-grant-not-modelled` (70384, 70390: the quest grants the job; Quest.ClassJobUnlock is read by no rule) and `job-not-modelled` (all 35 role quests: categories 186-190 list jobs that ClassJobIds lacks).
- **Category**: `CategoryJobs` (`ClientQuests.cs:355-360`) has no key for 防護職業（設限特職除外）186 ... 遠程魔法 190, 戰鬥精英和魔法導師 142/34: an unknown category does not restrict, so any job could accept (`category-unrestricted`, all 47). Jobs per category are in each draft (`category.jobs`, read from the ClassJobCategory sheet).
- **Completion gates outside the sheet** (INFERRED rule consequence, MEASURED data): VPR 70384 has an EMPTY Quest-sheet PreviousQuest but its script checks QST_COMP_CHK 70287 冒險的徵兆總是猝然而至 and 70399 王走過的旅程; 70385 checks 70288 那雙眼中映出的是; 70392 checks 67205 蒼天伊修加爾德; 70387, 70388, 70393 likewise (`completionGate` in the drafts). `QuestRules.AcceptBlock` reads only the sheet list (INFERRED from the sheet-only fields it is given), so it would admit 70384 at Lv80 with nothing done (`completion-gate-outside-sheet`, 6 quests).
- **Level cap**: `MAX_LEVEL = 50` in `build_playable_e25d.py` (HEAD); the lane levels are 80-100 (`level-above-list-cap`, all 47). The character level cap in the server is OPEN (not read).
- **Territories without NPC data** (`territory-not-served`, 36 of 47 quests): 1185 圖萊尤拉, 957 薩維奈島, 1255 臨時面試會場, 1246 佐戈永結橋 and others, see `register.territories` (npcData / authority-served per territory). Only 70355, 70358, 70361, 70362, 70363, 70364, 70384, 70386, 70390, 70392, 70725 touch only territories with NPC data.
- **Scene dispatch**: job quests have the jobquests chain map (VPR/PCT: complete=true with `inferred-order` for 70384, 70390, 70391, 70392 = `scene-dispatch-inferred`; complete=true `speaker-join` for 70395; complete=false for 70385-70389, 70393, 70394 = `scene-dispatch-open`); the **35 role quests are in no scene map** (`data/story/msq/scene-map.json` is MSQ only): `scene-map-not-built`. Role-quest story records exist (`data/story/quests/quests` + `scenes`), so a scene map can be built with the existing map builder (not run here, it writes data).
- Enemy names: kill steps bind a BNpcBase with no BNpcName candidate (`enemy-name-unbound`, 18 quests) or a reference-only candidate; per project rule the displayed name stays OPEN until placement evidence exists; no enemy name is invented.
- Quest battles (10: 70359, 70365, 70371, 70377, 70383, 70385, 70389, 70391, 70395, 70727) and duties: not measured (entry placement/waves/win-lose), `quest-battle` blocker.

## 3. Switches

None. Data only; no hook, so no HOOKS.md. `register.quests` is empty and every draft has `registered=false enabled=false`. Nothing reads `e27-dt-jobs` or `e27-dt-abilities` (checker scans `src/*.cs`, `work/original-client-run/*.py`, `tools/*.py|*.cs`, `work/engine_jobs/*.py`: 0 hits). The checker also fails with `STALE` if `FrontServedCapabilities` changes (so a rebuild is forced before anyone trusts the 要改 list).

## 4. Abilities (data only)

Source: Action sheet rows re-read per id (Action.exh sha256 `94c1bd096ec5...`, adaptation per `local_excel.py`), cross-checked against `data/jobs/generated/<job>/actions.json` (name, ClassJobLevel, cast, recast, UnlockLink, ClassJob, GCD: **0 mismatches** over 180 rows, MEASURED `index.json`). Range: existing 19 jobs Lv91-100 (Dawntrail cap raise; Lv<=90 belongs to the earlier-expansion lanes), VPR/PCT every non-limit-break row Lv1-100 (35 + 36 start-kit rows below Lv80, granted with the job; plus 16 / 12 rows Lv80-100). Rows: **180** (95 player actions, 11 role actions), traits 113 (listed, `implemented: not-assessed`).

Rows per job: tank PLD 3, WAR 3, DRK 6, GNB 5; melee MNK 6, DRG 4, NIN 4, SAM 6, RPR 5, VPR 51; ranged BRD 3, MCH 4, DNC 3; casters BLM 4, SMN 8, RDM 2, PCT 48; healers WHM 3, SCH 6, AST 3, SGE 3.

- **Combat implemented: 0 of 180** (rule: the action id is a `sourceActionIds` entry of a catalog ability, listed in `data/jobs/catalog-manifest.json`, for that ClassJob id; the catalog files cover ARR jobs only; `auto-rotation-models.json` lists no job after SCH, so `autoRotationModel` is null for all 21). No file under `src/Reimagined.Combat` names these ids. Decision: 先留 for every row; adding them is rule code and belongs to the job lanes.
- Unlock quests: only 3 rows have an Action.UnlockLink quest (one row each for DRG, BLM, SCH; none of the unlock quests is among this lane's 47); they are outside the lane quest set (`where: outside-lane`).
- Potency is parsed from the TC description text at the bracket of the row (`potencyAtUnlockLevel`, `potencyAtLv100`), not a sheet column. Cost type 3 = MP (rawValue x 100, MEASURED comment in tools/job_audit/check_kit_action_sheet.py); other cost types (e.g. VPR 104/87 gauge/status costs) are uninterpreted and stay as raw type/value.
- OPEN: VPR/PCT gauge/combo/status rules, Dawntrail trait modifiers, balance. Rows with `playerAction: false` are follow-up/replacement actions (e.g. 雙牙連閃 34638), not hotbar skills.

## 5. What was run

- `build_dtjobs.py <repo> <stage outside the repo>`: 47 drafts + register + 21 job tables + index; `check.py <repo> <stage>` = 0 problems (47 quests, 180 rows); `test_check.py <repo> <stage>` = 17/17 (1 clean + 16 mutations rejected); `git apply --check c5-dt-jobs.patch` = OK; `git status` of the data/tools target folders = clean (nothing applied). Stage dir was in the session scratchpad, outside the repo.
- Not run: .NET (no code), any server/game, `work/e14/run-suites.sh`.

## 6. Shortest live measurements for the open items

1. **70384 admission bypass**: with a Lv80 test character and no prerequisites, ask the rules `AcceptBlock(70384)`; expect it to be accepted although 70287/70399 are not done (offline unit probe, no client).
2. **Role-quest scene dispatch**: run the existing scene-map builder over ids 70353-70383 and 70724-70727 and diff; then play 70358 (all-served, NPC data present for its territories) in the client to confirm scene order.
3. **Job grant**: observe in the original client what the 70384/70390 turn-in sends (job unlock + soul crystal 41456 / PCT crystal) before modelling ClassJobIds 41/42.
4. Enemy BNpcName for the 12 kill-step quests needs the quest LGB layer placement evidence.

## 7. Owner decisions (conservative defaults taken)

- Existing jobs get NO new job-quest chain in Dawntrail: the role-quest chain (Lv90-100) is the only job-class content of the expansion; treated as content for the matching role group, not per job. Default: leave closed.
- Role-quest category handling (186-190 vs CategoryJobs strings): left closed until the job model and a role-category rule are decided; the lane does not guess jobs.
- VPR/PCT are new jobs with a start level 80: whether the single-player route should start them at Lv80 with the 35/36-row start kit is a product decision; default closed.
- Combat implementation of Dawntrail actions and auto-rotation models for VPR/PCT: not started, owner/job-lane decision.
