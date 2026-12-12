# Lane side-thanalan: STATUS

Date 2026-12-12. Patch lane. Nothing in the main tree was changed except this folder. No game, server or listener was started; nothing was run in the client. Read-only git only.
The deliverable is `side-thanalan.patch` (sha256 0bf5ceef81c16c8491ded9e97905cc659b46bc2160be060b956a8ec86b6776d8, 5810814 bytes). It contains only NEW files (390), all under `data/original-client/quests/e27-side-thanalan/`:
- one definition file per authored quest (`<questId>.json`, schema `e27-side-thanalan-quest/1`, 193 files) with the quest builder's definition (`definition`), rewards, prerequisites, hub, blockers and evidence labels;
- `scenes/<questId>.json`: the scene map of each authored quest (188; the other 5 are untyped quests), referenced by `definition.sceneMapFile`;
- `register.json` (the quests that need only served capabilities), `blockers.json` (held / blocked / skipped), `inventory.json` (all 204 quests, hubs, counts);
- the checker `check_side_thanalan.py`.
`git apply --check work/e27/lanes/side-thanalan/side-thanalan.patch` from the repo root: rc 0 against HEAD 95e2d89a. The patch was also applied in an empty scratch repo and the checker passed there.

## Switches / inertness
Everything is inert data. Nothing reads `quests/e27-side-thanalan/`; the loaders read only the top-level `definitions*.json`, `playable.json` and `scenes/`. No `OF_*` switch is involved. The integrator step is in `register.json` `note`: merge the `definition` of each registered quest into the definition list, copy `scenes/<id>.json` into the scene directory (remove the `e27-side-thanalan/` prefix from `sceneMapFile`), and add the entries to the playable list in order. Nothing is registered by applying the patch.

## Selection (the checker recomputes it from data/story/quests/quests)
ARR (expansion 0), `classJobLevel[0] <= 50`, not in the MSQ, category not in {主線, 無效分類, 季節活動, any 職業任務, any 特職, 第七星曆編年史：巴哈姆特}, and (issuer territory in {130, 131, 140, 141, 145, 146, 147} or category 薩納蘭支線任務). Result: 204 quests.
Scope calls (INFERRED, mine): territory 144 金碟遊樂園, 212 砂之家 and 388 陸行鳥廣場 are in only because their quest category is 薩納蘭支線任務. Seasonal events (季節活動, 282 quests) and every class/job/craft/gather quest are out. Beast-tribe daily quests (蜥蜴人族 in 146, 各族盟友) are in the inventory but never registered: system lane c5-sys-beast-tribes owns them.
Hubs: greedy 100 m clusters of the issuer position per issuer territory (45 hubs, `inventory.json` `hubs`). A hub is a position cluster labelled by its issuers, not a named camp: the Map sheet column layout was not resolved here (OPEN), so no camp name is claimed.

## Result
| status | count | meaning |
|---|---|---|
| REGISTERED | 41 | every data gate of the repo's quest builder passes, capabilities all served (cutscene, guild-join, hand-over, scene-zone-move), no order-dp interaction, no unlock side effect, not defined in definitions-e25d.json. 26 of them are reachable from the installed playable.json list through prerequisites; 15 wait for a prerequisite that no list offers |
| HELD-UNLOCK | 7 | gates pass, but completion unlocks a system the front does not serve (content-finder entry and 天書奇談 reward 65594, salvage 65688, materia 66174/66175/66999, dyeing 66235, glamour plates 68553) |
| HELD-ORDER | 5 | gates pass, but one interaction is mapped by order alone (order-dp): measure in the client first |
| HELD-OWNER | 6 | beast-tribe daily (5) and relic-weapon (1): another system owns the rules |
| BLOCKED | 134 | at least one open gate or an unserved capability (table below) |
| SKIPPED-OVERLAP | 11 | already defined in definitions-e25d.json (65895 66233 66238 66300 66406 66457 66550 66666 66669 66671 67060); no file written |
Resolved = 41 registered + 18 held with data complete = 59 data-complete; open = 134 blocked (+ 11 skipped, owned elsewhere). 5 of the blocked quests (66176 66740 66749 66824 68694) have untyped steps and therefore no definition file, only an inventory entry with the blocker.

Blockers of the 134 (a quest can have several): npc-placement 51, kill-name-unbound 44, scene-map-order-dp 41, scene-map-missing 40, steps-not-typed 5, event-enemies-open 5, capability-not-served 5 (emote: 66364 66365; eobj-interact: 66409 66753 70315), grand-company 3, kill-counter 1, other 1. Every blocked file lists each gate text verbatim; each kill-name-unbound entry lists the BNpcName candidates (not bound), their territory and the spawn-capture count.

### By hub (all 204)
| hub | label | quests | status counts |
|---|---|---|---|
| 130-1 | 烏爾達哈現世回廊 #1 (斯威夫特, 維蒙德, 彌彌奧, 希爾迪布蘭德) | 24 | BLOCKED 16, HELD-ORDER 1, HELD-OWNER 1, REGISTERED 3, SKIPPED-OVERLAP 3 |
| 130-2 | 烏爾達哈現世回廊 #2 (迪迪拉塔, 希希托, 伊拉斯馬斯) | 3 | BLOCKED 2, REGISTERED 1 |
| 130-3 | 烏爾達哈現世回廊 #3 (凱凱扎尼, 博塔爾夫, 尤斯塔斯, 杜拉爾・札拉爾) | 7 | BLOCKED 4, HELD-ORDER 1, REGISTERED 1, SKIPPED-OVERLAP 1 |
| 131-1 | 烏爾達哈來生回廊 #1 (辛特戈特, 布里亞迪安, 蘭德伯特, 西博爾德) | 7 | BLOCKED 2, HELD-UNLOCK 1, REGISTERED 3, SKIPPED-OVERLAP 1 |
| 131-2 | 烏爾達哈來生回廊 #2 (扎扎歷庫, 吉納維芙, 艾莉, 沃爾坎) | 5 | BLOCKED 4, REGISTERED 1 |
| 131-3 | 烏爾達哈來生回廊 #3 (茱莉安娜, 艾瑟爾威恩) | 2 | BLOCKED 2 |
| 131-4 | 烏爾達哈來生回廊 #4 (彼特・斯諾, 希爾迪布蘭德, 陌生的女性, 茱莉安) | 4 | BLOCKED 4 |
| 131-5 | 烏爾達哈來生回廊 #5 (阿萊溫) | 1 | REGISTERED 1 |
| 140-1 | 西薩納蘭 #1 (托托諾瓦, 弗弗魯帕, 茲茲提洛, 切切贊恩) | 4 | BLOCKED 1, HELD-UNLOCK 1, REGISTERED 2 |
| 140-2 | 西薩納蘭 #2 (奧斯韋爾, 伊玫, 古恩特拉姆) | 5 | BLOCKED 5 |
| 140-3 | 西薩納蘭 #3 (法法弗諾, 琪琪普, 丹尼爾, 加爾弗里德斯) | 6 | BLOCKED 6 |
| 140-4 | 西薩納蘭 #4 (奧斯門特, 艾坦琳) | 2 | BLOCKED 2 |
| 140-5 | 西薩納蘭 #5 (希爾迪布蘭德) | 1 | BLOCKED 1 |
| 140-6 | 西薩納蘭 #6 (托里德・威斯帕) | 1 | BLOCKED 1 |
| 140-7 | 西薩納蘭 #7 (托托魯納, 瓦利安特・哈特) | 2 | BLOCKED 2 |
| 140-8 | 西薩納蘭 #8 (奈德里克・艾恩哈特, 斯威爾蓋姆, 阿琳, 希爾迪布蘭德) | 12 | BLOCKED 2, HELD-UNLOCK 2, REGISTERED 3, SKIPPED-OVERLAP 5 |
| 140-9 | 西薩納蘭 #9 (希爾迪布蘭德) | 1 | BLOCKED 1 |
| 141-1 | 中薩納蘭 #1 (沃沃巴魯) | 1 | BLOCKED 1 |
| 141-2 | 中薩納蘭 #2 (澤澤妲, 艾賽吉斯) | 3 | BLOCKED 2, REGISTERED 1 |
| 141-3 | 中薩納蘭 #3 (希希亞加) | 2 | BLOCKED 2 |
| 141-4 | 中薩納蘭 #4 (阿德金, 斯維因布魯斯, 芙・霍芭絲, 繆塔米克斯) | 6 | BLOCKED 1, HELD-OWNER 1, HELD-UNLOCK 3, SKIPPED-OVERLAP 1 |
| 141-5 | 中薩納蘭 #5 (佈雷夫斯, 哈蒙德, 阿馬爾博加) | 3 | BLOCKED 2, REGISTERED 1 |
| 144-1 | 金碟遊樂園 #1 (登艇接待員, 來賓接待員) | 2 | BLOCKED 2 |
| 144-2 | 金碟遊樂園 #2 (萊維娜) | 2 | BLOCKED 2 |
| 145-1 | 東薩納蘭 #1 (茨茨希, 凱特琳, 珀珀納古) | 5 | BLOCKED 3, REGISTERED 2 |
| 145-2 | 東薩納蘭 #2 (愛蕾爾, 巴爾林, 艾斯穆爾, 艾德瓦德) | 9 | BLOCKED 6, REGISTERED 3 |
| 145-3 | 東薩納蘭 #3 (本尼格爾, 露露洛, 艾莉) | 5 | BLOCKED 3, REGISTERED 2 |
| 145-4 | 東薩納蘭 #4 (若斯佩爾) | 1 | BLOCKED 1 |
| 145-5 | 東薩納蘭 #5 (克勞迪恩, 海爾姆哈特, 格格修) | 5 | BLOCKED 1, HELD-ORDER 2, REGISTERED 2 |
| 145-6 | 東薩納蘭 #6 (巧巧佐) | 2 | REGISTERED 2 |
| 145-7 | 東薩納蘭 #7 (佛羅廷・斯特恩) | 1 | REGISTERED 1 |
| 146-1 | 南薩納蘭 #1 (希希菈, 阿梅羅特, 艾斯蒙德, 安娜貝爾) | 7 | BLOCKED 5, REGISTERED 2 |
| 146-2 | 南薩納蘭 #2 (烏・庫巴・提亞, 烏・歐德・努恩, 烏・恰卡・提亞) | 8 | BLOCKED 5, REGISTERED 3 |
| 146-3 | 南薩納蘭 #3 (利利德斯) | 1 | REGISTERED 1 |
| 146-4 | 南薩納蘭 #4 (穆穆戈伊) | 1 | BLOCKED 1 |
| 146-5 | 南薩納蘭 #5 (烏・菈塔蘿) | 1 | BLOCKED 1 |
| 146-6 | 南薩納蘭 #6 (哈布) | 1 | BLOCKED 1 |
| 146-7 | 南薩納蘭 #7 (希爾迪布蘭德) | 1 | BLOCKED 1 |
| 146-8 | 南薩納蘭 #8 (雅德夫・夏, 菲布布・夏, 納爾基・冬, 哈姆基・夏) | 35 | BLOCKED 31, HELD-OWNER 4 |
| 147-1 | 北薩納蘭 #1 (拉福爾德, 魯魯巴納, 斯派拉淩・帕斯) | 4 | BLOCKED 3, HELD-ORDER 1 |
| 147-2 | 北薩納蘭 #2 (帕帕瓦茲) | 2 | BLOCKED 1, REGISTERED 1 |
| 147-3 | 北薩納蘭 #3 (梅梅佐夫) | 2 | BLOCKED 1, REGISTERED 1 |
| 147-4 | 北薩納蘭 #4 (希爾迪布蘭德) | 1 | BLOCKED 1 |
| 212-1 | 砂之家 #1 (尤里安傑, 斯拉佛希斯, 拉德爾夫, 維格斯坦) | 4 | REGISTERED 4 |
| 388-1 | 陸行鳥廣場 #1 (參賽登記員, 陸行鳥廄管理員) | 2 | BLOCKED 2 |

### Registered quests (41)
EXP column = `originalExp` (INFERRED formula over quest-exp.json; the sheet value is ExpFactor). Gil, ExpFactor and items are MEASURED from the Quest sheet and are in each file (`rewards`).
| quest | name | Lv | hub | capabilities | reachable | gil | originalExp | also named by lane |
|---|---|---|---|---|---|---|---|---|
| 65685 | 情報的價值 | 1 | 130-1 | talk/kill/report | yes | 103 | 50 | - |
| 65686 | 金錢的去向 | 1 | 130-1 | talk/kill/report | yes | 0 | 50 | - |
| 65687 | 欠債還錢 | 1 | 130-2 | talk/kill/report | yes | 0 | 50 | - |
| 65699 | 皮革製品的材料 | 1 | 130-1 | talk/kill/report | yes | 127 | 35 | - |
| 65701 | 新手劍術士的請求 | 1 | 131-2 | hand-over | yes | 0 | 50 | - |
| 65875 | 毒蜥蜴的眼瞳 | 10 | 140-1 | talk/kill/report | yes | 0 | 855 | - |
| 65877 | 土狗都是好旅伴 | 10 | 140-1 | talk/kill/report | yes | 196 | 855 | - |
| 65924 | 不可言喻的傷痕 | 4 | 141-2 | talk/kill/report | yes | 122 | 182 | - |
| 65925 | 等在調車庫的人 | 4 | 130-3 | talk/kill/report | yes | 0 | 260 | - |
| 65930 | 尋求新藥 | 1 | 131-5 | talk/kill/report | yes | 111 | 50 | - |
| 65931 | 白玉小巷的出土物 | 1 | 131-1 | talk/kill/report | yes | 111 | 50 | - |
| 66067 | 勞動的哀歌 | 10 | 141-5 | talk/kill/report | yes | 188 | 855 | - |
| 66161 | 此恨無絕期 | 18 | 145-1 | talk/kill/report | yes | 243 | 1620 | - |
| 66162 | 死者的心願 | 18 | 145-2 | talk/kill/report | yes | 220 | 1620 | - |
| 66167 | 黃金市集的活力 | 19 | 145-1 | talk/kill/report | no | 250 | 1680 | - |
| 66169 | 開拓之刃 | 19 | 145-3 | talk/kill/report | yes | 210 | 1680 | - |
| 66171 | 守衛之刃 | 19 | 145-3 | talk/kill/report | yes | 210 | 1680 | - |
| 66241 | 傳說中的武器工匠 | 50 | 140-8 | talk/kill/report | no | 1659 | 0 | job-DRG |
| 66286 | 空中暴徒 | 24 | 145-5 | talk/kill/report | yes | 0 | 1980 | - |
| 66289 | 前往札爾神祠 | 24 | 145-5 | talk/kill/report | no | 1232 | 1980 | - |
| 66290 | 平定巡禮之路 | 24 | 145-6 | talk/kill/report | yes | 1232 | 1980 | - |
| 66291 | 跨天橋的希望 | 24 | 145-6 | talk/kill/report | yes | 1232 | 1980 | - |
| 66294 | 慈愛的小公主 | 25 | 146-1 | hand-over | yes | 1232 | 2040 | - |
| 66295 | 仙人的藥茶 | 25 | 146-1 | hand-over | yes | 1232 | 2040 | - |
| 66360 | 庫巴的見識 | 31 | 146-2 | talk/kill/report | yes | 1404 | 3200 | - |
| 66361 | 庫巴的鍛鍊 | 31 | 146-2 | talk/kill/report | yes | 1650 | 3200 | - |
| 66362 | 綠洲商人 | 31 | 146-3 | talk/kill/report | yes | 1404 | 3200 | - |
| 66411 | 伊琉德神父的喜好 | 35 | 145-2 | hand-over | no | 1518 | 3960 | - |
| 66416 | 修繕法衣 | 35 | 145-2 | talk/kill/report | no | 1518 | 3960 | - |
| 66455 | 麻煩的青磷水 | 38 | 131-1 | talk/kill/report | no | 0 | 4700 | - |
| 66458 | 壟斷 | 38 | 147-2 | talk/kill/report | no | 1500 | 4700 | - |
| 66459 | 辛特戈特的歉意 | 38 | 131-1 | talk/kill/report | no | 1500 | 4700 | - |
| 66494 | 變種礦爬蟲 | 41 | 145-7 | talk/kill/report | yes | 1993 | 5500 | - |
| 66543 | 黑衣森林的傳說 | 46 | 212-1 | talk/kill/report | no | 1694 | 6325 | - |
| 66551 | 救援的怒濤 | 47 | 212-1 | talk/kill/report | no | 0 | 6440 | - |
| 66557 | 自由之民 | 47 | 146-2 | talk/kill/report | no | 0 | 6440 | - |
| 66561 | 骷髏谷女英雄 | 48 | 212-1 | talk/kill/report | no | 1857 | 6840 | - |
| 66581 | 貴重的藥品 | 49 | 147-3 | talk/kill/report | no | 372 | 6960 | - |
| 66960 | 開花結果終有時 | 17 | 140-8 | hand-over | yes | 0 | 780 | - |
| 67089 | 黃沙之光 | 47 | 212-1 | talk/kill/report | no | 0 | 6440 | - |
| 68554 | 美與幻影的秘笈 | 15 | 140-8 | hand-over | no | 0 | 0 | - |

### Held
| quest | name | status | reason |
|---|---|---|---|
| 65594 | 行會特令 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_ADD_NEW_CONTENT_TO_CF, 天書奇談 |
| 65688 | 情感化解之力 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_SALVAGE |
| 65970 | 前往遊樂園 | HELD-ORDER | an interaction is mapped by order alone (order-dp), seq/actor/scene [(0, None, 3), (255, '揮金如土的年輕人', 6)]: meas |
| 66174 | 情感培育之力 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_IMAGE_MATERIA |
| 66175 | 情感傳遞之力 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_IMAGE_MATERIA_EQUIP |
| 66235 | 色彩斑斕的世界 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_IMAGE_DYEING |
| 66287 | 生髮秘方 | HELD-ORDER | an interaction is mapped by order alone (order-dp), seq/actor/scene [(255, '海爾姆哈特', 4)]: measure in the client |
| 66493 | 生髮新秘方 | HELD-ORDER | an interaction is mapped by order alone (order-dp), seq/actor/scene [(255, '海爾姆哈特', 4)]: measure in the client |
| 66576 | 輸送前線物資 | HELD-ORDER | an interaction is mapped by order alone (order-dp), seq/actor/scene [(255, '多多羅巴', 4), (255, None, 7), (255, N |
| 66778 | 討伐炎牙眾的精英 | HELD-OWNER | beast-tribe daily quest: the system lane c5-sys-beast-tribes owns its rules |
| 66779 | 討伐高級祈禱師 | HELD-OWNER | beast-tribe daily quest: the system lane c5-sys-beast-tribes owns its rules |
| 66781 | 奪取炎牙首飾 | HELD-OWNER | beast-tribe daily quest: the system lane c5-sys-beast-tribes owns its rules |
| 66787 | 破壞火神伊弗利特的聖火台 | HELD-OWNER | beast-tribe daily quest: the system lane c5-sys-beast-tribes owns its rules |
| 66965 | 體貼的債主 | HELD-ORDER | an interaction is mapped by order alone (order-dp), seq/actor/scene [(2, '博塔爾夫', 3), (3, '博塔爾夫', 5), (5, '博塔爾夫 |
| 66999 | 情感凝聚之力 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_MATERIA_TRANSMUTATION |
| 67000 | 新星璀璨 | HELD-OWNER | relic-weapon quest: the relic/zodiac system is not served |
| 67003 | 蠻族之風再起（不滅隊） | HELD-OWNER | beast-tribe daily quest: the system lane c5-sys-beast-tribes owns its rules |
| 68553 | 華麗的投影世界 | HELD-UNLOCK | completion unlocks a system the front does not serve: UNLOCK_PATTERN_MAKING |

## Overlaps with other lanes
- 11 quests are in definitions-e25d.json already (skipped, no file).
- Registered here and also named by another lane (see `otherLanes` per entry): 66241 (job-DRG; a job lane also defines it). Held here: 66174, 66999 (open-materia patch). The integrator should take one definition per quest id; for 66241 compare with the job-DRG file before registering.
- The 理符 opening quests (e.g. 65551, blocked here) belong to the leve system; c5-sys-leves and leve folders mention several ids of this inventory (found by number match only, so some hits may be leve ids, not quest ids: not checked).

## Evidence labels
- MEASURED: Quest sheet (GilReward, ExpFactor, Reward[i] / ItemCountReward[i], OptionalItemReward[i], IssuerStart, TargetEnd, ClassJobLevel[0]), ENpcResident and BNpcName names (verbatim, re-read by the checker), Item names, Level-row placements of issuer and receiver (via the repo's quest extract data/story/quests/quests).
- INFERRED: scene maps (scene_mapper over the decoded client scripts; the client never played them); kill BNpcName from the quest listener ConditionType 1 (the repo's builder policy, not placement evidence); originalExp (formula shape from community datamining over TC ParamGrow columns); hub clusters.
- OPEN: all client behaviour; whether each registered quest runs end to end; Map-sheet camp names.

## What I ran
- Scratch pipeline outside the repo (`tools/pipeline/README.md`): quest records for the 204 ids -> scene maps -> the E25-D playable builder with the MSQ/class path gate widened to this group.
- `tools/assemble.py` -> stage tree -> `tools/make_patch.py`; `check_side_thanalan.py` on the stage tree and on the applied copy: PASS (204 quests, 193 files, 188 scene maps, 212 kill rows, sheets checked: Quest, ENpcResident, BNpcName, Item).
- `tools/test_mutations.py`: 8 mutations (reward changed, ExpFactor changed, kill name altered, open gate in a registered quest, unserved capability, scene map removed, register entry dropped, issuer renamed) all make the checker fail; baseline passes.
- Not run: any .NET build or test, the game, `work/e14/run-suites.sh`, `tools/job_audit/check_enemy_names.py` (it reads other binding files; this lane's own kill-name check against BNpcName is in the checker).
- Run the checker after applying: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-side-thanalan/check_side_thanalan.py` (`--no-sheets`, `--allow-drift` available).

## Shortest live measurement for what is unresolved
1. Any registered kill quest (e.g. 65699 in 中薩納蘭, 65875 in 西薩納蘭): accept, kill one named enemy, read the BNpcName in the actor spawn and the counter change; this binds the INFERRED ConditionType-1 name by observation.
2. One registered talk-only quest (e.g. 65685 then 65686/65687): offer, accept, report, check the reward window (gil, ExpFactor result) against `rewards`.
3. npc-placement blockers (51, the largest group): the issuer or a talk target has no row in `data/original-client/npcs/<territory>.json` or `npc-placements-e25d.json`; the data fix is to place it from its Level row (no client run needed), as the E25-D overlay did.
4. kill-name-unbound (44): bind each BNpcBase to a BNpcName by placement evidence (Level row or spawn capture in the quest area), then re-run the builder.

## Errata (2026-12-12, FINAL pass; see FINAL/READY.md)
- 68554 moved from REGISTERED to HELD-OWNER (crafter category not enforced by `ClientQuests.CategoryJobs`; prerequisite 68553 held). Registered 40, held 19. FINAL/side-thanalan.patch carries the change; the older side-thanalan.patch does not.
- The example "65699 in 中薩納蘭" is wrong: 65699 is in hub 130-1 (烏爾達哈現世回廊).
