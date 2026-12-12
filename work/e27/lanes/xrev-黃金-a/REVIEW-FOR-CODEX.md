# Review of Codex Dawntrail (黃金遺產 7.0-7.3) main-story and duty deliveries (read-only)

Lane: xrev-黃金-a. Scope: everything under work/codex/dt-base (48 patches), plus the 12 non-DT prerequisite patches those lanes name in their verified.json files.
HEAD at review: b0fb1bd at the start and 70a50a6 at the end. The 10 commits in between only touch work/codex/** (MEASURED with `git diff --stat b0fb1bd HEAD -- src data tools`: empty).
Codex was still delivering during the review. 70468-quality and repeat-talk appeared mid-review and are included. A temporary `70468-quality/tmpq3qls_em/stable.patch` appeared and disappeared again.
Nothing was written to the repo except this file. No game, server, listener or run-suites was used.

## What I ran (MEASURED = ran it myself)
- `git apply --check` from the repo root on all 48 dt-base patches and on the 12 prerequisites at 70a50a6: 60/60 OK. `git apply --check -R` on all of them: none is already applied.
- `git apply --numstat` on all 48: every one is new-file-only (0 deletions). Only one prerequisite edits an existing file: flight-currents changes `src/Reimagined.Runs/ClientTravel.cs` line `public sealed class TravelCatalog` to `public sealed partial class TravelCatalog`. Different patches never touch the same file.
- Scratch copy (outside the repo), first test: committed HEAD src plus the 19 DT C# patches only. Building `Reimagined.Runs` fails with CS0246: RouteKey, SceneVisit, SceneActor and WalkVisit are missing.
- Scratch copy, second test: committed HEAD src plus the 12 prerequisites plus all DT C# patches. `Reimagined.Runs` builds with 0 warnings and 0 errors (TreatWarningsAsErrors is on).
  - Only Reimagined.Runs was built, and only from committed HEAD. The writer's uncommitted edits to ClientQuests.cs and RunService.Quests.cs were not included.
  - No Probe.cs and no verify.py was run, so Codex's check and denial counts are not re-measured.
- Names and ids compared with the installed TC sheets (named_tables/exd, read with tools/job_audit/local_excel.py). The sources were all JSON added by the patches, extracted in scratch.

| Sheet | Pairs checked | Distinct ids | Mismatches |
|---|---:|---:|---:|
| Quest name (+ nativeId vs Quest col 1) | 139 | 125 | 0 |
| ENpcResident Singular | 671 | 592 | 0 |
| EObjName Singular | 184 | 163 | 0 |
| BNpcName Singular | 218 | 213 | 0 |
| ContentFinderCondition Name | 14 | 14 | 0 |
| TerritoryType -> PlaceName Name | 56 | 26 | 0 |
| Item (reward) name | 74 | 74 | 0 |

- C# hard-coded actors: I checked 713 distinct (npc, Level row, territory) tuples in the 19 DT C# files against the Level sheet. 706 match on Level.Object and Territory. The 7 exceptions are listed in C4 below.
  - Quest parameters hard-coded in DawnTrailJourney (Level, ExpFactor, Prior, Gil for 70428/70431/70463/70482/70783/70908) equal dt-definitions.json. ExpFactor is null in the definitions and 0 in the C#; see D6.
- Main-story set: the 125 quest ids in dt-definitions equal the 125 files in data/story/msq/quests within 70380-71100. The prerequisite chain is closed: the only outside previous quest is 70289 and the only terminal quest is 70909. The JournalGenre cross-check could not be run: none of the local Quest.yml schemas match the sheet (94 fields vs 1525 columns).
- Duties: 14 CFC in 10 quests, as listed in the duty-results README. Every result-contract `clearSequence` objective sits in its own duty territory (all 14 OK). No loader in src/ or work/original-client-run reads `proposals/` or `result-contracts`. Quests load from playable.json (ClientQuests.cs:177) and duties from duties/index.json (ClientDuties.cs:27). Applying the patches is therefore inert (MEASURED by grep, not by running).
- Process and network scan of the added lines: no socket, HTTP, listener or Process code. There is an env read `OF_QUEST_EXP_V0`, copied from RunService.Quests.cs:222.
  - The verify.py files (not in the patches) call subprocess (git apply, sys.executable, project dotnet). They create `TemporaryDirectory(dir=HERE)` inside work/codex/dt-base/<lane>, which explains the transient `tmpq*` directory.

## Correction list

### A. Blocking for integration
| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| A1 | All 19 DT C# patches (70430-service plan+scene, 70445 gold, 70446 day, 70462 plan+arrival, 70468 quality, 70476 otis, 70782 topics, 70783 key, 70835 portal, 70909 dawn, arrival-routes, encounter-routes, multi-talk, object-routes, repeat-talk, six-returns, trade-routes) | They apply alone but do not compile on HEAD. They depend on 11 unapplied prerequisite C# patches, and apply-order.md does not say so. | MEASURED: CS0246 RouteKey, SceneVisit, SceneActor and WalkVisit in ClawContact.cs, DawnTrailJourney.cs and others. The build succeeds once these are applied first: expansion-handoff/{duty-service, duty-talk-service/contact, territory-dispatch, duty-turn-in, duty-reward-quality, duty-evidence/objective-win, duty-physical-entry, direct-start, flight-currents}, ew-base/70284-service/lunar and hw-base/67153-service/walk. | Publish one DT apply-order that lists the prerequisites explicitly, or mark every DT C# patch as "requires layer X". Better still, ship the shared records (RouteKey, SceneActor, SceneVisit, WalkVisit, WalkPlan) as one small foundation patch. |
| A2 | 70907-return/same-zone.patch | `tools/quest-duty-return/same_zone.py` does `from gate import ...`. tools/quest-duty-return does not exist on HEAD. | MEASURED: gate.py comes only from expansion-handoff/duty-return/pairs.patch, which applies OK on HEAD. STATUS.md mentions this, but apply-order.md and verified.json (patches: []) do not. | Put pairs.patch in verified.json `patches` and in the apply order. 70430-current/hint.patch writes into the same new directory, so order the two together. |
| A3 | dt-base/apply-order.md | Stale. It lists 26 of the 48 patches and omits all C# journeys, hint.patch, same-zone.patch, 70468 and repeat-talk. Its base (2020f60) differs from the verified.json bases. | MEASURED: the bases are 95aacca, 2805125, 7d9aa3e, 781faaf, b0fb1bd, 656efaf, ddeb09b, a5c5cda, 09d9a68, 7ab00c7, 8c857ec, acecb36, 4af7596, f1399c8, 223016d, 0ec1949, 8d85276, c27aeb1, ce3589b, 30c8f4d and 4ddda22. | Regenerate one apply-order against the current HEAD, containing the full list and the prerequisites, and rerun `--check` in sequence. |
| A4 | No path to activation | Every C# journey requires `QRules().Catalog.Find(quest)` for a DT quest. The DT quests exist only in `quests/proposals/dt-definitions.json`, which says "Never load as a playable catalog". Even when `enabled:true` is passed, every call is refused. | MEASURED: no 704xx-709xx ids in data/original-client/quests/*.json; DawnTrailJourney checks `q.Level/q.Rewards...` against the catalog. Codex's own verify adds "測試用的前置設定" (test-only prerequisite setup). | State in each STATUS that activation needs a default-off catalog layer for the DT definitions, and propose that layer as a separate register.json. Do not edit playable.json. |

### B. Evidence quality: bosses and enemies (AGENTS.md BNpcName rule)
| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| B1 | All 14 duty-results (cfc-824 ... 1061) | No final boss is bound. Every duty has `bosses: []`, `counts.bosses: 0` and `instanceContent.bossNameLink.bnpcNameId: null`. The README says "勝利狀態由測試首領建立" (victory is set by a test boss). | MEASURED in the extracted JSON. | Keep the duties closed and state it in the duty-results README header. Candidate names that agree with the TC objective text: 832 艷翼蛇鳥 (BNpcName 12854; Quest text "打倒艷翼蛇鳥"), 984/827 永恆女王 (13029), 995/825 佐拉加 (12881 or 12882, see B2), 1030/1027 澤蓮尼亞 (13861), 1061/1028 `永恆黑暗 ` (14093). Bind each one only with placement evidence (Level/LGB/ContentDirector), recorded separately from BNpcBase. |
| B2 | 995 佐拉加殲滅戰 | Two BNpcName ids carry the same name 佐拉加 (12881 and 12882). Each has several bases (9020 + 17065; 9020 + 17076). | MEASURED: sheet rows 12881 and 12882 both read "佐拉加". observedOnlyNames: 12881 at 4+8 rows, 12882 at 21+6 rows. | Record both as phase candidates. The final-kill trigger remains OPEN until the director or live session shows which one ends the duty. |
| B3 | BNpcBase 9020 in observations | Base 9020 appears under unrelated names: 艷翼蛇鳥 12854, 佐拉加 12881/12882 and the blank-name 108. It is a shared or placeholder base, not identity evidence. | MEASURED in cfc-832 and cfc-995 observedOnlyNames. | Never use 9020 (or any base shared across names) as placement or identity evidence. Flag it in the builder. |
| B4 | Ally and dummy rows in enemy observations | observedOnlyNames mixes enemies with allies or props: 984 includes 烏克・拉瑪特 (12487, an ally). 824/826/827/831/1008/1027 include 木人 (541). 824 includes 佐拉加 12739. | MEASURED. | Add a role field (enemy/ally/prop/unknown). Exclude allies and 541 from enemy candidates. |
| B5 | BNpcName 108 | Name blank in the sheet. Recorded with `tcName: null` (correct), but it appears in 7 duties with up to 27 clusters (1028). | MEASURED: BNpcName 108 Singular = "". | Keep it null. Never display it or give it an invented name, and exclude it from boss candidates. |
| B6 | 14093 `永恆黑暗 ` | The sheet value has a trailing space, and Codex kept it verbatim (correct). | MEASURED: repr '永恆黑暗 '. | Keep it verbatim. Document that UI or name checks must not trim it, and that the objective text "討伐永恆黑暗" has no space. |
| B7 | tools/dt-quest-observations event-enemy / kill-binding (abilities/03, 07) | 17 records in 14 quests (70404 ... 70902) give only BNpcBase (17687-17705, 18476-18477, 18915). Each has `enemyPlacements: []` and no BNpcName. All 125 definitions have `kills: []`. kill-k2 has 0 records. | MEASURED. | Add a BNpcName id from the TC sheet for each base, with separate placement evidence. Until then, keep the kill steps OPEN and do not register them. |
| B8 | Quest battles (abilities/04) | 5 QBs (5068, 5070, 5069, 5075, 5081 for 70419/70438/70444/70478/70785) have `territories: []`. In the definitions, `placementCandidate: null`. | MEASURED. | Resolve territory, enemies and BNpcName per QB as done for ARR (docs questbattle-enemies.md), or list them as OPEN in the DT STATUS. |
| B9 | Name checker | tools/job_audit/check_enemy_names.py does not scan proposals/dt-duties or tools/dt-quest-observations, and Codex did not run it. | INFERRED from the handover line 184 ("它不掃 duties/", it does not scan duties/) and the absence of any run record. | Run an equivalent BNpcName check over the new folders and include its output in the verification files. My own sheet check found 0 mismatches over 218 BNpcName pairs. |

### C. Evidence quality: values and ids
| # | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|
| C1 | instanceContent.inferredColumns (all 14 duties) and the STATUS citations derived from them | The pinned schema does not align with the TC 7.3 sheet. A STATUS cites a value from it as fact: 70445-service "ContentTodo 75 六項" (six items). | MEASURED: `read_sheet(InstanceContent, story-schemas)` fails with "56 fields vs 72 columns". The inferredColumns also differ in shape between rows (BossExp is present for 824/825/826/829/831 and absent for 827/984/1008/1027/1028/1030/1061). | Label every inferredColumns value INFERRED wherever it is cited. Re-derive ContentTodo, Cutscene and LGBEventRange from a schema that matches 72 columns, or from director or Level cross-references, before using them in the C# gates. |
| C2 | 14 duty JSONs (`layout.source`) | Absolute private path embedded: `D:\\Download\\nj4h96\\scenes\\lgb\\ex5\\0205xx\\...json`. | MEASURED in all 14 cfc-*.patch (e.g. cfc-824.patch:592). | Use a path relative to the pack (`nj4h96:scenes/lgb/...`) and keep the SHA-256. |
| C3 | SceneActor.Level mixes two id spaces | In OtisDeliveryJourney, the objects 2013843-2013847 use 10414157-10414161, which are LGB layout-instance ids and not Level rows. In DawnTrailJourney, 70908's 1054612 uses 11860973 (layout-only). | MEASURED: no Level row exists for any of them. The 70476 STATUS and six-returns placements say "layout-only" and "內部 Level 欄帶入的是實例 ID" (the internal Level field carries the instance id). | Give SceneActor a separate field (or a tagged kind) for layout instances, so a Level-row consumer cannot silently treat them as Level rows. |
| C4 | WalkVanguard actor 5020000 | 5020000 is a result-marker constant (contract `result: 5020000`), used here as an actor npc id. It has no ENpcResident or EObjName name, and Level 10497641 has Object 0. | MEASURED: Level row 10497641 Object=0, Territory=1219. | Model it as a Level/area target, not as a SceneActor npc. |
| C5 | Eight bound ENpcs with empty Singular (1048031, 1048032, 1047386, 1046809, 1050970, 1050971, 1050972, 1048251; the ninth nameless actor is 5020000, see C4) | Not an error, since they are unnamed in TC and Codex does not invent names. Note it for the presentation code. | MEASURED. | No change. Make sure the front never synthesises a name for them. |
| C6 | ExpFactor for 70783 and 70908 | Null in dt-definitions and 0 in the DawnTrailJourney literals. The C# gate compares `q.Rewards.ExpFactor != path.Factor`. | MEASURED on the definitions side. I could not read the Quest sheet column (schema mismatch). | Confirm the value from the sheet. Choose one representation, either null or 0, and have the catalog loader normalise it. |

### D. Engineering hygiene (no data error)
| # | Item | What is wrong | Suggested fix |
|---|---|---|---|
| D1 | All C# patches | Tests are not in the patches: Probe.cs and verify.py stay in work/codex. After applying, the 19 files have zero callers in src (MEASURED by grep on every public entry point). They are default-off: every entry method has `bool enabled=false`, and WalkClaw/WalkVanguard are data-only. | Ship a test project or checks file inside the patch, or state that the integrator ports Probe.cs. |
| D2 | Quest data hard-coded in C# switch tables | About 2,000 lines of per-quest literals in 19 files (actors, scenes, gil, items) duplicate dt-definitions.json. | Move them to a default-off JSON layer under proposals/ and keep the C# generic. |
| D3 | Reward payout copy-pasted | The `QuestExp ... OF_QUEST_EXP_V0` block is copied into 70468, 70476, 70835, arrival-routes, multi-talk, six-returns and trade-routes. It duplicates RunService.Quests.cs:222. | Call one shared helper so that exp rule changes reach every copy. |
| D4 | verify.py temp directories | `TemporaryDirectory(dir=HERE)` creates `tmp*` directories inside the repo tree, and one was seen as a stray `stable.patch`. | Use the system temp directory, or exclude tmp* from any delivery glob. |
| D5 | Hard-coded item 2003709 x1 (70783 stages 2-3) and fixed-reward count 2 in DawnTrailPay | DawnTrailPay hard-codes count 2. 70463/70482 have fixed rewards 44086/44092; the count is checked against the catalog, but the DawnTrailPay literal does not follow it. | Take the count from `path.Fixed` / the catalog row instead of the literal 2. |
| D6 | Dual representation of the same quests | 70783 has a `70783=>` path in both six-returns (DawnTrailJourney.cs) and 70783-bindings (Key70783Journey.cs). TopicJourney.cs also references it (MEASURED by grep in the scratch build). | Name which one is authoritative and drop or redirect the other. |

## Spot-check sample (verbatim against the TC sheets, all MEASURED equal)
Quests: 70396 前往未知的冒險 (KinGma101_04860), 70428 混亂的迴響 (KinGmb113_04892), 70430 最強威爪, 70445 通往黃金鄉的道路, 70446 新的黎明, 70462 黃金晨輝, 70468 攜手之路, 70476 知曉舊事的騎士, 70782 古魯加的冒險, 70783 在廢棄的實驗站中, 70835 來自過去的微光, 70907 約定之刻, 70909 迎向明日的路標.
NPCs: 1046835 歐吉卡・岑吉卡, 1046503 艾倫維爾, 1047695 柯坦拉姆, 1047718 阿爾菲諾, 1046541 佩謝夸, 1047358 瓦里卡, 1048173 歐提斯, 1052202 古・拉哈・提亞, 1054569 雅・修朵拉, 1054140 斯菲茵.
EObj: 2013592 指定地點, 2000139 退出點.
CFC: 824 通天絕壁沃克佐莫山, 826 叢林激流生息河岸, 832 艷翼蛇鳥殲滅戰, 995 佐拉加殲滅戰, 984 永恆女王殲滅戰, 1008 廢棄據點玉韋亞瓦塔實驗站, 1028 永久幽界中央終端, 1061 永恆黑暗殲滅戰.
BNpcName: 12854 艷翼蛇鳥, 13029 永恆女王, 12881/12882 佐拉加, 13861 澤蓮尼亞, 14093 `永恆黑暗 `, 12705 固伏魯, 12752 蟒蛇將 詹德, 13569 古魯加.
Items: 43517 卡扎納爾頭部裝備箱（品級675）, 46148 管弦樂琴樂譜：迎向明日的路標, 44089 圓扇刺刺梨蛋糕.
Values cited in STATUS: 70445 gil 1343, CFC 829 / territory 1194, issuer 1047695 / receiver 1047718. 70430 gil 4055, and issuer 1046893 and receiver 1046909 are both 艾倫維爾. All are equal to the sheet-derived definitions. "ContentTodo 75" is not reliable (C1).

## Apply-order recommendation (all inert; recheck `--check` on the then-current HEAD before each group)
1. Data proposals, all new files under proposals/ and tools/, with no loader: definitions/definitions.patch, then abilities/01-10, then jobs-systems, then system-round2. Before committing, fix C2 (nj4h96 absolute paths) in the 14 duty-results cfc-*.patch, then apply them in the duty-results README order 826, 824, 832, 829, 831, 825, 995, 827, 984, 1008, 1027, 1030, 1028, 1061.
2. Python helpers: expansion-handoff/duty-return/pairs.patch (gate.py), then 70907-return/same-zone.patch, then 70430-current/hint.patch.
3. C# foundation, in this order (the order measured to compile): duty-service, duty-talk-service/contact, territory-dispatch, duty-turn-in, ew-base/70284-service/lunar, duty-reward-quality, duty-evidence/objective-win, duty-physical-entry, direct-start, flight-currents (edits ClientTravel.cs; data seals.json), hw-base/67153-service/walk. Build Reimagined.Runs after this group. These 12 were compiled, not content-reviewed, by this lane.
4. DT C# journeys, any order (all new files, no collisions): 70430-service plan, then scene; 70445 gold, then 70446 day (day after gold); 70462 plan, then arrival; then 70468, 70476, 70782, 70783, 70835, 70909, arrival-routes, encounter-routes, multi-talk, object-routes, repeat-talk, six-returns, trade-routes. Build again. Port Probe.cs/verify checks into tests (D1).
5. Hold every duty and kill-related activation until B1-B9 are resolved: no index.json entry and no register.json for any DT duty.

## Not reviewed (OPEN for another lane)
- Content of the 12 prerequisite patches. These DT-related expansion-handoff lanes have no patch in dt-base: duty-dawn-bindings, duty-aether, flight-currents data, duty-return, final-dispatch, full-named-*, *-journeys, returns-737, route-coverage-737, short-coverage-737, and others.
- dt-base status-only lanes (70415-contact, 70427-intro, 70430-intro, 70445-intro, 70462-intro, 70467-bindings, 70481-receiver, 70782-intro, 70907-start, dual-duty-boundary, optional-quests): read only as context, not audited.

## Questions only a live session can answer
- For each of the 14 duties: which BNpcName instance's death ends the duty, and whether the director result for seq N arrives once per instance. For 995 this means 12881 vs 12882.
- Whether the PopRange and entrance used on arrival match the INFERRED entrance (all 14 say "unknown-to-measure").
- Whether 70445 seq 5's Level row on 1189 vs 1194 changes acceptance in practice.
- The actual SEQ_0 branch, scene dispatch and return location after each MSQ duty (OPEN in every STATUS).
