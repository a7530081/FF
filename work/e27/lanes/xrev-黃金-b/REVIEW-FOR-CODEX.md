# Review of Codex 黃金 (Dawntrail, 7.0-7.3) deliveries - lane xrev-黃金-b (read-only)

Scope assumed for this lane (b): job and role quests, systems, and everything else that is not per-quest MSQ service work.
Reviewed: `work/codex/dt-base/{jobs-systems, system-round2, optional-quests, abilities, routes/new-jobs.json, routes/job-quests.json, routes/systems.json, duty-results}` plus the cross-expansion `work/codex/expansion-handoff/job-battle-steps` (it carries the VPR/PCT battle stages).
Not reviewed in depth here: the 21 per-quest MSQ service patches (70430-service ... trade-routes) and `definitions/definitions.patch`. I only ran the textual apply checks and listed their target files (see section 1). I assume lane `xrev-黃金-a` covers them. No sibling document confirms that split.

Main HEAD at review: b0fb1bd. Nothing in the repo was written except this file. Nothing was built, run, or connected. No client behaviour is claimed anywhere below.
Sheet reads used the project reader `tools/store/exdio.py` (read-only TC named_tables export) from a scratch script outside the repo.
Labels: **MEASURED** = sheet row/column or file:line read by me. **INFERRED** = deduced from code or data shape. **OPEN** = needs evidence or a live session.

## 1. Mechanical checks (whole dt-base set + job-battle-steps)

- MEASURED: all 46 `work/codex/dt-base/*/*.patch` files and `expansion-handoff/job-battle-steps/job-battle.patch` pass `git apply --check` against the working tree. They also pass `git apply --check --cached` (index = HEAD b0fb1bd): 0 failures.
- MEASURED: no two patches target the same path (collected `--numstat` targets, no duplicates). Every patch only adds new files (0 deletions). Target roots:
  - `data/original-client/proposals/dt-duties/{duties,result-contracts}` (28 files)
  - `data/original-client/quests/proposals/dt-definitions.json`
  - `tools/dt-quest-observations` (11)
  - `tools/dt-jobs-systems` (3)
  - `tools/expansion-proposals/dt-native-system` (2)
  - `tools/quest-duty-return` (2)
  - `src/Reimagined.Runs/*.cs` (19 new C# files from MSQ service patches: lane a)
  - root `proposals/job-battle-steps` (job-battle.patch)
- MEASURED (grep of added lines): no subprocess, socket, urllib, Popen or Process.Start code in any patch.
  The rebuild scripts outside the patches do spawn processes:
  - `optional-quests/verify.py:93` runs `work/engine_route/dotnet/dotnet.exe`.
  - `job-battle-steps/verify.py:9,14,61,67` uses subprocess, `git archive` and dotnet.
  - `70430-current`, `70445-service` and `70907-return` verify.py also spawn processes.
  Do not run them from review lanes.
- Default-off / inert:
  - MEASURED: grep of `src/` and `work/original-client-run/*.py` finds no reader of `dt-jobs-systems`, `expansion-proposals`, `dt-quest-observations`, `dt-duties`, `job-battle-steps` or any `proposals` folder.
  - MEASURED: `DutyQuestResults` (src/Reimagined.Runs/DutyQuestResults.cs:14 enumerates a contract directory) has no caller in src.
  - MEASURED: StoryQuests.cs:182 globs only `<msq>/quests/*.json`. ClientQuests loads the `quests` array of playable.json (ClientQuests.cs:177). INFERRED from this: `quests/proposals/dt-definitions.json` is not loaded.
  - MEASURED: every row in jobs.json, systems.json, the 10 observation JSONs and native.json has `enabled:false`, or the rule defaults to `enabled=False`. All 14 result contracts are `registered:false`.
  - Exception: the 19 new `src/Reimagined.Runs/*.cs` files are compiled automatically by the SDK project. They are inert only if nothing calls them (lane a should verify this).
- MEASURED: private absolute path. Each of the 14 duty patches embeds one `"source": "D:\\Download\\nj4h96\\scenes\\lgb\\ex5\\..."` (e.g. cfc-826.patch:366). No other absolute or user paths were found in the scope patches.
- Tests: none of the scope patches ships a test or checker in the repo tree. Checks live only in `work/codex/**/verify.py` and `Probe.cs`.

## 2. Evidence spot-check (names and ids against the local TC sheets)

172 comparisons of values written by Codex, all verbatim matches unless noted:

| What | Sheet / column | Codex file | Checked | Result |
|---|---|---|---:|---|
| VPR/PCT chain names 70384-70395 | Quest col0 | routes/new-jobs.json, jobs.json | 12 | 12 OK |
| Chain levels 80/80/83/85/88/90 and previous quest | Quest col4 / col9 | jobs.json | 5 rows sampled (70384, 70386, 70389, 70391, 70395) | OK (e.g. 70386 lv83 prev 70385; 70395 lv90 prev 70394) |
| Issuer/receiver NPC names (e.g. 1046333 煩惱的裁縫師, 1046337 克蘇夸) | ENpcResident col0 | routes/new-jobs.json | 17 | OK |
| Starting level 80 | ClassJob 41/42 col45 | jobs.json `startingLevel` | 2 | OK |
| Crystal 41456 毒蛇劍士之證, 41455 繪靈法師之證 (ItemUICategory 62 靈魂水晶); rewards 43537/41808, 43538/41809 | Item col9, col15 | jobs.json | 6 | OK |
| 13 MKDSupportJob rows: name, maximum (col5), (rank, action) pairs (cols 7-16) | MKDSupportJob | system-round2 native.json | 39 | OK |
| 47 phantom action names (e.g. 41588 防護, 41591 起誓, 41650 魔急救) | Action col0 | native.json | 47 | OK |
| CFC 1010 滅 黑暗之雲激鬥戰 / terr 1241; CFC 1018 蜃景幻界新月島 南征之章 / terr 1252 | ContentFinderCondition col43 / col1 | routes/systems.json, jobs-systems systems.json | 4 | OK |
| 14 duty names and territories (824-1061) | CFC col43 / col1 | duty-results duties/*.json `duty.tcName` / `territoryType` | 28 | OK |
| Job battle CFC 925/1002/1000/966, content 5072/5079/5077/5074, NPC 1046344/1046388 克蘇夸, 1049796/1049807 咕波波 | CFC col1/3/43, ENpcResident col0 | job-battle-steps evidence.json | 12 | OK |

- Enemy names in the duty patches: MEASURED, 414 `bnpcNameId`/`tcName` pairs compared. 364 match BNpcName col0 verbatim. The other 50 are id 108, whose sheet name is empty, recorded as `tcName:null`. No real mismatch.
- **No boss is bound**: in all 14 duties `bosses:[]`, `monsterGroups:[]` and `instanceContent.bossNameLink.bnpcNameId:null`. The names exist only in `observedOnlyNames` (AkuTrack observation tier). See correction C1.

## 3. Correction list (most important first)

| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| C1 | duty-results, all 14 CFC | No final boss is bound to a BNpcName with placement evidence. Every `bosses` and `monsterGroups` list is empty and `bossNameLink` is null. The README still says each stage was replayed with a "test boss" (測試首領). AGENTS.md requires a BNpcName binding plus placement evidence kept separate from BNpcBase/ModelChara. | MEASURED, duties/*.json inside each cfc-N.patch. Example cfc-1030: `bossNameLink {bnpcNameId:null}`, `observedOnlyNames` 6. Note `instanceContent.inferenceNote` says "BNpcBaseBoss holds a BNpcName id (INFERRED)" but the value is never used. | For each duty, take the final-boss candidate from `observedOnlyNames`. Cross-check it against InstanceContent's boss column (still INFERRED) and the LGB placement. Write `bosses:[{bnpcNameId, tcName, bnpcBase, placement, tier}]` with separate evidence fields. Keep the duty closed and the boss OPEN where any of these is missing. Run `tools/job_audit/check_enemy_names.py`. |
| C2 | duty-results cfc-826, 831, 832, 984, 1030, 1061 | `"entrance": {"marker": null}`. The formal loader calls `mk.TryGetProperty` on a null element, which throws InvalidOperationException once the file is listed in a duty index. Codex's own expansion-handoff README reports "原檔被正式副本載入器拒絕 6" for 黃金, but the dt-base patches still carry the null. | MEASURED, src/Reimagined.Runs/ClientDuties.cs:43; grep `"marker": null` in those 6 patches. | Regenerate these 6 patches without the key, or with no `entrance.marker` key, as the expansion-handoff projection does. Do not leave the fix to an index-time projection step. |
| C3 | abilities 03-event-enemy, 07-kill-binding | Kill targets are BNpcBase ids (17687-17705, 18476, 18477, 18915; 17 records in 14 quests) with `enemyPlacements: []`. There is no BNpcName and no placement, so the rule (observation.py) can never match. That fails closed but gives nothing usable. | MEASURED: BNpcName has max row 14300 (14301 rows); BNpcBase 17687 exists (BNpcBase max 19200). kill-binding.json in the patch. | Resolve each kill target to a BNpcName through the quest's Level/LGB BNpc placement (type, territory 1187-1192). Record name and placement as separate evidence. Leave the record OPEN rather than shipping base-only rows. Rename the field from `bases` to `bnpcBase` to make the tier explicit. |
| C4 | abilities 04-quest-battle | All 5 records carry `territories: []`. The rule requires `event.territory in r['territories']`, so it never matches. The sheet does give the territory. | MEASURED: CFC 828 → terr 1210, content 5068 (70419); 982 → 1212/5069 (70444); 983 → 1211/5070 (70438); 998 → 1213/5075 (70478); 1009 → 1244/5081 (70785). Owning quests found through Quest script params cols 50-149. | Fill `territories` from ContentFinderCondition col1 through the CFC that carries the same content id (col3), and cite the CFC row. |
| C5 | Role quests (職能任務：黃金之章), 35 quests | No role or job treatment at all. All 35 sit in optional-quests as group `other`. The 6 role-quest battles have no entry or result binding. `job-battle-steps` covers only the 4 VPR/PCT stages. | MEASURED: JournalGenre 225-230. Quest 70353-70383 and 70724-70727. ClassJobCategory (Quest col3; label INFERRED, consistent with HW 67116 → 142): 186 防護 ×6, 187 治療 ×6, 188 近戰 ×6, 189 遠程物理 ×6, 190 遠程魔法 ×6, 142 ×5. Battles: 70359 → content 5080 / CFC 1003 / terr 1214; 70365 → 5071/994/1215; 70371 → 5073/997/1216; 70377 → 5076/999/1217; 70383 → 5078/1001/1218; 70727 → 5082/1016/1246. Grep of dt-base for those content ids: 0 hits. | Add a `role` group to quest-status.json keyed by JournalGenre and Quest col3, and carry `requirements.categoryId` through to the candidate book. Extend job-battle-steps with the 6 role battles using the same QUESTBATTLE/INSTANCEDUNGEON script evidence method. Keep them disabled. |
| C6 | DoH/DoL quest lines (五金店, 筆記工坊, 鮮榨果藝, 奇珍異寶, 隨心釣) | 35 quests are grouped `other` with no class gate. | MEASURED: JournalGenre 208-212. Quest col3 = 151, 152, 153, 154, 155 (7 quests each). | Group as `doh-dol` with the category. Note that 40 GetCustomTodoWork indices (e.g. 70505) are already OPEN in expansion-handoff/optional-objective-args STATUS. |
| C7 | routes/systems.json, jobs-systems systems.json | The system scope is only ContentType 37 and 38 (details.py `{5:(37,38)}`). Many DT systems through 7.3 are not inventoried. 新月島 also lacks its unlock quest. | MEASURED: DT CFCs by ContentType: 大型任務 18 (阿卡狄亞 rows 985-992 and 1019+, 朱諾：第一巡行 1015), 尋寶 2 (993, 1060), 絕殲滅戰 1 (1006), 討伐殲滅戰 incl. 幻 青龍征魂戰 1042. BeastTribe rows 18 佩魯佩魯族：圖拉爾旅行公司 and 19 輝鱗族：恆彩農園, plus 56 日常任務 quests. Genres 幻影武器 (5), 希爾迪布蘭德歸來：黃金之章 (3), 瓦納·迪爾的回響 (8), 5 quests with empty genre (70539-70544). CFC 1018 col13=1, col14=70847 不中用的使魔 (unlock quest). | Extend the inventory to these rows as OPEN candidates, each citing its sheet rows. Add `unlockQuest:70847` to the 新月島 key and require it in `system_observation`. Mark 宇宙探索 OPEN if no sheet row is found (not searched by me). |
| C8 | system-round2 輔助自由人 (MKDSupportJob row 0) | Rule returns None because maximum = 0, while row 0 lists actions at rank 5 (41650 魔急救) and 10 (41651 魔尋寶). Codex already keeps this OPEN, which is correct. | MEASURED: MKDSupportJob row 0 col5 = 0, cols 7-10 = 5, 41650, 10, 41651. | Keep it OPEN. Research the Freelancer rank source (other MKD* sheets, web) before adapting. Also record that rank and EXP sources are unverified, as the README states. |
| C9 | apply-order.md (dt-base) | Lists 26 patches. It omits system-round2/system.patch (present as item 27 in expansion-handoff/verification.json `order`), all 21 per-quest service patches, and job-battle.patch. Bases also differ: apply-order 2020f60, optional-quests ce3589b, system-round2 c27aeb1, job-battle 870d82a. | MEASURED (files above). | Publish one DT order file covering every patch, with a single rebase-verified base. |
| C10 | Packaging | Targets are spread over five roots. The root-level `proposals/` used by job-battle.patch is a new top-level directory. No register.json exists. No test ships with any patch. | MEASURED (numstat). | Move to one DT proposal root (e.g. `data/original-client/proposals/dt/...` plus `tools/expansion-proposals/dt-*`). Add a small register.json for the integrator. Ship the rule tests (the synthetic cases from verify.py) as a test file inside the patch. |
| C11 | Absolute paths | 14 duty patches each embed `D:\Download\nj4h96\...` as `source`. | MEASURED (e.g. cfc-826.patch:366). | Store the path relative to the pack (e.g. `nj4h96:scenes/lgb/ex5/...`) plus the hash. |
| C12 (nit) | Copied leftovers | `tools/dt-jobs-systems/rules.py` carries the Stormblood `dive` branch (quest 68020 遨遊大海！, HowTo 238), which is unused in DT. `tools/dt-quest-observations/observation.py` docstring says "one HW native row". | MEASURED: Quest 68020 col0/col2 = 遨遊大海！ / 2. | Drop the dive branch from DT output and fix the docstring. |
| C13 (nit) | optional-quests | No patch, and `confirmed-through-730.json` has 0 quests. This is honest, but nothing in the set is deliverable yet. 57 quests have no prerequisite chain; 3 have a 7.1 lower bound. | MEASURED: verified.json `release`. | Export the candidate book as a disabled patch only after C5/C6 grouping. Keep first-release versions OPEN. |

## 4. Apply-order recommendation (lane b scope)

All items are inert by default (see section 1). Order only matters for review clarity and build isolation.

1. `jobs-systems/jobs-systems.patch` (pure data plus a 9-line rule). Safe as is. Fixing C12 and adding the unlock key from C7 first is optional.
2. `system-round2/system.patch` (phantom-job palette, MEASURED-clean data).
3. `expansion-handoff/job-battle-steps/job-battle.patch`. Prefer to move it out of the root `proposals/` first (C10). It needs the combined definitions catalog to contain all 47 bound quests, because `protect()` raises "incomplete source definitions" otherwise.
4. `abilities/01`, `02`, `05`, `06`, `09`, `10` (observation data, enabled:false).
5. HOLD `abilities/03`, `07` (C3) and `04` (C4) until they are regenerated. They are harmless, but their data is unusable as delivered.
6. HOLD all 14 `duty-results/cfc-*.patch` until C1 (boss binding) and C2 (null entrance marker on 6) are regenerated. Apply only before a DT duty index exists, never into it.
7. Do not apply `optional-quests` (no patch) until the C5/C6 grouping is done.
8. `definitions.patch` and the 21 MSQ service patches: follow lane a's review.

Run before each group (not run by me):
- `git apply --check --cached` on the then-current HEAD.
- JSON parse of each new file.
- Confirm that no file under work/original-client-run changes.
- For any C# group, build Reimagined.Runs with a private artifacts path.
- `tools/job_audit/check_enemy_names.py` after the duty data is regenerated.

## 5. What I ran / could not run

Ran:
- `git apply --check` and `--check --cached` on 47 patches.
- `git apply --numstat`.
- grep scans of the patches, src, work/original-client-run and the codex verify scripts.
- Scratch-only Python (work/original-client-study venv, `-I -B -X utf8`) reading the sheets Quest, JournalGenre, ClassJob, ClassJobCategory, Item, ItemUICategory, ENpcResident, BNpcName, BNpcBase, Action, MKDSupportJob, ContentFinderCondition, ContentType, TerritoryType, PlaceName and BeastTribe.

Not run:
- Any Codex verify.py, build or dotnet.
- check_enemy_names.py.
- Any client or server. Port checks were not needed.

OPEN, only a live session can answer:
- Whether VPR/PCT battle entry, victory, withdraw and retry callbacks fire as `job-battle-steps` assumes.
- Phantom-job rank and EXP delivery and palette display in the 新月島 HUD.
- Duty boss displayed names in the client.
- Whether role-quest battles share the same DIRECTOR_RESULT family as the VPR/PCT stages.
