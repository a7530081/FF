# msq-b: 2.0 main story inventory, stations 47-76

Read-only static inventory (nothing built, run or started). Labels: MEASURED = read from a local file (file + questId/seq, or file:line); INFERRED = reading of that data; OPEN = needs the client or a source not found. No statement here is client behaviour. Names (quests, NPCs, monsters, places) are copied from the local TC data (`msq-arr.json`, `definitions-e25d.json`).

Sources read: `data/original-client/quests/{msq-arr, definitions-e25d, coverage-arr-e25d, playable, playable-blocked-e25d, station-trial, scene-flags, range-triggers}.json`, `data/original-client/quest-battles/{57,13,58}.json`, `data/original-client/duties/cfc-1.json`, `work/codex/arr-base/quest-status.json` (Codex clue, used for the station numbers and as a cross-check only), `work/original-client-run/event_flow.py`, `src/Reimagined.Runs/ClientQuests.cs`, `work/e26/specs/stations-5-16.md` (format and gate vocabulary G1-G5).

## 0. Station numbering and boundary (read this first)

Station numbers are the ones in `work/codex/arr-base/quest-status.json` `stations` (MEASURED). They agree with `stations-5-16.md` (station 5 = 65981 Gridania / 66079 Limsa / 66086 Ul'dah). After the three city routes merge into `msq-arr.json` `convergenceSuffix` (starts 65781), Ul'dah is exactly one station ahead of Gridania and Limsa (65781 = U26, G25, L25; 66311 = U73, G72, L72). So "stations 47-76" is two slightly different windows:

| Route | station 47 | station 76 |
|---|---|---|
| Gridania / Limsa | 66251 初次接觸 | 66318 小阿拉米格的大麻煩 |
| Ul'dah | 66246 誘人的特產 | 66314 威爾雷德的邀請 |

Because the path is strictly linear after the merge, I cover the union: 66246 .. 66318 = 31 quests (the suffix order, verified by the `previous` lists: each quest has exactly one previous, `all`). Boundaries for neighbouring files: the previous file should end at 66245 (U46; G/L 45) and the next one starts at 66319 (G/L 77, U78). 66246 is G/L 46 but U47 and is included here; 66318 is G/L 76 and U77 and is included here.

The St column below is "G/L-U" (the Gridania/Limsa number, then the Ul'dah number).

## 1. How "exact blocker" is read

Gates as in `stations-5-16.md` section 2, with today's line numbers:

- G1 front capability set `SUPPORTED_CAPABILITIES = {guild-join, scene-zone-move, hand-over, cutscene}` at `work/original-client-run/event_flow.py:370`, applied in `_available` `:377` (`unsupported_capabilities` `:398`; hand-over additionally needs `OF_QUEST_ALLOW_HANDOVER=1` `:394`; a `cutscene` quest needs the SceneRun path `OF_SCENES_NEW=1` `:401`).
- G2 host capability set `FrontServedCapabilities` at `src/Reimagined.Runs/ClientQuests.cs:101`, `Reachable` `:106-117` (interim skill lock).
- G3 not in `playable.json` (both sides load only it, `bridge_front.py:813`). 16 of the 31 are in it, 15 are not.
- G4 `scenesBlocked` steps (`event_flow.py:207`, `:220`, `:392`), and the "order-dp" scene mappings that the generator refuses to list (`playable-blocked-e25d.json` reasons).
- G5 missing code path after accept (EObj click, event enemy spawn, emote, quest-battle enter, duty enter, trade).

Hidden needs are derived from the steps (interactions, targetEobj, kills, tradeItems), not from `capabilities`. The trial switches that exist today (OF_QUEST_EOBJ, OF_QUEST_BATTLE, OF_QUEST_EVENT_ENEMIES, OF_QUEST_EMOTE, OF_QUEST_RANGE) are default off and none of them has been exercised for these quests (`station-trial.json` lists only 69393 from this window, as `listed: true` with the emote switch; MEASURED).

"Chain" matters: every quest here has one `previous` (all), the first quest 66246 follows 66245 (in playable), and 66246 is not offered, so by natural play nothing in the window can be reached (INFERRED from the linear list and G3). The `needsTestGrant` column of playable.json names the grant the test aid (`questgrant`) would need.

## 2. Summary table

Caps = `capabilities` of `definitions-e25d.json`; Hidden = needs found in the steps that `capabilities` does not list. P = in playable.json. Codex = `quest-status.json` status (clue).

| St (G/L-U) | Quest | TC name | Lv | P | Caps (def) | Hidden needs (steps) | Exact blocker |
|---|---|---|---|---|---|---|---|
| 46-47 | 66246 | 誘人的特產 | 20 | no | event-enemies | 2 EObj「指定地點」 (eobjBaseId null), report trade 琥珀色藥液 + 乳根 | G3; G1/G2 event-enemies (K1); gate: step 1 talk order-dp; EObj order-dp |
| 47-48 | 66251 | 初次接觸 | 21 | no | emote | reward choice; step 2 talk join-only | G3; G1/G2 emote; gate: step 1 talk order-dp |
| 48-49 | 69393 | 輕快的問候 | 21 | yes (needsTestGrant 66251) | emote | 3 NPC targets, counter 3, all 6 interactions order-dp | G1/G2 emote (listed-held); chain 66251 |
| 49-50 | 69394 | 林中摯友 | 21 | no | none | 3 EObj「紅菇」 pick-ups, 2 kills with INFERRED names, report trade 紅菇 | G3; gate: step 1 talk order-dp |
| 50-51 | 66255 | 陌生人 | 21 | no | event-enemies | EObj「可疑的木箱」 order-dp, range trigger 4289786, report trade 補給品清單, reward choice | G3; G1/G2 event-enemies (K1, 4 enemies) |
| 51-52 | 66260 | 克拉克希奧的決心 | 22 | no | quest-battle, scene-zone-move | step 3 EObj「透明的絲線」x2 + null-territory target; QB57 | G3; gate: step 3 no scene mapping; G5 quest-battle |
| 52-53 | 66261 | 飄蕩的族長 | 22 | yes (needsTestGrant 66260) | none | scene 4 flag 0xC02 (scene-flags.json) | none of its own; chain only |
| 53-54 | 69395 | 巴斯卡隆的規矩 | 22 | yes | none | step 1 ToDo is "use 〔…〕 on NPC" typed `talk` | none listed; use-action OPEN |
| 54-55 | 69396 | 永不忘懷 | 23 | yes | hand-over | NPCs in 3 other territories (129, 138, 139), 2 trades + report trade | OF_QUEST_ALLOW_HANDOVER=1; item source OPEN |
| 55-56 | 69397 | 佳釀 | 23 | yes | none | report trade 夸爾幼獸的鬍鬚 (drop source OPEN) | none listed; hidden trade |
| 56-57 | 66273 | 成熟的友情 | 23 | yes | none | report trade 盧恩濁酒 x2 (source OPEN), reward choice | none listed; hidden trade |
| 57-58 | 66274 | 穿針引線 | 23 | no | event-enemies | 5 EObj「指定地點」, reward choice | G3; G1/G2 event-enemies (K1, 3 enemies) |
| 58-59 | 69398 | 浮出水面的犯人 | 23 | no | event-enemies, quest-battle, scene-zone-move | K2, QB13, 4 gates | G3; K2 OPEN; quest-battle; unmapped step 4 |
| 59-60 | 66050 | 千獄深處的響聲 | 24 | no | instance-duty | 3 cutscenes on scene 4, reward choice | G3; gate: step 1 talk order-dp; duty enter (G5) |
| 60-61 | 66279 | 巴斯卡隆的禮物 | 24 | yes (needsTestGrant 66050) | none | report trade 阿澤瑪玫瑰精油 x2 | none of its own; chain only |
| 61-62 | 66280 | 蠻神拉姆 | 24 | no (not in definitions) | n/a | untyped step 1: emote on a mark + EObj 2001957 + cutscene 242 | G3; definition absent; step untyped |
| 62-63 | 66282 | 從森林歸來 | 24 | no (not in definitions) | n/a | untyped step 2: enter 砂之家; cutscene 96 | G3; definition absent; step untyped |
| 63-64 | 66283 | 不祥的感覺 | 24 | yes (needsTestGrant 66282) | none | none | chain only |
| 64-65 | 66284 | 橋上的證言 | 24 | no | none | none | G3; gate: step 1 three talks order-dp (only blocker) |
| 65-66 | 66292 | 佯動的狼煙 | 25 | no | event-enemies | EObj「指定地點」x3 order-dp, report trade 拉爾戈護身符 | G3; G1/G2 event-enemies (K1) |
| 66-67 | 66293 | 向小阿拉米格出發 | 25 | yes (needsTestGrant 66292) | none | none | chain only |
| 67-68 | 66297 | 外來者的奮鬥 | 25 | yes | hand-over | 3 trades 薩納蘭紅茶, reward choice | OF_QUEST_ALLOW_HANDOVER=1 |
| 68-69 | 66298 | 故鄉之土重於金 | 25 | yes | none | reward choice | none |
| 69-70 | 66299 | 阿拉米格解放軍 | 26 | yes | none | none | none |
| 70-71 | 66301 | 冷酷的森林聖靈 | 26 | yes | none | none | none |
| 71-72 | 66310 | 獸角製藥帶來的緣份 | 27 | yes | hand-over | kill name INFERRED, 3 trades 羚羊的大角 / 去膿藥膏 | OF_QUEST_ALLOW_HANDOVER=1; kill qty 4 vs 0 |
| 72-73 | 66311 | 異邦的羈絆 | 27 | no | event-enemies | K2 (kill + talk target 加里艾恩) | G3; K2 OPEN |
| 73-74 | 66312 | 再次光臨小阿拉米格 | 27 | yes (needsTestGrant 66311) | none | report trade 梅弗里德的推薦信 x2 | chain only; hidden trade |
| 74-75 | 66313 | 秘密企圖 | 27 | yes | none | 4 talks order-exact, reward choice | none |
| 75-76 | 66314 | 威爾雷德的邀請 | 27 | no | event-enemies | K2 (2 event enemies + talk target 威爾雷德) | G3; K2 OPEN |
| 76-77 | 66318 | 小阿拉米格的大麻煩 | 27 | no | eobj-interact, hand-over, quest-battle, scene-zone-move | 2 EObj, 2 trades, QB58, null-territory targets | G3; gate: steps 1 and 3 order-dp; quest-battle |

## 3. Per-quest inventory

Format per quest: issuer -> receiver (territory), previous, steps, then the points the summary table could not hold. Every territory name is the TC `territoryName` in `msq-arr.json`.

### 66246 誘人的特產 (St 46-47, Lv 20)
- 羅爾佛・霍桑 (152 黑衣森林東部林區) -> same. Previous 66245 (the only previous).
- Steps: 0 accept; 1 talk 羅莎・霍桑 (head scene 2, order-dp); 2 kill (UI8AL todo "在〔…〕使用〔…〕 從〔…〕身上得到〔…〕"): two EObj named 指定地點, scenes 3 and 4 both order-dp, `completesStep` false; kill row bnpcNameId 33 食腐獸, event enemy Level row 4278224? No: levelRow 4277224 in 152 at (-391.547, -0.018, 191.454), evidence "client-sheet listener (ToDo 255) + Level row"; report 羅爾佛・霍桑 scenes 5 -> 6 with a trade of 琥珀色藥液 (2000571) and 乳根 (2000831).
- Capabilities: event-enemies. Hidden: EObj click and item use (both EObj have eobjBaseId null), report trade.
- In playable.json: no. Gate text: "steps [1] are mapped by order alone (order-dp)". Codex: OPEN.
- Gaps: how the click on 指定地點 relates to the spawn of 食腐獸 (Codex request B4, OPEN); source of the two trade items OPEN.

### 66251 初次接觸 (St 47-48, Lv 21)
- 羅爾佛・霍桑 (152) -> 科姆希奧 (152). Previous 66246.
- Steps: 0 accept; 1 talk 阿姆蘭 (scene 2, order-dp); 2 talk 科姆希奧 (scene 4, join); 3 use-emote 「跳舞」 at 科姆希奧 (scenes 5 and 6 join, `completesStep` false); report 科姆希奧 scene 9.
- Caps: emote. Reward choice (coverage `rewardChoice` true).
- Not in playable.json. Gate: step 1 order-dp.
- Gaps: emote target form (instance vs ENpcBase) is INFERRED in the `OF_QUEST_EMOTE` design (docs/original-client-play.md section "做了什麼" table); never played.

### 69393 輕快的問候 (St 48-49, Lv 21)
- 伊達 (152) -> same. Previous 66251.
- Steps: 0 accept; 1 use-emote 「跳舞」 on 阿密希亞, 諾蕾克希亞, 德蕾希亞 (counter UI8AL 3; scenes 5-10 all order-dp, `completesStep` false); report 伊達 scene 11.
- Caps: emote. In playable.json (tier A, `needsTestGrant [66251]`) and the only quest of this window in `station-trial.json` (`listed: true`, capability switch OF_QUEST_EMOTE). Codex: installed true, blocked by emote.
- Live script already exists: `work/e26/live/stations.md:173` (section "D 場"). Nothing measured.

### 69394 林中摯友 (St 49-50, Lv 21)
- 帕帕力莫 (152) -> 科姆希奧 (152). Previous 69393.
- Steps: 0 accept; 1 talk 伊梅狄亞 (scene 2, order-dp); 2 kill: kills 席茲雛鳥 (BNpcName 223, qty 1) and 凝血巨蠅 (2157, qty 1), both `nameEvidence: INFERRED`, spawnTerritories [152]; three todos (討伐, 討伐, 獲取〔…〕x3 UI8AL); three EObj「紅菇」 (scenes 3, 4, 8 order-dp); report 科姆希奧 scenes 9 -> 10 with a trade of 紅菇 (2003005).
- Caps: none, but hidden eobj-interact x3 (eobjBaseId null) and a trade. Not in playable.json. Gate: step 1 order-dp only. Codex: 等實機 (says order-dp is the only listed obstacle).
- Gaps: both BNpcName bindings are INFERRED, so `tools/job_audit/check_enemy_names.py` cannot accept them; item 紅菇 pickup path is OPEN (kill count 1+1 vs 獲取 3 items).

### 66255 陌生人 (St 50-51, Lv 21)
- 科姆希奧 (152) -> same. Previous 69394.
- Steps: 0 accept; 1 talk x4 (佩里克希亞, 納特哈希奧, 蒙娜, 維克多; order-exact; ToDo "收集可疑人影的情報" has qty 0, counter UI8AL); 2 talk 科姆希奧 (scene 6 join); 3 kill (UI8AH): four event enemies 第三大隊繩鬥士 (BNpcName 58, base 1895, Level 4278151), 第三大隊騎士 (59, 1896, 4278153), 第三大隊拳鬥士 (60, 1897, 4278162), 第三大隊旗手 (61, 1898, 4278167), all territory 152, qty 0, evidence pack-reference + Level row; EObj「可疑的木箱」 scenes 7, 8 (order-dp); report 科姆希奧 scenes 12 -> 13 with a trade of 補給品清單 (2000578), plus EObj scene 15 (order-dp).
- Event range: `range-triggers.json` row questId 66255 seq 3, eventType 10, Level row 4289786, territory 152, cylinder radius 5.816 at (-102.045, -7.236, 259.894) (needs `OF_QUEST_RANGE`).
- Caps: event-enemies (K1: the kill step has no talk target). Reward choice. Not in playable.json. Codex: waiting on event-enemies only; my reading adds EObj, range and trade needs (INFERRED, not played).

### 66260 克拉克希奧的決心 (St 51-52, Lv 22)
- 科姆希奧 (152) -> same. Previous 66255.
- Steps: 0 accept; 1 talk 克拉克希奧 (scene 2 order-exact); 2 talk 科姆希奧 (scene 3 join, `startsQuestBattle` 57, scenes 3 -> 4); 3 talk 克拉克希奧 (target territory null): EObj and "透明的絲線" x2, scenes 5, 6, 90 all order-dp; quest-battle step; report 科姆希奧 scene 11.
- QB57 (see section 4). Caps: quest-battle, scene-zone-move. Gate: "steps [3] have no scene mapping". Not in playable.json.
- Side effect: this quest is the unlock used for mount speed in 140/141/148 (`docs/original-client-play.md:1893`; marking it complete did not change speed in the owner test v2).

### 66261 飄蕩的族長 (St 52-53, Lv 22)
- 科姆希奧 (152) -> 巴斯卡隆 (153 黑衣森林南部林區). Previous 66260.
- Steps: 0 accept; 1 talk 沃爾賽勒 (132 格里達尼亞新街, scene 2 join); 2 talk 吉亞・莫爾酷 (148 黑衣森林中央林區, scene 3 order-exact); report 巴斯卡隆 scene 4. Scene 4 flag 0xC02 listed in `scene-flags.json` (source ref-sapphire-3.3, INFERRED).
- In playable.json, `needsTestGrant [66260]`. No own blocker. Four territories in one quest (152 -> 132 -> 148 -> 153).

### 69395 巴斯卡隆的規矩 (St 53-54, Lv 22)
- 巴斯卡隆 (153) -> same. Previous 66261.
- Steps: 0 accept; 1 talk 中原之民醉漢 (scenes 2, 3 order-exact; ToDo 「對中原之民醉漢使用〔…〕」 qty 1, i.e. a use-action, typed `talk`); extra non-completing talk 黑影之民常客 scene 4; report 巴斯卡隆 scene 5 (plus 黑影之民常客 scene 6).
- In playable.json, no capability. OPEN: what the "使用〔…〕" action is (item, emote or ability) and whether the client sends a Talk or a use-action event.

### 69396 永不忘懷 (St 54-55, Lv 23)
- 巴斯卡隆 (153) -> 特特盧恩 (139 拉諾西亞高地). Previous 69395.
- Steps: 1 talk 貝恩興 (129 利姆薩・羅敏薩下層甲板); 2 deliver-item 括括盧恩 (129) with 新鮮的雞蛋 (2003007) and 紅石耳飾 (2003008); 3 talk 威恩伯格 (129); 4 talk 阿爾德福特 (138 西拉諾西亞); report 特特盧恩 with a trade of 紅石耳飾 (scenes 8 -> 9). All talks order-exact.
- Caps: hand-over (`OF_QUEST_ALLOW_HANDOVER=1`). In playable.json (tier C). Needs travel 153 -> 129 -> 138 -> 139.
- Gap: the two items' source is OPEN (granted by scene or by a step; not in the definition).

### 69397 佳釀 (St 55-56, Lv 23)
- 特特盧恩 (139) -> same. Previous 69396.
- Steps: 0 accept; 1 kill 夸爾幼獸 (BNpcName 28, qty 3, UI8BH) bound by legacy layout group `139.ambient.28.28`; report 特特盧恩 scenes 2 -> 3 with a trade of 夸爾幼獸的鬍鬚 (2003009).
- In playable.json, caps none. Hidden: report trade, item drop from the 3 kills (OPEN whether the monster drop is generated by the server).

### 66273 成熟的友情 (St 56-57, Lv 23)
- 特特盧恩 (139) -> 巴斯卡隆 (153). Previous 69397. Steps: accept; report with trade 盧恩濁酒 (2000594) x2 (scenes 2 -> 3). Reward choice: 黑鐵鱗指套 / 棉布弓術手套 / 山羊革連指輕手套 plus 亞拉戈銅幣 x2 (`definitions-e25d` rewards, client-sheet).
- In playable.json; hidden trade; item source OPEN.

### 66274 穿針引線 (St 57-58, Lv 23)
- 巴斯卡隆 (153) -> same. Previous 66273. Steps: accept; 1 kill (UI8AH, "在〔…〕進行調查"): five EObj 指定地點 (scenes 3, 5, 6, 10, 11 order-dp), three event enemies in 153: 第三大隊十夫長 (57, base 55, Level 4278548), 第三大隊繩鬥士 (58, base 61, 4278551), 第三大隊旗手 (61, base 64, 4278555); report scene 12.
- Caps: event-enemies (K1). Not in playable.json. Reward choice. Codex: waiting for event-enemies only; the five order-dp EObj clicks are additional (INFERRED).

### 69398 浮出水面的犯人 (St 58-59, Lv 23)
- 巴斯卡隆 (153) -> same. Previous 66274.
- Steps: 1 talk 勞倫修斯 (territory null in definitions, scene 2 order-exact); 2 kill: event enemy 第三大隊騎士 (59, base 62, Level 4293402, territory 153) plus talk target 勞倫修斯 (K2: kill requirement OPEN), EObj scene 4; 3 talk 勞倫修斯 (153) with `startsQuestBattle` 13 (scenes 6 -> 8, order-dp), EObj scene 7; 4 talk 勞倫修斯 (territory null) two EObj (scenes 9, 10 order-exact); quest-battle step; report 巴斯卡隆 scene 11.
- Caps: event-enemies, quest-battle, scene-zone-move. Four gates: "quest battle 13: entry only at order-dp (owner check)", "steps [4] have no scene mapping", "steps [3] are mapped by order alone", K2 OPEN. Not in playable.json.
- QB13 (section 4).

### 66050 千獄深處的響聲 (St 59-60, Lv 24)
- 巴斯卡隆 (153) -> same. Previous 69398.
- Steps: 1 talk 布盧瓦西朗 (scene 2 order-dp); 2 instance-entry "突破托托・拉克千獄" (scene 3 talk order-dp); 3 instance-entry (scene 4 duty-entry with cutscenes 240, 241, 373, order-dp); report 巴斯卡隆 scene 5.
- Duty: 監獄廢墟托托・拉克千獄 (InstanceContent 1, CFC 1, territoryType 1039, 4 players: tank/healer/melee/ranged per sheet, level 24, sync 27, 90 minutes, final boss 霸星蛛蠍 BNpcName 444; `data/original-client/duties/cfc-1.json`, MEASURED data, "candidate-data; nothing verified in the client"). Quest unlock row: InstanceContent unlock by 66050 (cfc-1.json `duty.unlock`).
- Cutscenes (CUTB): 240 `cut/ffxiv/manfst/manfst30620/manfst30620.cutb`, 241 `manfst30630`, 373 `manfst30640`, all on scene 4 (`msq-arr.json`).
- Caps: instance-duty (closed). Not in playable.json. Gate: step 1 order-dp. Codex REPORT.md:195: a clear of the duty advances only stage 2 in its offline replay (clue). The only entry today is the `duty start` test aid (`work/e26/specs/duty-packets.md` section 0; OF_DUTY_WIRE); no Duty Finder. Party: 4 players means 3 recruited AI members.
- Gaps: arrival PopRange, start/commence positions and wall/door EObj states unknown-to-measure (cfc-1.json `gaps`); reward items undecoded.

### 66279 巴斯卡隆的禮物 (St 60-61, Lv 24)
- 巴斯卡隆 (153) -> 諾蕾克希亞 (152). Previous 66050. Steps: accept; report with trade 阿澤瑪玫瑰精油 (2000595) x2 (scenes 2 -> 3). In playable.json, `needsTestGrant [66050]`. Hidden trade; reward choice.

### 66280 蠻神拉姆 (St 61-62, Lv 24)
- 科姆希奧 (152) -> 沃爾賽勒 (132). Previous 66279.
- Absent from `definitions-e25d.json`; present in `msq-arr.json`. Steps: 0 accept (scenes 0, 1); 1 `unknown` ("special listener 5010000 (duty/battle entry) / 5020000 (content result)"), ToDo 「在風精靈暫留地東邊的印記上做「張望」的情感動作」, actors 5010000 x2, EObj 2001957「指定地點」 and 1007651/52/53; report 沃爾賽勒 scene 8 (ToDo trade 〔…〕). Cutscene 242 (`manfst30710`) on scene 1.
- Codex `arr-catalog-521/report.md` drafts it (Level 4323366, emote 22, special target 5010000; clue only; step "unresolved"). `docs/original-client-play.md:3584` records it as untyped, OPEN.
- Blocker: definition missing from the installed catalog; the step type has no rule mapping.

### 66282 從森林歸來 (St 62-63, Lv 24)
- 沃爾賽勒 (132) -> 敏菲利亞 (212 砂之家). Previous 66280. Not in definitions. Steps: 1 talk 塔塔露 (140 西薩納蘭, scene 2 speaker-join); 2 `unknown` ToDo 「進入砂之家」 (special 5020000, content-result); report 敏菲利亞 scene 4. Cutscene 96 (`manfst30810`) on scene 3. Codex draft: Level 10107837, reward includes 黃昏灣傳送網使用券 33 (clue). Blocker as 66280.

### 66283 不祥的感覺 (St 63-64, Lv 24)
- 敏菲利亞 (212) -> 希希巴魯 (145 東薩納蘭). Previous 66282. Steps: 1 talk 斯威夫特 (130 烏爾達哈現世回廊, order-exact); report 希希巴魯. In playable.json, `needsTestGrant [66282]`. No own blocker.

### 66284 橋上的證言 (St 64-65, Lv 24)
- 希希巴魯 (145) -> same. Previous 66283. Steps: 1 talk 悠閒的商人, 散漫的商人, 多話的商人 (UI8AH; scenes 5, 6, 7 order-dp); report scene 8 plus three non-completing talks (scenes 9-11 order-exact).
- Not in playable.json. The only gate: order-dp (generator says "measure in the client first"). Codex: 等實機.

### 66292 佯動的狼煙 (St 65-66, Lv 25)
- 希希巴魯 (145) -> same. Previous 66284. Steps: 1 kill (「在〔…〕使用〔…〕」): two EObj 指定地點 (scenes 2, 3 order-dp), event enemy 骸旅團兵卒 (BNpcName 1997, base 363, Level 4279981, territory 145); report scene 4 -> 5 with a trade of 拉爾戈護身符 (2000935) and an EObj scene 7 (order-dp).
- Caps: event-enemies (K1). Not in playable.json. Codex: waiting for event-enemies only (clue); EObj and trade are additional (INFERRED).

### 66293 向小阿拉米格出發 (St 66-67, Lv 25)
- 希希巴魯 (145) -> 古恩德巴爾德 (146 南薩納蘭). Previous 66292. Steps: 1 talk 希希菈 (146, order-exact); report scene 3. Scene 3 flag 0xC02 (scene-flags.json, INFERRED). In playable.json, `needsTestGrant [66292]`.

### 66297 外來者的奮鬥 (St 67-68, Lv 25)
- 吉西爾貝爾特 (146) -> same. Previous 66293. Steps: 1 deliver-item to 奧斯里克, 雅雅茲凱, 安古里・里瓦 (three NPC interactions, 薩納蘭紅茶 2000607; counter UI8AH); report scene 8. Reward choice. In playable.json (tier C), needs `OF_QUEST_ALLOW_HANDOVER=1`; item source OPEN.

### 66298 故鄉之土重於金 (St 68-69, Lv 25)
- 吉西爾貝爾特 (146) -> 敏菲利亞 (212). Previous 66297. accept + report; reward choice. In playable.json. No own blocker.

### 66299 阿拉米格解放軍 (St 69-70, Lv 26)
- 敏菲利亞 (212) -> 阿爾布蕾達 (153). Previous 66298. Steps: 1 talk 哈里伯特 (212, order-exact); report scene 3. In playable.json. No own blocker.

### 66301 冷酷的森林聖靈 (St 70-71, Lv 26)
- 梅弗里德 (153) -> same. Previous 66299. Steps: 1 talk 阿爾布蕾達, 2 talk 沙利娜 (both order-exact); report. In playable.json. No own blocker.

### 66310 獸角製藥帶來的緣份 (St 71-72, Lv 27)
- 梅弗里德 (153) -> 法拉蒙德 (153). Previous 66301. Steps: 1 kill 雄羚羊 (BNpcName 4, qty 4 in definitions, `nameEvidence: INFERRED`, spawnTerritories [153]; coverage-arr-e25d shows qty 0, a discrepancy to settle); 2 deliver-item 梅弗里德 and 3 deliver-item 巴斯卡隆 (羚羊的大角 2000612); report 法拉蒙德 with trade 羚羊的大角 + 去膿藥膏 (2000613). Reward choice.
- In playable.json (tier C), needs `OF_QUEST_ALLOW_HANDOVER=1`. Gaps: the kill name is INFERRED (check_enemy_names would flag it); 去膿藥膏 source OPEN.

### 66311 異邦的羈絆 (St 72-73, Lv 27)
- 梅弗里德 (153) -> same. Previous 66310. Steps: 1 talk 阿爾布蕾達, 2 talk 梅弗里德 (join), 3 kill with talk target 加里艾恩 (territory null; non-completing talk scene 3): event enemy 哥布林伏兵 (BNpcName 2001, base 1909, Level 4278416, territory 153, mapId 6, position (353.458, -3.223, 56.478)); 4 talk 加里艾恩 (153); report.
- Caps: event-enemies. Gate: "kill: event enemies + talk target (K2): kill requirement OPEN". Not in playable.json. Reward choice.

### 66312 再次光臨小阿拉米格 (St 73-74, Lv 27)
- 梅弗里德 (153) -> 古恩德巴爾德 (146). Previous 66311. accept; report with trade 梅弗里德的推薦信 (2000614) x2 (scenes 2 -> 3). In playable.json, `needsTestGrant [66311]`. Hidden trade.

### 66313 秘密企圖 (St 74-75, Lv 27)
- 古恩德巴爾德 (146) -> same. Previous 66312. Steps: 1 talk 瓦爾德哈爾, 阿達琳德, 西弗里德, 泰爾博特 (order-exact, UI8AH); report scene 6. Reward choice. In playable.json. No own blocker.

### 66314 威爾雷德的邀請 (St 75-76, Lv 27)
- 雷姆菲恩 (146) -> 古恩德巴爾德 (146). Previous 66313. Steps: 1 kill with talk target 威爾雷德 (non-completing talk scene 2): two event enemies 阿拉米格的年輕人 (BNpcName 1984, Level 4279871 and 4279874, territory 146, mapId 23; ToDo has qty 2 and no counter name); 2 talk 威爾雷德; report.
- Caps: event-enemies; gate K2 OPEN. Not in playable.json. Reward choice.

### 66318 小阿拉米格的大麻煩 (St 76-77, Lv 27)
- 古恩德巴爾德 (146) -> same. Previous 66314.
- Steps: 1 `investigate` (UI8AH) 威爾雷德, 氣得發抖的少女, 氣勢洶洶的年輕人 (all order-dp talks), EObj 贊拉克地圖 and 破舊的匕首 (scenes 5, 6 order-dp), 博特里阿娜 non-completing; 2 deliver-item 古恩德巴爾德 (贊拉克地圖 2000974 + 破舊的匕首 2000973, scenes 10 -> 11), also a talk 博特里阿娜 with `startsQuestBattle` 58 (scenes 12 -> 13, order-exact); 3 talk 威爾雷德 (`startsQuestBattle` 58, scenes 12 -> 13 order-dp; more order-dp talks scenes 16-21); quest-battle step; report scene 22.
- QB58 (section 4). Caps: eobj-interact, hand-over, quest-battle, scene-zone-move. Gate: steps [1, 3] order-dp. Not in playable.json.
- Note: the QB entry is listed twice (step 2 博特里阿娜 and step 3 威爾雷德, both scenes 12 -> 13), so the real trigger NPC is OPEN.

## 4. Duties, quest battles, cutscenes in this window

| Item | Quest | Data (MEASURED) | Status |
|---|---|---|---|
| Quest battle 57 | 66260 | questBattleId 57, territoryType 303 (`e0058`, field served 152), levelSync 26, 30 min (unit INFERRED), entry: talk 科姆希奧 scenes 3 -> 4 (confidence join, prompt by proximity), 3 allies (伊達 and 帕帕力莫 layout, 1 ENPC), 11 enemy placements; adapted waves 3/5/2/1 (改編), start (-286.913, 13.024, -56.194) | enemy names are reference candidates only (睡蕾之森精 boss, 咆哮之風精靈, 嘆息之風精靈, 嚎叫之風精靈, 乳根毛爾波爾): not bound. Win/lose and enemy skills: no source, all 改編 |
| Quest battle 13 | 69398 | territoryType 232 (`e0016`, field 153), levelSync 27, entry talk 勞倫修斯 scenes 6 -> 8 (order-dp), 5 allies (紅腹敢死蜂兵, 紅腹螯刺蜂兵, 豹爪獵手 x3), 8 enemies in 2 waves (第三大隊矛鬥士 etc.; wave 1 includes 激進者 勞倫修斯), start (42.3, 6.924, -6.173) | names not bound; entry only order-dp (the gate text says "owner check") |
| Quest battle 58 | 66318 | territoryType 306 (field 146), levelSync 31, entry scenes 12 -> 13, 5 allies (不屈的古恩德巴爾德, 剎那劍 威爾雷德, 威爾雷德的手下, 阿拉米格薩滿), 16 enemy placements (戰鬥火蛟, 熔岩牙 海莫茲・地, 精煉應徵兵, 精煉槍兵, 蜥蜴人弓手/拳手/槍兵), waves 6/5/5, start (35.544, 3.397, -368.607) | names reference tier only; entry NPC conflict (see 66318) |
| Duty 托托・拉克千獄 | 66050 | CFC 1, territoryType 1039, 4 players, Lv 24 (sync 27), 15 monster groups/80 points, 4 rooms, 19 EObj, 1 boss (霸星蛛蠍, mechanics unverified), 22 coffers in layout (8 matched to observations) | candidate data only; arrival, wall/door states, clear flow unmeasured |
| Cutscenes | 66050 (240, 241, 373), 66280 (242), 66282 (96) | files `data/story/cutscenes/<id>.json` exist; CUTB paths in `msq-arr.json` | CUTB cutscene capability is served in principle (event_flow `cutscene` set), but none of the 5 has been played; 66280/66282 have no rule step to carry them |

No quest of this window has `cutscene` in `capabilities`, although those three quests have CUTB files; the capability tagging therefore under-reports (INFERRED).

## 5. Data gaps (consolidated)

1. Definitions absent: 66280, 66282 (also 66053 outside the window). Codex drafts exist but are unregistered clues.
2. Untyped special steps (5010000 / 5020000 content-result actors): 66280 step 1, 66282 step 2.
3. EObj targets: every EObj entry printed for this window (66246, 69394, 66255, 66260, 66274, 69398, 66292, 66318) has `eobjBaseId` null in `definitions-e25d.json`; the placement route via Level rows is the one used in `stations-5-16.md` for Gridania, but nothing is verified here.
4. K2 (kill step with a talk target): 69398, 66311, 66314; kill requirement OPEN in the generator.
5. Kill name evidence INFERRED: 66310 雄羚羊 (and qty 4 vs 0), 69394 席茲雛鳥 and 凝血巨蠅. Layout-bound (legacy): 69397 夸爾幼獸.
6. Event items with no source: 琥珀色藥液, 乳根, 紅菇, 補給品清單, 新鮮的雞蛋, 紅石耳飾, 夸爾幼獸的鬍鬚, 盧恩濁酒, 阿澤瑪玫瑰精油, 拉爾戈護身符, 薩納蘭紅茶, 羚羊的大角, 去膿藥膏, 梅弗里德的推薦信, 贊拉克地圖, 破舊的匕首. Whether a scene grants them, a monster drops them or a pick-up gives them is OPEN, and the NpcTrade answer carrier is itself unmeasured (`event_flow.py:351` comment, M2).
7. Order-dp scene mappings (interaction to scene is a dynamic-programming guess): 66246, 66251, 69393 (EObj-less talks), 69394, 66255, 66260, 66274, 69398, 66050, 66284, 66292, 66318.
8. Quest battle: enemy names unbound, skills/win/lose 改編 (all three QBs); QB13 and QB58 entries order-dp.
9. Duty 66050: CFC 1 layout gaps, reward decode, Duty Finder absent.
10. `expAmount` is null for all 31 (formula not recovered), so the level progression 20 -> 27 across the window is unverified; the minimum levels are 20, 21 x4, 22 x3, 23 x4, 24 x6, 25 x3, 26 x2, 27 x7 (counted from `level`).
11. The `playable.json` list is a data selection, not a playtest. None of the 31 quests was played through in the client (Codex status 等實機 / OPEN is not client evidence).

## 6. Blockers grouped by cause

Counts are distinct quests of the 31. "Appears" overlaps (a quest can have several causes). "Sole" = this cause is the only own blocker I found after G3 (install) is set aside; quests with no cause listed are "chain only".

| Cause | Quests | Appears | Sole |
|---|---|---|---|
| A. Not installed in playable.json (G3) | 66246, 66251, 69394, 66255, 66260, 66274, 69398, 66050, 66280, 66282, 66284, 66292, 66311, 66314, 66318 | 15 | n/a |
| B. order-dp scene mapping unmeasured (gate in the generator) | 66246, 66251, 69394, 69398, 66050, 66284, 66318 (+ 66260 "no scene mapping" = unmapped) | 8 | 1 (66284) |
| B2. order-dp inside the interactions but not gated (INFERRED) | 69393, 66255, 66274, 66292, 66280 | 5 | 0 |
| C. event-enemies capability closed, K1 | 66246, 66255, 66274, 66292 | 4 | 0 (each also has EObj or trade needs; Codex lists event-enemies as the only wait for 66255, 66274, 66292) |
| D. K2 kill with a talk target OPEN | 69398, 66311, 66314 | 3 | 2 (66311, 66314) |
| E. emote capability closed | 66251, 69393, 66280 | 3 | 1 (69393, listed, trial pilot exists) |
| F. quest-battle (prompt, battle, return) | 66260, 69398, 66318 | 3 | 0 |
| G. instance-duty (duty enter, clear, return) | 66050 | 1 | 0 |
| H. Definition absent / step untyped | 66280, 66282 | 2 | 2 |
| I. EObj click needed (tagged or hidden) | 66246, 69394, 66255, 66260, 66274, 69398, 66292, 66280, 66318 | 9 | 0 |
| J. Hand-over (tagged, needs OF_QUEST_ALLOW_HANDOVER=1) | 69396, 66297, 66310, 66318 | 4 | 3 (69396, 66297, 66310) |
| J2. Hidden trade scene (report step, not tagged) | 66246, 69394, 66255, 69397, 66273, 66279, 66292, 66312 | 8 | 0 (all 8 sit in listed-without-switch quests or in other-blocked ones: 69397, 66273, 66279, 66312 have no other cause) |
| K. CUTB cutscene files without a tagged capability | 66050, 66280, 66282 | 3 | 0 |
| L. Enemy name INFERRED | 69394 (2 kills), 66310 (1 kill) | 2 | 0 |
| M. Use-action typed `talk` (69395 "使用〔…〕") | 69395 | 1 | 1 |
| N. Reward choice parameter (scene role `reward`, `scene_flow.py:231-235` handles params[1]) | 66251, 66255, 69396, 66273, 66274, 66050, 66279, 66297, 66298, 66310, 66311, 66313, 66314, 66318 | 14 | 0 |

Notes on sole counts: J2 quests 69397, 66273, 66279, 66312 are the "no listed blocker but a hidden trade" group (4 quests, INFERRED); they are currently listed in playable.json and would be the first to show a stall at the report step.

### Chain view (what the listed quests would give if the closed ones were cleared in order)

Quests with no own capability blocker and in playable.json: 15 (66261, 69395, 69396*, 69397, 66273, 66279, 66283, 66293, 66297*, 66298, 66299, 66301, 66310*, 66312, 66313; * = needs OF_QUEST_ALLOW_HANDOVER=1). All are unreachable by natural play because the first quest 66246 is not offered. Runs of consecutive own-clear quests: 66261 .. 66273 (5 quests, 69396 with the switch), 66279 (1), 66283 (1), 66293 .. 66310 (6, two with the switch), 66312 .. 66313 (2). The quests that cut the chain are exactly the 15 not installed: 66246, 66251, (69393 emote), 69394, 66255, 66260, 66274, 69398, 66050, 66280, 66282, 66284, 66292, 66311, 66314, 66318.

### Smallest unblocks (INFERRED order, by number of quests released)

1. Install the 15 missing quests and add 66280/66282 definitions (data work). 
2. event-enemies K1 + EObj + trade for 66246, 66255, 66274, 66292 (4 quests).
3. order-dp measurement for 66284 (one-quest, install only), 69394 (also eobj), 66246, 66251, 66318.
4. K2 rule for 69398, 66311, 66314 (three quests, two have nothing else).
5. Quest battles 57, 13, 58 (three quests, one gate per quest on prompt/enter/result) and the duty enter for 66050 (needs 3 AI recruits).
6. Emote (66251, 69393, 66280).

## 7. OPEN list for live observation (none done)

- Whether a click on 指定地點 / 紅菇 / 可疑的木箱 / 透明的絲線 sends a talk event with the EObj instance (the OF_QUEST_EOBJ design assumes it) and whether the NPC or enemy is spawned by the client or the server.
- Trade window answer carrier (710/486/702 family vs 147 yield) for the hidden report trades (the same OPEN as `adventurer-intro.md:167`).
- What 69395 "使用〔…〕" sends; the emote target form for 66251 / 69393 / 66280.
- Quest battle prompt scene to enter (QB57 join confidence, QB13 and QB58 order-dp) and duty arrival for 66050.
- Territory change in 66261 (152 -> 132 -> 148 -> 153), 69396 (153 -> 129 -> 138 -> 139) and 66283/66293/66297 (212 -> 130 -> 145 -> 146): aetheryte or walking is assumed; not measured here.
