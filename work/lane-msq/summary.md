# lane-msq summary: A Realm Reborn main scenario 2.0 playable plan

Built 2026-12-07. Engineering data only: nothing was run in a client or server. Reads the installed TC 7.3 sheets and data already extracted by earlier lanes; no extraction or scan was repeated.

## Scope and the 66060 / 70058 question

- The task named quest 66060 as the 2.0 finale. The catalogue (`data/original-client/catalogue/msq.json`, ScenarioTree) does **not** contain 66060; it ends patch 2.0 with **70058** 「超越幻想，究極武器」 (order 218). Both Quest rows carry the same TC name. 66060 (Lv50, previous 69409, issuer ENpc 1034221, INSTANCEDUNGEON0 = InstanceContent 16 = CFC 16 最終決戰天幕魔導城, staff-roll cutscenes) is the original finale; 70058 (also previous 69409, INSTANCEDUNGEON0 = 86, INSTANCEDUNGEON1 = 20082 = CFC 830 究極武器破壞作戰, QUESTBATTLE0 5061) lists 66060 as `QST_ACCEPT_CHECK_01`. Reading: 66060 = the legacy 2.0 finale kept as a twin, 70058 = the ScenarioTree entry that follows it (INFERRED from the parameters).
- The plan therefore contains **219 quests**: the 218 patch-2.0 ScenarioTree quests plus 66060 (inserted before 70058 in every city route, scope tag `2.0-finale-legacy-twin`). The 80 later ARR quests (patch keys 2.1 to 2.5, data already in msq-arr.json) are also built and carried with scope `post-2.0 (2.1-2.5) extra`; they are excluded from every count below.
- The three openings share one catalogue list with identical keys. `cityRoutes` in the plan gives each city's ordered route (from msq-arr.json `routes`, filtered to patch 2.0, each check: prerequisites precede the quest).

## Counts

| | Ul'dah | Gridania | Limsa Lominsa |
|---|---:|---:|---:|
| quests on the route | 169 | 168 | 167 |
| steps on the route | 667 | 675 | 681 |
| quests only on this route (outside the common tail) | 27 | 26 | 25 |

Quests shared by all three routes: 142. Distinct quests: 219. Distinct steps: 865 (accept and report count as steps).

### Step kinds (primary kind of each step)

| Kind | All 219 | Ul'dah | Gridania | Limsa |
|---|---:|---:|---:|---:|
| accept | 219 | 169 | 168 | 167 |
| report | 219 | 169 | 168 | 167 |
| talk | 207 | 158 | 162 | 171 |
| kill | 51 | 41 | 42 | 42 |
| interact-eobj | 39 | 30 | 35 | 34 |
| hand-over | 37 | 28 | 28 | 29 |
| quest-battle | 35 | 27 | 27 | 27 |
| duty-entry | 15 | 15 | 15 | 15 |
| investigate | 14 | 11 | 11 | 12 |
| emote | 9 | 8 | 8 | 9 |
| wait-at-location | 9 | 5 | 4 | 4 |
| attune-aetheryte | 7 | 3 | 3 | 1 |
| unknown | 3 | 3 | 3 | 3 |
| enter-area | 1 | 0 | 1 | 0 |

Notes: `talk` = NPC conversation, `accept`/`report` = issuer offer / turn-in (the report step carries the reward scene), `hand-over` = the sheet-typed deliver-item step, `kill` = BNpc listener step (some are search/collect steps whose ToDo text is not a kill), `duty-entry` = instance-entry step (5010000 listener), `quest-battle` = QuestBattle prompt step. `alsoKinds` (secondary type hints from the generator): interact-eobj 30, talk 18, wait-at-location 5, attune-aetheryte 1, emote 1, investigate 1.

### Kinds derived from scenes, rewards and variants (step or quest occurrences)

| Derived kind | Occurrences |
|---|---:|
| hand-over (scene/Lua) | 111 |
| cutscene | 88 |
| choose-reward (report step) | 81 |
| quest-battle entry scene | 34 |
| zone-move scene | 32 |
| guild-join / class variant (quest) | 8 |
| emote reward | 1 |

Zone moves between territories are not a separate step: each step lists its territories and the scene map flags FadeOut-only scenes (`zone move scene`). Guild join = the 8 class-variant 冒險者入門 quests (ClassJobUnlock / startClassVariant).

## Coverage (steps fully resolved)

A step is **resolved** when every field it needs is tagged sheet / script / client-layout (names verbatim from the TC sheets, position from the Level sheet or the client layout dataset, scene mapping at structure/join/reference/order-exact, kill target name from the sheet). **partial** = something is only inferred or evidence-pack (order-dp scene mapping, kill name via a 3.x spawn capture, position from Level rows by Object id). **unresolved** = a field is missing (kill count, BNpcName, EObj placement, duty id, scene map).

| | Steps | Share |
|---|---:|---:|
| resolved | 599 | 69.2% |
| partial | 220 | 25.4% |
| unresolved | 46 | 5.3% |

Quests with every step resolved: 103 of 219 (47.0%).

| Kind | resolved | partial | unresolved |
|---|---:|---:|---:|
| accept | 215 | 3 | 1 |
| report | 185 | 34 | 0 |
| talk | 71 | 134 | 2 |
| kill | 4 | 4 | 43 |
| interact-eobj | 38 | 1 | 0 |
| hand-over | 30 | 7 | 0 |
| quest-battle | 0 | 35 | 0 |
| duty-entry | 15 | 0 | 0 |
| investigate | 12 | 2 | 0 |
| emote | 9 | 0 | 0 |
| wait-at-location | 9 | 0 | 0 |
| attune-aetheryte | 7 | 0 | 0 |
| unknown | 3 | 0 | 0 |
| enter-area | 1 | 0 | 0 |

### Evidence tags

- NPC/EObj/aetheryte target positions (issuer, target, area-target roles): sheet 870, client-layout 34, inferred 26, missing 1.
- Kill target names (BNpcName): evidence-pack 68, missing 11, sheet 8, inferred 6. ('sheet' = BNpcName macro inside the TC ToDo text SeString; 'evidence-pack' = bound through a 3.x spawn capture matched by Level row; 'inferred' = listener ConditionType 1 value read as BNpcName row.)
- Kill/collect counts: missing 74, sheet 19 ('sheet' = ToDoQty, 'script' = Lua GetTodoArgs maximum, 'missing' = both zero).
- Scene mapping confidence of NPC interactions: order-dp 823, structure 478, join 117, order-exact 99, reference 1 (order-dp is never counted as resolved).
- Quest EXP amount: evidence-pack 219 (only `expFactor` is a sheet value; the amount is the pack's community equation and is labelled evidence-pack).
- Names: every quest, ENpcResident, BNpcName, EObjName, EventItem, Item, Emote, CFC and aetheryte name in the plan is re-read from the sheets by the checker (below). Blank-name ENpcResident / EObjName rows are carried as null.

### Missing fields (count of step-level misses)

- kill count: 74
- BNpcName for: 11
- scene mapping: 2
- position enpc: 1

### Gaps worth fixing first (unresolved steps by quest)

| Quest | Name | Seq | Kind | Missing |
|---:|---|---:|---|---|
| 66002 | 倒賣的疑惑 | 2 | kill | kill count BNpcBase 52; kill count BNpcBase 52 |
| 65843 | 礦石狂 | 1 | kill | kill count BNpcBase 187; kill count BNpcBase 187; kill count BNpcBase 187 |
| 65856 | 成功的兩面 | 3 | talk | scene mapping |
| 66004 | 海盜往事 | 1 | kill | BNpcName for BNpcBase 348; BNpcName for BNpcBase 349 |
| 65912 | 制裁侵略者！ | 2 | kill | BNpcName for BNpcBase 771 |
| 65938 | 土地的希望 | 1 | kill | kill count BNpcBase 39; kill count BNpcBase 39 |
| 66039 | 奪回娜夏孔雀石！ | 1 | kill | BNpcName for BNpcBase 187; kill count BNpcBase 187; BNpcName for BNpcBase 187 |
| 65865 | 嗡嗡嗡的傢伙們 | 1 | kill | BNpcName for BNpcBase 136 |
| 69389 | 其名為屈伊伯龍男爵 | 1 | kill | kill count BNpcBase 355 |
| 65951 | 不見蹤影的造船師 | 2 | kill | kill count BNpcBase 170; kill count BNpcBase 170; kill count BNpcBase 170 |
| 65923 | 取回遺留的貨物 | 1 | kill | kill count BNpcBase 26 |
| 66154 | 背後的同謀 | 1 | kill | kill count BNpcBase 166; kill count BNpcBase 166 |
| 66157 | 同謀之影 | 2 | kill | kill count BNpcBase 18; kill count BNpcBase 19 |
| 66246 | 誘人的特產 | 2 | kill | kill count BNpcBase 33 |
| 66255 | 陌生人 | 3 | kill | kill count BNpcBase 1895; kill count BNpcBase 1896; kill count BNpcBase 1897 |
| 66274 | 穿針引線 | 1 | kill | kill count BNpcBase 55; kill count BNpcBase 61; kill count BNpcBase 64 |
| 69398 | 浮出水面的犯人 | 2 | kill | kill count BNpcBase 62 |
| 66292 | 佯動的狼煙 | 1 | kill | kill count BNpcBase 363 |
| 66310 | 獸角製藥帶來的緣份 | 1 | kill | kill count BNpcBase 4 |
| 66311 | 異邦的羈絆 | 3 | kill | kill count BNpcBase 1909 |
| 66314 | 威爾雷德的邀請 | 1 | kill | kill count BNpcBase 2257; kill count BNpcBase 2258 |
| 66322 | 眼中的災禍之光 | 1 | kill | kill count BNpcBase 1899 |
| 66335 | 推理的熱情 | 1 | kill | kill count BNpcBase 182 |
| 66345 | 泰蛋討伐勇武傳 | 1 | kill | kill count BNpcBase 2239; kill count BNpcBase 2239; kill count BNpcBase 2239 |
| 66346 | 泰蛋討伐勇武後傳 | 1 | kill | kill count BNpcBase 1900 |
| 66348 | 維斯凱特的考驗 | 2 | kill | kill count BNpcBase 1887 |
| 69401 | 堅鋼龜的巨蛋 | 1 | kill | kill count BNpcBase 1888 |
| 66357 | 烏氏的試煉 | 2 | kill | kill count BNpcBase 1889 |
| 66358 | 蟲肉很美味 | 1 | kill | kill count BNpcBase 356 |
| 66358 | 蟲肉很美味 | 3 | kill | kill count BNpcBase 1890 |
| 66382 | 蟲音繞梁 | 1 | kill | kill count BNpcBase 136 |
| 66386 | 人的命運，酒的命運 | 2 | kill | kill count BNpcBase 1910 |
| 66054 | 遠方來客 | 1 | kill | kill count BNpcBase 1902 |
| 66422 | 冰雪大地 | 1 | kill | kill count BNpcBase 724; kill count BNpcBase 725 |
| 66425 | 回收遺失的貨物 | 1 | kill | kill count BNpcBase 724; kill count BNpcBase 725; kill count BNpcBase 726 |
| 66446 | 洗清嫌疑 | 1 | kill | BNpcName for BNpcBase 1904; kill count BNpcBase 1904 |
| 66463 | 炊事前線 | 1 | kill | kill count BNpcBase 2196; kill count BNpcBase 2196 |
| 66475 | 埋藏在雪中的真相 | 1 | kill | kill count BNpcBase 46; kill count BNpcBase 46; kill count BNpcBase 46 |
| 69406 | 最後的偏屬性水晶 | 2 | kill | kill count BNpcBase 1894 |
| 66518 | 尋找畢格斯 | 2 | kill | kill count BNpcBase 305; kill count BNpcBase 305; kill count BNpcBase 305 |
| 66519 | 重振旗鼓 | 1 | talk | scene mapping |
| 66522 | 變裝潛入作戰 | 1 | kill | kill count BNpcBase 43; kill count BNpcBase 43; kill count BNpcBase 43 |
| 66537 | 帝國頻道阻塞干擾 | 1 | kill | kill count BNpcBase 46; kill count BNpcBase 46; kill count BNpcBase 46 |
| 66538 | 另一類軍禮 | 1 | kill | BNpcName for BNpcBase 55; kill count BNpcBase 55; BNpcName for BNpcBase 55 |
| 69407 | 另一類軍裝 | 1 | kill | BNpcName for BNpcBase 55 |
| 66060 | 超越幻想，究極武器 | 0 | accept | position enpc 1034221 |

Known data gaps (also in `blockers.md`): three steps typed `unknown` (66280 蠻神拉姆 seq 1, 66282 從森林歸來 seq 2, 66053 陰雲籠罩 seq 2) have a content-result listener (5010000 / 5020000) but no duty or QuestBattle parameter, so the duty they enter is missing (catalogue gap 1); kill steps whose ToDoQty is 0 and whose Lua counter maximum is lost (count missing); kill targets without a BNpcName; EObj placements for steps that only have a ToDo area Level row; issuer ENpc rows with blank names (e.g. 66060 issuer 1034221); `expAmount` only from the evidence pack; most NPC interactions carry order-dp scene confidence (see the confidence tally), so their Lua scene numbers are alignment guesses until measured in the client.

## Capability summary

- Quests with no hard blocker today: 38 of 219; with no capability need at all: 6.
- Top capabilities by quests needing them (see `blockers.md` for the full ranking, per-city earliest quests and evidence):

| # | Capability | Cat | Quests | Sole hard blocker |
|---|---|---|---:|---:|
| 1 | scene-map-unconfirmed | data | 122 | 5 |
| 2 | level-gate | soft | 116 | 0 |
| 3 | hand-over | engine-unmeasured | 86 | 29 |
| 4 | reward-choice | soft | 81 | 0 |
| 5 | npc-placement-missing | data | 49 | 4 |
| 6 | cutscene-play | engine-unmeasured | 43 | 1 |
| 7 | kill-count-missing | data | 38 | 1 |
| 8 | reward-unlock-apply | soft | 34 | 0 |
| 9 | eobj-interaction | engine-missing | 30 | 0 |
| 10 | kill-credit-unspawned-bnpcname | data | 30 | 0 |

Territories visited: 71; not served by the server today: 12 (331, 1036, 1037, 1039, 1040, 1041, 1042, 1043, 1044, 1046, 1047, 1053). See `territories.md`.

## Checker

`check_msq.py` (re-runnable): failures=0 warnings=4. It re-reads Quest, ENpcResident, BNpcName, EObjName, EventItem, Item, Emote, ContentFinderCondition, Aetheryte/PlaceName and TerritoryType through `tools/job_audit/local_excel.read_sheet(row_ids=...)` (a different reader than the builder's `tools/story/_msq_schema.py`), re-reads 657 Level rows (territory and position within 0.01) and the Quest sheet level of all 299 quests, checks QuestBattle rows, prerequisite closure, route order and step structure. Counts: id-checked:Aetheryte 3, id-checked:BNpcName 69, id-checked:CFC 20, id-checked:ENpc 1040, id-checked:EObjName 287, id-checked:Emote 6, id-checked:EventItem 129, id-checked:Item 327, id-checked:Quest 299. Warnings: QuestBattle row 13 has an odd Quest column in the exported sheet; QuestBattle 5060/5061/5063 are `ContentFinderCondition.Content` values, not rows of the exported QuestBattle sheet.

## Files

- `out/msq-2.0-plan.json`: the plan (schema `original-client-msq-plan/1`, 299 quests, per-field tags); `out/msq-2.0-playable-subset.json`: id lists (no hard blocker / only unmeasured engine / already in playable.json); `out/territory-info.json`, `out/summary-numbers.json`, `out/check-result.json`.
- `blockers.json`, `blockers.md`, `territories.md`, `summary.md`, `README.md`; scripts `build_msq.py`, `analyze.py`, `check_msq.py`, `make_summary.py`, `common.py`. Rebuild: build_msq.py, analyze.py, check_msq.py, make_summary.py (python -I -B).
