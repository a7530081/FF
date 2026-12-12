# E27 lane x-ew-1: Endwalker (曉月之終途) main story, slice 1 of 4 (positions 1-39, quests 69893 .. 69931)

ENGINEERING DATA AND CHECKS ONLY. Nothing was played in the original client, no server/listener/game was started, no build, no repo git write. HEAD at build time 6c1f9cba (the register records it). Labels: MEASURED (sheet row / file:line / command output), INFERRED, OPEN.

## 1. Result

| item | count |
|---|---|
| quests in slice 1 | 39 (positions 1-39 of 155; next slice starts at 69932) |
| resolved = registered in `register.json` `quests[]` | **0** |
| open | **39** (all have the territory blocker, section 4) |
| definition drafts (only served capabilities; `registered:false`, `enabled:false`) | 6: 69903, 69911, 69912, 69914, 69915, 69918 |
| only blocker = missing territory NPC data (`onlyTerritoryBlocked`) | 2: 69912 總督的判斷 (957 薩維奈島, 987 正廳) and 69915 歡喜的顏色 (962 舊薩雷安, 963 拉札漢), both scene map complete/speaker-join |
| closed capability (quest counts) | eobj-interact 33 (15 of them arrival-only, `onlyAreaBlocked`), event-enemies 7, instance-duty 2, quest-battle 2, emote 1 (69904) |
| other blocker kinds (quest counts) | scene-dispatch-open 21, scene-dispatch-inferred 13, script-kind-unverified 19, kill-binding-open 7, standby-step 6 |

## 2. Method (MEASURED unless marked)

- Order: Quest sheet (named_tables exd, `tools/story/tc-layout.json`, Quest.exh sha256 asserted) rows with `Expansion = 4` and `JournalGenre` 11 (曉月之終途, 108) or 12 (嶄新的冒險, 47) that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id) = 155 quests. Asserted: no quest precedes one of its PreviousQuest rows; the set equals the projection `inMsq` set of expansion 4 (`data/story/quests/quests/*.json`); only external prerequisite 69602. Same method as work/e26/plan/msq-c.md and lanes x-sb-2 / x-hw-3.
- Split: `divmod(155, 4)` -> sizes 39, 39, 39, 38 (first slices take the remainder, same rule as x-sb-2/x-hw-3). Slice 1 = positions 1-39. `register.slice.nextSliceFirst` = 69932 so a sibling lane using another rule shows up.
- Clues only: `work/codex/ew-base/routes/main.json` (155 ids, identical order: `orderCheck.equalsCodexMainJson` true), `work/codex/ew-base/quest-status.json` (Codex ability tags kept per quest as `clueCodex`/`clueCodexExtra`, never as a value; Codex status of all 39 is OPEN, MEASURED by script). Codex `work/codex/ew-base/definitions` also holds disabled proposals for the same quests (xrev-曉月-a: 155/155 `enabled:false`); this lane's drafts duplicate that scope and do not reuse Codex values, `work/e27/lanes/xrev-曉月-a/REVIEW-FOR-CODEX.md` (C1, C6, C8, C9). No other e27 lane defines any of these 39 quests: word-bounded grep of the 39 ids over `work/e27/lanes/**/*.json` and `*.patch` hits only `c5-sys-achievements` (69915 as an achievement completion key) and x-ew-1 itself; `xrev-曉月-b` names no slice-1 id. Sibling x-ew-2 starts at position 40 with `previousSliceLast` 69931 (MEASURED in its patch), so the boundaries agree.
- Names, levels, previous chains, issuer/receiver/step ENpc names: asserted against Quest and ENpcResident by the builder and re-derived by the checker. TC verbatim.
- Capabilities (repo rule `work/e25d/tools/build_playable_e25d.py`): interact-eobj / wait-at-location / investigate / enter-area (Level type 51 PopRange) = `eobj-interact`; BNpcBase enemies = `event-enemies`; scene `trade` = `hand-over`; cutscene list = `cutscene`; ToDo text with 情感動作 = `emote`; QUESTBATTLE = `quest-battle`; INSTANCEDUNGEON = `instance-duty`. Rule source MEASURED `work/e25d/tools/build_playable_e25d.py:81` EOBJ_TYPES. Served set MEASURED `src/Reimagined.Runs/ClientQuests.cs:105` FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene; hand-over additionally needs OF_QUEST_ALLOW_HANDOVER=1 (`src/Reimagined.OriginalFront/QuestHost.cs:118`, `ClientQuests.cs:104`). The cutscene switch named by x-sb-2 (OF_SCENES_NEW) was not re-checked by this lane.
- **Arrival**: the brief lists "arrival/scene-zone-move" as served. I read that as scene-zone-move (served). A quest-area arrival (enter-area / wait-at-location) is NOT in FrontServedCapabilities; the arrival rule is `RunService.QuestRange.cs` behind `OF_QUEST_RANGE` (default off) and `data/original-client/quests/range-triggers.json` has 91 rows, none for a slice quest (its quest ids end at 69421; MEASURED). So the 15 arrival-only quests stay closed with blocker `eobj-interact (area-only)`.
- Extra blockers added by this lane: `script-kind-unverified` = the quest's decoded script (`data/story/scenes/<id>.json`) uses a step kind that occurs in no script of the 187 quests in `data/original-client/quests/playable.json` (MEASURED set difference; the set is `register.playableScriptKinds`; whether the server must answer those kinds is OPEN). New kinds in this slice: plandef, quest_effect, quest_progress, sequential, sync, tutorial, work, event_picture, minigame (69899), move, short_talk, mount/play (69910), gimmick (69927), popup_message; `standby-step` for ToDo standingBy steps; `kill-binding-open` when a kill target is BNpcBase only (no BNpcName/placement evidence, AGENTS rule).
- Duties / solo instances (MEASURED ContentFinderCondition rows, Column1 = TerritoryType, Column3 = content value, Column43 = name, Column17/18 = level):
  - 69913: INSTANCEDUNGEON 78 = CFC 783 異形樓閣佐特塔, TerritoryType 952 (m5d1 佐特塔), Lv 81/82.
  - 69931: INSTANCEDUNGEON 80 = CFC 785 魔導神門巴別塔, TerritoryType 969 (m5d2 巴別塔), Lv 83/84.
  - 69919: QUESTBATTLE 5051: no QuestBattle sheet row (sheet rows 0-200). CFC 812 踏破風雪 has Column3 = 5051 and Column1 = 1010 (ec028, PlaceName 偉大冰原), Lv 82/82. That this is the solo instance the instruction opens is INFERRED.
  - 69930: QUESTBATTLE 5045: CFC 793 無盡寒夜, Column3 = 5045, Column1 = 1011 (ec029, PlaceName 加雷馬), Lv 83/83; INFERRED the same way.
  - All four: no boss/enemy BNpcName binding and no spawn data (xrev-曉月-a C1/C9 agree). OPEN.

## 3. Delivery, switches, checker

`work/e27/lanes/x-ew-1/x-ew-1.patch`: 12 NEW files, all under `data/original-client/quests/e27-x-ew-1/`: `register.json`, `inventory.json` (all 39 quests, steps, targets, territories, scene map, content rows, blockers), 6 draft definitions `<id>.json` (schema `e27-x-ew-1-definition-draft/1`), `inventory.md`, `territories.md`, `build_xew1.py` (regenerates everything read-only: `python -I -B -X utf8 build_xew1.py <repo root> <out dir>`), `check_xew1.py`. It modifies nothing.

Switches: none needed. Nothing in the front or host reads `e27-x-ew-1/`; `register.json` has `registered/enabled/live` false and `quests: []`, so the patch is inert until an integrator registers a quest. No HOOKS. Lane-local helpers (not in the patch): `build_xew1.py`, `check_xew1.py`, `make_patch.py` (regenerates into a scratch dir and writes the patch).

Checker: after apply, `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-x-ew-1/check_xew1.py --selftest` (env `XEW1_ROOT` / `XEW1_DIR` override). Re-derives the 155-quest order and slice 1 from the sheets; checks names, levels, previous chains, ENpc names, slice boundaries, CFC rows of every duty/solo instance, inertness, that no draft carries a closed capability/QB/duty, that the unserved claim equals the missing `data/original-client/npcs/<t>.json`, and that nothing is already in playable.json. It also re-derives `scriptKindsBeyondServed`, the script-kind and standby blocker flags and `playableScriptKinds`. 14 planted mistakes must be caught.

What I ran (MEASURED output):
- builder into scratch: `slice 39 registered [] drafts [69903, 69911, 69912, 69914, 69915, 69918]`
- `git apply --check work/e27/lanes/x-ew-1/x-ew-1.patch` from the repo root: OK
- patch applied with `git apply` into an empty scratch directory (a scratch `git init`, outside the repo), checker there with the default lane-folder path (only XEW1_ROOT set): `check_xew1: 0 failures, 14 selftests caught`
- not run: any Codex tool, any suite, server, client, `check_enemy_names.py` (no monster bound).

## 4. Territories not served (once for the slice; TerritoryType rows)

13 of 16 territories have no `data/original-client/npcs/<id>.json` and no served-index row. 129, 198, 351 are served (ARR towns/indoor).

| TerritoryType | bg | bgPath | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|---|
| 129 | s1t2 | ffxiv/sea_s1/twn/s1t2/level/s1t2 | 利姆薩・羅敏薩下層甲板 | yes | town | 69893,69917 |
| 198 | s1e4 | ffxiv/sea_s1/evt/s1e4/level/s1e4 | 提督室 | yes | indoor | 69917 |
| 351 | l1e1 | ffxiv/lak_l1/evt/l1e1/level/l1e1 | 石之家 | yes | indoor | 69893 |
| 621 | g3f3 | ex2/01_gyr_g3/fld/g3f3/level/g3f3 | 基拉巴尼亞湖區 | NO | None | 69917,69918,69919 |
| 737 | g3d2_event | ex2/01_gyr_g3/dun/g3d2/level/g3d2 | 阿拉米格王宮 | NO | None | 69918 |
| 952 | m5d1 | ex4/02_mid_m5/dun/m5d1/level/m5d1 | 佐特塔 | NO | None | 69913 |
| 956 | k5f1 | ex4/03_kld_k5/fld/k5f1/level/k5f1 | 迷津 | NO | None | 69897,69898,69899,69900,69901,69902 |
| 957 | m5f1 | ex4/02_mid_m5/fld/m5f1/level/m5f1 | 薩維奈島 | NO | None | 69904,69905,69906,69907,69908,69909,69910,69911,69912,69913,69914 |
| 958 | m5f2 | ex4/02_mid_m5/fld/m5f2/level/m5f2 | 加雷馬 | NO | None | 69919,69920,69921,69922,69923,69924,69925,69926,69927,69928,69929,69930,69931 |
| 962 | k5t1 | ex4/03_kld_k5/twn/k5t1/level/k5t1 | 舊薩雷安 | NO | None | 69893,69894,69895,69896,69897,69902,69903,69904,69913,69915,69916,69917 |
| 963 | m5t1 | ex4/02_mid_m5/twn/m5t1/level/m5t1 | 拉札漢 | NO | None | 69914,69915 |
| 969 | m5d2 | ex4/02_mid_m5/dun/m5d2/level/m5d2 | 巴別塔 | NO | None | 69931 |
| 987 | k5e1 | ex4/03_kld_k5/evt/k5e1/level/k5e1 | 正廳 | NO | None | 69894,69895,69903,69904,69912,69913,69917 |
| 1010 | ec028 | ex4/02_mid_m5/btl/m5b1/level/m5b1 | 偉大冰原 | NO | None | 69919 |
| 1011 | ec029 | ex4/02_mid_m5/fld/m5f2/level/m5f2 | 加雷馬 | NO | None | 69930 |
| 1024 | m5e3 | ex4/02_mid_m5/evt/m5e3/level/m5e3 | 神門之間 | NO | None | 69931 |

Instance territories among them: 952 and 969 (dungeons CFC 783/785), 1010 and 1011 (solo CFC 812/793), 1024 神門之間 (m5e3, used by 69931 after the 巴別塔; role OPEN), 737 阿拉米格王宮 (g3d2_event, 69918; role OPEN). Field/town zones to serve first for this slice: 962 舊薩雷安, 987 正廳, 956 迷津, 957 薩維奈島, 963 拉札漢, 958 加雷馬, 621 基拉巴尼亞湖區.

## 5. Per-quest inventory (generated, `inventory.md`)

`(BNpcBase)` = kill target without BNpcName binding, `(EObj)` = interactable object, `*` = territory without NPC data, step `area` = arrival at a PopRange/Level type 51 location, 255 = report step.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 69893 | 揚帆遠航 | 80 | 69602 | 阿爾菲諾 -> 可露兒; 塔塔露 / 塔塔露 / 可露兒 / 塔塔露 | 129,351,962* | 1:talk 2:area+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 2 | 69894 | 舊薩雷安 | 80 | 69893 | 可露兒 -> 可露兒; 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 / 古・拉哈・提亞 / 可露兒 | 962*,987* | 1:talk 2:talk 3:area+talk 4:area+talk 5:area+talk 6:area+talk 7:area+talk 8:area+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,territory-not-served,unserved-capability |
| 3 | 69895 | 答案盡在知識之都 | 80 | 69894 | 可露兒 -> 可露兒; 可露兒 / 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 可露兒 | 962*,987* | 1:talk 2:area 3:interact-eobj 4:interact-eobj 5:interact-eobj 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 4 | 69896 | 稍作休憩 | 80 | 69895 | 阿莉塞 -> 阿莉塞; 阿莉塞 / 伊爾杜瓦茲 / 皮隆狄艾爾 / 阿莉塞 / 迪康 / 阿莉塞 / 指定地點(EObj) / 指定地點(EObj) / 指定地點(EObj) / 阿莉塞 / 阿莉塞 | 962* | 1:talk 2:talk 3:talk 4:interact-eobj 5:interact-eobj 6:interact-eobj 7:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,territory-not-served,unserved-capability |
| 5 | 69897 | 謎題重重的迷津 | 80 | 69896 | 阿莉塞 -> 可露兒; 可露兒 / 阿莉塞 / 可露兒 / 可露兒 / 多斌 / 蒂芙 / 艾倫維爾 / 倪路佐佐 / 可露兒 / 倪路佐佐 | 956*,962* | 1:talk 2:talk 3:talk 4:area+talk 5:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,territory-not-served,unserved-capability |
| 6 | 69898 | 搬來搬去的資料 | 80 | 69897 | 可露兒 -> 阿爾菲諾; 艾倫維爾 / (BNpcBase) / (BNpcBase) / 斑灰鼠 / (BNpcBase) / (BNpcBase) / 斑灰鼠 / 艾倫維爾 / 阿爾菲諾 | 956* | 1:talk 2:area+kill 3:talk 4:area+kill 5:talk 6:area 7:talk 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | kill-binding-open,scene-dispatch-inferred,territory-not-served,unserved-capability |
| 7 | 69899 | 由上向下 | 80 | 69898 | 阿爾菲諾 -> 阿爾菲諾; 保管院的導覽員 / 雅・修朵拉 / 指定地點(EObj) / 阿爾菲諾 | 956* | 1:talk 2:talk 3:area 4:area 5:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,territory-not-served,unserved-capability |
| 8 | 69900 | 中環 | 80 | 69899 | 阿莉塞 -> 雅・修朵拉; 指定地點(EObj) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 阿爾菲諾 / 指定地點(EObj) / 雅・修朵拉 | 956* | 1:interact-eobj+kill 2:interact-eobj+kill 3:talk 4:interact-eobj 5:area 6:area 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | kill-binding-open,scene-dispatch-inferred,territory-not-served,unserved-capability |
| 9 | 69901 | 使魔與薩雷安人 | 80 | 69900 | 阿莉塞 -> 阿爾菲諾; 雅・修朵拉 / 阿爾菲諾 / 雅・修朵拉 / 阿爾菲諾 / 阿莉塞 / 雅・修朵拉 / 阿爾菲諾 | 956* | 1:talk 2:talk 3:area+standby+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,standby-step,territory-not-served,unserved-capability |
| 10 | 69902 | 隱隱若現的道標 | 80 | 69901 | 阿莉塞 -> 雅・修朵拉; 雅・修朵拉 / 雅・修朵拉 | 956*,962* | 1:talk 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 11 | 69903 | 真正的賢明之人 | 80 | 69902 | 阿莉塞 -> 可露兒; 阿爾菲諾 / 阿莉塞 / 阿爾菲諾 / 阿梅莉安絲 / 阿爾菲諾 / 阿莉塞 / 阿爾菲諾 / 可露兒 | 962*,987* | 1:talk 2:talk 3:talk 4:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,script-kind-unverified,territory-not-served |
| 12 | 69904 | 薩維奈的搖擺之旅 | 80 | 69894 | 桑克瑞德 -> 桑克瑞德; 琪特 / 指定地點(EObj) / 琪特 / 琪特 / 艾斯蒂尼安 / 琪特 / 尤里安傑 / 琪特 / 桑克瑞德 / 琪特 | 957*,962*,987* | 1:talk 2:interact-eobj 3:area+talk 4:area+standby+talk 5:talk 6:talk 255:talk | cutscene,emote,eobj-interact,hand-over (emote,eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,standby-step,territory-not-served,unserved-capability |
| 13 | 69905 | 微風吹拂的海濱 | 80 | 69904 | 桑克瑞德 -> 摩提夏; 喀爾扎爾 / 摩提夏 | 957* | 1:area 2:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 14 | 69906 | 請買些海產吧 | 80 | 69905 | 摩提夏 -> 桑克瑞德; 摩提夏 / 麥如恩納 / 摩提夏 / 娜休林 / 摩提夏 / 巴扎瑪 / 摩提夏 / 摩提夏 / 桑克瑞德 | 957* | 1:talk 2:talk 3:talk 4:talk 5:area+talk 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,territory-not-served,unserved-capability |
| 15 | 69907 | 神祇居住的宮殿 | 80 | 69906 | 艾斯蒂尼安 -> 摩提夏; 指定地點(EObj) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 摩提夏 / 摩提夏 / 勘伽 / 哈孜維怛 / 摩提夏 | 957* | 1:interact-eobj 2:interact-eobj 3:area+kill 4:talk 5:talk 6:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | kill-binding-open,scene-dispatch-inferred,script-kind-unverified,territory-not-served,unserved-capability |
| 16 | 69908 | 代米爾遺烈鄉 | 80 | 69907 | 摩提夏 -> 尼答娜; 尼答娜 / 尼答娜 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 醉醺醺的迪帕 / 尼答娜 | 957* | 1:area 2:talk 3:talk 4:talk 5:talk 6:talk 7:talk 8:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,territory-not-served,unserved-capability |
| 17 | 69909 | 投向拉札漢的陰影 | 80 | 69908 | 尼答娜 -> 尼答娜; 尼答娜 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 尼答娜 / 尼答娜 / 指定地點(EObj) / 尼答娜 / 尼答娜 | 957* | 1:kill+talk 2:talk 3:talk 4:interact-eobj 5:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | kill-binding-open,scene-dispatch-inferred,territory-not-served,unserved-capability |
| 18 | 69910 | 巨膽石與少年 | 80 | 69909 | 尼答娜 -> 澤伊努哈; 瓦爾桑 / 瓦爾桑 / 納卜狄恩 / 庫提尤 / 伊穆胡狄 / 瓦爾桑 / 騎乘用的恆娑鳥 / 星戰士團的馴獸人 / 澤伊努哈 | 957* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,territory-not-served,unserved-capability |
| 19 | 69911 | 護魂靈鱗 | 80 | 69910 | 澤伊努哈 -> 桑克瑞德; 尼答娜 / 尼答娜 / 星戰士團的監視兵 / 桑克瑞德 | 957* | 1:talk 2:talk 3:talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 20 | 69912 | 總督的判斷 | 80 | 69911 | 桑克瑞德 -> 桑克瑞德; 瓦爾桑 / 桑克瑞德 / 桑克瑞德 | 957*,987* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 21 | 69913 | 拂曉出征 | 81 | 69903,69912 | 可露兒 -> 桑克瑞德; 納卜狄恩 / 指定地點(EObj) / 桑克瑞德 | 952*,957*,962*,987* | 1:talk 2:interact-eobj 3:area 4:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 78 = CFC 783 異形樓閣佐特塔 (T952) | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 22 | 69914 | 龍騎士的迷茫，龍族的訴說 | 81 | 69913 | 桑克瑞德 -> 阿莉塞; 星戰士團的門衛 / 艾斯蒂尼安 / 擔任導覽員的星戰士 / 艾斯蒂尼安 / 巡視中的星戰士 / 艾斯蒂尼安 / 警備中的星戰士 / 艾斯蒂尼安 / 雲使宮的官員 / 艾斯蒂尼安 / 阿莉塞 | 957*,963* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,territory-not-served |
| 23 | 69915 | 歡喜的顏色 | 81 | 69914 | 阿爾菲諾 -> 歐吉卡・岑吉卡; 阿莉塞 / 阿莉塞 / 阿爾菲諾 / 阿莉塞 / 可露兒 / 歐吉卡・岑吉卡 | 962*,963* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 24 | 69916 | 薩雷安魔法大學 | 82 | 69915 | 可露兒 -> 蒙蒂謝涅; 阿莉塞 / 可露兒 / 興奮的魔法大學學生 / 奇伊・阿里亞珀 / 冷靜的魔法大學學生 | 962* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:area | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 25 | 69917 | 八方馳援 | 82 | 69916 | 可露兒 -> 勞班; 古・拉哈・提亞 / 勞班 | 129,198,621*,962*,987* | 1:talk 2:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 26 | 69918 | 伊爾薩巴德救援隊 | 82 | 69917 | 馬克西馬 -> 阿爾菲諾; 阿拉米格解放軍衛兵 / 雅・修朵拉 / 阿・盧恩・神納 / 希卡爾多 / 莉瑟 / 露琪亞 / 其日娜 / 馬克西馬 / 阿爾菲諾 | 621*,737* | 1:talk 2:standby+talk 3:standby+talk 4:standby+talk 255:talk | cutscene,hand-over (none) | - | open/- | scene-dispatch-open,standby-step,territory-not-served |
| 27 | 69919 | 踏破風雪 | 82 | 69918 | 塔塔露 -> 阿莉塞; 加隆德煉鐵廠飛行員 / 加隆德煉鐵廠飛行員 / 阿爾菲諾 / 加隆德煉鐵廠飛行員 / 雅・修朵拉 / 加隆德煉鐵廠飛行員 / 古・拉哈・提亞 / 加隆德煉鐵廠飛行員 / 露琪亞 / 加隆德煉鐵廠飛行員 / 阿莉塞 / 加隆德煉鐵廠飛行員 | 621*,958*,1010* | 1:talk 2:area+talk 3:talk 4:talk 5:talk 6:talk 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5051 = CFC 812 踏破風雪 (T1010) | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 28 | 69920 | 冰原上的足跡 | 82 | 69919 | 艾馬內蘭 -> 青草色衣服的少女; 艾馬內蘭 / 阿莉塞 / 指定地點(EObj) / 青草色衣服的少女 / 指定地點(EObj) / 青草色衣服的少女 | 958* | 1:talk 2:area 3:area 4:talk 5:interact-eobj 6:area+interact-eobj+standby+talk 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,standby-step,territory-not-served,unserved-capability |
| 29 | 69921 | 回去吧，回到遙遠的故鄉 | 82 | 69920 | 麗茜妮亞 -> 阿莉塞; 阿爾菲諾 / 面無血色的帝都市民 / 瘦弱的帝都市民 / 呆滯的帝都市民 / 麗茜妮亞 / (BNpcBase) / (BNpcBase) / 阿莉塞 | 958* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area+kill 7:area 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | open/- | kill-binding-open,scene-dispatch-open,script-kind-unverified,territory-not-served,unserved-capability |
| 30 | 69922 | 高潔的加雷馬族 | 82 | 69921 | 亞雷克 -> 阿莉塞; 阿莉塞 / 阿莉塞 / 阿莉塞 / 阿莉塞 | 958* | 1:talk 2:area 3:talk 4:talk 5:area 6:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 31 | 69923 | 冰冷的拒絕 | 82 | 69922 | 阿爾菲諾 -> 尤盧斯; 露琪亞 / 露琪亞 / 尤盧斯 / 尤盧斯 / 尤盧斯 / 阿爾菲諾 / 阿莉塞 / 尤盧斯 | 958* | 1:talk 2:talk 3:talk 4:talk 5:area+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,territory-not-served,unserved-capability |
| 32 | 69924 | 最後的陣地 | 82 | 69923 | 尤盧斯 -> 尤盧斯; (BNpcBase) / (BNpcBase) / 尤盧斯 / (BNpcBase) / (BNpcBase) / 尤盧斯 / (BNpcBase) / (BNpcBase) / 尤盧斯 / 尤盧斯 / 尤盧斯 / 阿爾菲諾 / 尤盧斯 | 958* | 1:area+kill 2:talk 3:area+kill 4:talk 5:area 6:area+kill 7:talk 8:talk 9:talk 10:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | kill-binding-open,scene-dispatch-inferred,territory-not-served,unserved-capability |
| 33 | 69925 | 寒冷徹骨的灰色車站 | 82 | 69924 | 尤盧斯 -> 尤盧斯; 阿爾菲諾 / 弗拉維烏斯 / 阿爾菲諾 / 尤盧斯 | 958* | 1:area 2:talk 3:talk 4:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 34 | 69926 | 舊日溫暖已散盡 | 83 | 69925 | 尤盧斯 -> 尤盧斯; 阿莉塞 / 尤盧斯 / 尤盧斯 | 958* | 1:talk 2:area 3:talk 4:area 255:talk | eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,script-kind-unverified,territory-not-served,unserved-capability |
| 35 | 69927 | 顫抖的手 | 83 | 69926 | 尤盧斯 -> 尤盧斯; 尤盧斯 / 尤盧斯 / 尤盧斯 / 指定地點(EObj) / 尤盧斯 | 958* | 1:talk 2:area+standby+talk 3:talk 4:interact-eobj 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,script-kind-unverified,standby-step,territory-not-served,unserved-capability |
| 36 | 69928 | 無可替代的寶物 | 83 | 69927 | 尤盧斯 -> 露琪亞; 馬爾科里努斯 / 奧克塔維亞 / 尤盧斯 / 指定地點(EObj) / 露琪亞 | 958* | 1:talk 2:talk 3:interact-eobj 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 37 | 69929 | 春天仍未到來 | 83 | 69928 | 露琪亞 -> 露琪亞; 阿莉塞 / 薩賓尼亞努斯 / 凱索 / 弗拉維烏斯 / 阿爾菲諾 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 桑克瑞德 / 露琪亞 | 958* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area+kill 7:talk 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | kill-binding-open,scene-dispatch-inferred,script-kind-unverified,territory-not-served,unserved-capability |
| 38 | 69930 | 無盡寒夜 | 83 | 69929 | 露琪亞 -> 阿莉塞; 雅・修朵拉 / 阿莉塞 | 958*,1011* | 1:talk 2:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5045 = CFC 793 無盡寒夜 (T1011) | complete/speaker-join | territory-not-served,unserved-capability |
| 39 | 69931 | 神之門 | 83 | 69930 | 露琪亞 -> 阿爾菲諾; 莉瑟 / 皮平 / 指定地點(EObj) / 蓮天之淚的救援隊員 / 蓮天之淚的救援隊員 / 阿爾菲諾 | 958*,969*,1024* | 1:talk 2:talk 3:interact-eobj+talk 4:area+talk 5:area 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 80 = CFC 785 魔導神門巴別塔 (T969) | open/- | scene-dispatch-open,script-kind-unverified,standby-step,territory-not-served,unserved-capability |

## 6. Drafts (served capabilities only) and why each is still OPEN

| id | TC name | capabilities | blockers besides territory |
|---|---|---|---|
| 69903 | 真正的賢明之人 | cutscene | scene dispatch open (scene-map complete=false); script kinds plandef, quest_effect, sequential, sync, tutorial |
| 69911 | 護魂靈鱗 | cutscene, hand-over (OF_QUEST_ALLOW_HANDOVER=1 + M2 answer carrier) | scene dispatch open; Codex families multi-talk/trade-routes also cover 69911/69912 (xrev C6) |
| 69912 | 總督的判斷 | cutscene | none (territory 957/987 only); scene map complete/speaker-join |
| 69914 | 龍騎士的迷茫，龍族的訴說 | cutscene | scene dispatch inferred-order; script kinds plandef, quest_effect, sequential, sync, tutorial; Codex tower/companions cover 69913/69914 (xrev C6) |
| 69915 | 歡喜的顏色 | cutscene | none (territory 962/963 only) |
| 69918 | 伊爾薩巴德救援隊 | cutscene, hand-over | 7 standingBy ToDos (seq 2-4, six of them hand-overs); scene dispatch open |

## 7. OPEN items and shortest live measurement

1. **Territory NPC data** for 962/987/956/957/963/958/621 (and instance rows): without `data/original-client/npcs/<t>.json` no quest here can be served. The existing npcs files record `generatedFrom.npcs = work/lane-world-data/build/npc-src/<bg>.json` (MEASURED in `data/original-client/npcs/1053.json`); the generator script itself was not identified by this lane (OPEN). Once the files exist, re-run `build_xew1.py`: 69912 and 69915 then pass the lane rule (their scene map is complete/speaker-join), still unplayed.
2. **Scene dispatch** for 21 `complete=false` and 13 `inferred-order` quests: one live session per quest observing which scene the client requests at each seq (OF_SCENES_NEW=1).
3. **Arrival**: OF_QUEST_RANGE rows for the 15 arrival-only quests (range-triggers.json has none); then one live arrival check per Level row.
4. **Duties/solo instances**: boss BNpcName + placement for CFC 783/785 and enemy content of 812/793 (QB 5051/5045 have no QuestBattle sheet row); live: enter each from its quest and record director events.
5. **Kill targets** (69898, 69900, 69907, 69909, 69921, 69924, 69929): BNpcName binding with placement evidence; then `tools/job_audit/check_enemy_names.py`.
6. **Script kinds** not used by any playable quest (19 quests, list in `inventory.json` `scriptKindsBeyondServed`): which need a server answer is OPEN; live observation of the client request after each such scene.
7. 69904 emote objective (closed `emote` capability).
