# Review for Codex: 紅蓮 (Stormblood 4.x) main-story and duty deliveries (read-only)

Lane xrev-紅蓮-a. Reviewer wrote only this file. Scope: work/codex/sb-base main-story and duty deliveries (definitions, abilities 01-10, duties/cfc-*, per-quest C# route patches, 68089-route). jobs-systems and system-round2 are listed only for apply order; a sibling lane (xrev-紅蓮-b) exists.

HEAD at review: 7c7035c. Snapshot of work/codex/sb-base taken 2026-12-12 20:31 (folder was changing during the review: 52 -> 57 -> 56 patches). The 56 patches reviewed:
67989-battle/fortroute, 67989-receipt/fortproofroute, 68005-service/voyage, 68017-amount/supply68017route, 68017-pirate/pirateroute, 68030-receipt/rescuereceiptroute, 68030-rescue/rescueroute, 68040-hunt/hunt68040route, 68040-trade/handover68040route, 68060-service/plan, 68068-service/bliss, 68080-service/fort, 68089-replay/bridge, 68089-route/route, 68500-service/plan, 68610-service/route, 68680-service/burn, abilities/01..10, arrival-routes/riverarrival, definitions/definitions, double-patrol/twinpatrolroute, duties/cfc-{59,238,239,240,241,242,243,247,263,279,537,585,611}, encounter-routes/ambushroute, fourteen-talks/easternvisits, harbor-doma/harbordoma, hospitality/hospitality, jobs-systems/jobs-systems, multi-talk-late/southerntalk, multi-talk/easterntalk, object-routes/easternobject, post-five/tide, short-main-service/accord, system-round2/system, trade-routes/steppedelivery, village-rescue/villagerescue.

## What was run (and what was not)

- MEASURED `git apply --check` on each of the 56 patches from the repo root. Note: this checks against the main working tree, which the writer agent has dirtied. All 56 report OK. All 56 only add new files.
- MEASURED HEAD evidence: `git archive HEAD src data/original-client/proposals` was exported to a scratch folder outside the repo. Applied there in this order: the shared prerequisite chain (expansion-handoff duty-service, duty-talk-service, territory-dispatch, duty-turn-in, ew-base/70284-service/lunar, duty-reward-quality, duty-evidence/objective-win, duty-physical-entry, direct-start, flight-currents, hw-base/67153-service/walk), then the 68089 chain (arr-post five/three/pair, hw-base mog-dialogues x3, multi-talk-flags, multi-talk-rules x2, multi-talk-handoff/dispatch), then the SB C# patches. Every patch applied. Then `dotnet build src/Reimagined.Runs` with a private artifacts path:
  - With all 29 SB C# patches: **2 errors**. CS0102 `RunService` already contains `FortGroup` (FortRouteJourney.cs:5 from 67989-battle vs FortJourney.cs:31 from 68080-service), plus the follow-on CS8863.
  - Without the multi-talk chain: CS0103 `GroupDialogue` missing in TwoDutyRoute.cs:22 (68089-replay).
  - Recommended set (superseded 67989-battle, 68017-pirate, 68030-rescue, 68040-hunt removed; replacements and 68080 fort kept; both chains present): **0 errors, 0 warnings**.
  - The scratch HEAD export only covered C# and its prerequisites. Data patches were checked by parsing the patch text, not by applying them to the export.
- MEASURED: 25+ names, ids and values were spot-checked against the installed TC sheets (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd, read with tools/job_audit/local_excel.read_sheet; Level.exh sha256 3692c2d3…, BNpcName.exh sha256 3792f3ab…). An automated sweep of every name and id pair in the patch JSON was also run (see Evidence).
- NOT run: Codex verify.py / Probe.cs (they clone the repo and spawn dotnet), tools/job_audit/check_enemy_names.py (it does not scan proposals/ anyway), any test suite, the game or any server. No client behaviour is claimed.

## Global findings

| Check | Result |
|---|---|
| Applies to HEAD | All 56 OK (textual). C# compiles only with the undeclared chains, and not with both Fort patches (see C1, C2). |
| Default-off | definitions: 162/162 `"enabled": false`, 0 true. abilities 01-10: 0 enabled rows. Duty contracts: all `registered:false`. C# entry points take `bool enabled=false`. Data lands in `quests/proposals/` and `proposals/sb-duties/`. The loaders are non-recursive and nothing reads those folders (grep of src and work/original-client-run; ClientQuests reads playable.json; StoryQuests.cs:182 reads only its own top folder). SB quest ids overlap playable.json: 0. Exception: C5. |
| Files touched | New files only, under src/Reimagined.Runs/*.cs (29), data/original-client/quests/proposals/sb-definitions.json, data/original-client/proposals/sb-duties/{duties,contracts}/…, tools/sb-quest-observations/, tools/sb-jobs-systems/, tools/expansion-proposals/sb-native-system/. The prerequisite flight-currents.patch edits the existing ClientTravel.cs:16 (`class` to `partial class`). |
| Private or absolute paths | 12 duty patches embed `"source": "D:\\Download\\nj4h96\\scenes\\lgb\\ex2\\…"` (cfc-238 l.231, 239 l.152, 240 l.249, 241 l.197, 242 l.311, 243 l.179, 247 l.233, 263 l.209, 279 l.188, 537 l.302, 585 l.213, 611 l.243). No user names. |
| Network or process code | None in any added line (grep for Socket, HttpClient, TcpListener, Process.Start, subprocess, urllib, os.system, Popen, File.Write and Delete). |
| Tests in patch | None. Probe.cs, verify.py and Checks live only under work/codex. After applying, the C# has no callers and no in-repo test. |
| Base staleness | verified.json bases are spread over 15+ commits: 8d85276 is 457 commits behind HEAD, 1759dd9 290, e9b4c57 190, 3d40859 33, eee76df 27. |

## Correction list

Each item gives what is wrong, the evidence and a suggested fix. Severity: B = blocks integration, M = must fix before content can open, N = nit.

| # | Sev | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|---|
| C1 | B | sb-base/apply-order.md | It lists only 25 patches (definitions, abilities, duties, jobs-systems). It omits all 29 C# route patches and 68089-route. It also omits their prerequisite chains, which include an Endwalker patch (ew-base/70284-service/lunar.patch, needed by every service), hw-base/67153-service/walk.patch (WalkPlan, needed by 68060, 68500 and 68680) and a non-additive edit to ClientTravel.cs. Its base 8d85276 is 457 commits old. | The SB C# references `SceneActor`, `RouteKey`, `SceneVisit`, `OpeningVisit`, `SameRoute` (direct-start), `StoryDuty`, `PhysicalDuty`, `DutyTurnIn`, `TerritoryDispatch` and `WalkPlan`. None exists at HEAD (grep src). | Publish one ordered list that covers everything: shared chain, then each quest patch. Rebase the base to a recent HEAD. Mark which prerequisites come from other expansions. |
| C2 | B | Superseded folders 67989-battle, 68017-pirate, 68030-rescue, 68040-hunt | Each replacement STATUS says the old patch must not be applied ("整份取代 … 勿同時接入"), but the old folders still ship patches. If 67989-battle is applied with 68080-service, the build breaks. | Scratch build: CS0102 `FortGroup`, FortRouteJourney.cs:5 vs FortJourney.cs:31. It builds clean once the four are removed. | Delete the superseded patches or move them to an `obsolete/` folder, and say so in apply-order. If 67989-battle is kept, rename its nested record (for example `FortRouteGroup`). |
| C3 | B | 68089-replay/bridge.patch | It depends on GroupDialogue (expansion-handoff/multi-talk-handoff/dispatch.patch) and 9 more patches (arr-post five/three/pair, hw-base mog-dialogues, multi-talk-flags and multi-talk-rules). Its verified.json uses an `order` key while every other folder uses `patches`. | CS0103 at TwoDutyRoute.cs:22 without the chain. verified.json keys: base, registered, live, syntheticDuties, realPartyVerified, proof, result, order. | Use one schema (`patches`) everywhere and include the chain in the global apply order. |
| C4 | M | All 13 duty files: bosses | `bosses: []` in all 13 (238, 239, 240, 241, 242, 243, 247, 263, 279, 537, 585, 611, 59). Eight have only an INFERRED `bossNameLink` taken from an InstanceContent column whose alignment the file itself calls unproven ("BNpcBaseBoss holds a BNpcName id … INFERRED"). The five trials (239, 243, 263, 537, 59) have null. None has placement evidence: every file says "no encounter file for territory N: placement tier is observation only". The AGENTS rule needs BNpcName plus separate placement, BNpcBase and ModelChara evidence. | The inferred names exist verbatim in BNpcName (6074 羅蕾萊, 6155 胡鷹, 6205 強化格林瓦特, 6268 煉獄炎魔, 6039 芝諾斯・耶・加爾烏斯, 6910 直言不諱 赫羅德里克, 7672 霧龍, 7859 茱莉亞・庫奧・索拉努斯). Only the binding is unproven. | Keep the duties closed. For each final boss, add a BNpcName row, the placement (LGB BattleNpc instance or a sheet link that ties it to this territory), the BNpcBase and the ModelChara as separate evidence, the same way ARR duty-bosses.md does. For trials, find the boss from the trial's own layout and records. |
| C5 | M | 68089-replay TwoDutyStage, prerequisite multi-talk-handoff GroupDialogueConfirmed | Both call `store.Mutate(...)` before checking `enabled`. A disabled call still commits an operation receipt, persists the save (SaveStore.cs:93-111) and uses up the operation id, and it can throw from RequireOutsideRunOrField. Every other entry point checks `!enabled` before Mutate. | bridge.patch l.65-71 (`if (!enabled) return Refuse` is inside the lambda); dispatch.patch l.74-79. | Move the `enabled` check before `store.Mutate` (`if(!enabled) return Refuse(...)` outside the lambda). |
| C6 | M | definitions.patch: EObj stored as ENpc | The receivers of 68498 冒險邀請 (2009050 指定地點) and 68607 露兒的行蹤 (2009475 斗笠) are stored as `enpcBaseId` with evidence "client-sheet". These are EObjName rows. ENpcResident has no such rows. | ENpcResident rows 2009050 and 2009475 missing; EObjName 2009050 = 指定地點, 2009475 = 斗笠. | Store them as `eobjId` (or a receiver kind field) in receiver and in step 255 targetEobj. Make the generator branch on the 2xxxxxx id range. |
| C7 | M | definitions.patch completeness | 174 steps have type `unresolved`, in 102 of 162 quests. `kills: []` in every step of all 162 quests, yet ability 07-kill-binding has records for 22 quests (31 records). The two files disagree on whether kill targets exist. | Counter of step types: talk 254, unresolved 174, accept 162, report 162, interact-eobj 46. Kill records: 31, placements 0. | Fill `kills` from the same source as 07-kill-binding, or say explicitly that kills live only in 07. Keep unresolved steps closed. |
| C8 | M | 03-event-enemy and 07-kill-binding: id space and names | `bases` mixes id spaces. For 67987 and 67989 the values are Level.Object of type-9 Level rows (BNpcBase): Quest ENEMY0 7021907 to Level object 7553, and 7021908 to 8049. For 68490, ENEMY0 is the bare value 7447 (not a Level row). BNpcName also has rows at these numbers (8048 豐水毒蜥蜴, 8049 研究所黑豺, 7553 侵略者醫護兵, 7554 不滅隊大砲), so a name lookup can match by coincidence. No record carries a BNpcName binding, and all 31 have `enemyPlacements: []`. The C# route files (FortEnemy(Level,Base,Slot) etc.) carry no name. live-batch.md row 8 lists "[8048, 8049, 2007955]" as stage targets, mixing BNpcBase and EObj ids. | Level 7021908: type 9, object 8049, territory 612. 7021909: object 8048. 7021907: object 7553. 7005734: object 7554. Quest 68490 Column4 = 7447. | Add an `idSpace` field (level, bnpcBase, bnpcName). Resolve the displayed name from the BattleNpc LGB instance NameId for each Level row, using existing nj4h96 scene JSON and no rescan. Until then, mark names OPEN and never print BNpcName[base]. Fix the live-batch wording. |
| C9 | M | duties/cfc-59.patch | data/original-client/proposals/sb-duties/duties/cfc-59.json is identical to the ARR round2 data/original-client/duties/cfc-59.json, now being applied in the main tree (untracked there). The only new content is contracts/68025/59.json, which is OPEN with an empty clearSequence and whose objectives point at territory 674 rather than 292. | JSON equality check: identical (10724 chars). Quest 68025 INSTANCEDUNGEON0 = IC 20004 (CFC 59), INSTANCEDUNGEON1 = IC 20046 (CFC 243). | Drop the duplicate duty file and keep only the contract, which refers to the ARR file. Label it "declared parameter, not a clear source" the same way as 68089/242 and 68068/243. |
| C10 | N | Declared but not cleared contracts 68089/242, 68068/243, 68025/59 | They correctly mirror the native INSTANCEDUNGEON params, but their `cfc`/`territory` (1145, 674, 292) appear in none of their own objectives, so a loader could mistake them for clear contracts. | Quest 68089: IC 56 / 55 / 20045. Quest 68068: IC 20048 / 20046. All have `status: OPEN`, `clearSequence: []`. | Add `"role": "declared-only"`, or keep them in a separate folder from clear contracts. |
| C11 | N | 12 duty patches | Absolute private path in `source`. | Listed above. | Make it pack-relative (`nj4h96:scenes/lgb/ex2/...`) and keep the hash. |
| C12 | N | No tests in any patch | Probe.cs and verify.py stay in work/codex. The integrator gets dead code with no in-repo check. | numstat of all 56. | Ship one checker per group inside the patch (for example tests/…/SbRoutes.Checks, or a tools/sb-*/check_*.py that the integrator runs). |
| C13 | N | abilities/01-scene-order.patch l.6 | Docstring says "Validate a recorded observation against one HW native row". It is copied from HW. | Patch text. | Change it to SB. |
| C14 | N | STATUS prose names | STATUS files shorten or paraphrase TC names. 1020573 is called 守衛 (multi-talk-late/STATUS.md:10) but the sheet says 阿拉米格解放軍衛兵. 1024974 門衛 is 歸燕館門衛, 1020303 軍官 is 雙蛇黨軍官, 1020442 甲板員 is 百鬼夜行的甲板員. The data files themselves are verbatim. | ENpcResident col 0. | In prose, quote the full sheet name the first time each id appears. |
| C15 | N | 68060-intro STATUS | 2007893 is described as a side object. Its EObjName is empty, which is fine, but the prose should say "unnamed EObj". | EObjName 2007893 = "", 2007932 = 指定地點, 2007933 = 進入點. | Wording only. |

## Evidence: spot-checks against the installed TC sheets (all MEASURED)

Automated sweep of every name and id pair in the patch JSON: Quest 175/175 match, ENpcResident 505/507 (the 2 misses are C6), BNpcName 226/226, ContentFinderCondition 16/16, Level row position 470/470, reward Item names 334/334. Every CFC's territory and InstanceContent id appear in its CFC row.

| # | Kind | Id | Claimed | Sheet value | OK |
|---|---|---|---|---|---|
| 1 | Quest | 67982 | 跨越長城 | 跨越長城 | yes |
| 2 | Quest | 67989 | 擊破新型魔導兵器, gil 1883, items 18033/18035/18039/18046/5723, prev 67988 | all present in row | yes |
| 3 | Quest | 68060 | 決戰多瑪王城, gil 4583, prev 68059 | present | yes |
| 4 | Quest | 68089 | 紅蓮解放者, gil 7500, prev 68088; IC 56/55/20045 | present | yes |
| 5 | Quest | 68498 | 冒險邀請, prev 68089 | present | yes |
| 6 | Quest | 68095 / 68112 / 68728 | 武士之路 / 成為赤魔道士 / 自稱青魔道士的男子 | same | yes |
| 7 | AetherCurrent | 2818158 | quest 68089 | col0 = 68089 | yes |
| 8 | QuestBattle | 159 | quest 67989, limit 30, sync 62 | 67989, 30, 62 | yes |
| 9 | Level | 6829367 | 勞班 1020304 at 612 (-606.723,129.992,-506.928) | type 8, obj 1020304, terr 612, same xyz | yes |
| 10 | Level | 6870716 | 皮平 1021724 at 621 | type 8, obj 1021724, terr 621 | yes |
| 11 | Level | 7021908 / 7021909 | enemies of 67989 stage 1, base 8049 / 8048 | type 9, obj 8049 / 8048, terr 612 | yes (name OPEN, C8) |
| 12 | ENpc | 1020304 | 勞班 | 勞班 | yes |
| 13 | ENpc | 1020356 | 莉瑟 | 莉瑟 | yes |
| 14 | ENpc | 1021724 | 皮平 | 皮平 | yes |
| 15 | ENpc | 1021728 | 莉瑟 | 莉瑟 | yes |
| 16 | ENpc | 1020455 | 漢考克 | 漢考克 | yes |
| 17 | ENpc | 1020578 | 梅・娜格 | 梅・娜格 | yes |
| 18 | ENpc | 1020593 | 阿莉塞 | 阿莉塞 | yes |
| 19 | ENpc | 1020817 | 薩利夏 | 薩利夏 | yes |
| 20 | ENpc | 1024999 / 1025528 | 飛燕 | 飛燕 | yes |
| 21 | ENpc | 1025523 | 海盜眾的船夫 | 海盜眾的船夫 | yes |
| 22 | ENpc | 1020447 / 1020454 | 卡爾瓦蘭 | 卡爾瓦蘭 | yes |
| 23 | ENpc | 1020589 / 1020827 | 伐折羅 | 伐折羅 | yes |
| 24 | ENpc | 1020329 / 1023616 | 康拉德 / 不滅隊兵卒 | same | yes |
| 25 | ENpc | 1020573 | 守衛 (STATUS prose) | 阿拉米格解放軍衛兵 | no (C14) |
| 26 | ENpc | 2009050 / 2009475 | enpcBaseId 指定地點 / 斗笠 | not ENpc; EObjName rows | no (C6) |
| 27 | CFC | 238 / 239 / 240 / 241 | 漂流海域賽蓮海 / 神龍殲滅戰 / 試煉行路巴兒達木霸道 / 解放決戰多瑪王城; terr 1142 / 679 / 1143 / 1144; IC 52 / 20045 / 53 / 54 | match | yes |
| 28 | CFC | 242 / 243 / 247 / 263 | 巨砲要塞帝國白山堡 / 須佐之男殲滅戰 / 紅蓮決戰阿拉米格 / 吉祥天女殲滅戰 | match | yes |
| 29 | CFC | 279 / 537 / 585 / 611 / 59 | 沉沒神殿斯卡拉遺跡 / 月讀殲滅戰 / 死亡大地終末焦土 / 國境防線基姆利特暗區 / 真 伊弗利特殲滅戰 | match | yes |
| 30 | BNpcName | 6074, 6155, 6205, 6268, 6039, 6910, 7672, 7859 | inferred final-boss names (C4) | verbatim match | name yes, binding INFERRED |
| 31 | BNpcName | 7447 / 7450 | (68490 ENEMY0/1 bare values) | 古老水牛 / 瓦爾利螯陸蟹 | id space OPEN (C8) |

Overall evidence quality is high for sheet-derived fields (names, ids, prerequisites, gil, items, Level placements). It is weak for boss binding, enemy display names and anything about scene order or success events, which the STATUS files themselves label INFERRED.

## Recommended apply order (single list; every step needs `git apply --check` on the then-current HEAD)

0. Before anything: Codex fixes C1 to C3 (one ordered list, superseded patches removed, a single `patches` schema) and C5. Normalise the C11 paths.
1. definitions/definitions.patch (inert proposal; nothing reads quests/proposals/). Fix C6 first, or accept and note it.
2. abilities/01-scene-order, then 02 to 10 (inert tools/sb-quest-observations, all rows disabled). Then 68089-route/route.patch (same folder, inert).
3. duties: cfc-238, 240, 241, 242, 247, 279, 585, 611 (4-player). Then 239, 243, 263, 537 (8-player trials). Leave out the cfc-59 duty file and keep only its contract (C9). All are inert under proposals/sb-duties, and the bosses stay closed (C4).
4. Shared C# chain, then one Reimagined.Runs build: duty-service, duty-talk-service, territory-dispatch, duty-turn-in, ew-base/70284-service/lunar, duty-reward-quality, duty-evidence/objective-win, duty-physical-entry, direct-start, flight-currents (touches ClientTravel.cs), hw-base/67153-service/walk.
5. SB quest routes (dead code until called with enabled:true): 67989-receipt, 68005-service, 68017-amount, 68030-receipt, 68040-trade, 68060-service, 68068-service, 68080-service, 68500-service, 68610-service, 68680-service, arrival-routes, double-patrol, encounter-routes, fourteen-talks, harbor-doma, hospitality, multi-talk, multi-talk-late, object-routes, post-five, short-main-service, trade-routes, village-rescue. Build.
6. 68089 chain: arr-post five, three, pair; hw-base mog-dialogues independent, mog, counters; multi-talk-flags; multi-talk-rules talk, counters; multi-talk-handoff dispatch; then 68089-replay/bridge (after the C5 fix). Build.
7. jobs-systems, system-round2 (inert tools; reviewed by the sibling lane).
8. Never apply: 67989-battle, 68017-pirate, 68030-rescue, 68040-hunt.

After each group: confirm `git status` shows only the listed files, the ClientQuests and playable counts are unchanged, and nothing under work/original-client-run changed. For groups 4 to 6, build Reimagined.Runs and port the matching Probe.cs as an in-repo check (C12).

## Questions only a live session can answer

- Which of the 13 CFC final-boss actors appear in the real instance, and does their death raise the 5010000 result that each contract assumes?
- The displayed names of the 67987, 67989 and 68490 quest enemies (Level 7021907/7021908/7021909/7005734, bare 7447/7450).
- The scene order and success events INFERRED in each STATUS: the 68089 scenes 16/45/57, the 68060 waits and the 68610 landing, among others.
- Whether the client accepts the SB 8-player trials with recruited NPC fill.

## Top open item

No SB duty has a boss bound to BNpcName with placement evidence (13/13 `bosses: []`), so none can open. Integration is also blocked until apply-order.md covers the 29 C# patches with their prerequisite chains and drops the four superseded patches.
