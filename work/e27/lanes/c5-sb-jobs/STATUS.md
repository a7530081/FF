# Lane c5-sb-jobs: Stormblood (紅蓮) job quest chains and the abilities each job gains in Lv61-70

Patch lane. Nothing outside `work/e27/lanes/c5-sb-jobs/` was written (scratch work lived in the session scratchpad). Static data only: no game, server, listener or .NET build was started, so nothing here claims client behaviour. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN. HEAD while building: 6b6b0b52 (an older copy of this folder is already in that commit; this folder supersedes it).

## Result in five lines
- `c5-sb-jobs.patch`: **110 NEW files, modifies nothing**; `git apply --check` from the repo root passes (rc 0). Also applied with `git -c core.autocrlf=false apply` into an empty scratch repo: `diff -r` against the stage tree is empty, the checker and its 12 mutation cases pass on the applied tree, and the shipped builders reproduce the data (only the `head` hash field differs).
- Quests: the Stormblood job set is **150 ids** (Quest sheet `Expansion == 2` inside the 42 `data/story/jobquests` chains): 89 combat-job quests get a definition file, 55 crafter/gatherer + 6 BLU are held without a file. Decisions: **接 0, 要改 3, 先留 147** (86 with a definition + 61 held without). `register.json` `quests` is **empty on purpose**.
- Abilities: 15 per-job tables, **112 action rows** (Lv61-70 for the 13 jobs that existed before 4.0, Lv1-70 for SAM/RDM), 33 traits; **6 rows already exist in the combat catalog or kit (WAR 猛攻 動亂, BLM 魔紋步 超雷電 三連詠唱 穢濁), 106 do not; no rule code in this lane.**
- Checker: `check_c5_sb_jobs.py` re-reads the Quest, ENpcResident, Action and Trait sheets, `ClientQuests.cs` and the catalog manifest, and re-derives every blocker; 12 mutation cases are all caught.
- Top open item: every quest sits behind unserved predecessors (87 of 89 list a previous quest that is not in playable.json, e.g. 67895 命運的止境 and the ARR Lv50 job quest) and none has a scene map; the job quests also need the job itself (SAM/RDM/MCH/DRK/AST are not in `ClassJobIds`).

## Files (all new, inert)
| Path | Content |
|---|---|
| `data/original-client/quests/e27-sb-jobs/<id>.json` x89 | one definition per combat-job quest in the playable-entry step shape (steps with types, targets and territories from the repo's own generator, rewards incl. action/unlock params, scene-map readiness) plus an `e27` block: `decision`, `decisionReason`, `blockers[{kind,detail}]`, `blockerKinds`, `clueCodex`, `inCodexJobQuestsProposal`. Flags `registered:false`, `enabled:false`, note "do not load" |
| `.../register.json` | `quests: []`, `decisions`, `blockerCounts`, `servedCapabilityOnly` (8), `notRegistered` (89 with blockers), `heldNoDefinition` (61, with reason), `codexComparison`, `siblingLanes` incl. the ownership scan, served territories/capabilities, `territories` (every territory used, served or not) |
| `.../inventory.json` | per quest: job, chain position, previous quests, issuer/receiver, territories, closed capabilities, quest battles, instances, reward action, step types |
| `.../build_quests.py`, `.../check_c5_sb_jobs.py` | builder (read-only on the repo; writes only to the given out dir) and checker/offline replay |
| `data/original-client/e27-sb-abilities/<JOB>.json` x15, `index.json` | PLD WAR DRK MNK DRG NIN SAM BRD MCH BLM SMN RDM WHM SCH AST |
| `.../build_abilities.py` | table builder (read-only) |

Lane-folder extras (not in the patch): `tools/` (copies of the three scripts), this file. **Switches: none.** Nothing reads either folder; the checker would flag a registered or enabled quest. **No HOOKS.md**: the lane has no code that needs a hook. Registration would be a data merge into `playable.json` plus a scene-map file, and no quest qualifies yet.

## One version, not two (Codex and sibling lanes)
- Codex `expansion-handoff/job-quests` (scope.json, `proposals/new-job-definitions.json`, README) was read as a CLUE: it covers the SAM/RDM/BLU/MCH/DRK/AST rows only = **45 of the 150** (MEASURED, `register.json` `codexComparison.ids`) and registers nothing. `sb-base/quest-status.json` lists all 150 as OPEN (kept per quest as `clueCodex`); `sb-base/jobs-systems` gives SAM unlock 68095 chain 13 crystal 17741, RDM 68112 chain 13 crystal 17740: both re-checked locally (chain lengths 13 and 13, reward items 武士之證 17741 and 赤魔道士之證 17740). The `sb-base/abilities` folder is ten capability patches (scene order, EObj, event enemies, quest battle, duty...), not job abilities.
- **This lane's inventory wins** (Quest sheet + `data/story` + the repo's record generator and scene mapper + gate checks, every fact re-checked against the sheets). Do not also merge Codex's `job-quests.patch` / `new-job-definitions.json` for these ids: two inventories would disagree. Codex's `job-eligibility` (AcceptBlock extension) is rules code, not an inventory, and is the possible fix for the `category-unrestricted` blocker.
- Sibling lanes read: `c5-hw-jobs` (Heavensward, same decision vocabulary and the same hold rules for crafter/gatherer and BLU; this lane follows it), `c5-shb-jobs`, `c5-sys-blue-mage` (owns BLU), `c5-sb-duties`, `c5-sb-optional`, `x-sb-1..4` (main story; no job quest ids), ARR `job-*`/`doh-*`. Ownership scan: 180 lane patches searched for a `<id>.json` of these 150 ids: **0 owned elsewhere** (MEASURED by the builder, stored in `register.json`).

## Scope and decisions (MEASURED unless noted)
| Group | Count | Decision | Reason |
|---|---|---|---|
| Combat-job quests with only data work left: 67962 MNK 新的決意, 68107 PLD 鬥技大會, 68459 SCH 失蹤的提燈怪 | 3 | 要改 | served capabilities and served territories; remaining blockers are scene dispatch (no scene map file, mapper result incomplete), the level cap (Lv60+ vs `MAX_LEVEL = 50`, work/e25d/tools/build_playable_e25d.py:80) and unserved predecessors. The mapper alignment is INFERRED, not a client measurement. Unreachable today |
| Combat-job quests with a structural blocker | 86 | 先留 | histogram below |
| Crafter/gatherer chains (CRP BSM ARM GSM LTW WVR ALC CUL MIN BTN FSH, 5 each) | 55 | 先留, no file | none of the 11 jobs is in `ClassJobIds` or `CategoryJobs`, so any combat job could accept; no inventory-item/HQ hand-over, no gathering (doh-* lanes, WAVE2-SUMMARY section 0 item 3) |
| BLU (69525-69530) | 6 | 先留, no file | limited job, owned by lane c5-sys-blue-mage; the native `Quest.Expansion` of BLU rows is not its release version (Codex says the same; no local introduction field: OPEN) |
| Quests registered | 0 | n/a | the checker proves `register.quests` = quests with zero blockers (none) |

Per job (quests): PLD 5, WAR 5, DRK 5, MNK 5, DRG 5, NIN 5, SAM 12, BRD 5, MCH 5, BLM 5, SMN 5, RDM 12, WHM 5, SCH 5, AST 5 (= 89). Levels run 50 (SAM/RDM start) and 60, 63, 65, 68, 70.

Blocker histogram over the 89 (a quest has several; re-derived by the checker):
- `prerequisite` 87 (previous quests not in playable.json), `scene-map-file` 89 (no `data/original-client/quests/scenes/<id>.json`), `scene-map` 74 (mapper: step without completing scene or order-only alignment), `level-above-list-cap` 85, `quest-exp-table` 60 (Lv above the 60 rows of `quest-exp.json`; `QuestExpTable.Original` clamps, ClientQuests.cs:271)
- `capability` 80 quests: event-enemies 40, quest-battle 36, eobj-interact 30, emote 3, use-action 1 (served set = guild-join, scene-zone-move, hand-over, cutscene; ClientQuests.cs:105 equals event_flow.SUPPORTED_CAPABILITIES, asserted)
- `quest-battle-data` 36 (no `data/original-client/quest-battles/<id>.json`), `data-open` 15 (a QUESTBATTLE value in 5006-5022 that is not a QuestBattle sheet row; ids 5006 5007 5009-5016 5018-5022), no duty quest among the 89, `territory` 66 (54 unserved territories; top: 628 黃金港, 612 基拉巴尼亞邊區, 478 田園郡, 419 伊修加爾德上層, 613 紅玉海, 620, 614, 635), `kill-binding` 1
- job gates: `job-not-modelled` 39 and `category-unrestricted` 39 (SAM 12, RDM 12, MCH 5, DRK 5, AST 5: not in `ClassJobIds` ids 1-30 or `CategoryJobs`, ClientQuests.cs:89-91, 367-373), `job-grant-not-modelled` 2 (68095 SAM 武士之路, 68112 RDM 成為赤魔道士: soul crystal item + UNLOCK_IMAGE/HOW_TO_JOB params; grep -i otherReward over src and work/original-client-run finds no handler, `ClassJobUnlock` is only used for guild-join), `quest-gated-action` 16 (reward actions; the client refuses a quest-gated action until a client-side flag is set and the packet is UNKNOWN, data/original-client/progression/MRD.json:1430)
- Enemy names: every kill target stays `displayName: "OPEN"`, `bnpcName: null` (no id in kill-bindings*.json, quest-kills.json or spawn-groups; the quest LGB layer is not decoded). No name was invented. NPC names are asserted verbatim against the ENpcResident sheet; two receivers (啟程之地, 指定地點) are placeholders, not sheet NPCs.
- 68095 and 68112 look like the first quests to try (no previous quest, served territories 130/131, no closed capability) but are 先留: the job is not modelled and the job grant is not served. Their `decisionReason` says so; the checker rejects "nearest to registrable" on a job-gated quest.

## Abilities (MEASURED unless noted)
- Row set: Action sheet rows with `ClassJobLevel` 61-70 (SAM/RDM: 1-70, rows below their starting level 50 are labelled `startKit`) of the job or its base class, role actions, plus quest-granted follow-ups the sheet does not flag as player actions (赤神聖 7526 granted by 68123: ClassJob 0, IsPlayerAction false; kept with `questGrantedFollowUp`). Taken from `data/jobs/generated/<job>/actions.json` and verified row by row against the installed Action sheet (name, level, cast, recast, cost type/value, range, cooldown group, owner, IsPlayerAction, IsPvP) with a reverse scan proving no sheet row of the job in the range is missing; 0 mismatches. Every Quest reward action of the 89 quests is in its job's table (checker `check_links`).
- **The values are the installed TC 7.3 sheet, not the 4.0 kit.** The level a skill was first gained at in 4.0 and its 4.0 potency are not in local data (OPEN); a few 4.0 skills moved or were merged since. Jobs introduced later (GNB DNC RPR SGE VPR PCT) and BLU are excluded (reasons in `index.json` `excluded`).
- Cost: raw `type`/`value`; `mp = value x 100` only for type 3 (MEASURED comment in tools/job_audit/check_kit_action_sheet.py). Potency is parsed from the 7.3 description text at the bracket containing the unlock level (`potency.values`, with bracket and confidence); it is not a sheet column.
- `combat.implemented` = the action id is a `sourceActionIds` entry of a catalog ability of the job or its base class in `data/jobs/catalog-manifest.json` files, or an actionId in the job's `curated/<job>.kit.json` `levelBindings` (same join as check_kit_action_sheet.py). This is data presence, not a measured rule or a played result (INFERRED). `curatedDisposition` is carried for information.
- Per job (rows / implemented / traits / role actions / quest-gated): PLD 5/0/1/0/1, WAR 4/2/2/0/1, DRK 5/0/3/0/1, MNK 4/0/0/0/1, DRG 3/0/1/0/1, NIN 4/0/3/0/1, SAM 27/0/3/6/2, BRD 5/0/3/0/1, MCH 5/0/2/0/1, BLM 4/4/2/0/1, SMN 5/0/2/0/3, RDM 30/0/6/5/2, WHM 3/0/1/0/1, SCH 5/0/1/0/2, AST 3/0/3/0/0. Traits are listed with level and unlock quest only; whether a Combat modifier exists was not assessed.
- MCH/DRK/AST Lv1-60 rows belong to lane c5-hw-jobs; Lv1-50 rows of the ARR jobs to the ARR job lanes.

## Ran
Builders (`build_quests.py` 89 quests in about 11 s, `build_abilities.py`), the checker (OK on the stage tree and on the applied tree) with `--negative` (12 mutations: quest name, blockers dropped, closed-capability blocker removed, job-grant blocker removed, job-gated quest claimed nearest, quest-gated-action blocker removed, implemented flag, NPC name, ability row dropped, recast, trait name, reward action missing from table: all caught), `git apply --check` on the real repo (OK), real `git apply` into an empty scratch repo + `diff -r` + checker + rebuild compare. Python was `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`. The builder imports the repo's own `work/quest-data` and `work/lane-scenes` modules in memory; the Windows git working tree of those folders was unchanged before and after. Exact commands are in the builders' docstrings (`build_quests.py <repo root> <out>`, `build_abilities.py <repo root> <out>`, `check_c5_sb_jobs.py --root <repo> --data <dir>`; set `FFXIV_TC_EXD` if the TC install is not next to the repo).
Not run: any .NET build or test, `tools/job_audit/check_enemy_names.py`, any client or server, any Codex script, `work/e14/run-suites.sh`.

## Shortest live measurement for what is unresolved
1. Scene dispatch for the three 要改 quests (and later the rest): once the territory and predecessor are served, accept 68107 PLD 鬥技大會 and record which scene each talk plays (one session, three quests would then get their `scenes/<id>.json`).
2. Job grant: complete 68095 (SAM) in the real client with a server that grants the soul crystal item and sends the class/job unlock; record what the client needs (UNLOCK_IMAGE_CLASS 510, HOW_TO_JOB 94, UNLOCK_IMAGE_JOBCHANGE 1207) and which packet sets the quest-gated action flag (MRD.json:1430).
3. Quest battles (36 quests) and the 15 non-sheet QUESTBATTLE ids: measure entry prompt, waves and win/lose for one, e.g. QB 5010 (68101 SAM 極惡之人木枯).
4. Kill target names: stand at one kill spot (e.g. 68125 BLM) and read the displayed BNpcName.

## Decisions that belong to the owner (conservative default taken)
1. Whether SAM, RDM, MCH, DRK and AST become selectable jobs (ids 31-35 outside `ClassJobIds`). Default: no; 39 quests stay `job-not-modelled`.
2. Level cap: list builders stop at 50 and `quest-exp.json` at 60. Default: all Lv61-70 quests stay held (85 of 89 are above 50). The EXP rows for Lv61-70 need the ParamGrow formula (OPEN).
3. Whether Codex's `job-eligibility` AcceptBlock extension is adopted (fixes `category-unrestricted` for all jobs). Default: not adopted here.
4. Crafter/gatherer and BLU chains: default hold, as in c5-hw-jobs and c5-sys-blue-mage.
