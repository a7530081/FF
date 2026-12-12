# E27 lane x-sb-4: Stormblood main story 4.0-4.56, slice 4 of 4 (positions 123-162)

Engineering data only. Nothing was played in the original client. No game, server or listener was started, nothing was built, and no git write was made. Labels: MEASURED (file or sheet row, command output), INFERRED, OPEN.

## Result in four lines

- Slice 4 = **40 quests, 68498 冒險邀請 (position 123) to 68721 英雄輓歌 (position 162)** of the 162-quest Stormblood main story. All 40 are Lv70 and journal genre 解放戰爭戰後 (genre 7); previous slice ends at 68089 (position 122).
- **0 quests registered, 40 OPEN**, each with an exact blocker in `register.json` `notRegistered`, which the checker re-derives from the data.
  - 40/40 touch at least one territory without NPC data (25 of the 33 territories used, table in section 4). Only 8 are served: 128, 130, 131, 141, 156, 212, 351, 418.
  - 23 need a closed capability (all 23 are eobj-interact; 6 of them also quest-battle, 4 also instance-duty).
  - 27 have a scene dispatch that `data/story/msq/scene-map.json` does not determine (25 `complete=false`, 2 `inferred-order` only).
- **17 quests need only served capabilities** (cutscene, plus talk steps; none uses hand-over). They get draft definition files (`registered:false`, `enabled:false`), not a registration, because every one still has the territory blocker. **9 of the 17 are blocked by territory alone** (no other blocker kind; scene map `complete` with `speaker-join`, no closed capability, no declared script event object): 68501 (621), 68504 (144), 68505 (144, 639), 68564 (614, 744, 759), 68606 (639, 744, 759), 68608 (614, 744), 68685 (621), 68715 (399), 68717 (614, 744). They would pass the lane rule as soon as the listed territory NPC data exists.
- Top open item: **territory NPC data for 621 基拉巴尼亞湖區 and 744 歸燕館 (used by 16 and 16 of the 40 quests)**, followed by 614 延夏 and 759 多瑪飛地.

## 1. Order and slice

- **Order (MEASURED):** Quest sheet rows with Expansion=2 and JournalGenre 6 (紅蓮解放者) or 7 (解放戰爭戰後) that have a ScenarioTree row, sorted by (ScenarioTree.Column6, row id). The builder and the checker read the Quest.exh hash pinned in `tools/story/tc-layout.json`. Result: 162 quests. This is the same method as x-sb-2 and x-hw-3. work/e26/plan/msq-c.md derives ARR order from msq-arr.json routes; no such route file was used for Stormblood here (not searched for beyond the sheets), so the previous-quest chain is the cross-check: within the slice every quest's PreviousQuest list is exactly the quest before it (positions 124-162), and position 123 (68498) has previous 68089, the last quest of slice 3. MEASURED by the checker against the Quest sheet columns (rule added in this lane's check.py).
- **Clue cross-check:** `work/codex/sb-base/routes/main.json` has 162 ids, identical order to the sheet order, and slice 4 is the same 40 ids (MEASURED by the builder, stored in `register.json` `codexCrossCheck`). Codex data is used as a CLUE only; every name and id in this lane is read from the sheets/projections.
- **Split (INFERRED convention):** `divmod(162, 4)` gives sizes 41, 41, 40, 40; the first slices take the remainder (same as x-hw-3 and x-sb-2). Slice 4 therefore starts at position 123.
- **Conflict with x-sb-1 (OPEN, integrator note):** x-sb-1's builder uses `ceil(n/4)` = 41 for every slice, so its slice 3 would end at position 123 and its slice 4 would start at position 124. With the divmod rule used here, **68498 (position 123) is in both x-sb-1-ceil slice 3 and this slice**. All other ids are unambiguous. Listed in `register.json` `alternativeSplit`.
- Patch split (4.0 / 4.1 ... 4.56): local data has no patch field; not derived.

## 2. Delivered files

`0001-e27-x-sb-4.patch`: 21 NEW files, modifies nothing. `git apply --check` from the repo root passes at HEAD c8be4ac6 (MEASURED, last step of the lane).

| File | Content |
|---|---|
| `data/original-client/quests/e27-x-sb-4/register.json` | Inert register: slice facts, `quests` (empty), `draftsOnly` (17), `onlyTerritoryBlocked` (9), `notRegistered` (40, with blocker kinds and texts), `territories` (33 rows: bg, place name, NPC-data flag, authority flag, quests using it), `codexCrossCheck`, `alternativeSplit` |
| `.../inventory.json` | Per-quest inventory (position, id, TC name, level, previous, issuer/receiver with placement and exact-instance flag, steps with kinds, todos and targets, script scene kinds, cutscene ids, items, rewards, scene-map facts, capabilities, closed capabilities, duties/QB, blockers) |
| `.../<id>.json` x17 | Draft definitions for 68501, 68503, 68504, 68505, 68506, 68564, 68606, 68608, 68611, 68679, 68682, 68684, 68685, 68715, 68716, 68717, 68720: steps, placements, rewards, per-scene speaker keys / cutscene ids, speaker joins, scene-map candidates and blockers. Not in the definitions-e25d schema and not loadable as a catalog (`registered:false`, `enabled:false`, note says do not load) |
| `tools/original-client/quests/e27_x_sb_4/check.py` | Read-only checker. `[repo root [lane folder]]`, exit 0 = no problem |
| `tools/original-client/quests/e27_x_sb_4/test_check.py` | 38 plain-assert checks, 21 of them negative mutations on a temporary copy of the lane folder |

Lane-folder extra (not in the patch): `build_xsb4.py <repo> <out>` rebuilds every data file and the two tables below from repo data (read-only; adapted from x-sb-2's `build_xsb2.py`, draft rule widened). `tools/` here is the source of the patched tools.

**Switches / inertness:** no switch, no HOOKS.md. The folder is inert until an integrator uses it. MEASURED by the checker: no `.cs` under `src/` and no `.py` under `work/original-client-run/` or `tools/` names `e27-x-sb-4`.

**Why nothing is registered (rule).** A quest is listed only when (a) every territory it touches has NPC data (`data/original-client/npcs/<id>.json`), (b) every capability is in `FrontServedCapabilities` (guild-join, scene-zone-move, hand-over, cutscene; checked against `src/Reimagined.Runs/ClientQuests.cs` at HEAD), and (c) `scene-map.json` says `complete=true` with a basis other than `inferred-order`. All 40 fail (a). Scene dispatch is the server's choice of which scene plays for which actor at which sequence; the client scripts do not contain it. Capabilities are INFERRED from script facts: cutscene = quest declares cutscenes; hand-over = a `trade` step in the Lua; eobj-interact = a step of kind interact-eobj or an area marker (Level type 51); event-enemies = a kill step.

**Overlaps with other lanes (MEASURED by grep of ids over work/e27/lanes):** no other lane `register.json` defines a slice quest. xrev-紅蓮-a REVIEW-FOR-CODEX.md names 68498, 68500, 68607, 68610, 68680 (review of Codex proposals, not a definition). Codex proposal folders exist under `work/codex/sb-base/` for 68500, 68610 and 68680 (clue only, all default-off, not used here; all three are instance-duty quests, hence closed in this lane). c5-sys-achievements and c5-sys-emotes name some ids for unrelated purposes.

## 3. Duties, trials and quest battles in the slice (MEASURED from the quest projections; names verbatim from the sheets)

| quest | kind | id | name / territory | OPEN |
|---|---|---|---|---|
| 68500 廢王的黃金 | duty (迷宮挑戰) | CFC 279, IC 58 | 沉沒神殿斯卡拉遺跡, t1172 斯卡拉遺跡, Lv70 | boss BNpcName/placement (BNpcBase 6910 only) |
| 68508 英雄歸來 | quest battle | QB 5024 | no QuestBattle sheet row with this id | what the value names |
| 68560 再渡紅玉海 | quest battle | QB 181 | t757 紅玉海, linked quest 68560 | enemies, schedule |
| 68563 衣錦還鄉 | quest battle | QB 178 | t634 延夏, linked quest 68563 | enemies, schedule |
| 68610 圓月 | trial (討伐殲滅戰) | CFC 537, IC 20055 | 月讀殲滅戰, t778 帝國河畔堡, Lv70 | boss BNpcName (BNpcBase 0 in the column) |
| 68612 拂曉的少年 | quest battle | QB 5025 | no QuestBattle sheet row with this id | what the value names |
| 68680 終末焦土 | duty (迷宮挑戰) | CFC 585, IC 63 | 死亡大地終末焦土, t1173 終末焦土, Lv70 | boss BNpcName/placement (BNpcBase 7672 only) |
| 68683 楔石洞 | quest battle | QB 5026 | no QuestBattle sheet row with this id | what the value names |
| 68719 開戰之時 | duty (迷宮挑戰) | CFC 611, IC 64 | 國境防線基姆利特暗區, t1174 基姆利特暗區, Lv70 | boss BNpcName/placement (BNpcBase 7859 only) |
| 68721 英雄輓歌 | quest battle | QB 5028 | no QuestBattle sheet row with this id | what the value names |

None of cfc-279, cfc-537, cfc-585, cfc-611 exists under `data/original-client/duties/` (MEASURED by listing). Every duty and QB stays a closed blocker.

## 4. Territories used by the slice (TerritoryType rows; NPC data = `data/original-client/npcs/<id>.json`)

"authority serves" is the kind from `data/territories/served-index.json` (None = no row). 25 territories have no NPC data and are the blocker for all 40 quests.

| TerritoryType | bg | place name (TerritoryType Column5 -> PlaceName) | NPC data | authority serves | used by |
|---|---|---|---|---|---|
| 128 | s1t1 | 利姆薩・羅敏薩上層甲板 | yes | town | 68685 |
| 130 | w1t1 | 烏爾達哈現世回廊 | yes | town | 68503,68504,68505 |
| 131 | w1t2 | 烏爾達哈來生回廊 | yes | town | 68503,68504 |
| 141 | w1f2 | 中薩納蘭 | yes | field | 68503 |
| 144 | w1eb | 金碟遊樂園 | NO | None | 68504,68505 |
| 156 | l1f1 | 摩杜納 | yes | field | 68720 |
| 212 | w1e6 | 砂之家 | yes | indoor | 68505,68506 |
| 351 | l1e1 | 石之家 | yes | indoor | 68611,68612,68679,68685,68715,68719,68720,68721 |
| 399 | d2f2 | 德拉瓦尼亞河谷地 | NO | None | 68715,68716 |
| 403 | ec008 | 阿拉米格 | NO | None | 68508 |
| 418 | r2t1 | 伊修加爾德下層 | yes | town | 68721 |
| 613 | e3f1 | 紅玉海 | NO | None | 68560,68561,68609 |
| 614 | e3f2 | 延夏 | NO | None | 68561,68562,68563,68564,68565,68607,68608,68610,68680,68717 |
| 621 | g3f3 | 基拉巴尼亞湖區 | NO | None | 68499,68500,68501,68502,68503,68506,68507,68508,68611,68679,68684,68685,68716,68718,68720,68721 |
| 622 | e3f3 | 太陽神草原 | NO | None | 68682,68683,68684 |
| 628 | e3t1 | 黃金港 | NO | None | 68558,68559,68560 |
| 634 | e0194 | 延夏 | NO | None | 68563 |
| 635 | g3t1 | 神拳痕 | NO | None | 68498,68499,68508,68558,68611 |
| 639 | e3e1 | 烏爾達哈商會館接待室 | NO | None | 68505,68558,68565,68606 |
| 737 | g3d2_event | 阿拉米格王宮 | NO | None | 68508 |
| 738 | g3e6 | 超越技術研究所 | NO | None | 68502 |
| 744 | e3e7 | 歸燕館 | NO | None | 68562,68564,68565,68606,68608,68609,68610,68611,68679,68680,68681,68682,68684,68716,68717,68718 |
| 757 | e0197 | 紅玉海 | NO | None | 68560 |
| 759 | e3ec | 多瑪飛地 | NO | None | 68562,68563,68564,68565,68606,68607,68610,68679,68680,68681 |
| 769 | ec009 | 終末焦土 | NO | None | 68612 |
| 778 | e3fd | 帝國河畔堡 | NO | None | 68610 |
| 786 | e3ee | 帝國河畔堡 | NO | None | 68610 |
| 797 | ec010 | 太陽神草原 | NO | None | 68683 |
| 829 | g3e7 | 艾奧傑亞同盟軍大本營 | NO | None | 68718,68719,68721 |
| 830 | ec011 | 基姆利特暗區 | NO | None | 68721 |
| 1172 | g3d4_re | 斯卡拉遺跡 | NO | None | 68500 |
| 1173 | e3d7_re | 終末焦土 | NO | None | 68680 |
| 1174 | g3d5_re | 基姆利特暗區 | NO | None | 68719 |

## 5. Per-quest inventory (MEASURED from the Quest sheet, ENpcResident names verbatim, data/story projections; `*` = territory has no NPC data)

Steps are `seq:kinds` (`talk`, `area`, `interact-eobj`, `kill`, `standby`; seq 255 = report). `area` = Level type 51 marker or area target, counted as eobj-interact. Quest EXP and item rewards are in inventory.json `rewards`.

| pos | id | TC name | Lv | previous | NPCs: issuer -> receiver; step targets | territories (* = no NPC data) | steps | capabilities (closed) | duties / QB | scene map | blocker kinds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 123 | 68498 | 冒險邀請 | 70 | 68089 | 莉瑟 -> 指定地點; 阿雷恩瓦爾德 / 指定地點(EObj) | 635* | 1:talk 255:interact-eobj | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 124 | 68499 | 探秘 | 70 | 68498 | 阿爾菲諾 -> 阿雷恩瓦爾德; 艾爾諾爾德 / 阿雷恩瓦爾德 | 621*,635* | 1:area 2:talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 125 | 68500 | 廢王的黃金 | 70 | 68499 | 阿爾菲諾 -> 阿爾菲諾; 阿爾菲諾 / 阿爾菲諾 | 621*,1172* | 1:talk 2:area 3:area 4:area 5:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 58 | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 126 | 68501 | 復仇與正義 | 70 | 68500 | 阿雷恩瓦爾德 -> 俘虜收容所的衛兵; 莉瑟 / 莉瑟 / 俘虜收容所的衛兵 | 621* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 127 | 68502 | 超越者之影 | 70 | 68501 | 莉瑟 -> 莉瑟; 研究所的衛兵 / 勞班 / 勞班 / 莉瑟 | 621*,738* | 1:talk 2:standby+talk 3:area 4:standby+talk 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 128 | 68503 | 女王的牽掛 | 70 | 68502 | 阿爾菲諾 -> 娜娜莫・烏爾・娜莫; 巴薩羅繆 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 | 130,131,141,621* | 1:talk 2:talk 3:talk 4:talk 5:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 129 | 68504 | 女王的職責 | 70 | 68503 | 娜娜莫・烏爾・娜莫 -> 娜娜莫・烏爾・娜莫; 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 | 130,131,144* | 1:talk 2:talk 3:talk 255:talk | - (none) | - | complete/speaker-join | territory-not-served |
| 130 | 68505 | 女王的決定 | 70 | 68504 | 娜娜莫・烏爾・娜莫 -> 娜娜莫・烏爾・娜莫; 漢考克 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 / 娜娜莫・烏爾・娜莫 | 130,144*,212,639* | 1:talk 2:talk 3:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 131 | 68506 | 鹽村的未來 | 70 | 68505 | 娜娜莫・烏爾・娜莫 -> 瓦特; 莉瑟 / 瓦特 / 維斯卡 / 維斯卡 / 維斯卡 / 維斯卡 / 瓦特 | 212,621* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 132 | 68507 | 動亂的徵兆 | 70 | 68506 | 阿爾菲諾 -> 莉瑟; 指定地點(EObj) / 勞班 / 莉瑟 | 621* | 1:interact-eobj 2:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 133 | 68508 | 英雄歸來 | 70 | 68507 | 勞班 -> 莉瑟; 指定地點(EObj) / 阿拉米格解放軍衛兵 / 阿雷恩瓦爾德 / 莉瑟 / 莉瑟 / 莉瑟 / 莉瑟 | 403*,621*,635*,737* | 1:interact-eobj 2:talk 3:standby+talk 4:area 5:standby+talk 6:talk 7:talk 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5024 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 134 | 68558 | 千里急報 | 70 | 68508 | 莉瑟 -> 阿莉塞; 東阿爾迪納德商會的員工 / 阿莉塞 | 628*,635*,639* | 1:talk 2:area 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 135 | 68559 | 一擲千金 | 70 | 68558 | 阿爾菲諾 -> 梅; 梅 | 628* | 1:area 255:talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 136 | 68560 | 再渡紅玉海 | 70 | 68559 | 夕霧 -> 算盤; 算盤 / 阿爾菲諾 / 阿爾菲諾 / 阿莉塞 / 算盤 | 613*,628*,757* | 1:talk 2:talk 3:area 4:talk 5:talk 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 181 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 137 | 68561 | 有人歡喜有人憂 | 70 | 68560 | 夕霧 -> 飛燕; 夕霧 / 夕霧 / 飛燕 | 613*,614* | 1:talk 2:area 3:area 4:area 5:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/inferred-order | scene-dispatch-inferred,territory-not-served,unserved-capability |
| 138 | 68562 | 陰雲繚繞 | 70 | 68561 | 飛燕 -> 阿莉塞; 飛燕 / 飛燕 / 夕霧 / 飛燕 / 歸燕館門衛 / 飛燕 / 阿莉塞 | 614*,744*,759* | 1:talk 2:talk 3:talk 4:talk 5:talk 6:area 7:standby+talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 139 | 68563 | 衣錦還鄉 | 70 | 68562 | 阿莉塞 -> 朝陽; 朝陽 / 朝陽 / 朝陽 / 朝陽 | 614*,634*,759* | 1:talk 2:talk 3:talk 4:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 178 | complete/speaker-join | territory-not-served,unserved-capability |
| 140 | 68564 | 罪在何方 | 70 | 68563 | 朝陽 -> 飛燕; 夕霧 / 飛燕 | 614*,744*,759* | 1:talk 255:standby+talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 141 | 68565 | 曙光微明 | 70 | 68564 | 飛燕 -> 漢考克; 飛燕 / 飛燕 / 漢考克 | 614*,639*,744*,759* | 1:talk 2:area 3:talk 255:talk | cutscene,eobj-interact (eobj-interact) | - | complete/speaker-join | territory-not-served,unserved-capability |
| 142 | 68606 | 豪雪與露兒 | 70 | 68565 | 阿爾菲諾 -> 阿爾菲諾; 飛燕 / 阿爾菲諾 | 639*,744*,759* | 1:standby+talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 143 | 68607 | 露兒的行蹤 | 70 | 68606 | 飛燕 -> 斗笠; 斗笠(EObj) | 614*,759* | 1:area 2:area 3:area 4:area 255:interact-eobj | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 144 | 68608 | 柿子與白銅鏡 | 70 | 68607 | 飛燕 -> 飛燕; 飛燕 / 飛燕 / 飛燕 | 614*,744* | 1:talk 2:standby+talk 255:standby+talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 145 | 68609 | 式前準備 | 70 | 68608 | 飛燕 -> 飛燕; 羅生 / 岩梨 / 飛燕 | 613*,744* | 1:talk 2:area 3:talk 255:standby+talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 146 | 68610 | 圓月 | 70 | 68609 | 飛燕 -> 飛燕; 海盜眾的船夫 / 飛燕 / 飛燕 / 飛燕 / 飛燕 | 614*,744*,759*,778*,786* | 1:talk 2:area 3:area 4:area 5:standby+talk 6:area+talk 7:talk 255:standby+talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 20055 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 147 | 68611 | 月下芳華 | 70 | 68610 | 阿莉塞 -> 阿莉塞; 莉瑟 / 莉瑟 / 阿莉塞 | 351,621*,635*,744* | 1:talk 2:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 148 | 68612 | 拂曉的少年 | 70 | 68611 | 阿莉塞 -> 阿莉塞; 指定地點(EObj) / 阿莉塞 | 351,769* | 1:interact-eobj 2:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5025 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 149 | 68679 | 阿爾菲諾的行蹤 | 70 | 68612 | 阿莉塞 -> 飛燕; 桑克瑞德 / 阿莉塞 / 雅・修朵拉 / 飛燕 | 351,621*,744*,759* | 1:talk 2:talk 3:talk 255:standby+talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 150 | 68680 | 終末焦土 | 70 | 68679 | 飛燕 -> 飛燕; 飛燕 / 飛燕 | 614*,744*,759*,1173* | 1:talk 2:area 3:area 255:talk | cutscene,eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 63 | complete/speaker-join | territory-not-served,unserved-capability |
| 151 | 68681 | 潛藏於帝都之影 | 70 | 68680 | 飛燕 -> 飛燕; 飛燕 / 莉瑟 / 飛燕 | 744*,759* | 1:area 2:standby+talk 3:standby+talk 255:standby+talk | cutscene,eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 152 | 68682 | 沉睡於草原之力 | 70 | 68681 | 飛燕 -> 其日娜; 雅・修朵拉 / 飛燕 / 其日娜 | 622*,744* | 1:talk 2:talk 255:talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 153 | 68683 | 楔石洞 | 70 | 68682 | 雅・修朵拉 -> 其日娜; 雅・修朵拉 / 其日娜 / 紗都 / 指定地點(EObj) / 其日娜 | 622*,797* | 1:talk 2:talk 3:talk 4:interact-eobj 5:area 255:talk | eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5026 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 154 | 68684 | 響徹於拂曉之聲 | 70 | 68683 | 雅・修朵拉 -> 阿莉塞; 雅・修朵拉 / 飛燕 / 阿莉塞 / 桑克瑞德 / 阿拉米格解放軍衛兵 / 阿莉塞 | 621*,622*,744* | 1:talk 2:talk 3:standby+talk 4:talk 5:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 155 | 68685 | 狂亂前奏 | 70 | 68684 | 阿莉塞 -> 阿莉塞; 阿莉塞 / 阿莉塞 / 阿莉塞 / 阿莉塞 | 128,351,621* | 1:talk 2:talk 3:talk 255:talk | - (none) | - | complete/speaker-join | territory-not-served |
| 156 | 68715 | 靈魂的去向 | 70 | 68685 | 阿莉塞 -> 阿莉塞; 阿莉塞 / 阿莉塞 | 351,399* | 1:talk 255:talk | cutscene (none) | - | complete/speaker-join | territory-not-served |
| 157 | 68716 | 逃亡者帶來的噩耗 | 70 | 68715 | 阿莉塞 -> 飛燕; 阿拉米格解放軍衛兵 / 阿莉塞 / 飛燕 | 399*,621*,744* | 1:talk 2:talk 255:standby+talk | cutscene (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 158 | 68717 | 展開青龍壁 | 70 | 68716 | 飛燕 -> 飛燕; 飛燕 / 飛燕 | 614*,744* | 1:talk 255:standby+talk | - (none) | - | complete/speaker-join | territory-not-served |
| 159 | 68718 | 境界之地基姆利特暗區 | 70 | 68717 | 飛燕 -> 莉瑟; 阿拉米格解放軍軍官 / 莉瑟 / 阿莉塞 / 娜娜莫・烏爾・娜莫 / 飛燕 / 梅爾維布 / 阿莉塞 / 莉瑟 | 621*,744*,829* | 1:talk 2:area 3:standby+talk 4:standby+talk 5:standby+talk 6:standby+talk 255:standby+talk | eobj-interact (eobj-interact) | - | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 160 | 68719 | 開戰之時 | 70 | 68718 | 莉瑟 -> 赫利・博爾達; 勞班 / 赫利・博爾達 | 351,829*,1174* | 1:area 2:area 3:standby+talk 255:talk | eobj-interact,instance-duty (eobj-interact,instance-duty) | IC 64 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |
| 161 | 68720 | 戰時的探望 | 70 | 68719 | 赫利・博爾達 -> 希德; 馬克西馬 / 希德 | 156,351,621* | 1:talk 255:talk | - (none) | - | open/- | scene-dispatch-open,territory-not-served |
| 162 | 68721 | 英雄輓歌 | 70 | 68720 | 阿拉米格解放軍軍官 -> 塔塔露; 勞班 / 塔塔露 | 351,418,621*,829*,830* | 1:standby+talk 2:area 3:area 255:talk | cutscene,eobj-interact,quest-battle (eobj-interact,quest-battle) | QB 5028 | open/- | scene-dispatch-open,territory-not-served,unserved-capability |


## 6. Limits of the capability inference (INFERRED, read before relying on the 17 drafts)

- The builder maps capabilities only from todo target kinds, the declared cutscene list, `trade` script steps and emote ToDo text. It records but does not map: script step kinds `menu`, `yes_no`, `spawn` (present in 15 of the 17 drafts, see each draft's `scriptKinds`), the `standby` step kind (68564 seq 255, 68606 seq 1, 68608 seq 2 and 255, 68679 seq 255, 68684 seq 3, 68716 seq 255, 68717 seq 255; it comes from `standingBy`, the "present-indexed" listener actors in tools/story/build_msq.py:444, i.e. NPCs that must be present, not an interaction) and `popRanges`. None of the 17 has enemies or item use. Whether the front serves menu/yes_no choices and scripted spawns is OPEN, so "needs only served capabilities" means: no closed capability token among the four the lane infers.
- 68611 and 68720 declare one script event object each that no step targets. They carry blocker kind `script-eobj-declared` and are not in `onlyTerritoryBlocked`.
- `scene-zone-move` is served on the front but is never inferred by this lane; several drafts span 2-4 territories and would need it (the TravelHost unknown-op caveat in work/e26/plan/msq-c.md section 0 applies).

## 7. What was run (all read-only, in lane-named scratch folders outside the repo)

- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/x-sb-4/build_xsb4.py D:/Download/remake <scratch>`: wrote the 19 data files and the two tables into scratch.
- `check.py <repo> <scratch lane folder>`: 0 problems. `test_check.py`: 38 checks passed (21 negative mutations on temporary copies).
- One-off queries: PreviousQuest chain over the slice, hand-over in the drafts, scriptKinds/enemies/eobjDeclared/itemsUsed of the drafts (section 6), `ls data/original-client/duties` for cfc-279/537/585/611, a grep of all slice ids over work/e27/lanes.
- `git apply --check work/e27/lanes/x-sb-4/0001-e27-x-sb-4.patch` from the repo root, last step, HEAD c8be4ac6: OK.
- Not run: .NET build or tests, the game, any server or listener, any live check. The checker lives in the patch under `tools/original-client/quests/e27_x_sb_4/` (outside the lane folder, new files only, same placement as x-hw-3 and msq2x-21-23); the integrator may move it.

## 8. Shortest live measurement per open item

| open item | shortest measurement |
|---|---|
| Territory NPC data for the 25 unserved territories | Run the existing NPC export for 621, 744, 614, 759 first (they cover 16, 16, 10 and 10 quests; see the table in section 4), then rerun check.py. No live client needed for the data; whether the zone loads is a client check. |
| Scene dispatch for the 25 `complete=false` quests and the 2 `inferred-order` ones | In the client with the quest accepted, record for each target actor which scene id the client requests at each sequence (one run per quest), then compare against scene-map.json. |
| QuestBattle values 5024, 5025, 5026, 5028 (no QuestBattle sheet row) | Read the QUESTBATTLE0 param of 68508, 68612, 68683, 68721 in a live run to see which content the client opens; the sheet gives no row. |
| QB 181 and 178 enemies/schedule | Play both quest battles once and record spawns and timers (sheet rows exist: t757 and t634). |
| Boss BNpcName and placement for CFC 279, 537, 585, 611 | The InstanceContent column gives BNpcBase 6910, 0, 7672, 7859 only. Bind the BNpcName and placement per the enemy-name rule by entering each duty once; 537 月讀殲滅戰 has BNpcBase 0 in the column. |
| menu / yes_no / spawn handling in the 17 drafts | One live pass of a territory-blocked-only draft (e.g. 68685 once 621 is served) showing the choice dialogs and spawns resolve. |
