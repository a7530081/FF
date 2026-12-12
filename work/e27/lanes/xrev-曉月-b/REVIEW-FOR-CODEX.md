# Review of Codex 曉月 (Endwalker 6.x) deliveries, lane b: job/role quests, systems, everything else (read-only)

Reviewer lane: xrev-曉月-b. Main HEAD at review: b0fb1bd. Nothing in the repo was changed except this file. Lane a covers the MSQ, duty-results and per-quest service layers.

Scope reviewed:
- work/codex/ew-base/jobs-systems/jobs-systems.patch (RPR/SGE new-job rules plus the 特殊迷宮探索 and 開拓無人島 system observations)
- work/codex/ew-base/system-round2/system.patch (無人島製作)
- work/codex/ew-base/system-round3/gather.patch (無人島採集)
- work/codex/expansion-handoff/job-quests/job-quests.patch (RPR/SGE rows only)
- work/codex/ew-base/optional-quests (generator, no patch: 505 other named quests, including the 6.x role quests)
- work/codex/ew-base/routes/{job-quests,new-jobs,systems,summary}.json
- `git apply --check` was also run on the other ew-base patches. Their content is lane a's.

Method:
- `git apply --check` and `git apply --numstat` against HEAD.
- grep of added lines for process, network and absolute-path code.
- Name, id and placement spot-checks using a scratch script, outside the repo, built on tools/story/_msq_schema.py. It read these local TC sheets under `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`: Quest (schema state/test-work/story-schemas/04c6c08….Quest.yml), JournalGenre, ENpcResident, ClassJob, ClassJobCategory, Item, ContentFinderCondition, ContentType, TerritoryType, PlaceName, Level.
- None of Codex's verify.py scripts were run. They spawn git or dotnet subprocesses and clone into temp. No build was done. No client or server was started.
- "apply OK" below means a textual apply only (MEASURED by git apply). It does not mean the behaviour works.

## 1. Apply status (MEASURED, `git apply --check` on b0fb1bd)

All 58 `*.patch` files under work/codex/ew-base apply cleanly and singly, and so does expansion-handoff/job-quests/job-quests.patch. Every patch only adds files and none touches a file the writer agent is editing. The 30 entries in ew-base/apply-order.md are based on 2020f60, which is 451 commits behind HEAD. optional-quests is based on 870d82a, 350 behind. The patches still apply because they only add new paths. None of those paths exists in HEAD: tools/ew-jobs-systems, tools/expansion-proposals/ew-native-system, island_gather.py, island-gather.json, and data/original-client/quests/proposals/ew-definitions.json and new-job-definitions.json. data/original-client/quests/proposals/ is untracked in HEAD and currently holds hw-300-definitions.json, station-65856.json and station-66039.json, so there is no collision.

| Patch | Files added (numstat) | Default-off | Process/network code | Absolute paths |
|---|---|---|---|---|
| jobs-systems.patch | tools/ew-jobs-systems/rules.py (9), jobs.json (144), systems.json (63) | yes: every row has `"enabled": false` | none | none |
| system-round2/system.patch | tools/expansion-proposals/ew-native-system/rule.py (21), native.json (1136) | yes: `craft(..., enabled=False)` | none | none |
| system-round3/gather.patch | **island_gather.py (30), island-gather.json (1) at repo root** | yes: `gather(..., enabled=False)` | none | none |
| expansion-handoff/job-quests.patch | data/original-client/quests/proposals/new-job-definitions.json (35579) | yes: `"enabled": false`, not in any index | none | none |
| optional-quests | no patch; `verify.py --export` writes optional.json | registered:false | verify.py imports subprocess, tempfile, zipfile | none found |

None of these patches contains its own tests. rules.py, rule.py and island_gather.py have no caller and no test in the repo after they are applied. The checks live only in work/codex (verification.json, verify.py), which is the same gap the 2.0 review reported.

## 2. Spot-checks against the local TC sheets (all MEASURED; 58 individually checked names/ids plus a 103-pair item sweep)

| What | Count | Result |
|---|---|---|
| Quest.Name for RPR 69609–69614 and SGE 69603–69608 (jobs.json, routes/job-quests.json, new-jobs.json) | 12 | 12/12 verbatim |
| Quest.IssuerStart and ENpcResident.Column0 for those 12 issuers | 12 | 12/12 (著急的傭人 1036633, 德魯西拉 1037014/1036629, 赫爾敏 1036631, 北洋風格的女性 1039243, 菈菈・基恩加爾 1039265/1039249) |
| Issuer Level rows: Object, Territory, xyz, PlaceName | 7 distinct Level rows | 7/7 (130 烏爾達哈現世回廊, 971 夜遊魂總部, 129 利姆薩・羅敏薩下層甲板, 134 中拉諾西亞, 478 田園郡) |
| ClassJob 39 奪魂者 / 40 賢者; abbreviations; unlock column 69609/69603; starting level 70 | 2 | 2/2 |
| Item 33354 奪魂者之證, 33355 賢者之證, 35872, 35760, 35873, 35778 | 6 | 6/6 |
| CFC Name and TerritoryType for the 9 variant-dungeon rows (868/1069 … 980/1180); ContentType 30 = 特殊迷宮探索 | 9 + 1 | 10/10 |
| Quest 70179 出發！前往無人島！, 70329, 70330 (genre 105 無人島開拓記) | 3 | 3/3 |
| Every item id/name pair in ew-native-system/native.json (MJI recipe outputs and ingredients) | 103 | 103/103 against Item.Column9 |
| island-gather.json materials 37551–37554, 37560, 37561 | 6 | 6/6 |

No wrong name was found. The issues are coverage, placement and rule completeness, listed below.

## 3. Correction list

| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| C1 (important) | 6.x role quests: none delivered as a role layer | The local Quest sheet has 34 曉月 role quests: 防護/治療/近戰/遠程物理/遠程魔法職能任務：曉月之章 with 6 each (69638–69667), plus 職能劇情任務：曉月之章 with 4 (70115–70118). All 34 sit in optional-quests as `group: "other"`. Their stages are unresolved and their enemies and quest battles are unbound. No job-quest or role layer covers them, and routes/job-quests.json lists only RPR/SGE. | Quest.JournalGenre 219–224 and ClassJobCategory0 186/187/188/189/190 (防護職業（設限特職除外） … 遠程魔法進攻職業（設限特職除外）); 69638 requires PreviousQuest 69954 這個世界的末日; inventory.json `new` holds all 34 with group other; quest-status.json groups are main 155, job 12, other 506. | Add a role-quest group, e.g. work/codex/ew-base/role-quests/, keyed by JournalGenre 219–224. Carry ClassJobCategory as a hard accept gate, not just a category name, together with the 69954 prerequisite. List the battle anchors per quest (C2). Keep all 34 closed until those anchors are bound. |
| C2 (important) | Role-quest enemies and quest battles are not bound to BNpcName | The role quests reference 6 QuestBattle rows and about 30 ENEMY Level instances. Codex gives no BNpcName, BNpcBase or placement evidence for any of them. The AGENTS.md rule that binds each monster to a BNpcName with placement evidence and runs check_enemy_names.py is not met. | QuestParams: 69643 QUESTBATTLE0=5050, 69649=5058, 69655=5048, 69661=5057, 69667=5054, 70118=5059. ENEMY Level rows are Level.Type 9 with Object = BNpcBase, e.g. 8878899→14016 (territory 154), 8875571→14015 (153), 8879065→14012 (152), 8928212→14019 (138), 8864367→14026 (614), 8872673→14025 (397), 9192259→14686 (958). | For each ENEMY Level row, resolve the LGB instance and then BNpcName, using the same layer as abilities/07-kill-binding. Record BNpcName, BNpcBase and placement separately. Bind QuestBattle rows to their territory and actors. Run tools/job_audit/check_enemy_names.py. Leave anything unresolved OPEN. |
| C3 (important) | system-round3/gather.patch writes to the repo root | The patch adds `island_gather.py` and `island-gather.json` at the top level, unlike round2 (tools/expansion-proposals/ew-native-system/). Applying it would litter the root, and rule and catalog would sit in different folders. | `git apply --numstat`: `island_gather.py`, `island-gather.json`. | Rebase the paths to tools/expansion-proposals/ew-native-system/gather.py and gather.json, then regenerate gather.patch. |
| C4 (important) | system-round2 and system-round3 are missing from ew-base/apply-order.md | The apply order stops at jobs-systems.patch, number 30. round3 depends on round2 (it reuses recipe 0 and recipe 8) but nothing records that order. | apply-order.md, 30 entries; system-round3/README "只在本層的暫存副本套用 system-round2/system.patch 與 gather.patch". | Add them as 31 system-round2 and 32 system-round3 (after the C3 fix), with the dependency stated. |
| C5 (medium) | system-round2 README points at another expansion's verifier | The rerun command is `work/codex/sb-base/system-round2/verify.py ew`. ew-base/system-round2/ has no verify.py, so the EW layer depends on the sb-base tree and on its git/subprocess clone. | ew-base/system-round2 contains README.md, rule.py, system.patch, verified.json; sb-base/system-round2/verify.py:132 calls subprocess git. | Put an EW-local verify.py in place, or state the cross-folder dependency in apply-order.md. Keep the verifier out of the patch. |
| C6 (medium) | jobs-systems `rules_job` ignores level and class gates that its data already holds | `rules_job` checks only enabled, job not held, unlock completed and the previous quests. It never reads `entryLevel`. The chain rows carry no `classJobRequired`, although the sheet requires the new job for every quest after the first. | Quest 69610–69614: ClassJobRequired 39, ClassJobCategory0 180 奪魂者. 69604–69608: ClassJobRequired 40, ClassJobCategory0 181. 69603 and 69609: ClassJobCategory0 34 戰鬥精英 魔法導師, ClassJobLevel 70. jobs.json chain rows have only id/name/level/previous/kind. | Add `classJobRequired` and `classJobCategory` to each chain row from the Quest sheet. Either gate accept on them or state in the file that accept gating belongs only to job-quests.patch (C7). |
| C7 (medium) | RPR/SGE are defined twice | The same 12 quests appear in tools/ew-jobs-systems/jobs.json and in proposals/new-job-definitions.json (job-quests.patch). optional-quests excludes them through job-quests.patch. Two sources can drift apart. job-quests README also reports that its host passes one wrong job for each of 150 rows because CategoryJobs is incomplete. | inventory.json `excluded` 69603–69614 → expansion-handoff/job-quests/job-quests.patch. job-quests.patch has classJobRequired 39 ×5 and 40 ×5. job-quests/README paragraph 3. | Make job-quests.patch the single source of quest definitions. Reduce jobs.json to the crystal-grant rule and reference quest ids only. Fix the ClassJobCategory enforcement before any registration. |
| C8 (low) | Dead `dive` branch in rules.py | `system_observation` hard-codes quest 68020 with howTo 238 for kind `dive`. No systems.json row uses kind `dive`, and 68020 遨遊大海！ is Quest.Expansion 2 (紅蓮), not 曉月. | rules.py line 7; Quest 68020 Expansion=2. | Remove it, or move it to the sb layer with its evidence. |
| C9 (low) | System observations are only key matches | 特殊迷宮探索 accepts any event with a matching cfc and territory. 開拓無人島 accepts any matching quest id. No variant-dungeon content is defined, and the 6 genre-106 多變迷宮 quests sit in optional-quests `other`. The 開拓無人島 rows record no prerequisite, although 70179 requires PreviousQuest 70000. | Quest 70179 PreviousQuest[0]=70000, IssuerStart 1043789 大繁榮商店的新人店員, TargetEnd 1043904 塔塔露. | Label these rows "observation only, no content". Add the 70179 prerequisite. Variant dungeons need their own duty data with BNpcName-bound bosses before anything opens. |
| C10 (low) | gather.py skips the node-type check for 4 of 6 materials | Only palm leaf and palm log carry `confirmedObject: 4`. Apple, twig, stone and log have none, so any of the 484 gathering rows passes the node check for them and only the host signature protects the award. That is conservative only if the host is strict. The apple's `toolKey: 1` (石斧) comes from a column that R10 calls Unknown. | island-gather.json `materials` 2, 3, 4, 10 have no confirmedObject. The README says the tool column is Unknown. | Reject materials without a confirmedObject, or name the exact host proof required. Mark the apple tool gate INFERRED. |
| C11 (low) | Recipe 9/10 material ids are inconsistent with recipe 0 | Recipe 0 uses material 21 → 37551 棕櫚葉. Recipes 9 and 10 use material 1 → 37551 with `other: 4`, and recipe 10 lists the same ingredient twice. Codex correctly keeps both `resolved: false`. The misread is probably in the column mapping (MJIRecipeMaterial versus crop category). | native.json recipes 0, 9, 10. | Resolve `other` (probably a category or crop link) before reopening them. Add a check that no recipe repeats an ingredient. |
| C12 (low) | optional-quests depends on untracked local data | project.py reads `data/story/quests/quests/{q}.json`, which is untracked (`git ls-files` gives 0), and work/codex/hw-base/optional-quests/project.py. The output is reproducible only on this machine. | `git ls-files data/story/quests/quests` → 0; project.py `shared=load(... hw-base ...)`. | Record the input hashes of those files in verified.json, or deliver optional.json as a patch under data/original-client/quests/proposals/ with a hash. |
| C13 (note) | Base drift | Bases are 2020f60, 451 commits behind, and 870d82a, 350 behind. The patches still apply, but loader-compatibility claims such as "QuestCatalog.Load 1,916 筆" were measured against old code. | `git rev-list --count`. | Rerun the loader check on current HEAD before integration. |

## 4. Apply-order recommendation (this lane's scope)

1. expansion-handoff/job-quests/job-quests.patch. This is the single source for RPR/SGE definitions. Apply OK, default-off. Keep it unregistered until the ClassJobCategory enforcement in C7 is fixed.
2. ew-base/jobs-systems/jobs-systems.patch. Apply OK and inert, but fix C6, C7 and C8 first. Low risk either way, because nothing calls it.
3. ew-base/system-round2/system.patch. Apply OK and inert.
4. ew-base/system-round3/gather.patch, only after C3 relocates its two files. **Do not apply it as is**: it writes to the repo root.
5. optional-quests. There is nothing to apply yet. Split the 34 role quests out first (C1/C2), then deliver the rest as a hash-pinned proposal file (C12).

For lane a's MSQ chain, the ew-base/apply-order.md order 1–30 still applies textually on HEAD.

## 5. OPEN (needs a live session or more research)

- Whether RPR/SGE unlock and the 奪魂者之證/賢者之證 grant work in the original client, including the job gauge and the job change.
- Role-quest QuestBattle 5048/5050/5054/5057/5058/5059: actors, NPC allies and win condition.
- Island Sanctuary: whether the client accepts the server-driven pouch and recipe state (MJIHudMode, workshop), node respawn, yields and tool gates.
- Variant dungeons (868 … 980): no content. Entry and the BNpcName bosses are entirely OPEN.
- Not run here: Codex's verify.py files (they spawn subprocesses), the dotnet build, tools/job_audit/check_enemy_names.py (there is no source generation in this lane), and any client test.
