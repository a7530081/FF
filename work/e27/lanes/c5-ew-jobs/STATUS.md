# Lane c5-ew-jobs: 曉月之終途 (Endwalker) job quests and Lv 81-90 abilities

ENGINEERING DATA ONLY. Nothing was played in the original client; no game, server or listener was started; no .NET build, no suites; no repo git write. Labels: MEASURED (file:line / sheet row / command output), INFERRED, OPEN. HEAD at build time is recorded in `register.json` (`head`).

## 1. Result

| item | count / decision |
|---|---|
| quests in scope (rule below) | 46 = 12 job quests (賢者 69603-69608, 奪魂者 69609-69614) + 34 role quests (69638-69667 five role lines x 6, 70115-70118) |
| registered (`register.json` `quests[]`) | **0** (empty is the result: every quest has at least one blocker) |
| definition drafts (inert, `registered:false enabled:false`) | 46, of which 10 need only served capabilities (69603, 69606, 69612, 69644, 69647, 69648, 69653, 69659, 69660, 70115); each of those still has another blocker (territory without NPC data, unreachable prerequisite, unenforced class gate or OPEN scene dispatch) |
| ability rows (Lv 81-90) | 94 actions + 97 traits over 21 combat jobs, file per job; 9 gatherer rows listed as out of scope |
| implementation of the 94 action rows | rotation-data 4 (all BLM), curated-only 40, research-only 50, absent 0 (section 5) |

Decision counts: 接 1 (ability tables as inert data), 要改 3 (integrator code, section 6), 先留 46 (every quest) + 1 (SGE/RPR Lv70-80 kit table).

## 2. Scope rule (one rule) and why

- MEASURED: `Quest.Expansion = 4` and `JournalGenre` in {191 賢者任務, 192 奪魂者任務, 219 防護 / 220 治療 / 221 近戰 / 222 遠程物理 / 223 遠程魔法 職能任務：曉月之章, 224 職能劇情任務：曉月之章} = 46 rows (script count in the builder, asserted).
- MEASURED: this client's Quest sheet has **no per-job (existing 38 jobs) Lv 81-90 job-quest rows**. Rows with ClassJobLevel 81-90 outside MSQ/side genres are only the role genres above and PCT/VPR (genres 193/194, Expansion 5, Dawntrail, not this expansion). `data/story/jobquests/*.json` chains of existing jobs all end at Lv 80. So "EW job quests" are exactly: the two new EW jobs (SGE, RPR) and the role quests. Abilities for the old jobs come by level-up (section 5).
- MEASURED: role quests are not in `data/story/jobquests` and not in `data/story/msq/scene-map.json` (which covers MSQ only). SGE/RPR are in `data/story/jobquests/{SGE,RPR}.json` (same Quest rows; the builder asserts name and level equal).

## 3. Which version (Codex vs this lane vs other lanes)

- Codex `work/codex/ew-base/abilities/` is the ten quest-serving capabilities for the 155 MSQ quests, not combat actions; `work/codex/ew-base/jobs-systems` holds only `rules.py`, `jobs.json` (crystal-grant rule) and `systems.json`. MEASURED: Codex has **no competing abilities table**; this lane's table is the only one.
- Quests: Codex has RPR/SGE twice (`expansion-handoff/job-quests` proposals and `ew-base/jobs-systems/jobs.json`) and the 34 role quests only as `group: other` (xrev-曉月-b REVIEW-FOR-CODEX C1, C6, C7). **Chosen: this lane's sheet-derived drafts as the single version**, because they carry the Quest-sheet class gate (ClassJobCategory0 and ClassJobRequired) next to the steps and cover the role quests, which Codex does not. Codex `job-eligibility` (class gate for the 153 new-job quests) is consistent in intent; its 12 SGE/RPR rows were not diffed value by value (INFERRED agreement only, OPEN); nothing was copied from it.
- Other lanes: MEASURED grep of the 46 ids over `work/e27/lanes` finds no lane defining them (only xrev-曉月-b review text). The prerequisite 69954 這個世界的末日 has a draft in x-ew-2 (`e27-x-ew-2/69954.json`); this lane only references it. `c5-hw-jobs` has delivered only a scratch probe, so no schema to align with; naming follows x-ew-1 (`e27-<lane>-definition-draft/1`, `register.json`, `inventory.json`).

## 4. Quests: result per line (all 先留)

Delivered under `data/original-client/quests/e27-ew-jobs/`: `<id>.json` x46, `register.json`, `inventory.json`, `inventory.md` (one table row per quest: gate, steps, capabilities, QB, blocker kinds), `build_ew_jobs.py`, `check_ew_jobs.py`.

| line | quests | decision | top blockers (MEASURED) |
|---|---|---|---|
| 賢者 SGE | 69603-69608 | 先留 | job unlock + soul crystal 賢者之證 33355 unserved (69603); QB 5052 (69604) and 5056 (69608); eobj-interact/area steps; territories 478 田園郡 etc. without NPC data (37 of 46 quests touch a territory with no `data/original-client/npcs/<t>.json`); kill targets BNpcBase-only (69605, 69607); 69608 grants 泛輸血 24311 |
| 奪魂者 RPR | 69609-69614 | 先留 | job unlock + soul crystal 奪魂者之證 33354 (69609); QB 5053 (69610), 5055 (69614); standby step (69609); territories 971 夜遊魂總部, 1020 樵鳴洞, 141... ; 69614 grants 夜遊魂衣 24394 |
| 防護 tank | 69638-69643 | 先留 | 69954 prerequisite not in playable.json; QB 5050 (69643); kill/eobj-interact; class gate 186 (PLD WAR DRK GNB) |
| 治療 healer | 69644-69649 | 先留 | same; QB 5058 (69649); 69644/69647/69648 only served capabilities but see class gate |
| 近戰 melee | 69650-69655 | 先留 | same; QB 5048 (69655) |
| 遠程物理 | 69656-69661 | 先留 | same; QB 5057 (69661); standby steps |
| 遠程魔法 | 69662-69667 | 先留 | same; QB 5054 (69667); standby steps |
| 職能劇情 | 70115-70118 | 先留 | **OPEN join semantics** (below); 70118 QB 5059 |

Blocker kinds over the 46 (MEASURED, builder output): class-gate-unenforced 46, scene-dispatch-open 40, territory-not-served 37, unserved-capability 36 (eobj-interact 36, event-enemies 16, quest-battle 10), script-kind-unverified 21, kill-binding-open 16, class-required-unenforced 10, standby-step 10, scene-dispatch-inferred 6 (SGE/RPR rows with `scene.map.complete`), prerequisite-unreachable 5 (the five role-line firsts need 69954), job-unlock-unserved 2, prerequisite-semantics-open 1.

Exact blockers (not guessed):
1. **Class gate not enforced.** `ClientQuests.AcceptBlock` (ClientQuests.cs:346-361) restricts only through `CategoryJobs`, whose keys are class/job names (劍術士 ... 忍者). It has no entry for ClassJobCategory 34 戰鬥精英 魔法導師, 142, 180 奪魂者, 181 賢者, 186-190 role categories, and it never reads `ClassJobRequired` (39 for 69610-69614, 40 for 69604-69608). Effect if registered as is: any job could accept. Sheet gate per quest is stored in each draft `classGate` with the admitted job list from the ClassJobCategory sheet (186 PLD WAR DRK GNB; 187 healers; 188 melee; 189 BRD MCH DNC; 190 BLM SMN RDM PCT).
2. **69954 這個世界的末日** is the prerequisite of all five role-line first quests (69638, 69644, 69650, 69656, 69662); it is not in playable.json (MEASURED). `70115` needs 69643 + 69649 + 69655 with join `all`: three different role lines (防護, 治療, 近戰) cannot all be completed on one job under the class gates, and the 遠程物理 69661 / 遠程魔法 69667 lines are not in the three slots. Sheet read: Quest.PreviousQuest has 3 slots; `questLock` and `acceptChecks` are empty. The real rule is OPEN; no guess is stored. Because of this the whole 職能劇情 line (70115-70118) stays closed.
3. **Job unlock** (69603, 69609): the soul crystal comes through the Quest row's other-reward, no served capability delivers a job change. INFERRED only that the client shows the job change afterwards.
4. **Scene dispatch**: which scene plays for which actor and sequence is not in the client scripts; role quests have no scene map at all (OPEN); SGE/RPR rows have `scene.map.complete` (4 and 2 complete) but with order-dependent basis (INFERRED).
5. **Quest battles** (10): QuestBattle ids 5048, 5050, 5052-5059; xrev-曉月-a C1/C9 also record no boss/enemy binding. Whether the solo instance is the same-id ContentFinderCondition row is not re-derived here (OPEN).
6. **Enemies**: every kill target is BNpcBase only (name empty), so no BNpcName binding; kills stay unbound per the AGENTS enemy-name rule (16 quests).

## 5. Abilities (Lv 81-90): `data/original-client/e27-ew-abilities/`

- `index.json` + `<ABBR>.json` for 21 jobs (PLD MNK WAR DRG BRD WHM BLM SMN SCH NIN MCH DRK AST SAM RDM GNB DNC RPR SGE VPR PCT). Each action row: id, TC name, level, owner flags (`ownedByThisJob`, `ownedByBaseClass`, role/PvP flags), cast, recast, GCD, charges, cooldown group, primary/secondary cost (raw type and value from the sheet), `potencyByBracket` (potency / heal potency / charges per level bracket overlapping the range), `implementation`. Each trait row: id, TC name, level, ClassJob, mentioned action ids.
- Row rule (MEASURED): `data/jobs/generated/<job>/actions.json` rows whose `Action.ClassJobLevel` is 81-90, all combat jobs of `generated/index.json`; traits likewise. Rows with `ownedByThisJob:false` or `isPlayerAction:false` (follow-up forms) are kept with their flag. PCT and VPR are flagged `introducedAfterEndwalker:true` (unlock quest Expansion 5); their 81-90 rows are Dawntrail-era jobs, listed for completeness only.
- **Values are the installed client's (7.x) numbers**, not 6.x Endwalker-era values (MEASURED: client version 2026.11.05 in generated/index.json). Potency is not a sheet column: it is `parsed` from the TC description text by the project's generator (high/medium confidence kept per value); empty means not parsed. Era values stay OPEN (not derivable locally).
- Checker (below) re-reads the Action/Trait sheets independently: every row equals the sheet for name, level, cast (Cast100ms/10), recast (Recast100ms/10), cost type/value, charges, ClassJob, category, IsPlayerAction, IsPvP; and the other direction: all 72 non-PvP player Action rows with ClassJobLevel 81-90 are in a job table except 9 gatherer rows (ClassJob 16-18, listed in `index.json` `outOfScopeGatherers`); every Trait row of a combat job with Level 81-90 is present.
- "Implemented in src/Reimagined.Combat" is measured as file evidence, not behaviour (engine not run): `rotation-data` = action id is a number in `data/jobs/spec-rotations/<job>.json` or `strategies/<job>.json` (engine input); `curated-only` = only in `data/jobs/curated/<job>[.kit].json`; `research-only` = only in `data/jobs/rotations/<job>.json` (research, not engine input); `absent`. Result: BLM 4/4 rotation-data; PLD MNK WAR DRG BRD WHM SMN SCH NIN curated-only (40 rows); MCH DRK AST SAM RDM GNB DNC RPR SGE VPR PCT research-only (50 rows). No Lv81-90 action id occurs as a numeric literal in `src/**/*.cs` (MEASURED regex over non-bin/obj .cs; the `codeLiteralFiles` field is empty everywhere). Spec rotations exist for 19 jobs; whether a rotation bracket actually reaches Lv 81-90 for the 9 curated-only jobs was not read (OPEN).
- **Not in this table (decision for the owner/integrator, conservative default 先留)**: the Lv 70-80 kits of 賢者 and 奪魂者 (new jobs of this expansion; their start level is below 81), and the Lv 70-80 actions granted by 69608 / 69614. Default: do not extend the range; extend only on request (the builder takes `LO` as a constant).

## 6. Hooks (要改, integrator code; nothing is applied by this lane, no HOOKS needed while register is empty)

1. Add `CategoryJobs` entries (or read the ClassJobCategory sheet) for category names 戰鬥精英 魔法導師, 奪魂者, 賢者, 防護/治療/近戰/遠程物理/遠程魔法 職業（設限特職除外）, and a `ClassJobRequired` check, before any quest of this lane is registered. The admitted job lists are in each draft `classGate.jobsAdmitted`.
2. Decide the `previousJoin` rule for 70115 (above) before 70115-70118 are touched.
3. A job-unlock capability (soul crystal item and job change) for 69603 / 69609.

## 7. What I ran (MEASURED output)

- `build_ew_jobs.py` into scratch: `quests 46 registered [] servedOnly [69603, 69606, 69612, 69644, 69647, 69648, 69653, 69659, 69660, 70115] ability rows {'actions': 94, 'traits': 97} outOfScope 9`.
- `make_patch.py` -> `c5-ew-jobs.patch` (73 new files, LF, no BOM); `git apply --check work/e27/lanes/c5-ew-jobs/c5-ew-jobs.patch` from the repo root: OK (writes nothing).
- Patch applied into an empty scratch `git init` outside the repo; checker there (`EWJ_ROOT` = repo root for sheets and sources): `check_ew_jobs: 0 failures; quests 46 registered []; ability rows 94 traits 97`, `selftest: 18 of 18 planted mistakes caught` (renamed quest, level, dropped previous, wrong issuer, forced registration, live flag, enabled draft, dropped scope id, claimed enforced gate, removed 70115 OPEN blocker, action level/recast/cast/name, dropped action row and trait, implementation claim without file, hidden gatherer row).
- Not run: any suite, `check_enemy_names.py` (no monster bound), `run-suites.sh`, game, server, client, .NET build; no Codex tool.

## 8. Switches

None. The files are inert; nothing in the front or host reads `e27-ew-jobs` or `e27-ew-abilities`; `register.json` has `registered/enabled/live` false and `quests: []`.

## 9. Shortest live measurements for the open items

- Role-quest first step: with a debug-granted 69954 on a Lv85 tank, does the client offer 69638 only for PLD/WAR/DRK/GNB (class gate) and what scene plays on accept? (one session answers scene dispatch for the line's first quest and the class gate behaviour of the unmodified rules).
- Whether 70115 appears for a single-role character at 69643 completed only (answers the join semantics).
- 69603 / 69609 completion: does the client show the job change with the soul crystal reward alone.

## 10. Decisions that belong to the owner (conservative default taken)

- Extend the ability table to SGE/RPR Lv 70-80 and old-job Lv 1-80? Default no.
- Present 7.x values or reconstruct 6.x values? Default: installed 7.x values only, labelled.
- Whether PCT/VPR rows (Dawntrail jobs) stay listed. Default: listed with the flag.
