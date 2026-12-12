# Review of Codex 紅蓮 (Stormblood 4.x) deliveries: job quests, systems and the rest (read-only)

Lane: xrev-紅蓮-b. This lane did not write any patch. Main HEAD at review: 86086d4. The working tree has uncommitted writer edits, including src/Reimagined.Runs/ClientQuests.cs; this review checks against HEAD only.

Scope reviewed:
- work/codex/sb-base/jobs-systems
- work/codex/sb-base/system-round2
- work/codex/sb-base/optional-quests
- work/codex/sb-base/routes/{new-jobs,systems,job-quests}.json
- The 紅蓮 slice (SAM, RDM, BLU) of the shared job layers in work/codex/expansion-handoff: job-quests, job-battle-steps, job-item-steps, job-objectives, job-emote-locations, job-eligibility, class-job-identity, job-stage-catalog
- Only apply checks and counts for sb-base/abilities 01-10, definitions and duties. Their MSQ and duty content belongs to the other 紅蓮 lane; see Section E.

## How I checked

- `git apply --check` and `--numstat`, each patch separately, against HEAD 86086d4. This writes nothing.
- Path collisions: I collected the target paths of every patch in scope (sb-base definitions, abilities, duties, jobs-systems, system-round2, plus expansion-handoff job-*/class-job-identity). No path appears twice.
- I scanned the added lines for absolute or private paths, network or process calls, file I/O and `enabled:true`.
- Values were checked against the local TC sheets in `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`. I used the read-only reader tools/store/exdio.py from a scratch script outside the repo, with the venv python and `-I -B -X utf8`.
  - Sheets read: Quest, ClassJob, ClassJobCategory, ENpcResident, EObjName, EventItem, Item, Level, QuestBattle, InstanceContent, ContentFinderCondition, TerritoryType, HowTo, SpearfishingNotebook, GatheringPointBase, SpearfishingItem, AOZContent, AOZArrangement, AOZBoss, Action.
  - Column meanings were taken from the rows themselves and are MEASURED. Quest: c0 name, c1 script id, c2 expansion, c3 ClassJobCategory, c4 level, c9-c12 previous, c39 issuer, c42 receiver, c50-99 variable names, c100-149 variable values. Level: c5 type, c6 object, c9 territory. CFC: c1 territory, c14 unlock quest, c43 name.
- Not done: nothing was compiled, no verify.py was run (most of them clone the repo or run dotnet in a subprocess), no client and no server. "OK" below means a textual apply or a sheet match. It says nothing about behaviour.

## Spot-check totals (MEASURED, local TC sheets)

| Check | Items | Mismatches |
|---|---:|---:|
| jobs-systems jobs.json chain: name, level, previous (Quest c9-c12) for SAM 13, RDM 13, BLU 26 | 52 quests | 0 |
| ClassJob 34/35/36: name, crystal (c41), unlock quest (c42), start level (c45) | 3 | 0 |
| Crystal and reward item names (17741 武士之證, 20388 靈銀打刀, 20620 無名裝備箱（品級115）, 17740 赤魔道士之證, 20389 靈銀刺劍, 20621 赤紅裝備箱（品級115）, 22747 青魔道士之證, 22746 喚雨杖, 24587 真藍裝備箱（品級1）) | 9 | 0 |
| new-job-definitions.json (job-quests.patch), SAM/RDM/BLU slice: quest name, level, script id (e.g. JobSam500_02559) | 52 | 0 |
| Same slice: ClassJobCategory id and name (e.g. 34 戰鬥精英 魔法導師, 111 武士) | 52 | 0 |
| Same slice: issuer and receiver equal to Quest c39/c42 | 104 | 0 |
| Same slice: ENpc names against ENpcResident (e.g. 1021829 沙都的居民, 1021834 東方風貌的老人, 1022184 真琴, 1021440 西・如恩・提亞, 1035107 馬丁) | 405 | 0 |
| Same slice: Level rows (territory, object, x) | 369 | 0 |
| Same slice: reward items against Item | 25 | 0 |
| job-battle-steps SAM/RDM bindings against Quest QUESTBATTLE0, QuestBattle c0 back-link and InstanceContent | 10 | 0 (see B2 for a label problem) |
| job-item-steps SB rows: EventItem names (2002195 宴會請帖, 2002238 染血的護身符, 2002182 貨箱的鑰匙, 2002189-2002192 石板 and core, 2002194 夜之血族, 2003047 一套藍色假面的服裝) and target names | 8 stages | 0 |
| EObj 2008441 像是護身符的東西 at Level 6901980 (type 45, territory 628), EObj 2008924 上鎖的貨箱 | 2 | 0 |
| job-objectives 68729 seq 1, Action 11385 水槍 | 1 | 0 |
| system-round2 native.json: SpearfishingNotebook zone, level, point and shadow flag; fish in a GatheringPointBase slot; SpearfishingItem to Item and name (e.g. 20144 旋螺) | 31 points / 184 pairs | 0 |
| Eureka CFC/territory: 283/732 禁地優雷卡 常風之地, 581/763 恆冰之地, 598/795 湧火之地, 639/827 豐水之地 (TerritoryType c10 matches back) | 4 | 0 |
| optional-quests inventory: new + excluded equals every Quest row with Expansion=2 and a non-empty name | 742 | 0 (535 new + 207 excluded, no overlap) |
| Dive: Quest 68020 遨遊大海！ has HOWTO_SWIM_UNLOCK=238, TERRITORYTYPE0=613; HowTo 238 is 在水中暢遊 | 1 | 0 |

The values I sampled are accurate. The problems are missing evidence, wrong labels, file placement and scope, listed below.

## Patch table (all `git apply --check` OK on HEAD 86086d4; nothing has `enabled:true`; no absolute paths; no network or process code in the added lines)

| Patch | Files (all new) | Default-off | Verdict |
|---|---|---|---|
| sb-base/jobs-systems/jobs-systems.patch | tools/sb-jobs-systems/{rules.py 9, jobs.json 534, systems.json 209} | yes; nothing imports it | apply OK, content corrections needed (A1-A5) |
| sb-base/system-round2/system.patch | tools/expansion-proposals/sb-native-system/{rule.py 17, native.json 1203} | yes (`enabled=False` keyword) | apply OK, data clean (A6) |
| sb-base/optional-quests | no patch; book.json was never exported | n/a | nothing to apply (A7) |
| expansion-handoff/job-quests/job-quests.patch | data/original-client/quests/proposals/new-job-definitions.json (35579 lines, `registered:false`) | yes | apply OK; covers 5 expansions, the SB slice is 52 quests (B1, B2) |
| expansion-handoff/job-battle-steps/job-battle.patch | proposals/job-battle-steps/{rule.py, bindings.json}, a new root-level `proposals/` folder | yes | apply OK, wrong location (C1) |
| expansion-handoff/job-item-steps/items.patch | repo root job_items.py, job-items.json | yes | apply OK, wrong location (C1), stage conflict (B4) |
| expansion-handoff/job-objectives/action-objectives.patch | repo root job_objective.py, job-objectives.json | yes | apply OK, wrong location (C1) |
| expansion-handoff/job-emote-locations/locations.patch | src/Reimagined.Runs/JobLocationGate.cs (46 lines) | `enabled=false` parameter, no caller | apply OK; compiled into Runs, so build first (C2) |
| expansion-handoff/job-eligibility/eligibility.patch | src/Reimagined.Runs/NativeQuestEligibility.cs (246 lines) | same | apply OK; build first (C2) |
| expansion-handoff/class-job-identity/identity.patch | src/Reimagined.Runs/QuestJobIdentity.cs (217 lines) | same | apply OK; build first (C2) |
| sb-base/definitions, abilities 01-10, duties cfc-59/238-243/247/263/279/537/585/611 | proposals/sb-definitions.json, tools/sb-quest-observations/*.json, data/original-client/proposals/sb-duties/** | yes | apply OK; content left to the other lane (E) |

## Correction list

### A. sb-base jobs-systems, system-round2, optional-quests

**A1. 假面狂歡 (Masked Carnivale) recorded as "0 source rows"** (systems.json, routes/systems.json, roadmap.md "假面狂歡 0 列")
- What is wrong: the data is there in local TC.
- Evidence (MEASURED):
  - ContentFinderCondition has 32 rows named aoz001-aoz032 (CFC 610 出道戰 through 948 黃金鬥士——金德爾), all in territory 796, content key c3 35001-35032.
  - AOZContent has 33 rows, AOZArrangement 30, AOZBoss 35. AOZScore, AOZReport, AOZReportReward, AOZWeeklyReward, AozAction and AOZContentBriefingBNpc sheets also exist.
- Fix: rebuild the 假面狂歡 keys from CFC c0 'aoz*' to AOZContent, keep CFC id, territory 796 and name verbatim, and keep it disabled. Bind AOZBoss and AOZContentBriefingBNpc enemies to BNpcName before any stage is marked playable.

**A2. Eureka keys have no unlock quest**
- Evidence (MEASURED, CFC c14):
  - 283 → 68614 未知的島嶼，其名為優雷卡
  - 581 → 68478 冰雪之地，其名為恆冰地帶
  - 598 → 68148 冰炎之地，其名為湧火地帶
  - 639 → 68149 決戰之地，其名為豐水地帶
  - All four quests are Expansion 2, level 70.
- Fix: add `unlockQuest` to each key, and make the Eureka rule require that quest done before entry.
- Baldesion Arsenal and the other Eureka sub-content are not inventoried. List them as OPEN rather than leaving them out silently.

**A3. Spearfishing notebook mixes later-version rows into 紅蓮** (jobs-systems keys and system-round2 native.json)
- Evidence (MEASURED): SpearfishingNotebook rows 37-53 (GatheringPointBase 890-942, level 85/90, territories 613/621) are SB-zone rows at EW-era levels.
- The data is correct, but labelling all 31 rows as a 紅蓮 4.x system overstates the 4.x scope.
- Fix: add a level or version tag per point, or split the level-85/90 rows into a separate list, so a level-70 character never sees them as content to unlock.

**A4. 潛水 rule** (jobs-systems systems.json `rows: [54,56,63]`)
- The meaning of `rows` is undocumented. I could not match 54/56/63 to the HowTo 238 pages (HowToPage 2310-2313, MEASURED).
- `rule.system_observation` hard-codes quest 68020 and howTo 238 inside the code, so the JSON values are ignored.
- Fix: say which sheet `rows` points to and take the values from the JSON. Diving zones beyond TERRITORYTYPE0=613 are OPEN.

**A5. `rules_job` returns (job, crystal) as its own grant**
- Evidence (MEASURED): the crystal is already a reward of the unlock quest. 68095's rewards contain 17741 武士之證, and 68112 and 68728 likewise contain their crystals (observedRewardItems and job-quests rewards).
- A host that applies both the quest reward and this rule would grant the crystal twice (INFERRED).
- Fix: either make the rule advisory only ("job unlockable"), or drop `crystal` from the return and leave the grant to the quest reward.

**A6. system-round2** has no data errors (184/184 pairs MEASURED). Two smaller items:
- `shadow_visible` must come from the host. Nothing in the delivery proves how a shadow node appears (OPEN, needs a live session).
- `catalog['points']` is filtered by zone and pointBase only. If A3 adds version tags, filter on them as well.

**A7. optional-quests: there is no deliverable patch**
- README and verified.json describe 535 disabled definitions (105 job + 430 other) and a projected SHA `e1742499…`.
- book.json was never exported, and the folder holds no patch.
- inventory.json lists ids only, without names, NPCs or stages, so the claims cannot be spot-checked from the delivery.
- Fix: export the book as a new file, for example data/original-client/quests/proposals/sb-optional.json, in a patch, and record the SHA there.
- Also: the 105 job rows are 21 script prefixes × 5 levels 60/63/65/68/70 (MEASURED: Cls{Alc,Arm,Bsm,Cul,Fsh,Gld,Hrv,Min,Tan,Wdk,Wvr}, Job{Blm,Brd,Drg,Mnk,Nin,Pld,Sch,Smn,War,Whm}). These are the SB job quests of existing jobs and should get the same stage, battle and item layers as SAM/RDM/BLU. At present they have none.

### B. expansion-handoff job layers, 紅蓮 slice

**B1. SAM/RDM/BLU cannot be played on the current JobData, whatever the quests say**
- Evidence (MEASURED, class-job-identity STATUS.md): official JobData/QuestCatalog know 19 jobs, and 31-42 are missing. That includes 34 SAM, 35 RDM and 36 BLU (ClassJob rows, MEASURED).
- Fix: in jobs-systems and job-quests, state as a blocking precondition that a JobData entry with actions, rotation and auto-cast must exist for 34/35/36 before any SB job quest is registered. This is the top OPEN item for this lane.

**B2. `questBattles[].questBattleId` holds InstanceContent ids** (job-quests, quests 68098, 68101, 68104, 68106, 68123)
- Evidence (MEASURED): the values are 5009, 5010, 5011, 5012 and 5007. QuestBattle has 201 rows (0-200), so these are not QuestBattle rows. InstanceContent rows 5007/5009-5012 exist with type c0=7.
- job-battle-steps already treats them correctly as `DIRECTOR_RESULT_ID_INSTANCE_CONTENT`.
- Fix: in new-job-definitions.json, rename these to `instanceContentId`, or add `sheet: "InstanceContent"`. A host that looks them up in QuestBattle would fail.

**B3. No enemy has a BNpcName binding in the SB job chains**
- Evidence (MEASURED): `kills` is empty in all 52 quests. The native script nevertheless declares enemies:
  - 68102 凜然的女武士: ENEMY0/1 at Level 6902017/6902018 (type 9, object 7495, territory 140)
  - 68105 討伐雨月: ENEMY0-5 at Level 6903692… (object 7497, territory 614)
  - 68118 最後的抗爭: ENEMY0-4 at Level 7005882… (object 7223, territory 156)
- The quest battles (QuestBattle 157 var BNPC_MUSOSAI, 161, 164, 165, 166; IC 5007/5009-5012) have no opponent, boss, BNpcName or placement evidence anywhere.
- Fix: bind each ENEMY Level row to BNpcBase and BNpcName using the world-evidence pack or the LGB placement, with the name taken verbatim from BNpcName. Run tools/job_audit/check_enemy_names.py. Until then these stages stay OPEN.

**B4. Two proposals claim the same stage: 68098 seq 5**
- Evidence (MEASURED): job-item-steps has it as a `trade` of 2002195 宴會請帖 to 1021866 古魯彌・波爾魯彌的侍從. job-battle-steps has the same quest/seq/target as the InstanceContent 5009 entry.
- Fix: state the order within the stage (hand over, then the battle prompt?) in one place, or merge the two. A host loading both layers would treat seq 5 as two different completions.

**B5. Battle entry triggers with no target**
- 68118 seq 6 (QuestBattle 165) has `targets: []`.
- The four BLU instance-duty quests 68735/69273/69530/70314 (CFC 635 邪惡青魔道士——啟示者, 699 世界第一劍士——齊格弗里德, 754 黃金頭巾——模仿師格格, 948 黃金鬥士——金德爾) have no result branch (Codex's own STATUS).
- These are fine as OPEN. Just make sure the stages stay `unresolved`, not `talk`.

**B6. 21 of the 25 EObjs in the slice have no Level row or territory** (68101, 68105, 68114, 68117-68120, 68122, among others)
- Fix: record "placement OPEN" per object, or resolve it from LGB. Do not let the host pick an EObj by base id alone.

**B7. Scope labelling**
- The SAM chain ends at 68759 and the RDM chain at 68760. Both are Quest Expansion 3, level 80, and also require 68814/69164 and 69190 漆黑反叛者 (c11/c12, MEASURED).
- BLU runs to 70314 (level 80), and its rows span expansions 0-3.
- Fix: in the 紅蓮 job tables, mark the level-80 and later rows as out of 4.x scope, so the SB integration does not try to register ShB-dependent quests.

### C. File placement and build

**C1. Three handoff patches write outside a proposals or tools tree**
- items.patch creates root-level `job_items.py` and `job-items.json`.
- action-objectives.patch creates root-level `job_objective.py` and `job-objectives.json`.
- job-battle.patch creates a new root folder `proposals/job-battle-steps/`.
- The SB patches use `tools/sb-*/` or `tools/expansion-proposals/`.
- Fix: regenerate all three under `tools/expansion-proposals/job-items/`, `.../job-objectives/` and `.../job-battle-steps/`.

**C2. Three .cs files are added to src/Reimagined.Runs**
- Files: JobLocationGate.cs, NativeQuestEligibility.cs, QuestJobIdentity.cs.
- SDK globbing compiles them into the Runs assembly, so they are not inert at build time even though they have no callers.
- Their bases are 304-387 commits behind HEAD, and ClientQuests.cs has changed since 870d82a (+37/-1). The types they use (Career in State.cs; ClientQuestLog, QuestRules and QuestProgress.AcceptJob in ClientQuests.cs) still exist at HEAD (grep, MEASURED). Whether they compile is unmeasured.
- Fix: ship a build-and-test step for these files at the current HEAD, with the private artifacts path. Better still, move the tests (Check.cs/Checks.cs) into the patch; at present no patch carries tests.

**C3. Base drift and stale documents**
- sb-base/apply-order.md says the base is 8d85276 (450 commits behind HEAD). The sub-deliveries use bd90e0b (451), c27aeb1 (441), 95e780c (346), 870d82a (348), e324d3a (304), and expansion-handoff e73551d (387).
- All patches still apply because they only add files.
- Fix: put one base in apply-order.md and add the expansion-handoff job layers to it. They are currently missing from the 紅蓮 order even though optional-quests excludes 45 SB quests on the grounds that job-quests.patch covers them.

### D. Process notes (no action needed, recorded for the integrator)

- These scripts spawn processes (git clone, dotnet): sb-base/tools/verify.py, expansion_abilities.py, expansion_duties.py, system-round2/verify.py, every expansion-handoff job-*/verify.py, and several 680xx/verify.py files. They are local only, with no network calls, but they must not be run from a patch lane.
- The class-job-identity identity.py reads R10 `modules/jobs/data/*.jsonl.gz` as a comparison clue. Fine as data, but the patch values must stay sourced from TC (they are; ClassJob rows match).

### E. Out of this lane's content scope (apply check only)

- sb-base/definitions.patch (44072 lines, 162 MSQ), abilities 01-10 and 13 duty patches: all `git apply --check` OK, all new files, no path collisions.
- Counts from the ability layers (MEASURED):
  - 07-kill-binding: 31 records with BNpcBase `bases` and `enemyPlacements: []` in all 31, and no BNpcName key anywhere.
  - 03-event-enemy: same 31.
  - 08-kill-k2: 2 records.
- This breaks the AGENTS.md rule that every playable monster is bound to a BNpcName row with separate placement evidence. The other 紅蓮 review lane should take it; listed here so it is not lost.

## Recommended apply order (inert data first; nothing becomes playable)

1. jobs-systems.patch, after fixes A1, A2 and A5, or as is with a note that it is inert.
2. system-round2/system.patch (clean). Apply A3 tags when available.
3. expansion-handoff job-quests.patch (data only, `registered:false`). Apply the B2 rename first if possible.
4. job-battle-steps, job-item-steps and job-objectives, regenerated under tools/expansion-proposals/ (C1). Resolve B4 before both 68098 layers are loaded.
5. The three .cs patches (job-eligibility, then class-job-identity, then job-emote-locations), each followed by a Runs build and their Checks ported into tests (C2). Hold them if the writer is touching ClientQuests.cs.
6. optional-quests: nothing until a patch with the exported book exists (A7).
7. MSQ, ability and duty layers: follow the other 紅蓮 lane.
8. Before registering any SB job quest: the B1 JobData entries for 34/35/36, the B3 BNpcName bindings, and a live run from the normal NPC entry.

## Questions only a live session can answer

- Does the client accept the job change when SAM/RDM/BLU jobs are served, with crystal equip and job gauge, once JobData exists?
- In 68098 seq 5, does the hand-over come before the solo-duty prompt (B4)?
- Which BNpc actually spawns at Level 6902017/6903692/7005882, and with what displayed name?
- Diving: when does the swim/dive flag write after 68020, and in which zones?
- Shadow spearfishing node visibility; the Eureka entry flow from 68614.
