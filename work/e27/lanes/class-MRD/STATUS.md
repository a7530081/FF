# Lane class-MRD (斧術士 class quests Lv5-30), E27 patch lane

Static data only. Nothing was run in the client, no server or listener was started, nothing in the main tree was touched (only this folder was written).
Labels: MEASURED (file:line / sheet row), INFERRED, OPEN.

## Result in one line

None of the seven class quests 65849-65855 can be registered today: every one needs a capability that is not in `event_flow.SUPPORTED_CAPABILITIES`
(`work/original-client-run/event_flow.py:374` = guild-join, scene-zone-move, hand-over, cutscene; MEASURED). So `register.json` has an EMPTY `register` list
and a `blocked` list with the exact blockers. The definition files are still delivered (inert) so that the work is ready when a capability opens.

## Patches (both apply with plain `git apply`; `git apply --check` passes for each and for both together, at HEAD c48625f + the writer's uncommitted edits)

1. `01-data-e27-class-MRD.patch`: 8 NEW files in `data/original-client/quests/e27-class-MRD/`: `65849.json` ... `65855.json`, `register.json`.
   Each quest file = the unchanged `definitions-e25d.json` entry (the checker enforces that) + one extra key `e27` (enabled/registered/live all false, closed capabilities,
   per-step blockers with local data rows, corrections). Nothing in the repo reads this folder (grep for `e27-class` finds no loader): inert until registered.
2. `02-tools-check-class-MRD.patch`: 4 NEW files in `tools/e27/class_mrd/`: `mrd_common.py`, `build_class_mrd.py` (regenerates the data files into a given --out dir, never in place),
   `check_class_mrd.py` (the checker), `test_check_class_mrd.py` (14 tests).

Switches: none. Everything is default-off/inert. No shared file (`playable.json`, `event_flow.py`, C#) is edited.

## Blockers per quest (all MEASURED from class-MRD-WAR.json, scenes/*.json, npcs/*.json, range-triggers.json, Level sheet unless marked)

| Quest | Closed capability | Exact blocker with local rows |
|---|---|---|
| 65849 豪傑的試練與責任 Lv5 | eobj-interact, quest-battle, scene order | seq 3 / 5: Heavy Swing (Action 31) on EObj 堅硬的岩石 2001480-82 and 2001483-85 (client-layout instances 4013496-98 and 4013503/05/06, territory 134). seq 9: EObj 2000284 巨型陸蟹的巢穴 (instance 3629570, 135). seq 10 enter-area: event range Level row 4021195 (135, cylinder [155.897,34.761,95.788] r 8.496, `range-triggers.json`), the range packet and server effect OPEN. Quest battle 25 (territory 262): entry scenes 32/33 are order-dp only, which sequence plays them OPEN (INFERRED seq 10). Steps 1-6, 8, 9 scene numbers are order-dp (not measured). |
| 65850 斧術的基石 Lv10 | event-enemies | seq 1 ordinary kill 嬰猴 (BNpcName 408, sheet name verified, base 5, step text names it; ConditionType 1 read as BNpcName is INFERRED). 13 legacy_layout_candidate points in 135, all 13 inside the todo area, Lv8. seq 3: click EObj 2000286 翻倒的貨車 (instance 3633019, 134) then 4 event enemies Level rows 3633023, 4087070-72 (134, map 15, type 9, object BNpcBase 2), name 平原闊步龍 (BNpcName 965, sheet verified, step text names it, base-to-name pairing INFERRED via Garland). Scene numbers for seq 2 / report are speaker-join / structure. |
| 65851 斧術的基石 Lv10 (twin) | event-enemies | same as 65850 with EObj 2000287 (instance 3633020) and Level rows 3633026, 4087073-75. |
| 65852 斧刃之聲 Lv15 | eobj-interact, event-enemies, scene order | seq 2 whistle at EObj 2000288 指定地點 (Level row 3633634 type 45, instance 3633634, territory 138 [99.231,-14.297,141.886], `questUses` 65852 seq 2): what a "whistle" is (emote / action / click) OPEN. Event enemy 帕崔帕坦豹 (BNpcName 966 sheet verified, base 28, Level row 3633691 [93.492,-13.843,150.939]). seq 5 Heavy Swing on EObj 2001486 沉重的巨岩 (instance 4031426). Scenes of seq 1/4/5/6 order-dp. |
| 65853 移動山脈庫加塔 Lv20 | event-enemies, quest-battle, scene order | seq 5: click 西蓋爾德的水袋 2000289 / 皮包 2000290 (instances 3633699, 3633701; event items 2000525/2000526) then 4 event enemies base 12, Level rows 3633780, 3633781, 3633884, 3633885; name 禿鷲 (13) exists in the 138 ambient set with base 12 but NO local text or kill binding names the quest enemy: OPEN. NPC 1002684 索爾克維布 (seq 6) has no placement in the definition. Quest battle 26 (territory 263), entry scene 12 order-dp. |
| 65854 突破阻隔 Lv25 | quest-battle, scene order | Only quest battle 27 (territory 264, entry scene 2 order-dp, caller sequence unknown) plus seq 2 (NPC 1002685 at 135 [-235.337,-0.283,675.367], placed) with NO scene mapping (`scenes/65854.json` stepsWithoutMapping [2]). No kill, no EObj. The closest to servable: needs a scene decision and a battle. |
| 65855 斬斷宿怨之日 Lv30 | eobj-interact, event-enemies, quest-battle, scene order | seq 3-5: click EObj 2000296/97/98 (instances 3631743, 3631815, 3631817) then an event enemy at Level rows 3631814 / 3631816 / 3631818 (one per seq); listener base is 9 but the Level objects are 12 / 2 / 179 and base 9 has no BNpcName: enemy identity OPEN, so the content stays closed. seq 6 EObj 2000299 (instance 3631819). Quest battle 28 (territory 265), entry scene 19 order-dp. Reward 戰慄 (Action 40) comes with it. |

Also OPEN for all: the optional-reward choice window (5 optionalItems on every quest) and EXP amounts (only ExpFactor 400 is a sheet value).

## Corrections found against Codex work/codex/arr-base/round2-fixes/jobs (and e25d data); each is re-derived by the checker, a stale one fails it

- starter (all MRD 65847 data): AGREES with local data (chain ids, 布拉烏托塔 1000926 / 威爾恩茲恩 1000927, hunts 417 x2 / 392 x2 / 49 x1 = sheet ToDoQty, counters, zones from the spawn datasets, BNpcName verbatim from the sheet).
- advance (65849-65852): ids, levels, prerequisites (Any/All), goal seq sets, talk/report targets, Skill 46, system rewards AGREE. Differences:
  1. 65850/65851 seq 1: Codex Count 3 for 嬰猴; sheet ToDoQty is 1 and no counter maximum is given (MEASURED). Count 3 has no source.
  2. 65850/65851 seq 3: four listener Level rows, Codex keeps one. `spawn-groups-e25d.json` also lists 4 placements but all with the first row (collapsed). Whether all four or any one must die is OPEN.
  3. 65849 seq 3: Codex targets include EObj 2001493, which sits on the positions of 2001483-85 (the seq 5 rocks); seq 3 area targets are 2001480-82 only (MEASURED).
  4. 65849 seq 10: Codex uses Level row 4021393 (type 51 map-range marker, r 203); the event range row is 4021195 (INFERRED which one the client tests).
  5. 65852 seq 5: Codex Action 0; the ToDo text says 重劈 (Action 31).
  6. 65852 seq 2: Codex has only the enemy death; the step also has the whistle EObj 2000288 (see table).
  7. 65853 and 65855 (outside the Codex range): spawn-groups-e25d collapses four rows to one (65853 seq 5) and binds seq 4 and 5 of 65855 to seq 3's row 3631814 (listener rows are 3631816 / 3631818).
- The planning note `work/e26/plan/class-MRD.md` says 65847 seq 2 hunts are "x2 / x2 / x1": agrees with the sheet (the 65848 twin is x2/x2/x2).

## What I ran (all read-only, scratch outside the repo)

- `check_class_mrd.py --root <repo> --defs <patched folder>`: 595 checks, 0 errors, 15 OPEN, with the TC BNpcName / Level sheets read through the repo's `tools/job_audit/local_excel.py`.
- `test_check_class_mrd.py`: 14 tests, OK (served-capability literal parse, shipped files pass, register empty and every quest blocked, files inert, builder output byte-identical to the shipped files,
  all 10 corrections still true, event enemy Level rows/BNpcName from the sheet, 嬰猴 spawn points inside the todo area, EObj placements, and 6 negative tests: wrong quest name, misplaced NPC, wrong kill name,
  enabled flag / register edit, dropped blocker).
- `git apply --check` for both patches separately and together, then applied into an empty scratch folder and the content compared with the source (identical modulo CR/LF: git on this machine writes CRLF) and the tests rerun there.

Not run: `tools/job_audit/check_enemy_names.py` (it checks playable enemies; no quest here is playable), the .NET build or C# tests (no C# touched), `work/e14/run-suites.sh`, anything needing the client or a server.

## Questions only a live session can answer

1. Which scene (and Talk target) does a click on a quest EObj (rocks 2001480-85, wagons 2000286/87, whistle spot 2000288) play, and does the client draw these EObjs itself at the layout instances?
2. Is a Heavy Swing on 堅硬的岩石 / 沉重的巨岩 a normal combat action against an EObj target (needs credit through an action packet) or only a click?
3. What is the "whistle" at 指定地點 (65852)? Emote, action or interaction?
4. For 65850/51 seq 3 and 65853 seq 5: how many of the four spawned enemies must die (ToDo quantity is not given)?
5. Quest-battle entry: which sequence/NPC plays the YesNoQuestBattle scene (25: scene 33, 26: scene 12, 27: scene 2, 28: scene 19)?
6. Do the 13 ambient 嬰猴 (Lv8, legacy layout) exist in the 7.3 client near 盲鐵坑道 or does the quest rely on the event spawn?
7. 65855 enemy identity (listener base 9 vs Level objects 12 / 2 / 179).
