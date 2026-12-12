# E27 lane c5-shb-optional: Shadowbringers (Quest.Expansion 3) named non-main quests

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, no git write was made. Labels: MEASURED (sheet row / file), INFERRED, OPEN.

## Result

- Scope MEASURED: Quest rows with Expansion=3 and a non-empty Name = 727. Main story (ScenarioTree row and JournalGenre 8/9/10) = 157. **Optional named = 570.** Codex `work/codex/shb-base/optional-quests` reports 727 named, 157 main, 35 job + 535 other = 570, and its per-id sets match mine exactly (compared by script: 570 of mine all inside Codex's 182+545 ids; the 157 remainder are the main ids). Codex used only as a clue.
- **Decisions: 接 (register now) 0 / 要改 12 / 先留 558.** `register.json` `quests` is empty. Reason: no optional quest has an entry in `data/story/msq/scene-map.json` (0 of 570), so scene dispatch (which scene plays for which actor at which sequence) is determined for none; and 80 of the territories they use have no NPC data in `data/original-client/npcs` (only 128-135, 137, 139-141, 145, 146, 148, 152, 153, 155, 156, 180, 351, 418 do).
- **One rule set:** Codex ships 545 disabled definitions that are all `Reachable=false` with 1,221 unresolved stages. I do not ship a second set of definitions. This lane ships only inventory + inert register + 12 drafts; Codex's inventory.json is a cross-check, not a source of values.

## Files (patch `c5-shb-optional.patch`, new files only, `git apply --check` from repo root passes)

All under `data/original-client/quests/e27-shb-optional/`: `register.json`, `inventory.json` (570 quests), `drafts/<id>.json` (12), `check_e27_shb_optional.py`, `test_e27_shb_optional.py`. No HOOKS.md: nothing needs a hook.
Switches: none; inert. `registered`/`enabled`/`live` are false and the checker proves no file in src/ or work/original-client-run names the folder.
Lane-folder only (not in the patch): `build_shb_optional.py` (generator, `python -I -B -X utf8 build_shb_optional.py <repo> <out>`), `make_patch.py`.

## Decision per group (570)

| group (rule: JournalGenre name; INFERRED grouping) | n | 接 | 要改 | 先留 | dominant blocker (MEASURED counts in inventory.json) |
|---|---|---|---|---|---|
| side chains (支線任務：...) incl. 風脈泉 (aether current) rewards 27 | 264 | 0 | 0 | 264 | all in unserved territories (安穆・艾蘭 etc.); 206 need a closed capability |
| daily (日常任務, beast-tribe dailies) | 84 | 0 | 0 | 84 | all unserved territory; 38 closed capability |
| job / new-job / Ishgard rebuilding side chain (騎士.. 絕槍戰士, 舞者, 青魔道士, 重建伊修加爾德) | 63 | 0 | 12 | 51 | 12 drafts = served territory + talk-only (see below); 37 unserved territory, 4 quest battle |
| role quests (職能任務：漆黑之章, 防護/治療/物理/魔法, 職能劇情) | 26 | 0 | 0 | 26 | unserved territory (813-820, 873-876...), 8 quest battles, eobj/event-enemies |
| raid / alliance unlock chain (伊甸 18 + 同盟者 2) | 20 | 0 | 0 | 20 | 11 instance duties; no `instanceContentUnlock` reward is carried by any of the 570 rows (reward column empty), so the duty unlock link is OPEN |
| 劇情任務 (夢境 chain, 夜之民/石碑, 矮人戰車) | 24 | 0 | 0 | 24 | unserved territory 813-817, 889-894 |
| 天佑女王 (Bozja, 40), 寄葉異聞 (20), 神兵武器 (6), 虛無界再生計畫 (3), 中庸工藝館 (2), 拂曉回歸外傳 (1), no-genre (17, incl. 水晶都理符開放 69138, 莫雯卓越商會 69139 custom-delivery-like) | 89 | 0 | 0 | 89 | unserved territory (88; the 1 exception 69286 is eobj-interact) |

Feature unlocks: only `Quest` reward-column unlocks exist for 27 quests (風脈泉, 啦哩吼 emote 69095, 技巧舞步 / 續劍 actions). The aether-current rewards belong to lane c5-shb-currents (its stage is empty); I do not duplicate them. Custom-delivery quests: no JournalGenre in the sheet names them; 69139 is the only candidate by name (INFERRED) and it is in territory 820, not served.

Closed capabilities needed across the 570 (MEASURED from ToDo/instruction columns): eobj-interact 362, event-enemies 106, instance-duty 23, emote 18, quest-battle 16; cutscene (served) 110.

## The 12 drafts (要改): territory served, no closed capability, no quest battle, no duty

68746 堅守之物, 68752 精誠所至，金石為開, 68761 另一位絕槍戰士, 68762 向新天地邁進, 69384, 69385, 69428, 69429, 69430 (重建伊修加爾德: 沉睡於工坊的陳舊工具 .. 經過打磨的匠人工具), 70309, 70310, 70313 (青魔道士: 拯救客源, 霧鬚王的左右手, 黃金鬥士的誕生).
Why not registered (all MEASURED): no scene-map entry; scripts have 4-6 scenes with menus and system talk (69429/69430 contain a craft/menu loop), so structure alone does not fix the dispatch; speaker keys `STUDIOCRAFTSMAN03848`/`DENYSE`/`ROWENA` have "no data join" in data/story/scenes. Each draft's `previousNotPlayable` lists predecessors not in playable.json (main-story or role quests), so none is reachable in normal play anyway. Territory 418 NPC placement for the 69384 chain is exact (base+instance in data/original-client/npcs/418.json). 70311 (青魔道士) also needs eobj-interact, so it is not drafted.

## What was run

- `build_shb_optional.py` in scratch (output outside the repo): 570 inventory rows, 12 drafts; asserts name, level and previous quests against the Quest sheet (Quest.exh hash pinned by tools/story/tc-layout.json) and the ENpcResident names.
- `check_e27_shb_optional.py`: FAIL 0 on the generated data and on the patch applied into an empty scratch repo. It re-derives the optional set from the sheet, compares names/levels verbatim, place names, the npcData flags, the registrable rule, draft inertness and code non-use.
- `test_e27_shb_optional.py`: passed 10, failed 0 (shipped data passes + 9 planted mistakes each caught: name, level, dropped quest, registered flag, forced registrable, place name, npcData flag, active draft, draft name).
- `git apply --check work/e27/lanes/c5-shb-optional/c5-shb-optional.patch` from the repo root: passes. Not run: .NET host, any suite runner, any game or server.

## Shortest live measurement for the open item (scene dispatch)

Test-grant 69208 (the predecessor of 69384; confirm it in the Quest sheet) in territory 418, talk to 機工坊的技師 / 內耶馬爾 / 妮米 and record which scene ids the client requests per actor and sequence (the existing event_flow log). That fixes dispatch for the 69384, 69385, 69428-69430 chain in one session; the Blue Mage chain 70309-70313 needs 69530 and 69318 granted in territory 131.

## Owner decisions (conservative default taken)

1. Territory data for 813-817, 819, 820 etc. (the new Shadowbringers fields and Crystarium): default is to keep all of them closed until NPC placement data exists; no inventing.
2. Whether Bozja (天佑女王, 40) and Eden raid quests belong to the 7.3 scope at all: default 先留.
3. Instance-duty unlock links for the raid chain: default OPEN.
4. Whether aether-current and custom-delivery quests should be tracked by a separate lane: default no duplication here.
