# Review for Codex: 蒼天 (Heavensward 3.x) main-story and duty deliveries (read-only)

Lane: xrev-蒼天-a. Reviewer wrote only this file.

**Scope.** `work/codex/hw-base/`, snapshot at 2026-12-12 20:37: 69 patch files (temporary `tmp*` folders excluded). Codex added 6 of them while this review was running: 67175-receipt, northern-receipts, 67201-travel, 67532-inquiry, command-room and meetings. The review also covers the 15 patches outside hw-base that the HW service layer lists in its `*/verified.json` `patches`: ARR `round2-duties/result-rule`, 13 `expansion-handoff/*` and `ew-base/70284-service/lunar`. Outside hw-base I searched only these declared dependencies. Main-story and duty content were reviewed in depth. Side, relic, job and optional-objective patches are only listed in the table.

**HEAD.** `ba05409`; the first pass was at `3bb77e9`. `git diff 3bb77e9 ba05409 -- src data/original-client/quests data/original-client/duties` is empty, so the build and sheet results from the first pass still hold. On `ba05409` I re-ran `git apply --check` for every patch. Nothing was built in the repo, no game, server or listener was started, and nothing outside this folder was written. Everything below concerns code and data. Nothing here is a claim about client behaviour.

## How I checked (everything here was run)
- From the repo root: `git apply --check`, `--numstat` and `--summary` for every patch, plus a `new file`/`diff --git` count per patch.
- Scratch copy outside the repo built from `git archive HEAD src data/original-client/{quests,duties}`. I applied ARR result-rule, the 14 other dependency patches and 63 HW patches (everything except 01, applied separately, and the 4 newest). Then I built `src/Reimagined.Runs/Reimagined.Runs.csproj` with work/engine_route/dotnet (`-m:1`, private `--artifacts-path`): **0 errors**.
- Second scratch copy: HEAD plus the then-61 HW patches only, with no dependencies. **262 errors in 20 files.**
- Sheets: `tools/job_audit/local_excel.read_sheet` on `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, read-only. Sheets used: Quest, ENpcResident, EObjName, BNpcName, BNpcBase, ContentFinderCondition, InstanceContent, TerritoryType, Level, QuestBattle. The scripts stayed in scratch.

## 1. Results across the whole set

| Check | Result | Label |
|---|---|---|
| `git apply --check` on `ba05409` | **68/69 HW patches OK.** The one failure is `01-definitions.patch`, because `data/original-client/quests/proposals/hw-300-definitions.json` is already untracked in the working tree; that file is byte-identical to the patch output apart from CRLF. Dependencies: 14/15 OK. The failure is ARR `result-rule.patch`, because the untracked `src/Reimagined.Runs/DutyQuestResults.cs` is identical to its output. | MEASURED |
| Create-only | All 69 HW patches only create files (one `new file` per `diff --git`). Dependencies: 14 are create-only. **`expansion-handoff/flight-currents` modifies the tracked `src/Reimagined.Runs/ClientTravel.cs`** (`public sealed class TravelCatalog` becomes `public sealed partial class TravelCatalog`, 1 line). Only 67153-service lists it. | MEASURED |
| Path collisions | The only HW target already present is hw-300-definitions.json (above). HW duties go to the new `data/original-client/proposals/hw-duties/`. `cfc-60.json` exists both there and in ARR `data/original-client/duties/` (untracked in the working tree). The two copies differ only in `questSources`. | MEASURED |
| Inert data | All 14 result contracts have `registered:false`. All 10 `tools/hw-quest-observations/*.json` layers have 0 rows with `enabled:true`. `ClientDuties.cs:27` reads only `duties/index.json`. `StoryQuests.cs:182` reads `<msq>/quests/*.json` without recursion. A grep of the working tree (`src`, `tools`, `work/original-client-run/*.py`, `work/e26/tools`) found no reader of `quests/proposals` or `proposals/hw-duties`. | MEASURED (grep); INFERRED that no other reader exists |
| Default-off C# | 95 public methods in the added `.cs` files: **61** take `bool enabled=false` and refuse when `!enabled`; **10** forward `enabled` to a gated helper (Crystal, Star, Valley×4, Wall, Mog `Endpoint`, OptionalQuestEffects×2); **22** are `Attach*` setters that only store a host-provided `Func` and change no save state; **2** are ungated pure predicates in RelicFirstStep (`Category107`, `CanShowTrade`, out of scope). Nothing in HEAD calls any of them. | MEASURED (regex audit plus reading the 10 forwarders) |
| Network / process code | None in added lines. 19 helper `.py` files under hw-base call git/dotnet through subprocess, always inside temporary clones or `git init` temp dirs. No network. | MEASURED (grep) |
| Absolute / private paths | 13 of the 14 HW duty JSON files embed `"source": "D:\\Download\\nj4h96\\scenes\\lgb\\ex1\\..."`, for example cfc-38.json l.350. cfc-60 does not. | MEASURED |
| Line endings | Every HW patch is CRLF throughout. `core.autocrlf=true`, so commits normalise, but the files on disk differ from the LF copy already in the tree. | MEASURED |
| Tests shipped | None. `Probe.cs`, `*.cs.in` and `verify.py` stay under work/codex. | MEASURED |

## 2. Evidence spot-check against local TC sheets (about 1,800 values)

| What | Checked | Result |
|---|---:|---|
| Quest names (Quest col0), MSQ 67116-67205 and 67692-67895 | 138 | 0 mismatches |
| `requirements.previous` ids present in the Quest row; the previous-quest column is Column1462, found from 67116→65964 希望的燈火 | 141 | 0 missing |
| Issuer ENpc id present in its Quest row | 138 | 0 missing |
| ENpc names (ENpcResident col0): issuer, receiver, step targets | 837 refs | 10 refs fail, from 5 unique EObj ids (C7). Names are correct per EObjName |
| CFC name = duty `tcName` = manifest name | 14 | 0 |
| CFC→TerritoryType (Column53), CFC→InstanceContent (Column54), TerritoryType bg name | 42 | 0 |
| Quest `INSTANCEDUNGEONn` argument = the duty's InstanceContent row (67152→20031, 67153→37, 67170→39, 67176→34, 67183→20033, 67196→31, 67205→38 and 20035, 67768→43, 67780→44, 67781→20039, 67878→46, 67881→20005, 67890→48) | 15 | 0 |
| observedOnlyNames BNpcName id→name | 367 | 0 (cfc-88 has id 108 with `tcName:null`, see C13) |
| Service-code `new(npc, LevelRow, territory)` tuples: the Level row holds both the npc and the territory | 388 matched by regex | 384 hold. The other 4 are false matches: result codes 5020000 in SummitJourney and WallJourney |
| Finale.cs `Intruders`: Level 5872412/13/15/16/17/19 are territory 402, with Object = BNpcBase 5039/5039/4363/4397/4397/4398 | 6 | 0 |
| 67205 Quest Column1389 = 10000; STATUS says 10000 Gil per route (67204 = 705, 67692 = 745) | 1 | value MEASURED; reading Column1389 as GilReward is INFERRED |
| BNpcBase rows cited by kill-binding, event-enemy and Finale exist | 8 sampled | 0 |
| QuestBattle rows for `QUESTBATTLE0` args 104-112 and 150 | 10 | 0. 5001/5003/5004 are not QuestBattle rows, see C4 |

Examples: 67116 前往伊修加爾德 (1010925 阿爾菲諾 → 1012313 奧爾什方), 67152 武神降臨, 67153 翻越靈峰, 67183 魔大陸的鑰匙, 67205 蒼天伊修加爾德, 67692 蒼天之未來, 67768 星海的呼喚, 67881 呼喚土神之聲, 67895 命運的止境 (67982 跨越長城 requires it); CFC 86 真 羅波那殲滅戰, 38 蒼天聖戰 魔科學研究所, 90 圓桌騎士殲滅戰, 219 堅牢鐵壁巴埃薩長城.

**Verdict.** Names and ids are very good: I found nothing invented. The weak part is binding: bosses, enemy placements, entrances and kill targets.

## 3. Correction list (most important first)

| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| C1 | All 14 duties (`03-duty-results/cfc-*.patch`) | Every duty has `"bosses": []` and `counts.bosses:0`. No final boss is bound to a BNpcName, so the AGENTS.md BNpcName/placement rule is unmet. The README's 14/14 result replays rely on a synthetic boss. | cfc-38.json l.3693; README "合成首領僅用來進入 Cleared" | Fill the boss candidates as C2/C3 describe, tier INFERRED, and keep placement OPEN. |
| C2 | Eight dungeons already carry an unused boss link | InstanceContent Column38 holds a BNpcName that also appears among each duty's observed in-territory names. Codex's own `instanceContent.bossNameLink` records it, but `bosses` stays empty. I read Column38 directly: IC31→3930 永世珍本, 34→3642 聖騎士沙里貝爾, 37→3798 刁曼, 38→3823 至尊無影, 39→3458 尼德霍格, 44 (cfc-171)→4954 赫拉斯瓦爾格, 46 (cfc-182)→5272 晴天霹靂 托佐爾・法托特爾, 48 (cfc-219)→5564 鐵面公卿 伊爾伯德. | MEASURED: values and names verbatim. INFERRED: that the column means "final boss" (Codex's own note) | Promote each to a final-boss candidate with BNpcName, observed BNpcBase set and tier recorded separately. Placement stays OPEN until an encounter or LGB anchor exists, because the observation clusters are "wander positions, not spawn anchors". |
| C3 | Trials 86/88/90/169/60 and dungeon 141 | Column38 is 0 for IC 43, 20005, 20031, 20033, 20035 and 20039 (read directly). The quest TODO plus the observed names point to one candidate each: 86 討伐蠻神羅波那 → 3660 羅波那; 88 討伐蠻神俾斯麥 → 3649 俾斯麥 (3657 俾斯麥的核心 also observed); 169 完成尼德霍格征龍戰 → 3458 尼德霍格; 60 → 1801 泰坦. For 90 (討伐蠻神圓桌騎士) the observed names include 3632 騎神托爾丹 and 13 聖騎士 rows, so the terminal actor is ambiguous. For 141, 4811 卡爾克, 4812 布莉娜 and 4813 卡爾克布莉娜 are observed, and the final boss is unproven. | MEASURED (full observedOnlyNames lists, TODO text) | Bind 86, 88, 169 and 60 as INFERRED from TODO plus observation. Keep 90 and 141 OPEN with a research note (Gamer Escape / Garland, see docs/research-sources.md). Never choose by observation row count. |
| C4 | `03-abilities/04-quest-battle.patch` | 67775, 67885 and 67894 carry `content` 5001/5003/5004 with `territories: []`, and `quest-status.json` lists them under `questBattles`. No QuestBattle rows exist for these ids. The same ids are InstanceContent rows, referenced by CFC 167 四國聯合軍演 (Column53 = 533), CFC 194 糾纏不清的宿命 (592) and CFC 222 加爾提諾平原遭遇戰 (633). IC Column38 gives 4739 勞班 (5001), 3818 雷古拉・范・休著斯 (5003) and 0 (5004). They are missing from the 14-duty set. | MEASURED (Quest QUESTBATTLE0 args, CFC Column53/54, IC Column38). I did not identify the CFC content-type column | Fill the territories from CFC Column53. Decide from the sheets whether these run through the duty path or the quest-battle path, then add result-contract candidates. Boss tier stays INFERRED. |
| C5 | Kill layers (`07-kill-binding`, `03-event-enemy`) | All 28 records carry only BNpcBase `bases`, `enemyPlacements: []` (28/28) and no BNpcName. Every definition step has `kills: []`, and 139 steps are `unresolved`. | MEASURED (counts) | Add `bnpcNameId` and `tcName` per record (from the Quest script's enemy args or Level rows), keeping `bases` as a separate field. Mark the empty `enemyPlacements` as OPEN. |
| C6 | Apply order and dependencies | `apply-order.md` lists 27 layers and omits **42** of the 69 current HW patches (every `*-service`, `*-receipt(s)`, arrival-*, *-talks, *-routes, mog-*, multi-talk*, *-returns, *-trades, patrol-search, quest-unlocks, relic-*, two-step-*, optional-*, 67201-travel, 67532-inquiry, command-room, meetings). The C# patches need 13 expansion-handoff patches plus **ew-base/70284-service/lunar.patch (Endwalker)**: `AfterContactRecord<R>`, used by Finale, Crystal and Wall, is defined only in `LunarRoute.cs:16`. With only HEAD + HW the build fails with 262 errors. | MEASURED | Put the whole dependency chain in apply-order.md. Move `AfterContactRecord` (and any other shared helper) from the EW lane into a common expansion-handoff patch, so HW does not depend on Endwalker. State that flight-currents edits ClientTravel.cs. |
| C7 | Definitions (`hw-300`, `hw-post`) | Five EObj ids appear in the `report` step's `targetEnpc` under `enpcBaseId`, each also counted once more: 2005489, 2006423, 2005465 and 2006610 (指定地點) and 2006364 (亞拉戈傳送裝置), in 67146/67151/67204/67695/67202. Each is already correct in `targetEobj`. | MEASURED | Remove the duplicate `targetEnpc` entry, or mark the receiver as kind EObj. |
| C8 | Duty JSON source paths | 13 of 14 duty JSON files embed `D:\\Download\\nj4h96\\...`, a private local path. | MEASURED | Make it relative to the pack (`nj4h96:scenes/lgb/...`), as the ARR review asked. |
| C9 | Entrances, all 14 duties | `entrance.marker` is "EObj 2000182 (None)", tier INFERRED (EObjName 2000182 is empty), with `nearestPopRange:null`. | MEASURED | Keep the duties closed. Take the value from a live arrival measurement. Do not move the marker to a nearby shortcut. |
| C10 | `DutyQuestResults.cs:29` `contracts.Add(cfc, ...)` | The registry is keyed by CFC alone, so HW cfc-60 (67881, seq [8]) and ARR cfc-60 (65899, seq []) cannot share one directory: `Add` would throw. Nothing in the repo builds a second registry for HW. | MEASURED (code) | Key the registry by (cfc, quest), or document one registry per expansion directory. Add a test that loads both cfc-60 contracts. |
| C11 | Stale bases | apply-order base `c99a7d945a` is 461 commits behind HEAD, `dced077889` 466, and the service bases 2a82c2c, 2fbd0ce and 37d6e2e are 177-202 behind. | MEASURED (`git rev-list --count`) | Re-run handoff.py on the current HEAD and refresh the verification.json files. Every HW patch is still add-only. |
| C12 | MSQ coverage mapping | `quest-status.json` (820 rows; main: 127 OPEN, 11 等實機) has no patch field. The service code references 102 of the 138 MSQ ids (regex; the 6 newest patches not counted). Not referenced: 67123, 67137-67139, 67143-67147, 67150, 67151, 67157, 67158, 67161, 67164, 67165, 67168-67170, 67173, 67176, 67180, 67181, 67191, 67192, 67203, 67695-67699, 67772-67774, 67883, 67884. These include duty quests 67170 (CFC39) and 67176 (CFC34; `67176-contact` has a STATUS but no patch), and quest-battle quests 67137, 67180, 67203 and 67699. | MEASURED | Add `patches` and `openReason` per row to quest-status.json. |
| C13 | cfc-88 observed name 108 | `tcName:null`, while BNpcName 108 has empty text. | MEASURED | Store `""` with `nameStatus:"empty-in-TC"`, or drop it from the candidates. |
| C14 | No checker in the patches | Nothing ships a test, and `tools/job_audit/check_enemy_names.py` does not read `proposals/hw-duties`. | MEASURED | Ship a small default-off checker (names and ids re-read from the sheets) under `tools/hw-quest-observations/`. Run check_enemy_names once C2/C3 are filled. |

## 4. Per-patch table (snapshot 20:37, HEAD ba05409)

|Patch|Files +lines|Targets (basename)|apply --check on ba05409|Verdict|
|---|---|---|---|---|
|01-definitions/01-definitions.patch|1 +22390|hw-300-definitions.json |already in working tree (identical apart from CRLF)|already applied (untracked)|
|02-post-definitions/02-post-definitions.patch|1 +11785|hw-post-definitions.json |OK|add-only data; disabled proposal|
|03-abilities/01-scene-order.patch|2 +28|observation.py scene-order.json |OK|add-only data/tool; enabled:false|
|03-abilities/02..10 (9 patches)|1 file +1 line each|eobj, event-enemy, quest-battle, instance-duty, data, kill-binding, kill-k2, emote, event-npc .json|OK|add-only; enabled:false; see C4, C5|
|03-duty-results/cfc-{141,169,171,182,219,31,34,37,38,39,60,86,88,90}.patch|2 files each (+841 to +3898)|cfc-N.json, N.json|OK (14/14)|add-only data, inert; see C1-C3, C8-C10|
|05-jobs-systems/jobs-flight.patch|2 +1634|rules.py catalog.json |OK|out of scope; add-only|
|67153-service/plan.patch, walk.patch|1 +21 / 1 +135|WalkPeak.cs / ObservedWalk.cs|OK|C#; builds only with deps (C6); enabled=false|
|67171 song, 67177 change, 67183 plan, 67185 sky, 67196 plan, 67205-service finale, 67768 star, 67780 dragon, 67878 valley, 67881 crystal, 67890 wall|1 file each (+21 to +151)|SongJourney, ChangeJourney, WalkKey, SkyJourney, WalkPaper, Finale, StarJourney, DragonChapters, ValleyJourney, CrystalJourney, WallJourney .cs|OK|same as above|
|67175-receipt/passproofroute.patch, northern-receipts/borealtalk.patch|1 +148 / 1 +114|PassProofRouteJourney.cs / BorealTalkJourney.cs|OK|added during review; built OK with deps|
|67201-travel, 67532-inquiry, command-room, meetings|1 +142 / +57 / +72 / +65|Travel67201Journey, Inquiry67532Journey, CommandRoomJourney, MeetingHWJourney .cs|OK|added during review; apply-check only, not built or audited|
|67205-route/route.patch|2 +76|rule.py bindings.json |OK|add-only tool|
|arrival-late, arrival-routes, eleven-talks, encounter-routes, five-returns, multi-talk, object-routes, patrol-search, three-returns, trade-routes|1 file each (+71 to +133)|AetherArrival, GateArrival, IshgardVisits, PatrolRoute, Summit, NorthernTalk, HighlandObject, ScoutRoute, Ridge, InnDelivery .cs|OK|C#; builds only with deps; enabled=false|
|mog-dialogues/counters, independent, mog|1 +24 / +45 / +60|mog_counters.py, IndependentContacts.cs, MogDialogues.cs|OK|add-only; Mog Endpoint gated|
|multi-talk-placements/placements.patch|1 +23|placements.py |OK|add-only tool|
|ordinary-trades, two-step-trades, two-step-scenes, quest-unlocks, optional-objectives, optional-objective-arity, relic-first-step, relic-scene-route|see numstat|AnimaJournal, EventTradeJournal, tools/two-step-scenes (14), OptionalQuestEffects, tools/hw_optional_objectives (4), display.py, RelicFirstStep + json, tools/relic-scene-route (5)|OK|out of scope; add-only|

Dependencies (outside hw-base): result-rule is already in the tree; expansion-handoff contact-complete, contact-settlement, direct-start, duty-admission, duty-evidence, duty-paired-evidence, duty-physical-entry, duty-reward-quality, duty-service, duty-talk-service, duty-turn-in and territory-dispatch are OK and create-only; flight-currents is OK but **modifies ClientTravel.cs**; ew-base lunar is OK and create-only.

## 5. Recommended apply order (`git apply --check` immediately before each step)
1. Do not re-apply `01-definitions.patch` or ARR `result-rule.patch`: both outputs are already untracked in the tree and identical. Commit those files as they are.
2. `02-post-definitions.patch`, then `03-abilities/01..10` (inert data and an offline tool).
3. The 14 duty patches in `03-duty-results/manifest.json` order: 86, 37, 39, 34, 88, 31, 38, 90, 141, 171, 169, 182, 60, 219. Fix C8 first. Preferably also wait for C1-C3, so that the first commit already carries boss candidates.
4. The C# dependency chain as one group, then build Reimagined.Runs: duty-service, duty-talk-service, territory-dispatch, duty-turn-in, ew lunar (or Codex's replacement helper, see C6), duty-reward-quality, contact-settlement, duty-physical-entry, duty-evidence, duty-admission, duty-paired-evidence, contact-complete, direct-start. Apply flight-currents only together with 67153-service, because it edits a tracked file.
5. `67153-service/walk.patch` (8 HW services need it), then the MSQ service patches in quest order: 67153 plan, 67171, 67175-receipt, 67177, 67183, 67185, 67196, 67205-route, 67205-service, 67768, 67780, 67878, 67881, 67890, then arrival-routes, arrival-late, eleven-talks, multi-talk, northern-receipts, multi-talk-placements, object-routes, encounter-routes, patrol-search, three-returns, five-returns, trade-routes, mog-dialogues. Build after the group.
6. Hold 67201-travel, 67532-inquiry, command-room and meetings until Codex lists their dependencies and they have been built once.
7. Optional, out of scope: jobs-flight, ordinary-trades, two-step-*, quest-unlocks, optional-*, relic-*.

Keep every duty closed (no boss binding, entrance INFERRED) and every route closed (`registered:false`). Applying this set makes no HW quest playable; Codex's roadmap still says 0 stations playable from the original client.

## 6. Questions only a live session can answer
- For each duty: the actual arrival position and PopRange; whether the dying actor is the C2/C3 candidate; the terminal actor for 圓桌騎士殲滅戰 (cfc-90) and 星海空間顛倒塔 (cfc-141).
- 67205 stage 2: Codex found no success branch in IsAcceptEvent or IsAnnounce. What does the client need to move the quest from 2 to 3?
- 67775, 67885 and 67894: the territory actually entered, and the NPC party composition.

## 7. What I ran, and what I could not run
Ran: the git apply checks, scratch applies, two scratch `dotnet build` runs of Reimagined.Runs plus one rebuild after the 2 receipt patches (0 errors), read-only sheet reads and greps.

Not run: Codex's verify.py, handoff.py and build.py (they clone and build; I reproduced the essentials); any test project; `check_enemy_names.py`; the game; any server. Not reviewed beyond `apply --check`: the 4 patches Codex added after 20:30.
