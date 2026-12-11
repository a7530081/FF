# Territories visited by the 2.0 main scenario

Built 2026-12-07 from `out/msq-2.0-plan.json`. Sources per column: TerritoryType/PlaceName (installed TC sheets), `zone_c.TERRITORY_MAP` (work/original-client-run/zone_c.py:77, 14 ids, replaced at runtime by travel_flow with `data/original-client/travel/territories.json` Map), `data/territories/served-index.json` (what `TerritoryCatalog.Load` serves; `Map(id)` is an exact-id lookup, Territories.cs:94), `data/original-client/npcs/<id>.json` (22 NPC datasets), `data/original-client/spawns/<id>.json` (BNpc candidate datasets).

A territory counts as **served** only when its bg pack is in served-index with collision and markers; a sibling id (e.g. 182 Ul'dah opening of 130) is listed as served via sibling with tag INFERRED, because no code was found that maps a sibling id to the canonical map.

| Territory | PlaceName | TT name | bg | zone_c MAP | travel Map | Served by server | NPC data | Spawn data | Quests visiting | First (route index, quest) U / G / L |
|---:|---|---|---|---|---:|---|---|---|---:|---|
| 128 | 利姆薩・羅敏薩上層甲板 | s1t1 | s1t1 | yes | 11 | yes (town, exact) | yes | no | 22 | #26 66064 / #25 66043 / #2 65644 |
| 129 | 利姆薩・羅敏薩下層甲板 | s1t2 | s1t2 | yes | 12 | yes (town, exact) | yes | no | 9 | #26 66064 / #25 66043 / #2 65644 |
| 130 | 烏爾達哈現世回廊 | w1t1 | w1t1 | yes | 13 | yes (town, exact) | yes | no | 23 | #2 66104 / #25 66043 / #24 66082 |
| 131 | 烏爾達哈來生回廊 | w1t2 | w1t2 | yes | 14 | yes (town, exact) | yes | no | 11 | #2 66104 / #25 66043 / #24 66082 |
| 132 | 格里達尼亞新街 | f1t1 | f1t1 | yes | 2 | yes (town, exact) | yes | no | 28 | #26 66064 / #2 65621 / #24 66082 |
| 133 | 格里達尼亞舊街 | f1t2 | f1t2 | yes | 3 | yes (town, exact) | yes | no | 13 | #26 66064 / #2 65621 / #24 66082 |
| 134 | 中拉諾西亞 | s1f1 | s1f1 | no | 15 | yes (field, exact) | yes | yes | 10 | - / - / #4 65998 |
| 135 | 拉諾西亞低地 | s1f2 | s1f2 | no | 16 | yes (field, exact) | yes | yes | 11 | #45 66217 / #44 66217 / #15 65942 |
| 137 | 東拉諾西亞 | s1f3 | s1f3 | no | 17 | yes (field, exact) | yes | yes | 14 | #95 66347 / #94 66347 / #93 66347 |
| 138 | 西拉諾西亞 | s1f4 | s1f4 | yes | 18 | yes (field, exact) | yes | yes | 12 | #28 65781 / #27 65781 / #13 65938 |
| 139 | 拉諾西亞高地 | s1f5 | s1f5 | no | 19 | yes (field, exact) | yes | yes | 6 | #61 69396 / #60 69396 / #59 69396 |
| 140 | 西薩納蘭 | w1f1 | w1f1 | yes | 20 | yes (field, exact) | yes | yes | 18 | #12 66159 / #31 66196 / #30 66196 |
| 141 | 中薩納蘭 | w1f2 | w1f2 | yes | 21 | yes (field, exact) | yes | yes | 12 | #5 66131 / #40 65808 / #39 65808 |
| 145 | 東薩納蘭 | w1f3 | w1f3 | yes | 22 | yes (field, exact) | yes | yes | 22 | #34 66046 / #33 66046 / #32 66046 |
| 146 | 南薩納蘭 | w1f4 | w1f4 | yes | 23 | yes (field, exact) | yes | yes | 13 | #42 65879 / #41 65879 / #40 65879 |
| 147 | 北薩納蘭 | w1f5 | w1f5 | yes | 24 | yes (field, exact) | yes | yes | 5 | #165 66573 / #164 66573 / #163 66573 |
| 148 | 黑衣森林中央林區 | f1f1 | f1f1 | yes | 4 | yes (field, exact) | yes | yes | 21 | #30 66213 / #5 65564 / #28 66213 |
| 152 | 黑衣森林東部林區 | f1f2 | f1f2 | yes | 5 | yes (field, exact) | yes | yes | 13 | #44 66216 / #43 66216 / #42 66216 |
| 153 | 黑衣森林南部林區 | f1f3 | f1f3 | no | 6 | yes (field, exact) | yes | yes | 15 | #59 66261 / #58 66261 / #57 66261 |
| 154 | 黑衣森林北部林區 | f1f4 | f1f4 | no | 7 | yes (field, exact) | yes | yes | 8 | #85 69399 / #84 69399 / #83 69399 |
| 155 | 庫爾札斯中央高地 | r1f1 | r1f1 | no | 53 | yes (field, exact) | yes | yes | 24 | #119 66420 / #118 66420 / #117 66420 |
| 156 | 摩杜納 | l1f1 | l1f1 | no | 25 | yes (field, exact) | yes | yes | 8 | #155 66520 / #154 66520 / #153 66520 |
| 181 | 利姆薩・羅敏薩 | s1t1_opening | s1t1 | no | 11 | yes via bg sibling of 128 (town; INFERRED) | yes | no | 3 | - / - / #1 65643 |
| 182 | 烏爾達哈現世回廊 | w1t1_opening | w1t1 | no | 13 | yes via bg sibling of 130 (town; INFERRED) | yes | no | 4 | #1 66130 / - / - |
| 183 | 格里達尼亞新街 | f1t1_opening | f1t1 | no | 2 | yes via bg sibling of 132 (town; INFERRED) | yes | no | 4 | - / #1 65575 / - |
| 198 | 提督室 | s1e4 | s1e4 | no | 75 | yes (indoor, exact) | no | no | 2 | - / - / #23 66081 |
| 204 | 神勇隊司令室 | f1e4 | f1e4 | no | 68 | yes (indoor, exact) | no | no | 2 | - / #22 65983 / - |
| 205 | 芙蓉圓桌 | f1e5 | f1e5 | no | 69 | yes (indoor, exact) | no | no | 2 | - / #24 65985 / - |
| 210 | 銀胄團總長室 | w1e4 | w1e4 | no | 78 | yes (indoor, exact) | no | no | 2 | #23 66087 / - / - |
| 212 | 砂之家 | w1e6 | w1e6 | no | 80 | yes (indoor, exact) | no | no | 28 | #33 66045 / #32 66045 / #31 66045 |
| 225 | 黑衣森林中央林區 | e0002 | f1f1 | no | 4 | yes via bg sibling of 148 (field; INFERRED) | yes | yes | 1 | - / #11 65665 / - |
| 226 | 黑衣森林中央林區 | e0003 | f1f1 | no | 4 | yes via bg sibling of 148 (field; INFERRED) | yes | yes | 1 | - / #22 65983 / - |
| 227 | 黑衣森林中央林區 | e0004 | f1f1 | no | 4 | yes via bg sibling of 148 (field; INFERRED) | yes | yes | 1 | - / #20 65697 / - |
| 232 | 黑衣森林南部林區 | e0016 | f1f3 | no | 6 | yes via bg sibling of 153 (field; INFERRED) | yes | yes | 1 | #65 69398 / #64 69398 / #63 69398 |
| 233 | 黑衣森林中央林區 | e0001 | f1f1 | no | 4 | yes via bg sibling of 148 (field; INFERRED) | yes | yes | 1 | - / #7 65981 / - |
| 248 | 中薩納蘭 | e0017 | w1f2 | no | 21 | yes via bg sibling of 141 (field; INFERRED) | yes | yes | 1 | #11 65856 / - / - |
| 249 | 拉諾西亞低地 | e0018 | s1f2 | no | 16 | yes via bg sibling of 135 (field; INFERRED) | yes | yes | 1 | - / - / #19 65950 |
| 252 | 中拉諾西亞 | e0038 | s1f1 | no | 15 | yes via bg sibling of 134 (field; INFERRED) | yes | yes | 1 | - / - / #6 66079 |
| 270 | 中薩納蘭 | e0041 | w1f2 | no | 21 | yes via bg sibling of 141 (field; INFERRED) | yes | yes | 1 | #7 66086 / - / - |
| 271 | 中薩納蘭 | e0042 | w1f2 | no | 21 | yes via bg sibling of 141 (field; INFERRED) | yes | yes | 1 | #23 66087 / - / - |
| 272 | 中拉諾西亞 | e0039 | s1f1 | no | 15 | yes via bg sibling of 134 (field; INFERRED) | yes | yes | 1 | - / - / #11 66005 |
| 273 | 西薩納蘭 | e0043 | w1f1 | no | 20 | yes via bg sibling of 140 (field; INFERRED) | yes | yes | 1 | #21 65872 / - / - |
| 274 | 烏爾達哈現世回廊 | e0046 | w1t1 | no | 13 | yes via bg sibling of 130 (town; INFERRED) | yes | no | 1 | #32 66196 / #31 66196 / #30 66196 |
| 275 | 東薩納蘭 | e0047 | w1f3 | no | 22 | yes via bg sibling of 145 (field; INFERRED) | yes | yes | 1 | #42 65879 / #41 65879 / #40 65879 |
| 277 | 黑衣森林東部林區 | e0048 | f1f2 | no | 5 | yes via bg sibling of 152 (field; INFERRED) | yes | yes | 1 | #44 66216 / #43 66216 / #42 66216 |
| 278 | 西薩納蘭 | e0049 | w1f1 | no | 20 | yes via bg sibling of 140 (field; INFERRED) | yes | yes | 1 | #46 66218 / #45 66218 / #44 66218 |
| 279 | 拉諾西亞低地 | e0050 | s1f2 | no | 16 | yes via bg sibling of 135 (field; INFERRED) | yes | yes | 1 | #45 66217 / #44 66217 / #43 66217 |
| 280 | 西拉諾西亞 | e0040 | s1f4 | no | 18 | yes via bg sibling of 138 (field; INFERRED) | yes | yes | 1 | - / - / #21 66080 |
| 301 | 庫爾札斯中央高地 | e0051 | r1f1 | no | 53 | yes via bg sibling of 155 (field; INFERRED) | yes | yes | 1 | #127 66448 / #126 66448 / #125 66448 |
| 302 | 庫爾札斯中央高地 | e0052 | r1f1 | no | 53 | yes via bg sibling of 155 (field; INFERRED) | yes | yes | 1 | #135 66477 / #134 66477 / #133 66477 |
| 303 | 黑衣森林東部林區 | e0058 | f1f2 | no | 5 | yes via bg sibling of 152 (field; INFERRED) | yes | yes | 1 | #58 66260 / #57 66260 / #56 66260 |
| 304 | 庫爾札斯中央高地 | e0059 | r1f1 | no | 53 | yes via bg sibling of 155 (field; INFERRED) | yes | yes | 1 | #154 66519 / #153 66519 / #152 66519 |
| 305 | 摩杜納 | e0060 | l1f1 | no | 25 | yes via bg sibling of 156 (field; INFERRED) | yes | yes | 1 | #162 66057 / #161 66057 / #160 66057 |
| 306 | 南薩納蘭 | e0061 | w1f4 | no | 23 | yes via bg sibling of 146 (field; INFERRED) | yes | yes | 1 | #83 66318 / #82 66318 / #81 66318 |
| 307 | 拉諾西亞低地 | e0062 | s1f2 | no | 16 | yes via bg sibling of 135 (field; INFERRED) | yes | yes | 1 | #95 66347 / #94 66347 / #93 66347 |
| 308 | 摩杜納 | e0065 | l1f1 | no | 25 | yes via bg sibling of 156 (field; INFERRED) | yes | yes | 1 | #160 66540 / #159 66540 / #158 66540 |
| 309 | 摩杜納 | e0066 | l1f1 | no | 25 | yes via bg sibling of 156 (field; INFERRED) | yes | yes | 1 | #161 66541 / #160 66541 / #159 66541 |
| 330 | 西拉諾西亞 | e0087 | s1f4 | no | 18 | yes via bg sibling of 138 (field; INFERRED) | yes | yes | 1 | #145 66503 / #144 66503 / #143 66503 |
| 331 | 呼嘯眼週邊 | r1fa_event | r1fa | no | 98 | no (solo-duty field variant (*fa): an instance) | no | no | 1 | #148 66055 / #147 66055 / #146 66055 |
| 335 | 摩杜納 | l1f1_event | l1f1 | no | 25 | yes via bg sibling of 156 (field; INFERRED) | yes | yes | 1 | #162 66057 / #161 66057 / #160 66057 |
| 1036 | 沙斯塔夏溶洞 | s1d1_re | s1d1 | no | 31 | no (intended use 29: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #28 65781 / #27 65781 / #26 65781 |
| 1037 | 塔姆・塔拉墓園 | f1d1_re | f1d1 | no | 8 | no (intended use 3: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #30 66213 / #29 66213 / #28 66213 |
| 1039 | 托托・拉克千獄 | f1r1_re | f1r1 | no | 9 | no (intended use 3: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #66 66050 / #65 66050 / #64 66050 |
| 1040 | 靜語莊園 | f1d2_re | f1d2 | no | 48 | no (intended use 3: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #91 66337 / #90 66337 / #89 66337 |
| 1041 | 布雷福洛克斯野營地 | s1d2_re | s1d2 | no | 45 | no (intended use 3: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #102 66368 / #101 66368 / #100 66368 |
| 1042 | 石衛塔 | r1d1_re | r1d1 | no | 37 | no (bg r1d1 absent from served-index) | no | no | 1 | #136 66488 / #135 66488 / #134 66488 |
| 1043 | 帝國南方堡 | w1d4_re | w1d4 | no | 47 | no (bg w1d4 absent from served-index) | no | no | 1 | #167 69409 / #166 69409 / #165 69409 |
| 1044 | 天幕魔導城 | w1d5_re | w1d5 | no | 56 | no (intended use 3: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #168 66060 / #167 66060 / #166 66060 |
| 1046 | 歐・葛莫羅火口神殿 | s1fa_re | s1fa | no | 33 | no (solo-duty field variant (*fa): an instance) | no | no | 1 | #112 66393 / #111 66393 / #110 66393 |
| 1047 | 呼嘯眼石塔群 | r1fa_re | r1fa | no | 39 | no (solo-duty field variant (*fa): an instance) | no | no | 1 | #148 66055 / #147 66055 / #146 66055 |
| 1053 | 後營門 | w1d5_event | w1d5 | no | 764 | no (intended use 3: instance (dungeon/raid/trial/quest battle)) | no | no | 1 | #169 70058 / #168 70058 / #167 70058 |

## Not served today (12 of 71 territories)

- 331 呼嘯眼週邊 (r1fa_event, bg r1fa): no (solo-duty field variant (*fa): an instance); 1 quests; step kinds talk 1
- 1036 沙斯塔夏溶洞 (s1d1_re, bg s1d1): no (intended use 29: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds duty-entry 1
- 1037 塔姆・塔拉墓園 (f1d1_re, bg f1d1): no (intended use 3: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds duty-entry 1
- 1039 托托・拉克千獄 (f1r1_re, bg f1r1): no (intended use 3: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds duty-entry 2
- 1040 靜語莊園 (f1d2_re, bg f1d2): no (intended use 3: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds duty-entry 2
- 1041 布雷福洛克斯野營地 (s1d2_re, bg s1d2): no (intended use 3: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds duty-entry 1
- 1042 石衛塔 (r1d1_re, bg r1d1): no (bg r1d1 absent from served-index); 1 quests; step kinds duty-entry 2
- 1043 帝國南方堡 (w1d4_re, bg w1d4): no (bg w1d4 absent from served-index); 1 quests; step kinds duty-entry 1
- 1044 天幕魔導城 (w1d5_re, bg w1d5): no (intended use 3: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds duty-entry 2
- 1046 歐・葛莫羅火口神殿 (s1fa_re, bg s1fa): no (solo-duty field variant (*fa): an instance); 1 quests; step kinds duty-entry 1
- 1047 呼嘯眼石塔群 (r1fa_re, bg r1fa): no (solo-duty field variant (*fa): an instance); 1 quests; step kinds duty-entry 2
- 1053 後營門 (w1d5_event, bg w1d5): no (intended use 3: instance (dungeon/raid/trial/quest battle)); 1 quests; step kinds quest-battle 1, talk 1

## Monsters (BNpcName) that must spawn per territory for kill steps

Name tags: sheet = from the TC quest text SeString macro; evidence-pack = bound through a 3.x spawn capture; inferred = listener ConditionType 1. `spawn data` shows whether `data/original-client/spawns/<territory>.json` (candidate tier, not client layout) places that BNpcName. Counts/targets are in the plan.

### 134 中拉諾西亞 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 283 | 哥布林劫匪 | 66002 | evidence-pack | False |
| 962 | 海岸蛞蝓 | 65938 | evidence-pack | False |

### 135 拉諾西亞低地 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 417 | 碼頭溝鼠 | 66345 | evidence-pack | True |
| 570 | 盧恩族拍岸手 | 65951 | evidence-pack | False |
| 678 | 溝鼠王 | 66345 | evidence-pack | False |
| 1986 | 農場古卜 | 66346 | evidence-pack | False |

### 137 東拉諾西亞 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 396 | 糞蚊群 | 66382 | sheet | True |
| 1976 | 膨脹夜蟾蜍 | 66348 | evidence-pack | False |
| 2002 | 謝茲姆 | 66386 | evidence-pack | False |

### 138 西拉諾西亞 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 963 | 炬光炸彈 | 65939 | evidence-pack | False |

### 139 拉諾西亞高地 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 28 | 夸爾幼獸 | 69397 | sheet | True |

### 141 中薩納蘭 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 328 | 屈伊伯龍男爵三世 | 69389 | evidence-pack | False |
| 575 | 銀礦爬蟲 | 65843 | evidence-pack | False |

### 145 東薩納蘭 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 1177 | 蜥蜴人破壞者 | 66154 | evidence-pack | False |
| 1218 | 腐屍守衛 | 66157 | evidence-pack | False |
| 1219 | 腐屍法師 | 66157 | evidence-pack | False |
| 1988 | 帝國軍密探 | 66054 | evidence-pack | False |
| 1997 | 骸旅團兵卒 | 66292 | evidence-pack | False |

### 146 南薩納蘭 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 307 | 鮟鱇 | 66358 | sheet | True |
| 1977 | 碎岩拳 塔納德・夏 | 66357 | evidence-pack | False |
| 1978 | 藍布頓蠕蟲 | 66358 | evidence-pack | False |
| 1984 | 阿拉米格的年輕人 | 66314 | evidence-pack | False |

### 148 黑衣森林中央林區 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 43 | 沙蚤 | 69390 | inferred | True |
| 120 | 安樂蜥 | 69391 | inferred | True |
| 590 | 北方兀鷲 | 65917 | evidence-pack | False |
| 592 | 鈍蟾蜍 | 65923 | evidence-pack | False |
| 1982 | 水晶守護者 | 69406 | evidence-pack | False |

### 152 黑衣森林東部林區 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 33 | 食腐獸 | 66246 | evidence-pack | True |
| 58 | 第三大隊繩鬥士 | 66255 | evidence-pack | True |
| 59 | 第三大隊騎士 | 66255 | evidence-pack | True |
| 60 | 第三大隊拳鬥士 | 66255 | evidence-pack | True |
| 61 | 第三大隊旗手 | 66255 | evidence-pack | True |
| 223 | 席茲雛鳥 | 69394 | sheet | True |
| 2157 | 凝血巨蠅 | 69394 | sheet | True |

### 153 黑衣森林南部林區 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 4 | 雄羚羊 | 66310 | sheet | True |
| 34 | 堅鋼龜 | 69401 | evidence-pack | True |
| 57 | 第三大隊十夫長 | 66274 | evidence-pack | False |
| 58 | 第三大隊繩鬥士 | 66274 | evidence-pack | False |
| 59 | 第三大隊騎士 | 69398 | evidence-pack | False |
| 61 | 第三大隊旗手 | 66274 | evidence-pack | False |
| 2001 | 哥布林伏兵 | 66311 | evidence-pack | False |

### 154 黑衣森林北部林區 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 207 | 浮游之眼 | 66335 | evidence-pack | False |
| 224 | 席茲 | 69400 | sheet | True |
| 1985 | 加重禍蛛蠍 | 66322 | evidence-pack | False |

### 155 庫爾札斯中央高地 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 46 | 離子電 | 66475 | evidence-pack | True |
| 114 | 冰元精 | 69405 | sheet | True |
| 236 | 亡魂 | 66518 | evidence-pack | False |
| 1989 | 神秘的襲擊者 | 66422, 66425 | evidence-pack | False |
| 2060 | 斑紋泥沼蠑螈 | 66463 | evidence-pack | False |

### 156 摩杜納 (served)

| BNpcName | Name (TC) | Quests | Name tag | In spawn dataset |
|---:|---|---|---|---|
| 43 | 沙蚤 | 66522 | evidence-pack | False |
| 46 | 離子電 | 66537 | evidence-pack | True |
| 1810 | 第五大隊繩鬥士 | 69407 | inferred | True |
| 1811 | 第五大隊騎士 | 69407 | inferred | True |
| 1812 | 第五大隊拳鬥士 | 69407 | inferred | True |
| 1813 | 第五大隊旗手 | 69407 | inferred | True |

### Kill targets with no BNpcName (cannot be placed)

| Quest | Name | Seq | BNpcBase | Territory |
|---:|---|---:|---:|---:|
| 66004 | 海盜往事 | 1 | 348 | 134 |
| 66004 | 海盜往事 | 1 | 349 | 134 |
| 65912 | 制裁侵略者！ | 2 | 771 | 148 |
| 66039 | 奪回娜夏孔雀石！ | 1 | 187 | 140 |
| 66039 | 奪回娜夏孔雀石！ | 1 | 187 | 140 |
| 66039 | 奪回娜夏孔雀石！ | 1 | 187 | 140 |
| 65865 | 嗡嗡嗡的傢伙們 | 1 | 136 | 140 |
| 66446 | 洗清嫌疑 | 1 | 1904 | 155 |
| 66538 | 另一類軍禮 | 1 | 55 | 156 |
| 66538 | 另一類軍禮 | 1 | 55 | 156 |
| 69407 | 另一類軍裝 | 1 | 55 | 156 |
