# E27 lane x-sb-2: Stormblood (紅蓮) main story, slice 2 of 4 (positions 42-82, quests 68217 .. 68051)

ENGINEERING DATA AND CHECKS ONLY. Nothing here was played in the original client or run against a server; no row is a client result. HEAD at check time: f353b0fe (patch also checked against the working tree).

## 1. Result

| item | count |
|---|---|
| quests in the slice | 41 (positions 42-82 of 162; previous slice ends with 68016 at position 41, next slice starts after 68051) |
| resolved = registered in `register.json` `quests[]` (playable through the served capabilities today) | **0** |
| definition drafts written (served capabilities only: no closed capability, no quest battle, no duty) | 7: 68217, 68020, 68023, 68035, 68039, 68044, 68050 (all OPEN: see blockers) |
| open | 41 (every quest has the territory blocker, see section 4) |
| closed capability, the other 34 | eobj-interact 34 (of which 18 are pure arrival/area targets, see 3), event-enemies 8, quest-battle 2 (QB 163 = 68034, QB 5008 = 68051), instance-duty 2 (68025, 68043), emote 2 (68047, 68032) |

Why zero: every quest of this slice happens in 紅玉海 (613), 延夏 (614), 太陽神草原 (622) and a few instance territories; none of them has an NPC data file under `data/original-client/npcs/` and none is in `data/territories/served-index.json` as served. The 7 drafts have only served capabilities, but their territories are unserved and their scene dispatch is not measured. They stay `registered:false, enabled:false`.

## 2. Method (MEASURED unless marked)

- Order: Quest sheet (named_tables exd, layout `tools/story/tc-layout.json`, header sha256 checked) rows with `Expansion = 2` and `JournalGenre` 6 (紅蓮解放者, 122 quests) or 7 (解放戰爭戰後, 40 quests) that have a ScenarioTree row, sorted by (ScenarioTree.Column6 = order key, row id). 162 quests. Two extra checks, both asserted by the builder and by the checker: no quest comes before one of its own PreviousQuest rows; the set equals the projection's `inMsq` set for expansion 2 (`data/story/quests/quests/*.json`). The only prerequisite outside the set is 67895 (67895 命運的止境, 龍詩戰爭尾聲 genre, Heavensward end; the only prerequisite outside the 162).
- Split: `divmod(162, 4)` = sizes 41, 41, 40, 40 (the same rule as lane x-hw-3). Slice 2 = positions 42-82. Sibling lanes that use another rule would disagree on the boundary quests 68016 / 68217 and 68051 / next; both are in the register (`previousSliceLast`).
- Names, levels, previous chains, issuer/receiver/step-target ENpc names are asserted against the Quest and ENpcResident sheets (builder asserts, checker re-derives). Names are TC verbatim.
- Clue only: `work/codex/sb-base/routes/main.json` (162 ids in the same order: equal, `orderCheck.equalsCodexMainJson` true) and `work/codex/sb-base/quest-status.json` (per-quest Codex ability tags, kept as `clueCodex`, never used as a value; Codex status for all 41 is OPEN).
- Capability derivation follows the repo rule (`work/e25d/tools/build_playable_e25d.py`, EOBJ_TYPES): interact-eobj, wait-at-location, investigate and enter-area (a Level type 51 PopRange target) are all `eobj-interact`; BNpcBase enemy listeners = `event-enemies`; `trade` scene steps = `hand-over`; cutscenes = `cutscene`. Served set (`ClientQuests.cs` FrontServedCapabilities, asserted): guild-join, scene-zone-move, hand-over (still needs OF_QUEST_ALLOW_HANDOVER=1 and the M2 answer carrier), cutscene (needs OF_SCENES_NEW=1 SceneRun path). `talk` needs none.
- Scene dispatch comes from `data/story/msq/scene-map.json` (complete flag and basis): 18 quests complete=false, 16 `inferred-order`, 4 `speaker-join`, 3 `structure`. Only `structure` and `speaker-join` are better than a guess; none of them has been played.

## 3. Switches and what the patch does

One patch, `x-sb-2-e27-definitions.patch`, new files only under `data/original-client/quests/e27-x-sb-2/`: `register.json` (inert: `registered/enabled/live` all false), `inventory.json` (all 41 quests), 7 draft definition files `<id>.json` (schema `e27-x-sb-2-definition-draft/1`, not the definitions-e25d schema: no scene map is built because scene dispatch is not determined), `inventory.md`, `territories.md`, `build_xsb2.py` (regenerates everything read-only: `python -I -B -X utf8 build_xsb2.py <repo root> <out dir>`), `check_xsb2.py`.

Switches: none. Nothing in the front or host reads `e27-x-sb-2/`, so the patch is inert until an integrator registers something. No HOOKS needed. `git apply --check` from the repo root: OK (re-run at handback; also applied into an empty dir where the checker passes).

Checker: `python -I -B -X utf8 data/original-client/quests/e27-x-sb-2/check_xsb2.py --selftest` (after apply; `XSB2_ROOT`/`XSB2_DIR` override the paths). It re-derives the slice from the sheets, checks names/levels/previous/NPC names, inertness, that no draft has a closed capability, that the unserved-territory claim equals the missing npcs file, that nothing is already in playable.json, and it catches 8 planted mistakes.

Area-only quests (18; `register.onlyAreaBlocked`): 68215, 68018, 68019, 68021, 68026, 68027, 68470, 68029, 68033, 68471, 68166, 68036, 68037, 68038, 68041, 68045, 68046, 68048 are blocked on `eobj-interact` only because a step is an arrival at a PopRange/Level type 51 location (no EObj, no kill, no quest battle). If the integrator decides that a served arrival rule (Codex `arrival-routes`, not part of this slice's measured set) covers `enter-area`, these 18 become capability-clean, still behind the territory blocker.

## 4. Territories not served (list once for the slice; TerritoryType rows)

All 9 have no `data/original-client/npcs/<id>.json`. `bg` = TerritoryType.Column0, `bgPath` = Column1, name = PlaceName of Column5.

| TerritoryType | bg | bgPath | PlaceName | quests of this slice |
|---|---|---|---|---|
| 292 | w1fa_2 | ffxiv/wil_w1/fld/w1fa/level/w1fa | 炎帝陵 | 68025 |
| 613 | e3f1 | ex2/02_est_e3/fld/e3f1/level/e3f1 | 紅玉海 | 68017,68018,68019,68020,68021,68022,68023,68024,68025,68026,68027,68166,68215,68217,68489 |
| 614 | e3f2 | ex2/02_est_e3/fld/e3f2/level/e3f2 | 延夏 | 68027,68028,68029,68030,68031,68032,68033,68034,68035,68166,68470,68471 |
| 622 | e3f3 | ex2/02_est_e3/fld/e3f3/level/e3f3 | 太陽神草原 | 68036,68037,68038,68039,68040,68041,68042,68043,68044,68045,68046,68047,68048,68049,68050,68051,68166 |
| 674 | e3fa | ex2/02_est_e3/fld/e3fa/level/e3fa | 寶物殿 | 68025 |
| 681 | e3e5 | ex2/02_est_e3/evt/e3e5/level/e3e5 | 烈士庵 | 68029,68033,68470,68471 |
| 685 | e0190 | ex2/02_est_e3/fld/e3f2/level/e3f2 | 延夏 | 68034 |
| 688 | ec006 | ex2/02_est_e3/fld/e3f3/level/e3f3 | 太陽神草原 | 68051 |
| 1143 | e3d2_re | ex2/02_est_e3/dun/e3d2/level/e3d2 | 巴兒達木霸道 | 68043 |
territories: row 292 炎帝陵 is the 真 伊弗利特 trial (CFC 59) and 674/1143/685/688 are instance/battle territories (須佐之男 CFC 243, 試煉行路巴兒達木霸道 CFC 240, QB 163, QB 5008); they are duty/battle content, not field zones.

## 5. Per-quest inventory (generated, `inventory.md`)

Columns: position in the 162-quest order; quest id; TC name (sheet); level; PreviousQuest ids; issuer -> receiver and the step targets (`(BNpcBase)` = a kill target with no BNpcName binding yet, `(EObj)` = interactable object; `name+N` repeats are listed separately); territories (`*` = no NPC data); steps `seq:kinds` (`area` = arrival at a PopRange target, 255 = report); capabilities with the closed ones in parentheses; duties/quest battles; scene-map basis; blocker kinds.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 42 | 68217 | 海盜也暈船 | 62 | 68016 | 淡海 -> 淡海; 青雲 / 暈船的海盜 / 淡海 | 613* | 1:talk 2:talk 255:talk | hand-over (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 43 | 68489 | 節儉持家 | 62 | 68016 | 加志加 -> 加志加; (BNpcBase) / 牛鬼的屍體 / 牛鬼的屍體 / 加志加 | 613* | 1:area+kill 2:talk 3:talk 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 44 | 68215 | 亡靈出航 | 62 | 68016 | 荒波 -> 荒波; 新入夥的海盜 / 荒波 | 613* | 1:area 2:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 45 | 68017 | 再生波瀾 | 62 | 68215,68217,68489 | 平瀨 -> 羅生; 腐爛的小雜魚(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 一本正經的海盜 / 阿莉塞 / 羅生 | 613* | 1:interact-eobj 2:area+kill 3:area+kill 4:talk 5:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 46 | 68018 | 美麗的海底世界 | 62 | 68017 | 羅生 -> 阿莉塞; 阿莉塞 | 613* | 1:area 2:area 3:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 47 | 68019 | 寄宿萬物之神明 | 62 | 68018 | 算盤 -> 算盤; 文鎮 / 算盤 / (BNpcBase) / 算盤 | 613* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 48 | 68020 | 遨遊大海！ | 63 | 68019 | 算盤 -> 莉瑟; 阿莉塞 / 莉瑟 / 算盤 | 613* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 49 | 68021 | 隱世之民 | 63 | 68020 | 莉瑟 -> 阿莉塞; 阿莉塞 | 613* | 1:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 50 | 68022 | 海底探索 | 63 | 68021 | 阿莉塞 -> 阿莉塞; 阿莉塞 / 發光的輝石(EObj) / 阿莉塞 | 613* | 1:talk 2:area 3:interact-eobj 255:talk | eobj-interact,hand-over (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 51 | 68023 | 有緣千里來相會 | 63 | 68022 | 阿莉塞 -> 阿莉塞; 文鎮 / 阿莉塞 | 613* | 1:talk 255:talk | hand-over (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 52 | 68024 | 前往寶物殿 | 63 | 68023 | 阿莉塞 -> 阿莉塞; 阿莉塞 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 莉瑟 / 阿莉塞 / 阿莉塞 | 613* | 1:talk 2:area+kill 3:area+kill 4:talk 5:talk 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 53 | 68025 | 豪神須佐之男 | 63 | 68024 | 阿莉塞 -> 莉瑟; 莉瑟 / 莉瑟 | 292*,613*,674* | 1:area 2:area 3:area 4:talk 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20004; IC 20046 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 54 | 68026 | 片刻的風平浪靜 | 63 | 68025 | 莉瑟 -> 阿莉塞; 阿莉塞 | 613* | 1:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 55 | 68027 | 寂靜的延夏 | 63 | 68026 | 豪雪 -> 豪雪; 豪雪 / 豪雪 | 613*,614* | 1:area 2:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 56 | 68028 | 多瑪之民的現狀 | 64 | 68027 | 豪雪 -> 豪雪; 指定地點(EObj) / 茨菰村的青年 / 豪雪 / 豪雪 | 614* | 1:interact-eobj 2:talk 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 57 | 68470 | 烈士庵的起義軍 | 64 | 68028 | 多瑪起義軍門衛 -> 夕霧; 阿莉塞 / 豪雪 / 莉瑟 / 夕霧 | 614*,681* | 1:area 2:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 58 | 68029 | 我們是雜用商人 | 64 | 68470 | 夕霧 -> 夕霧; 夕霧 / 夕霧 | 614*,681* | 1:talk 2:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 59 | 68030 | 無聲的慟哭 | 64 | 68029 | 夕霧 -> 夕霧; (BNpcBase) / (BNpcBase) / 薊 / (BNpcBase) / 薊 / 薊 / 夕霧 | 614* | 1:area+kill 2:talk 3:area+kill 4:talk 5:talk 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 60 | 68031 | 無盡的暴行 | 64 | 68030 | 夕霧 -> 夕霧; 指定地點(EObj) / 夕霧 / 夕霧 / 夕霧 / 夕霧 / 夕霧 / 夕霧 | 614* | 1:interact-eobj 2:talk 3:talk 4:talk 5:area 6:talk 7:area 8:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 61 | 68032 | 帝國河畔堡的秘密行動 | 64 | 68031 | 夕霧 -> 被徵召的百姓; 夕霧 / 身材高大的帝國兵 / 身材矮小的帝國兵 / 身材中等的帝國兵 / 夕霧 / 負責監視的十夫長 / 負責監視的帝國兵 / 夕霧 / 被徵召的百姓 | 614* | 1:area 2:talk 3:talk 4:talk 5:standby+talk 6:talk 255:talk | cutscene,emote,eobj-interact (emote,eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 62 | 68033 | 夕霧的心思 | 64 | 68032 | 夕霧 -> 夕霧; 負責監視的十夫長 / 負責監視的十夫長 / 負責監視的帝國兵 / 負責監視的帝國兵 / 夕霧 | 614*,681* | 1:talk 2:area 3:talk 4:talk 5:area 6:talk 7:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 63 | 68471 | 殊途 | 64 | 68033 | 豪雪 -> 夕霧; 夕霧 | 614*,681* | 1:area 255:talk | eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 64 | 68034 | 暗殺芝諾斯 | 64 | 68471 | 夕霧 -> 阿莉塞; 夕霧 / 阿莉塞 | 614*,685* | 1:area 2:talk 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 163 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 65 | 68035 | 邁出的一步 | 64 | 68034 | 一畝 -> 阿爾菲諾; 一畝 / 夕霧 / 豪雪 / 莉瑟 / 阿莉塞 / 阿爾菲諾 | 614* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served |
| 66 | 68166 | 風馳太陽神草原 | 65 | 68035 | 夕霧 -> 夕霧; 夕霧 / 夕霧 / 夕霧 | 613*,614*,622* | 1:talk 2:area 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 67 | 68036 | 草原上的敖龍族 | 65 | 68166 | 夕霧 -> 其日娜; 格洛族的訓馬人 / 其日娜 | 622* | 1:area 2:talk 3:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 68 | 68037 | 白月節 | 65 | 68036 | 其日娜 -> 其日娜; (BNpcBase) / 其日娜 | 622* | 1:area 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | complete/structure | territory-not-served,unserved-capability |
| 69 | 68038 | 遙不可及的夢想 | 65 | 68037 | 其日娜 -> 飛燕; 飛燕 | 622* | 1:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 70 | 68039 | 閃耀的明星 | 65 | 68038 | 飛燕 -> 其日娜; 飛燕 / 鐵木侖 / 其日娜 | 622* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 71 | 68040 | 試煉的第一步 | 65 | 68039 | 其日娜 -> 其日娜; 飛燕 / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 豪雪 / 其日娜 | 622* | 1:talk 2:area+kill 3:talk 255:talk | eobj-interact,event-enemies,hand-over (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 72 | 68041 | 模兒一族 | 65 | 68040 | 其日娜 -> 飛燕; 朵別 / 莉瑟 / 其日娜 / 飛燕 | 622* | 1:talk 2:area 3:area 4:talk 5:talk 255:talk | cutscene,eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 73 | 68042 | 橫跨草原 | 65 | 68041 | 飛燕 -> 飛燕; 莉瑟 / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 指定地點(EObj) / (BNpcBase) / (BNpcBase) / (BNpcBase) / 飛燕 | 622* | 1:talk 2:area 3:interact-eobj+kill 4:area 5:interact-eobj+kill 255:talk | eobj-interact,event-enemies (eobj-interact,event-enemies) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 74 | 68043 | 巴兒達木霸道的試煉 | 65 | 68042 | 飛燕 -> 莉瑟; 莉瑟 | 622*,1143* | 1:area 2:area 255:talk | eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 53 | complete/structure | territory-not-served,unserved-capability |
| 75 | 68044 | 太陽神之子 | 65 | 68043 | 莉瑟 -> 瑪格奈; 瑪格奈 | 622* | 255:talk | cutscene (none) | - | complete/structure | territory-not-served |
| 76 | 68045 | 奧羅尼式的難題 | 66 | 68044 | 巴圖 -> 瑪格奈; 巴圖 / 奧羅尼族的槍兵 / 巴圖 / 瑪格奈 | 622* | 1:talk 2:talk 3:area 4:talk 255:talk | eobj-interact,hand-over (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 77 | 68046 | 日月神話 | 66 | 68045 | 飛燕 -> 瑪格奈; 兀都台 / 兀都台 / 飛燕 / 瑪格奈 | 622* | 1:talk 2:area 3:talk 4:talk 255:talk | eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 78 | 68047 | 藍色的宿敵 | 66 | 68046 | 瑪格奈 -> 豪雪; 豪雪 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 豪雪 | 622* | 1:talk 2:area 3:area+kill 255:talk | emote,eobj-interact,event-enemies (emote,eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 79 | 68048 | 勇猛的朵塔兒族 | 66 | 68047 | 豪雪 -> 豪雪; 紗都 / 豪雪 / 豪雪 | 622* | 1:talk 2:talk 3:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 80 | 68049 | 最終的和平 | 66 | 68048 | 豪雪 -> 豪雪; 紗都 / (BNpcBase) / (BNpcBase) / (BNpcBase) / 豪雪 | 622* | 1:talk 2:area+kill 255:talk | cutscene,eobj-interact,event-enemies (eobj-interact,event-enemies) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 81 | 68050 | 開戰在即 | 66 | 68049 | 豪雪 -> 其日娜; 瑪格奈 / 飛燕 / 其日娜 | 622* | 1:talk 2:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 82 | 68051 | 那達慕 | 66 | 68050 | 其日娜 -> 飛燕; 鐵木侖 / 其日娜 / 飛燕 | 622*,688* | 1:area 2:talk 3:talk 4:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5008 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |

### Duties, quest battles, items (MEASURED from the quest projection / sheets)

- 68025 豪神須佐之男: CFC 59 真 伊弗利特殲滅戰 (IC 20004, t292, Lv50, 討伐殲滅戰) and CFC 243 須佐之男殲滅戰 (IC 20046, t674, Lv63). Both are trials; `bossBNpcBase` 0 in the projection = boss BNpcName binding OPEN.
- 68043 巴兒達木霸道的試煉: CFC 240 試煉行路巴兒達木霸道 (IC 53, t1143, Lv65, 迷宮挑戰, boss BNpcBase 6155, name binding OPEN).
- 68034 暗殺芝諾斯: quest battle 163 (territory 685 延夏). 68051 那達慕: quest battle 5008 has NO QuestBattle sheet row with that id (projection note), territory unknown: OPEN. No solo instance is declared in this slice.
- Quest items used (EventItem names): 68217 陸生者藥丸; 68489 尚可使用的箭矢, 牛鬼尾肉; 68017 腐爛的小雜魚; 68019 無瑕的鱟殼; 68022 幽暗行燈, 發光的輝石 (full list in `inventory.json` `itemsUsed`).
- Kill targets: every `(BNpcBase)` row needs a BNpcName binding (AGENTS.md enemy rule) before the encounter can be defined; `tools/job_audit/check_enemy_names.py` was NOT run (no definitions exist).

## 6. Evidence labels

- MEASURED: quest ids, names, levels, previous chains, order keys, issuer/receiver and step-target ENpc names and Level rows, territory rows, duty/QB links, EventItem names: sheets and the sheet-derived projection (`inventory.json`, asserted again by `check_xsb2.py`). Territory-served claims: absence of `data/original-client/npcs/<id>.json` and of the id in `data/territories/served-index.json`.
- INFERRED: capability tags (rule above), scene dispatch (`scene-map.json` basis inferred-order/speaker-join/structure), that arrival steps only need an arrival rule, and that the 7 drafts would be registrable once their territory is served and their dispatch measured. 116 step-target ENpc placements have no exact (base id + instance id) row in the npcs folder; this only matters once a territory is served (the npcs folder has no Stormblood territory at all).
- OPEN: everything about client behaviour. Whether the client plays the Stormblood zones at all through the local server, whether EXP/level ramp 62 -> 66 holds, hand-over answer carrier (M2), cutscene flags (M1).

## 7. Shortest live measurement for what is unresolved

1. Territory service (the first wall): produce `data/original-client/npcs/613.json` (and 614, 622) from the existing layout data with the existing npcs tool, add them to the served index, and move a level-62 test character into 紅玉海 (613) with 68016 granted. Pass criterion: the client shows the zone and the ENpcs of 68217 (issuer 淡海) without the front refusing.
2. Then 68020 遨遊大海！ (only blocker was territory; scene map basis `speaker-join`, cutscene capability) and 68044 太陽神之子 (basis `structure`, 622): grant the predecessor (68019 / 68043) and talk through the single step; record the scenes the client asks for and whether the report completes. 68217 (hand-over) additionally needs OF_QUEST_ALLOW_HANDOVER=1.
3. The 18 area-only quests need one arrival measurement (walk into one PopRange target, e.g. 68215 step 1) before any of them can be called served.

## 8. Overlaps and notes

- No quest of this slice appears in playable.json, definitions-e25d, any other lane's `register.json`/`STATUS.md` under `work/e27/lanes` (grep over the 41 ids), or the data folders `data/original-client/quests/*.json`. Codex's `sb-base` definitions proposal (`data/original-client/quests/proposals/sb-definitions.json` target) is not in the tree; its quest list for this slice equals mine.
- The builder was copied from lane x-hw-3's `build_xhw3.py` with the expansion, genre ids and clue file changed, and with drafts produced for every quest whose capabilities are all served (x-hw-3 additionally requires served territories; here that would give an empty draft set).

## 9. What was run

- `build_xsb2.py D:/Download/remake <scratch>` (venv python, `-I -B -X utf8`): wrote the 13 files to a scratch tree outside the repo; its internal asserts (sheet names/levels/previous, order, set equality with the projection, FrontServedCapabilities) passed.
- `check_xsb2.py --selftest` on the scratch tree and on a tree made by `git apply` of the patch into an empty directory: 0 failures, 8 planted mistakes caught.
- `git apply --check x-sb-2-e27-definitions.patch` from the repo root: OK.
- Not run: dotnet, game, server, the front, `check_enemy_names.py`, `run-suites.sh`. Read-only git only.
