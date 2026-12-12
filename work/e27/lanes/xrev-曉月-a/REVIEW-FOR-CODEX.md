# Review of Codex Endwalker (曉月, 6.x) deliveries: main story and duties (read-only)

Lane: xrev-曉月-a. Main HEAD at review: `b0fb1bd` (the writer agent also had uncommitted changes in the main tree).

**Scope reviewed:** `work/codex/ew-base/**`, re-listed at 2026-12-12 20:34. It holds **61 patches**. Codex is still writing there: the count went from 57 to 58 to 62 to 61 during the review, and new folders appeared (`70207-repeat`, `69971-sync`, `69996-flags`, `70070-flags`). A temporary folder, `69996-flags/tmpnuiq0_r0`, appeared and was removed again.

**Not reviewed:** `work/codex/expansion-handoff/**` also contains Endwalker story and duty content. 51 of its STATUS files cite quest ids 69893-70289. 25 of its folders cite one or more of the 18 EW CFC ids (for example duty-service/scope.json, duty-identity, duty-receivers, duty-return, duty-stage-links and the *-journeys batches). These folders are cross-expansion and outside this lane. The only part I touched is the 10 patches listed as prerequisites in step 0, which I checked with `--check` and a compile only.

Systems patches (`jobs-systems`, `system-round2`, `system-round3`) were apply-checked only. Nothing in the repository was modified. This file is the only output.

## What I ran (all read-only or in scratch)
- `git apply --check` on all 61 patches against the HEAD working tree. **MEASURED: 60/61 apply.** The exception, `69971-sync/search-sync.patch`, modifies `src/Reimagined.Runs/OrbitObjectJourney.cs`, a file created by `object-branches/orbitobject.patch`. It applied cleanly on top of that patch in scratch. Every patch except 69971-sync creates new files only: each `diff --git` has a matching `new file mode`.
- Grep of the added lines in all patches found no network code (`Process.Start`, subprocess, Popen, socket, HttpClient, urllib, TcpListener, WebClient, os.system), no `"enabled": true`, no `"registered": true` and no `Enabled = true`. Absolute paths appear only in the 18 duty patches (C3).
- I extracted every added file into a scratch folder outside the repo and parsed it. The checks used the installed TC sheets in `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, read through `tools/story/_msq_schema.py`.
  - **Full field comparison, MEASURED:**
    - All 155 definitions against the Quest sheet (pinned schema `04c6c08…Quest.yml`): Name, Id (nativeId), GilReward, IssuerStart, TargetEnd, ClassJobLevel[0], and PreviousQuest[0..2] against `requirements.previous`. **1,085/1,085 match.**
    - All 18 duty files against ContentFinderCondition: Name, TerritoryType, ClassJobLevelRequired, ClassJobLevelSync, Content (= `instanceContentRow`) and AllowUndersized. **108/108 match.**
  - **Name checks, MEASURED:** 1,652 checks (Quest 173, ENpcResident 702, EObjName 222, Item 49, CFC 18, BNpcName observation clusters 488). **1,584 match.** All 68 misses are explained by C2 (66 clusters of blank BNpcName row 108 stored as `null`, which is verbatim) and C8 (2 EObj ids filed as ENpc ids).
  - Hand checks of single rows are in Table S.
- Compile in scratch: `git archive HEAD src/Reimagined.Runs`, then the prerequisite layer, then every EW `src/` patch, then `dotnet build` (project dotnet, private artifacts path, `TreatWarningsAsErrors`). Results are in C4 and C5.
- Not run: any Codex `verify.py`, `Probe.cs` or replay (some clone the repo or spawn dotnet), `tools/job_audit/check_enemy_names.py`, any server, the client or any suite. "OK" in this file means textual apply, compile or sheet match only, never client behaviour.

## Results for the whole set
- MEASURED: no patch touches `duties/index.json`, `playable.json`, `work/original-client-run/*` or `docs/*`. The only patch that modifies an existing file is 69971-sync, and the file it modifies is itself created by an EW patch.
- Default-off:
  - The definitions have `enabled:false` on 155/155 quests, plus the note "Disabled proposal only. Never load as a playable catalog".
  - The duty contracts say `registered:false`.
  - The 25 new C# files do not exist at HEAD, so no HEAD code calls them. A grep of `src`, `tests` and `work/original-client-run` for their type and method names found no reference; the only hit is an unrelated private `SearchRoute` method in `NpcInteraction.cs`. MEASURED.
- MEASURED: the EW duty data goes to `data/original-client/proposals/ew-duties/`. `DutyQuestResults` (main tree, untracked, `src/Reimagined.Runs/DutyQuestResults.cs:12-14`) reads only the directory it is given, and nothing references `proposals/ew-duties`, so the data is inert.
- Names and ids are consistently verbatim, and the evidence quality of the static data is high. The weak area is duties: there is no boss binding and no spawn data (C1).

## Correction list (item / what is wrong / evidence / suggested fix)

| # | Severity | Item | What is wrong | Evidence | Suggested fix |
|---|---|---|---|---|---|
| C1 | **High** | All 18 `duty-results/cfc-*.patch` | No duty binds a boss to BNpcName with placement evidence. Every file has `bosses: []`, `monsterGroups: 0`, `monsterPoints: 0`, `rooms: 0`, `popRanges: 0`. The README says the victory state is "由測試首領建立" (made by a test boss). This breaks the AGENTS.md rule for every playable monster and boss, and the duties cannot spawn anything even if registered. | MEASURED: `counts` in all 18 extracted `cfc-N.json`. No `data/original-client/spawns/encounters/<t>.json` exists for any of the 18 territories (952, 969, 978, 974, 970, 995, 973, 997, 992, 1126, 1164, 1050, 1070, 1071, 1095, 1097, 1140, 1168). | Add a final-boss binding per CFC, like the ARR `DutyFinalBindings.cs`: BNpcName id, BNpcBase, and an LGB or encounter placement instance whose evidence is recorded separately from the model. Until then, keep `finalDeathBinding:null` and say "no spawn data" in each STATUS. The candidates in C1a come only from Codex's own observation clusters and need placement proof. |
| C1a | High | Ambiguous boss candidates | Several final bosses have more than one BNpcName row, or are a group: 785 阿尼瑪 has rows 10285 **and** 10288; 823 杜蘭特 has 12584 **and** 12590; 870 巴爾巴莉希亞 has 10298 **and** 11398. 783's objective "打倒梅格斯三姐妹" maps to three names, 拉格 10256, 多格 10257 and 馬格 10259, each with 3-4 bases. 796 謳歌終結之物 10448 has 4 bases. BNpcBase **9020** is paired with almost every boss name (阿尼瑪, 杜蘭特, 海德林 10453, 佐狄亞克 10456, 斯伐婆奴 10719, 赫密士 10399, 門奴 11238, 凱納槽 11995, 八足巨妖 12334, 澤羅姆斯 12586, 高貝扎 12365, 盧比坎特 12054 and others). | MEASURED: `observedOnlyNames` in the extracted files. Every name equals its BNpcName sheet row. | Treat base 9020 as shared or placeholder. It is never placement or identity evidence. For bosses with more than one row, record which row is the killable final target and which is a phase or cutscene form, with evidence. 783 needs all three sisters; do not choose one. Keep these OPEN until then. |
| C2 | Medium | `observedOnlyNames` in all 18 duties | The AkuTrack observation clusters mix enemies with allies and utility rows. 541 木人 appears in 10 duties (783, 785, 786, 787, 789, 792, 822, 823, 844, 896). Story or Duty Support allies appear as plain clusters: 783 has 可露兒 4846, 雅・修朵拉 8378, 尤里安傑 9349 and 古・拉哈・提亞 10012; 796 has 桑克瑞德 9348, 阿莉塞 10554, 阿爾菲諾 10555, 雅・修朵拉 10570, 尤里安傑 10571, 艾斯蒂尼安 10013 and 古・拉哈・提亞 10011. 66 clusters use blank BNpcName 108 with `tcName: null`. 783's 木人 bounding box runs from y -466 to y 546, so its samples come from separate areas and the centroid means nothing. | MEASURED: extracted files compared with BNpcName (row 108 is blank in the sheet). | Add a `role` field (enemy, ally, utility, unknown) with its source before any builder uses these rows. Exclude 541 and the allies from enemy candidates. Do not publish centroids for clusters whose samples come from disjoint areas. |
| C3 | Medium | All 18 duty patches | Each one embeds the private absolute path `"source": "D:\\Download\\nj4h96\\scenes\\lgb\\ex4\\..."`. | MEASURED: grep of the added lines; one line per patch, and the only absolute paths in all 61 patches. | Use a pack-relative form such as `nj4h96:scenes/lgb/ex4/...`. This is the same fix as for ARR round-2 cfc-27/32/72/77/79/84. |
| C4 | **High** | `apply-order.md` | It lists 30 of the 61 patches (definitions, 10 abilities, 18 CFC, jobs-systems). The other 31 have no order: 27 C# patches (26 that create the 25 files in `src/Reimagined.Runs`, plus 69971-sync), 2 tool patches (`70000-follow`, `effect-talk`) and 2 systems patches (`system-round2`, `system-round3`). The file also does not name the prerequisites. HEAD plus the EW C# patches fails to build with CS0246/CS0234 on `RouteKey`, `SceneActor`, `SceneVisit`, `WalkVisit`, `WalkOffer` and `DirectBack`. With the prerequisites from the per-lane `verified.json` files (9 patches: expansion-handoff duty-service, duty-talk-service/contact, territory-dispatch, duty-turn-in, duty-reward-quality, duty-evidence/objective-win, duty-physical-entry, direct-start, and `hw-base/67153-service/walk.patch`), **Reimagined.Runs builds with 0 errors under warnings-as-errors**. `expansion-handoff/flight-currents` (listed by 3 lanes) is **not** needed for the build. It also modifies the tracked file `ClientTravel.cs`: the only change is `class TravelCatalog` to `partial class TravelCatalog`, and it adds `CurrentFlight.cs` and a seals.json. | MEASURED: three scratch builds (without the prerequisites, with them, and with them but without flight-currents). All 10 candidate prerequisites pass `--check` on HEAD. | Rewrite `apply-order.md` as one list that includes the prerequisite layer, then `70284-service/lunar.patch` (about 20 lanes name it as a prerequisite), then every per-quest patch. State its base commit. The file says `2020f60`, which does not match the per-lane bases (cd4cb18, 30c8f4d, 81fbe5a, 1370795 and others). List flight-currents only where a replay really needs it. |
| C5 | **High** | `object-routes/lunarobject.patch` and `two-objects/lunarobject.patch` | Both create `src/Reimagined.Runs/LunarObjectJourney.cs`, and they define `LunarObjectStep` and `LunarObjectPath` with different signatures. Applying both fails with "already exists in working directory". Each compiles on its own. | MEASURED: scratch apply and builds. | Rename the 70129/70211 version, for example `LunarObject70129Journey.cs`, with distinct record and method names, so both can be applied. |
| C6 | Medium | Overlapping quest coverage | Some quest stages are handled by more than one proposal, and nothing states which one owns them: 69913/69914 tower and companions; 69945/69946 sky and companions; 70128/70129 70128-service and two-objects; 70133/70134 70133-service and four-returns; 70210/70211 70210-service, 70211-bindings and two-objects; 70278/70279 red-moon and four-returns; 70284/70285 lunar, four-returns and arrival-routes; 69926/69928 object-branches and object-routes; 69911/69912 multi-talk and trade-routes. | MEASURED: grep of quest ids 69893-70289 in each patch. INFERRED: if they are registered together, a stage could advance twice, or one rule could refuse what another accepts. | Ship a `coverage.json` that names one owner patch per (quest, seq), and add a checker that fails on duplicates. |
| C7 | Medium | Tests outside the patches | All replays (`Probe.cs`, `Fixture.cs.in`, `*.cs.in`, `verify.py`) stay under `work/codex`. After applying, the 25 new C# files have no test in the repo. ARR round 2 had the same gap. | MEASURED: no patch target is under `tests/`. | Ship at least one in-repo checker per family inside the patch, either a `tests/` project or a script under `tools/`. |
| C8 | Low | Definitions: receivers of 69991 and 70070 | `receiver.enpcBaseId` holds 2012429 and 2012837, which are EObj ids (EObjName: 指定地點). The name is verbatim, but the field type is wrong. | MEASURED: ENpcResident has no such rows; EObjName 2012429 and 2012837 are both 指定地點. | Use `kind: "eobj"` with `eobjId`. The roadmap's "7 個非 NPC 回報端" should be visible in the data. |
| C9 | Medium (OPEN inventory) | Definitions: duty and quest-battle stages | 296 of 986 steps are `unresolved`, including every duty stage (for example 69913 seq 3 and 4), and there are no kill steps. 8 quest battles have `placementCandidate: null`: 69919/5051, 69930/5045, 69968/5046, 69975/5049, 70000/5047, 70130/5062, 70209/5065 and 70288/5067. Only 70000-follow (`tools/quest-duty-return/solo_70000.py`) covers one of them. | MEASURED: parsed `ew-definitions.json`. | Add a per-quest OPEN table for the 8 quest battles, with enemy BNpcName rows and placement evidence. Do not mark the main story route complete through these quests before that. |
| C10 | Low | 69913-service STATUS value labels | The STATUS treats "ContentTodo 35 六列 27100–27105" as fact, while the duty file lists ContentTodo, Cutscene and LGBEventRange under `inferredColumns`. | MEASURED: Cutscene 2732 = `ex4/dunmid/dunmid5d110`, which supports the Cutscene column for CFC 783. ContentTodo 35 has no cross-check. | Label the ContentTodo use INFERRED in the STATUS, or add a cross-check like the Cutscene path. |
| C11 | Low | `ew-base/70481-receiver` | This is a Dawntrail (黃金) quest stub inside ew-base. | MEASURED: its STATUS says "本任務屬於黃金". | Move it to dt-base or delete it. |
| C12 | Low (out of scope, flagged only) | `system-round3/gather.patch` | It adds `island_gather.py` and `island-gather.json` at the **repository root**. | MEASURED: numstat. | Move both under `tools/expansion-proposals/` before applying. |
| C13 | Low | Reproduction commands and scratch hygiene | The STATUS files say `py -3 ...` (the system launcher), and the duty README rebuilds through `work/codex/shb-base/duty-tools/build.py`. The project interpreter is `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`. A temporary work folder (`69996-flags/tmpnuiq0_r0/`, which held a `stable.patch` that edits `work/codex/hw-base/optional-quests/project.py`) briefly appeared inside the delivery tree. | MEASURED: the text, and directory listings at 20:33 and 20:34. | Use the project venv in the commands, and keep temporary folders outside the delivery folders. |

## Table S: single-row spot checks against the local TC sheets (MEASURED; Codex values come from the extracted files and STATUS text)

| Kind | Id | Codex value | Sheet | Match |
|---|---|---|---|---|
| Quest | 69893 | 揚帆遠航; issuer 1036452; receiver 1038578; previous 69602; level 80 | same | yes |
| Quest | 69913 | 拂曉出征; 3000 Gil (TowerJourney `Reward.Gil:3000`); issuer 1040291; receiver 1040252; previous [69903, 69912] | same | yes |
| Quest | 69914 | 龍騎士的迷茫，龍族的訴說; issuer 1040252 | same | yes |
| Quest | 69931 | 神之門; 3000 Gil; issuer 1039940; receiver 1039969 | same | yes |
| Quest | 69945 | 燃燒的天空; issuer 1038969; receiver 1038992 | same | yes |
| Quest | 69985 | 所有的孩子們; issuer 1040478; receiver 1038588; 4000 Gil | same | yes |
| Quest | 70000 | 曉月之終途; 5000 Gil; receiver 1041189 (塔塔露) | same | yes |
| Quest | 70128 | 追尋阿珠達雅的蹤跡; 5572 Gil (70128-service) | 5572 | yes |
| Quest | 70133 | 風的領域; 3718 Gil (70133-service) | 3718 | yes |
| Quest | 70210 | 氣息的真相; 5184 Gil (70210-service) | 5184 | yes |
| Quest | 70278 | 墮入黑暗; issuer 1045482; 4063 Gil | same | yes |
| Quest | 70289 | 邁向明日的一步 (last main story quest in the roadmap) | same | yes |
| Quest | all 155 | name, nativeId, Gil, issuer, receiver, level, previous | | 1,085/1,085 |
| CFC | 783 | 異形樓閣佐特塔; territory 952; level 81/82; Content 78 | same | yes |
| CFC | 785 | 魔導神門巴別塔; territory 969; Content 80 | same | yes |
| CFC | 790 | 海德林殲滅戰; territory 995; Content 20077 | same | yes |
| CFC | 796 | 終結之戰; territory 997 | same | yes |
| CFC | 802 | 佐狄亞克殲滅戰; territory 992; level 83/84 | same | yes |
| CFC | 823 | 異界深淵月面地下溪谷; territory 1164 | same | yes |
| CFC | 964 | 澤羅姆斯殲滅戰; territory 1168; Content 20091 | same | yes |
| CFC | all 18 | name, territory, required/sync level, Content, AllowUndersized | | 108/108 |
| ENpcResident | 1041179 / 1041180 | 芝諾斯・維托爾・加爾烏斯 / 藍色的鳥 (70000-follow) | same | yes |
| ENpcResident | 1040291 / 1040252 / 1040253 | 可露兒 / 桑克瑞德 / 艾斯蒂尼安 (69913) | same | yes |
| ENpcResident | 1037646 | 納卜狄恩 | same | yes |
| EObjName | 2011959 / 2011956 | 進入點 / 指定地點 (69913) | same | yes |
| EObjName | 2013232 | 結實的桶 (70211) | same | yes |
| EObjName | 2013357 | 探索地點 (70278) | same | yes |
| EObjName | 2012116 | 亞拉戈傳送裝置 (69932) | same | yes |
| EventItem | 2003445 / 2003446 | 70211 items, ids only in STATUS | rows exist: 木製的桶 / 裝有青磷水的桶 | ids yes |
| Cutscene | 2616 / 2617 / 2618 | 69913 movies | ex4/aktkma/aktkma12110, 12120 and 12130 (AktKma121 is 69913's Id) | yes |
| BNpcName | 10456, 10453, 12586, 12365, 12054, 10298 | 佐狄亞克, 海德林, 澤羅姆斯, 高貝扎, 盧比坎特, 巴爾巴莉希亞 (observations) | same | names yes; no placement (C1) |

The roadmap counts are consistent: 155 main story quests from 69893 to 70289, and the version tags 108+10+9+9+9+7+3 add up to 155. The README's 18 CFCs map to 15 quests, and the manifest's CFC, quest and stage pairs agree with it.

## Apply-order recommendation (single list; nothing is registered or enabled)
0. **Prerequisite layer.** These are not EW patches, but the build breaks without them (C4): `expansion-handoff/duty-service/duty-service.patch`, `duty-talk-service/contact.patch`, `territory-dispatch/dispatch.patch`, `duty-turn-in/turn-in.patch`, `duty-reward-quality/quality.patch`, `duty-evidence/objective-win.patch`, `duty-physical-entry/physical.patch`, `direct-start/direct.patch`, and `hw-base/67153-service/walk.patch`. Each passes `--check` on HEAD. I did not review their content; they belong to the expansion-handoff review. Leave out `flight-currents` unless a replay needs it. The ARR `DutyQuestResults.cs` and `DutyFinalBindings.cs` are only untracked files in the main tree; commit them before the EW duty contracts can mean anything.
1. `definitions/definitions.patch` (inert proposal data).
2. The 18 `duty-results/cfc-*.patch`, **after the C3 fix**. Order does not matter. Keep them out of `duties/index.json` until C1 is resolved.
3. `abilities/01..10` (tools/ew-quest-observations; offline).
4. `70284-service/lunar.patch` (the shared base).
5. Per-quest services in story order: 69913 tower, 69929 fieldaid, 69932 moonarrival, 69945 sky, 69985 layout, 69996 omega, 70000-follow, 70070 moon, 70128 plan then scene, 70133 arrival then plan, 70207 repeat, 70208 four-sites, 70210 plan, 70211 lunarproof, 70278 red-moon.
6. Route families: arrival-routes, companions, effect-talk, encounter-routes, four-returns, multi-talk, object-branches, **then 69971-sync, which is stacked on object-branches**, object-routes, trade-routes. Apply two-objects **only after the C5 rename**. Register none of these before the C6 owner table exists.
7. Systems (outside this lane): jobs-systems and system-round2. HOLD system-round3 until C12 is fixed.
8. Skip `70481-receiver` (C11).

After each group: `git apply --check` on the then-current HEAD, a build of Reimagined.Runs for the C# groups, a JSON parse of the new data, and `tools/job_audit/check_enemy_names.py` once boss bindings exist.

## OPEN items only a live session can answer
- For each of the 18 duties: the final boss's identity and death event (which BNpcName row, per C1a), and whether that death produces the director clear `5010000` on the right quest seq.
- Whether the observed allies (C2) are spawned by the server or by the client director.
- How each of the 8 quest battles in C9 is entered, and what it contains.
- The actual dispatch, cutscenes (2616-2618 and the others), entrance visibility (2011959) and return positions that the per-quest STATUS files claim. All of these are synthetic replays (`live:false`, `synthetic:true`).
