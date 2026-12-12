# questbattle-enemies: 2.0 quest battles, enemies, allies and BNpcName binding evidence

Date 2026-12-12. Offline and read-only. Nothing built, run or edited; no game, server or listener started; no archive rescanned. Generated from existing project data plus read-only sheet reads (venv python, `work/quest-data/common.py` -> `tools/story/_msq_schema.py`), the local world evidence pack and the R10 clue folder. Probe recipe: appendix D.

Labels: **MEASURED** = read here from an installed TC sheet, a local TC text sheet export or a project data file (path + pointer given); **REF** = reference tier (Sapphire 3.3 Global layout data inside the local world evidence pack, BossMod, Questionable, R10): data, not TC evidence; **INFERRED** = reasoning; **OPEN** = needs the client. Nothing here is client behaviour. No row is "bound": the AGENTS.md rule needs placement evidence and a client check of the displayed name, and no QB placement has either.

## 0. Summary

- Scope (MEASURED, `work/quest-data/cache/records.json` expansion/section/level): every quest-battle row in `data/original-client/quest-battles/index.json` belongs to a 新生艾奧傑亞 quest at level <= 50 (103 quest+QB pairs, 97 distinct QuestBattle sheet rows, plus 5060/5061/5063 which are InstanceContent rows, appendix C). Of the 97 sheet rows, 84 are 2.0-release content and 13 are 2.x-patch content (QB89 and QB101 第七星曆 MSQ, QB90-95 雙劍士, QB96-100 忍者), tagged, not dropped.
- Two in-scope rows are missing from the project data: **QB87 and QB88** (QuestBattle.Quest -> ArrayEventHandler 852276/852277 -> the ten 復甦的上古武器 Lv50 job quests 66655-66663, 67115; MEASURED: QuestBattle sheet, ArrayEventHandler_851968.exd). No TerritoryType row has QuestBattle = 87 or 88 (MEASURED), which is why the generator never saw them. Section 4.4.
- Enemy placements in the 97 sheet rows: 1321 (allies/other actors: 258). Name candidates: 989 REF candidate with a TC name, 60 REF candidate with BNpcName 0/empty, 272 with no candidate at all (all in QB90-101). Plus QB53: 18 INIT_(P_)POP params whose values are not TC Level rows (0 placements generated).
- Independent local corroboration found this session: the candidate's TC name string occurs in the quest's own TC text sheet for 131 of 989 candidate placements (column "text"). This links the *name* to the *quest*, not to a Level row; it is MEASURED for the text, INFERRED for the binding.
- The three sources Sapphire layouts table, raw Sapphire `bnpcs/e00xx/e00xx.json` and R10 `quest_battle_spawn_links` are ONE source (Sapphire 3.3 layout); their agreement is not corroboration. What is independent: (a) the layout layer group name carries the quest native id (class token + number) for 79 of 84 Sapphire-covered rows (e.g. `QB_SubFst035_001` for SubFst035_00129), INFERRED tie of the layout to the quest; exceptions: QB50 ClsAcn100_00456 vs ['QB_CLSARC_100']; QB51 ClsAcn150_00458 vs ['QB_CLSARC_150_001']; QB52 ClsAcn200_00459 vs ['QB_CLSARC200_001']; QB65 ManFst407_00521 vs ['QB_GaiUsc606_001']; QB77 JobBrd450_01088 vs ['QB_JobBrd_451_001']; 
  (b) layout instance id = TC Level row id and layout base = TC Level.Object (generator cross-check, MEASURED in the QB files `enemies.layout[].levelRow/bnpcBaseId`).

Top findings
1. **QB15/QB18/QB29 conflict (30 泥土魔像 vs 750 ？？？？) is narrowed, not closed.** The quests' own TC text sheets say the battle objective is 打倒泥土魔像 (65665 `SYSTEM_000_45`#76; 65856 `QIB_TODO001`#94; 66005 `QIB_TODO001`#81) and print the masked mage's lines with the speaker label `(-？？？？-)` (MASKEDMAGUS_* rows; the battle-talk rows `MASKEDMAGUS_BATTLETALK_01..03` exist in all three). BNpcName 750 = "？？？？" is also the speaker label, LOC_ACTOR0/1 = 1003064 假面魔道士 is in all three param lists, and BNPC_NAME_nn names a layout enemy in only 2 of 5 other battles (QB2, QB5; not QB7, QB16, QB22). INFERRED: 750 is the masked mage's talk/name constant, 30 泥土魔像 is the enemy. Binding stays OPEN until the client nameplate (L-5).
2. **QB37 布蘭伽 / 布蘭伽的隨從 now have a second local source**: 66086 `QIB_TODO001`#113 = "打倒布蘭伽！" (MEASURED, quest text sheet quest/005/ManWil005_00550). The adds (942 布蘭伽的隨從) are REF only; the ally (REF 1377 帥氣的男子) speaks as `THANCRED_BATTLETALK_*` (speaker key, INFERRED identity).
3. **Largest gap: QB90-101 (272 placements, 2.x patch ROG/NIN and 第七星曆) have no name source at all**: no Sapphire layout (bnpcs folders stop at e0090), no Mappy rows, R10 enemy_dossiers name null. QB87/88 (relics) are absent from the project; QB53 has 18 non-Level params; 60 REF rows carry BNpcName 0 (QB10 x1, QB22 x2, QB23 x20, QB36 x10, QB38 x18, QB72 x8, QB76 x1) plus helper-looking rows (section 4).

## 1. Master table (one row per quest + QuestBattle)

Columns: territory = TerritoryType id / Name / PlaceName / CFC (MEASURED TerritoryType sheet, QuestBattle column); sync/limit/scene = QuestBattle.LevelSync / TimeLimit / QuestBattleScene (MEASURED); battle step = quest steps of type `quest-battle` (records.json `steps[].type`, MEASURED from the Quest sheet by the generator) with ToDo text; 5020000 = the content-result listener row and its spawn seq (records.json `listenerParamsRaw`); project entry = `quest-battles/<qb>.json entry` (seq/actor/confidence, INFERRED alignment); route = R10 Questionable route when it differs (ref doc appendix A, REF). en/al = enemy/ally placements; ref/txt/none = candidates REF / name found in quest text / no candidate.

| QB | quest | Lv | tag | territory | sync/limit/scene | battle step (ToDo) | 5020000 seq | project entry | route (if different) | en | al | ref | txt | none |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 7 | 65591 實力的證明 | 15 | 2.0 | 237 e0012 黑衣森林中央林區 CFC 307 | 19/30/1 | no own seq (after seq 4, INFERRED) | - | seq 4 ? s98 (order-dp) | seq 4／2000920／T148（L56） [不同] | 12 | 1 | 12 | 1 | 0 |
| 8 | 65592 命運的長槍 | 20 | 2.0 | 238 e0013 格里達尼亞舊街 CFC 308 | 24/30/1 | no own seq (after seq 5, INFERRED) | - | seq 1 指定地點 s3 (order-dp) |  | 3 | 2 | 3 | 0 | 0 |
| 55 | 65592 命運的長槍 | 20 | 2.0 | 290 e0063 黑衣森林東部林區 CFC 355 | 24/30/2 | no own seq (after seq 5, INFERRED) | - | none | seq 5／2000978／T152（L57） [不同] | 8 | 1 | 8 | 1 | 0 |
| 6 | 65604 西爾瓦爾的弓術訓練 | 15 | 2.0 | 228 e0007 黑衣森林北部林區 CFC 302 | 19/30/1 | no own seq (after seq 5, INFERRED) | - | seq 3 西爾瓦爾 s28 (join) | seq 4／2000962／T154（L69） [不同] | 20 | 1 | 20 | 1 | 0 |
| 5 | 65606 射向黑暗之箭 | 20 | 2.0 | 229 e0008 黑衣森林南部林區 CFC 303 | 24/30/1 | no own seq (after seq 5, INFERRED) | - | seq 3 指定地點 s16 (order-dp) | seq 4／2000136／T153（L71） [不同] | 12 | 1 | 12 | 0 | 0 |
| 4 | 65607 霧中的歧路 | 25 | 2.0 | 230 e0009 黑衣森林中央林區 CFC 304 | 29/30/1 | no own seq (after seq 4, INFERRED) | - | seq 4 蕾伊・阿里亞珀 s7 (order-dp) |  | 3 | 0 | 3 | 2 | 0 |
| 2 | 65612 毫無迷惘的眼瞳 | 30 | 2.0 | 231 e0010 黑衣森林南部林區 CFC 305 | 34/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 西爾瓦爾 s2 (order-dp) |  | 11 | 1 | 11 | 0 | 0 |
| 3 | 65612 毫無迷惘的眼瞳 | 30 | 2.0 | 236 e0011 黑衣森林南部林區 CFC 306 | 34/30/2 | no own seq (after seq 2, INFERRED) | - | none | seq 2／2000709／T153（L77） [不同] | 13 | 2 | 13 | 0 | 0 |
| 101 | 65624 大鬥將的末路 | 50 | 第七星曆 (2.x patch MSQ) | 410 e0097 北薩納蘭 CFC 387 | 50/30/1 | no own seq (after seq 3, INFERRED) | - | seq 3 伊爾伯德 s6 (join) |  | 44 | 5 | 0 | 0 | 44 |
| 54 | 65627 風之試煉 | 10 | 2.0 | 289 e0057 黑衣森林東部林區 CFC 349 | 14/30/1 | no own seq (after seq 5, INFERRED) | - | seq 3 伍爾夫尤 s8 (order-dp) | seq 4／2000887／T152（L92） [不同] | 5 | 1 | 5 | 1 | 0 |
| 16 | 65628 水之試煉 | 15 | 2.0 | 234 e0005 黑衣森林東部林區 CFC 300 | 19/30/1 | no quest-battle step | - | seq 6 ? s17 (order-dp) | seq 6／1001213／T152（L93） [不同] | 12 | 4 | 12 | 12 | 0 |
| 90 | 65662 中飽私腹 | 10 | ROG class quest (2.x patch class) | 404 e0091 利姆薩・羅敏薩下層甲板 CFC 381 | 14/30/1 | no own seq (after seq 7, INFERRED) | - | none | seq 6／1010213／T129（L127） [專案未配置] | 21 | 6 | 0 | 0 | 21 |
| 15 | 65665 牢獄之影 | 9 | 2.0 | 225 e0002 黑衣森林中央林區 CFC 297 | 13/30/1 | seq 4 (向阿萊斯坦報告) | 4 | seq 3 負傷的魔道士 s19 (structure) |  | 1 | 0 | 1 | 1 | 0 |
| 91 | 65680 沉默的悲鳴 | 15 | ROG class quest (2.x patch class) | 405 e0092 西拉諾西亞 CFC 382 | 19/30/1 | no own seq (after seq 5, INFERRED) | - | seq 5 賈可 s19 (join) |  | 29 | 9 | 0 | 0 | 29 |
| 92 | 65681 以命換金 | 15 | ROG class quest (2.x patch class) | 406 e0093 西拉諾西亞 CFC 383 | 19/30/1 | seq 2 (在渡渡鳥巢營尋找愉悅商船會的痕跡) | 2 | seq 1 窮困潦倒的少年 s3 (structure) |  | 26 | 1 | 0 | 0 | 26 |
| 93 | 65682 消逝之星 | 20 | ROG class quest (2.x patch class) | 407 e0094 羅塔諾海 CFC 384 | 24/30/1 | no own seq (after seq 8, INFERRED) | - | seq 6 黑市商人 s48 (order-dp) | seq 7／1010237／T135（L147） [不同] | 11 | 2 | 0 | 0 | 11 |
| 54 | 65683 風之試煉 | 10 | 2.0 | 289 e0057 黑衣森林東部林區 CFC 349 | 14/30/1 | no own seq (after seq 5, INFERRED) | - | seq 3 伍爾夫尤 s8 (order-dp) | seq 4／2001230／T152（L148） [不同] | 5 | 1 | 5 | 1 | 0 |
| 94 | 65684 不動搖的決意 | 25 | ROG class quest (2.x patch class) | 408 e0095 東拉諾西亞 CFC 385 | 29/30/1 | no own seq (after seq 6, INFERRED) | - | seq 4 賈可 s40 (join) | seq 5／1010251／T137（L149） [不同] | 14 | 5 | 0 | 0 | 14 |
| 95 | 65691 觸手可及的勝利 | 30 | ROG class quest (2.x patch class) | 409 e0096 利姆薩・羅敏薩上層甲板 CFC 386 | 34/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 指定地點 s3 (order-exact) |  | 28 | 6 | 0 | 0 | 28 |
| 14 | 65697 蕾亞的遺物 | 14 | 2.0 | 227 e0004 黑衣森林中央林區 CFC 299 | 18/30/1 | no own seq (after seq 5, INFERRED) | - | seq 2 呂凱洛 s5 (order-dp) | seq 3／1003002／T148（L162） [不同] | 4 | 2 | 4 | 0 | 0 |
| 96 | 65749 刃與心 | 30 | NIN job quest (2.x patch job) | 411 e0098 東拉諾西亞 CFC 388 | 34/30/1 | no own seq (after seq 3, INFERRED) | - | seq 2 燕 s13 (order-dp) | seq 3／1010616／T137（L214） [不同] | 17 | 2 | 0 | 0 | 17 |
| 97 | 65751 朧與鴉 | 35 | NIN job quest (2.x patch job) | 412 e0099 拉諾西亞高地 CFC 389 | 39/30/1 | no own seq (after seq 6, INFERRED) | - | seq 4 燕 s23 (order-dp) | seq 5／1010618／T139（L216） [不同] | 27 | 0 | 0 | 0 | 27 |
| 98 | 65753 靜與動 | 40 | NIN job quest (2.x patch job) | 413 e0100 西拉諾西亞 CFC 390 | 44/30/1 | no own seq (after seq 5, INFERRED) | - | seq 4 燕 s21 (order-dp) | seq 5／2004931／T138（L218） [不同] | 21 | 0 | 0 | 0 | 21 |
| 99 | 65769 心與行 | 45 | NIN job quest (2.x patch job) | 414 e0101 東拉諾西亞 CFC 391 | 49/30/1 | no own seq (after seq 3, INFERRED) | - | seq 2 燕 s9 (order-dp) |  | 11 | 0 | 0 | 0 | 11 |
| 100 | 65770 師與徒 | 50 | NIN job quest (2.x patch job) | 415 e0102 拉諾西亞低地 CFC 392 | 50/30/1 | no own seq (after seq 5, INFERRED) | - | seq 4 扎爾梅爾 s9 (order-exact) | seq 5／2004935／T135（L235） [不同] | 23 | 0 | 0 | 0 | 23 |
| 19 | 65797 折斷長槍的劍光 | 10 | 2.0 | 253 e0019 中薩納蘭 CFC 314 | 14/30/1 | no own seq (after seq 5, INFERRED) | - | seq 3 密拉 s5 (join) | seq 4／2001426／T141（L262） [不同] | 7 | 1 | 7 | 6 | 0 |
| 20 | 65798 箭雨中的勝機 | 15 | 2.0 | 254 e0020 烏爾達哈現世回廊 CFC 315 | 19/30/1 | no own seq (after seq 4, INFERRED) | - | seq 3 負傷的劍術士 s40 (order-dp) | seq 4／1004091／T130（L263） [不同] | 21 | 1 | 21 | 19 | 0 |
| 21 | 65799 蠢動的黑暗 | 20 | 2.0 | 255 e0021 西薩納蘭 CFC 316 | 24/30/1 | no own seq (after seq 6, INFERRED) | - | seq 6 密拉 s18 (join) |  | 26 | 5 | 26 | 0 | 0 |
| 22 | 65800 利劍與鐵拳的交鋒 | 25 | 2.0 | 256 e0022 東薩納蘭 CFC 317 | 29/30/1 | no own seq (after seq 5, INFERRED) | - | seq 4 露露茨 s6 (join) | seq 5／1004141／T145（L265） [不同] | 3 | 2 | 1 | 0 | 0 |
| 23 | 65801 納爾札爾雙劍 | 30 | 2.0 | 257 e0023 東薩納蘭 CFC 318 | 34/30/1 | no own seq (after seq 4, INFERRED) | - | seq 4 納爾札爾教團的祭司 s11 (structure) |  | 40 | 4 | 20 | 0 | 0 |
| 19 | 65824 折斷長槍的劍光 | 10 | 2.0 | 253 e0019 中薩納蘭 CFC 314 | 14/30/1 | no own seq (after seq 5, INFERRED) | - | seq 3 密拉 s7 (join) | seq 4／2001756／T141（L289） [不同] | 7 | 1 | 7 | 6 | 0 |
| 25 | 65849 豪傑的試練與責任 | 5 | 2.0 | 262 e0034 拉諾西亞低地 CFC 328 | 9/30/1 | no own seq (after seq 10, INFERRED) | - | seq 10 ? s33 (order-dp) | seq 10／None／T135（L314） [路線無 DataId] | 19 | 2 | 19 | 0 | 0 |
| 26 | 65853 移動山脈庫加塔 | 20 | 2.0 | 263 e0035 西拉諾西亞 CFC 329 | 24/30/1 | no own seq (after seq 7, INFERRED) | - | seq 6 索爾克維布 s12 (order-dp) |  | 17 | 1 | 17 | 16 | 0 |
| 27 | 65854 突破阻隔 | 25 | 2.0 | 264 e0036 拉諾西亞低地 CFC 330 | 29/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 索爾克維布 s2 (order-dp) | seq 2／1002685／T135（L319） [不同] | 24 | 3 | 24 | 6 | 0 |
| 28 | 65855 斬斷宿怨之日 | 30 | 2.0 | 265 e0037 拉諾西亞低地 CFC 331 | 34/30/1 | no own seq (after seq 7, INFERRED) | - | seq 6 ? s19 (order-dp) | seq 6／2000299／T135（L320） [不同] | 19 | 2 | 19 | 1 | 0 |
| 18 | 65856 成功的兩面 | 9 | 2.0 | 248 e0017 中薩納蘭 CFC 312 | 13/30/1 | seq 5 (接著和維斯坦對話) | 5 | seq 4 銅刃團衛兵 s17 (structure) | seq 4／1002955／T141（L321） [不同] | 1 | 4 | 1 | 1 | 0 |
| 39 | 65872 銅刃之中的正義 | 14 | 2.0 | 273 e0043 西薩納蘭 CFC 337 | 18/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 波德溫 s2 (order-dp) |  | 4 | 1 | 4 | 1 | 0 |
| 45 | 65879 凶猛火神伊弗利特 | 20 | 2.0 | 275 e0047 東薩納蘭 CFC 339 | 24/30/1 | seq 4 (討伐蠻神伊弗利特) | - | seq 1 ? s8 (order-dp) | seq 2／2001592／T145（L344） [不同] | 22 | 5 | 22 | 0 | 0 |
| 40 | 65886 狂猛之危 | 15 | 2.0 | 266 e0029 東薩納蘭 CFC 324 | 19/30/1 | no own seq (after seq 4, INFERRED) | - | none | seq 4／2001470／T145（L351） [專案未配置] | 9 | 1 | 9 | 0 | 0 |
| 41 | 65887 圍困之危 | 20 | 2.0 | 267 e0030 西薩納蘭 CFC 325 | 24/30/1 | no own seq (after seq 8, INFERRED) | - | seq 5 指定地點 s20 (order-dp) |  | 3 | 1 | 3 | 1 | 0 |
| 42 | 65888 射向深淵的光 | 25 | 2.0 | 268 e0031 東薩納蘭 CFC 326 | 29/30/1 | no own seq (after seq 5, INFERRED) | - | seq 4 可可比格 s15 (structure) | seq 5／1002310／T145（L353） [不同] | 7 | 5 | 7 | 7 | 0 |
| 43 | 65889 膽小之人的勇氣 | 30 | 2.0 | 269 e0032 西薩納蘭 CFC 327 | 34/30/1 | no own seq (after seq 5, INFERRED) | - | seq 5 可可布奇 s20 (order-dp) |  | 4 | 6 | 4 | 1 | 0 |
| 24 | 65950 烈火中的勝利號 | 14 | 2.0 | 249 e0018 拉諾西亞低地 CFC 313 | 18/30/1 | no own seq (after seq 4, INFERRED) | - | seq 2 可疑的海盜 s4 (order-dp) | seq 3／1002237／T135（L415） [不同] | 13 | 3 | 13 | 4 | 0 |
| 9 | 65975 勇氣的證明 | 30 | 2.0 | 239 e0014 黑衣森林中央林區 CFC 309 | 34/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 傷痕累累的長槍 s3 (order-dp) |  | 6 | 0 | 6 | 0 | 0 |
| 10 | 65975 勇氣的證明 | 30 | 2.0 | 240 e0015 黑衣森林北部林區 CFC 310 | 34/30/2 | no own seq (after seq 2, INFERRED) | - | none | seq 2／1000448／T154（L440） [不同] | 5 | 0 | 4 | 0 | 0 |
| 56 | 65976 心為森所惑 | 25 | 2.0 | 291 e0064 黑衣森林南部林區 CFC 356 | 29/30/1 | no own seq (after seq 4, INFERRED) | - | seq 3 希爾菲 s11 (join) |  | 11 | 11 | 11 | 1 | 0 |
| 17 | 65977 領悟自然 | 30 | 2.0 | 235 e0006 黑衣森林南部林區 CFC 301 | 34/30/1 | no own seq (after seq 7, INFERRED) | - | seq 7 希爾菲 s26 (join) |  | 5 | 1 | 5 | 3 | 0 |
| 11 | 65981 追蹤可疑者 | 5 | 2.0 | 233 e0001 黑衣森林中央林區 CFC 296 | 9/30/1 | seq 2 (拔出插在再生的殘樁上的劍) | 2 | seq 1 插在殘樁上的劍 s3 (structure) |  | 13 | 2 | 13 | 1 | 0 |
| 12 | 65983 大樹之蔭下蠢動的黑暗 | 14 | 2.0 | 226 e0003 黑衣森林中央林區 CFC 298 | 18/30/1 | seq 3 (和神勇隊司令室的盧因對話) | 3 | seq 2 神勇隊師團長 s6 (structure) |  | 29 | 6 | 29 | 1 | 0 |
| 50 | 65992 策劃戰術的關鍵 | 10 | 2.0 | 285 e0053 中拉諾西亞 CFC 345 | 14/30/1 | no own seq (after seq 5, INFERRED) | - | seq 4 克・莉霞 s4 (order-dp) |  | 9 | 2 | 9 | 0 | 0 |
| 50 | 65993 策劃戰術的關鍵 | 10 | 2.0 | 285 e0053 中拉諾西亞 CFC 345 | 14/30/1 | no own seq (after seq 5, INFERRED) | - | seq 4 克・莉霞 s4 (order-dp) |  | 9 | 2 | 9 | 0 | 0 |
| 51 | 65994 淒慘的臨檢戰術 | 15 | 2.0 | 286 e0054 羅塔諾海 CFC 346 | 19/30/1 | no own seq (after seq 4, INFERRED) | - | seq 3 艾爾斯托塔 s19 (order-dp) | seq 4／2002009／T138（L459） [不同] | 17 | 4 | 17 | 0 | 0 |
| 52 | 65995 固執的夾擊戰術 | 20 | 2.0 | 287 e0055 拉諾西亞低地 CFC 347 | 24/30/1 | no own seq (after seq 6, INFERRED) | - | seq 5 克・莉霞 s11 (order-dp) | seq 6／2002010／T135（L460） [不同] | 20 | 5 | 20 | 0 | 0 |
| 53 | 65997 巴術最高級命題的證明 | 30 | 2.0 | 288 e0056 羅塔諾海 CFC 348 | 34/30/1 | no own seq (after seq 8, INFERRED) | - | seq 7 克・莉霞 s55 (order-dp) | seq 7／1005235／T137（L462） [不同] | 0 | 4 | 0 | 0 | 0 |
| 29 | 66005 背叛的代價 | 9 | 2.0 | 272 e0039 中拉諾西亞 CFC 333 | 13/30/1 | seq 5 (和修太爾威爾恩對話) | 5 | seq 3 紋有藍色刺青的男人 s19 (order-dp) | seq 4／1002647／T134（L470） [不同] | 1 | 0 | 1 | 1 | 0 |
| 65 | 66057 逃離中央堡 | 46 | 2.0 | 305 e0060 摩杜納 CFC 352 | 50/30/1 | seq 6 (和烏爾達哈飛艇坪的敏菲利亞對話) | 6 | seq 5 格拉烏蒙特 s35 (structure) | seq 5／2002376／T335（L522） [不同] | 21 | 14 | 21 | 1 | 0 |
| 35 | 66079 海詞石窟的潛伏者 | 5 | 2.0 | 252 e0038 中拉諾西亞 CFC 332 | 9/30/1 | seq 2 (將用舊的匕首交給修太爾威爾恩) | 2 | seq 1 海詞石碑 s3 (structure) |  | 7 | 1 | 7 | 1 | 0 |
| 36 | 66080 雨燕塔殖民地的黑暗 | 14 | 2.0 | 280 e0040 西拉諾西亞 CFC 334 | 18/30/1 | seq 3 (和珊瑚塔的雷納對話) | 3 | seq 1 雷納 s4 (structure) | seq 2／1003283／T138（L545） [不同] | 26 | 5 | 16 | 1 | 0 |
| 37 | 66086 大霸王樹下 | 4 | 2.0 | 270 e0041 中薩納蘭 CFC 335 | 8/30/1 | seq 2 (和帕帕夏恩對話) | 2 | seq 1 ? s2 (structure) | seq 1／1003996／T141（L551） [不同] | 7 | 1 | 7 | 1 | 0 |
| 38 | 66087 至寶的暗影 | 14 | 2.0 | 271 e0042 中薩納蘭 CFC 336 | 18/30/1 | seq 3 (向銀胄團總長室的帕帕夏恩報告) | 3 | seq 1 歐文 s8 (structure) | seq 2／2001427／T141（L552） [不同] | 34 | 5 | 16 | 1 | 0 |
| 30 | 66094 鬥魂不再 | 15 | 2.0 | 258 e0024 中薩納蘭 CFC 319 | 19/30/1 | no own seq (after seq 6, INFERRED) | - | seq 4 秋秋拓 s14 (join) | seq 5／2001349／T141（L559） [不同] | 16 | 3 | 16 | 2 | 0 |
| 31 | 66098 點燃鬥魂 | 20 | 2.0 | 259 e0025 烏爾達哈現世回廊 CFC 320 | 24/30/1 | no own seq (after seq 4, INFERRED) | - | seq 3 哈蒙 s14 (structure) | seq 4／1003817／T130（L563） [不同] | 3 | 1 | 3 | 0 | 0 |
| 32 | 66102 烈火光明星，馳騁奔流星 | 25 | 2.0 | 260 e0026 南薩納蘭 CFC 321 | 29/30/1 | no own seq (after seq 4, INFERRED) | - | seq 3 秋秋拓 s12 (join) | seq 4／1003829／T146（L567） [不同] | 8 | 1 | 8 | 1 | 0 |
| 33 | 66103 拳聖 | 30 | 2.0 | 261 e0027 南薩納蘭 CFC 322 | 34/30/1 | no own seq (after seq 4, INFERRED) | - | seq 2 哈蒙 s5 (join) | seq 3／1003830／T146（L568） [不同] | 3 | 0 | 3 | 0 | 0 |
| 34 | 66103 拳聖 | 30 | 2.0 | 251 e0028 烏爾達哈現世回廊 CFC 323 | 34/30/2 | no own seq (after seq 4, INFERRED) | - | none | seq 4／1003890／T130（L568） [不同] | 17 | 3 | 17 | 0 | 0 |
| 44 | 66196 消失在銅鈴中的夢 | 17 | 2.0 | 274 e0046 烏爾達哈現世回廊 CFC 338 | 21/30/1 | seq 3 (突破銅鈴銅山); seq 5 (和莫莫蒂對話); no own seq (after seq 5, INFERRED) | 5 | seq 3 鐵燈團衛兵 s10 (order-dp) | seq 4／1004621／T130（L661） [不同] | 3 | 0 | 3 | 0 | 0 |
| 46 | 66216 前行之路（雙蛇黨） | 20 | 2.0 | 277 e0048 黑衣森林東部林區 CFC 340 | 24/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 雙蛇黨軍官 s5 (join) |  | 9 | 3 | 9 | 1 | 0 |
| 48 | 66217 前行之路（黑渦團） | 20 | 2.0 | 279 e0050 拉諾西亞低地 CFC 342 | 24/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 黑渦團軍官 s5 (join) |  | 9 | 3 | 9 | 1 | 0 |
| 47 | 66218 前行之路（不滅隊） | 20 | 2.0 | 278 e0049 西薩納蘭 CFC 341 | 24/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 不滅隊軍官 s5 (join) | seq 2／1004887／T140（L683） [不同] | 9 | 3 | 9 | 1 | 0 |
| 57 | 66260 克拉克希奧的決心 | 22 | 2.0 | 303 e0058 黑衣森林東部林區 CFC 350 | 26/30/1 | no own seq (after seq 3, INFERRED) | - | seq 2 科姆希奧 s4 (join) | seq 3／1002998／T152（L725） [不同] | 11 | 3 | 11 | 0 | 0 |
| 58 | 66318 小阿拉米格的大麻煩 | 27 | 2.0 | 306 e0061 南薩納蘭 CFC 353 | 31/30/1 | no own seq (after seq 3, INFERRED) | - | seq 3 威爾雷德 s13 (order-dp) |  | 16 | 5 | 16 | 0 | 0 |
| 59 | 66347 憤怒的風車看守人 | 30 | 2.0 | 307 e0062 拉諾西亞低地 CFC 354 | 34/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 灰艦風車群看守 s2 (order-exact) |  | 4 | 1 | 4 | 1 | 0 |
| 60 | 66448 異端審問 | 38 | 2.0 | 301 e0051 庫爾札斯中央高地 CFC 343 | 42/30/1 | no quest-battle step | - | seq 2 奧爾什方 s4 (join) | seq 3／1006416／T155（L913） [不同] | 10 | 3 | 10 | 0 | 0 |
| 61 | 66477 對抗巨龍的歷史 | 40 | 2.0 | 302 e0052 庫爾札斯中央高地 CFC 344 | 44/30/1 | no quest-battle step | - | seq 1 狄蘭達爾家的騎兵 s2 (order-dp) |  | 10 | 3 | 10 | 1 | 0 |
| 86 | 66503 瘋狂的歌聲 | 42 | 2.0 | 330 e0087 西拉諾西亞 CFC 379 | 46/30/1 | no own seq (after seq 5, INFERRED) | - | seq 2 彌彌德亞 s9 (order-dp) | seq 3／2002189／T138（L968） [不同] | 22 | 1 | 22 | 1 | 0 |
| 62 | 66519 重振旗鼓 | 44 | 2.0 | 304 e0059 庫爾札斯中央高地 CFC 351 | 48/30/1 | no own seq (after seq 2, INFERRED) | - | seq 2 雅・修朵拉 s3 (order-dp) |  | 17 | 3 | 17 | 2 | 0 |
| 63 | 66540 奪取魔導裝甲 | 46 | 2.0 | 308 e0065 摩杜納 CFC 357 | 50/30/1 | no own seq (after seq 2, INFERRED) | - | seq 2 明朗的軍團兵 s12 (order-dp) | seq 2／2002329／T156（L1005） [不同] | 9 | 1 | 9 | 0 | 0 |
| 64 | 66541 魔導兵器所見之夢 | 46 | 2.0 | 309 e0066 摩杜納 CFC 358 | 50/30/1 | no own seq (after seq 10, INFERRED) | - | seq 10 畢格斯 s44 (order-dp) |  | 4 | 4 | 4 | 0 | 0 |
| 66 | 66585 責任與使命 | 30 | 2.0 | 310 e0067 東拉諾西亞 CFC 359 | 34/30/1 | no own seq (after seq 3, INFERRED) | - | seq 1 索爾克維布 s3 (order-dp) | seq 2／1006763／T137（L1050） [不同] | 22 | 3 | 22 | 12 | 0 |
| 67 | 66590 頂級戰士 | 50 | 2.0 | 311 e0068 東拉諾西亞 CFC 360 | 50/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 葡萄酒港自警團團長 s2 (order-dp) |  | 52 | 7 | 52 | 0 | 0 |
| 68 | 66595 各懷異心 | 45 | 2.0 | 312 e0069 南薩納蘭 CFC 361 | 49/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 指定地點 s3 (order-exact) |  | 5 | 0 | 5 | 0 | 0 |
| 69 | 66596 高舉騎士的聖劍 | 50 | 2.0 | 313 e0070 庫爾札斯中央高地 CFC 362 | 50/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 索爾克扎吉爾 s3 (order-dp) | seq 2／None／T155（L1061） [路線無 DataId] | 16 | 7 | 16 | 0 | 0 |
| 70 | 66597 亡國的雷鳴 | 30 | 2.0 | 314 e0071 中薩納蘭 CFC 363 | 34/30/1 | no own seq (after seq 3, INFERRED) | - | seq 2 指定地點 s5 (order-dp) |  | 10 | 1 | 10 | 0 | 0 |
| 71 | 66602 廢王的回歸 | 50 | 2.0 | 315 e0072 摩杜納 CFC 364 | 50/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 ? s2 (order-dp) | seq 1／None／T156（L1067） [路線無 DataId] | 6 | 1 | 6 | 0 | 0 |
| 72 | 66608 蒼天之龍騎士 | 50 | 2.0 | 316 e0073 庫爾札斯中央高地 CFC 365 | 50/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 ? s2 (order-exact) | seq 1／None／T155（L1073） [路線無 DataId] | 8 | 1 | 0 | 0 | 0 |
| 73 | 66612 勸誘的迷霧，陰沉的門扉 | 45 | 2.0 | 317 e0074 黑衣森林南部林區 CFC 366 | 49/30/1 | no quest-battle step | - | seq 1 長滿苔蘚的石碑 s3 (order-dp) |  | 38 | 1 | 38 | 0 | 0 |
| 74 | 66614 黑魔的引導，法師的真實 | 50 | 2.0 | 318 e0075 南薩納蘭 CFC 367 | 50/30/1 | no own seq (after seq 3, INFERRED) | - | seq 1 可可比格 s6 (join) | seq 2／None／T146（L1079） [路線無 DataId] | 7 | 4 | 7 | 4 | 0 |
| 75 | 66615 偉人的後繼者 | 30 | 2.0 | 319 e0076 黑衣森林中央林區 CFC 368 | 34/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 拉雅・奧・神納 s2 (order-dp) |  | 20 | 2 | 20 | 0 | 0 |
| 76 | 66620 鎮撫的儀式 | 50 | 2.0 | 320 e0077 黑衣森林中央林區 CFC 369 | 50/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 指定地點 s3 (order-exact) |  | 33 | 4 | 32 | 0 | 0 |
| 77 | 66624 罪孽深重的愚者 | 45 | 2.0 | 321 e0078 黑衣森林北部林區 CFC 370 | 49/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 指定地點 s3 (order-dp) |  | 5 | 0 | 5 | 1 | 0 |
| 78 | 66626 生命的讚歌 | 50 | 2.0 | 322 e0079 庫爾札斯中央高地 CFC 371 | 50/30/1 | no own seq (after seq 1, INFERRED) | - | seq 1 指定地點 s3 (order-dp) |  | 14 | 2 | 14 | 0 | 0 |
| 79 | 66627 業火的召喚 | 30 | 2.0 | 323 e0080 南薩納蘭 CFC 372 | 34/30/1 | no own seq (after seq 3, INFERRED) | - | seq 1 雅・蜜朵拉 s3 (join) | seq 2／1006786／T146（L1092） [不同] | 7 | 1 | 7 | 4 | 0 |
| 80 | 66628 大地的召喚 | 35 | 2.0 | 324 e0081 黑衣森林北部林區 CFC 373 | 39/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 雅・蜜朵拉 s2 (join) |  | 15 | 1 | 15 | 2 | 0 |
| 81 | 66631 烈風的召喚 | 45 | 2.0 | 325 e0082 拉諾西亞外地 CFC 374 | 49/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 雅・蜜朵拉 s2 (join) |  | 6 | 1 | 6 | 1 | 0 |
| 82 | 66632 邪道與正道 | 50 | 2.0 | 326 e0083 摩杜納 CFC 375 | 50/30/1 | no own seq (after seq 4, INFERRED) | - | seq 2 倖存的調查員 s6 (order-dp) | seq 3／None／T156（L1097） [路線無 DataId] | 3 | 1 | 3 | 0 | 0 |
| 83 | 66633 被遺忘的學問 | 30 | 2.0 | 327 e0084 東拉諾西亞 CFC 376 | 34/30/1 | no own seq (after seq 3, INFERRED) | - | seq 1 阿爾卡・佐爾卡 s3 (join) | seq 2／1007835／T137（L1098） [不同] | 9 | 1 | 9 | 0 | 0 |
| 84 | 66635 現實化的怨恨 | 40 | 2.0 | 328 e0085 拉諾西亞高地 CFC 377 | 44/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 阿爾卡・佐爾卡 s2 (order-dp) |  | 13 | 1 | 13 | 1 | 0 |
| 85 | 66638 新時代的學者 | 50 | 2.0 | 329 e0086 放浪神古神殿 CFC 378 | 50/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 阿爾卡・佐爾卡 s2 (order-dp) |  | 16 | 6 | 16 | 1 | 0 |
| 89 | 66992 絕不倒下 | 50 | 第七星曆 (2.x patch MSQ) | 379 e0090 摩杜納 CFC 380 | 50/30/1 | no own seq (after seq 2, INFERRED) | - | seq 1 敏菲利亞 s4 (join) | seq 2／1009282／T156（L1457） [不同] | 2 | 7 | 2 | 0 | 0 |
| 13 | 69398 浮出水面的犯人 | 23 | 2.0 | 232 e0016 黑衣森林南部林區 CFC 311 | 27/30/1 | no own seq (after seq 4, INFERRED) | - | seq 3 勞倫修斯 s8 (order-dp) | seq 4／1006203／T153（L3863） [不同] | 8 | 5 | 8 | 0 | 0 |
| 5060 | 70057 賢者行軍行動 | 49 | not a QuestBattle row | (none) | - | seq 4 (調查指定地點 完成里塔提恩強攻戰) | 4 | seq 2 ? s7 (order-dp) | seq 3／2002252／T140（L4522） [不同] | 0 | 0 | 0 | 0 | 0 |
| 5061 | 70058 超越幻想，究極武器 | 50 | not a QuestBattle row | (none) | - | seq 2 (突破天幕魔導城); seq 3 (突破天幕魔導城); seq 4 (討伐究極武器); seq 5 (討伐究極武器); seq 7 (打倒無影拉哈布雷亞); no own seq (after seq 7, INFERRED) | 3,5,7 | seq 5 畢格斯 s24 (order-dp) | seq 6／1039201／T1053（L4523） [不同] | 0 | 0 | 0 | 0 | 0 |
| 5063 | 70127 皇都伊修加爾德保衛戰 | 50 | not a QuestBattle row | (none) | - | seq 2 (和馬瑟蘭對話) | 2 | none | seq 1／1006454／T155（L4592） [專案未配置] | 0 | 0 | 0 | 0 | 0 |

Notes on the table (MEASURED unless marked): QB19 (65797, 65824), QB50 (65992, 65993) and QB54 (65627, 65683) are shared through ArrayEventHandler 852184 / 852183 / 852182; QB13 is linked through AEH 854246 to 66276 and 69398 (66276 浮出水面的犯人 GaiUsa308_00740 is not in records.json: an older row of the same quest name). QB3, QB10, QB34 and QB55 are the second battle of 65612, 65975, 66103 and 65592: their `entry` is null in the project data because `build_scenes.py:221` labels every prompt QUESTBATTLE0 (ref doc 2.1). The `<qb>.json entry` of a shared battle is the entry of one quest only (ref doc 2.4); the route column is keyed by quest + QB.

## 2. Per battle: enemies, allies, name evidence

Row format: `params` (Level rows) | BNpcBase (Battalion, ModelChara) | REF candidate BNpcName id TC name (Sapphire Lv) | quest-text hits for that name (text-sheet key#row) | status. Status words: `ref+text` = REF placement candidate and its TC name occurs in the quest text; `ref` = REF placement candidate only; `ref-name0` = REF layout has BNpcName 0; `open` = no candidate. Layer = Sapphire layer group of the placements (REF), compared with the quest native id (MEASURED Quest.Id).

### QB2 - 65612 毫無迷惘的眼瞳 (Lv 30) [2.0]
- territory: TerritoryType 231 (e0010, PlaceName 黑衣森林南部林區, CFC 305, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/2.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsArc006_00076'] ; Sapphire layer groups {'QB_CLSARC_006_0': 11} (REF) ; quest text sheet ['quest/000/ClsArc006_00076'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=601 '豹爪鷹槍手'.
- quest-text battle rows (MEASURED, text sheet): `LEIHALIAPOH_BATTLETALK_01`#108 "和〔…〕一起的話這種小賊不算什麼！"; `LEIHALIAPOH_BATTLETALK_02`#113 "交給我吧！"; `LEIHALIAPOH_BATTLETALK_05`#116 "唔，這招是麻痺……竟然會使用麻痺魔法？ 為什麼弓術士會使用這種魔法？！"; `LEIHALIAPOH_BATTLETALK_DEAD`#111 "抱歉，我拖你後腿了……"; `LEIHALIAPOH_BATTLETALK_DEAD_02`#121 "怎麼會在這種時候……抱歉……"; `PAWAHMUJUUK_BATTLETALK_03`#114 "呵呵，我會好好疼愛你們的。"; `PAWAHMUJUUK_BATTLETALK_04`#115 "呵呵，還沒結束哦！"; `PAWAHMUJUUK_BATTLETALK_06`#117 "呵呵，我的鍛鍊方式可跟你們這些在行會裡悠閒度日的少爺小姐是不同的。" (+10 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_LNC01, INIT_POP_1_LNC02 (3708966, 3762271) | 1 | 1430 (4, 0) | 601 豹爪鷹槍手 | 30 | - | ref |
| INIT_POP_1_BARD_01 (3715772) | 1 | 1429 (4, 39) | 602 獵隼 | 27 | - | ref |
| INIT_POP_2_LNC01, INIT_POP_2_LNC02 (3913908, 3913919) | 2 | 1430 (4, 0) | 601 豹爪鷹槍手 | 30 | - | ref |
| INIT_POP_2_BARD_01 (3913909) | 2 | 1429 (4, 39) | 602 獵隼 | 27 | - | ref |
| INIT_POP_2_CNJ02 (4259107) | 2 | 1636 (4, 0) | 1907 豹爪治療手 | 30 | - | ref |
| INIT_POP_3_LNC01 (4259108) | 3 | 1430 (4, 0) | 601 豹爪鷹槍手 | 30 | - | ref |
| INIT_POP_3_BARD_01 (4259109) | 3 | 1429 (4, 39) | 602 獵隼 | 27 | - | ref |
| INIT_POP_3_CNJ01 (4259110) | 3 | 1636 (4, 0) | 1907 豹爪治療手 | 30 | - | ref |
| INIT_POP_3_PGL01 (4259111) | 3 | 1637 (4, 0) | 550 豹爪陷阱手 | 30 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4259106, 9) | BNpcBase 1635 (Battalion 0, ModelChara 0) | 水月弓 蕾伊・阿里亞珀 (REF candidate BNpcName 598) | - |

### QB3 - 65612 毫無迷惘的眼瞳 (Lv 30) [2.0]
- territory: TerritoryType 236 (e0011, PlaceName 黑衣森林南部林區, CFC 306, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 2 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/3.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsArc006_00076'] ; Sapphire layer groups {'QB_CLSARC_006_1': 13} (REF) ; quest text sheet ['quest/000/ClsArc006_00076'].
- quest-text battle rows (MEASURED, text sheet): `LEIHALIAPOH_BATTLETALK_01`#108 "和〔…〕一起的話這種小賊不算什麼！"; `LEIHALIAPOH_BATTLETALK_02`#113 "交給我吧！"; `LEIHALIAPOH_BATTLETALK_05`#116 "唔，這招是麻痺……竟然會使用麻痺魔法？ 為什麼弓術士會使用這種魔法？！"; `LEIHALIAPOH_BATTLETALK_DEAD`#111 "抱歉，我拖你後腿了……"; `LEIHALIAPOH_BATTLETALK_DEAD_02`#121 "怎麼會在這種時候……抱歉……"; `PAWAHMUJUUK_BATTLETALK_03`#114 "呵呵，我會好好疼愛你們的。"; `PAWAHMUJUUK_BATTLETALK_04`#115 "呵呵，還沒結束哦！"; `PAWAHMUJUUK_BATTLETALK_06`#117 "呵呵，我的鍛鍊方式可跟你們這些在行會裡悠閒度日的少爺小姐是不同的。" (+10 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SIDEWINDER=1060, DEF_ACTION_MONSTER_WHISTLE=983, DEF_PARALYSIS=17

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (3762267) | boss | 540 (4, 0) | 600 白面鬼 帕瓦・姆茱克 | 31 | - | ref |
| INIT_POP_1_ARC_01, INIT_POP_1_ARC_02, INIT_POP_1_ARC_03 (3762259, 3762264, 4277285) | 1 | 1431 (4, 0) | 139 豹爪獵手 | 26 | - | ref |
| INIT_POP_1_LNC_01, INIT_POP_1_LNC_02, INIT_POP_1_LNC_03 (3762262, 3762265, 4277284) | 1 | 1432 (4, 0) | 140 豹爪偷獵手 | 26 | - | ref |
| INIT_POP_2_ARC_01, INIT_POP_2_ARC_02 (4277286, 4277287) | 2 | 1431 (4, 0) | 139 豹爪獵手 | 26 | - | ref |
| INIT_POP_2_LNC_01, INIT_POP_2_LNC_02 (4277288, 4277289) | 2 | 1432 (4, 0) | 140 豹爪偷獵手 | 26 | - | ref |
| INIT_POP_2_CNJ_01 (4277290) | 2 | 1717 (4, 0) | 1907 豹爪治療手 | 26 | - | ref |
| INIT_POP_2_THM_01 (4277291) | 2 | 1718 (4, 0) | 1935 豹爪巫術手 | 26 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_LEIHALIAPOH (3815984, 9) | BNpcBase 541 (Battalion 0, ModelChara 0) | 水月弓 蕾伊・阿里亞珀 (REF candidate BNpcName 598) | - |
| INIT_P_POP_SILVAIRRE (3815986, 9) | BNpcBase 542 (Battalion 0, ModelChara 0) | 德行者 西爾瓦爾 (REF candidate BNpcName 599) | - |

### QB4 - 65607 霧中的歧路 (Lv 25) [2.0]
- territory: TerritoryType 230 (e0009, PlaceName 黑衣森林中央林區, CFC 304, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/4.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsArc005_00071'] ; Sapphire layer groups {'QB_ClsArc005_001': 3} (REF) ; quest text sheet ['quest/000/ClsArc005_00071'].
- quest-text battle rows (MEASURED, text sheet): `LEIHALIAPOH_BATTLETALK_01`#117 "就讓我見識一下你強大的理由吧！"; `LEIHALIAPOH_BATTLETALK_02`#118 "上！獵隼！"; `LEIHALIAPOH_BATTLETALK_03`#119 "很厲害嘛……不過，我也不會輸！"; `LEIHALIAPOH_BATTLETALK_04`#120 "唔……我和你之間到底有什麼不同？"; `LEIHALIAPOH_BATTLETALK_05`#121 "原來如此……你的那雙眼睛！"; `QIB_TODO_001`#113 "打倒蕾伊・阿里亞珀！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (3777844) | 1 | 539 (4, 0) | 598 水月弓 蕾伊・阿里亞珀 | 25 | - | ref |
| INIT_POP_02, INIT_POP_03 (3906824, 3906825) | 2,3 | 1428 (4, 39) | 602 獵隼 | 21 | LEIHALIAPOH_BATTLETALK_02#118 | ref+text |

### QB5 - 65606 射向黑暗之箭 (Lv 20) [2.0]
- territory: TerritoryType 229 (e0008, PlaceName 黑衣森林南部林區, CFC 303, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/5.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsArc004_00070'] ; Sapphire layer groups {'QB_ClsArc004_001': 12} (REF) ; quest text sheet ['quest/000/ClsArc004_00070'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=139 '豹爪獵手'; BNPC_NAME_02=140 '豹爪偷獵手'.
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO_001`#140 "打倒偷獵者！"; `SILVAIRRE_BATTLETALK_01`#145 "〔…〕，可別礙我事啊！"; `SILVAIRRE_BATTLETALK_02`#147 "敵方竟然有可以使用治療魔法的人…… 搞不好的話這場戰鬥可能會拖延很久。"; `SILVAIRRE_BATTLETALK_03`#148 "〔…〕，快收拾掉幻術士！"; `SILVAIRRE_BATTLETALK_04`#150 "竟然會用連珠箭……哼，敵方也有些有本事的人啊。"; `SILVAIRRE_BATTLETALK_05`#151 "〔…〕，正面受擊可是會死的，注意自己的站位！"; `SILVAIRRE_BATTLETALK_DEAD`#152 "我竟然會……真是失策……"; `UNNOWN_BATTLETALK_01`#144 "不會讓你們妨礙帕瓦大人的！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_QUICK_KNOCK=106

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_ARC_01 (3818973) | 1 | 158 (4, 0) | 139 豹爪獵手 | 17 | - | ref |
| INIT_POP_1_LNC_01, INIT_POP_1_LNC_02 (3818974, 3818975) | 1 | 165 (4, 0) | 140 豹爪偷獵手 | 18 | - | ref |
| INIT_POP_2_LNC_01, INIT_POP_2_LNC_02 (4259098, 4259100) | 2 | 165 (4, 0) | 140 豹爪偷獵手 | 18 | - | ref |
| INIT_POP_2_CNJ_01 (4259102) | 2 | 1448 (4, 0) | 1907 豹爪治療手 | 17 | - | ref |
| INIT_POP_2_ARC_01, INIT_POP_2_ARC_02 (3818976, 3818977) | 2 | 158 (4, 0) | 139 豹爪獵手 | 17 | - | ref |
| INIT_POP_3_LNC_01 (3914483) | 3 | 165 (4, 0) | 140 豹爪偷獵手 | 18 | - | ref |
| INIT_POP_3_LNC_02 (3914484) | 3 | 158 (4, 0) | 139 豹爪獵手 | 17 | - | ref |
| INIT_POP_3_BOSS (4259104) | boss | 1449 (4, 0) | 139 豹爪獵手 | 20 | - | ref |
| INIT_POP_3_CNJ_01 (4259105) | 3 | 1448 (4, 0) | 1907 豹爪治療手 | 17 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1 (4259091, 9) | BNpcBase 1450 (Battalion 0, ModelChara 0) | 德行者 西爾瓦爾 (REF candidate BNpcName 599) | - |

### QB6 - 65604 西爾瓦爾的弓術訓練 (Lv 15) [2.0]
- territory: TerritoryType 228 (e0007, PlaceName 黑衣森林北部林區, CFC 302, bg `ffxiv/fst_f1/fld/f1f4/level/f1f4`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/6.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsArc003_00068'] ; Sapphire layer groups {'QB_ClsArc003_001': 20} (REF) ; quest text sheet ['quest/000/ClsArc003_00068'].
- quest-text battle rows (MEASURED, text sheet): `IXAL01_BATTLETALK_01`#93 "唔！什麼人？！"; `MIRAUDONT_BATTLETALK_01`#94 "沒想到在巡視時會遇到鳥人族！ 冒險者，我也來助你一臂之力！"; `MIRAUDONT_BATTLETALK_02`#95 "讓你們見識一下衛兵的氣魄！"; `MIRAUDONT_BATTLETALK_03`#96 "注意，他們會使用水系高級魔法！ 和他們保持距離！"; `MIRAUDONT_BATTLETALK_DEAD`#97 "好不甘心，我對不起衛兵的稱號……"; `QIB_TODO_001`#89 "打倒侵略者 內茲爾・卡特蘭！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_WATERA=1016

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (3818956) | 1 | 1451 (6, 4) | 597 侵略者 內茲爾・卡特蘭 | 16 | QIB_TODO_001#89, SEQ_04#4, SEQ_05#5 | ref+text |
| INIT_POP_02 .. INIT_POP_08 (5) (3818957..3818963) | 2,4,6,7,8 | 1426 (6, 4) | 193 鳥人折翼勇士 | 12 | - | ref |
| INIT_POP_03 .. INIT_POP_12 (6) (3818958..3818968) | 10,11,12,3,5,9 | 1427 (6, 4) | 194 鳥人緩喙戰士 | 12 | - | ref |
| INIT_POP_CAMP_EXC01, INIT_POP_CAMP_EXC02, INIT_POP_CAMP_EXC03, INIT_POP_CAMP_EXC04 (4246567, 4246568, 4246638, 4246639) | group-C | 1426 (6, 4) | 193 鳥人折翼勇士 | 12 | - | ref |
| INIT_POP_CAMP_LNC01, INIT_POP_CAMP_LNC02 (4246569, 4246640) | group-C | 1427 (6, 4) | 194 鳥人緩喙戰士 | 12 | - | ref |
| INIT_POP_ADD_GLA01, INIT_POP_ADD_GLA02 (4246863, 4246864) | group-A | 1453 (6, 4) | 192 鳥人鈍爪劍士 | 15 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_MIRAUDONT (4246724, 9) | BNpcBase 1454 (Battalion 0, ModelChara 0) | 狂人 米羅東 (REF candidate BNpcName 517) | - |

### QB7 - 65591 實力的證明 (Lv 15) [2.0]
- territory: TerritoryType 237 (e0012, PlaceName 黑衣森林中央林區, CFC 307, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/7.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsLnc003_00055'] ; Sapphire layer groups {'QB_ClsLnc003_001': 12} (REF) ; quest text sheet ['quest/000/ClsLnc003_00055'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=626 '富爾克'.
- quest-text battle rows (MEASURED, text sheet): `FOULQUES_BATTLETALK_01`#94 "如果中了首領狼的「咬斷神經」， 身體就會麻痺，只有死路一條了。"; `FOULQUES_BATTLETALK_02`#95 "你能邊戰勝對死亡的恐懼， 邊避開敵人的攻擊嗎？"; `FOULQUES_BATTLETALK_03`#96 "只有危急時刻， 才能磨練你的勇氣， 使你變得更強！"; `FOULQUES_BATTLETALK_04`#97 "不愧是被我看中的人。 這招你還能接下嗎？！"; `FOULQUES_BATTLETALK_05`#98 "哈哈哈哈，是不是什麼也看不見啊？ 快用你的勇氣戰勝這困難啊？"; `FOULQUES_BATTLETALK_06`#99 "似乎首領狼也認真起來了呢。"; `FOULQUES_BATTLETALK_07`#100 "我要退下戰場， 慢慢欣賞你的勇氣。"; `FOULQUES_BATTLETALK_DEAD`#101 "這…… 我竟然……" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_BLIND_POISON=1089, DEF_BLIND=15

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (3792898) | boss | 543 (4, 163) | 608 首領狼 | 15 | FOULQUES_BATTLETALK_01#94, FOULQUES_BATTLETALK_06#99, QIB_TODO_001#90 | ref+text |
| INIT_POP_01 .. INIT_POP_11 (11) (3792905..3911020) | 1,10,11,2,3,4,5,6,7,8,9 | 1433 (4, 159) | 212 獨行狼 | 12 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4259221, 9) | BNpcBase 1638 (Battalion 0, ModelChara 0) | 雲水槍 富爾克 (REF candidate BNpcName 614) | - |

### QB8 - 65592 命運的長槍 (Lv 20) [2.0]
- territory: TerritoryType 238 (e0013, PlaceName 格里達尼亞舊街, CFC 308, bg `ffxiv/fst_f1/twn/f1t2/level/f1t2`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/8.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsLnc004_00056'] ; Sapphire layer groups {'QB_ClsLnc004_001': 3} (REF) ; quest text sheet ['quest/000/ClsLnc004_00056'].
- quest-text battle rows (MEASURED, text sheet): `QIB_002_FOULQUES_BATTLETALK_01`#107 "打倒森林的主宰，並贏得比賽的是我。 快將我的勇氣銘記在心！"; `QIB_002_FOULQUES_BATTLETALK_02`#108 "好強勁的攻擊…… 渾身使不上力氣了……"; `QIB_002_FOULQUES_BATTLETALK_03`#109 "勇氣在我的體內沸騰起來了！"; `QIB_002_FOULQUES_BATTLETALK_04`#110 "離死亡越是近，我的勇氣就越大……"; `QIB_002_FOULQUES_BATTLETALK_05`#111 "我向我的勇氣發誓，一定要打倒森林的主宰！"; `QIB_002_TODO_1`#106 "打倒森林的主宰半神豬卡瑪普阿！"; `QIB_TODO_001`#102 "連勝槍術士們！"; `YWAIN_BATTLETALK_01`#50 "不用手下留情！" (+3 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (3793627) | 1 | 544 (4, 0) | 609 溫厚的槍術士 | 14 | - | ref |
| INIT_POP_02 (3793628) | 2 | 545 (4, 0) | 610 老練的槍術士 | 17 | - | ref |
| INIT_POP_03 (3793632) | 3 | 546 (4, 0) | 611 眼光敏銳的槍術士 | 20 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| LOC_POS_ACTOR0 (3881989, 8) | ENpc 1003039 | 伊維因 (ENpcResident 1003039 (MEASURED TC sheet via Level.Object)) | SEQ_00#0, SEQ_02#2 |
| INIT_ENPC_POP_01 (3881989, 8) | ENpc 1003039 | 伊維因 (ENpcResident 1003039 (MEASURED TC sheet via Level.Object)) | SEQ_00#0, SEQ_02#2 |

### QB9 - 65975 勇氣的證明 (Lv 30) [2.0]
- territory: TerritoryType 239 (e0014, PlaceName 黑衣森林中央林區, CFC 309, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/9.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsLnc006_00439'] ; Sapphire layer groups {'QB_ClsLnc006_001': 6} (REF) ; quest text sheet ['quest/004/ClsLnc006_00439'].
- quest-text battle rows (MEASURED, text sheet): `FOULQUES_BATTLETALK_04`#101 "〔…〕，來做個了結吧！ 看看到底誰才擁有真正的勇氣！"; `FOULQUES_BATTLETALK_05`#102 "……膽小鬼！ 吃我一招！"; `FOULQUES_BATTLETALK_06`#103 "在一對一的戰鬥中使用魔物…… 你想說我卑鄙嗎？"; `FOULQUES_BATTLETALK_07`#104 "這就是我的槍術……能夠為我帶來勝利的槍術！ 和你們這群在行會裡的膽小鬼的槍術截然"; `FOULQUES_BATTLETALK_08`#105 "你是我認可的唯一一名槍術士…… 我要打倒你，證明我的勇氣！"; `QIB_TODO_001`#90 "打倒林德沃姆！"; `QIB_TODO_002`#91 "打倒雲水槍富爾克！"; `THIBAIN_BATTLETALK_01`#98 "我在這裡！求你了！快來幫幫我！" (+2 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 .. INIT_POP_05 (5) (3818776..3927421) | 1,2,3,4,5 | 1435 (4, 97) | 130 森疾龍 | 29 | - | ref |
| INIT_POP_01_P1 (3906892) | 1 | 598 (0, 0) | 627 愚直的蒂班 | 26 | - | ref battalion 0? |

### QB10 - 65975 勇氣的證明 (Lv 30) [2.0]
- territory: TerritoryType 240 (e0015, PlaceName 黑衣森林北部林區, CFC 310, bg `ffxiv/fst_f1/fld/f1f4/level/f1f4`); LevelSync 34, TimeLimit 30, QuestBattleScene 2 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/10.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsLnc006_00439'] ; Sapphire layer groups {'QB_ClsLnc006_003': 5} (REF) ; quest text sheet ['quest/004/ClsLnc006_00439'].
- quest-text battle rows (MEASURED, text sheet): `FOULQUES_BATTLETALK_04`#101 "〔…〕，來做個了結吧！ 看看到底誰才擁有真正的勇氣！"; `FOULQUES_BATTLETALK_05`#102 "……膽小鬼！ 吃我一招！"; `FOULQUES_BATTLETALK_06`#103 "在一對一的戰鬥中使用魔物…… 你想說我卑鄙嗎？"; `FOULQUES_BATTLETALK_07`#104 "這就是我的槍術……能夠為我帶來勝利的槍術！ 和你們這群在行會裡的膽小鬼的槍術截然"; `FOULQUES_BATTLETALK_08`#105 "你是我認可的唯一一名槍術士…… 我要打倒你，證明我的勇氣！"; `QIB_TODO_001`#90 "打倒林德沃姆！"; `QIB_TODO_002`#91 "打倒雲水槍富爾克！"; `THIBAIN_BATTLETALK_01`#98 "我在這裡！求你了！快來幫幫我！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_LNC_PBAE=1316, DEF_ACTION_CALL_ZOMBIE_ITEM=1317

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (3818846) | 1 | 547 (4, 0) | 614 雲水槍 富爾克 | 30 | - | ref |
| INIT_POP_LNC_01, INIT_POP_LNC_02 (4312452, 4312453) | group-L | 1531 (4, 0) | 1890 被吸引的亡者 | 26 | - | ref |
| INIT_POP_THM_01 (4312454) | group-T | 1532 (4, 0) | 1890 被吸引的亡者 | 26 | - | ref |
| INIT_POP_DAMAGE_RANGE (4312455) | group-D | 1533 (4, 516) | 0  | 30 | - | ref-name0 |

### QB11 - 65981 追蹤可疑者 (Lv 5) [2.0]
- territory: TerritoryType 233 (e0001, PlaceName 黑衣森林中央林區, CFC 296, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 9, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/11.json` `sheet`).
- objective after the battle: '拔出插在再生的殘樁上的劍'; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ManFst005_00445'] ; Sapphire layer groups {'QB_ManFst005_001': 13} (REF) ; quest text sheet ['quest/004/ManFst005_00445'].
- quest-text battle rows (MEASURED, text sheet): `PAPALYMO_BATTLETALK_01`#126 "要拿出真本事了，伊達！不然會被吃掉的！"; `PAPALYMO_BATTLETALK_02`#127 "那邊的人，我會用療傷幫你回復體力，別離我太遠了！"; `PAPALYMO_BATTLETALK_03`#128 "好，弱化了不少。 一口氣解決掉！"; `PAPALYMO_BATTLETALK_04`#129 "你沒事吧？！"; `YDA_BATTLETALK_01`#130 "我知道！"; `YDA_BATTLETALK_02`#131 "有什麼東西出現了！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (3802315) | boss | 548 (4, 105) | 939 狂暴的榆樹妖 | 12 | SYSTEM_000_40#64 | ref+text |
| INIT_POP_ENEMY_B_01 .. INIT_POP_ENEMY_B_06 (6) (4094218..4094475) | group-B | 886 (4, 104) | 938 狂暴的橡樹妖 | 10 | - | ref |
| INIT_POP_ENEMY_A_01 .. INIT_POP_ENEMY_A_06 (6) (4094238..4094473) | group-A | 717 (4, 358) | 937 狂暴的球莖 | 5 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_IDA (3802271, 9) | BNpcBase 249 (Battalion 0, ModelChara 0) | 開朗的格鬥士 (REF candidate BNpcName 1375) | 000020_YDA#66, 000060_YDA#70 |
| INIT_P_POP_PAPARIMO (3802272, 9) | BNpcBase 250 (Battalion 0, ModelChara 0) | 語氣刻薄的咒術士 (REF candidate BNpcName 1376) | 000040_PAPALYMO#68, 000080_PAPALYMO#72 |

### QB12 - 65983 大樹之蔭下蠢動的黑暗 (Lv 14) [2.0]
- territory: TerritoryType 226 (e0003, PlaceName 黑衣森林中央林區, CFC 298, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 18, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/12.json` `sheet`).
- objective after the battle: '和神勇隊司令室的盧因對話'; resultSequence 3 (project file, client-sheet ToDo).
- quest native id ['ManFst007_00447'] ; Sapphire layer groups {'QB_ManFst007_001': 29} (REF) ; quest text sheet ['quest/004/ManFst007_00447'].
- quest-text battle rows (MEASURED, text sheet): `ARCHER_BATTLETALK_04`#154 "不要大意！他們來了！"; `MASKEDMAGE_BATTLETALK_02`#156 "你的力量……究竟是？！"; `MASKEDMAGE_BATTLETALK_03`#155 "乖乖在這裡受死吧！"; `QIB_GALFRID_BATTLETALK_01`#161 "冒險者，我來幫你！群長就交給我來對付！"; `QIB_GALFRID_BATTLETALK_02`#164 "竟然有增援？！特別行動隊到底在幹什麼！"; `QIB_GALFRID_BATTLETALK_AFTER_SUMMON`#163 "竟然不用媒介就能召喚妖異？！ 可惡，不管怎樣都要堅持住！"; `QIB_GALFRID_BATTLETALK_DEAD`#167 "可惡，怎麼能在這種地方…… 格里達尼亞的和平還需要……"; `QIB_IDA_ENTER`#178 "援軍登場！我來幫你！" (+17 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_SUMMON=867, DEF_ACTION_DOKUBARI=619, DEF_POISON=18, DEF_WEATHER_BOSS=19, DEF_WEATHER_RETURN=2

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_NOTAR_P_POP_1ST_01 (3854583) | None | 552 (0, 0) | 621 神勇隊隊員 | 15 | - | ref helper? battalion 0? |
| INIT_NOTAR_POP_1ST_01 (3854586) | None | 557 (6, 4) | 947 鳥人原罪術士 | 15 | - | ref helper? |
| INIT_NOTAR_P_POP_2ST_01 (3854588) | None | 553 (0, 0) | 622 鬼哭隊隊員 | 15 | - | ref helper? battalion 0? |
| INIT_NOTAR_POP_2ST_01 (3854584) | None | 554 (6, 4) | 193 鳥人折翼勇士 | 15 | - | ref helper? |
| INIT_NOTAR_POP_2ST_02 (3854721) | None | 556 (6, 4) | 192 鳥人鈍爪劍士 | 15 | - | ref helper? |
| INIT_NOTAR_P_POP_3ST_01 (3854673) | None | 552 (0, 0) | 621 神勇隊隊員 | 15 | - | ref helper? battalion 0? |
| INIT_NOTAR_POP_3ST_01 (3854720) | None | 557 (6, 4) | 947 鳥人原罪術士 | 15 | - | ref helper? |
| INIT_NOTAR_P_POP_4ST_01 (3854674) | None | 553 (0, 0) | 622 鬼哭隊隊員 | 15 | - | ref helper? battalion 0? |
| INIT_NOTAR_POP_4ST_01 (3854719) | None | 556 (6, 4) | 192 鳥人鈍爪劍士 | 15 | - | ref helper? |
| INIT_NOTAR_POP_4ST_02 (3854724) | None | 555 (6, 4) | 194 鳥人緩喙戰士 | 15 | - | ref helper? |
| INIT_NOTAR_P_POP_5ST_01 (3854675) | None | 553 (0, 0) | 622 鬼哭隊隊員 | 15 | - | ref helper? battalion 0? |
| INIT_NOTAR_POP_5ST_01 (3854715) | None | 555 (6, 4) | 194 鳥人緩喙戰士 | 15 | - | ref helper? |
| INIT_NOTAR_POP_5ST_02 (3854723) | None | 554 (6, 4) | 193 鳥人折翼勇士 | 15 | - | ref helper? |
| INIT_POP_1ST_BOSS (4089289) | boss | 924 (6, 4) | 946 高鳴者 庫札爾・法托特爾 | 20 | - | ref |
| INIT_POP_1ST_EXC_01_01, INIT_POP_1ST_EXC_01_02, INIT_POP_1ST_EXC_01_03 (4089296, 4089297, 4089298) | 1 | 925 (6, 4) | 193 鳥人折翼勇士 | 15 | - | ref |
| INIT_POP_1ST_LNC_01_04, INIT_POP_1ST_LNC_01_05, INIT_POP_1ST_LNC_01_06 (4089292, 4089293, 4089294) | 1 | 926 (6, 4) | 194 鳥人緩喙戰士 | 15 | - | ref |
| INIT_POP_1ST_CNJ_02_01, INIT_POP_1ST_CNJ_02_02 (3803263, 3803264) | 1 | 927 (6, 4) | 947 鳥人原罪術士 | 15 | - | ref |
| INIT_POP_1ST_EXC_02_03, INIT_POP_1ST_EXC_02_04 (4089325, 3803269) | 1 | 925 (6, 4) | 193 鳥人折翼勇士 | 15 | - | ref |
| INIT_POP_1ST_LNC_02_05, INIT_POP_1ST_LNC_02_06 (3803267, 3803268) | 1 | 926 (6, 4) | 194 鳥人緩喙戰士 | 15 | - | ref |
| INIT_POP_1ST_MON_03_01 (4089330) | 1 | 928 (4, 363) | 945 布蘭伽 | 15 | - | ref |
| INIT_POP_2ND_01 (4089338) | 2 | 929 (4, 216) | 980 小石像鬼 | 16 | - | ref |
| INIT_POP_2ND_02 (3854784) | 2 | 930 (4, 0) | 617 假面魔道士 | 16 | SYSTEM_000_70#97, SEQ_03#3 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4089300, 9) | BNpcBase 922 (Battalion 0, ModelChara 0) | 英勇弓 加爾弗里德 (REF candidate BNpcName 948) | - |
| INIT_P_POP_1ST_02 (4089305, 9) | BNpcBase 923 (Battalion 0, ModelChara 0) | 狂人 米羅東 (REF candidate BNpcName 517) | - |
| INIT_P_POP_1ST_03 (3854581, 9) | BNpcBase 550 (Battalion 0, ModelChara 0) | 神勇隊隊員 (REF candidate BNpcName 621) | - |
| INIT_P_POP_1ST_04 (3854582, 9) | BNpcBase 551 (Battalion 0, ModelChara 0) | 鬼哭隊隊員 (REF candidate BNpcName 622) | - |
| INIT_P_POP_2ND_01 (4018837, 9) | BNpcBase 920 (Battalion 0, ModelChara 0) | 伊達 (REF candidate BNpcName 619) | - |
| INIT_P_POP_2ND_02 (4018839, 9) | BNpcBase 921 (Battalion 0, ModelChara 0) | 帕帕力莫 (REF candidate BNpcName 620) | IDA_PAPARIMO_ENTRY_01#159 |

### QB13 - 69398 浮出水面的犯人 (Lv 23) [2.0]
- territory: TerritoryType 232 (e0016, PlaceName 黑衣森林南部林區, CFC 311, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 27, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/13.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['XxaUsa308_03862'] ; Sapphire layer groups {'QB_GaiUsa308_001': 8} (REF) ; quest text sheet ['quest/038/XxaUsa308_03862'].

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_LNC_01, INIT_POP_1_LNC_02, INIT_POP_1_LNC_03 (4293092, 4293093, 4293095) | 1 | 1642 (4, 0) | 546 第三大隊矛鬥士 | 22 | - | ref |
| INIT_POP_1_KIK_01 (4293096) | 1 | 1639 (4, 0) | 2064 激進者 勞倫修斯 | 23 | - | ref |
| INIT_POP_2_EXC_LEADER_01 (4293099) | 2 | 1645 (4, 0) | 57 第三大隊十夫長 | 24 | - | ref |
| INIT_POP_2_LNC_01 (4293109) | 2 | 1642 (4, 0) | 546 第三大隊矛鬥士 | 21 | - | ref |
| INIT_POP_2_THM_01 (4293110) | 2 | 1643 (4, 0) | 2065 第三大隊咒法士 | 21 | - | ref |
| INIT_POP_2_ARC_01 (4293111) | 2 | 1644 (4, 0) | 2066 第三大隊箭鬥士 | 21 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1_RED_LEADER (4293097, 9) | BNpcBase 1646 (Battalion 0, ModelChara 0) | 紅腹敢死蜂兵 (REF candidate BNpcName 80) | - |
| INIT_P_POP_1_RED_LNC (4293098, 9) | BNpcBase 1640 (Battalion 0, ModelChara 0) | 紅腹螯刺蜂兵 (REF candidate BNpcName 122) | - |
| INIT_P_POP_2_ARC_01 (4293125, 9) | BNpcBase 1641 (Battalion 0, ModelChara 0) | 豹爪獵手 (REF candidate BNpcName 139) | - |
| INIT_P_POP_2_ARC_02 (4293126, 9) | BNpcBase 1641 (Battalion 0, ModelChara 0) | 豹爪獵手 (REF candidate BNpcName 139) | - |
| INIT_P_POP_2_ARC_03 (4293127, 9) | BNpcBase 1641 (Battalion 0, ModelChara 0) | 豹爪獵手 (REF candidate BNpcName 139) | - |

### QB14 - 65697 蕾亞的遺物 (Lv 14) [2.0]
- territory: TerritoryType 227 (e0004, PlaceName 黑衣森林中央林區, CFC 299, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 18, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/14.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['SubFst055_00161'] ; Sapphire layer groups {'QB_SubFst055_001': 4} (REF) ; quest text sheet ['quest/001/SubFst055_00161'].
- quest-text battle rows (MEASURED, text sheet): `JANREMI_BATTLETALK_01`#101 "多管閒事的傢伙……納命來！"; `JANREMI_BATTLETALK_02`#102 "有兩手嘛！"; `JANREMI_BATTLETALK_03`#103 "看我的絕招！"; `MOOGLE_BATTLETALK_01`#104 "蛋不會交給你們咕波！"; `MOOGLE_BATTLETALK_02`#105 "冒險者，要加油咕波！"; `MOOGLE_BATTLETALK_03`#106 "敵人準備攻擊你的要害咕波！ 被打中了會很痛的咕波！"; `QIB_TODO_001`#100 "打倒「蛇蠍心」讓勒米一夥！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_WS_CRITICAL_LANCER=477

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (2319770) | 1 | 152 (4, 0) | 185 蛇蠍心 讓勒米 | 15 | - | ref |
| INIT_POP_02, INIT_POP_04 (2319771, 2319773) | 2,4 | 153 (4, 0) | 186 防備騎士 | 14 | - | ref |
| INIT_POP_03 (2319772) | 3 | 154 (4, 0) | 186 防備騎士 | 15 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_KUPURU_KOPO (4097283, 9) | BNpcBase 932 (Battalion 0, ModelChara 8) | - (REF candidate BNpcName 0) | - |
| INIT_EN_POP_01 (4107577, 8) | ENpc 1003008 | 庫普魯・叩波 (ENpcResident 1003008 (MEASURED TC sheet via Level.Object)) | - |

### QB15 - 65665 牢獄之影 (Lv 9) [2.0]
- territory: TerritoryType 225 (e0002, PlaceName 黑衣森林中央林區, CFC 297, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 13, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/15.json` `sheet`).
- objective after the battle: '向阿萊斯坦報告'; resultSequence 4 (project file, client-sheet ToDo).
- quest native id ['SubFst035_00129'] ; Sapphire layer groups {'QB_SubFst035_001': 1} (REF) ; quest text sheet ['quest/001/SubFst035_00129'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=750 '？？？？'.
- quest-text battle rows (MEASURED, text sheet): `MASKEDMAGUS_BATTLETALK_01`#152 "呵，還蠻厲害的嘛…… 不過，這招你能吃得消嗎！"; `MASKEDMAGUS_BATTLETALK_02`#153 "被沙塵噴射擊中了呢…… 在黑暗中盡情掙扎吧！"; `MASKEDMAGUS_BATTLETALK_03`#154 "什麼？！石人偶竟然處於劣勢！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SAND_BREATH=445, DEF_BLIND=15

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (3869528) | 1 | 549 (4, 84) | 30 泥土魔像 | 10 | SYSTEM_000_45#76, MIOUNNE_000_142#136 | ref+text |

### QB16 - 65628 水之試煉 (Lv 15) [2.0]
- territory: TerritoryType 234 (e0005, PlaceName 黑衣森林東部林區, CFC 300, bg `ffxiv/fst_f1/fld/f1f2/level/f1f2`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/16.json` `sheet`).
- objective after the battle: None; resultSequence 6 (project file, client-sheet ToDo).
- quest native id ['ClsCnj003_00092'] ; Sapphire layer groups {'QB_CLSCNJ003_001': 12} (REF) ; quest text sheet ['quest/000/ClsCnj003_00092'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=628 '清香風 希爾菲'.
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO_001`#123 "打倒幼年雄羚羊！"; `SOLDIER_BATTLETALK_01`#128 "敵人不是等閒之輩，大家別大意了！"; `SOLDIER_BATTLETALK_02`#129 "還有嗎！別大意了！"; `SYLPHIE_BATTLETALK_01`#127 "我現在要治療這個人，騰不出手。 你去支援正在戰鬥的鬼哭隊吧！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_YK_01, INIT_POP_1_YK_02, INIT_POP_1_YK_03 (3875540, 3879109, 3905947) | 1 | 298 (4, 62) | 142 幼年雄羚羊 | 15 | QIB_TODO_001#123, MAXIMILOIX_000_30#63 | ref+text |
| INIT_POP_2_YK_01, INIT_POP_2_YK_02, INIT_POP_2_YK_03 (3905948, 4263917, 4263918) | 2 | 298 (4, 62) | 142 幼年雄羚羊 | 15 | QIB_TODO_001#123, MAXIMILOIX_000_30#63 | ref+text |
| INIT_POP_3_YK_01, INIT_POP_3_YK_02, INIT_POP_3_YK_03 (4263934, 4263935, 4263936) | 3 | 298 (4, 62) | 142 幼年雄羚羊 | 15 | QIB_TODO_001#123, MAXIMILOIX_000_30#63 | ref+text |
| INIT_POP_2_WATER_SPRIT_01 (4263967) | 2 | 1681 (4, 385) | 56 水元精 | 14 | TODO_00#24 | ref+text |
| INIT_POP_3_WATER_SPRIT_01, INIT_POP_3_WATER_SPRIT_02 (4263969, 4263970) | 3 | 1681 (4, 385) | 56 水元精 | 14 | TODO_00#24 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_LNC_01 (3905949, 9) | BNpcBase 1423 (Battalion 0, ModelChara 0) | 鬼哭隊隊員 (REF candidate BNpcName 622) | TODO_03#27 |
| INIT_P_POP_LNC_02 (4263914, 9) | BNpcBase 1423 (Battalion 0, ModelChara 0) | 鬼哭隊隊員 (REF candidate BNpcName 622) | TODO_03#27 |
| INIT_P_POP_LNC_03 (4263915, 9) | BNpcBase 1423 (Battalion 0, ModelChara 0) | 鬼哭隊隊員 (REF candidate BNpcName 622) | TODO_03#27 |
| INIT_P_POP_ARC_01 (3914511, 9) | BNpcBase 1422 (Battalion 0, ModelChara 0) | 神勇隊隊員 (REF candidate BNpcName 621) | TODO_05#29 |

### QB17 - 65977 領悟自然 (Lv 30) [2.0]
- territory: TerritoryType 235 (e0006, PlaceName 黑衣森林南部林區, CFC 301, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/17.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsCnj006_00441'] ; Sapphire layer groups {'QB_CLSCNJ006_001': 5} (REF) ; quest text sheet ['quest/004/ClsCnj006_00441'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO_001`#111 "打倒病邪之眼"; `SYLPHIE_BATTLETALK_01`#48 "這魔物是……虛無界的妖異病邪之眼！ 我曾聽艾・斯密大人提起過。"; `SYLPHIE_BATTLETALK_02`#49 "〔…〕，小心！ 別看那傢伙的眼睛，不然你會動彈不得！"; `SYLPHIE_BATTLETALK_03`#50 "病邪之眼在吸收污濁之力！ 〔…〕，先淨化污濁之物！"; `SYLPHIE_BATTLETALK_04`#51 "邪惡的魔物被吸引過來了！"; `SYLPHIE_BATTLETALK_05`#52 "借取自然之力的感覺真棒！ 自然之力似乎能將一切化為可能！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_YODOMI_DORAIN=1127

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (3796294) | boss | 301 (4, 167) | 596 病邪之眼 | 30 | QIB_TODO_001#111, SYLPHIE_BATTLETALK_01#48, SYLPHIE_BATTLETALK_03#50 | ref+text |
| INIT_POP_YODOMI_01, INIT_POP_YODOMI_02 (4273807, 4273810) | group-Y | 1710 (4, 501) | 1424 土之濁 | 25 | SEQ_02#2, SEQ_04#4, SEQ_06#6 | ref+text |
| INIT_POP_IMP_01, INIT_POP_IMP_02 (4273820, 4273821) | group-I | 1709 (4, 63) | 1930 骯髒小頑童 | 28 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_SYLPHIE (3873175, 9) | BNpcBase 558 (Battalion 0, ModelChara 0) | 清香風 希爾菲 (REF candidate BNpcName 628) | - |

### QB18 - 65856 成功的兩面 (Lv 9) [2.0]
- territory: TerritoryType 248 (e0017, PlaceName 中薩納蘭, CFC 312, bg `ffxiv/wil_w1/fld/w1f2/level/w1f2`); LevelSync 13, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/18.json` `sheet`).
- objective after the battle: '接著和維斯坦對話'; resultSequence 5 (project file, client-sheet ToDo).
- quest native id ['SubWil066_00320'] ; Sapphire layer groups {'QB_SUBWIL066_1': 1} (REF) ; quest text sheet ['quest/003/SubWil066_00320'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=750 '？？？？'.
- quest-text battle rows (MEASURED, text sheet): `MASKEDMAGUS_BATTLETALK_01`#95 "呵，還蠻厲害的嘛…… 不過，這招你能吃得消嗎！"; `MASKEDMAGUS_BATTLETALK_02`#96 "被沙塵噴射擊中了吧…… 在黑暗中盡情掙扎吧！"; `MASKEDMAGUS_BATTLETALK_03`#97 "什麼？！石人偶竟然處於劣勢！"; `QIB_TODO001`#94 "打倒泥土魔像！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SAND_BREATH=445, DEF_BLIND=15

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (3872242) | 1 | 549 (4, 84) | 30 泥土魔像 | 10 | QIB_TODO001#94, SEQ_07#7 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| LOC_POS_ENPC1 (3817003, 8) | ENpc 1002952 | 銅刃團衛兵 (ENpcResident 1002952 (MEASURED TC sheet via Level.Object)) | - |
| LOC_POS_ENPC2 (3817009, 8) | ENpc 1002956 | - (ENpcResident 1002956 (MEASURED TC sheet via Level.Object)) | - |
| LOC_POS_ENPC3 (3817004, 8) | ENpc 1002953 | - (ENpcResident 1002953 (MEASURED TC sheet via Level.Object)) | - |
| ACTOR6_POS (3817007, 8) | ENpc 1002955 | 維斯坦 (ENpcResident 1002955 (MEASURED TC sheet via Level.Object)) | BRASSSENTRY_000_57#80, KODOMOB_000_32#65 |
| ACTORn x18 (QuestBattle params, MEASURED) | ENpc ids | 1001578 茲茲梅達, 1002947 維斯坦, 1002948 貧窮的小孩, 1002949 貧窮的小孩, 1002950 貧窮的小孩, 1002951 貧窮的小孩 .. | scene actors, not allies (INFERRED) |

### QB19 - 65797 折斷長槍的劍光 (Lv 10); 65824 折斷長槍的劍光 (Lv 10) [2.0]
- territory: TerritoryType 253 (e0019, PlaceName 中薩納蘭, CFC 314, bg `ffxiv/wil_w1/fld/w1f2/level/w1f2`); LevelSync 14, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/19.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsGla100_00261', 'ClsGla101_00288'] ; Sapphire layer groups {'QB_CLSGLA100_001': 7} (REF) ; quest text sheet ['quest/002/ClsGla100_00261', 'quest/002/ClsGla101_00288'].
- quest-text battle rows (MEASURED, text sheet): `GUILDMEMBER_A_BATTLETALK_004`#96 "收拾得差不多了……槍術士真是強啊！"; `GUILDMEMBER_A_BATTLETALK_004`#103 "收拾得差不多了……槍術士真是強啊！"; `GUILDMEMBER_A_BATTLETALK_005`#97 "唔，竟然還有！"; `GUILDMEMBER_A_BATTLETALK_005`#104 "唔，竟然還有！"; `GUILDMEMBER_A_BATTLETALK_GILMEN_HP0`#109 "怎麼會……不可能……"; `GUILDMEMBER_A_BATTLETALK_GILMEN_HP0`#102 "怎麼會……不可能……"; `GUILDMEMBER_A_BATTLETALK_GILMEN_HP40`#108 "唔！他們好強……"; `GUILDMEMBER_A_BATTLETALK_GILMEN_HP40`#101 "唔！他們好強……" (+8 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_FLASH=14

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01_01, INIT_POP_01_02, INIT_POP_01_03 (3977803, 3977804, 3977805) | 1 | 626 (4, 0) | 923 黑影之民傭兵 | 8 | QIB_TODO001#102, QIB_TODO001#95, MYLLA_000_60#56 | ref+text |
| INIT_POP_02_01 (3977807) | 2 | 627 (4, 0) | 923 黑影之民傭兵 | 9 | QIB_TODO001#102, QIB_TODO001#95, MYLLA_000_60#56 | ref+text |
| INIT_POP_02_02, INIT_POP_02_03 (3977808, 3977809) | 2 | 626 (4, 0) | 923 黑影之民傭兵 | 8 | QIB_TODO001#102, QIB_TODO001#95, MYLLA_000_60#56 | ref+text |
| INIT_POP_03_01 (3983981) | 3 | 628 (4, 0) | 944 黑影之民傭兵隊長 | 10 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (3977801, 9) | BNpcBase 625 (Battalion 0, ModelChara 0) | 劍術士布魯斯 (REF candidate BNpcName 924) | TODO_04#28, TODO_04#28 |

### QB20 - 65798 箭雨中的勝機 (Lv 15) [2.0]
- territory: TerritoryType 254 (e0020, PlaceName 烏爾達哈現世回廊, CFC 315, bg `ffxiv/wil_w1/twn/w1t1/level/w1t1`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/20.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsGla150_00262'] ; Sapphire layer groups {'QB_CLSGLA150_001': 21} (REF) ; quest text sheet ['quest/002/ClsGla150_00262'].
- quest-text battle rows (MEASURED, text sheet): `ALDIS_BATTLETALK_001`#122 "〔…〕，你可要睜大眼睛看好了。 我要教給你劍術士的戰鬥方法。"; `ALDIS_BATTLETALK_002`#124 "喂，那邊的小個子就交給你了。"; `ALDIS_BATTLETALK_003`#126 "〔…〕，避開連珠箭！"; `ALDIS_BATTLETALK_004`#123 "看來被敵人小看了啊。以為憑這麼幾個人就能打倒我嗎？"; `ALDIS_BATTLETALK_ALDIS_HP50`#125 "哦？還是有幾個有骨氣的傢伙的嘛。"; `QIB_TODO001`#121 "打倒神秘的襲擊者"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01A_01 .. INIT_POP_01A_05 (5) (3993614..3993618) | 1 | 669 (4, 0) | 925 神秘的襲擊者 | 17 | QIB_TODO001#121 | ref+text |
| INIT_POP_02A_01 .. INIT_POP_02A_05 (5) (3993218..3993222) | 2 | 630 (4, 0) | 925 神秘的襲擊者 | 20 | QIB_TODO001#121 | ref+text |
| INIT_POP_02B_01, INIT_POP_02B_02 (3993250, 3993251) | 2 | 631 (4, 0) | 943 矮小的襲擊者 | 15 | - | ref |
| INIT_POP_03A_01 .. INIT_POP_03A_05 (5) (3993388..3993392) | 3 | 630 (4, 0) | 925 神秘的襲擊者 | 20 | QIB_TODO001#121 | ref+text |
| INIT_POP_03C_01, INIT_POP_03C_02 (3993399, 3993528) | 3 | 632 (4, 0) | 925 神秘的襲擊者 | 14 | QIB_TODO001#121 | ref+text |
| INIT_POP_03C_03, INIT_POP_03C_04 (3993529, 3993544) | 3 | 670 (4, 0) | 925 神秘的襲擊者 | 15 | QIB_TODO001#121 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (3993254, 9) | BNpcBase 629 (Battalion 0, ModelChara 0) | 納爾之劍 阿爾迪斯 (REF candidate BNpcName 690) | - |

### QB21 - 65799 蠢動的黑暗 (Lv 20) [2.0]
- territory: TerritoryType 255 (e0021, PlaceName 西薩納蘭, CFC 316, bg `ffxiv/wil_w1/fld/w1f1/level/w1f1`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/21.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsGla200_00263'] ; Sapphire layer groups {'QB_CLSGLA200_001': 26} (REF) ; quest text sheet ['quest/002/ClsGla200_00263'].
- quest-text battle rows (MEASURED, text sheet): `MYLLA_BATTLETALK_001`#165 "人數太多了！不要勉強，逐一擊破！"; `MYLLA_BATTLETALK_002`#166 "敵人中有會使用治療魔法的嗎……真棘手……"; `MYLLA_BATTLETALK_002_2`#167 "〔…〕，用你的盾制住幻術士！"; `MYLLA_BATTLETALK_003`#168 "還有咒術士嗎！小心火焰系的高級魔法！"; `MYLLA_BATTLETALK_004`#169 "咳，魔力撐不住了！要趕快分出勝負！"; `MYLLA_BATTLETALK_MYLLA_HP0`#174 "我的劍……竟然會被折斷……"; `QIB_BATTLETALK_GUILDMEMBER_A_HP0`#170 "唔、啊——"; `QIB_BATTLETALK_GUILDMEMBER_B_HP0`#171 "密拉會長……對不起……" (+3 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01A_01, INIT_POP_01A_02, INIT_POP_01A_03, INIT_POP_01A_04 (4001017, 4001018, 4001019, 4001020) | 1 | 633 (4, 0) | 929 鉗蠍幫節欲術士 | 22 | - | ref |
| INIT_POP_01B_01, INIT_POP_01B_02, INIT_POP_01B_03 (4001025, 4001026, 4001073) | 1 | 634 (4, 0) | 1306 鉗蠍幫勤奮術士 | 20 | - | ref |
| INIT_POP_01C_01, INIT_POP_01C_02 (4001028, 4001029) | 1 | 635 (4, 0) | 1304 鉗蠍幫寬容術士 | 20 | - | ref |
| INIT_POP_02A_01, INIT_POP_02A_02, INIT_POP_02A_03, INIT_POP_02A_04 (4001081, 4001082, 4001083, 4001084) | 2 | 633 (4, 0) | 929 鉗蠍幫節欲術士 | 22 | - | ref |
| INIT_POP_02B_01, INIT_POP_02B_02, INIT_POP_02B_03 (4001089, 4001091, 4001229) | 2 | 634 (4, 0) | 1306 鉗蠍幫勤奮術士 | 20 | - | ref |
| INIT_POP_02D_01, INIT_POP_02D_02 (4001094, 4001095) | 2 | 636 (4, 0) | 928 鉗蠍幫慈悲術士 | 20 | - | ref |
| INIT_POP_03A_01, INIT_POP_03A_02, INIT_POP_03A_03, INIT_POP_03A_04 (4001104, 4001105, 4001106, 4001107) | 3 | 633 (4, 0) | 929 鉗蠍幫節欲術士 | 22 | - | ref |
| INIT_POP_03E_01, INIT_POP_03E_02, INIT_POP_03E_03 (4001113, 4001116, 4001118) | 3 | 637 (4, 0) | 1307 鉗蠍幫謙恭術士 | 20 | - | ref |
| INIT_POP_03BOSS_01 (4001144) | boss | 872 (4, 0) | 1304 鉗蠍幫寬容術士 | 25 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4000991, 9) | BNpcBase 638 (Battalion 0, ModelChara 0) | 劍戟歌 密拉 (REF candidate BNpcName 689) | - |
| INIT_P_POP_02 (4001010, 9) | BNpcBase 868 (Battalion 0, ModelChara 0) | 熟練的劍術士 (REF candidate BNpcName 934) | - |
| INIT_P_POP_03 (4001011, 9) | BNpcBase 869 (Battalion 0, ModelChara 0) | 生疏的劍術士 (REF candidate BNpcName 933) | - |
| INIT_P_POP_04 (4001012, 9) | BNpcBase 870 (Battalion 0, ModelChara 0) | 生疏的劍術士 (REF candidate BNpcName 933) | - |
| INIT_P_POP_05 (4001013, 9) | BNpcBase 871 (Battalion 0, ModelChara 0) | 生疏的劍術士 (REF candidate BNpcName 933) | - |

### QB22 - 65800 利劍與鐵拳的交鋒 (Lv 25) [2.0]
- territory: TerritoryType 256 (e0022, PlaceName 東薩納蘭, CFC 317, bg `ffxiv/wil_w1/fld/w1f3/level/w1f3`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/22.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsGla250_00264'] ; Sapphire layer groups {'QB_CLSGLA_250_001': 3} (REF) ; quest text sheet ['quest/002/ClsGla250_00264'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=690 '納爾之劍 阿爾迪斯'.
- quest-text battle rows (MEASURED, text sheet): `ALDIS_BATTLETALK_001`#124 "那就讓我來見識一下你的身手吧。加油！"; `ALDIS_BATTLETALK_002`#126 "你肯定能看穿敵人的攻擊！"; `ALDIS_BATTLETALK_004`#129 "小心，小貓咪好像在準備著什麼！"; `QIB_TODO001`#123 "打倒「暴風拳」扎納・莉艾佳！"; `ZANA_BATTLETALK_003`#128 "……向你展示……我的……黑暗奧義……"; `ZANA_BATTLETALK_005`#127 "殺……掉……"; `ZANA_BATTLETALK_006`#125 "殺掉你……逼阿爾迪斯出手！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01, INIT_POP_02 (4004494, 4004495) | 1,2 | 639 (4, 0) | 0  | 23 | - | ref-name0 |
| INIT_POP_BOSS (4004491) | boss | 640 (4, 0) | 698 暴風拳 札納・莉艾佳 | 25 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4004498, 9) | BNpcBase 641 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName 0) | - |
| INIT_ENPC_POP_01 (4065824, 8) | ENpc 1004411 | 阿爾迪斯 (ENpcResident 1004411 (MEASURED TC sheet via Level.Object)) | ZANA_BATTLETALK_006#125, GUILDMEMBER_000_62#59 |

### QB23 - 65801 納爾札爾雙劍 (Lv 30) [2.0]
- territory: TerritoryType 257 (e0023, PlaceName 東薩納蘭, CFC 318, bg `ffxiv/wil_w1/fld/w1f3/level/w1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/23.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsGla300_00265'] ; Sapphire layer groups {'QB_CLSGLA_300_001': 40} (REF) ; quest text sheet ['quest/002/ClsGla300_00265'].
- quest-text battle rows (MEASURED, text sheet): `ALDIS_BATTLETALK_001`#145 "〔…〕，趕快上橋！"; `ALDIS_BATTLETALK_01`#148 "這、這是，虛無界的妖異？！ 禁忌的……召喚魔法？！"; `ALDIS_BATTLETALK_02`#149 "〔…〕，小心！ 被妖異攻擊了可不是鬧著玩的！"; `BATTLETALK_GOTOWIN_HP0`#152 "唔、啊——"; `MYLLA_BATTLETALK_002`#146 "〔…〕，來這邊！現在是扭轉局勢的好時機！"; `MYLLA_BATTLETALK_01`#147 "小心！敵人的幹部是咒術士！ 會使各種各樣的魔法！"; `QIB_BATTLETALK_GUILDMEMBER_A_HP0`#150 "唔、啊——"; `QIB_BATTLETALK_GUILDMEMBER_B_HP0`#151 "密拉會長……對不起……" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_SUMMON=867

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01_01 (4011007) | 1 | 658 (4, 0) | 929 鉗蠍幫節欲術士 | 26 | - | ref |
| INIT_POP_01_02 (4011008) | 1 | 659 (4, 0) | 928 鉗蠍幫慈悲術士 | 26 | - | ref |
| INIT_POP_02_01 (4011009) | 2 | 660 (4, 0) | 1305 鉗蠍幫貞潔術士 | 26 | - | ref |
| INIT_POP_02_02 (4011010) | 2 | 659 (4, 0) | 928 鉗蠍幫慈悲術士 | 26 | - | ref |
| INIT_POP_03_01, INIT_POP_03_02 (4011011, 4011012) | 3 | 661 (4, 0) | 1306 鉗蠍幫勤奮術士 | 26 | - | ref |
| INIT_POP_04_01, INIT_POP_04_02 (4011014, 4011015) | 4 | 662 (4, 0) | 1307 鉗蠍幫謙恭術士 | 29 | - | ref |
| INIT_POP_VS_MIRA_01 (4011021) | group-V | 663 (4, 0) | 929 鉗蠍幫節欲術士 | 34 | - | ref |
| INIT_POP_VS_MIRA_02 (4011022) | group-V | 687 (4, 0) | 708 背德者 戈多因 | 34 | - | ref |
| INIT_POP_VS_GIL_A_01, INIT_POP_VS_GIL_A_02 (4011027, 4011028) | group-V | 664 (4, 0) | 1305 鉗蠍幫貞潔術士 | 31 | - | ref |
| INIT_POP_VS_GIL_B_01, INIT_POP_VS_GIL_B_02 (4011029, 4011030) | group-V | 664 (4, 0) | 1305 鉗蠍幫貞潔術士 | 31 | - | ref |
| INIT_POP_NOTAR_GIL_02 .. INIT_POP_NOTAR_GIL_10 (5) (4011234..4011266) | group-N | 1335 (0, 0) | 0  | 15 | - | ref-name0 helper? battalion 0? |
| INIT_POP_NOTAR_GIL_03 .. INIT_POP_NOTAR_GIL_11 (5) (4011237..4011267) | group-N | 1336 (0, 0) | 0  | 15 | - | ref-name0 helper? battalion 0? |
| INIT_POP_REHWOLD (4011122) | group-R | 1324 (4, 0) | 969 札爾之劍 利沃爾德 | 50 | - | ref |
| INIT_POP_NOTAR_ENE_02, INIT_POP_NOTAR_ENE_04, INIT_POP_NOTAR_ENE_08, INIT_POP_NOTAR_ENE_10 (4011235, 4011242, 4011261, 4011265) | group-N | 1339 (4, 0) | 0  | 15 | - | ref-name0 helper? |
| INIT_POP_NOTAR_ENE_03, INIT_POP_NOTAR_ENE_07 (4011236, 4011248) | group-N | 1338 (4, 0) | 0  | 15 | - | ref-name0 helper? |
| INIT_POP_NOTAR_ENE_05, INIT_POP_NOTAR_ENE_06, INIT_POP_NOTAR_ENE_09, INIT_POP_NOTAR_ENE_11 (4011243, 4011247, 4011263, 4011268) | group-N | 1340 (4, 0) | 0  | 15 | - | ref-name0 helper? |
| INIT_POP_LAST_ENE_01, INIT_POP_LAST_ENE_02, INIT_POP_LAST_ENE_03 (4011419, 4011422, 4011426) | group-L | 663 (4, 0) | 929 鉗蠍幫節欲術士 | 34 | - | ref |
| INIT_POP_LAST_OGRE (4011434) | group-L | 668 (4, 187) | 709 虛無巨怪 | 30 | - | ref |
| INIT_POP_LAST_BOSS (4011442) | boss | 656 (4, 0) | 1301 詛咒者 奇奇利亞 | 31 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4011016, 9) | BNpcBase 665 (Battalion 0, ModelChara 0) | 劍戟歌 密拉 (REF candidate BNpcName 689) | - |
| INIT_P_POP_02 (4011017, 9) | BNpcBase 666 (Battalion 0, ModelChara 0) | 熟練的劍術士 (REF candidate BNpcName 934) | - |
| INIT_P_POP_03 (4011018, 9) | BNpcBase 667 (Battalion 0, ModelChara 0) | 熟練的劍術士 (REF candidate BNpcName 934) | - |
| INIT_P_POP_ALDIS (4011120, 9) | BNpcBase 657 (Battalion 0, ModelChara 0) | 納爾之劍 阿爾迪斯 (REF candidate BNpcName 690) | - |

### QB24 - 65950 烈火中的勝利號 (Lv 14) [2.0]
- territory: TerritoryType 249 (e0018, PlaceName 拉諾西亞低地, CFC 313, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 18, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/24.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['SubSea117_00414'] ; Sapphire layer groups {'QB_SUBSEA117_000': 13} (REF) ; quest text sheet ['quest/004/SubSea117_00414'].
- quest-text battle rows (MEASURED, text sheet): `AHTBYRM_BATTLETALK_01`#105 "老爹，停手吧！"; `AHTBYRM_BATTLETALK_03`#107 "大家，請阻止我的混帳老爹！"; `AHTBYRM_BATTLETALK_23`#114 "大家，再堅持一下！"; `AHTZAPFYN_BATTLETALK_02`#106 "將寶物佔為己有，這才是海盜！"; `AHTZAPFYN_BATTLETALK_21`#112 "只好用這招了！"; `AHTZAPFYN_BATTLETALK_22`#113 "都給我滾開！"; `CNANGHO_BATTLETALK_12`#110 "輝鱗人傭兵？！"; `CNANGHO_BATTLETALK_31`#115 "冒險者小心！ 阿茶菲因的攻擊力上升了！" (+6 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 (3970651) | 1 | 934 (4, 0) | 811 固執的阿茶菲因 | 15 | - | ref |
| INIT_POP_1ST_02, INIT_POP_1ST_03 (3970655, 3970671) | 1 | 935 (4, 0) | 812 阿茶菲因的手下 | 14 | - | ref |
| INIT_POP_1ST_04 (3970673) | 1 | 940 (4, 0) | 817 阿茶菲因的手下 | 14 | - | ref |
| INIT_POP_2ST_01 (3970684) | 2 | 937 (4, 10) | 814 輝鱗人傭兵隊長 | 22 | - | ref |
| INIT_POP_2ST_02, INIT_POP_2ST_03 (3970685, 3970686) | 2 | 936 (4, 10) | 813 輝鱗人傭兵 | 20 | CNANGHO_BATTLETALK_12#110 | ref+text |
| INIT_POP_2ST_04, INIT_POP_2ST_05 (3970675, 4103658) | 2 | 941 (4, 10) | 818 輝鱗人傭兵 | 20 | CNANGHO_BATTLETALK_12#110 | ref+text |
| INIT_POP_LOOKOUT_01, INIT_POP_LOOKOUT_03, INIT_POP_LOOKOUT_04 (4167378, 4167390, 4167391) | group-L | 935 (4, 0) | 812 阿茶菲因的手下 | 14 | - | ref |
| INIT_POP_LOOKOUT_02 (4167379) | group-L | 940 (4, 0) | 817 阿茶菲因的手下 | 14 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (3970427, 9) | BNpcBase 938 (Battalion 0, ModelChara 0) | 吉姆托塔大甲士 (REF candidate BNpcName 815) | - |
| INIT_P_POP_1ST_02 (3970428, 9) | BNpcBase 939 (Battalion 0, ModelChara 0) | 卡・南戈二等甲兵 (REF candidate BNpcName 816) | - |
| INIT_ENPC_POP_01 (4103652, 8) | ENpc 1002702 | 阿特比爾姆 (ENpcResident 1002702 (MEASURED TC sheet via Level.Object)) | GHIMTHOTA_000_103#100, GHIMTHOTA_000_69#87 |

### QB25 - 65849 豪傑的試練與責任 (Lv 5) [2.0]
- territory: TerritoryType 262 (e0034, PlaceName 拉諾西亞低地, CFC 328, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 9, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/25.json` `sheet`).
- objective after the battle: None; resultSequence 10 (project file, client-sheet ToDo).
- quest native id ['ClsExc050_00313'] ; Sapphire layer groups {'QB_ClsExc050_000': 19} (REF) ; quest text sheet ['quest/003/ClsExc050_00313'].
- quest-text battle rows (MEASURED, text sheet): `BROENBHAR_BATTLETALK_11`#86 "我來助你們一臂之力！ 因為擔心而跟過來果然是對的！"; `BROENBHAR_BATTLETALK_21`#87 "呵，好像來了個相當結實的傢伙啊！"; `QIB_TODO001`#83 "打倒巨型陸蟹群"; `SOLKWYB_BATTLETALK_01`#84 "我會用治療魔法支援你！"; `SOLKWYB_BATTLETALK_02`#85 "〔…〕，不要離開我的身邊！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01, INIT_POP_1ST_02 (4107370, 4107372) | 1 | 714 (4, 148) | 825 蛻皮陸蟹 | 5 | - | ref |
| INIT_POP_1ST_03 (4107432) | 1 | 957 (4, 148) | 827 島嶼陸蟹 | 15 | - | ref |
| INIT_POP_2ST_01, INIT_POP_2ST_02, INIT_POP_2ST_03 (4107418, 4107419, 4107420) | 2 | 714 (4, 148) | 825 蛻皮陸蟹 | 5 | - | ref |
| INIT_POP_2ST_04 (4107433) | 2 | 957 (4, 148) | 827 島嶼陸蟹 | 15 | - | ref |
| INIT_POP_3ST_01, INIT_POP_3ST_02, INIT_POP_3ST_03 (4107421, 4107422, 4107423) | 3 | 714 (4, 148) | 825 蛻皮陸蟹 | 5 | - | ref |
| INIT_POP_3ST_04, INIT_POP_3ST_05 (4107434, 4107435) | 3 | 957 (4, 148) | 827 島嶼陸蟹 | 15 | - | ref |
| INIT_POP_4ST_01 .. INIT_POP_4ST_05 (5) (4107424..4107428) | 4 | 714 (4, 148) | 825 蛻皮陸蟹 | 5 | - | ref |
| INIT_POP_4ST_06, INIT_POP_4ST_07 (4107436, 4107437) | 4 | 957 (4, 148) | 827 島嶼陸蟹 | 15 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4107368, 9) | BNpcBase 713 (Battalion 0, ModelChara 0) | 祝福人 索爾克維布 (REF candidate BNpcName 824) | - |
| INIT_P_POP_2ST_01 (4107369, 9) | BNpcBase 715 (Battalion 0, ModelChara 0) | 碎岩斧 布倫巴爾 (REF candidate BNpcName 826) | - |

### QB26 - 65853 移動山脈庫加塔 (Lv 20) [2.0]
- territory: TerritoryType 263 (e0035, PlaceName 西拉諾西亞, CFC 329, bg `ffxiv/sea_s1/fld/s1f4/level/s1f4`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/26.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsExc200_00317'] ; Sapphire layer groups {'QB_ClsExc200_001': 17} (REF) ; quest text sheet ['quest/003/ClsExc200_00317'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO001`#97 "打倒群集黑豺"; `SOLKWYB_BATTLETALK_01`#98 "不要再磨蹭了，必須趕快救出小弟弟！"; `SOLKWYB_BATTLETALK_11`#99 "魔物很多，千萬別大意！"; `SOLKWYB_BATTLETALK_21`#100 "唔，小弟弟還在等著我們呢！"; `SOLKWYB_BATTLETALK_31`#101 "糟了，這傢伙居然有麻痺毒……大意了！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_PARALYSIS=17

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 .. INIT_POP_1ST_06 (6) (4125273..4125280) | 1 | 995 (4, 160) | 833 群集黑豺 | 18 | QIB_TODO001#97 | ref+text |
| INIT_POP_2ST_01, INIT_POP_2ST_02, INIT_POP_2ST_03, INIT_POP_2ST_04 (4125319, 4125320, 4125312, 4125316) | 2 | 995 (4, 160) | 833 群集黑豺 | 18 | QIB_TODO001#97 | ref+text |
| INIT_POP_2ST_05, INIT_POP_2ST_06 (4125321, 4125317) | 2 | 998 (4, 160) | 835 群集黑豺 | 19 | QIB_TODO001#97 | ref+text |
| INIT_POP_3ST_01, INIT_POP_3ST_02, INIT_POP_3ST_03, INIT_POP_3ST_04 (4125338, 4125340, 4125342, 4125343) | 3 | 998 (4, 160) | 835 群集黑豺 | 19 | QIB_TODO001#97 | ref+text |
| INIT_POP_3ST_05 (4125345) | 3 | 996 (4, 159) | 834 傷痕黑豺 | 21 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4125284, 9) | BNpcBase 997 (Battalion 0, ModelChara 0) | 祝福人 索爾克維布 (REF candidate BNpcName 824) | - |

### QB27 - 65854 突破阻隔 (Lv 25) [2.0]
- territory: TerritoryType 264 (e0036, PlaceName 拉諾西亞低地, CFC 330, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/27.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsExc250_00318'] ; Sapphire layer groups {'QB_ClsExc250_000': 24} (REF) ; quest text sheet ['quest/003/ClsExc250_00318'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO001`#76 "打倒莫拉比針鼴群"; `QIB_TODO002`#77 "打倒似曾相識的男人們"; `QIB_TODO003`#78 "打倒很像行會會長的男人"; `SOLKWYB_BATTLETALK_01`#79 "趕快打發掉這些傢伙們吧！"; `SOLKWYB_BATTLETALK_11`#80 "你們是在幹什麼啊？！"; `SOLKWYB_BATTLETALK_12`#81 "不管了，我們才不打算認輸呢！"; `SOLKWYB_BATTLETALK_21`#82 "這些傢伙真難纏！"; `SOLKWYB_BATTLETALK_31`#83 "居然還有？到底有多少人啊？" (+4 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 .. INIT_POP_1ST_06 (6) (4126546..4126551) | 1 | 1394 (4, 283) | 967 莫拉比針鼴 | 15 | QIB_TODO001#76 | ref+text |
| INIT_POP_2ST_01 .. INIT_POP_2ST_06 (6) (4126569..4126575) | 2 | 1000 (4, 0) | 838 強壯的襲擊者 | 23 | - | ref |
| INIT_POP_3ST_01, INIT_POP_3ST_02, INIT_POP_3ST_04, INIT_POP_3ST_05 (4126627, 4126628, 4126631, 4126632) | 3 | 1000 (4, 0) | 838 強壯的襲擊者 | 23 | - | ref |
| INIT_POP_3ST_03, INIT_POP_3ST_06 (4126629, 4126633) | 3 | 1001 (4, 0) | 839 神秘的襲擊者 | 24 | - | ref |
| INIT_POP_4ST_01, INIT_POP_4ST_02, INIT_POP_4ST_03, INIT_POP_4ST_04 (4126649, 4126655, 4126656, 4126657) | 4 | 1000 (4, 0) | 838 強壯的襲擊者 | 23 | - | ref |
| INIT_POP_4ST_05 (4126658) | 4 | 1002 (4, 0) | 1314 很眼熟的人 | 26 | - | ref |
| INIT_POP_5ST_01 (4126659) | 5 | 1003 (4, 0) | 837 很像行會會長的人 | 27 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4126558, 9) | BNpcBase 999 (Battalion 0, ModelChara 0) | 祝福人 索爾克維布 (REF candidate BNpcName 824) | - |
| INIT_ENPC_POP_01 (4097270, 8) | ENpc 1003278 | 很像行會會長的人 (ENpcResident 1003278 (MEASURED TC sheet via Level.Object)) | - |
| LOC_POS_ACTOR0 (4097270, 8) | ENpc 1003278 | 很像行會會長的人 (ENpcResident 1003278 (MEASURED TC sheet via Level.Object)) | - |

### QB28 - 65855 斬斷宿怨之日 (Lv 30) [2.0]
- territory: TerritoryType 265 (e0037, PlaceName 拉諾西亞低地, CFC 331, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/28.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsExc300_00319'] ; Sapphire layer groups {'QB_ClsExc300_001': 19} (REF) ; quest text sheet ['quest/003/ClsExc300_00319'].
- quest-text battle rows (MEASURED, text sheet): `BROENBHAR_BATTLETALK_01`#95 "這些黑豺就交給我吧！ 你專心對付庫加塔！"; `BROENBHAR_BATTLETALK_02`#100 "可惡，真是沒完沒了！ 〔…〕，盡快做個了結吧！"; `BROENBHAR_BATTLETALK_DEAD`#101 "〔…〕，接下來就拜託了……"; `QIB_TODO001`#93 "打倒庫加塔！"; `SOLKWYB_BATTLETALK_02`#94 "終於等來這一刻了！ 要加油啊，〔…〕！"; `SOLKWYB_BATTLETALK_03`#97 "這是……治療魔法的效果被降低了！"; `SOLKWYB_BATTLETALK_04`#98 "居然能使用這種能力！ 難怪受傷的人傷勢恢復緩慢！"; `SOLKWYB_BATTLETALK_05`#99 "糟了，治療魔法的效果跟不上了！" (+2 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS_01 (4127476) | boss | 994 (4, 138) | 906 庫加塔 | 31 | BROENBHAR_BATTLETALK_01#95, QIB_TODO001#93, BROENBHAR_000_100#86 | ref+text |
| INIT_POP_1ST_01 .. INIT_POP_1ST_06 (6) (4127477..4127482) | 1 | 1007 (4, 160) | 968 火紅黑豺 | 28 | - | ref |
| INIT_POP_2ST_01 .. INIT_POP_2ST_06 (6) (4127485..4127490) | 2 | 1007 (4, 160) | 968 火紅黑豺 | 28 | - | ref |
| INIT_POP_3ST_01 .. INIT_POP_3ST_06 (6) (4127491..4127496) | 3 | 1007 (4, 160) | 968 火紅黑豺 | 28 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4127474, 9) | BNpcBase 992 (Battalion 0, ModelChara 0) | 祝福人 索爾克維布 (REF candidate BNpcName 824) | - |
| INIT_P_POP_1ST_02 (4127475, 9) | BNpcBase 993 (Battalion 0, ModelChara 0) | 碎岩斧 布倫巴爾 (REF candidate BNpcName 826) | - |

### QB29 - 66005 背叛的代價 (Lv 9) [2.0]
- territory: TerritoryType 272 (e0039, PlaceName 中拉諾西亞, CFC 333, bg `ffxiv/sea_s1/fld/s1f1/level/s1f1`); LevelSync 13, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/29.json` `sheet`).
- objective after the battle: '和修太爾威爾恩對話'; resultSequence 5 (project file, client-sheet ToDo).
- quest native id ['SubSea057_00469'] ; Sapphire layer groups {'QB_SubSea057_001': 1} (REF) ; quest text sheet ['quest/004/SubSea057_00469'].
- BNPC_NAME params (MEASURED QuestBattle sheet): BNPC_NAME_01=750 '？？？？'.
- quest-text battle rows (MEASURED, text sheet): `MASKEDMAGUS_BATTLETALK_01`#82 "呵，還蠻厲害的嘛…… 不過，這招你能吃得消嗎！"; `MASKEDMAGUS_BATTLETALK_02`#83 "被沙塵噴射擊中了吧…… 在黑暗中盡情掙扎吧！"; `MASKEDMAGUS_BATTLETALK_03`#84 "什麼？！石人偶竟然處於劣勢！"; `QIB_TODO001`#81 "打倒泥土魔像"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SAND_BREATH=445, DEF_BLIND=15

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (4082418) | 1 | 549 (4, 84) | 30 泥土魔像 | 10 | QIB_TODO001#81 | ref+text |

### QB30 - 66094 鬥魂不再 (Lv 15) [2.0]
- territory: TerritoryType 258 (e0024, PlaceName 中薩納蘭, CFC 319, bg `ffxiv/wil_w1/fld/w1f2/level/w1f2`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/30.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsPgl150_00558'] ; Sapphire layer groups {'QBClsPgl150_001': 16} (REF) ; quest text sheet ['quest/005/ClsPgl150_00558'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_CHUCHUTO_BATTLETALK_01`#113 "〔…〕，讓我們同心協力，一起加油！"; `QIB_001_CHUCHUTO_BATTLETALK_02`#114 "只要有師父傳授的格鬥術的話，這種水準的敵人不值一提！"; `QIB_001_CHUCHUTO_BATTLETALK_03`#115 "〔…〕！那邊的星點栗鼠就交給你了！"; `QIB_001_CHUCHUTO_BATTLETALK_04`#116 "注意不要被超壓斧捲進去！"; `QIB_001_CHUCHUTO_BATTLETALK_05`#117 "〔…〕！鉗蠍幫的格鬥士很厲害，退後！"; `QIB_001_RURUKUTA_BATTLETALK_01`#118 "嘁，真沒用，暫時撤退……"; `QIB_001_TODO_1`#112 "打倒鉗蠍幫的盜賊們！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01A_01 .. INIT_POP_01A_05 (5) (4081077..4081081) | 1 | 692 (4, 0) | 1305 鉗蠍幫貞潔術士 | 20 | - | ref |
| INIT_POP_02A_01, INIT_POP_02A_02 (4081099, 4081100) | 2 | 692 (4, 0) | 1305 鉗蠍幫貞潔術士 | 20 | - | ref |
| INIT_POP_02C_02, INIT_POP_02C_01 (4081102, 4081103) | 2 | 691 (4, 0) | 932 鉗蠍幫忍耐術士 | 17 | - | ref |
| INIT_POP_02B_02, INIT_POP_02B_01 (4081104, 4081105) | 2 | 690 (4, 26) | 262 星點栗鼠 | 15 | QIB_001_CHUCHUTO_BATTLETALK_03#115, HAMON_000_111#94, RURUKUTA_000_106#90 | ref+text |
| INIT_POP_03C_01, INIT_POP_03C_02, INIT_POP_03C_03, INIT_POP_03C_04 (4081113, 4081114, 4081115, 4081116) | 3 | 691 (4, 0) | 932 鉗蠍幫忍耐術士 | 17 | - | ref |
| INIT_POP_03D_01 (4081117) | 3 | 693 (4, 0) | 1305 鉗蠍幫貞潔術士 | 16 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4081071, 9) | BNpcBase 694 (Battalion 0, ModelChara 0) | 光明星 秋秋拓 (REF candidate BNpcName 823) | - |
| INIT_ENPC_POP_01 (4107478, 8) | ENpc 1004988 | 哈蒙 (ENpcResident 1004988 (MEASURED TC sheet via Level.Object)) | HAMON_000_101#86, HAMON_000_108#91 |
| INIT_ENPC_POP_02 (4107479, 8) | ENpc 1004989 | 魯魯庫塔 (ENpcResident 1004989 (MEASURED TC sheet via Level.Object)) | CHUCHUTO_000_93#79, HAMON_000_97#82 |

### QB31 - 66098 點燃鬥魂 (Lv 20) [2.0]
- territory: TerritoryType 259 (e0025, PlaceName 烏爾達哈現世回廊, CFC 320, bg `ffxiv/wil_w1/twn/w1t1/level/w1t1`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/31.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsPgl200_00562'] ; Sapphire layer groups {'QB_CLSPGL_200': 3} (REF) ; quest text sheet ['quest/005/ClsPgl200_00562'].
- quest-text battle rows (MEASURED, text sheet): `QIB_CHUCHUTO2_BATTLETALK_HP50`#93 "師父……啊，我都看不下去了……"; `QIB_CHUCHUTO3_BATTLETALK_5CEC`#97 "師、師父……還要繼續嗎？！"; `QIB_HAMON1_BATTLETALK_5CEC`#87 "呼呼呼！看招！"; `QIB_HAMON1_BATTLETALK_8CEC`#88 "將拳聖哈蒙的拳路，牢牢記在心中吧！"; `QIB_HAMON1_BATTLETALK_HP0`#89 "咳！對老人出招，你也不手下留情一些啊……"; `QIB_HAMON2_BATTLETALK_11CEC`#92 "看招看招！拳聖哈蒙無人能擋！"; `QIB_HAMON2_BATTLETALK_5CEC`#90 "跟、跟我預想的一樣！我想起出拳的手感了！"; `QIB_HAMON2_BATTLETALK_8CEC`#91 "下一招我就要使出全力了！做好準備吧！" (+8 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (4074121) | 1 | 695 (4, 0) | 751 拳聖 哈蒙 | 1 | - | ref |
| INIT_POP_02 (4074122) | 2 | 696 (4, 0) | 751 拳聖 哈蒙 | 4 | - | ref |
| INIT_POP_03 (4074123) | 3 | 697 (4, 0) | 751 拳聖 哈蒙 | 8 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_POP_01 (4074347, 8) | ENpc 1004438 | 秋秋拓 (ENpcResident 1004438 (MEASURED TC sheet via Level.Object)) | HAMON_000_1#48, HAMON_000_47#76 |

### QB32 - 66102 烈火光明星，馳騁奔流星 (Lv 25) [2.0]
- territory: TerritoryType 260 (e0026, PlaceName 南薩納蘭, CFC 321, bg `ffxiv/wil_w1/fld/w1f4/level/w1f4`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/32.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsPgl250_00566'] ; Sapphire layer groups {'QB_QST_PGL250': 8} (REF) ; quest text sheet ['quest/005/ClsPgl250_00566'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_CHUCHUTO_BATTLETALK_01`#87 "我才不呢！我來保護〔…〕！"; `QIB_001_CHUCHUTO_BATTLETALK_02`#89 "〔…〕！當心嗜血獵狗！ 先解決掉它們比較好！"; `QIB_001_CHUCHUTO_BATTLETALK_03`#91 "芭絲特？！你都帶了些什麼來啊！"; `QIB_001_CHUCHUTO_BATTLETALK_04`#92 "〔…〕，那傢伙的混沌之眼會剝奪活力！ 注意不要直視它的眼睛！"; `QIB_001_CHUCHUTO_BATTLETALK_05`#93 "魯魯庫塔……你長本事了啊……"; `QIB_001_CHUCHUTO_BATTLETALK_06`#94 "對不起，〔…〕……我沒保護住……"; `QIB_001_RURUKUTA_BATTLETALK_01`#86 "秋秋拓，你躲開！我要殺了〔…〕！"; `QIB_001_RURUKUTA_BATTLETALK_02`#88 "嗜血獵狗們啊……去咬死〔…〕！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_WHISTLE=983

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4082299) | boss | 698 (4, 0) | 828 奔流星 魯魯庫塔 | 40 | - | ref |
| INIT_POP_01A_01, INIT_POP_01A_02 (4082315, 4082316) | 1 | 700 (4, 159) | 829 鉗蠍幫嗜血獵狗 | 23 | - | ref |
| INIT_POP_01A_03 (4082317) | 1 | 716 (4, 26) | 262 星點栗鼠 | 23 | - | ref |
| INIT_POP_02A_01, INIT_POP_02A_02 (4082311, 4082312) | 2 | 700 (4, 159) | 829 鉗蠍幫嗜血獵狗 | 23 | - | ref |
| INIT_POP_02B_01 (4082314) | 2 | 701 (4, 159) | 830 鉗蠍幫戰犬 | 24 | - | ref |
| INIT_POP_03C_01 (4082323) | 3 | 702 (4, 69) | 831 芭絲特 | 25 | QIB_001_CHUCHUTO_BATTLETALK_03#91, QIB_001_RURUKUTA_BATTLETALK_03#90 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4082301, 9) | BNpcBase 699 (Battalion 0, ModelChara 0) | 光明星 秋秋拓 (REF candidate BNpcName 823) | - |

### QB33 - 66103 拳聖 (Lv 30) [2.0]
- territory: TerritoryType 261 (e0027, PlaceName 南薩納蘭, CFC 322, bg `ffxiv/wil_w1/fld/w1f4/level/w1f4`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/33.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsPgl300_00567'] ; Sapphire layer groups {'QBClsPgl300_001': 3} (REF) ; quest text sheet ['quest/005/ClsPgl300_00567'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_HAMON1_5CEC`#106 "快來狠狠打我！"; `QIB_001_HAMON1_8CEC`#107 "不要顧及那麼多！狠狠用崩拳打我！"; `QIB_001_HAMON1_ACT_OK1`#108 "啊！真疼啊！不要停！再來！"; `QIB_001_HAMON1_ACT_OK2`#109 "就是它！這種疼痛，我要想起什麼來了！"; `QIB_001_HAMON1_ACT_OK3`#110 "這個感覺……這種鬥魂！就是它！"; `QIB_001_HAMON2_5CEC`#111 "哈哈哈！我還可以成長呢！"; `QIB_001_HAMON2_8CEC`#112 "這次是訓練！下回我就要贏了！"; `QIB_001_HAMON2_HP0`#114 "好疼……下次……下次我就會贏了！" (+19 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (4075236) | 1 | 879 (4, 0) | 751 拳聖 哈蒙 | 20 | - | ref |
| INIT_POP_02 (4075238) | 2 | 880 (4, 0) | 751 拳聖 哈蒙 | 25 | - | ref |
| INIT_POP_03 (4075239) | 3 | 881 (4, 0) | 751 拳聖 哈蒙 | 30 | - | ref |

### QB34 - 66103 拳聖 (Lv 30) [2.0]
- territory: TerritoryType 251 (e0028, PlaceName 烏爾達哈現世回廊, CFC 323, bg `ffxiv/wil_w1/twn/w1t1/level/w1t1`); LevelSync 34, TimeLimit 30, QuestBattleScene 2 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/34.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsPgl300_00567'] ; Sapphire layer groups {'QB_CLSPGL_300_02': 17} (REF) ; quest text sheet ['quest/005/ClsPgl300_00567'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_HAMON1_5CEC`#106 "快來狠狠打我！"; `QIB_001_HAMON1_8CEC`#107 "不要顧及那麼多！狠狠用崩拳打我！"; `QIB_001_HAMON1_ACT_OK1`#108 "啊！真疼啊！不要停！再來！"; `QIB_001_HAMON1_ACT_OK2`#109 "就是它！這種疼痛，我要想起什麼來了！"; `QIB_001_HAMON1_ACT_OK3`#110 "這個感覺……這種鬥魂！就是它！"; `QIB_001_HAMON2_5CEC`#111 "哈哈哈！我還可以成長呢！"; `QIB_001_HAMON2_8CEC`#112 "這次是訓練！下回我就要贏了！"; `QIB_001_HAMON2_HP0`#114 "好疼……下次……下次我就會贏了！" (+19 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_EXC_PBAE=1003

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4082372) | boss | 706 (5, 0) | 907 大戰斧 維格法爾 | 31 | - | ref |
| INIT_POP_01A_01 (4082379) | 1 | 707 (4, 0) | 756 鉗蠍幫節欲術士 | 30 | - | ref |
| INIT_POP_01B_01 (4082380) | 1 | 708 (4, 0) | 932 鉗蠍幫忍耐術士 | 30 | - | ref |
| INIT_POP_01C_01, INIT_POP_01C_02, INIT_POP_01C_03 (4082383, 4082384, 4082385) | 1 | 709 (4, 0) | 1306 鉗蠍幫勤奮術士 | 28 | - | ref |
| INIT_POP_01D_01, INIT_POP_01D_02, INIT_POP_01D_03 (4082392, 4082393, 4082394) | 1 | 710 (4, 0) | 932 鉗蠍幫忍耐術士 | 31 | - | ref |
| INIT_POP_02C_01, INIT_POP_02C_02 (4082402, 4082403) | 2 | 709 (4, 0) | 1306 鉗蠍幫勤奮術士 | 28 | - | ref |
| INIT_POP_02D_01, INIT_POP_02D_02 (4082399, 4082400) | 2 | 710 (4, 0) | 932 鉗蠍幫忍耐術士 | 31 | - | ref |
| INIT_POP_02E_01 (4082401) | 2 | 711 (4, 0) | 757 鉗蠍幫慈悲術士 | 30 | - | ref |
| INIT_POP_02F_01 (4082404) | 2 | 712 (4, 0) | 1307 鉗蠍幫謙恭術士 | 30 | - | ref |
| INIT_POP_04A_01 (4163992) | 4 | 707 (4, 0) | 756 鉗蠍幫節欲術士 | 30 | - | ref |
| INIT_POP_04B_01 (4163993) | 4 | 708 (4, 0) | 932 鉗蠍幫忍耐術士 | 30 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4082369, 9) | BNpcBase 703 (Battalion 0, ModelChara 0) | 光明星 秋秋拓 (REF candidate BNpcName 823) | - |
| INIT_P_POP_02 (4082370, 9) | BNpcBase 704 (Battalion 0, ModelChara 0) | 奔流星 魯魯庫塔 (REF candidate BNpcName 828) | - |
| INIT_P_POP_03 (4082371, 9) | BNpcBase 705 (Battalion 0, ModelChara 0) | 拳聖 哈蒙 (REF candidate BNpcName 751) | - |

### QB35 - 66079 海詞石窟的潛伏者 (Lv 5) [2.0]
- territory: TerritoryType 252 (e0038, PlaceName 中拉諾西亞, CFC 332, bg `ffxiv/sea_s1/fld/s1f1/level/s1f1`); LevelSync 9, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/35.json` `sheet`).
- objective after the battle: '將用舊的匕首交給修太爾威爾恩'; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ManSea005_00543'] ; Sapphire layer groups {'QB_ManSea005_001': 7} (REF) ; quest text sheet ['quest/005/ManSea005_00543'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO001`#81 "打倒狂暴的苔背古卜！"; `YSHTOLA_BATTLETALK_01`#82 "這隻古卜有些奇怪……小心！"; `YSHTOLA_BATTLETALK_02`#83 "小心！乙太的紊亂吸引魔物過來了！"; `YSHTOLA_BATTLETALK_03`#84 "集中注意力戰鬥！我來幫你療傷！"; `YSHTOLA_BATTLETALK_04`#85 "竟然還有增援！？不快點解決就麻煩了……"; `YSHTOLA_BATTLETALK_06`#86 "它變弱了。還差一點，加油！"; `YSHTOLA_BATTLETALK_07`#87 "你沒事吧！？"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4083604) | boss | 902 (4, 198) | 941 狂暴的苔背古卜 | 12 | QIB_TODO001#81 | ref+text |
| INIT_POP_01_01, INIT_POP_01_02 (4083606, 4083607) | 1 | 905 (4, 264) | 404 妖魂 | 5 | - | ref |
| INIT_POP_02_01, INIT_POP_02_02 (4083608, 4083609) | 2 | 903 (4, 198) | 940 狂暴的古卜 | 6 | - | ref |
| INIT_POP_02_03, INIT_POP_02_04 (4083610, 4083611) | 2 | 905 (4, 264) | 404 妖魂 | 5 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4083622, 9) | BNpcBase 904 (Battalion 0, ModelChara 0) | 神秘的幻術士 (REF candidate BNpcName 1374) | 000030_YSHTOLA#66, 000040_YSHTOLA#67 |

### QB36 - 66080 雨燕塔殖民地的黑暗 (Lv 14) [2.0]
- territory: TerritoryType 280 (e0040, PlaceName 西拉諾西亞, CFC 334, bg `ffxiv/sea_s1/fld/s1f4/level/s1f4`); LevelSync 18, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/36.json` `sheet`).
- objective after the battle: '和珊瑚塔的雷納對話'; resultSequence 3 (project file, client-sheet ToDo).
- quest native id ['ManSea007_00544'] ; Sapphire layer groups {'QB_ManSea007_001': 26} (REF) ; quest text sheet ['quest/005/ManSea007_00544'].
- quest-text battle rows (MEASURED, text sheet): `QIB_BOSS_01`#148 "老耍小聰明！ 既然如此，那就輪到天使秘術出場了！"; `QIB_BOSS_02`#149 "出來吧，棲身於深淵的異形之物！ 聽從我的命令，將他們擊垮！"; `QIB_GLAZRAEL_01`#145 "上啊！ 冒險者，請先收拾小兵！"; `QIB_GLAZRAEL_BOSS_HP25_REACT`#154 "還差一點了！全員鼓起士氣！"; `QIB_GLAZRAEL_DEAD`#151 "雷、雷納隊長……"; `QIB_MASKEDMAGUS_01`#158 "嘖……有人來搗亂了嗎…… 不要緊，我送你們一起去黃泉！"; `QIB_MASKEDMAGUS_HP40`#161 "你的力量究竟是……"; `QIB_MASKEDMAGUS_HP60`#159 "竟然有如此力量……" (+12 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_SUMMON=867, DEF_ACTION_DOKUBARI=619, DEF_POISON=18, DEF_WEATHER_BOSS=19, DEF_WEATHER_RETURN=2

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_BOSS (4102991) | boss | 906 (4, 0) | 1373 溺水鬼 貝恩利斯 | 20 | - | ref |
| INIT_POP_1ST_ARC_01_01, INIT_POP_1ST_ARC_01_02, INIT_POP_1ST_ARC_01_03 (4102992, 4102993, 4102994) | 1 | 907 (4, 0) | 978 海蛇弓術士 | 15 | - | ref |
| INIT_POP_1ST_PGL_01_04, INIT_POP_1ST_PGL_01_05, INIT_POP_1ST_PGL_01_06 (4102999, 4103000, 4103001) | 1 | 908 (4, 0) | 977 海蛇格鬥士 | 14 | - | ref |
| INIT_POP_1ST_CNJ_02_01 (4103170) | 1 | 914 (4, 0) | 975 海蛇占卜師 | 15 | - | ref |
| INIT_POP_1ST_THM_02_02 (4103171) | 1 | 915 (4, 0) | 976 海蛇妖術士 | 15 | - | ref |
| INIT_POP_1ST_ARC_02_03, INIT_POP_1ST_ARC_02_04 (4103160, 4103161) | 1 | 907 (4, 0) | 978 海蛇弓術士 | 15 | - | ref |
| INIT_POP_1ST_PGL_02_05, INIT_POP_1ST_PGL_02_06 (4103168, 4103169) | 1 | 908 (4, 0) | 977 海蛇格鬥士 | 14 | - | ref |
| INIT_POP_1ST_MON_03_01 (4103180) | 1 | 916 (4, 363) | 945 布蘭伽 | 15 | - | ref |
| INIT_POP_2ND_01 (4103186) | 2 | 917 (4, 216) | 980 小石像鬼 | 16 | - | ref |
| INIT_POP_2ND_02 (4103187) | 2 | 918 (4, 0) | 617 假面魔道士 | 16 | QIB_TODO002#155, SEQ_03#3 | ref+text |
| INIT_NOTAR_P_POP_1ST_01, INIT_NOTAR_P_POP_1ST_02 (4103313, 4103316) | None | 1247 (0, 0) | 0  | 0 | - | ref-name0 helper? battalion 0? |
| INIT_NOTAR_P_POP_1ST_03 (4103321) | None | 1248 (0, 0) | 0  | 0 | - | ref-name0 helper? battalion 0? |
| INIT_NOTAR_P_POP_1ST_04, INIT_NOTAR_P_POP_1ST_05 (4103323, 4103325) | None | 1249 (0, 0) | 0  | 0 | - | ref-name0 helper? battalion 0? |
| INIT_NOTAR_POP_1ST_01, INIT_NOTAR_POP_1ST_02 (4103314, 4103317) | None | 1078 (4, 0) | 0  | 0 | - | ref-name0 helper? |
| INIT_NOTAR_POP_1ST_03, INIT_NOTAR_POP_1ST_05 (4103322, 4103327) | None | 1079 (4, 0) | 0  | 0 | - | ref-name0 helper? |
| INIT_NOTAR_POP_1ST_04 (4103324) | None | 1080 (4, 0) | 0  | 0 | - | ref-name0 helper? |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4102995, 9) | BNpcBase 910 (Battalion 0, ModelChara 0) | 利斯弗洛陸士長 (REF candidate BNpcName 982) | - |
| INIT_P_POP_1ST_02 (4102998, 9) | BNpcBase 909 (Battalion 0, ModelChara 0) | 海潮風 格拉斯雷爾 (REF candidate BNpcName 836) | - |
| INIT_P_POP_1ST_03 (4103009, 9) | BNpcBase 911 (Battalion 0, ModelChara 0) | 黃衫隊陸戰兵 (REF candidate BNpcName 981) | YELLOWJACKETS_000_58#92 |
| INIT_P_POP_1ST_04 (4103010, 9) | BNpcBase 912 (Battalion 0, ModelChara 0) | 黃衫隊陸戰兵 (REF candidate BNpcName 981) | YELLOWJACKETS_000_58#92 |
| INIT_P_POP_2ND_01 (4103188, 9) | BNpcBase 913 (Battalion 0, ModelChara 0) | 雅・修朵拉 (REF candidate BNpcName 729) | REYNER_000_110#124, RYSSFLOH_000_91#111 |

### QB37 - 66086 大霸王樹下 (Lv 4) [2.0]
- territory: TerritoryType 270 (e0041, PlaceName 中薩納蘭, CFC 335, bg `ffxiv/wil_w1/fld/w1f2/level/w1f2`); LevelSync 8, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/37.json` `sheet`).
- objective after the battle: '和帕帕夏恩對話'; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ManWil005_00550'] ; Sapphire layer groups {'QB_ManWil005_001': 7} (REF) ; quest text sheet ['quest/005/ManWil005_00550'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO001`#113 "打倒布蘭伽！"; `THANCRED_BATTLETALK_PLAYER_ALMOST_DOWN`#120 "喂，你沒事吧？！"; `THANCRED_BATTLETALK_SQ_01_01`#114 "莉莉菈小姐退到安全地方了。 好啦，趕快收拾這些傢伙吧！"; `THANCRED_BATTLETALK_SQ_02_01`#115 "嘁……竟然還有！"; `THANCRED_BATTLETALK_SQ_02_02`#116 "我去收拾那個大傢伙！那邊小個的就交給你了！"; `THANCRED_BATTLETALK_SQ_02_03`#117 "我要用療傷恢復你的體力，不要離我太遠！"; `THANCRED_BATTLETALK_SQ_03_01`#118 "真是的，竟然還有增援…… 總覺得想用談話解決了啊。"; `THANCRED_BATTLETALK_SQ_HP15`#119 "這傢伙變弱了。 還差一點，繼續進攻！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4077147) | boss | 933 (4, 363) | 945 布蘭伽 | 12 | QIB_TODO001#113 | ref+text |
| INIT_POP_01_01, INIT_POP_01_02 (4077151, 4077152) | 1 | 885 (4, 363) | 942 布蘭伽的隨從 | 4 | - | ref |
| INIT_POP_02_01, INIT_POP_02_02, INIT_POP_02_03, INIT_POP_02_04 (4077427, 4077428, 4077429, 4077430) | 2 | 885 (4, 363) | 942 布蘭伽的隨從 | 4 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4077150, 9) | BNpcBase 883 (Battalion 0, ModelChara 0) | 帥氣的男子 (REF candidate BNpcName 1377) | 000030_THANCRED#62, 000040_THANCRED#63 |

### QB38 - 66087 至寶的暗影 (Lv 14) [2.0]
- territory: TerritoryType 271 (e0042, PlaceName 中薩納蘭, CFC 336, bg `ffxiv/wil_w1/fld/w1f2/level/w1f2`); LevelSync 18, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/38.json` `sheet`).
- objective after the battle: '向銀胄團總長室的帕帕夏恩報告'; resultSequence 3 (project file, client-sheet ToDo).
- quest native id ['ManWil007_00551'] ; Sapphire layer groups {'QB_ManWil007_01': 34} (REF) ; quest text sheet ['quest/005/ManWil007_00551'].
- quest-text battle rows (MEASURED, text sheet): `QIB_GARIBALD_BATTLETALK_01`#157 "我小看了銀胄團的實力嗎…… 那就用天使秘術讓你們葬身於此！"; `QIB_GARIBALD_BATTLETALK_03`#158 "出來吧，棲身於深淵的異形之物！ 聽從我的命令，將他們擊垮！"; `QIB_GARIBALD_BATTLETALK_BALLOON_01`#153 "少自以為是了！"; `QIB_GARIBALD_BATTLETALK_BALLOON_02`#154 "向王家諂媚的弱者！"; `QIB_MASKEDMAGUS_BATTLETALK_001`#165 "去死吧……擁有污穢之力的人！"; `QIB_MASKEDMAGUS_BATTLETALK_01`#167 "嘖……有人來搗亂了嗎…… 不要緊，我送你們一起去黃泉！"; `QIB_MASKEDMAGUS_BATTLETALK_HP40`#170 "你的力量究竟是……"; `QIB_MASKEDMAGUS_BATTLETALK_HP60`#168 "竟然有如此力量……" (+16 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_SUMMON=867, DEF_WEATHER_RETURN=2, DEF_POISON=18, DEF_WEATHER_BOSS=19

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_BOSS (4087437) | boss | 891 (4, 0) | 949 墮落者 加里巴爾德 | 20 | - | ref |
| INIT_POP_1ST_ARC_01_01, INIT_POP_1ST_ARC_01_02, INIT_POP_1ST_ARC_01_03 (4087440, 4087443, 4087445) | 1 | 892 (4, 0) | 974 不法之徒弓術士 | 15 | - | ref |
| INIT_POP_1ST_PGL_01_04, INIT_POP_1ST_PGL_01_05, INIT_POP_1ST_PGL_01_06 (4087449, 4087451, 4087452) | 1 | 893 (4, 0) | 973 不法之徒格鬥士 | 14 | - | ref |
| INIT_POP_1ST_CNJ_02_01 (4087493) | 1 | 896 (4, 0) | 972 不法之徒幻術士 | 15 | - | ref |
| INIT_POP_1ST_THM_02_02 (4087494) | 1 | 897 (4, 0) | 971 不法之徒咒術士 | 15 | - | ref |
| INIT_POP_1ST_ARC_02_03, INIT_POP_1ST_ARC_02_04 (4087498, 4087499) | 1 | 892 (4, 0) | 974 不法之徒弓術士 | 15 | - | ref |
| INIT_POP_1ST_PGL_02_05, INIT_POP_1ST_PGL_02_06 (4087502, 4087504) | 1 | 893 (4, 0) | 973 不法之徒格鬥士 | 14 | - | ref |
| INIT_POP_1ST_MON_03_01 (4087563) | 1 | 898 (4, 363) | 945 布蘭伽 | 15 | - | ref |
| INIT_POP_2ND_01 (4087572) | 2 | 899 (4, 216) | 980 小石像鬼 | 16 | - | ref |
| INIT_POP_2ND_02 (4087573) | 2 | 900 (4, 0) | 617 假面魔道士 | 16 | QIB_TODO002#164 | ref+text |
| INIT_NOTAR_P_POP_1ST_01, INIT_NOTAR_P_POP_1ST_03, INIT_NOTAR_P_POP_1ST_05, INIT_NOTAR_P_POP_1ST_07 (4089037, 4089039, 4089041, 4089044) | None | 1077 (0, 0) | 0  | 0 | - | ref-name0 helper? battalion 0? |
| INIT_NOTAR_P_POP_1ST_02 .. INIT_NOTAR_P_POP_1ST_09 (5) (4089038..4089046) | None | 1256 (0, 0) | 0  | 0 | - | ref-name0 helper? battalion 0? |
| INIT_NOTAR_POP_1ST_01, INIT_NOTAR_POP_1ST_07 (4089052, 4089048) | None | 1252 (4, 0) | 0  | 0 | - | ref-name0 helper? |
| INIT_NOTAR_POP_1ST_02, INIT_NOTAR_POP_1ST_03, INIT_NOTAR_POP_1ST_09 (4089055, 4089053, 4089047) | None | 1251 (4, 0) | 0  | 0 | - | ref-name0 helper? |
| INIT_NOTAR_POP_1ST_04, INIT_NOTAR_POP_1ST_05 (4089054, 4089050) | None | 1254 (4, 0) | 0  | 0 | - | ref-name0 helper? |
| INIT_NOTAR_POP_1ST_06 (4089051) | None | 1250 (4, 0) | 0  | 0 | - | ref-name0 helper? |
| INIT_NOTAR_POP_1ST_08 (4089049) | None | 1253 (4, 0) | 0  | 0 | - | ref-name0 helper? |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (4087433, 9) | BNpcBase 888 (Battalion 0, ModelChara 0) | 老騎士帕帕夏恩 (REF candidate BNpcName 935) | - |
| INIT_P_POP_1ST_02 (4087434, 9) | BNpcBase 887 (Battalion 0, ModelChara 0) | 近衛騎士歐文 (REF candidate BNpcName 936) | - |
| INIT_P_POP_1ST_03 (4087459, 9) | BNpcBase 894 (Battalion 0, ModelChara 0) | 銀胄團近衛騎士 (REF candidate BNpcName 970) | - |
| INIT_P_POP_1ST_04 (4087460, 9) | BNpcBase 895 (Battalion 0, ModelChara 0) | 銀胄團近衛騎士 (REF candidate BNpcName 970) | - |
| INIT_P_POP_2ND_01 (4087577, 9) | BNpcBase 889 (Battalion 0, ModelChara 0) | 桑克瑞德 (REF candidate BNpcName 713) | SEQ_04#4 |

### QB39 - 65872 銅刃之中的正義 (Lv 14) [2.0]
- territory: TerritoryType 273 (e0043, PlaceName 西薩納蘭, CFC 337, bg `ffxiv/wil_w1/fld/w1f1/level/w1f1`); LevelSync 18, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/39.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['SubWil088_00336'] ; Sapphire layer groups {'QB_SUBWIL088_001': 4} (REF) ; quest text sheet ['quest/003/SubWil088_00336'].
- quest-text battle rows (MEASURED, text sheet): `BALDWIN_BATTLETALK_SEQ1`#102 "將你們殺掉，抹消證據！"; `BALDWIN_BATTLETALK_SEQ2`#104 "嘁，你們還蠻厲害的啊！"; `BALDWIN_BATTLETALK_SEQ3`#105 "讓你們見識見識銅刃團聯隊長的實力！"; `FUFULUPA_BATTLETALK_SEQ1`#103 "波德溫聯隊長！不可原諒！"; `FUFULUPA_BATTLETALK_SEQ3`#106 "冒險者閣下，留心那傢伙的強突！ 要是被刺中的話，會造成致命傷的！"; `FUFURUPA_BATTLETALK_HP0`#101 "就算我輸了，正義也不會輸……"; `QIB_TODO_001`#100 "打倒波德溫和盜賊們！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_WS_CRITICAL_LANCER=477

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (4093955) | 1 | 954 (4, 0) | 1381 星碼槍 波德溫 | 15 | - | ref |
| INIT_POP_02 (4093957) | 2 | 955 (4, 0) | 1380 屈伊伯龍男爵四世 | 15 | ENEMY_032#73 | ref+text |
| INIT_POP_03, INIT_POP_04 (4093961, 4093962) | 3,4 | 956 (4, 0) | 1277 銅刃團衛兵 | 14 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4093947, 9) | BNpcBase 953 (Battalion 0, ModelChara 0) | 正直者 弗弗魯帕 (REF candidate BNpcName 1378) | - |
| ACTORn x5 (QuestBattle params, MEASURED) | ENpc ids | 1002058 弗弗魯帕, 1004350 波德溫, 1001605 利奧弗里克, 1006164 屈伊伯龍男爵四世, 1003810 奧利弗 | scene actors, not allies (INFERRED) |

### QB40 - 65886 狂猛之危 (Lv 15) [2.0]
- territory: TerritoryType 266 (e0029, PlaceName 東薩納蘭, CFC 324, bg `ffxiv/wil_w1/fld/w1f3/level/w1f3`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/40.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsThm150_00350'] ; Sapphire layer groups {'QB_CLSTHM150_001': 9} (REF) ; quest text sheet ['quest/003/ClsThm150_00350'].
- quest-text battle rows (MEASURED, text sheet): `COCOBUSI_BATTLETALK_01`#103 "即、即使用不了魔法……我也可以戰鬥！"; `COCOBUSI_BATTLETALK_02`#104 "你還好吧？！用我的藥幫你治療吧！"; `QIB_TODO_001`#101 "使用催眠侵入敵陣，破壞茉門之壺！"; `QIB_TODO_002`#102 "打倒鉗蠍幫的盜賊！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01, INIT_POP_02, INIT_POP_03, INIT_POP_04 (4033627, 4033629, 4033631, 4169221) | 1,2,3,4 | 672 (4, 0) | 1306 鉗蠍幫勤奮術士 | 15 | - | ref |
| INIT_POP_07 (4033691) | 7 | 674 (4, 0) | 756 鉗蠍幫節欲術士 | 15 | - | ref |
| INIT_POP_08 (4033692) | 8 | 675 (4, 0) | 757 鉗蠍幫慈悲術士 | 15 | - | ref |
| INIT_POP_ENEMY_F01, INIT_POP_ENEMY_F02, INIT_POP_ENEMY_F03 (4089803, 4089804, 4089805) | group-F | 959 (4, 0) | 1306 鉗蠍幫勤奮術士 | 15 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4033688, 9) | BNpcBase 673 (Battalion 0, ModelChara 0) | 發怒的可可布希 (REF candidate BNpcName 758) | - |
| ACTORn x3 (QuestBattle params, MEASURED) | ENpc ids | 1001713 可可布希, 1002325 鉗蠍幫節欲術士, 1002326  | scene actors, not allies (INFERRED) |

### QB41 - 65887 圍困之危 (Lv 20) [2.0]
- territory: TerritoryType 267 (e0030, PlaceName 西薩納蘭, CFC 325, bg `ffxiv/wil_w1/fld/w1f1/level/w1f1`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/41.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsThm200_00351'] ; Sapphire layer groups {'QB_CLSTHM200_001': 3} (REF) ; quest text sheet ['quest/003/ClsThm200_00351'].
- quest-text battle rows (MEASURED, text sheet): `FRIEND_BATTLETALK_01`#96 "嘿嘿！犯人現身了啊！"; `FRIEND_BATTLETALK_02`#97 "我來吸引敵人！你使用攻擊魔法打倒它們！"; `FRIEND_BATTLETALK_03`#98 "嘖，使用的魔法比普通的小頑童要厲害！ 不要靠太近了！"; `FRIEND_BATTLETALK_04`#99 "呃！一下3隻不好對付啊。 你將大的那隻催眠了！然後從小個的開始解決！"; `FRIEND_BATTLETALK_05`#100 "好的！完成任務了！辛苦了！ 那我領完報酬就回去了！"; `QIB_TODO_001`#95 "打倒吸魂小頑童！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_BLLIZARA=146

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4031432) | boss | 676 (4, 63) | 765 吸魂小頑童 | 21 | QIB_TODO_001#95 | ref+text |
| INIT_POP_ENEMY_A_01, INIT_POP_ENEMY_A_02 (4031434, 4031747) | group-A | 677 (4, 63) | 766 平凡小頑童 | 19 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_FRIEND (4031433, 9) | BNpcBase 678 (Battalion 0, ModelChara 0) | 強壯的劍術士 (REF candidate BNpcName 767) | SEQ_06#6 |

### QB42 - 65888 射向深淵的光 (Lv 25) [2.0]
- territory: TerritoryType 268 (e0031, PlaceName 東薩納蘭, CFC 326, bg `ffxiv/wil_w1/fld/w1f3/level/w1f3`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/42.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsThm250_00352'] ; Sapphire layer groups {'QB_CLSTHM250_001': 7} (REF) ; quest text sheet ['quest/003/ClsThm250_00352'].
- quest-text battle rows (MEASURED, text sheet): `COCOBANI_BATTLETALK_04`#112 "〔…〕！別、別太為難自己了啊！"; `COCOBEZI_BATTLETALK_07`#115 "沾上虛無遺恨的寂靜液後，魔法將會被封印。 不盡快將其解決的話，你將在沉默中滅亡！"; `COCOBOHA_BATTLETALK_10`#118 "……加、加油！〔…〕！ 冷靜觀察敵人的動作，便可避開對方的電擊！"; `COCOBUKI_BATTLETALK_01`#109 "嘿嘿嘿……已經不能反悔了哦……"; `COCOBUKI_BATTLETALK_02`#110 "虛降現世，暗翼亂舞！ 吮吸鮮血吧！虛無先鋒！"; `COCOBUKI_BATTLETALK_05`#113 "隱藏篇章的試煉不僅如此…… 接下來要呼喚新的危機了……"; `COCOBUKI_BATTLETALK_06`#114 "虛降現世，絞織深淵的污濁！ 腐化一切吧！虛無遺恨！"; `COCOBUKI_BATTLETALK_08`#116 "嘿嘿嘿，很好，幹得漂亮…… 接下來是最後一關了……稍有大意，便會一命嗚呼……" (+3 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_THUNDER_STRIKE=325

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01, INIT_POP_02, INIT_POP_03 (4035753, 4035757, 4035758) | 1,2,3 | 679 (4, 99) | 782 虛無先鋒 | 22 | COCOBUKI_BATTLETALK_02#110 | ref+text |
| INIT_POP_04, INIT_POP_05, INIT_POP_06 (4035762, 4035763, 4035764) | 4,5,6 | 680 (4, 51) | 783 虛無遺恨 | 21 | COCOBEZI_BATTLETALK_07#115, COCOBUKI_BATTLETALK_06#114 | ref+text |
| INIT_POP_07 (4035765) | 7 | 671 (4, 54) | 781 虛無蠅王 | 25 | COCOBUKI_BATTLETALK_09#117 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_POP_08 (4036114, 8) | ENpc 1004312 | 可可布奇 (ENpcResident 1004312 (MEASURED TC sheet via Level.Object)) | COCOBYGO_000_1#51, SEQ_01#1 |
| INIT_POP_09 (4036608, 8) | ENpc 1004313 | 可可比格 (ENpcResident 1004313 (MEASURED TC sheet via Level.Object)) | COCOBUKI_000_130#105, COCOBUKI_000_200#73 |
| INIT_POP_10 (4036610, 8) | ENpc 1004314 | 可可巴尼 (ENpcResident 1004314 (MEASURED TC sheet via Level.Object)) | COCOBUKI_000_130#105 |
| INIT_POP_11 (4036611, 8) | ENpc 1004315 | 可可貝吉 (ENpcResident 1004315 (MEASURED TC sheet via Level.Object)) | COCOBUKI_000_130#105 |
| INIT_POP_12 (4036612, 8) | ENpc 1004316 | 可可博哈 (ENpcResident 1004316 (MEASURED TC sheet via Level.Object)) | COCOBUKI_000_130#105 |

### QB43 - 65889 膽小之人的勇氣 (Lv 30) [2.0]
- territory: TerritoryType 269 (e0032, PlaceName 西薩納蘭, CFC 327, bg `ffxiv/wil_w1/fld/w1f1/level/w1f1`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/43.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsThm300_00353'] ; Sapphire layer groups {'QB_CLSTHM300_001': 4} (REF) ; quest text sheet ['quest/003/ClsThm300_00353'].
- quest-text battle rows (MEASURED, text sheet): `BATTLETALK_COCOBANI_01`#119 "我、我來負責可可比格哥哥的補給工作！"; `BATTLETALK_COCOBANI_02`#123 "剛才那個吸人的招數是什麼？！"; `BATTLETALK_COCOBANI_DEAD`#130 "可惡！我就到此為止了嗎……"; `BATTLETALK_COCOBEZI_01`#120 "啊，我要用兄長教我的咒術之力……消滅敵人！"; `BATTLETALK_COCOBEZI_02`#124 "令人恐懼……那是會把身體吸走的未知之技！"; `BATTLETALK_COCOBEZI_DEAD`#131 "懊悔……勝利的希望交付給你們了……"; `BATTLETALK_COCOBOHA_01`#121 "一、一點都不可怕！不管敵人多強大，我也要取勝！"; `BATTLETALK_COCOBOHA_02`#125 "而且……之後我們就發不出聲了…… 無法詠唱了啊！" (+10 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_SUMMON=867, DEF_ACTION_SUCCUBUS_SILENCE=869

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_01 (4031416) | 1 | 682 (4, 18) | 841 茉門 | 31 | BATTLETALK_COCOBYGO_01#118, QIB_TODO_001#116, COCOBUKI_000_104#81 | ref+text |
| INIT_POP_02, INIT_POP_03, INIT_POP_04 (4031423, 4031424, 4031425) | 2,3,4 | 1004 (4, 17) | 1221 虛無戰士 | 28 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4031419, 9) | BNpcBase 683 (Battalion 0, ModelChara 0) | 懦弱的可可比格 (REF candidate BNpcName 842) | - |
| INIT_P_POP_02 (4031420, 9) | BNpcBase 684 (Battalion 0, ModelChara 0) | 冷酷的可可巴尼 (REF candidate BNpcName 843) | - |
| INIT_P_POP_03 (4031421, 9) | BNpcBase 685 (Battalion 0, ModelChara 0) | 默想的可可貝吉 (REF candidate BNpcName 844) | - |
| INIT_P_POP_04 (4031422, 9) | BNpcBase 686 (Battalion 0, ModelChara 0) | 刻薄的可可博哈 (REF candidate BNpcName 845) | - |
| INIT_P_POP_05 (4143519, 8) | ENpc 1004328 | - (ENpcResident 1004328 (MEASURED TC sheet via Level.Object)) | - |
| INIT_P_POP_06 (4143524, 8) | ENpc 1004329 | - (ENpcResident 1004329 (MEASURED TC sheet via Level.Object)) | - |

### QB44 - 66196 消失在銅鈴中的夢 (Lv 17) [2.0]
- territory: TerritoryType 274 (e0046, PlaceName 烏爾達哈現世回廊, CFC 338, bg `ffxiv/wil_w1/twn/w1t1/level/w1t1`); LevelSync 21, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/44.json` `sheet`).
- objective after the battle: '突破銅鈴銅山'; resultSequence 5 (project file, client-sheet ToDo).
- quest native id ['ManFst205_00660'] ; Sapphire layer groups {'QB_ManFst205_001': 3} (REF) ; quest text sheet ['quest/006/ManFst205_00660'].
- quest-text battle rows (MEASURED, text sheet): `QIB_HEAVYA_BATTLETALK_001`#204 "冒險者嗎……我一個人就足夠了。 讓我來狠狠教訓你一頓吧！"; `QIB_HEAVYA_BATTLETALK_002`#205 "還、還是有點本事的嘛！"; `QIB_HEAVYA_BATTLETALK_003`#206 "什、什麼？我狀態有點不太好啊……"; `QIB_HEAVYA_BATTLETALK_004`#207 "喂、喂！ 你們別傻站在那裡，過來幫忙啊！"; `QIB_HEAVYA_BATTLETALK_005`#208 "可、可惡！這傢伙到底是什麼人？！"; `QIB_TODO_001`#203 "打倒保鑣！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_A (4094987) | group-A | 960 (4, 0) | 991 骯髒的保鑣 | 11 | - | ref |
| INIT_POP_B (4094990) | group-B | 961 (4, 0) | 989 無禮的保鑣 | 10 | - | ref |
| INIT_POP_C (4094992) | group-C | 962 (4, 0) | 990 粗暴的保鑣 | 10 | - | ref |

### QB45 - 65879 凶猛火神伊弗利特 (Lv 20) [2.0]
- territory: TerritoryType 275 (e0047, PlaceName 東薩納蘭, CFC 339, bg `ffxiv/wil_w1/fld/w1f3/level/w1f3`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/45.json` `sheet`).
- objective after the battle: '討伐蠻神伊弗利特'; resultSequence 4 (project file, client-sheet ToDo).
- quest native id ['ManFst209_00343'] ; Sapphire layer groups {'QB_ManFst209_001': 22} (REF) ; quest text sheet ['quest/003/ManFst209_00343'].
- quest-text battle rows (MEASURED, text sheet): `FLAMESGT_BATTLETALK`#203 "可惡！只能一戰了！"; `FLAMESGT_BATTLETALK_002`#205 "增援……堅持住！ 讓他們見識見識不滅隊的實力！"; `FLAMESGT_BATTLETALK_003`#206 "又增加了？！可惡，這樣下去……"; `FLAMESGT_BATTLETALK_DEAD`#212 "可惡……你們這些賣國賊……"; `FLAMESGT_BATTLETALK_HP50`#211 "這樣下去……"; `IFRIT_BATTLETALK_20`#124 "勇猛無比…… 神之力量！震懾四方！"; `IFRIT_BATTLETALK_21`#125 "驍勇善戰…… 螻蟻之輩！妄想弒神？"; `IFRIT_BATTLETALK_22`#126 "兵貴神速…… 火獄之楔！施以審判！" (+7 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4098741) | boss | 967 (7, 3) | 992 福音使者 哈茨古・春 | 24 | - | ref |
| INIT_POP_1ST_01 .. INIT_POP_1ST_05 (5) (4098775..4098784) | 1 | 968 (7, 3) | 256 蜥蜴人攻鬥兵 | 20 | - | ref |
| INIT_POP_1ST_06, INIT_POP_1ST_07, INIT_POP_1ST_08, INIT_POP_1ST_09 (4098791, 4098792, 4098866, 4098871) | 1 | 969 (7, 3) | 251 蜥蜴人遊獵兵 | 20 | - | ref |
| INIT_POP_2ND_01 (4098806) | 2 | 970 (7, 3) | 248 蜥蜴人漁槍兵 | 21 | - | ref |
| INIT_POP_2ND_02, INIT_POP_2ND_03, INIT_POP_2ND_04, INIT_POP_2ND_05 (4098810, 4098819, 4098821, 4098823) | 2 | 969 (7, 3) | 251 蜥蜴人遊獵兵 | 20 | - | ref |
| INIT_POP_3RD_01, INIT_POP_3RD_02, INIT_POP_3RD_03 (4098839, 4098840, 4098842) | 3 | 969 (7, 3) | 251 蜥蜴人遊獵兵 | 20 | - | ref |
| INIT_POP_3RD_04 (4098886) | 3 | 970 (7, 3) | 248 蜥蜴人漁槍兵 | 20 | - | ref |
| INIT_POP_3RD_05, INIT_POP_3RD_06, INIT_POP_3RD_07 (4098887, 4098888, 4098889) | 3 | 968 (7, 3) | 256 蜥蜴人攻鬥兵 | 20 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_A (4098743, 9) | BNpcBase 964 (Battalion 0, ModelChara 0) | 不滅隊劍術士 (REF candidate BNpcName 994) | - |
| INIT_P_POP_B (4098744, 9) | BNpcBase 965 (Battalion 0, ModelChara 0) | 不滅隊格鬥士 (REF candidate BNpcName 1007) | - |
| INIT_P_POP_C (4098745, 9) | BNpcBase 966 (Battalion 0, ModelChara 0) | 不滅隊咒術士 (REF candidate BNpcName 1005) | - |
| INIT_P_POP_SER (4098749, 9) | BNpcBase 963 (Battalion 0, ModelChara 0) | 不滅隊鬥軍曹 (REF candidate BNpcName 993) | SEQ_03#3, SEQ_04#4 |
| INIT_ENPC_POP_01 (4100860, 8) | ENpc 1004668 | 安古斯特 (ENpcResident 1004668 (MEASURED TC sheet via Level.Object)) | FLAMESGT_000_12#58, MINFILIA_000_01#49 |

### QB46 - 66216 前行之路（雙蛇黨） (Lv 20) [2.0]
- territory: TerritoryType 277 (e0048, PlaceName 黑衣森林東部林區, CFC 340, bg `ffxiv/fst_f1/fld/f1f2/level/f1f2`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/46.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ManFst302_00680'] ; Sapphire layer groups {'QB_MANFST302_001': 9} (REF) ; quest text sheet ['quest/006/ManFst302_00680'].
- quest-text battle rows (MEASURED, text sheet): `QIB_IMPERIALCENTURION_BATTLETALK_001`#114 "不要讓他們靠近飛空艇！"; `QIB_IMPERIALCENTURION_BATTLETALK_002`#115 "艾奧傑亞的野蠻人太囂張了！"; `QIB_IMPERIALCENTURION_BATTLETALK_003`#116 "喂，使用那個！"; `QIB_IMPERIALCENTURION_BATTLETALK_004`#117 "去吧，魔導先鋒！ 讓他們領教一下魔導技術的可怕之處！"; `QIB_SERPENTLT_BATTLETALK_001`#113 "全體，殲滅帝國軍！"; `QIB_SERPENTLT_BATTLETALK_DEAD`#118 "可惡，之後就拜託了……"; `QIB_SERPENTPRIFIRST_BATTLETALK_DEAD`#119 "可惡的帝國軍，撤退！"; `QIB_SERPENTPRIVATE_BATTLETALK_DEAD`#120 "到此為止了嗎，之後就拜託了……" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_WHISTLE=983, DEF_ACTION_DRILL_ROCKET=525

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_TOP (4103775) | group-T | 1020 (4, 0) | 996 帝國十夫長 | 22 | - | ref |
| INIT_POP_THM1_1 (4103777) | group-T | 1022 (4, 0) | 997 帝國咒法士 | 20 | - | ref |
| INIT_POP_LNC1_2, INIT_POP_LNC1_3 (4103779, 4103793) | group-L | 1021 (4, 0) | 998 帝國矛鬥士 | 20 | - | ref |
| INIT_POP_ARC1_4, INIT_POP_ARC1_5 (4103781, 4103782) | group-A | 1023 (4, 0) | 995 帝國箭鬥士 | 20 | - | ref |
| INIT_POP_ARC2_1, INIT_POP_ARC2_2 (4103786, 4103787) | group-A | 1023 (4, 0) | 995 帝國箭鬥士 | 20 | - | ref |
| INIT_POP_MAC2_3 (4103788) | group-M | 1016 (4, 214) | 269 魔導先鋒 | 22 | QIB_IMPERIALCENTURION_BATTLETALK_004#117 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_A (4103768, 9) | BNpcBase 1017 (Battalion 0, ModelChara 0) | 雙蛇黨劍術士 (REF candidate BNpcName 1001) | - |
| INIT_P_POP_B (4103769, 9) | BNpcBase 1018 (Battalion 0, ModelChara 0) | 雙蛇黨幻術士 (REF candidate BNpcName 1176) | - |
| INIT_P_POP_C (4103770, 9) | BNpcBase 1019 (Battalion 0, ModelChara 0) | 雙蛇黨弓術士 (REF candidate BNpcName 999) | - |

### QB47 - 66218 前行之路（不滅隊） (Lv 20) [2.0]
- territory: TerritoryType 278 (e0049, PlaceName 西薩納蘭, CFC 341, bg `ffxiv/wil_w1/fld/w1f1/level/w1f1`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/47.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ManWil302_00682'] ; Sapphire layer groups {'QB_ManWil302_001': 9} (REF) ; quest text sheet ['quest/006/ManWil302_00682'].
- quest-text battle rows (MEASURED, text sheet): `FLAMELT_BATTLETALK_001`#112 "全體，殲滅帝國軍！"; `FLAMELT_BATTLETALK_DEAD`#117 "可惡，之後就拜託了……"; `FLAMEPRIFIRST_BATTLETALK_DEAD`#118 "可惡的帝國軍，撤退！"; `IMPERIALCENTURION_BATTLETALK_001`#113 "不要讓他們靠近飛空艇！"; `IMPERIALCENTURION_BATTLETALK_002`#114 "艾奧傑亞的野蠻人太囂張了！"; `IMPERIALCENTURION_BATTLETALK_003`#115 "喂，使用那個！"; `IMPERIALCENTURION_BATTLETALK_004`#116 "去吧，魔導先鋒！ 讓他們領教一下魔導技術的可怕之處！"; `QIB_GC_C_BATTLETALK_DEAD`#119 "到此為止了嗎，之後就拜託了……" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_WHISTLE=983, DEF_ACTION_DRILL_ROCKET=525

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_TOP (4105369) | group-T | 1020 (4, 0) | 996 帝國十夫長 | 22 | - | ref |
| INIT_POP_THM1_1 (4105370) | group-T | 1022 (4, 0) | 997 帝國咒法士 | 20 | - | ref |
| INIT_POP_LNC1_2, INIT_POP_LNC1_3 (4105373, 4105375) | group-L | 1021 (4, 0) | 998 帝國矛鬥士 | 20 | - | ref |
| INIT_POP_ARC1_4, INIT_POP_ARC1_5 (4105371, 4105372) | group-A | 1023 (4, 0) | 995 帝國箭鬥士 | 20 | - | ref |
| INIT_POP_ARC2_1, INIT_POP_ARC2_2 (4105390, 4105392) | group-A | 1023 (4, 0) | 995 帝國箭鬥士 | 20 | - | ref |
| INIT_POP_MAC2_3 (4105368) | group-M | 1016 (4, 214) | 269 魔導先鋒 | 22 | IMPERIALCENTURION_BATTLETALK_004#116 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_A (4105366, 9) | BNpcBase 1024 (Battalion 0, ModelChara 0) | 不滅隊劍術士 (REF candidate BNpcName 994) | - |
| INIT_P_POP_B (4105365, 9) | BNpcBase 1025 (Battalion 0, ModelChara 0) | 不滅隊幻術士 (REF candidate BNpcName 1006) | - |
| INIT_P_POP_C (4105364, 9) | BNpcBase 1026 (Battalion 0, ModelChara 0) | 不滅隊咒術士 (REF candidate BNpcName 1005) | - |

### QB48 - 66217 前行之路（黑渦團） (Lv 20) [2.0]
- territory: TerritoryType 279 (e0050, PlaceName 拉諾西亞低地, CFC 342, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/48.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ManSea302_00681'] ; Sapphire layer groups {'QB_MANSEA302_001': 9} (REF) ; quest text sheet ['quest/006/ManSea302_00681'].
- quest-text battle rows (MEASURED, text sheet): `IMPERIALCENTURION_BATTLETALK_001`#113 "不要讓他們靠近飛空艇！"; `IMPERIALCENTURION_BATTLETALK_002`#114 "艾奧傑亞的野蠻人太囂張了！"; `IMPERIALCENTURION_BATTLETALK_003`#115 "喂，使用那個！"; `IMPERIALCENTURION_BATTLETALK_004`#116 "去吧，魔導先鋒！ 讓他們領教一下魔導技術的可怕之處！"; `QIB_TODO_001`#111 "打倒加雷馬帝國兵！"; `STORMLT_BATTLETALK_001`#112 "全體，殲滅帝國軍！"; `STORMLT_BATTLETALK_DEAD`#117 "可惡，之後就拜託了……"; `STORMPRIFIRST_BATTLETALK_DEAD`#118 "可惡的帝國軍，撤退！" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MONSTER_WHISTLE=983, DEF_ACTION_DRILL_ROCKET=525

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_TOP (4105802) | group-T | 1020 (4, 0) | 996 帝國十夫長 | 22 | - | ref |
| INIT_POP_THM1_1 (4105803) | group-T | 1022 (4, 0) | 997 帝國咒法士 | 20 | - | ref |
| INIT_POP_LNC1_2, INIT_POP_LNC1_3 (4105805, 4105804) | group-L | 1021 (4, 0) | 998 帝國矛鬥士 | 20 | - | ref |
| INIT_POP_ARC1_4, INIT_POP_ARC1_5 (4105807, 4105806) | group-A | 1023 (4, 0) | 995 帝國箭鬥士 | 20 | - | ref |
| INIT_POP_ARC2_1, INIT_POP_ARC2_2 (4105863, 4105864) | group-A | 1023 (4, 0) | 995 帝國箭鬥士 | 20 | - | ref |
| INIT_POP_MAC2_3 (4105862) | group-M | 1016 (4, 214) | 269 魔導先鋒 | 22 | IMPERIALCENTURION_BATTLETALK_004#116 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_A (4105799, 9) | BNpcBase 1030 (Battalion 0, ModelChara 0) | 黑渦團斧術士 (REF candidate BNpcName 1003) | - |
| INIT_P_POP_B (4105800, 9) | BNpcBase 1031 (Battalion 0, ModelChara 0) | 黑渦團幻術士 (REF candidate BNpcName 1002) | - |
| INIT_P_POP_C (4105801, 9) | BNpcBase 1032 (Battalion 0, ModelChara 0) | 黑渦團弓術士 (REF candidate BNpcName 1004) | - |

### QB50 - 65992 策劃戰術的關鍵 (Lv 10); 65993 策劃戰術的關鍵 (Lv 10) [2.0]
- territory: TerritoryType 285 (e0053, PlaceName 中拉諾西亞, CFC 345, bg `ffxiv/sea_s1/fld/s1f1/level/s1f1`); LevelSync 14, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/50.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsAcn100_00456', 'ClsAcn101_00457'] ; Sapphire layer groups {'QB_CLSARC_100': 9} (REF) ; quest text sheet ['quest/004/ClsAcn100_00456', 'quest/004/ClsAcn101_00457'].
- quest-text battle rows (MEASURED, text sheet): `QIB_002_TODO_1`#85 "打倒哥布林商隊的博伊爾斯托克斯家族！"; `QIB_KLYHIA_BATTLETALK_01`#86 "〔…〕，請迅速執行集中火力戰術！"; `QIB_KLYHIA_BATTLETALK_02`#87 "使用最強火力進攻！"; `QIB_KLYHIA_BATTLETALK_03`#88 "決定使用哪種戰術時， 記得把我說的前提條件也考慮在內。"; `QIB_KLYHIA_BATTLETALK_04`#89 "〔…〕，請求增援！ 改變戰術，立刻執行戰術2538——機動戰術！"; `QIB_KLYHIA_BATTLETALK_06`#90 "優先考慮如何迴避敵方投擲的炸彈！"; `QIB_KLYHIA_BATTLETALK_07`#91 "成功避開炸彈的話， 維持優勢的機率會是90%！"; `QIB_KLYHIA_BATTLETALK_08`#92 "〔…〕， 正確的判斷！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SUMMON_PET_BNPC=1307, DEF_ACTION_GOBLIN_FIRE=405

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_NO_FIRE_01, INIT_POP_1_NO_FIRE_02, INIT_POP_1_NO_FIRE_03 (4255772, 4255773, 4255774) | 1 | 2047 (4, 6) | 1950 博伊爾斯托克斯一家的送貨員 | 9 | - | ref |
| INIT_POP_2_NO_FIRE_01, INIT_POP_2_NO_FIRE_02 (4255781, 4255782) | 2 | 2047 (4, 6) | 1950 博伊爾斯托克斯一家的送貨員 | 9 | - | ref |
| INIT_POP_2_FIRE_01 (4255783) | 2 | 2046 (4, 6) | 1949 博伊爾斯托克斯一家的首長 | 10 | - | ref |
| INIT_POP_3_NO_FIRE_01 (4255787) | 3 | 2047 (4, 6) | 1950 博伊爾斯托克斯一家的送貨員 | 9 | - | ref |
| INIT_POP_3_FIRE_01, INIT_POP_3_FIRE_02 (4255785, 4255786) | 3 | 2046 (4, 6) | 1949 博伊爾斯托克斯一家的首長 | 10 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4255768, 9) | BNpcBase 2048 (Battalion 0, ModelChara 0) | 先知 克・莉霞 (REF candidate BNpcName 1493) | - |
| INIT_P_POP_PET (4255788, 9) | BNpcBase 2049 (Battalion 0, ModelChara 412) | - (REF candidate BNpcName 0) | - |

### QB51 - 65994 淒慘的臨檢戰術 (Lv 15) [2.0]
- territory: TerritoryType 286 (e0054, PlaceName 羅塔諾海, CFC 346, bg `ffxiv/ocn_o1/evt/o1e2/level/o1e2`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/51.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsAcn150_00458'] ; Sapphire layer groups {'QB_CLSARC_150_001': 17} (REF) ; quest text sheet ['quest/004/ClsAcn150_00458'].
- quest-text battle rows (MEASURED, text sheet): `QIB_002_TODO_1`#98 "打倒啟明星號的水手！"; `QIB_AERSTHOTA_BATTLETALK_DEAD`#105 "各位，抱歉……"; `QIB_GEISSFRYN_BATTLETALK_DEAD`#106 "呃，負責救治工作的我竟然倒下了……"; `QIB_KLYHIA_BATTLETALK_01`#99 "確認敵陣狀況！ 各位開始執行強行突破戰術！"; `QIB_KLYHIA_BATTLETALK_02`#100 "〔…〕，請召喚卡邦庫爾！ 相互配合，突破關鍵點！"; `QIB_KLYHIA_BATTLETALK_03`#101 "（★未使用／削除予定★）"; `QIB_KLYHIA_BATTLETALK_05`#102 "（★未使用／削除予定★）"; `QIB_KLYHIA_BATTLETALK_06`#103 "優先保護負責救治工作的蓋斯夫林！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SUMMON_PET_BNPC=1307

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_A_01, INIT_POP_A_02, INIT_POP_A_03 (4256144, 4256145, 4256146) | group-A | 2050 (4, 0) | 1951 啟明星號的掌帆員 | 14 | - | ref |
| INIT_POP_B_01 .. INIT_POP_B_08 (8) (4256162..4256188) | group-B | 2051 (4, 0) | 1952 啟明星號的操舵員 | 14 | - | ref |
| INIT_POP_BOSS (4256168) | boss | 2052 (4, 0) | 1953 啟明星號的航海長 | 16 | - | ref |
| INIT_POP_C_01, INIT_POP_C_02, INIT_POP_C_03 (4256182, 4256183, 4256184) | group-C | 2057 (4, 0) | 1954 啟明星號的砲擊手 | 14 | - | ref |
| INIT_POP_D_01, INIT_POP_D_02 (4256194, 4256195) | group-D | 2058 (4, 0) | 1955 啟明星號的甲板員 | 14 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4256134, 9) | BNpcBase 2055 (Battalion 0, ModelChara 0) | 先知 克・莉霞 (REF candidate BNpcName 1493) | - |
| INIT_P_POP_02 (4256136, 9) | BNpcBase 2053 (Battalion 0, ModelChara 0) | 暮風息 蓋斯夫林 (REF candidate BNpcName 1494) | - |
| INIT_P_POP_03 (4256137, 9) | BNpcBase 2054 (Battalion 0, ModelChara 0) | 晨風息 艾爾斯托塔 (REF candidate BNpcName 1495) | - |
| INIT_P_POP_PET (4256201, 9) | BNpcBase 2056 (Battalion 0, ModelChara 412) | - (REF candidate BNpcName 0) | - |

### QB52 - 65995 固執的夾擊戰術 (Lv 20) [2.0]
- territory: TerritoryType 287 (e0055, PlaceName 拉諾西亞低地, CFC 347, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/52.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsAcn200_00459'] ; Sapphire layer groups {'QB_CLSARC200_001': 20} (REF) ; quest text sheet ['quest/004/ClsAcn200_00459'].
- quest-text battle rows (MEASURED, text sheet): `QIB_002_TODO_1`#94 "打倒黑市商人，獲取魔導書！"; `QIB_AERSTHOTA_BATTLETALK_DEAD`#104 "對不起，沒幫上忙……"; `QIB_GEISSFRYN_BATTLETALK_DEAD`#105 "抱歉，你們要挺過去啊……"; `QIB_KIKIOROON_BATTLETALK_01`#95 "唷唷，壞人來了！把他們通通幹掉！"; `QIB_KIKIOROON_BATTLETALK_04`#98 "唷唷，真可惡！傭兵，快幹掉他們！"; `QIB_KIKIOROON_BATTLETALK_07`#101 "噗噗，要趕不上商談了！馬上幹掉他們！"; `QIB_THUBYRGEIM_BATTLETALK_02`#96 "已經知道你們在進行非法交易了！ 要扣下你們所有的商品！"; `QIB_THUBYRGEIM_BATTLETALK_03`#97 "蓋斯夫林、艾爾斯托塔！快出來吧！" (+6 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SUMMON_PET_BNPC=1307

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_A_01 .. INIT_POP_A_07 (7) (4256750..4256777) | group-A | 2059 (4, 0) | 1956 目光敏銳的傭兵 | 20 | - | ref |
| INIT_POP_B_01 .. INIT_POP_B_08 (8) (4256753..4256783) | group-B | 2060 (4, 0) | 1957 品行不端的傭兵 | 22 | - | ref |
| INIT_POP_C_01, INIT_POP_C_02 (4256766, 4256772) | group-C | 2065 (4, 10) | 1958 輝鱗人傭兵 | 20 | - | ref |
| INIT_POP_D_01, INIT_POP_D_02 (4256788, 4304848) | group-D | 2066 (4, 10) | 1958 輝鱗人傭兵 | 20 | - | ref |
| INIT_POP_E_01 (4256789) | group-E | 2067 (4, 0) | 1960 陰沉的傭兵 | 20 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4256744, 9) | BNpcBase 2061 (Battalion 0, ModelChara 0) | 明朗的圖比爾蓋姆 (REF candidate BNpcName 1496) | - |
| INIT_P_POP_02 (4256746, 9) | BNpcBase 2063 (Battalion 0, ModelChara 0) | 暮風息 蓋斯夫林 (REF candidate BNpcName 1494) | - |
| INIT_P_POP_03 (4256747, 9) | BNpcBase 2064 (Battalion 0, ModelChara 0) | 晨風息 艾爾斯托塔 (REF candidate BNpcName 1495) | - |
| INIT_P_POP_PET (4256749, 9) | BNpcBase 2062 (Battalion 0, ModelChara 412) | - (REF candidate BNpcName 0) | - |
| INIT_POP_ENPC_01 (4257118, 8) | ENpc 1005185 | 盧恩族商人 (ENpcResident 1005185 (MEASURED TC sheet via Level.Object)) | - |

### QB53 - 65997 巴術最高級命題的證明 (Lv 30) [2.0]
- territory: TerritoryType 288 (e0056, PlaceName 羅塔諾海, CFC 348, bg `ffxiv/ocn_o1/evt/o1e2/level/o1e2`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/53.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsAcn300_00461'] ; Sapphire layer groups {} (REF) ; quest text sheet ['quest/004/ClsAcn300_00461'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#120 "肅清啟明星號的船員，打倒杜斯瑪伽！"; `QIB_DOSWMAGA_BATTLETALK_03`#122 "你們這群廢物！ 要是輸了，就狠狠懲罰你們！"; `QIB_DOSWMAGA_BATTLETALK_06`#124 "哼，反正都是些用完就丟的棋子。 我要用斧頭，粉碎掉你們的鬼把戲！"; `QIB_KLYHIA_BATTLETALK_02`#121 "〔…〕， 利用這個魔法陣，讓戰況變得更有利！"; `QIB_KLYHIA_BATTLETALK_05`#123 "那些受你肆意驅使的手下是無法戰勝我們的！ 我方獲勝的機率是99%！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SUMMON_PET_BNPC=1307
- 18 INIT_(P_)POP params are NOT TC Level rows (MEASURED); the REF Sapphire layout has them: INIT_P_POP_01=4256368->name 1493 '先知 克・莉霞', INIT_P_POP_PET=4256369->name 0 '', INIT_POP_A_01=4256381->name 1951 '啟明星號的掌帆員', INIT_POP_A_02=4256382->name 1951 '啟明星號的掌帆員', INIT_POP_B_01=4256383->name 1952 '啟明星號的操舵員', INIT_POP_BOSS_B=4256387->name 1967 '船醫長 赫斯克斯克拉特', INIT_POP_C_01=4256530->name 1954 '啟明星號的砲擊手', INIT_POP_C_02=4256531->name 1954 '啟明星號的砲擊手', INIT_POP_BOSS_C=4256540->name 1969 '啟明星號的補帆員', INIT_POP_D_01=4256706->name 1968 '啟明星號的瞭望員', INIT_POP_C_03=4256707->name 1954 '啟明星號的砲擊手', INIT_POP_C_04=4256708->name 1954 '啟明星號的砲擊手', INIT_POP_A_03=4256711->name 1951 '啟明星號的掌帆員', INIT_POP_A_04=4256712->name 1951 '啟明星號的掌帆員', INIT_POP_BOSS_A=4256716->name 1500 '黑心的杜斯瑪伽', INIT_POP_D_02=4256717->name 1968 '啟明星號的瞭望員', INIT_POP_A_05=4256718->name 1951 '啟明星號的掌帆員', INIT_POP_E_03=4256719->name 1968 '啟明星號的瞭望員'
- enemies: none generated.

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_POP_01 (4262403, 8) | ENpc 1005186 | 杜斯瑪伽 (ENpcResident 1005186 (MEASURED TC sheet via Level.Object)) | QIB_001_TODO_1#120, KLYHIA_000_117#96 |
| INIT_ENPC_POP_02 (4262405, 8) | ENpc 1005187 | 海盜的手下 (ENpcResident 1005187 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_POP_03 (4262408, 8) | ENpc 1005188 | 海盜的手下 (ENpcResident 1005188 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_POP_04 (4262411, 8) | ENpc 1005189 | 海盜的手下 (ENpcResident 1005189 (MEASURED TC sheet via Level.Object)) | - |

### QB54 - 65627 風之試煉 (Lv 10); 65683 風之試煉 (Lv 10) [2.0]
- territory: TerritoryType 289 (e0057, PlaceName 黑衣森林東部林區, CFC 349, bg `ffxiv/fst_f1/fld/f1f2/level/f1f2`); LevelSync 14, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/54.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsCnj002_00091', 'ClsCnj997_00147'] ; Sapphire layer groups {'QB_CLSCNJ_002': 5} (REF) ; quest text sheet ['quest/000/ClsCnj002_00091', 'quest/001/ClsCnj997_00147'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#106 "淨化風之濁！"; `QIB_001_WULFIUE_BATTLETALK_01`#107 "我因為擔心所以跟了過來，看來是正確的選擇。 風之濁比預想的要嚴重多了。"; `QIB_001_WULFIUE_BATTLETALK_02`#108 "我來負責恢復。 你集中精神討伐並淨化風之濁！"; `QIB_001_WULFIUE_BATTLETALK_03`#62 "★未使用★"; `QIB_001_WULFIUE_BATTLETALK_04`#63 "★未使用★"; `QIB_001_WULFIUE_BATTLETALK_DEAD`#109 "我居然……"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_WIND_SPRIT_01, INIT_POP_WIND_SPRIT_02, INIT_POP_WIND_SPRIT_03 (4248510, 4261181, 4261182) | group-W | 1659 (4, 383) | 115 風元精 | 8 | - | ref |
| INIT_POP_WIND_PRIN (4248516) | group-W | 1660 (4, 203) | 1910 生冷淤泥怪 | 10 | - | ref |
| INIT_POP_YODOMI (4261180) | group-Y | 1662 (4, 499) | 1420 風之濁 | 10 | QIB_001_TODO_1#106, QIB_001_WULFIUE_BATTLETALK_01#107, QIB_001_WULFIUE_BATTLETALK_02#108 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4248519, 9) | BNpcBase 1661 (Battalion 0, ModelChara 0) | 伍爾夫尤法師 (REF candidate BNpcName 1419) | - |

### QB55 - 65592 命運的長槍 (Lv 20) [2.0]
- territory: TerritoryType 290 (e0063, PlaceName 黑衣森林東部林區, CFC 355, bg `ffxiv/fst_f1/fld/f1f2/level/f1f2`); LevelSync 24, TimeLimit 30, QuestBattleScene 2 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/55.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsLnc004_00056'] ; Sapphire layer groups {'QB_ClsLnc004_002': 8} (REF) ; quest text sheet ['quest/000/ClsLnc004_00056'].
- quest-text battle rows (MEASURED, text sheet): `QIB_002_FOULQUES_BATTLETALK_01`#107 "打倒森林的主宰，並贏得比賽的是我。 快將我的勇氣銘記在心！"; `QIB_002_FOULQUES_BATTLETALK_02`#108 "好強勁的攻擊…… 渾身使不上力氣了……"; `QIB_002_FOULQUES_BATTLETALK_03`#109 "勇氣在我的體內沸騰起來了！"; `QIB_002_FOULQUES_BATTLETALK_04`#110 "離死亡越是近，我的勇氣就越大……"; `QIB_002_FOULQUES_BATTLETALK_05`#111 "我向我的勇氣發誓，一定要打倒森林的主宰！"; `QIB_002_TODO_1`#106 "打倒森林的主宰半神豬卡瑪普阿！"; `QIB_TODO_001`#102 "連勝槍術士們！"; `YWAIN_BATTLETALK_01`#50 "不用手下留情！" (+3 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_BOA_WS_CRITICAL=335

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4248927) | boss | 1741 (4, 44) | 1942 卡瑪普阿 | 21 | QIB_002_TODO_1#106 | ref+text |
| INIT_POP_A_01, INIT_POP_A_02, INIT_POP_A_03, INIT_POP_A_04 (4248928, 4248929, 4248938, 4248939) | group-A | 1742 (4, 44) | 15 狂野野豬 | 20 | - | ref |
| INIT_POP_B_01 (4248948) | group-B | 1743 (4, 385) | 56 水元精 | 20 | - | ref |
| INIT_POP_C_01, INIT_POP_C_02 (4248944, 4248945) | group-C | 1744 (4, 381) | 116 火元精 | 20 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4248895, 9) | BNpcBase 1745 (Battalion 0, ModelChara 0) | 雲水槍 富爾克 (REF candidate BNpcName 614) | - |

### QB56 - 65976 心為森所惑 (Lv 25) [2.0]
- territory: TerritoryType 291 (e0064, PlaceName 黑衣森林南部林區, CFC 356, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/56.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsCnj005_00440'] ; Sapphire layer groups {'QB_ClsCnj005_001': 11} (REF) ; quest text sheet ['quest/004/ClsCnj005_00440'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_JOACIN_BATTLETALK_01`#111 "竟然在這裡倒下……"; `QIB_001_NOLANEL_BATTLETALK_01`#109 "身為土之力的使用者竟然……對不起……"; `QIB_001_SYLPHIE_BATTLETALK_01`#103 "自然憤怒了……你們不能再使用幻術……使用自然之力了！"; `QIB_001_SYLPHIE_BATTLETALK_02`#104 "自然的憤怒正不斷增強！"; `QIB_001_SYLPHIE_BATTLETALK_03`#105 "甚至連樹妖和野生動物都因畏懼自然，前來阻止你們了！"; `QIB_001_SYLPHIE_BATTLETALK_04`#106 "自然之怒引起了雷鳴！ 請不要再使用自然之力了！"; `QIB_001_SYLPHIE_BATTLETALK_05`#107 "那是聖靈？！因為憤怒而現身了？！ 啊，接下來要發生更可怕的事情了！"; `QIB_001_SYLPHIE_BATTLETALK_06`#108 "什麼……聖靈竟然在幫助我們？！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_WEATHER_BOLT=10, DEF_WEATHER_FINE=1

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_PRIN_1_01, INIT_POP_PRIN_1_02, INIT_POP_PRIN_1_03 (4249083, 4249087, 4249088) | group-P | 1683 (4, 204) | 1919 瘋狂餡餅怪 | 25 | - | ref |
| INIT_POP_YODOMI (4250414) | group-Y | 1682 (4, 561) | 1424 土之濁 | 25 | QIB_001_TODO_1#102, SEQ_04#4 | ref+text |
| INIT_POP_TREE_2_01, INIT_POP_TREE_2_02 (4249097, 4249098) | group-T | 1684 (4, 105) | 1920 衰退樹妖 | 25 | - | ref |
| INIT_POP_YAMANE_2_01, INIT_POP_YAMANE_2_02 (4249106, 4249107) | group-Y | 1685 (4, 27) | 1921 陰溝溝鼠 | 24 | - | ref |
| INIT_POP_EARTH_SPRIT (4249109) | group-E | 1686 (4, 386) | 113 土元精 | 25 | - | ref |
| INIT_POP_TREE_3_01, INIT_POP_TREE_3_02 (4250514, 4250515) | group-T | 1684 (4, 105) | 1920 衰退樹妖 | 25 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_WULFIUE (4249072, 9) | BNpcBase 1688 (Battalion 0, ModelChara 0) | 伍爾夫尤法師 (REF candidate BNpcName 1419) | - |
| INIT_P_POP_NOLANEL (4249073, 9) | BNpcBase 1689 (Battalion 0, ModelChara 0) | 諾拉內爾法師 (REF candidate BNpcName 1425) | - |
| INIT_P_POP_JOACIN (4249074, 9) | BNpcBase 1690 (Battalion 0, ModelChara 0) | 若阿桑法師 (REF candidate BNpcName 1426) | - |
| INIT_P_POP_ELEMENTAL_THUNDER (4249116, 9) | BNpcBase 1692 (Battalion 0, ModelChara 272) | 雷元精 (REF candidate BNpcName 117) | - |
| INIT_P_POP_ELEMENTAL_WIND (4249117, 9) | BNpcBase 1691 (Battalion 0, ModelChara 277) | 風元精 (REF candidate BNpcName 115) | - |
| INIT_P_POP_ELEMENTAL_WATER (4249119, 9) | BNpcBase 1693 (Battalion 0, ModelChara 273) | 水元精 (REF candidate BNpcName 56) | - |
| INIT_P_POP_PRIN_BOSS (4249132, 9) | BNpcBase 1687 (Battalion 4, ModelChara 204) | 瘋狂餡餅公主 (REF candidate BNpcName 1923) | ESUMIYAN_000_100#97 |
| INIT_ENPC_POP_01 (4249177, 8) | ENpc 1006738 | 希爾菲 (ENpcResident 1006738 (MEASURED TC sheet via Level.Object)) | ESUMIYAN_000_102#99, ESUMIYAN_000_2#49 |
| INIT_ENPC_POP_02 (4249178, 8) | ENpc 1006739 | - (ENpcResident 1006739 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_POP_03 (4249179, 8) | ENpc 1006740 | - (ENpcResident 1006740 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_POP_04 (4249180, 8) | ENpc 1006741 | - (ENpcResident 1006741 (MEASURED TC sheet via Level.Object)) | - |

### QB57 - 66260 克拉克希奧的決心 (Lv 22) [2.0]
- territory: TerritoryType 303 (e0058, PlaceName 黑衣森林東部林區, CFC 350, bg `ffxiv/fst_f1/fld/f1f2/level/f1f2`); LevelSync 26, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/57.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUsa201_00724'] ; Sapphire layer groups {'QB_GAIUSA201_001': 11} (REF) ; quest text sheet ['quest/007/GaiUsa201_00724'].
- quest-text battle rows (MEASURED, text sheet): `CLAXIO_BATTLETALK_02`#79 "我才不要呢呼啾！我最討厭壞風精靈了呼啾！"; `CLAXIO_BATTLETALK_05`#82 "那些孩子們的呼吸非常臭呼啾！ 被噴到了的話是會眩暈的呼啾！"; `PAPALYMO_BATTLETALK_04`#81 "居然是毛爾波爾？！ 是精煉風精靈在控制它們嗎！"; `PAPALYMO_BATTLETALK_07`#84 "這個毛爾波爾的樣子有些怪啊…… 不要管毛爾波爾了，打倒精煉風精靈們！"; `PAPALYMO_BATTLETALK_11`#86 "我也忍著呢！ 還差一點……只要打倒精煉風精靈，肯定就沒事了！"; `QIB_TODO001`#77 "打倒精煉風精靈！"; `SYLPHBOSS_GAIUSA201_BATTLETALK_01`#78 "我們是同伴…… 一起回神靈那裡去吧呼啾。"; `SYLPHBOSS_GAIUSA201_BATTLETALK_03`#80 "真礙事呼啾……呼喚森林裡的同伴呼啾！" (+2 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4255868) | boss | 1582 (4, 7) | 583 睡蕾之森精 | 23 | - | ref |
| INIT_POP_1_THM_01, INIT_POP_1_THM_02, INIT_POP_1_THM_03 (4255869, 4255870, 4255871) | 1 | 1584 (4, 7) | 69 咆哮之風精靈 | 23 | - | ref |
| INIT_POP_2_CNJ_01 (4255896) | 2 | 1583 (4, 7) | 68 嘆息之風精靈 | 22 | - | ref |
| INIT_POP_2_GLA_01, INIT_POP_2_GLA_02 (4255897, 4255898) | 2 | 1658 (4, 7) | 67 嚎叫之風精靈 | 22 | - | ref |
| INIT_POP_2_MOL_01, INIT_POP_2_MOL_02 (4255903, 4255904) | 2 | 1585 (4, 145) | 2063 乳根毛爾波爾 | 22 | - | ref |
| INIT_POP_3_MOL_01 (4261134) | 3 | 1585 (4, 145) | 2063 乳根毛爾波爾 | 22 | - | ref |
| INIT_POP_3_THM_01 (4261155) | 3 | 1584 (4, 7) | 68 嘆息之風精靈 | 23 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_IDA (4255892, 9) | BNpcBase 1586 (Battalion 0, ModelChara 0) | 伊達 (REF candidate BNpcName 619) | - |
| INIT_P_POP_PAPARIMO (4255894, 9) | BNpcBase 1587 (Battalion 0, ModelChara 0) | 帕帕力莫 (REF candidate BNpcName 620) | YDA_BATTLETALK_06#83, YDA_BATTLETALK_10#85 |
| INIT_ENPC_01 (4256371, 8) | ENpc 1006684 | 克拉克希奧 (ENpcResident 1006684 (MEASURED TC sheet via Level.Object)) | KOMUXIO_000_000#48, KOMUXIO_000_001#49 |

### QB58 - 66318 小阿拉米格的大麻煩 (Lv 27) [2.0]
- territory: TerritoryType 306 (e0061, PlaceName 南薩納蘭, CFC 353, bg `ffxiv/wil_w1/fld/w1f4/level/w1f4`); LevelSync 31, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/58.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUsa709_00782'] ; Sapphire layer groups {'QB_GaiUsa709_001': 16} (REF) ; quest text sheet ['quest/007/GaiUsa709_00782'].
- quest-text battle rows (MEASURED, text sheet): `AMALJABOSS_GAIUSA709_BATTLETALK_03`#100 "不可大意！罪人們快快伏誅！"; `AMALJABOSS_GAIUSA709_BATTLETALK_05`#103 "形勢不利，這樣的話…… 出來吧，被神之聖火精煉的信徒們！"; `GUNDOBALD_BATTLETALK_02`#99 "之後再解釋吧。現在首要的是活下去！"; `GUNDOBALD_BATTLETALK_04`#101 "我們已經付出了年輕人們的性命作為代價…… 不會再讓你們奪去更多東西了！"; `GUNDOBALD_BATTLETALK_04_2`#102 "冒險者，請你保護威爾雷德！"; `GUNDOBALD_BATTLETALK_06`#104 "再加把勁……逼退他們！"; `GUNDOBALD_BATTLETALK_DEAD`#105 "我還是沒辦法守住嗎……"; `QIB_TODO001`#97 "保護威爾雷德，打倒蜥蜴人族！" (+4 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 (4252035) | 1 | 1977 (7, 3) | 2067 熔岩牙 海莫茲・地 | 28 | - | ref |
| INIT_POP_1ST_02, INIT_POP_1ST_03, INIT_POP_1ST_04 (4252772, 4252773, 4252774) | 1 | 1978 (7, 3) | 253 蜥蜴人拳手 | 25 | - | ref |
| INIT_POP_1ST_05, INIT_POP_1ST_06 (4252775, 4252776) | 1 | 1980 (7, 3) | 245 蜥蜴人槍兵 | 25 | - | ref |
| INIT_POP_2ST_01, INIT_POP_2ST_02 (4252781, 4252782) | 2 | 1978 (7, 3) | 253 蜥蜴人拳手 | 25 | - | ref |
| INIT_POP_2ST_03, INIT_POP_2ST_04 (4252783, 4252784) | 2 | 1980 (7, 3) | 245 蜥蜴人槍兵 | 25 | - | ref |
| INIT_POP_2ST_05 (4252785) | 2 | 1981 (4, 179) | 1126 戰鬥火蛟 | 25 | - | ref |
| INIT_POP_3ST_01, INIT_POP_3ST_02 (4252786, 4252787) | 3 | 1729 (4, 0) | 2068 精煉應徵兵 | 25 | - | ref |
| INIT_POP_3ST_03, INIT_POP_3ST_04 (4252788, 4252789) | 3 | 1730 (4, 0) | 2202 精煉槍兵 | 25 | - | ref |
| INIT_POP_3ST_05 (4252790) | 3 | 1979 (7, 3) | 249 蜥蜴人弓手 | 27 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4251863, 9) | BNpcBase 1984 (Battalion 0, ModelChara 0) | 剎那劍 威爾雷德 (REF candidate BNpcName 2071) | - |
| INIT_P_POP_02 (4251864, 9) | BNpcBase 1985 (Battalion 0, ModelChara 0) | 威爾雷德的手下 (REF candidate BNpcName 2072) | - |
| INIT_P_POP_03 (4251867, 9) | BNpcBase 1986 (Battalion 0, ModelChara 0) | 威爾雷德的手下 (REF candidate BNpcName 2072) | - |
| INIT_P_POP_04 (4251873, 9) | BNpcBase 1982 (Battalion 0, ModelChara 0) | 不屈的古恩德巴爾德 (REF candidate BNpcName 2069) | - |
| INIT_P_POP_05 (4251874, 9) | BNpcBase 1983 (Battalion 0, ModelChara 0) | 阿拉米格薩滿 (REF candidate BNpcName 2070) | - |

### QB59 - 66347 憤怒的風車看守人 (Lv 30) [2.0]
- territory: TerritoryType 307 (e0062, PlaceName 拉諾西亞低地, CFC 354, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/59.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUsb004_00811'] ; Sapphire layer groups {'QB_GaiUsb004_001': 4} (REF) ; quest text sheet ['quest/008/GaiUsb004_00811'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO001`#91 "破壞巨石！"; `TRACHTOUM_BATTLETALK_01`#92 "以、以我的實力，你可能會被殺掉的哦！ 我們以「看誰先破壞掉巨石」的方式來較量吧！"; `TRACHTOUM_BATTLETALK_02`#93 "所以不能揍本大爺哦，絕對不能動手哦！ 「揍本大爺的話就是你輸」，記好了哦！"; `TRACHTOUM_BATTLETALK_04`#95 "哎呀？ 被本大爺的魅力折服了嗎？"; `TRACHTOUM_BATTLETALK_05`#96 "嘻嘻嘻，我可沒說我不搗亂啊。 獲勝的會是誰呢？自然是本大爺啊！"; `TRACHTOUM_BATTLETALK_06`#97 "呃，居然已經要打碎了？！ 沒辦法……用「炸彈」來一口氣解決吧！"; `TRACHTOUM_BATTLETALK_07`#98 "嗚嗚……快給我碎掉……快碎掉啊！"; `TRACHTOUM_BATTLETALK_DEAD`#99 "我不是說了「揍我的話就是你輸」嘛！" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_PARALYSIS=17

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_KAI_01 (4295469) | 1 | 1769 (4, 0) | 2073 海雄斧 特拉哈圖姆 | 27 | - | ref |
| INIT_POP_1_ROC_01 (4295470) | 1 | 1770 (4, 1286) | 2074 大塊岩石 | 30 | - | ref |
| INIT_POP_1_ROC_02 (4295472) | 1 | 1771 (5, 1285) | 2075 小塊岩石 | 30 | - | ref |
| INIT_POP_2_BOM_01 (4295473) | 2 | 1772 (4, 389) | 1385 炸彈 | 30 | TRACHTOUM_BATTLETALK_06#97 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_MIL_01 (4295474, 8) | ENpc 1007082 | 灰艦風車群看守 (ENpcResident 1007082 (MEASURED TC sheet via Level.Object)) | SEQ_01#1, TODO_00#24 |

### QB60 - 66448 異端審問 (Lv 38) [2.0]
- territory: TerritoryType 301 (e0051, PlaceName 庫爾札斯中央高地, CFC 343, bg `ffxiv/roc_r1/fld/r1f1/level/r1f1`); LevelSync 42, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/60.json` `sheet`).
- objective after the battle: None; resultSequence 3 (project file, client-sheet ToDo).
- quest native id ['GaiUsb803_00912'] ; Sapphire layer groups {'QB_GaiUsb803_001': 10} (REF) ; quest text sheet ['quest/009/GaiUsb803_00912'].
- quest-text battle rows (MEASURED, text sheet): `ALDERIQUE_BATTLETALK_02`#86 "……哼，你不需要知道。"; `ALDERIQUE_BATTLETALK_10`#92 "這份仇，我的同伴們……一定會報……"; `FRIEND_GAIUSB803_BATTLETALK_12`#94 "我力量不夠……非常抱歉……"; `FRIEND_GAIUSB803_BATTLETALK_13`#95 "呿，這樣的話……"; `GUILLAIME_BATTLETALK_05`#89 "福爾唐家的騎士…… 你是來給家門抹黑嗎？"; `GUILLAIME_BATTLETALK_08`#91 "是來救異端者的吧。 看吧，他果然有罪。"; `HAURCHEFANT_BATTLETALK_04`#88 "久等了。 總之先鎮住場子！"; `HAURCHEFANT_BATTLETALK_07`#90 "龍族？！ 怎麼會，附近的警備很周全啊！" (+5 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_EXC_01 (4261259) | 1 | 1731 (4, 0) | 2076 神殿騎士團重騎兵 | 35 | - | ref |
| INIT_POP_ALDLEC (4261262) | group-A | 1735 (4, 0) | 1454 頑固的阿爾德里克 | 35 | - | ref |
| INIT_POP_1_CNJ_01 (4261275) | 1 | 1732 (4, 0) | 2077 神殿騎士團醫師 | 35 | - | ref |
| INIT_POP_1_ARC_01 (4261276) | 1 | 1733 (4, 0) | 2078 神殿騎士團射手 | 35 | - | ref |
| INIT_POP_1_PGL_01 (4261278) | 1 | 1734 (4, 0) | 2079 神殿騎士團輕騎兵 | 35 | - | ref |
| INIT_POP_2_PGL_01 (4261302) | 2 | 1734 (4, 0) | 2079 神殿騎士團輕騎兵 | 35 | - | ref |
| INIT_POP_2_LNC_01 (4261303) | 2 | 1736 (4, 0) | 2080 神殿騎士團槍騎兵 | 38 | - | ref |
| INIT_POP_3_DRAGON_01 (4261305) | 3 | 1737 (5, 224) | 656 雙足飛龍 | 38 | - | ref |
| INIT_POP_3_EXC_01 (4287236) | 3 | 1731 (4, 0) | 2076 神殿騎士團重騎兵 | 35 | - | ref |
| INIT_POP_3_CNJ_01 (4287237) | 3 | 1732 (4, 0) | 2077 神殿騎士團醫師 | 35 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_01 (4261248, 8) | ENpc 1007071 | 吉耶姆 (ENpcResident 1007071 (MEASURED TC sheet via Level.Object)) | BRIGIE_000_011#51, HAURCHEFANT_000_022#55 |
| INIT_P_POP_PASCALERET (4261257, 9) | BNpcBase 1739 (Battalion 0, ModelChara 0) | 虔誠的烏爾利內 (REF candidate BNpcName 2081) | - |
| INIT_P_POP_OLSHIFAN (4261300, 9) | BNpcBase 1738 (Battalion 0, ModelChara 0) | 銀劍 奧爾什方 (REF candidate BNpcName 2082) | - |

### QB61 - 66477 對抗巨龍的歷史 (Lv 40) [2.0]
- territory: TerritoryType 302 (e0052, PlaceName 庫爾札斯中央高地, CFC 344, bg `ffxiv/roc_r1/fld/r1f1/level/r1f1`); LevelSync 44, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/61.json` `sheet`).
- objective after the battle: None; resultSequence 1 (project file, client-sheet ToDo).
- quest native id ['GaiUsc004_00941'] ; Sapphire layer groups {'QB_GaiUsc004_001': 10} (REF) ; quest text sheet ['quest/009/GaiUsc004_00941'].
- quest-text battle rows (MEASURED, text sheet): `DRILLEMONT_BATTLETALK_01`#75 "終於現出本性了嗎？ 為你犯下的罪責接受制裁吧！"; `DRILLEMONT_BATTLETALK_03`#77 "死心吧，龍族眷屬根本就不是我們的對手！"; `DRILLEMONT_BATTLETALK_07`#81 "化身成了龍的眷屬？！ 這是異端的法術……小心了，冒險者！"; `DRILLEMONT_BATTLETALK_09`#83 "不要小看我們的力量！還有這戰鬥的歷史！"; `DRILLEMONT_BATTLETALK_DEAD`#85 "嗚……我絕不承認騎士是弱小無力的……"; `FOLLOWER_A_GAIUSC004_BATTLETALK_DEAD`#86 "接下來就拜託你了……請一定要幹掉那傢伙……"; `FOLLOWER_B_GAIUSC004_BATTLETALK_DEAD`#87 "太恥辱了……居然會不敵異端者！"; `GUILLAIME_BATTLETALK_02`#76 "愚蠢…… 讓你好好體會下人類的弱小吧。" (+6 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MUTATE_AIVIS=1162, DEF_ACTION_CALL_MONSTER=1163

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 (4256791) | 1 | 1746 (4, 0) | 2083 異端獵人 吉耶姆 | 41 | - | ref |
| INIT_POP_1ST_02, INIT_POP_1ST_03, INIT_POP_1ST_04 (4256796, 4256797, 4256798) | 1 | 1748 (4, 137) | 1293 龍蜥蜴 | 38 | - | ref |
| INIT_POP_2ST_01, INIT_POP_2ST_02 (4256804, 4256805) | 2 | 1749 (4, 224) | 656 雙足飛龍 | 39 | - | ref |
| INIT_POP_BOSS_AFTER_MUTATION (4291248) | boss | 1747 (4, 377) | 2084 吉耶姆 | 41 | QIB_TODO001#74, DRILLEMONT_000_000#48, DRILLEMONT_000_022#54 | ref+text |
| INIT_POP_3_01, INIT_POP_3_02 (4292891, 4292892) | 3 | 1749 (4, 224) | 656 雙足飛龍 | 39 | - | ref |
| INIT_POP_3_03 (4292887) | 3 | 1748 (4, 137) | 1293 龍蜥蜴 | 38 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4256801, 9) | BNpcBase 1750 (Battalion 0, ModelChara 0) | 誠實的德里耶蒙 (REF candidate BNpcName 2085) | - |
| INIT_P_POP_02 (4256802, 9) | BNpcBase 1751 (Battalion 0, ModelChara 0) | 狄蘭達爾家的騎兵 (REF candidate BNpcName 2086) | SEQ_01#1, TODO_00#24 |
| INIT_P_POP_03 (4256803, 9) | BNpcBase 1752 (Battalion 0, ModelChara 0) | 狄蘭達爾家的騎兵 (REF candidate BNpcName 2086) | SEQ_01#1, TODO_00#24 |

### QB62 - 66519 重振旗鼓 (Lv 44) [2.0]
- territory: TerritoryType 304 (e0059, PlaceName 庫爾札斯中央高地, CFC 351, bg `ffxiv/roc_r1/fld/r1f1/level/r1f1`); LevelSync 48, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/62.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['GaiUsc408_00983'] ; Sapphire layer groups {'QB_GaiUsc408_001': 17} (REF) ; quest text sheet ['quest/009/GaiUsc408_00983'].
- quest-text battle rows (MEASURED, text sheet): `BIGGS_BATTLETALK_01`#97 "各、各位…… 哈哈，天無絕人之路啊！"; `BIGGS_BATTLETALK_09`#105 "只要再把這傢伙打倒……"; `BIGGS_BATTLETALK_DEAD`#108 "威、威吉……老大……"; `IMPERIALLEADER_GAIUSC408_BATTLETALK_02`#98 "都別慌！ 我已經呼叫支援了，援兵馬上就到！"; `IMPERIALLEADER_GAIUSC408_BATTLETALK_05`#101 "援兵到了！ 嚐嚐魔導先鋒的厲害吧！"; `QIB_TODO001`#96 "打倒帝國兵，保護畢格斯！"; `YDA_BATTLETALK_03`#99 "來吧！看我把你們一起幹掉！"; `YDA_BATTLETALK_07`#103 "哇！又來了？！這陣勢也太大了！" (+5 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 (4264130) | 1 | 1652 (4, 0) | 2087 第五大隊十夫長 | 45 | - | ref |
| INIT_POP_1ST_02, INIT_POP_1ST_03, INIT_POP_1ST_04 (4264135, 4264138, 4264140) | 1 | 1653 (4, 0) | 2088 第五大隊弓鬥士 | 41 | - | ref |
| INIT_POP_2ST_01, INIT_POP_2ST_02 (4264377, 4264378) | 2 | 1653 (4, 0) | 2088 第五大隊弓鬥士 | 41 | - | ref |
| INIT_POP_2ST_03, INIT_POP_2ST_04 (4264380, 4264381) | 2 | 1654 (4, 0) | 1810 第五大隊繩鬥士 | 42 | - | ref |
| INIT_POP_2ST_05 (4264382) | 2 | 1655 (4, 213) | 2089 魔導先鋒重裝型 | 45 | - | ref |
| INIT_POP_2ST_06 (4264384) | 2 | 1657 (4, 214) | 269 魔導先鋒 | 44 | IMPERIALLEADER_GAIUSC408_BATTLETALK_05#101 | ref+text |
| INIT_POP_3ST_01, INIT_POP_3ST_02 (4264403, 4264404) | 3 | 1653 (4, 0) | 2088 第五大隊弓鬥士 | 41 | - | ref |
| INIT_POP_3ST_03, INIT_POP_3ST_04 (4264406, 4264407) | 3 | 1654 (4, 0) | 1810 第五大隊繩鬥士 | 42 | - | ref |
| INIT_POP_3ST_05, INIT_POP_3ST_06 (4264408, 4264411) | 3 | 1655 (4, 213) | 2089 魔導先鋒重裝型 | 45 | - | ref |
| INIT_POP_3ST_07 (4264412) | 3 | 1657 (4, 214) | 269 魔導先鋒 | 44 | IMPERIALLEADER_GAIUSC408_BATTLETALK_05#101 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4264062, 9) | BNpcBase 1651 (Battalion 0, ModelChara 0) | 雅・修朵拉 (REF candidate BNpcName 729) | SEQ_03#3, WEDGE_000_060#69 |
| INIT_P_POP_02 (4264069, 9) | BNpcBase 1650 (Battalion 0, ModelChara 0) | 伊達 (REF candidate BNpcName 619) | YSHTOLA_BATTLETALK_04#100, WEDGE_000_060#69 |
| INIT_P_POP_03 (4264070, 9) | BNpcBase 1656 (Battalion 0, ModelChara 0) | 畢格斯 (REF candidate BNpcName 1418) | QIB_TODO001#96, YSHTOLA_BATTLETALK_06#102 |

### QB63 - 66540 奪取魔導裝甲 (Lv 46) [2.0]
- territory: TerritoryType 308 (e0065, PlaceName 摩杜納, CFC 357, bg `ffxiv/lak_l1/fld/l1f1/level/l1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/63.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUsc604_01004'] ; Sapphire layer groups {'QB_GaiUsc604_001': 9} (REF) ; quest text sheet ['quest/010/GaiUsc604_01004'].
- quest-text battle rows (MEASURED, text sheet): `CID_BATTLETALK_01`#101 "我也來幫忙！ 要奪取魔導裝甲的話，就要先停止它的運作。"; `CID_BATTLETALK_02`#102 "稍微有點故障也沒關係。 幹掉這些礙事的帝國兵後，就集中攻擊魔導裝甲吧！"; `CID_BATTLETALK_04`#104 "喂喂，這對技術人員來說太辛苦了……"; `CID_BATTLETALK_05`#105 "魔導裝甲的能量輸出在提高？！ 小心了，被攻擊到的話會受重傷的！"; `CID_BATTLETALK_06`#106 "差不多了吧……在拆成廢鐵之前把它給停住！"; `CID_BATTLETALK_DEAD`#107 "抱歉……我太多管閒事了……"; `IMPERIALSOLDIER_GAIUSC604_A_BATTLETALK_03`#103 "發現有小隊正在交戰，我們也上！"; `QIB_TODO001`#100 "打倒魔導裝甲和帝國兵！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_OVER_BOOST=1286

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_ARC_01, INIT_POP_1_ARC_02 (4270002, 4270003) | 1 | 1989 (4, 0) | 2088 第五大隊弓鬥士 | 42 | - | ref |
| INIT_POP_1_LNC_01, INIT_POP_1_LNC_02 (4270007, 4270008) | 1 | 1990 (4, 0) | 1811 第五大隊騎士 | 42 | - | ref |
| INIT_POP_1_GLA_01 (4270011) | 1 | 1991 (4, 0) | 1809 第五大隊劍鬥士 | 42 | - | ref |
| INIT_POP_1_ARMOR_01 (4270036) | 1 | 1988 (4, 0) | 2092 魔導死神 | 46 | - | ref |
| INIT_POP_2_CNJ_01 (4270059) | 2 | 1992 (4, 0) | 2090 第五大隊醫護兵 | 42 | - | ref |
| INIT_POP_2_LNC_01 (4270060) | 2 | 1990 (4, 0) | 1811 第五大隊騎士 | 42 | - | ref |
| INIT_POP_2_ARC_01 (4270061) | 2 | 1989 (4, 0) | 2088 第五大隊弓鬥士 | 42 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_CID (4270049, 9) | BNpcBase 1987 (Battalion 0, ModelChara 0) | 希德 (REF candidate BNpcName 1486) | SEQ_03#3, SEQ_04#4 |

### QB64 - 66541 魔導兵器所見之夢 (Lv 46) [2.0]
- territory: TerritoryType 309 (e0066, PlaceName 摩杜納, CFC 358, bg `ffxiv/lak_l1/fld/l1f1/level/l1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/64.json` `sheet`).
- objective after the battle: None; resultSequence 5 (project file, client-sheet ToDo).
- quest native id ['GaiUsc605_01005'] ; Sapphire layer groups {'QB_GaiUsc605_001': 4} (REF) ; quest text sheet ['quest/010/GaiUsc605_01005'].
- quest-text battle rows (MEASURED, text sheet): `BIGGS_BATTLETALK_07`#128 "很好！沒有援兵，這些傢伙就是最後的了！"; `CID_BATTLETALK_02`#123 "這傢伙是我們負責修理的。 怎麼能讓你們給毀掉！"; `CID_BATTLETALK_DEAD`#129 "嗚……魔導裝甲就交給你們了！"; `QIB_TODO001`#121 "保護魔導裝甲並打倒帝國兵！"; `TEIKOKU_TAICHO_BATTLETALK_01`#122 "破壞那台魔導死神！ 阻止這些亂黨的陰謀！"; `WEDGE_BATTLETALK_03`#124 "有點不妙！快來保護魔導裝甲啊！"; `WEDGE_BATTLETALK_04`#125 "哇啊，魔導裝甲要被毀掉了！"; `WEDGE_BATTLETALK_05`#126 "糟糕了，不行了，要被弄壞了！" (+1 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 (4277127) | 1 | 1958 (4, 213) | 2089 魔導先鋒重裝型 | 46 | - | ref |
| INIT_POP_1ST_02 (4277134) | 1 | 1873 (4, 0) | 1810 第五大隊繩鬥士 | 42 | - | ref |
| INIT_POP_1ST_03 (4277135) | 1 | 1874 (4, 0) | 1811 第五大隊騎士 | 42 | - | ref |
| INIT_POP_1ST_04 (4277136) | 1 | 1875 (4, 0) | 1812 第五大隊拳鬥士 | 43 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4277157, 9) | BNpcBase 1877 (Battalion 0, ModelChara 2) | 魔導死神 (REF candidate BNpcName 2092) | TEIKOKU_TAICHO_BATTLETALK_01#122, IMPERIALCENTURION_000_708#103 |
| INIT_P_POP_02 (4277164, 9) | BNpcBase 1876 (Battalion 0, ModelChara 0) | 希德 (REF candidate BNpcName 1486) | BIGGS_000_043#81, BIGGS_000_706#101 |
| INIT_ENPC_01 (4277249, 8) | ENpc 1007075 | 威吉 (ENpcResident 1007075 (MEASURED TC sheet via Level.Object)) | BIGGS_000_090#89, CID_000_003#51 |
| INIT_ENPC_02 (4277250, 8) | ENpc 1007076 | 畢格斯 (ENpcResident 1007076 (MEASURED TC sheet via Level.Object)) | BIGGS_000_142#113, SEQ_10#10 |

### QB65 - 66057 逃離中央堡 (Lv 46) [2.0]
- territory: TerritoryType 305 (e0060, PlaceName 摩杜納, CFC 352, bg `ffxiv/lak_l1/fld/l1f1/level/l1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/65.json` `sheet`).
- objective after the battle: '和烏爾達哈飛艇坪的敏菲利亞對話'; resultSequence 6 (project file, client-sheet ToDo).
- quest native id ['ManFst407_00521'] ; Sapphire layer groups {'QB_GaiUsc606_001': 21} (REF) ; quest text sheet ['quest/005/ManFst407_00521'].
- quest-text battle rows (MEASURED, text sheet): `BIGGS_BATTLETALK_11`#271 "那是……新型的魔導裝甲嗎？！"; `BIGGS_BATTLETALK_DEAD`#278 "抱歉，我失敗了……"; `IMPERIALGUARD_MANFST407_C_BATTLETALK_10`#270 "可惡的入侵者，一定要將你們消滅掉！ 看我魔導巨兵的厲害！"; `IMPERIALSOLDIER_MANFST407_A_BATTLETALK_04`#264 "可惡，一定要抓住入侵者！"; `IMPERIALSOLDIER_MANFST407_B_BATTLETALK_05`#265 "全體人員做好緊急部署！ 不要放跑入侵者！"; `MINFILIA_BATTLETALK_01`#261 "你們……來救我們了啊！"; `MINFILIA_BATTLETALK_12`#272 "大家小心！"; `PAPALYMO_BATTLETALK_02`#263 "〔…〕！快把我們的繩子解開！" (+13 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SUMMON_PET_BNPC=1307, DEF_WEATHER_SUNY=2

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_1_EXC_LEADER (4278232) | 1 | 2169 (4, 0) | 2093 第五大隊副官 | 47 | - | ref |
| INIT_POP_1_1_LNC_01 (4278234) | 1 | 2170 (4, 0) | 1811 第五大隊騎士 | 46 | - | ref |
| INIT_POP_1_1_THM_01 (4278235) | 1 | 2171 (4, 0) | 1813 第五大隊旗手 | 46 | - | ref |
| INIT_POP_1_2_LNC_01 (4278298) | 1 | 2170 (4, 0) | 1811 第五大隊騎士 | 47 | - | ref |
| INIT_POP_1_2_CNJ_01 (4278300) | 1 | 2175 (4, 0) | 2090 第五大隊醫護兵 | 47 | - | ref |
| INIT_POP_1_2_GLA_01 (4278305) | 1 | 2176 (4, 0) | 1809 第五大隊劍鬥士 | 47 | - | ref |
| INIT_POP_2_1_LNC_01 (4278529) | 2 | 2170 (4, 0) | 1811 第五大隊騎士 | 46 | - | ref |
| INIT_POP_2_1_GLA_01 (4278538) | 2 | 2176 (4, 0) | 1809 第五大隊劍鬥士 | 46 | - | ref |
| INIT_POP_2_1_CNJ_01 (4278558) | 2 | 2175 (4, 0) | 2090 第五大隊醫護兵 | 46 | - | ref |
| INIT_POP_2_1_KIL_01 (4278569) | 2 | 2177 (4, 213) | 2089 魔導先鋒重裝型 | 47 | - | ref |
| INIT_POP_2_1_THM_01 (4278577) | 2 | 2171 (4, 0) | 1813 第五大隊旗手 | 46 | - | ref |
| INIT_POP_2_2_KIL_01, INIT_POP_2_2_KIL_02 (4285260, 4285261) | 2 | 2177 (4, 213) | 2089 魔導先鋒重裝型 | 47 | - | ref |
| INIT_POP_2_2_LNC_01 (4285274) | 2 | 2170 (4, 0) | 1811 第五大隊騎士 | 46 | - | ref |
| INIT_POP_2_2_THM_01, INIT_POP_2_2_THM_02 (4285278, 4285317) | 2 | 2171 (4, 0) | 1813 第五大隊旗手 | 46 | - | ref |
| INIT_POP_2_2_TOOL_01, INIT_POP_2_2_TOOL_02, INIT_POP_2_2_TOOL_03 (4286888, 4286889, 4286891) | 2 | 2179 (4, 1287) | 2094 魔導結界產生器 | 46 | - | ref |
| INIT_POP_2_3_STL_03 (4287242) | 2 | 2178 (4, 253) | 297 魔導巨兵 | 48 | IMPERIALGUARD_MANFST407_C_BATTLETALK_10#270 | ref+text |
| INIT_POP_2_2_CNJ_03 (4287243) | 2 | 2180 (4, 0) | 2093 第五大隊副官 | 47 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1_BIGGS (4278226, 9) | BNpcBase 2172 (Battalion 0, ModelChara 0) | 畢格斯 (REF candidate BNpcName 1418) | CID_000_021#69, SEQ_04#4 |
| INIT_P_POP_1_ARMOR_WEDGE (4278227, 9) | BNpcBase 2173 (Battalion 0, ModelChara 0) | 威吉 (REF candidate BNpcName 1502) | BIGGS_000_768#176, CID_000_021#69 |
| INIT_P_POP_1_PAPALYMO (4278239, 9) | BNpcBase 2044 (Battalion 0, ModelChara 0) | 帕帕力莫 (REF candidate BNpcName 620) | QIB_TODO003#258, 300190_YDA#182 |
| INIT_P_POP_1_URIANGER (4278243, 9) | BNpcBase 2045 (Battalion 0, ModelChara 0) | 尤里安傑 (REF candidate BNpcName 1492) | QIB_TODO003#258 |
| INIT_ENPC_1_MINFILIA (4278275, 8) | ENpc 1007077 | 敏菲利亞 (ENpcResident 1007077 (MEASURED TC sheet via Level.Object)) | QIB_TODO001#259, 000100_LIVIA#103 |
| INIT_ENPC_1_TATARU (4278277, 8) | ENpc 1007078 | 塔塔露 (ENpcResident 1007078 (MEASURED TC sheet via Level.Object)) | WEDGE_BATTLETALK_DEAD#277, WEDGE_000_704#138 |
| INIT_ENPC_2_MINFILIA (4288517, 8) | ENpc 1007080 | 敏菲利亞 (ENpcResident 1007080 (MEASURED TC sheet via Level.Object)) | QIB_TODO001#259, 000100_LIVIA#103 |
| INIT_ENPC_2_TATARU (4288518, 8) | ENpc 1007081 | 塔塔露 (ENpcResident 1007081 (MEASURED TC sheet via Level.Object)) | WEDGE_BATTLETALK_DEAD#277, WEDGE_000_704#138 |
| INIT_ENPC_2_BIGGS (4288515, 8) | ENpc 1007079 | 畢格斯 (ENpcResident 1007079 (MEASURED TC sheet via Level.Object)) | CID_000_021#69, SEQ_04#4 |
| INIT_P_POP_2_PAPALYMO (4278513, 9) | BNpcBase 2044 (Battalion 0, ModelChara 0) | 帕帕力莫 (REF candidate BNpcName 620) | QIB_TODO003#258, 300190_YDA#182 |
| INIT_P_POP_2_URIANGER (4278521, 9) | BNpcBase 2045 (Battalion 0, ModelChara 0) | 尤里安傑 (REF candidate BNpcName 1492) | QIB_TODO003#258 |
| INIT_P_POP_PET (4308235, 9) | BNpcBase 2174 (Battalion 0, ModelChara 412) | 卡邦庫爾-琥珀石 (REF candidate BNpcName 2095) | - |
| INIT_ENPC_POP_URIANGER (4307929, 8) | ENpc 1007084 | 尤里安傑 (ENpcResident 1007084 (MEASURED TC sheet via Level.Object)) | QIB_TODO003#258 |
| INIT_ENPC_POP_PAPALYMO (4307930, 8) | ENpc 1007083 | 帕帕力莫 (ENpcResident 1007083 (MEASURED TC sheet via Level.Object)) | QIB_TODO003#258, 300190_YDA#182 |

### QB66 - 66585 責任與使命 (Lv 30) [2.0]
- territory: TerritoryType 310 (e0067, PlaceName 東拉諾西亞, CFC 359, bg `ffxiv/sea_s1/fld/s1f3/level/s1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/66.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobWar300_01049'] ; Sapphire layer groups {'QB_ClsWar300_001': 9, 'QB_ClsWar300_002': 13} (REF) ; quest text sheet ['quest/010/JobWar300_01049'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_SOLKWYB_BATTLETALK_01`#83 "對不起……扯你後腿了……"; `QIB_001_TODO_1`#82 "消滅聚集而來的瘋狂恐龜！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_ADAMANT_01, INIT_POP_1_ADAMANT_02, INIT_POP_1_ADAMANT_03 (4299990, 4299991, 4299992) | 1 | 1719 (4, 95) | 1936 瘋狂恐龜 | 30 | QIB_001_TODO_1#82 | ref+text |
| INIT_POP_2_ADAMANT_01, INIT_POP_2_ADAMANT_02 (4299995, 4299997) | 2 | 1719 (4, 95) | 1936 瘋狂恐龜 | 30 | QIB_001_TODO_1#82 | ref+text |
| INIT_POP_2_JLYFISH_01, INIT_POP_2_JLYFISH_02, INIT_POP_2_JLYFISH_03, INIT_POP_2_JLYFISH_04 (4299999, 4300001, 4300006, 4300007) | 2 | 1721 (4, 280) | 361 鮮血濱鈴水母 | 29 | - | ref |
| INIT_POP_3_ADAMANT_BOSS (4300009) | boss | 1720 (4, 95) | 1937 瘋狂帝龜 | 32 | - | ref |
| INIT_POP_3_ADAMANT_01, INIT_POP_3_ADAMANT_02, INIT_POP_3_ADAMANT_03, INIT_POP_3_ADAMANT_04 (4300010, 4300011, 4300012, 4300013) | 3 | 1719 (4, 95) | 1936 瘋狂恐龜 | 30 | QIB_001_TODO_1#82 | ref+text |
| INIT_POP_4_JLYFISH_01, INIT_POP_4_JLYFISH_02, INIT_POP_4_JLYFISH_03, INIT_POP_4_JLYFISH_04 (4300014, 4300015, 4300016, 4300017) | 4 | 1721 (4, 280) | 361 鮮血濱鈴水母 | 29 | - | ref |
| INIT_POP_4_ELEMENT_01 (4300018) | 4 | 1722 (4, 383) | 1939 瘋狂風元精 | 30 | - | ref |
| INIT_POP_4_ADAMANT_01, INIT_POP_4_ADAMANT_02, INIT_POP_4_ADAMANT_03 (4300121, 4300122, 4300123) | 4 | 1719 (4, 95) | 1936 瘋狂恐龜 | 30 | QIB_001_TODO_1#82 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_SOLUKU_01 (4299987, 9) | BNpcBase 1723 (Battalion 0, ModelChara 0) | 祝福人 索爾克維布 (REF candidate BNpcName 824) | - |
| INIT_P_POP_KYURIOUS_01 (4300008, 9) | BNpcBase 1724 (Battalion 0, ModelChara 0) | 極北戰士 居里斯・高吉 (REF candidate BNpcName 1391) | - |
| INIT_P_POP_SOLUKU_02 (4333234, 9) | BNpcBase 1723 (Battalion 0, ModelChara 0) | 祝福人 索爾克維布 (REF candidate BNpcName 824) | - |

### QB67 - 66590 頂級戰士 (Lv 50) [2.0]
- territory: TerritoryType 311 (e0068, PlaceName 東拉諾西亞, CFC 360, bg `ffxiv/sea_s1/fld/s1f3/level/s1f3`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/67.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobWar500_01054'] ; Sapphire layer groups {'QB_JobWar_500_001': 10, 'QB_JobWar_500_002': 14, 'QB_JobWar_500_003': 28} (REF) ; quest text sheet ['quest/010/JobWar500_01054'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_CURIOUSGORGE_BATTLETALK_01`#100 "〔…〕……你也給我消失吧！"; `QIB_001_CURIOUSGORGE_BATTLETALK_03`#101 "嗚喔喔喔……我的體內好像有魔物在肆虐！ 抵、抵抗不住了……要被完全吞噬了！"; `QIB_001_CURIOUSGORGE_BATTLETALK_04`#102 "啊——〔…〕。 這樣下去的話，我會把你……"; `QIB_001_GUARD_A_BATTLETALK_DEAD`#98 "抱歉……身為治療者，我居然先倒下了……"; `QIB_001_GUARD_B_BATTLETALK_DEAD`#99 "嗚……接下來就交給你了。"; `QIB_001_TODO_1`#96 "討伐來襲的魔物！"; `QIB_001_TODO_2`#97 "打倒居里斯・高吉！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_A_01 .. INIT_POP_1ST_A_05 (5) (4272556..4272560) | 1 | 1725 (4, 96) | 1863 興奮的盜龍 | 48 | - | ref |
| INIT_POP_2ND_B_01, INIT_POP_2ND_B_02 (4272579, 4272580) | 2 | 1725 (4, 96) | 1863 興奮的盜龍 | 48 | - | ref |
| INIT_POP_2ND_B_03, INIT_POP_2ND_B_04, INIT_POP_2ND_B_05 (4272581, 4272582, 4272583) | 2 | 1728 (4, 39) | 1941 衝壁鳥 | 48 | - | ref |
| INIT_POP_BOSS (4273307) | boss | 1588 (4, 0) | 1391 極北戰士 居里斯・高吉 | 50 | - | ref |
| INIT_POP_3RD_C_01 .. INIT_POP_3RD_C_13 (13) (4273323..4273344) | 3 | 1589 (4, 79) | 1392 原初的勇猛 | 50 | - | ref |
| INIT_POP_4TH_D_01 .. INIT_POP_4TH_D_11 (11) (4273694..4273708) | 4 | 1590 (4, 80) | 1393 原初的憤怒 | 50 | - | ref |
| INIT_POP_4TH_C_01 .. INIT_POP_4TH_C_17 (17) (4273709..4302590) | 4 | 1589 (4, 79) | 1392 原初的勇猛 | 50 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_01 (4329195, 9) | BNpcBase 2247 (Battalion 0, ModelChara 0) | 葡萄酒港自警團團長 (REF candidate BNpcName 2185) | SEQ_02#2, SEQ_03#3 |
| INIT_P_POP_02 (4272571, 9) | BNpcBase 1726 (Battalion 0, ModelChara 0) | 自警團槍術士 (REF candidate BNpcName 2186) | - |
| INIT_P_POP_03 (4272573, 9) | BNpcBase 1727 (Battalion 0, ModelChara 0) | 自警團槍術士 (REF candidate BNpcName 2186) | - |
| INIT_ENPC_POP_01 (4274643, 8) | ENpc 1007303 | - (ENpcResident 1007303 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_POP_02 (4274644, 8) | ENpc 1007304 | - (ENpcResident 1007304 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_POP_03 (4322368, 8) | ENpc 1007326 | 布羅肯・馬烏恩坦 (ENpcResident 1007326 (MEASURED TC sheet via Level.Object)) | CURIOUSGORGE_000_024#63 |
| INIT_ENPC_POP_04 (4322688, 8) | ENpc 1007327 | 薩拉 (ENpcResident 1007327 (MEASURED TC sheet via Level.Object)) | - |

### QB68 - 66595 各懷異心 (Lv 45) [2.0]
- territory: TerritoryType 312 (e0069, PlaceName 南薩納蘭, CFC 361, bg `ffxiv/wil_w1/fld/w1f4/level/w1f4`); LevelSync 49, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/68.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobPld451_01059'] ; Sapphire layer groups {'QB_JobPld451_001': 5} (REF) ; quest text sheet ['quest/010/JobPld451_01059'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_JENLYNS_BATTLETALK_01`#82 "背叛銀胄團，就等同於背叛烏爾達哈王家！ 你罪惡滔天，只得以死贖罪！"; `QIB_001_JENLYNS_BATTLETALK_02`#83 "身為銀胄團的騎士，真是太丟臉了！ 使用戰技竟還不如背離騎士之道的人！"; `QIB_001_JENLYNS_BATTLETALK_03`#84 "你的死是挽回銀胄團威嚴的第一步！ 我一定要打倒你，這是總長的使命！"; `QIB_001_TODO_1`#81 "打倒杰林斯！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_JENLINCE_01 (4296937) | boss | 1663 (4, 0) | 1421 秋水劍 杰林斯 | 45 | - | ref |
| INIT_POP_1_B_TYPE_GLA_01, INIT_POP_1_B_TYPE_GLA_02, INIT_POP_1_B_TYPE_GLA_03 (4296942, 4296943, 4296944) | 1 | 1665 (4, 0) | 1912 銀胄團侍從騎士 | 40 | - | ref |
| INIT_POP_1_A_TYPE_GLA_01 (4296945) | 1 | 1664 (4, 0) | 1911 銀胄團近衛騎士 | 41 | - | ref |

### QB69 - 66596 高舉騎士的聖劍 (Lv 50) [2.0]
- territory: TerritoryType 313 (e0070, PlaceName 庫爾札斯中央高地, CFC 362, bg `ffxiv/roc_r1/fld/r1f1/level/r1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/69.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['JobPld500_01060'] ; Sapphire layer groups {'QB_JobPld500_001': 16} (REF) ; quest text sheet ['quest/010/JobPld500_01060'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_JENLYNS_BATTLETALK_01`#100 "竟然召喚出了虛無界的妖異…… 看來為了消滅我們，共和派也費了一番苦心啊。"; `QIB_001_JENLYNS_BATTLETALK_03`#102 "戰勝了敵人…… 但對方是共和派……不會這麼簡單就結束的。"; `QIB_001_JENLYNS_BATTLETALK_06`#105 "索爾克扎吉爾……這魔法陣到底是……"; `QIB_001_JENLYNS_BATTLETALK_09`#109 "唔……果然有術士藏在附近！"; `QIB_001_JENLYNS_BATTLETALK_12`#114 "從魔法陣裡召喚出了魔物？！ 再這樣下去我們也要撐不住了！"; `QIB_001_JENLYNS_BATTLETALK_DEAD`#117 "索爾克扎吉爾……對不起……"; `QIB_001_SOLKZAGYL_BATTLETALK_02`#101 "驅散蠍毒，開拓我們的騎士之道！"; `QIB_001_SOLKZAGYL_BATTLETALK_04`#103 "召喚虛無界的妖異的人…… 肯定就在這附近窺探著我們。" (+13 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_STAR_MAP=1116

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_OGA_01 (4293477) | 1 | 1559 (4, 189) | 1892 操縱之魔 | 50 | - | ref |
| INIT_POP_1_ARLIMAN_01 (4293479) | 1 | 1564 (4, 167) | 1897 操縱之眼 | 50 | - | ref |
| INIT_POP_2_PGL_SAKATU_01, INIT_POP_2_PGL_SAKATU_02, INIT_POP_2_PGL_SAKATU_03 (4293524, 4293525, 4293526) | 2 | 1562 (4, 0) | 1895 毒尾暗殺者 | 47 | - | ref |
| INIT_POP_3_PGL_SAKATU_01, INIT_POP_3_PGL_SAKATU_02, INIT_POP_3_PGL_SAKATU_03 (4293534, 4293535, 4293536) | 3 | 1562 (4, 0) | 1895 毒尾暗殺者 | 47 | - | ref |
| INIT_POP_3_GLA_SAKATU_01, INIT_POP_3_GLA_SAKATU_02 (4293547, 4293548) | 3 | 1560 (4, 0) | 1893 毒尾慘殺者 | 50 | - | ref |
| INIT_POP_3_BOSS_SAKATU_01 (4293553) | boss | 1561 (4, 0) | 1894 毒尾刺客首領 | 50 | - | ref |
| INIT_POP_4_PGL_SAKATU_01, INIT_POP_4_PGL_SAKATU_02, INIT_POP_4_PGL_SAKATU_03 (4293994, 4293995, 4293996) | 4 | 1562 (4, 0) | 1895 毒尾暗殺者 | 47 | - | ref |
| INIT_POP_4_SUMMON_MAMONJIN_01 (4293997) | 4 | 2229 (4, 541) | 2145 不淨的魔法陣 | 50 | - | ref |
| INIT_POP_4_DETHEGAIZE_01 (4293999) | 4 | 2228 (4, 233) | 2144 維拉爾 | 50 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_SOLKIZAGIL_01 (4293473, 9) | BNpcBase 1557 (Battalion 0, ModelChara 0) | 忠勇的索爾克札吉爾 (REF candidate BNpcName 1808) | - |
| INIT_P_POP_JENLINCE_01 (4293474, 9) | BNpcBase 1558 (Battalion 0, ModelChara 0) | 秋水劍 杰林斯 (REF candidate BNpcName 1421) | - |
| INIT_P_POP_SOLKIZAGIL_02 (4293791, 9) | BNpcBase 1557 (Battalion 0, ModelChara 0) | 忠勇的索爾克札吉爾 (REF candidate BNpcName 1808) | - |
| INIT_P_POP_JENLINCE_02 (4293788, 9) | BNpcBase 1558 (Battalion 0, ModelChara 0) | 秋水劍 杰林斯 (REF candidate BNpcName 1421) | - |
| INIT_P_POP_JENLINCE_03 (4302195, 9) | BNpcBase 1558 (Battalion 0, ModelChara 0) | 秋水劍 杰林斯 (REF candidate BNpcName 1421) | - |
| INIT_P_POP_SOLKIZAGIL_03 (4302196, 9) | BNpcBase 1557 (Battalion 0, ModelChara 0) | 忠勇的索爾克札吉爾 (REF candidate BNpcName 1808) | - |
| INIT_P_POP_STAR_MAP_TARGET (4323575, 9) | BNpcBase 2201 (Battalion 0, ModelChara 480) | - (REF candidate BNpcName 0) | - |

### QB70 - 66597 亡國的雷鳴 (Lv 30) [2.0]
- territory: TerritoryType 314 (e0071, PlaceName 中薩納蘭, CFC 363, bg `ffxiv/wil_w1/fld/w1f2/level/w1f2`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/70.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobMnk300_01061'] ; Sapphire layer groups {'QB_JobMnk300_001': 10} (REF) ; quest text sheet ['quest/010/JobMnk300_01061'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ERIK_BATTLETALK_01`#102 "趕快擊垮它們，趕快完成測量。"; `QIB_001_ERIK_BATTLETALK_02`#103 "很好，就是這樣！ 收集到的數據越來越多！"; `QIB_001_ERIK_BATTLETALK_03`#104 "棘手的魔物出現了，這才是古戰場！！ 上吧，好好工作！"; `QIB_001_ERIK_BATTLETALK_04`#105 "哦哦哦！這可真有意思……獲得了寶貴的測量值。"; `QIB_001_TODO_1`#101 "集中討伐小頑童！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_IMP_01 .. INIT_POP_1_IMP_06 (6) (4306246..4306251) | 1 | 2069 (4, 63) | 1962 逃亡小頑童 | 26 | - | ref |
| INIT_POP_2_IMP_BOSS_01 (4306253) | boss | 2068 (4, 63) | 1961 拉比蘇 | 30 | - | ref |
| INIT_POP_3_MASEKIKUN_01, INIT_POP_3_MASEKIKUN_02, INIT_POP_3_MASEKIKUN_03 (4306259, 4306260, 4306261) | 3 | 2070 (4, 110) | 1963 希拉狄哈魔石精 | 26 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_POP_1_ERIC_01 (4306244, 8) | ENpc 1007310 | 艾里克 (ENpcResident 1007310 (MEASURED TC sheet via Level.Object)) | ERIK_000_020#59, GAGARUNA_000_000#48 |

### QB71 - 66602 廢王的回歸 (Lv 50) [2.0]
- territory: TerritoryType 315 (e0072, PlaceName 摩杜納, CFC 364, bg `ffxiv/lak_l1/fld/l1f1/level/l1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/71.json` `sheet`).
- objective after the battle: None; resultSequence 1 (project file, client-sheet ToDo).
- quest native id ['JobMnk500_01066'] ; Sapphire layer groups {'QB_JOBMNK_500_001': 6} (REF) ; quest text sheet ['quest/010/JobMnk500_01066'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#132 "打倒維達蓋爾特！"; `QIB_001_WIDARGELT_BATTLETALK_01`#133 "和你進行殊死搏鬥，我的脈輪一定會打開！ 為了阿拉米格的人民……把你的生命獻給我！"; `QIB_001_WIDARGELT_BATTLETALK_02`#134 "看來你的第七脈輪也快要打開了……"; `QIB_001_WIDARGELT_BATTLETALK_04`#135 "但會獲得打開第七脈輪力量的人，是我！ 不會讓給你的，一切都是為了祖國阿拉米格！！"; `QIB_001_WIDARGELT_BATTLETALK_05`#136 "托你的福，我已經習慣了應對體內湧出的氣。 差不多做個了斷吧！"; `QIB_001_WIDARGELT_BATTLETALK_06`#137 "哈哈哈，啊……多麼強大的力量！ 我的氣做成的子彈……和我一樣，會一直執著地追著你"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_ENERGY_SUMMON=1094, DEF_ACTION_CHACKRA=1310

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4268988) | boss | 1600 (4, 0) | 1416 紫電 維達蓋爾特 | 50 | - | ref |
| INIT_POP_1ST_A_01 (4268991) | 1 | 1602 (4, 0) | 1903 阿拉米格槍兵 | 41 | - | ref |
| INIT_POP_1ST_B_01 (4268992) | 1 | 1603 (4, 0) | 1904 阿拉米格弓兵 | 41 | - | ref |
| INIT_POP_1ST_C_01 (4268993) | 1 | 1604 (4, 0) | 1905 阿拉米格斧兵 | 41 | - | ref |
| INIT_POP_1ST_D_01 (4268994) | 1 | 1605 (4, 0) | 1906 阿拉米格薩滿 | 41 | - | ref |
| INIT_POP_2ND_ENERGIE_01 (4269009) | 2 | 1601 (4, 389) | 2204 波動彈 | 50 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_FOR_BUFF_ACTION (4307688, 9) | BNpcBase 2161 (Battalion 0, ModelChara 480) | - (REF candidate BNpcName 0) | - |

### QB72 - 66608 蒼天之龍騎士 (Lv 50) [2.0]
- territory: TerritoryType 316 (e0073, PlaceName 庫爾札斯中央高地, CFC 365, bg `ffxiv/roc_r1/fld/r1f1/level/r1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/72.json` `sheet`).
- objective after the battle: None; resultSequence 1 (project file, client-sheet ToDo).
- quest native id ['JobDrg500_01072'] ; Sapphire layer groups {'QB_JobDrg500_001': 8} (REF) ; quest text sheet ['quest/010/JobDrg500_01072'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ALBERIC_BATTLETALK_02`#88 "住手！ 同一時代的兩個蒼天之龍騎士怎麼能以槍相向！"; `QIB_001_ALBERIC_BATTLETALK_06`#92 "艾斯蒂尼安，別被仇恨吞噬！ 回想起你的正義之心！不是對槍發過誓嗎！"; `QIB_001_ESTINIEN_BATTLETALK_01`#87 "到底誰才是真正的蒼天之龍騎士…… 就讓我們分個勝負吧！"; `QIB_001_ESTINIEN_BATTLETALK_03`#89 "哼，龍眼的力量嗎……有意思。 既然使用的是相同的力量…… 那就要看誰的本領更高強"; `QIB_001_ESTINIEN_BATTLETALK_04`#90 "全力上！〔…〕！"; `QIB_001_ESTINIEN_BATTLETALK_05`#91 "力量……力量不夠……龍眼，再多賜些力量給我！ 讓我能夠破壞這一切！"; `QIB_001_TODO_1`#86 "打倒艾斯蒂尼安！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_DRAGON_BLESS=1063, DEF_ACTION_DRAGON_DIVE=1064

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_ESTINIAN_01 (4287051) | 1 | 1591 (4, 0) | 0  | 50 | - | ref-name0 |
| INIT_POP_2_DRGON_HEART_01 (4287059) | 2 | 1593 (0, 480) | 0  | 50 | - | ref-name0 helper? battalion 0? |
| INIT_POP_3_DRAGON_POWER_02 .. INIT_POP_3_DRAGON_POWER_07 (6) (4287079..4287087) | 3 | 1592 (4, 80) | 0  | 49 | - | ref-name0 |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_POP_ALBERIC (4287046, 8) | ENpc 1007307 | 雅伯里克 (ENpcResident 1007307 (MEASURED TC sheet via Level.Object)) | SYSTEM_100_002#85, ESTINIEN_000_010#51 |

### QB73 - 66612 勸誘的迷霧，陰沉的門扉 (Lv 45) [2.0]
- territory: TerritoryType 317 (e0074, PlaceName 黑衣森林南部林區, CFC 366, bg `ffxiv/fst_f1/fld/f1f3/level/f1f3`); LevelSync 49, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/73.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobBlm450_01076'] ; Sapphire layer groups {'QB_JobBlm450_001_01': 10, 'QB_JobBlm450_001_02': 14, 'QB_JobBlm450_001_03': 14} (REF) ; quest text sheet ['quest/010/JobBlm450_01076'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_DAZA_BATTLETALK_01`#85 "妖霧中 會出現 妖異！ 快用 黑魔法 將其消滅！"; `QIB_001_DAZA_BATTLETALK_02`#86 "感覺變得 危險 起來了。 小心啊 〔…〕！"; `QIB_001_DAZA_BATTLETALK_03`#87 "妖異的 數量 增加了！ 有點 顧不 過來了。"; `QIB_001_DAZA_BATTLETALK_04`#88 "再 加把勁啊！ 〔…〕 堅持住！"; `QIB_001_DAZA_BATTLETALK_05`#89 "被 幹掉了！ 對不起 接下來 交給你了。"; `QIB_001_TODO_1`#84 "驅散妖霧！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_VOID_01 .. INIT_POP_1_VOID_05 (5) (4294980..4294985) | 1 | 1713 (4, 535) | 2096 虛無裂痕 | 44 | - | ref |
| INIT_POP_1_DMN_01, INIT_POP_1_DMN_02 (4294986, 4294987) | 1 | 1712 (4, 19) | 1931 虛無破壞魔 | 45 | - | ref |
| INIT_POP_1_GST_01, INIT_POP_1_GST_02, INIT_POP_1_GST_03 (4294988, 4294989, 4294990) | 1 | 1715 (4, 265) | 1933 虛無回聲 | 44 | - | ref |
| INIT_POP_2_VOID_01 .. INIT_POP_2_VOID_07 (7) (4294992..4294998) | 2 | 1713 (4, 535) | 2096 虛無裂痕 | 44 | - | ref |
| INIT_POP_2_DMN_01, INIT_POP_2_DMN_02, INIT_POP_2_DMN_03 (4295000, 4295001, 4295002) | 2 | 1712 (4, 19) | 1931 虛無破壞魔 | 45 | - | ref |
| INIT_POP_2_GST_01, INIT_POP_2_GST_02, INIT_POP_2_GST_03, INIT_POP_2_GST_04 (4295003, 4295004, 4295005, 4295006) | 2 | 1715 (4, 265) | 1933 虛無回聲 | 44 | - | ref |
| INIT_POP_3_VOID_01 .. INIT_POP_3_VOID_07 (7) (4295008..4295014) | 3 | 1713 (4, 535) | 2096 虛無裂痕 | 44 | - | ref |
| INIT_POP_3_DGAZE_01, INIT_POP_3_DGAZE_02, INIT_POP_3_DGAZE_03 (4295015, 4295016, 4295017) | 3 | 1714 (4, 233) | 1932 虛無暴君 | 45 | - | ref |
| INIT_POP_3_GST_01, INIT_POP_3_GST_02, INIT_POP_3_GST_03, INIT_POP_3_GST_04 (4295018, 4295019, 4295020, 4295021) | 3 | 1715 (4, 265) | 1933 虛無回聲 | 44 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_DAZA_01 (4294979, 9) | BNpcBase 1711 (Battalion 0, ModelChara 5) | 第269團募緣修士 韃札 (REF candidate BNpcName 1453) | - |

### QB74 - 66614 黑魔的引導，法師的真實 (Lv 50) [2.0]
- territory: TerritoryType 318 (e0075, PlaceName 南薩納蘭, CFC 367, bg `ffxiv/wil_w1/fld/w1f4/level/w1f4`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/74.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['JobBlm500_01078'] ; Sapphire layer groups {'QB_JobBlm500_001': 7} (REF) ; quest text sheet ['quest/010/JobBlm500_01078'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_DAZA_BATTLETALK_DEAD`#140 "〔…〕 對不起。 我被 幹掉了。"; `QIB_001_DOZOLMELOC_BATTLETALK_DEAD`#139 "可惡啊！ 對不起！〔…〕！"; `QIB_001_KAZAGGCHAH_BATTLETALK_DEAD`#138 "……悔恨至極。 接下來就拜託你了……朋友。"; `QIB_001_QUQURUKA_BATTLETALK_01`#134 "來吧，新生的黑魔道士啊！ 用你的破壞之力，制裁我的罪過吧！"; `QIB_001_QUQURUKA_BATTLETALK_05`#135 "呃……虛無界之門敞開過大了嗎…… 竟然跑出了其他的妖異！"; `QIB_001_QUQURUKA_BATTLETALK_06`#136 "拜託了……新生的黑魔道士啊…… 用你的魔力破壞虛無界之門吧……"; `QIB_001_QUQURUKA_BATTLETALK_07`#137 "就快、就快……結束了！ 〔…〕，用你的破壞之力將這一切終結！"; `QIB_001_TODO_1`#133 "打倒巴巴妥司！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_BOSS (4278139) | boss | 1575 (4, 217) | 2100 巴巴妥司 | 50 | QIB_001_TODO_1#133, LALAI_000_044#70, LALAI_000_045#71 | ref+text |
| INIT_POP_2ND_VOIDGATE_A (4278142) | 2 | 2245 (4, 536) | 2097 虛無界之門 | 50 | QIB_001_QUQURUKA_BATTLETALK_05#135, QIB_001_QUQURUKA_BATTLETALK_06#136, LALAI_000_045#71 | ref+text |
| INIT_POP_2ND_VOIDGATE_B (4278143) | 2 | 2245 (4, 536) | 2097 虛無界之門 | 50 | QIB_001_QUQURUKA_BATTLETALK_05#135, QIB_001_QUQURUKA_BATTLETALK_06#136, LALAI_000_045#71 | ref+text |
| INIT_POP_3RD_VOIDGATE_C (4278156) | 3 | 2245 (4, 536) | 2097 虛無界之門 | 50 | QIB_001_QUQURUKA_BATTLETALK_05#135, QIB_001_QUQURUKA_BATTLETALK_06#136, LALAI_000_045#71 | ref+text |
| INIT_POP_3RD_C_01_RANDOM_POP (4278157) | 3 | 1581 (4, 19) | 2103 虛無號手 | 50 | - | ref |
| INIT_POP_2ND_A_01_RANDOM_POP (4278336) | 2 | 1579 (4, 79) | 2101 虛無燈火 | 48 | - | ref |
| INIT_POP_2ND_B_01_RANDOM_POP (4278337) | 2 | 1580 (4, 80) | 2102 暗黑電漿體 | 48 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_A_01 (4278135, 9) | BNpcBase 1578 (Battalion 0, ModelChara 5) | 第269團募緣修士 韃札 (REF candidate BNpcName 1453) | - |
| INIT_P_POP_1ST_B_01 (4278137, 9) | BNpcBase 1577 (Battalion 0, ModelChara 4) | 樂觀的德佐爾・梅羅克 (REF candidate BNpcName 2099) | - |
| INIT_P_POP_1ST_C_01 (4278138, 9) | BNpcBase 1576 (Battalion 0, ModelChara 3) | 孤高的卡札古・春 (REF candidate BNpcName 2098) | - |
| INIT_ENPC_POP_01 (4284477, 8) | ENpc 1007306 | 庫庫魯卡 (ENpcResident 1007306 (MEASURED TC sheet via Level.Object)) | DOZOLMELOC_000_151#116, KAZAGGCHAH_000_140#112 |

### QB75 - 66615 偉人的後繼者 (Lv 30) [2.0]
- territory: TerritoryType 319 (e0076, PlaceName 黑衣森林中央林區, CFC 368, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/75.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobWhm300_01079'] ; Sapphire layer groups {'QB_JobWhm300_001': 20} (REF) ; quest text sheet ['quest/010/JobWhm300_01079'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ARUHNSENNA_BATTLETALK_02`#87 "冒險者，請別妨礙我。"; `QIB_001_ARUHNSENNA_BATTLETALK_06`#90 "為什麼……我會…… 在、在此倒下……"; `QIB_001_RAYAOSENNA_BATTLETALK_01`#86 "長老樹在拒絕我們靠近， 並指使魔物對付我們？！"; `QIB_001_RAYAOSENNA_BATTLETALK_03`#88 "總之先減少魔物的數量吧！"; `QIB_001_RAYAOSENNA_BATTLETALK_04`#89 "大意了…… 沒想到結果會變成這樣……"; `QIB_001_TODO_1`#85 "打倒魔物群！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_TRANT_01 (4293124) | boss | 1674 (4, 22) | 11 禍蛛蠍 | 31 | - | ref |
| INIT_POP_1_RPT_01, INIT_POP_1_RPT_02, INIT_POP_1_RPT_03 (4293129, 4293131, 4293132) | 1 | 1678 (4, 97) | 130 森疾龍 | 30 | - | ref |
| INIT_POP_1_FLY_01, INIT_POP_1_FLY_02, INIT_POP_1_FLY_03, INIT_POP_1_FLY_04 (4293133, 4293134, 4293135, 4293136) | 1 | 1680 (4, 59) | 201 飛蠅雲 | 27 | - | ref |
| INIT_POP_2_SLUG_01, INIT_POP_2_SLUG_02, INIT_POP_2_SLUG_03 (4293144, 4293145, 4293149) | 2 | 1677 (4, 51) | 40 森林兔蝓 | 29 | - | ref |
| INIT_POP_2_FLY_01, INIT_POP_2_FLY_02 (4293146, 4293147) | 2 | 1680 (4, 59) | 201 飛蠅雲 | 27 | - | ref |
| INIT_POP_2_RPT_01 (4293148) | 2 | 1678 (4, 97) | 130 森疾龍 | 30 | - | ref |
| INIT_POP_3_WATER_ERMNT_01, INIT_POP_3_WATER_ERMNT_02, INIT_POP_3_WATER_ERMNT_03 (4293151, 4293152, 4293156) | 3 | 1679 (4, 385) | 56 水元精 | 30 | - | ref |
| INIT_POP_3_FLY_01, INIT_POP_3_FLY_02 (4293153, 4293154) | 3 | 1680 (4, 59) | 201 飛蠅雲 | 27 | - | ref |
| INIT_POP_3_RPT_01 (4293155) | 3 | 1678 (4, 97) | 130 森疾龍 | 30 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_RAYAO_01 (4293115, 9) | BNpcBase 1675 (Battalion 0, ModelChara 0) | 拉雅・奧・神納 (REF candidate BNpcName 1422) | ESUMIYAN_000_002#50, RAYAOSENNA_000_030#71 |
| INIT_P_POP_ARUN_01 (4293116, 9) | BNpcBase 1676 (Battalion 0, ModelChara 0) | 阿・盧恩・神納 (REF candidate BNpcName 1423) | ESUMIYAN_000_002#50 |

### QB76 - 66620 鎮撫的儀式 (Lv 50) [2.0]
- territory: TerritoryType 320 (e0077, PlaceName 黑衣森林中央林區, CFC 369, bg `ffxiv/fst_f1/fld/f1f1/level/f1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/76.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobWhm500_01084'] ; Sapphire layer groups {'QB_JobWhm500_001': 33} (REF) ; quest text sheet ['quest/010/JobWhm500_01084'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ARUHNSENNA_BATTLETALK_07`#114 "快點……快點治癒長老樹！ 集中精神治癒長老樹！"; `QIB_001_ARUHNSENNA_BATTLETALK_DEAD`#112 "接下來的就拜託了…… 沒幫上忙……對不起……"; `QIB_001_ATOWACANT_BATTLETALK_01`#107 "現在寄宿於長老樹的大聖靈聽不到我們的聲音！ 大聖靈因森林受到的損害和憤怒，失去了"; `QIB_001_ATOWACANT_BATTLETALK_02`#108 "我來保護你們！ 你們集中精神治癒長老樹！"; `QIB_001_ATOWACANT_BATTLETALK_04`#110 "各位加油啊，就差一點了！"; `QIB_001_ATOWACANT_BATTLETALK_DEAD`#113 "對不起…… 我也到此為止了……抱歉……"; `QIB_001_RAYAOSENNA_BATTLETALK_03`#109 "啊！這些魔物真煩！ 快走開！害我都無法專心治癒長老樹了！"; `QIB_001_RAYAOSENNA_BATTLETALK_DEAD`#111 "不行…… 我不能……就這麼倒下……" (+1 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_TRENT_01, INIT_POP_1_TRENT_02, INIT_POP_1_TRENT_03 (4290093, 4290094, 4290095) | 1 | 1701 (4, 105) | 1927 古代橡樹妖 | 50 | - | ref |
| INIT_POP_1_CRAB_02, INIT_POP_1_CRAB_01, INIT_POP_1_CRAB_03 (4290106, 4290109, 4290111) | 1 | 1705 (4, 355) | 1929 硬殼蟹 | 48 | - | ref |
| INIT_POP_2_TRENT_01, INIT_POP_2_TRENT_02, INIT_POP_2_TRENT_03 (4292762, 4292763, 4292764) | 2 | 1701 (4, 105) | 1927 古代橡樹妖 | 50 | - | ref |
| INIT_POP_2_OTYU_02, INIT_POP_2_OTYU_01, INIT_POP_2_OTYU_03 (4292765, 4292766, 4292767) | 2 | 1703 (4, 34) | 213 扼蔓食腐獸 | 50 | - | ref |
| INIT_POP_3_TREE_ANGER_01 .. INIT_POP_3_TREE_ANGER_17 (17) (4290117..4290137) | 3 | 1704 (4, 79) | 1451 光靈 | 50 | - | ref |
| INIT_POP_3_TRENT_01, INIT_POP_3_TRENT_02, INIT_POP_3_TRENT_03 (4292906, 4292907, 4292908) | 3 | 1701 (4, 105) | 1927 古代橡樹妖 | 50 | - | ref |
| INIT_POP_KEEP_TARGETING (4306921) | group-K | 2043 (4, 480) | 0  | 50 | - | ref-name0 helper? |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_ATOWA_01 (4290072, 9) | BNpcBase 1708 (Battalion 0, ModelChara 0) | 阿・拓瓦的幻影 (REF candidate BNpcName 1452) | - |
| INIT_P_POP_RAYAO_01 (4290082, 9) | BNpcBase 1706 (Battalion 0, ModelChara 0) | 拉雅・奧・神納 (REF candidate BNpcName 1422) | SYSTEM_100_002#105, RAYAOSENNA_000_076#99 |
| INIT_P_POP_ARUN_01 (4290083, 9) | BNpcBase 1707 (Battalion 0, ModelChara 0) | 阿・盧恩・神納 (REF candidate BNpcName 1423) | - |
| INIT_P_POP_MOTHER_TREE_01 (4290091, 9) | BNpcBase 1702 (Battalion 0, ModelChara 476) | 長老樹 (REF candidate BNpcName 1450) | QIB_001_ARUHNSENNA_BATTLETALK_07#114, QIB_001_ATOWACANT_BATTLETALK_01#107 |

### QB77 - 66624 罪孽深重的愚者 (Lv 45) [2.0]
- territory: TerritoryType 321 (e0078, PlaceName 黑衣森林北部林區, CFC 370, bg `ffxiv/fst_f1/fld/f1f4/level/f1f4`); LevelSync 49, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/77.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobBrd450_01088'] ; Sapphire layer groups {'QB_JobBrd_451_001': 5} (REF) ; quest text sheet ['quest/010/JobBrd450_01088'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#77 "打倒鳥人擊殺劍士！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_IKU_01 (4298952) | boss | 1963 (6, 4) | 2149 鳥人擊殺劍士 | 45 | QIB_001_TODO_1#77 | ref+text |
| INIT_POP_1_WLF_01, INIT_POP_1_WLF_02 (4298953, 4298954) | 1 | 1962 (4, 159) | 1946 偵察狼 | 41 | - | ref |
| INIT_POP_2_IKE_LNC_001 (4298957) | 2 | 1964 (6, 4) | 104 鳥人敏捷戰士 | 41 | - | ref |
| INIT_POP_2_IKE_CNJ_001 (4298958) | 2 | 1965 (6, 4) | 105 鳥人迷霧術士 | 41 | - | ref |

### QB78 - 66626 生命的讚歌 (Lv 50) [2.0]
- territory: TerritoryType 322 (e0079, PlaceName 庫爾札斯中央高地, CFC 371, bg `ffxiv/roc_r1/fld/r1f1/level/r1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/78.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobBrd500_01090'] ; Sapphire layer groups {'QB_JOBBRD500_001': 14} (REF) ; quest text sheet ['quest/010/JobBrd500_01090'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_JEHANTEL_BATTLETALK_01`#92 "唔，果然無法射擊……"; `QIB_001_JEHANTEL_BATTLETALK_02`#93 "難道又要因為我，讓珍貴的生命消逝嗎……"; `QIB_001_JEHANTEL_BATTLETALK_03`#94 "我不想再經歷和中央高地慘劇一樣的絕望了……"; `QIB_001_JEHANTEL_BATTLETALK_04`#95 "至少……我要盡我所能。"; `QIB_001_JEHANTEL_BATTLETALK_05`#96 "〔…〕！到我身邊來！"; `QIB_001_JEHANTEL_BATTLETALK_06`#97 "不能再因為我的失敗，讓任何人死去！ 我會盡全力歌唱……保護你……我重要的同伴！"; `QIB_001_JEHANTEL_BATTLETALK_07`#98 "〔…〕！堅持住！不要倒下…… 傾聽我的歌聲，將它化為力量！"; `QIB_001_JEHANTEL_BATTLETALK_DEAD`#99 "這樣，我也能得到解脫了吧……" (+1 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_IKU_01 (4288578) | boss | 1598 (4, 4) | 1901 英明的約托里・懷羅克 | 50 | - | ref |
| INIT_POP_1_WLF_01, INIT_POP_1_WLF_02, INIT_POP_1_WLF_03 (4288585, 4288586, 4288587) | 1 | 1599 (4, 161) | 174 守衛軍狼 | 46 | - | ref |
| INIT_POP_1_EXC_IKU_01 (4288588) | 1 | 1596 (4, 4) | 103 鳥人豪放猛士 | 46 | - | ref |
| INIT_POP_1_LNC_IKU_01 (4288589) | 1 | 1597 (4, 4) | 104 鳥人敏捷戰士 | 46 | - | ref |
| INIT_POP_2_EXC_IKU_01 (4288556) | 2 | 1596 (4, 4) | 103 鳥人豪放猛士 | 46 | - | ref |
| INIT_POP_2_WLF_01, INIT_POP_2_WLF_02 (4288557, 4288558) | 2 | 1599 (4, 161) | 174 守衛軍狼 | 46 | - | ref |
| INIT_POP_3_GLA_IKU_01 (4288595) | 3 | 1595 (4, 4) | 436 鳥人風爪劍士 | 46 | - | ref |
| INIT_POP_3_LNC_IKU_01 (4288596) | 3 | 1597 (4, 4) | 104 鳥人敏捷戰士 | 46 | - | ref |
| INIT_POP_3_WLF_01, INIT_POP_3_WLF_02, INIT_POP_3_WLF_03 (4288592, 4288593, 4288594) | 3 | 1599 (4, 161) | 174 守衛軍狼 | 46 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_JUANTEL_01 (4288553, 9) | BNpcBase 1594 (Battalion 0, ModelChara 0) | 強弓 讓泰爾 (REF candidate BNpcName 1395) | - |
| INIT_ENPC_POP_JUANTEL (4328411, 8) | ENpc 1007331 | 讓泰爾 (ENpcResident 1007331 (MEASURED TC sheet via Level.Object)) | SYSTEM_100_002#90, SEQ_00#0 |

### QB79 - 66627 業火的召喚 (Lv 30) [2.0]
- territory: TerritoryType 323 (e0080, PlaceName 南薩納蘭, CFC 372, bg `ffxiv/wil_w1/fld/w1f4/level/w1f4`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/79.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobSmn300_01091'] ; Sapphire layer groups {'QB_JobSmn300_001': 7} (REF) ; quest text sheet ['quest/010/JobSmn300_01091'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#83 "打倒伊弗利特-艾基！"; `QIB_001_YMHITRA_BATTLETALK_01`#84 "……僅是在周圍就感到熱氣襲人。 但和你在一起的話，一定沒問題的！"; `QIB_001_YMHITRA_BATTLETALK_03`#85 "伊弗利特-艾基呼喚了火元精！ 你要小心，別被圍困了！"; `QIB_001_YMHITRA_BATTLETALK_04`#86 "〔…〕，快破壞紅蓮之楔！ 那個楔會提高伊弗利特-艾基的力量！"; `QIB_001_YMHITRA_BATTLETALK_05`#87 "好，破壞掉紅蓮之楔了！ 一鼓作氣！〔…〕！"; `QIB_001_YMHITRA_BATTLETALK_DEAD`#88 "對不起……我的力量、太弱了……"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_IFRIT_EGI_01 (4300450) | boss | 1513 (4, 415) | 1402 伊弗利特-艾基 | 31 | QIB_001_TODO_1#83, QIB_001_YMHITRA_BATTLETALK_03#85, QIB_001_YMHITRA_BATTLETALK_04#86 | ref+text |
| INIT_POP_2_FIRE_ELE_01, INIT_POP_2_FIRE_ELE_02, INIT_POP_2_FIRE_ELE_03 (4300454, 4300455, 4300456) | 2 | 1515 (4, 381) | 1970 懺悔之火 | 30 | - | ref |
| INIT_POP_3_ANCHOR_01, INIT_POP_3_ANCHOR_02, INIT_POP_3_ANCHOR_03 (4300459, 4300461, 4300462) | 3 | 1516 (4, 298) | 2104 紅蓮之楔 | 26 | QIB_001_YMHITRA_BATTLETALK_04#86, QIB_001_YMHITRA_BATTLETALK_05#87 | ref+text |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_MITRA_01 (4300437, 9) | BNpcBase 1514 (Battalion 0, ModelChara 0) | 博學 雅・蜜朵拉 (REF candidate BNpcName 1640) | - |

### QB80 - 66628 大地的召喚 (Lv 35) [2.0]
- territory: TerritoryType 324 (e0081, PlaceName 黑衣森林北部林區, CFC 373, bg `ffxiv/fst_f1/fld/f1f4/level/f1f4`); LevelSync 39, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/80.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobSmn350_01092'] ; Sapphire layer groups {'QB_JobSmn350_001': 15} (REF) ; quest text sheet ['quest/010/JobSmn350_01092'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#79 "打倒泰坦-艾基！"; `QIB_001_TODO_2`#80 "迎擊黑色召喚士！"; `QIB_001_TRISTAN_BATTLETALK_04`#84 "感嘆與我相遇是多麼不幸吧！ 而我會用地獄業火連同你的嘆息一起燃盡！"; `QIB_001_TRISTAN_BATTLETALK_06`#86 "……挺有兩下子嘛。 但你不要得意忘形地以為能戰勝我！"; `QIB_001_YMHITRA_BATTLETALK_01`#81 "感覺我們會像螻蟻般被壓扁……這是何等的壓迫感。 不愧是泰坦的乙太創造出的召喚獸！"; `QIB_001_YMHITRA_BATTLETALK_02`#82 "泰坦-艾基呼喚了土屬性的魔物！"; `QIB_001_YMHITRA_BATTLETALK_03`#83 "呃……大地中的乙太變得相當混亂……"; `QIB_001_YMHITRA_BATTLETALK_05`#85 "那傢伙不是一般人！ 你要小心了，〔…〕！" (+3 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_EARTH_FURY=1332

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_TITAN_EGI_01 (4301700) | boss | 2203 (4, 416) | 1403 泰坦-艾基 | 36 | QIB_001_TODO_1#79, QIB_001_YMHITRA_BATTLETALK_02#82, YMHITRA_000_001#52 | ref+text |
| INIT_POP_1_EARTH_ELE_POP_01, INIT_POP_1_EARTH_ELE_POP_02, INIT_POP_1_EARTH_ELE_POP_03 (4301671, 4301672, 4301673) | 1 | 2204 (4, 386) | 1882 懺悔之土 | 32 | - | ref |
| INIT_POP_2_EARTH_GOLEM_POP_01 .. INIT_POP_2_EARTH_GOLEM_POP_09 (9) (4301681..4321629) | 2 | 2205 (4, 84) | 1971 冰磧魔像 | 32 | - | ref |
| INIT_POP_3_TRISTAN_01 (4301698) | 3 | 2206 (4, 0) | 2211 黑色召喚士 | 36 | QIB_001_TODO_2#80, QIB_001_YMHITRA_BATTLETALK_07#87, TRISTAN_000_026#64 | ref+text |
| INIT_POP_3_BOSS_IFRIT_EGI_01 (4301699) | boss | 2207 (4, 415) | 1881 伊弗利特-艾基 | 35 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_MITRA_01 (4301637, 9) | BNpcBase 2208 (Battalion 0, ModelChara 0) | 博學 雅・蜜朵拉 (REF candidate BNpcName 1640) | - |

### QB81 - 66631 烈風的召喚 (Lv 45) [2.0]
- territory: TerritoryType 325 (e0082, PlaceName 拉諾西亞外地, CFC 374, bg `ffxiv/sea_s1/fld/s1f6/level/s1f6`); LevelSync 49, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/81.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobSmn451_01095'] ; Sapphire layer groups {'QB_JobSmn451_01': 6} (REF) ; quest text sheet ['quest/010/JobSmn451_01095'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#67 "打倒迦樓羅-艾基！"; `QIB_001_YMHITRA_BATTLETALK_01`#68 "好強烈的風壓！ 迦樓羅-艾基……不愧是小型風神。"; `QIB_001_YMHITRA_BATTLETALK_02`#69 "〔…〕！小心迦樓羅-艾基的羽毛！"; `QIB_001_YMHITRA_BATTLETALK_03`#70 "分……分身？！ 迦樓羅-艾基還能製造分身嗎？！"; `QIB_001_YMHITRA_BATTLETALK_04`#71 "真難纏啊…… 但就差一點了，一鼓作氣解決掉！"; `QIB_001_YMHITRA_BATTLETALK_DEAD`#72 "糟、糟了……大意了…… 太小看這第三次的苦修了……"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_GARUDA_AIRIAL_SLASH=794

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_GARUDA_EGI_01 (4302448) | boss | 2209 (4, 417) | 1404 迦樓羅-艾基 | 46 | QIB_001_TODO_1#67, QIB_001_YMHITRA_BATTLETALK_01#68, QIB_001_YMHITRA_BATTLETALK_02#69 | ref+text |
| INIT_POP_2_GARUDA_FZR_POP_02, INIT_POP_2_GARUDA_FZR_POP_03, INIT_POP_2_GARUDA_FZR_POP_04 (4302452, 4302454, 4302455) | 2 | 2210 (4, 302) | 2203 靈羽 | 44 | - | ref |
| INIT_POP_1_BOSS_GARUDA_EGI_CHILD_A (4321859) | boss | 2212 (4, 417) | 1972 妙翅-艾基 | 44 | - | ref |
| INIT_POP_1_BOSS_GARUDA_EGI_CHILD_B (4321860) | boss | 2213 (4, 417) | 1973 美翼-艾基 | 44 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_MITRA_01 (4302425, 9) | BNpcBase 2211 (Battalion 0, ModelChara 0) | 博學 雅・蜜朵拉 (REF candidate BNpcName 1640) | - |

### QB82 - 66632 邪道與正道 (Lv 50) [2.0]
- territory: TerritoryType 326 (e0083, PlaceName 摩杜納, CFC 375, bg `ffxiv/lak_l1/fld/l1f1/level/l1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/82.json` `sheet`).
- objective after the battle: None; resultSequence 3 (project file, client-sheet ToDo).
- quest native id ['JobSmn500_01096'] ; Sapphire layer groups {'QB_JOBSMN_500_001': 3} (REF) ; quest text sheet ['quest/010/JobSmn500_01096'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_TODO_1`#102 "打倒特里斯坦！"; `QIB_001_TRISTAN_BATTLETALK_01`#103 "拭目以待吧！ 這就是貝利亞斯 艾基的力量！"; `QIB_001_TRISTAN_BATTLETALK_03`#105 "……不夠，還不夠！ 賦予我更多的力量！貝利亞斯！"; `QIB_001_TRISTAN_BATTLETALK_04`#106 "噢噢噢噢！ 感受到了……來了，黑暗之力正注入我的體內！"; `QIB_001_TRISTAN_BATTLETALK_05`#107 "我的身體中……充滿了黑暗乙太之力……"; `QIB_001_TRISTAN_BATTLETALK_07`#109 "啊哈哈哈哈！ 太美妙了！這力量太美妙了！"; `QIB_001_YMHITRA_BATTLETALK_02`#104 "感受到了可怕的力量…… 但我們不能輸！我們一定要戰勝他！"; `QIB_001_YMHITRA_BATTLETALK_06`#108 "什、什麼！ 難道……他吸收了貝利亞斯的黑暗之力嗎？！" (+1 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_DARK_ABSORB=1348, DEF_ACTION_MONSTER_SUMMON=1163

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_TRISTAN_01 (4302960) | 1 | 2218 (4, 0) | 1651 黑夜火 特里斯坦 | 50 | - | ref |
| INIT_POP_1_BELIAS_EGI_01 (4302979) | 1 | 2219 (4, 537) | 2148 貝利亞斯-艾基 | 50 | - | ref |
| INIT_POP_FIRE_SPRIT_01 (4328234) | group-F | 2236 (4, 381) | 1974 貝利亞斯之爪 | 48 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_MITRA_01 (4302956, 9) | BNpcBase 2220 (Battalion 0, ModelChara 0) | 博學 雅・蜜朵拉 (REF candidate BNpcName 1640) | - |

### QB83 - 66633 被遺忘的學問 (Lv 30) [2.0]
- territory: TerritoryType 327 (e0084, PlaceName 東拉諾西亞, CFC 376, bg `ffxiv/sea_s1/fld/s1f3/level/s1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/83.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobSch300_01097'] ; Sapphire layer groups {'QB_JobSch300_000': 9} (REF) ; quest text sheet ['quest/010/JobSch300_01097'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ALKAZOLKA_BATTLETALK_01`#87 "那些傢伙是搶劫犯！不能放過他們！"; `QIB_001_ALKAZOLKA_BATTLETALK_02`#88 "呃……我、我竟然被打敗了……"; `QIB_001_ALKAZOLKA_BATTLETALK_03`#89 "看來已經消滅乾淨了。 開始找被盜的貨物吧。"; `QIB_001_TODO_1`#86 "打倒盜賊們，奪回被盜物品！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_THM_ZOKU_01 (4304111) | 1 | 1518 (4, 0) | 1884 沒落的海盜咒術士 | 30 | - | ref |
| INIT_POP_1_LNC_ZOKU_01, INIT_POP_1_LNC_ZOKU_02 (4304112, 4304113) | 1 | 1519 (4, 0) | 1885 沒落的海盜槍術士 | 30 | - | ref |
| INIT_POP_2_EXC_ZOKU_01 (4304114) | 2 | 1521 (4, 0) | 1886 沒落的海盜斧術士 | 30 | - | ref |
| INIT_POP_2_LNC_ZOKU_01 (4304115) | 2 | 1519 (4, 0) | 1885 沒落的海盜槍術士 | 30 | - | ref |
| INIT_POP_2_THM_ZOKU_01 (4304116) | 2 | 1518 (4, 0) | 1884 沒落的海盜咒術士 | 30 | - | ref |
| INIT_POP_3_LNC_ZOKU_01 (4304117) | 3 | 1519 (4, 0) | 1885 沒落的海盜槍術士 | 30 | - | ref |
| INIT_POP_3_EXC_ZOKU_01 (4304118) | 3 | 1521 (4, 0) | 1886 沒落的海盜斧術士 | 30 | - | ref |
| INIT_POP_3_GLA_ZOKU_01 (4304119) | 3 | 1517 (4, 0) | 1883 沒落的海盜劍術士 | 30 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_ARUKA_01 (4304120, 9) | BNpcBase 1520 (Battalion 0, ModelChara 0) | 思想者 阿爾卡・佐爾卡 (REF candidate BNpcName 1531) | - |

### QB84 - 66635 現實化的怨恨 (Lv 40) [2.0]
- territory: TerritoryType 328 (e0085, PlaceName 拉諾西亞高地, CFC 377, bg `ffxiv/sea_s1/fld/s1f5/level/s1f5`); LevelSync 44, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/84.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobSch400_01099'] ; Sapphire layer groups {'QB_JobSch400_001': 13} (REF) ; quest text sheet ['quest/010/JobSch400_01099'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ALKAZOLKA_BATTLETALK_01`#75 "我上前迎擊，你負責支援我！"; `QIB_001_ALKAZOLKA_BATTLETALK_02`#76 "這些傢伙是什麼東西？ 是那傢伙招引出來的嗎？！"; `QIB_001_ALKAZOLKA_BATTLETALK_DEAD`#77 "嗚、嗚哇哇哇？！"; `QIB_001_TODO_1`#74 "迎擊提燈怪流浪者！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_BOSS_TONBELI_01 (4303542) | boss | 1529 (4, 92) | 1650 提燈怪流浪者 | 41 | QIB_001_TODO_1#74 | ref+text |
| INIT_POP_1_POISON_SLA_01, INIT_POP_1_POISON_SLA_02, INIT_POP_1_POISON_SLA_03 (4303610, 4303611, 4303612) | 1 | 1694 (4, 292) | 1924 綠色洗液怪 | 38 | - | ref |
| INIT_POP_1_PARAIS_SLA_01, INIT_POP_1_PARAIS_SLA_02, INIT_POP_1_PARAIS_SLA_03 (4303613, 4303615, 4303616) | 1 | 1695 (4, 293) | 1925 黃色洗液怪 | 38 | - | ref |
| INIT_POP_1_SICK_SLA_01 (4303619) | 1 | 1696 (4, 294) | 1926 紫色洗液怪 | 38 | - | ref |
| INIT_POP_2_POISON_SLA_01, INIT_POP_2_POISON_SLA_02 (4303623, 4303624) | 2 | 1694 (4, 292) | 1924 綠色洗液怪 | 38 | - | ref |
| INIT_POP_2_PARAIS_SLA_01, INIT_POP_2_PARAIS_SLA_02 (4303627, 4303628) | 2 | 1695 (4, 293) | 1925 黃色洗液怪 | 38 | - | ref |
| INIT_POP_2_SICK_SLA_01 (4303630) | 2 | 1696 (4, 294) | 1926 紫色洗液怪 | 38 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_ARUKA_01 (4303594, 9) | BNpcBase 1530 (Battalion 0, ModelChara 0) | 先驅者 阿爾卡・佐爾卡 (REF candidate BNpcName 2146) | - |

### QB85 - 66638 新時代的學者 (Lv 50) [2.0]
- territory: TerritoryType 329 (e0086, PlaceName 放浪神古神殿, CFC 378, bg `ffxiv/sea_s1/dun/s1d3/level/s1d3`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/85.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobSch500_01102'] ; Sapphire layer groups {'QB_JobSch500_001': 16} (REF) ; quest text sheet ['quest/011/JobSch500_01102'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_ALKAZOLKA_BATTLETALK_01`#94 "快跟過來，〔…〕！ 別讓那傢伙跑到裡面去了，要在那之前消滅它！"; `QIB_001_ALKAZOLKA_BATTLETALK_08`#95 "〔…〕， 你難道要救這傢伙嗎？！"; `QIB_001_TODO_1`#92 "打倒提燈怪流浪者！"; `QIB_001_TODO_2`#93 "治療提燈怪流浪者！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_TONBELI_CURSE=946, DEF_ACTION_MONSTER_SUMMON=867, DEF_ACTION_MINNANO_URAMI=1327, DEF_ACTION_ENCOURAGEMENT=185, DEF_ACTION_CURE=120, DEF_ACTION_FIGIC=190

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_TONBELI_01 .. INIT_POP_1_TONBELI_05 (5) (4305708..4305713) | 1 | 1524 (4, 89) | 1887 提燈怪匍匐者 | 50 | - | ref |
| INIT_POP_1_KING_TONBELI_01 (4305715) | 1 | 1525 (4, 93) | 1888 提燈怪施法者 | 50 | - | ref |
| INIT_POP_2_TONBELI_01, INIT_POP_2_TONBELI_02 (4305752, 4305753) | 2 | 1524 (4, 89) | 1887 提燈怪匍匐者 | 50 | - | ref |
| INIT_POP_2_BOSS_TONBELI_01 (4305761) | boss | 1522 (4, 506) | 1650 提燈怪流浪者 | 50 | QIB_001_TODO_1#92, QIB_001_TODO_2#93 | ref+text |
| INIT_POP_3_TONBELI_01, INIT_POP_3_TONBELI_02 (4305764, 4305765) | 3 | 1524 (4, 89) | 1887 提燈怪匍匐者 | 50 | - | ref |
| INIT_POP_3_KING_TONBELI_01 (4305766) | 3 | 1525 (4, 93) | 1888 提燈怪施法者 | 50 | - | ref |
| INIT_POP_4_TONBELI_01, INIT_POP_4_TONBELI_02 (4305771, 4305772) | 4 | 1524 (4, 89) | 1887 提燈怪匍匐者 | 50 | - | ref |
| INIT_POP_4_BELZBB_01 (4305777) | 4 | 1527 (4, 54) | 1889 惡臭仙蠅 | 50 | - | ref |
| INIT_POP_4_KING_TONBELI_01 (4305779) | 4 | 1525 (4, 93) | 1888 提燈怪施法者 | 50 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_POP_1_EXC_A (4305701, 8) | ENpc 1007308 | 老練的斧術士 (ENpcResident 1007308 (MEASURED TC sheet via Level.Object)) | SEQ_02#2, SEQ_03#3 |
| INIT_ENPC_POP_1_EXC_B (4305703, 8) | ENpc 1007309 | 氣盛的斧術士 (ENpcResident 1007309 (MEASURED TC sheet via Level.Object)) | SEQ_02#2, SEQ_03#3 |
| INIT_P_POP_ARUKA_01 (4305636, 9) | BNpcBase 1526 (Battalion 0, ModelChara 0) | 航海者 阿爾卡・佐爾卡 (REF candidate BNpcName 2147) | - |
| INIT_P_POP_ARUKA_02 (4306047, 9) | BNpcBase 1520 (Battalion 0, ModelChara 0) | 航海者 阿爾卡・佐爾卡 (REF candidate BNpcName 2147) | - |
| INIT_P_POP_BOSS_TONBELI_01 (4306053, 9) | BNpcBase 1528 (Battalion 0, ModelChara 92) | 提燈怪流浪者 (REF candidate BNpcName 1650) | QIB_001_TODO_1#92, QIB_001_TODO_2#93 |
| INIT_P_POP_TONBELI_URAMI_01 (4306152, 9) | BNpcBase 1523 (Battalion 5, ModelChara 79) | 咒怨之火 (REF candidate BNpcName 1613) | - |

### QB86 - 66503 瘋狂的歌聲 (Lv 42) [2.0]
- territory: TerritoryType 330 (e0087, PlaceName 西拉諾西亞, CFC 379, bg `ffxiv/sea_s1/fld/s1f4/level/s1f4`); LevelSync 46, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/86.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUsc208_00967'] ; Sapphire layer groups {'QB_GaiUsc208_001': 22} (REF) ; quest text sheet ['quest/009/GaiUsc208_00967'].
- quest-text battle rows (MEASURED, text sheet): `QIB_TODO001`#79 "？？？？"; `QIB_TODO002`#80 "打倒亡者們！"; `SEIREN_BATTLETALK_01`#81 "又有 迷途的罪人來尋求我了 真是可憐…… 也罷 就將你的愛意附加在我的歌聲中 傳"; `SEIREN_BATTLETALK_02`#82 "我的愛傳遞不到 可憐的你身邊 也罷 你就以罪人的姿態與亡靈一同踏歌 共舞不斷"; `SEIREN_BATTLETALK_03`#83 "愛因化為亡者方能不朽 方可亙古不變 你在舞動不止的命運中 不斷尋求愛 不斷尋求我"; `SEIREN_BATTLETALK_04`#84 "是什麼在驅使可憐的罪人 憎惡還是絕望 在舞動不止的命運中 罪人的心願逐漸消失……"; `SEIREN_BATTLETALK_05`#85 "愛的歌聲乘著海風而行 同亡者一起送到你的身邊 送到對我愛意正濃 罪孽深重的你身邊"; `SEIREN_BATTLETALK_06`#86 "墜入戀情 溺於愛河 你成了那可憐的罪人…… 你的身上流淌著鮮血 你的內心吮吸著鮮" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_CHARM_SONG=1329

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1_LNC_01, INIT_POP_1_LNC_02 (4294343, 4294344) | 1 | 1647 (4, 0) | 2200 被魅惑的掌帆員 | 38 | - | ref |
| INIT_POP_1_THM_01 (4294345) | 1 | 1648 (4, 0) | 2199 被魅惑的領航員 | 38 | - | ref |
| INIT_POP_1_EXC_01, INIT_POP_1_EXC_02 (4294347, 4294348) | 1 | 1649 (4, 0) | 2198 被魅惑的甲板員 | 38 | - | ref |
| INIT_POP_1_SEI_01 (4294351) | 1 | 1632 (4, 243) | 1417 賽蓮 | 50 | DAVYD_000_020#70, MIMIDOA_000_013#55, MIMIDOA_000_014#56 | ref+text |
| INIT_POP_2_LNC_01 (4294439) | 2 | 1647 (4, 0) | 2200 被魅惑的掌帆員 | 38 | - | ref |
| INIT_POP_2_THM_01 (4294440) | 2 | 1648 (4, 0) | 2199 被魅惑的領航員 | 38 | - | ref |
| INIT_POP_2_EXC_01 (4294441) | 2 | 1649 (4, 0) | 2198 被魅惑的甲板員 | 38 | - | ref |
| INIT_POP_3_SKE_01, INIT_POP_3_SKE_02 (4294750, 4294751) | 3 | 2200 (4, 17) | 2197 被魅惑的操舵員 | 39 | - | ref |
| INIT_POP_3_LNC_01 (4294752) | 3 | 1647 (4, 0) | 2200 被魅惑的掌帆員 | 38 | - | ref |
| INIT_POP_3_EXC_01 (4294754) | 3 | 1649 (4, 0) | 2198 被魅惑的甲板員 | 38 | - | ref |
| INIT_POP_4_LNC_01 (4294755) | 4 | 1647 (4, 0) | 2200 被魅惑的掌帆員 | 38 | - | ref |
| INIT_POP_4_THM_01 (4294756) | 4 | 1648 (4, 0) | 2199 被魅惑的領航員 | 38 | - | ref |
| INIT_POP_4_EXC_01 (4294758) | 4 | 1649 (4, 0) | 2198 被魅惑的甲板員 | 38 | - | ref |
| INIT_POP_5_THM_01 (4294763) | 5 | 1648 (4, 0) | 2199 被魅惑的領航員 | 38 | - | ref |
| INIT_POP_5_LNC_02 (4294764) | 5 | 1647 (4, 0) | 2200 被魅惑的掌帆員 | 38 | - | ref |
| INIT_POP_5_SKE_01 (4294766) | 5 | 2202 (4, 17) | 2196 被魅惑的海盜船長 | 42 | - | ref |
| INIT_POP_SONG_BALL_A, INIT_POP_SONG_BALL_A_2 (4317589, 4317648) | group-S | 1633 (4, 514) | 2201 甜美的歌聲 | 41 | - | ref |
| INIT_POP_SONG_BALL_B (4317650) | group-S | 1634 (4, 514) | 2201 甜美的歌聲 | 41 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_KEEP_TARGETING (4317701, 9) | BNpcBase 2201 (Battalion 0, ModelChara 480) | - (REF candidate BNpcName 0) | - |

### QB89 - 66992 絕不倒下 (Lv 50) [第七星曆 (2.x patch MSQ)]
- territory: TerritoryType 379 (e0090, PlaceName 摩杜納, CFC 380, bg `ffxiv/lak_l1/fld/l1f1/level/l1f1`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/89.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUse315_01456'] ; Sapphire layer groups {'QB_GaiUse315_001': 2} (REF) ; quest text sheet ['quest/014/GaiUse315_01456'].
- quest-text battle rows (MEASURED, text sheet): `COULTENET_BATTLETALK_000_013`#163 "正如孩子們所說， 這場戰鬥還不能這麼早就結束……"; `COULTENET_BATTLETALK_000_014`#164 "我也來幫你一把！ 赫利・博爾達！站起來！"; `COULTENET_BATTLETALK_000_100`#170 "到此為止了嗎…… 真不愧是我們所憧憬的英雄……"; `HOARYBOULDER_BATTLETALK_000_001`#159 "鍛鍊了這麼久…… 是時候該測試一下自己的力量了！"; `HOARYBOULDER_BATTLETALK_000_010`#160 "唔……好強！ 這就是在激戰中生存下來的英雄的力量！"; `HOARYBOULDER_BATTLETALK_000_022`#167 "……是啊……我還……不能輸！ 噢噢噢噢噢噢噢！"; `HOARYBOULDER_BATTLETALK_000_030`#168 "怎麼會……這麼強！ 即使再多撐一秒也好，我還不能倒下！"; `HOARYBOULDER_BATTLETALK_000_031`#169 "不管敵人多麼強大，也不能輕言放棄！ 這也是我從你身上學習到的！" (+5 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01 (4755440) | 1 | 3101 (4, 0) | 2872 白光刃 赫利・博爾達 | 50 | - | ref |
| INIT_POP_2ST_01 (4755441) | 2 | 3102 (4, 0) | 2873 博學的庫爾特內 | 50 | - | ref |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_01 (4759673, 8) | ENpc 1009062 | 陽山 (ENpcResident 1009062 (MEASURED TC sheet via Level.Object)) | MINFILIA_100_026#75, MINFILIA_100_030#76 |
| INIT_ENPC_02 (4759674, 8) | ENpc 1009063 | 小春 (ENpcResident 1009063 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_03 (4759676, 8) | ENpc 1009064 | 紫雲 (ENpcResident 1009064 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_04 (4759677, 8) | ENpc 1009065 | 六花 (ENpcResident 1009065 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_05 (4759678, 8) | ENpc 1009066 | 桑克瑞德 (ENpcResident 1009066 (MEASURED TC sheet via Level.Object)) | KOHARU_000_050#98 |
| INIT_ENPC_06 (4759679, 8) | ENpc 1009067 | 伊達 (ENpcResident 1009067 (MEASURED TC sheet via Level.Object)) | HOARYBOULDER_000_077#108, PAPALYMO_000_145#143 |
| INIT_ENPC_07 (4868546, 8) | ENpc 1009436 | 博學的庫爾特內 (ENpcResident 1009436 (MEASURED TC sheet via Level.Object)) | - |

### QB90 - 65662 中飽私腹 (Lv 10) [ROG class quest (2.x patch class)]
- territory: TerritoryType 404 (e0091, PlaceName 利姆薩・羅敏薩下層甲板, CFC 381, bg `ffxiv/sea_s1/twn/s1t2/level/s1t2`); LevelSync 14, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/90.json` `sheet`).
- objective after the battle: None; resultSequence 4 (project file, client-sheet ToDo).
- quest native id ['ClsRog101_00126'] ; Sapphire layer groups {None: 21} (REF) ; quest text sheet ['quest/001/ClsRog101_00126'].
- quest-text battle rows (MEASURED, text sheet): `MERCHANT_BATTLETALK_01`#160 "可、可惡的小偷！ 誰來抓住這些傢伙！"; `QIB_TODO001`#153 "使用隱遁奪回槍支！"; `QIB_TODO002`#154 "將槍支交給國際街廣場南邊的黃衫隊！"; `VKEBBE_BATTLETALK_01`#155 "目標在棧橋的另一端…… 利用隱遁接近目標，奪回槍支！"; `VKEBBE_BATTLETALK_02`#156 "這樣的話跑不掉的…… 只有先打倒他們了……"; `VKEBBE_BATTLETALK_03`#157 "分開行動吧，我來做誘餌，吸引敵人注意力…… 你趁機將槍支交給國際街廣場南邊的黃衫"; `VKEBBE_BATTLETALK_04`#158 "如果還有別的傭兵在附近的話， 你就用隱遁避開他們的視線…… 完成任務後就在雙劍士"; `VKEBBE_BATTLETALK_05`#159 "居然會敗在這裡……對不起……" (+1 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_EXC_01, INIT_POP_1ST_EXC_02, INIT_POP_1ST_EXC_03, INIT_POP_1ST_EXC_04 (5032415, 5032416, 5032417, 5032418) | 1 | 3395 (4, 0) | - | - | - | open |
| INIT_POP_2ST_ARC_01, INIT_POP_2ST_ARC_02 (5032445, 5032446) | 2 | 3396 (4, 0) | - | - | - | open |
| INIT_POP_2ST_EXC_01 (5032447) | 2 | 3395 (4, 0) | - | - | - | open |
| BNPC_VK_BAIT_1, BNPC_VK_BAIT_2 (5032448, 5032458) | None | 3514 (4, 0) | - | - | - | open helper? |
| INIT_POP_3ST_EXC_02 .. INIT_POP_3ST_EXC_06 (5) (5032449..5032456) | 3 | 3395 (4, 0) | - | - | - | open |
| INIT_POP_3ST_ARC_01 .. INIT_POP_3ST_ARC_08 (7) (5032457..5032464) | 3 | 3396 (4, 0) | - | - | - | open |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_VAK_01 (5032444, 9) | BNpcBase 3394 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_ENPC_VAK_01 (5032411, 8) | ENpc 1010071 | 小野貓 維・凱碧 (ENpcResident 1010071 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_MAR_01 (5032420, 8) | ENpc 1010072 | 刀鋒商會的商人 (ENpcResident 1010072 (MEASURED TC sheet via Level.Object)) | SEQ_06#6, THIEF00126_000_043#71 |
| LCUT_POS0 (5032420, 8) | ENpc 1010072 | 刀鋒商會的商人 (ENpcResident 1010072 (MEASURED TC sheet via Level.Object)) | SEQ_06#6, THIEF00126_000_043#71 |
| INIT_ENPC_MAR_02 (5032855, 8) | ENpc 1010138 | 刀鋒商會的商人 (ENpcResident 1010138 (MEASURED TC sheet via Level.Object)) | SEQ_06#6, THIEF00126_000_043#71 |
| INIT_ENPC_YEL_01 (5032422, 8) | ENpc 1010073 | 黃衫隊警備兵 (ENpcResident 1010073 (MEASURED TC sheet via Level.Object)) | MILALA_000_157#149, MILALA_000_158#150 |

### QB91 - 65680 沉默的悲鳴 (Lv 15) [ROG class quest (2.x patch class)]
- territory: TerritoryType 405 (e0092, PlaceName 西拉諾西亞, CFC 382, bg `ffxiv/sea_s1/fld/s1f4/level/s1f4`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/91.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsRog150_00144'] ; Sapphire layer groups {None: 29} (REF) ; quest text sheet ['quest/001/ClsRog150_00144'].
- quest-text battle rows (MEASURED, text sheet): `JACKE_BATTLETALK_01`#145 "……那麼，就從眼前的這個旅店開始照著順序一個一個來吧。 注意使用「隱遁」避開黃衫"; `JACKE_BATTLETALK_02`#148 "可惡，竟然還有敵人…… 〔…〕，我們一起上！"; `JACKE_BATTLETALK_03`#149 "可惡……太……大意了……"; `JACKE_BATTLETALK_05`#146 "很好……救出了所有人。 竟然一個人就完成了任務，真厲害！"; `JACKE_BATTLETALK_06`#147 "那麼，準備撤退吧……"; `QIB_TODO001`#143 "打倒愉悅商船會的海盜，救出貧民們！"; `QIB_TODO002`#144 "救出被綁架的貧民"; `TARGET_BATTLETALK_04`#150 "搶了我們的商品還想活著回去？ 受死吧！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_YEL_01 .. INIT_POP_YEL_10 (10) (5041137..5041146) | group-Y | 3400 (4, 0) | - | - | - | open |
| INIT_POP_ADV_01 .. INIT_POP_ADV_14 (8) (5041156..5041183) | group-A | 3401 (4, 0) | - | - | - | open |
| INIT_POP_ADV_04 .. INIT_POP_ADV_12 (6) (5041169..5041180) | group-A | 3402 (4, 0) | - | - | - | open |
| INIT_POP_TAR_01, INIT_POP_TAR_02, INIT_POP_TAR_03 (5041184, 5041185, 5041186) | group-T | 3399 (4, 0) | - | - | - | open |
| INIT_POP_TAR_ADD_01, INIT_POP_TAR_ADD_02 (5041695, 5041696) | group-T | 3399 (4, 0) | - | - | - | open |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_GIL_01 (5040879, 8) | ENpc 1010153 | 雙刃 賈可 (ENpcResident 1010153 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_SLV_01 (5040881, 8) | ENpc 1010154 | - (ENpcResident 1010154 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_SLV_02 (5040882, 8) | ENpc 1010155 | - (ENpcResident 1010155 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_SLV_03 (5040883, 8) | ENpc 1010156 | - (ENpcResident 1010156 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_SLV_04 (5040885, 8) | ENpc 1010157 | - (ENpcResident 1010157 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_SLV_05 (5040888, 8) | ENpc 1010158 | - (ENpcResident 1010158 (MEASURED TC sheet via Level.Object)) | - |
| INIT_ENPC_SLV_06 (5040890, 8) | ENpc 1010159 | - (ENpcResident 1010159 (MEASURED TC sheet via Level.Object)) | - |
| INIT_P_POP_GIL_01 (5041694, 9) | BNpcBase 3398 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| LCUT_POS2 (5106386, 8) | ENpc 1010218 | 賈可 (ENpcResident 1010218 (MEASURED TC sheet via Level.Object)) | SEQ_00#0, SEQ_01#1 |

### QB92 - 65681 以命換金 (Lv 15) [ROG class quest (2.x patch class)]
- territory: TerritoryType 406 (e0093, PlaceName 西拉諾西亞, CFC 383, bg `ffxiv/sea_s1/fld/s1f4/level/s1f4`); LevelSync 19, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/92.json` `sheet`).
- objective after the battle: '在渡渡鳥巢營尋找愉悅商船會的痕跡'; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ClsRog151_00145'] ; Sapphire layer groups {None: 26} (REF) ; quest text sheet ['quest/001/ClsRog151_00145'].
- quest-text battle rows (MEASURED, text sheet): `BOSS_BATTLETALK_02`#119 "真是有活力啊！ 你們也一起成為我們的商品吧！"; `JACKE_BATTLETALK_01`#109 "那可不行！因為今天就是你們的末日！"; `JACKE_BATTLETALK_02`#110 "該死，竟然有援軍！"; `JACKE_BATTLETALK_03`#111 "這群渡渡鳥，雖然跑得慢，但是很強壯！"; `JACKE_BATTLETALK_04`#112 "〔…〕，和渡渡鳥拉開距離，用飛刀攻擊！ 千萬不要和它們打近戰！"; `JACKE_BATTLETALK_05`#113 "又來渡渡鳥？到底養了多少隻啊！"; `JACKE_BATTLETALK_06`#114 "別著急……冷靜點！ 總會有機會的！"; `JACKE_BATTLETALK_07`#115 "哎，不知吸取教訓啊…… 無論來多少，我們都不會輸的！" (+8 more)

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_BOSS_01 (5039764) | boss | 3408 (4, 0) | - | - | - | open |
| INIT_POP_1ST_CNJ_01 (5039765) | 1 | 3409 (4, 0) | - | - | - | open |
| INIT_POP_1ST_LNC_01 (5039766) | 1 | 3410 (4, 0) | - | - | - | open |
| INIT_POP_2ST_LNC_01, INIT_POP_2ST_LNC_02 (5039758, 5039759) | 2 | 3410 (4, 0) | - | - | - | open |
| INIT_POP_2ST_DODO_01, INIT_POP_2ST_DODO_02, INIT_POP_2ST_DODO_03, INIT_POP_2ST_DODO_04 (5039760, 5039761, 5039762, 5039763) | 2 | 3412 (4, 175) | - | - | - | open |
| INIT_POP_3ST_LNC_01, INIT_POP_3ST_LNC_02 (5039767, 5039768) | 3 | 3410 (4, 0) | - | - | - | open |
| INIT_POP_3ST_DODO_01, INIT_POP_3ST_DODO_02, INIT_POP_3ST_DODO_03, INIT_POP_3ST_DODO_04 (5039769, 5039770, 5039773, 5039776) | 3 | 3412 (4, 175) | - | - | - | open |
| INIT_POP_4ST_LNC_01 (5039787) | 4 | 3410 (4, 0) | - | - | - | open |
| INIT_POP_4ST_DODO_01, INIT_POP_4ST_DODO_02 (5039788, 5039789) | 4 | 3412 (4, 175) | - | - | - | open |
| INIT_POP_5ST_LNC_01, INIT_POP_5ST_LNC_02 (5039792, 5039793) | 5 | 3410 (4, 0) | - | - | - | open |
| INIT_POP_5ST_DODO_01, INIT_POP_5ST_DODO_02, INIT_POP_5ST_DODO_03, INIT_POP_5ST_DODO_04 (5039794, 5039795, 5071259, 5071260) | 5 | 3412 (4, 175) | - | - | - | open |
| BNPC_PERIMU (5039790) | None | 3413 (0, 0) | - | - | - | open battalion 0? |
| BNPC_VKEBBE (5039791) | None | 3414 (0, 0) | - | - | - | open battalion 0? |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_JACKE_01 (5039796, 9) | BNpcBase 3411 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |

### QB93 - 65682 消逝之星 (Lv 20) [ROG class quest (2.x patch class)]
- territory: TerritoryType 407 (e0094, PlaceName 羅塔諾海, CFC 384, bg `ffxiv/ocn_o1/evt/o1e2/level/o1e2`); LevelSync 24, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/93.json` `sheet`).
- objective after the battle: None; resultSequence 2 (project file, client-sheet ToDo).
- quest native id ['ClsRog200_00146'] ; Sapphire layer groups {None: 11} (REF) ; quest text sheet ['quest/001/ClsRog200_00146'].
- quest-text battle rows (MEASURED, text sheet): `JACKE_BATTLETALK_01`#180 "很好，潛入成功了……他們還沒發現我們！"; `JACKE_BATTLETALK_02`#181 "我去從船夫那邊偷襲他們， 你們打倒船尾的2人後再會合吧。"; `JACKE_BATTLETALK_03`#182 "（★未使用／削除予定★）"; `JACKE_BATTLETALK_04`#183 "該死……我不能就這麼……倒下……"; `PIRATEBOSS_BATTLETALK_01`#188 "該死的雙劍士……竟然找到了這裡…… 看我不把你們丟下海餵魚！"; `PIRATEBOSS_BATTLETALK_02`#189 "呃，真是難纏…… 那就打持久戰，看我弄死你們！"; `PIRATEBOSS_BATTLETALK_03`#190 "喂，快去船艙打開牢籠， 把那傢伙給我帶過來！"; `PIRATE_BATTLETALK_01`#187 "你、你們是誰？" (+4 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_TP_DAMAGE=3114

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1ST_01, INIT_POP_1ST_02, INIT_POP_1ST_03 (5042744, 5045543, 5045551) | 1 | 3415 (4, 0) | - | - | - | open |
| INIT_POP_1ST_04 (5045556) | 1 | 3416 (4, 0) | - | - | - | open |
| INIT_POP_1ST_05, INIT_POP_1ST_06 (5045558, 5045559) | 1 | 3417 (4, 0) | - | - | - | open |
| INIT_POP_1ST_07, INIT_POP_1ST_08 (5045561, 5045562) | 1 | 3418 (4, 0) | - | - | - | open |
| INIT_POP_2ST_01 (5045696) | 2 | 3421 (4, 0) | - | - | - | open |
| INIT_POP_3ST_01 (5045697) | 3 | 3422 (4, 0) | - | - | - | open |
| INIT_POP_3ST_02 (5045705) | 3 | 3423 (4, 69) | - | - | - | open |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_1ST_01 (5042741, 9) | BNpcBase 3419 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_P_POP_1ST_02 (5042742, 9) | BNpcBase 3420 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |

### QB94 - 65684 不動搖的決意 (Lv 25) [ROG class quest (2.x patch class)]
- territory: TerritoryType 408 (e0095, PlaceName 東拉諾西亞, CFC 385, bg `ffxiv/sea_s1/fld/s1f3/level/s1f3`); LevelSync 29, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/94.json` `sheet`).
- objective after the battle: None; resultSequence 1 (project file, client-sheet ToDo).
- quest native id ['ClsRog250_00148'] ; Sapphire layer groups {None: 14} (REF) ; quest text sheet ['quest/001/ClsRog250_00148'].
- quest-text battle rows (MEASURED, text sheet): `JACKE_BATTLETALK_01`#155 "〔…〕，這邊有個難纏的傢伙！ 過來幫我！"; `JACKE_BATTLETALK_03`#157 "該死……明明跟維・凱碧說了相信我……"; `MERCHANT_BATTLETALK_02`#156 "什、什麼人？竟然敢來搗亂！ 來人，快把他們趕走！"; `QIB_TODO001`#154 "打倒護衛們！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1TEAM_DOL_01 (5047099) | 1 | 3460 (4, 223) | - | - | - | open |
| LCUT_POS2 (5047099) | None | 3460 (4, 223) | - | - | - | open helper? |
| INIT_POP_1TEAM_PGL_01, INIT_POP_1TEAM_PGL_02 (5047100, 5047101) | 1 | 3458 (4, 0) | - | - | - | open |
| LCUT_POS3, LCUT_POS4 (5047100, 5047101) | None | 3458 (4, 0) | - | - | - | open helper? |
| INIT_POP_2TEAM_DOL_01 (5047777) | 2 | 3460 (4, 223) | - | - | - | open |
| INIT_POP_2TEAM_PGL_01, INIT_POP_2TEAM_PGL_02 (5047778, 5047779) | 2 | 3458 (4, 0) | - | - | - | open |
| INIT_POP_3TEAM_BOS_01 (5047780) | 3 | 3459 (4, 0) | - | - | - | open |
| INIT_POP_3TEAM_DOL_01 (5047781) | 3 | 3516 (4, 222) | - | - | - | open |
| INIT_POP_4TEAM_PGL_01 (5047783) | 4 | 3458 (4, 0) | - | - | - | open |
| INIT_POP_4TEAM_BOS_01 (5047784) | 4 | 3459 (4, 0) | - | - | - | open |
| INIT_POP_4TEAM_DOL_01 (5047785) | 4 | 3460 (4, 223) | - | - | - | open |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_3TEAM_MAS_01 (5047794, 9) | BNpcBase 3461 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_ENPC_MERCHANT (5053598, 8) | ENpc 1010336 | 激進派的會計 (ENpcResident 1010336 (MEASURED TC sheet via Level.Object)) | MILALA_000_134#137 |
| LCUT_POS6 (5053598, 8) | ENpc 1010336 | 激進派的會計 (ENpcResident 1010336 (MEASURED TC sheet via Level.Object)) | MILALA_000_134#137 |
| LCUT_POS0 (5109470, 8) | ENpc 1010251 | 維・凱碧 (ENpcResident 1010251 (MEASURED TC sheet via Level.Object)) | JACKE_BATTLETALK_03#157, JACKE_000_064#85 |
| LCUT_POS5 (5053597, 8) | ENpc 1010335 | - (ENpcResident 1010335 (MEASURED TC sheet via Level.Object)) | - |

### QB95 - 65691 觸手可及的勝利 (Lv 30) [ROG class quest (2.x patch class)]
- territory: TerritoryType 409 (e0096, PlaceName 利姆薩・羅敏薩上層甲板, CFC 386, bg `ffxiv/sea_s1/twn/s1t1/level/s1t1`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/95.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['ClsRog301_00155'] ; Sapphire layer groups {None: 28} (REF) ; quest text sheet ['quest/001/ClsRog301_00155'].
- quest-text battle rows (MEASURED, text sheet): `BOSS_BATTLETALK_01`#147 "雙劍士……放棄吧……還有3分鐘黑之棺就要炸了！"; `BOSS_BATTLETALK_02`#148 "該死的雙劍士！ 你們都給我死！！"; `BOSS_BATTLETALK_DEAD`#149 "呃……沒想到……被區區的雙劍士給打敗了…… 我的……斷罪黨……"; `JACKE_BATTLETALK_01`#134 "去追艾斯比爾！他向後桅塔去了！"; `JACKE_BATTLETALK_02`#135 "〔…〕，你去找出引爆裝置並全都破壞掉！ 他們就交給我吧！"; `JACKE_BATTLETALK_03`#136 "糟糕……炸彈要……該死——"; `JACKE_BATTLETALK_04`#137 "很好！接下來就剩制裁他們了！ ……一起上吧！"; `JACKE_BATTLETALK_05`#138 "唔……就差……一點……" (+12 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_EXPLOSION=3201, DEF_ACTION_EXPLOSION_TRIGGER=3269

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_1TEAM_EXC_01, INIT_POP_1TEAM_EXC_02, INIT_POP_1TEAM_EXC_03 (5072084, 5072086, 5072087) | 1 | 3462 (4, 0) | - | - | - | open |
| INIT_POP_1TEAM_CNJ_01 (5072088) | 1 | 3463 (4, 0) | - | - | - | open |
| INIT_POP_1TEAM_ARC_01, INIT_POP_1TEAM_ARC_02, INIT_POP_1TEAM_ARC_03 (5072089, 5072090, 5072091) | 1 | 3465 (4, 0) | - | - | - | open |
| INIT_POP_2TEAM_EXC_01, INIT_POP_2TEAM_EXC_02, INIT_POP_2TEAM_EXC_03 (5072110, 5072111, 5072112) | 2 | 3462 (4, 0) | - | - | - | open |
| INIT_POP_2TEAM_CNJ_01 (5072114) | 2 | 3463 (4, 0) | - | - | - | open |
| INIT_POP_2TEAM_ARC_01, INIT_POP_2TEAM_ARC_02, INIT_POP_2TEAM_ARC_03 (5072115, 5072117, 5072119) | 2 | 3465 (4, 0) | - | - | - | open |
| INIT_POP_3TEAM_BOS_01 (5072145) | 3 | 3466 (4, 0) | - | - | - | open |
| INIT_POP_3TEAM_GLA_01, INIT_POP_3TEAM_GLA_02, INIT_POP_3TEAM_GLA_03 (5072146, 5072147, 5072148) | 3 | 3467 (4, 0) | - | - | - | open |
| INIT_POP_EX_DEV_01, INIT_POP_EX_DEV_02, INIT_POP_EX_DEV_03 (5072762, 5072763, 5072764) | group-E | 3470 (4, 1287) | - | - | - | open |
| INIT_POP_EX_GAR_01 (5072766) | group-E | 3464 (4, 0) | - | - | - | open |
| INIT_POP_EX_GAR_02 (5072768) | group-E | 3468 (4, 0) | - | - | - | open |
| INIT_POP_EX_GAR_03 (5072765) | group-E | 3469 (4, 0) | - | - | - | open |
| INIT_POP_NOTAR_01, INIT_POP_NOTAR_02, INIT_POP_NOTAR_03 (5072780, 5072784, 5072785) | group-N | 1252 (4, 0) | - | - | - | open helper? |
| INIT_POP_ACTOR_EXPLOSION (5110373) | group-A | 3517 (4, 480) | - | - | - | open helper? |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_P_POP_NOTAR_01 (5072782, 9) | BNpcBase 1247 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_P_POP_NOTAR_02 (5072783, 9) | BNpcBase 1247 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_P_POP_NOTAR_03 (5072786, 9) | BNpcBase 1247 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_P_POP_1ST_JACKE_01 (5073620, 9) | BNpcBase 3471 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_P_POP_1ST_PERIMU_01 (5073621, 9) | BNpcBase 3472 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |
| INIT_P_POP_1ST_VKEBBE_01 (5073622, 9) | BNpcBase 3473 (Battalion 0, ModelChara 0) | - (REF candidate BNpcName -) | - |

### QB96 - 65749 刃與心 (Lv 30) [NIN job quest (2.x patch job)]
- territory: TerritoryType 411 (e0098, PlaceName 東拉諾西亞, CFC 388, bg `ffxiv/sea_s1/fld/s1f3/level/s1f3`); LevelSync 34, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/96.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobNin301_00213'] ; Sapphire layer groups {None: 17} (REF) ; quest text sheet ['quest/002/JobNin301_00213'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_OBORO_BATTLETALK_01`#79 "先收拾掉〔…〕吧。 使用風魔手裏劍等遠距攻擊，在它們靠近前消滅它們。"; `QIB_001_OBORO_BATTLETALK_02`#81 "接下來，我會用通靈之術召出〔…〕和〔…〕。 不要驚慌，靜下心來逐個殲滅它們。"; `QIB_001_OBORO_BATTLETALK_03`#82 "幹得不錯。 最後由我來做你的對手……上了！"; `QIB_001_TODO001`#76 "打倒鬼火！"; `QIB_001_TODO002`#77 "打倒大蟾蜍和鬼火！"; `QIB_001_TODO003`#78 "打倒朧！"; `QIB_001_TSUBAME_BATTLETALK_01`#80 "〔…〕大人，就是這樣，加油！"

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_OBORO_01 (5032995) | group-O | 3393 (4, 0) | - | - | - | open |
| INIT_POP_ONIBI_1_01 .. INIT_POP_ONIBI_1_06 (6) (5032996..5033001) | group-O | 3392 (4, 79) | - | - | - | open |
| INIT_POP_TOAD_01 (5033011) | group-T | 3391 (4, 126) | - | - | - | open |
| INIT_POP_ONIBI_2_01 .. INIT_POP_ONIBI_2_06 (6) (5033002..5033007) | group-O | 3392 (4, 79) | - | - | - | open |
| INIT_POP_ONIBI_3_01, INIT_POP_ONIBI_3_02, INIT_POP_ONIBI_3_03 (5033008, 5033009, 5033010) | group-O | 3392 (4, 79) | - | - | - | open |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| INIT_ENPC_01 (5032993, 8) | ENpc 1010141 | 朧 (ENpcResident 1010141 (MEASURED TC sheet via Level.Object)) | QIB_001_TODO003#78, SEQ_00#0 |
| INIT_ENPC_02 (5032994, 8) | ENpc 1010142 | 燕 (ENpcResident 1010142 (MEASURED TC sheet via Level.Object)) | OBORO_000_072#68, SEQ_05#5 |

### QB97 - 65751 朧與鴉 (Lv 35) [NIN job quest (2.x patch job)]
- territory: TerritoryType 412 (e0099, PlaceName 拉諾西亞高地, CFC 389, bg `ffxiv/sea_s1/fld/s1f5/level/s1f5`); LevelSync 39, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/97.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobNin351_00215'] ; Sapphire layer groups {None: 27} (REF) ; quest text sheet ['quest/002/JobNin351_00215'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_KARASU_BATTLETALK_01`#97 "開始吧開始吧開始吧！開心的對練時間！ 嗯嗯，不要讓我太過失望哦。"; `QIB_001_KARASU_BATTLETALK_02`#98 "啊哈哈哈，這邊這邊這邊！"; `QIB_001_KARASU_BATTLETALK_03`#99 "再來再來再來，舞得還不夠華麗！"; `QIB_001_KARASU_BATTLETALK_04`#100 "你在看哪裡？不再快點的話我就要走了哦！"; `QIB_001_KARASU_BATTLETALK_05`#101 "很遺憾……時、間、到、了、呢！ 你們還是和我的小棄子們慢慢玩吧。"; `QIB_001_OBORO_BATTLETALK_01`#102 "嘖，跑得真快！"; `QIB_001_OBORO_BATTLETALK_02`#103 "數量雖多，但都不強！ 靜下心來用火遁之術解決掉他們！"; `QIB_001_OBORO_BATTLETALK_03`#104 "這個好像有點不同呀…… 〔…〕，結印施放威力較高的雷遁之術！" (+4 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MAKIBISHI=3196

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_OBORO_01 (5045544) | group-O | 3475 (0, 0) | - | - | - | open battalion 0? |
| INIT_POP_KARASU_1_01 (5045545) | group-K | 3474 (4, 0) | - | - | - | open |
| INIT_POP_GENIN_2_01 .. INIT_POP_GENIN_2_06 (6) (5045560..5045695) | group-G | 3476 (4, 0) | - | - | - | open |
| INIT_POP_GENIN_3_01 .. INIT_POP_GENIN_3_09 (9) (5045698..5045708) | group-G | 3476 (4, 0) | - | - | - | open |
| INIT_POP_CHUNIN_4_01 (5045717) | group-C | 3477 (4, 0) | - | - | - | open |
| BNPC_SHUKUCHI_TARGET_01 .. BNPC_SHUKUCHI_TARGET_09 (9) (5045761..5142538) | None | 3599 (0, 480) | - | - | - | open helper? battalion 0? |

### QB98 - 65753 靜與動 (Lv 40) [NIN job quest (2.x patch job)]
- territory: TerritoryType 413 (e0100, PlaceName 西拉諾西亞, CFC 390, bg `ffxiv/sea_s1/fld/s1f4/level/s1f4`); LevelSync 44, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/98.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobNin401_00217'] ; Sapphire layer groups {None: 21} (REF) ; quest text sheet ['quest/002/JobNin401_00217'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_KARASU_BATTLETALK_00`#115 "真是的……現在我很忙，下次再陪你們玩！"; `QIB_001_KARASU_BATTLETALK_01`#117 "嘖，就算是我的追求者，也不可以搞埋伏的呀！"; `QIB_001_KARASU_BATTLETALK_03`#119 "白癡白癡！我自有脫身妙計！"; `QIB_001_OBORO_BATTLETALK_01`#118 "今後你就沒機會說這些廢話了，鴉！"; `QIB_001_OBORO_BATTLETALK_02`#120 "可惡，明明就差一點點了！"; `QIB_001_OBORO_BATTLETALK_DEAD`#121 "抱歉，我大……意了……"; `QIB_001_TODO001`#112 "活用「隱遁」技能侵入敵陣找出鴉！"; `QIB_001_TODO002`#113 "擊敗鴉及其手下！" (+3 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MAKIBISHI=3196

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| BNPC_P1_GENIN_01 .. BNPC_P1_GENIN_08 (8) (5126277..5405171) | None | 3479 (4, 0) | - | - | - | open |
| BNPC_P1_KOUMORI_01, BNPC_P1_KOUMORI_02, BNPC_P1_KOUMORI_03 (5126325, 5126327, 5405169) | None | 3478 (4, 99) | - | - | - | open |
| BNPC_P1_CHUNIN_01, BNPC_P1_CHUNIN_02 (5126369, 5126370) | None | 3480 (4, 0) | - | - | - | open |
| BNPC_P1_KARASU_01 (5126373) | None | 3481 (4, 0) | - | - | - | open |
| BNPC_P2_OBORO_01 (5126473) | None | 3482 (0, 0) | - | - | - | open battalion 0? |
| BNPC_P2_TSUBAME_01 (5126474) | None | 3483 (0, 0) | - | - | - | open battalion 0? |
| BNPC_P3_CHUNIN_04, BNPC_P3_CHUNIN_05 (5126481, 5126482) | None | 3480 (4, 0) | - | - | - | open |
| BNPC_P4_CHUNIN_06, BNPC_P4_CHUNIN_07, BNPC_P4_CHUNIN_08 (5127359, 5127360, 5127361) | None | 3480 (4, 0) | - | - | - | open |

### QB99 - 65769 心與行 (Lv 45) [NIN job quest (2.x patch job)]
- territory: TerritoryType 414 (e0101, PlaceName 東拉諾西亞, CFC 391, bg `ffxiv/sea_s1/fld/s1f3/level/s1f3`); LevelSync 49, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/99.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobNin451_00233'] ; Sapphire layer groups {None: 11} (REF) ; quest text sheet ['quest/002/JobNin451_00233'].
- quest-text battle rows (MEASURED, text sheet): `QIB_001_KARASU_BATTLETALK_01`#101 "嗚噗噗，你這麼生氣……是因為小燕子被欺負了？"; `QIB_001_KARASU_BATTLETALK_02`#102 "出來吧，我的小蝙蝠們，吃飯了！"; `QIB_001_KARASU_BATTLETALK_03`#104 "這是我們最後一戰了…… 拿出你的真本事，將生死置之度外，全力來廝殺吧！！"; `QIB_001_OBORO_BATTLETALK_01`#100 "這心中的憤怒……只有殺死你才能平息！"; `QIB_001_OBORO_BATTLETALK_02`#103 "那是通靈術式嗎…… 〔…〕，你去把通靈術式的印破壞掉！"; `QIB_001_OBORO_BATTLETALK_03`#105 "又是通靈術式！ 去把它們破壞掉，〔…〕！"; `QIB_001_OBORO_BATTLETALK_DEAD`#106 "竟……敗在這種地方！"; `QIB_001_TODO001`#99 "擊敗鴉！"
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_MAKIBISHI=3196

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_OBORO_01 (5143462) | group-O | 3520 (0, 0) | - | - | - | open battalion 0? |
| INIT_POP_KARASU_1_01 (5143463) | group-K | 3518 (4, 0) | - | - | - | open |
| INIT_POP_CHUNIN_1_01, INIT_POP_CHUNIN_1_02, INIT_POP_CHUNIN_1_03 (5143464, 5143473, 5143474) | group-C | 3519 (4, 0) | - | - | - | open |
| INIT_POP_RANDOM_POP_2_01 (5143520) | group-R | 3529 (4, 961) | - | - | - | open |
| INIT_POP_BAT_2_01 (5143522) | group-B | 3521 (4, 99) | - | - | - | open |
| INIT_POP_RANDOM_POP_3_01, INIT_POP_RANDOM_POP_3_02 (5143525, 5143529) | group-R | 3529 (4, 961) | - | - | - | open |
| INIT_POP_BAT_3_01, INIT_POP_BAT_3_02 (5143526, 5143530) | group-B | 3521 (4, 99) | - | - | - | open |

### QB100 - 65770 師與徒 (Lv 50) [NIN job quest (2.x patch job)]
- territory: TerritoryType 415 (e0102, PlaceName 拉諾西亞低地, CFC 392, bg `ffxiv/sea_s1/fld/s1f2/level/s1f2`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/100.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['JobNin500_00234'] ; Sapphire layer groups {None: 23} (REF) ; quest text sheet ['quest/002/JobNin500_00234'].
- quest-text battle rows (MEASURED, text sheet): `OBORO_BATTLETALK_DEAD`#170 "抱歉……之後就託付給你的刃……了……"; `QIB_001_GEKKAI_BATTLETALK_01`#164 "區區冒險者……取汝狗頭，就如探囊取物！"; `QIB_001_GEKKAI_BATTLETALK_02`#165 "愉悅、愉悅……那麼，這招如何？"; `QIB_001_GEKKAI_BATTLETALK_03`#166 "……哈，該結束了。 就讓你們開眼見識一下真正強大的忍者之刃吧！"; `QIB_001_OBORO_BATTLETALK_01`#163 "月海的忍術非比尋常…… 但現在的你一定能夠躲開！"; `QIB_001_OBORO_BATTLETALK_02`#168 "傳說中的四印忍術？！ 已經超越忍者的極限，掌握了分身術嗎！"; `QIB_001_TODO001`#161 "擊敗月海！"; `QIB_001_TSUBAME_BATTLETALK_01`#162 "我們減少敵方數量，你專心對付月海！" (+2 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_RAITON_GT=3203, DEF_ACTION_BUNSHIN=3206, DEF_ACTION_KATON_GT=3205

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| BNPC_GEKKAI (5032404) | None | 3389 (4, 0) | - | - | - | open |
| BNPC_GEKKAI_BUNSHIN_01, BNPC_GEKKAI_BUNSHIN_02, BNPC_GEKKAI_BUNSHIN_03 (5112962, 5112979, 5112980) | None | 3524 (4, 0) | - | - | - | open |
| BNPC_ZAKO_01, BNPC_ZAKO_02 (5112969, 5112977) | None | 3390 (4, 0) | - | - | - | open |
| BNPC_OBORO (5112967) | None | 3387 (0, 0) | - | - | - | open battalion 0? |
| BNPC_TSUBAME (5112968) | None | 3388 (0, 0) | - | - | - | open battalion 0? |
| BNPC_TOUMEI_RAITON_FOR_PLAYER_01 (5112965) | None | 3522 (4, 480) | - | - | - | open helper? |
| BNPC_TOUMEI_RAITON_FOR_PLAYER_02 (5114065) | None | 3527 (4, 480) | - | - | - | open helper? |
| BNPC_TOUMEI_RAITON_FOR_PLAYER_03 (5114066) | None | 3528 (4, 480) | - | - | - | open helper? |
| BNPC_TOUMEI_RAITON_FOR_FIXED_POINT (5112964) | None | 3523 (4, 480) | - | - | - | open helper? |
| BNPC_RAITON_TARGET_01 .. BNPC_RAITON_TARGET_10 (10) (5113180..5118221) | None | 3599 (0, 480) | - | - | - | open helper? battalion 0? |
| BNPC_SHUKUCHI_TARGET (5420138) | None | 3601 (0, 480) | - | - | - | open helper? battalion 0? |

### QB101 - 65624 大鬥將的末路 (Lv 50) [第七星曆 (2.x patch MSQ)]
- territory: TerritoryType 410 (e0097, PlaceName 北薩納蘭, CFC 387, bg `ffxiv/wil_w1/fld/w1f5/level/w1f5`); LevelSync 50, TimeLimit 30, QuestBattleScene 1 (MEASURED TerritoryType / QuestBattle sheets; `data/original-client/quest-battles/101.json` `sheet`).
- objective after the battle: None; resultSequence None (project file, client-sheet ToDo).
- quest native id ['GaiUse418_00088'] ; Sapphire layer groups {None: 44} (REF) ; quest text sheet ['quest/000/GaiUse418_00088'].
- quest-text battle rows (MEASURED, text sheet): `ILBERD_BATTLETALK_000_001`#65 "千萬別殺了艾莉娜・羅阿耶！我去抓住她！ 全員就位，任務開始！"; `ILBERD_BATTLETALK_000_010`#67 "帝國南方堡的增援？！"; `ILBERD_BATTLETALK_000_012`#69 "噢噢噢！ 怎、怎麼動不了了？！"; `ILBERD_BATTLETALK_000_022`#72 "他們有高級幻術士！ 先收拾掉再說！"; `ILBERD_BATTLETALK_000_031`#74 "忍者來了？感激不盡！"; `ILBERD_BATTLETALK_000_100`#76 "可惡，我竟然會……"; `QIB_TODO001`#64 "殲滅帝國軍，逮捕艾莉娜・羅阿耶！"; `ROAILLE_BATTLETALK_000_002`#66 "可惡的水晶義勇隊…… 即使只是星星之火也不得不防！" (+7 more)
- DEF_ params (MEASURED, owner/timing UNKNOWN): DEF_ACTION_SEISHINHA=3197, DEF_ACTION_JUBAKU=3207, DEF_ACTION_IRONCLAW=3086

| enemy params (Level rows) | wave | BNpcBase (Battalion, ModelChara) | REF candidate | Lv (REF) | quest-text hits | status |
|---|---|---|---|---|---|---|
| INIT_POP_ENEMY_ROAILLE (5068285) | group-R | 3506 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_CENTURION (5068286) | group-C | 3507 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_01_03, INIT_POP_ENEMY_01_06 (5068287, 5068291) | group-E | 3502 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_01_04, INIT_POP_ENEMY_01_07 (5068288, 5068292) | group-E | 3503 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_01_05 (5068290) | group-E | 3505 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_01_08 (5068293) | group-E | 3504 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_CLAW_01, INIT_POP_ENEMY_CLAW_02 (5069486, 5069487) | group-C | 3509 (4, 331) | - | - | - | open |
| INIT_POP_ENEMY_02_03, INIT_POP_ENEMY_02_06 (5069490, 5069493) | group-E | 3502 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_02_04, INIT_POP_ENEMY_02_07 (5069491, 5069494) | group-E | 3503 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_02_05, INIT_POP_ENEMY_02_08 (5069492, 5069495) | group-E | 3504 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_IRON_GIANT (5069501) | group-I | 3510 (4, 253) | - | - | - | open |
| INIT_POP_ENEMY_CONJURER (5069503) | group-C | 3511 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_03_03, INIT_POP_ENEMY_03_04 (5069505, 5069506) | group-E | 3502 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_03_05, INIT_POP_ENEMY_03_06 (5069507, 5069508) | group-E | 3503 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_04_01, INIT_POP_ENEMY_04_02 (5069512, 5069513) | group-E | 3502 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_04_03, INIT_POP_ENEMY_04_04 (5069514, 5069515) | group-E | 3503 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_MACHINE_01, INIT_POP_ENEMY_MACHINE_02, INIT_POP_ENEMY_MACHINE_03 (5069521, 5069522, 5069523) | group-M | 3508 (4, 213) | - | - | - | open |
| INIT_POP_ENEMY_05_04, INIT_POP_ENEMY_05_06 (5069524, 5069526) | group-E | 3502 (4, 0) | - | - | - | open |
| INIT_POP_ENEMY_05_05, INIT_POP_ENEMY_05_07 (5069525, 5069527) | group-E | 3503 (4, 0) | - | - | - | open |
| INIT_POP_COMPANION_ILBERD (5068294) | group-C | 3494 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_YUYUHASE (5068295) | group-C | 3495 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_CRYSTAL_BRAVE_LAN (5068296) | group-C | 3496 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_CRYSTAL_BRAVE_ARC (5068297) | group-C | 3497 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_CRYSTAL_BRAVE_CON (5068298) | group-C | 3498 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_FUMETSU_GLA (5068299) | group-C | 3499 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_FUMETSU_PGL (5068300) | group-C | 3500 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_FUMETSU_THA (5068301) | group-C | 3501 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_YUGIRI (5069516) | group-C | 3512 (0, 0) | - | - | - | open helper? battalion 0? |
| INIT_POP_COMPANION_DOMA_01, INIT_POP_COMPANION_DOMA_02 (5069517, 5069518) | group-C | 3513 (0, 0) | - | - | - | open helper? battalion 0? |

| ally / other actor param (Level row, type) | identity | name (source) | quest-text hits |
|---|---|---|---|
| LOC_ACTOR90 (5357438, 8) | ENpc 1010070 | - (ENpcResident 1010070 (MEASURED TC sheet via Level.Object)) | - |
| LOC_ACTOR91 (5357450, 8) | ENpc 1010044 | - (ENpcResident 1010044 (MEASURED TC sheet via Level.Object)) | - |
| LOC_ACTOR92 (5357449, 8) | ENpc 1010008 | - (ENpcResident 1010008 (MEASURED TC sheet via Level.Object)) | - |
| LOC_ACTOR93 (5357447, 8) | ENpc 1009111 | - (ENpcResident 1009111 (MEASURED TC sheet via Level.Object)) | - |
| LOC_ACTOR94 (5357446, 8) | ENpc 1009110 | - (ENpcResident 1009110 (MEASURED TC sheet via Level.Object)) | - |

## 3. The six rows of wp-quest-battle.md section 5 and the 30-vs-750 conflict

| QB | param (Level row) | base | REF candidate | other local name evidence | verdict |
|---|---|---|---|---|---|
| 37 | INIT_POP_BOSS (4077147) | 933 (ModelChara 363) | 945 布蘭伽 Lv12 | 66086 `QIB_TODO001`#113 "打倒布蘭伽！" (MEASURED text sheet quest/005/ManWil005_00550); ally speaker keys `THANCRED_BATTLETALK_*`#114-120 | ref+text; OPEN (nameplate) |
| 37 | INIT_POP_01_01/_02 (4077151-2), INIT_POP_02_01..04 (4077427-30) | 885 (ModelChara 363) | 942 布蘭伽的隨從 Lv4 | name string not found in the quest text | ref; OPEN |
| 18 | INIT_POP_01 (3872242) | 549 (ModelChara 84) | 30 泥土魔像 Lv10 | 65856 `QIB_TODO001`#94 "打倒泥土魔像！" (quest/003/SubWil066_00320); journal "...魔道士操縱的魔像" | ref+text; 750 = speaker constant (INFERRED); OPEN |
| 15 | INIT_POP_01 (3869528) | 549 | 30 泥土魔像 Lv10 | 65665 `SYSTEM_000_45`#76 "打倒泥土魔像！"; `MIOUNNE_000_142` "「泥土魔像」的出現..." | ref+text; OPEN |
| 29 | INIT_POP_01 (4082418) | 549 | 30 泥土魔像 Lv10 | 66005 `QIB_TODO001`#81 "打倒泥土魔像" (quest/004/SubSea057_00469) | ref+text; OPEN |

Evidence for reading 750 as the masked mage, not the golem:
- MEASURED: BNpcName 750 = "？？？？"; the three quests print MASKEDMAGUS dialogue with the speaker label `(-？？？？-)` (e.g. 65665 `MASKEDMAGUS_000_40/50/51`, 65856 `MASKEDMAGUS_000_505/600/601`, 66005 `MASKEDMAGUS_000_66/70/71`) and have `MASKEDMAGUS_BATTLETALK_01..03` rows; 65665 BATTLETALK_02 mentions 沙塵噴射 (= DEF_ACTION_SAND_BREATH 445 Action name) and 黑暗 (DEF_BLIND = 15 = Status 15 失明, MEASURED Status sheet). All three param lists carry LOC_ACTOR0/1 = 1003064 = ENpcResident 假面魔道士 and LOC_TALKSHAPE1 = 8.
- MEASURED: BNPC_NAME_nn in other battles: QB2 601 and QB5 139/140 are the names of that battle's layout enemies; QB7 626 富爾克, QB16 628 清香風 希爾菲 and QB22 690 納爾之劍 阿爾迪斯 are on no enemy or ally row of that battle (628 appears on a QB17 layout row 3873175, 690 on QB20 3993254 and QB23 4011120: REF). So the param is not an "INIT_POP_01 name" field.
- REF: name 750 appears in the Sapphire layouts only on base 2291 (ModelChara 480) FATE rows (f1f2/f1f3/s1f1/s1f3/s1f4/w1f1/w1f4), never with base 549.
- MEASURED (corroborating only): base 549 uses ModelChara 84, the field 泥土魔像 bases 30/471 use ModelChara 81 (ModelChara 84 = {'Model': 21, 'Type': 3, 'Base': 1, 'Variant': 4}, 81 = {'Model': 21, 'Type': 3, 'Base': 1, 'Variant': 1}, ). Same Type/Model/Base, different Variant (4 vs 1): the same monster model in another variant. Consistent with a golem, but a model never binds a name.
- Conclusion: INFERRED that INIT_POP_01 shows 泥土魔像 (30) and 750 labels the masked mage's battle talk. Status stays OPEN (no TC placement record, no client view). Recommended for instance-bindings.json: `bnpcNameId: 30, status: candidate, evidenceTier: "REF layout + quest text"`, with 750 recorded as `scriptTalkName`, not as an alternative enemy name.

## 4. Gaps and suspicious rows

### 4.1 No name source (QB90-101, 2.x patch content)

| QB | quest | placements | bases (count) |
|---|---|---|---|
| 90 | 65662 中飽私腹 | 21 | 3395x10, 3396x9, 3514x2 |
| 91 | 65680 沉默的悲鳴 | 29 | 3399x5, 3400x10, 3401x8, 3402x6 |
| 92 | 65681 以命換金 | 26 | 3408x1, 3409x1, 3410x8, 3412x14, 3413x1, 3414x1 |
| 93 | 65682 消逝之星 | 11 | 3415x3, 3416x1, 3417x2, 3418x2, 3421x1, 3422x1, 3423x1 |
| 94 | 65684 不動搖的決意 | 14 | 3458x7, 3459x2, 3460x4, 3516x1 |
| 95 | 65691 觸手可及的勝利 | 28 | 1252x3, 3462x6, 3463x2, 3464x1, 3465x6, 3466x1, 3467x3, 3468x1, 3469x1, 3470x3, 3517x1 |
| 96 | 65749 刃與心 | 17 | 3391x1, 3392x15, 3393x1 |
| 97 | 65751 朧與鴉 | 27 | 3474x1, 3475x1, 3476x15, 3477x1, 3599x9 |
| 98 | 65753 靜與動 | 21 | 3478x3, 3479x8, 3480x7, 3481x1, 3482x1, 3483x1 |
| 99 | 65769 心與行 | 11 | 3518x1, 3519x3, 3520x1, 3521x3, 3529x3 |
| 100 | 65770 師與徒 | 23 | 3387x1, 3388x1, 3389x1, 3390x2, 3522x1, 3523x1, 3524x3, 3527x1, 3528x1, 3599x10, 3601x1 |
| 101 | 65624 大鬥將的末路 | 44 | 3494x1, 3495x1, 3496x1, 3497x1, 3498x1, 3499x1, 3500x1, 3501x1, 3502x10, 3503x10, 3504x3, 3505x1, 3506x1, 3507x1, 3508x3, 3509x2, 3510x1, 3511x1, 3512x1, 3513x2 |

Searched with no result (record for the binding file): `work/world-evidence-pack/.../raw/sapphire/data/bnpcs/` (folders e0001-e0090 only; e0091-e0102 absent), `tables/sapphire_legacy_layouts.jsonl.gz` (no instance id of these battles), `tables/mappy_actor_observations.jsonl.gz` (0 rows in any QB territory 225-415, 379), R10 `modules/enemies/data/enemy_dossiers.jsonl.gz` (names_from_historical_evidence null for all 84 bases), R10 `quest_battle_spawn_links.jsonl.gz` (no link), `state/conversion-cache/territories/*/scene/layers/*.json` (61 territories; no BattleNPC object type in any layer: the export lacks BNPC layers, which is not proof of absence), TC Level sheet (carries Object = BNpcBase, never a name). Quest text may still name them (section 2 BATTLETALK/QIB rows) but text alone is not a binding.

### 4.2 BNpcName 0 or empty in the REF layout

- QB10 INIT_POP_DAMAGE_RANGE (Level 4312455, base 1533)
- QB22 INIT_POP_01 (Level 4004494, base 639)
- QB22 INIT_POP_02 (Level 4004495, base 639)
- QB23 INIT_POP_NOTAR_GIL_02 (Level 4011234, base 1335)
- QB23 INIT_POP_NOTAR_GIL_03 (Level 4011237, base 1336)
- QB23 INIT_POP_NOTAR_GIL_04 (Level 4011241, base 1335)
- QB23 INIT_POP_NOTAR_GIL_05 (Level 4011244, base 1336)
- QB23 INIT_POP_NOTAR_GIL_06 (Level 4011246, base 1335)
- QB23 INIT_POP_NOTAR_GIL_07 (Level 4011249, base 1336)
- QB23 INIT_POP_NOTAR_GIL_08 (Level 4011260, base 1335)
- QB23 INIT_POP_NOTAR_GIL_09 (Level 4011262, base 1336)
- QB23 INIT_POP_NOTAR_GIL_10 (Level 4011266, base 1335)
- QB23 INIT_POP_NOTAR_GIL_11 (Level 4011267, base 1336)
- QB23 INIT_POP_NOTAR_ENE_02 (Level 4011235, base 1339)
- QB23 INIT_POP_NOTAR_ENE_03 (Level 4011236, base 1338)
- QB23 INIT_POP_NOTAR_ENE_04 (Level 4011242, base 1339)
- QB23 INIT_POP_NOTAR_ENE_05 (Level 4011243, base 1340)
- QB23 INIT_POP_NOTAR_ENE_06 (Level 4011247, base 1340)
- QB23 INIT_POP_NOTAR_ENE_07 (Level 4011248, base 1338)
- QB23 INIT_POP_NOTAR_ENE_08 (Level 4011261, base 1339)
- QB23 INIT_POP_NOTAR_ENE_09 (Level 4011263, base 1340)
- QB23 INIT_POP_NOTAR_ENE_10 (Level 4011265, base 1339)
- QB23 INIT_POP_NOTAR_ENE_11 (Level 4011268, base 1340)
- QB36 INIT_NOTAR_P_POP_1ST_01 (Level 4103313, base 1247)
- QB36 INIT_NOTAR_P_POP_1ST_02 (Level 4103316, base 1247)
- QB36 INIT_NOTAR_P_POP_1ST_03 (Level 4103321, base 1248)
- QB36 INIT_NOTAR_P_POP_1ST_04 (Level 4103323, base 1249)
- QB36 INIT_NOTAR_P_POP_1ST_05 (Level 4103325, base 1249)
- QB36 INIT_NOTAR_POP_1ST_01 (Level 4103314, base 1078)
- QB36 INIT_NOTAR_POP_1ST_02 (Level 4103317, base 1078)
- QB36 INIT_NOTAR_POP_1ST_03 (Level 4103322, base 1079)
- QB36 INIT_NOTAR_POP_1ST_04 (Level 4103324, base 1080)
- QB36 INIT_NOTAR_POP_1ST_05 (Level 4103327, base 1079)
- QB38 INIT_NOTAR_P_POP_1ST_01 (Level 4089037, base 1077)
- QB38 INIT_NOTAR_P_POP_1ST_02 (Level 4089038, base 1256)
- QB38 INIT_NOTAR_P_POP_1ST_03 (Level 4089039, base 1077)
- QB38 INIT_NOTAR_P_POP_1ST_04 (Level 4089040, base 1256)
- QB38 INIT_NOTAR_P_POP_1ST_05 (Level 4089041, base 1077)
- QB38 INIT_NOTAR_P_POP_1ST_06 (Level 4089043, base 1256)
- QB38 INIT_NOTAR_P_POP_1ST_07 (Level 4089044, base 1077)
- QB38 INIT_NOTAR_P_POP_1ST_08 (Level 4089045, base 1256)
- QB38 INIT_NOTAR_P_POP_1ST_09 (Level 4089046, base 1256)
- QB38 INIT_NOTAR_POP_1ST_01 (Level 4089052, base 1252)
- QB38 INIT_NOTAR_POP_1ST_02 (Level 4089055, base 1251)
- QB38 INIT_NOTAR_POP_1ST_03 (Level 4089053, base 1251)
- QB38 INIT_NOTAR_POP_1ST_04 (Level 4089054, base 1254)
- QB38 INIT_NOTAR_POP_1ST_05 (Level 4089050, base 1254)
- QB38 INIT_NOTAR_POP_1ST_06 (Level 4089051, base 1250)
- QB38 INIT_NOTAR_POP_1ST_07 (Level 4089048, base 1252)
- QB38 INIT_NOTAR_POP_1ST_08 (Level 4089049, base 1253)
- QB38 INIT_NOTAR_POP_1ST_09 (Level 4089047, base 1251)
- QB72 INIT_POP_1_ESTINIAN_01 (Level 4287051, base 1591)
- QB72 INIT_POP_2_DRGON_HEART_01 (Level 4287059, base 1593)
- QB72 INIT_POP_3_DRAGON_POWER_02 (Level 4287079, base 1592)
- QB72 INIT_POP_3_DRAGON_POWER_03 (Level 4287082, base 1592)
- QB72 INIT_POP_3_DRAGON_POWER_04 (Level 4287083, base 1592)
- QB72 INIT_POP_3_DRAGON_POWER_05 (Level 4287085, base 1592)
- QB72 INIT_POP_3_DRAGON_POWER_06 (Level 4287086, base 1592)
- QB72 INIT_POP_3_DRAGON_POWER_07 (Level 4287087, base 1592)
- QB76 INIT_POP_KEEP_TARGETING (Level 4306921, base 2043)

### 4.3 Placements that look like helpers or non-hostile actors (INFERRED; do not put them in a kill wave without a source)

Criteria: param name matches KEEP_TARGETING/NOTAR/BAIT/LCUT_POS/SHUKUCHI/TOUMEI/RAITON/COMPA/DUMMY/MARKER/POS_, or BNpcBase.ModelChara 480 (also the model of the 750 FATE rows and of QB72/76 helper bases), or BNpcBase.Battalion 0 (the battalion of every REF ally base in these files). The meaning of Battalion is not verified locally; Battalion 0 enemies (e.g. QB45, QB12, QB6, QB58 INIT_POP rows) may be scripted-hostile actors. NOTAR rows are probably untargetable scenery fighters. Each needs a source or the client before it counts toward a win.

- QB12 INIT_NOTAR_P_POP_1ST_01 (Level 3854583) base 552 Battalion 0 ModelChara 0
- QB12 INIT_NOTAR_POP_1ST_01 (Level 3854586) base 557 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_P_POP_2ST_01 (Level 3854588) base 553 Battalion 0 ModelChara 0
- QB12 INIT_NOTAR_POP_2ST_01 (Level 3854584) base 554 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_POP_2ST_02 (Level 3854721) base 556 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_P_POP_3ST_01 (Level 3854673) base 552 Battalion 0 ModelChara 0
- QB12 INIT_NOTAR_POP_3ST_01 (Level 3854720) base 557 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_P_POP_4ST_01 (Level 3854674) base 553 Battalion 0 ModelChara 0
- QB12 INIT_NOTAR_POP_4ST_01 (Level 3854719) base 556 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_POP_4ST_02 (Level 3854724) base 555 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_P_POP_5ST_01 (Level 3854675) base 553 Battalion 0 ModelChara 0
- QB12 INIT_NOTAR_POP_5ST_01 (Level 3854715) base 555 Battalion 6 ModelChara 4
- QB12 INIT_NOTAR_POP_5ST_02 (Level 3854723) base 554 Battalion 6 ModelChara 4
- QB23 INIT_POP_NOTAR_GIL_02 (Level 4011234) base 1335 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_03 (Level 4011237) base 1336 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_04 (Level 4011241) base 1335 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_05 (Level 4011244) base 1336 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_06 (Level 4011246) base 1335 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_07 (Level 4011249) base 1336 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_08 (Level 4011260) base 1335 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_09 (Level 4011262) base 1336 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_10 (Level 4011266) base 1335 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_GIL_11 (Level 4011267) base 1336 Battalion 0 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_02 (Level 4011235) base 1339 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_03 (Level 4011236) base 1338 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_04 (Level 4011242) base 1339 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_05 (Level 4011243) base 1340 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_06 (Level 4011247) base 1340 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_07 (Level 4011248) base 1338 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_08 (Level 4011261) base 1339 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_09 (Level 4011263) base 1340 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_10 (Level 4011265) base 1339 Battalion 4 ModelChara 0
- QB23 INIT_POP_NOTAR_ENE_11 (Level 4011268) base 1340 Battalion 4 ModelChara 0
- QB36 INIT_NOTAR_P_POP_1ST_01 (Level 4103313) base 1247 Battalion 0 ModelChara 0
- QB36 INIT_NOTAR_P_POP_1ST_02 (Level 4103316) base 1247 Battalion 0 ModelChara 0
- QB36 INIT_NOTAR_P_POP_1ST_03 (Level 4103321) base 1248 Battalion 0 ModelChara 0
- QB36 INIT_NOTAR_P_POP_1ST_04 (Level 4103323) base 1249 Battalion 0 ModelChara 0
- QB36 INIT_NOTAR_P_POP_1ST_05 (Level 4103325) base 1249 Battalion 0 ModelChara 0
- QB36 INIT_NOTAR_POP_1ST_01 (Level 4103314) base 1078 Battalion 4 ModelChara 0
- QB36 INIT_NOTAR_POP_1ST_02 (Level 4103317) base 1078 Battalion 4 ModelChara 0
- QB36 INIT_NOTAR_POP_1ST_03 (Level 4103322) base 1079 Battalion 4 ModelChara 0
- QB36 INIT_NOTAR_POP_1ST_04 (Level 4103324) base 1080 Battalion 4 ModelChara 0
- QB36 INIT_NOTAR_POP_1ST_05 (Level 4103327) base 1079 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_01 (Level 4089037) base 1077 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_02 (Level 4089038) base 1256 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_03 (Level 4089039) base 1077 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_04 (Level 4089040) base 1256 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_05 (Level 4089041) base 1077 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_06 (Level 4089043) base 1256 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_07 (Level 4089044) base 1077 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_08 (Level 4089045) base 1256 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_P_POP_1ST_09 (Level 4089046) base 1256 Battalion 0 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_01 (Level 4089052) base 1252 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_02 (Level 4089055) base 1251 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_03 (Level 4089053) base 1251 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_04 (Level 4089054) base 1254 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_05 (Level 4089050) base 1254 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_06 (Level 4089051) base 1250 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_07 (Level 4089048) base 1252 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_08 (Level 4089049) base 1253 Battalion 4 ModelChara 0
- QB38 INIT_NOTAR_POP_1ST_09 (Level 4089047) base 1251 Battalion 4 ModelChara 0
- QB76 INIT_POP_KEEP_TARGETING (Level 4306921) base 2043 Battalion 4 ModelChara 480
- QB90 BNPC_VK_BAIT_1 (Level 5032448) base 3514 Battalion 4 ModelChara 0
- QB90 BNPC_VK_BAIT_2 (Level 5032458) base 3514 Battalion 4 ModelChara 0
- QB94 LCUT_POS2 (Level 5047099) base 3460 Battalion 4 ModelChara 223
- QB94 LCUT_POS3 (Level 5047100) base 3458 Battalion 4 ModelChara 0
- QB94 LCUT_POS4 (Level 5047101) base 3458 Battalion 4 ModelChara 0
- QB95 INIT_POP_NOTAR_01 (Level 5072780) base 1252 Battalion 4 ModelChara 0
- QB95 INIT_POP_NOTAR_02 (Level 5072784) base 1252 Battalion 4 ModelChara 0
- QB95 INIT_POP_NOTAR_03 (Level 5072785) base 1252 Battalion 4 ModelChara 0
- QB97 BNPC_SHUKUCHI_TARGET_01 (Level 5045761) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_02 (Level 5142531) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_03 (Level 5142532) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_04 (Level 5142533) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_05 (Level 5142534) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_06 (Level 5142535) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_07 (Level 5142536) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_08 (Level 5142537) base 3599 Battalion 0 ModelChara 480
- QB97 BNPC_SHUKUCHI_TARGET_09 (Level 5142538) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_TOUMEI_RAITON_FOR_PLAYER_01 (Level 5112965) base 3522 Battalion 4 ModelChara 480
- QB100 BNPC_TOUMEI_RAITON_FOR_PLAYER_02 (Level 5114065) base 3527 Battalion 4 ModelChara 480
- QB100 BNPC_TOUMEI_RAITON_FOR_PLAYER_03 (Level 5114066) base 3528 Battalion 4 ModelChara 480
- QB100 BNPC_TOUMEI_RAITON_FOR_FIXED_POINT (Level 5112964) base 3523 Battalion 4 ModelChara 480
- QB100 BNPC_RAITON_TARGET_01 (Level 5113180) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_02 (Level 5113181) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_03 (Level 5113182) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_04 (Level 5113183) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_05 (Level 5113184) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_06 (Level 5113185) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_07 (Level 5113186) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_08 (Level 5118217) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_09 (Level 5118218) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_RAITON_TARGET_10 (Level 5118221) base 3599 Battalion 0 ModelChara 480
- QB100 BNPC_SHUKUCHI_TARGET (Level 5420138) base 3601 Battalion 0 ModelChara 480
- QB101 INIT_POP_COMPANION_ILBERD (Level 5068294) base 3494 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_YUYUHASE (Level 5068295) base 3495 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_CRYSTAL_BRAVE_LAN (Level 5068296) base 3496 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_CRYSTAL_BRAVE_ARC (Level 5068297) base 3497 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_CRYSTAL_BRAVE_CON (Level 5068298) base 3498 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_FUMETSU_GLA (Level 5068299) base 3499 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_FUMETSU_PGL (Level 5068300) base 3500 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_FUMETSU_THA (Level 5068301) base 3501 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_YUGIRI (Level 5069516) base 3512 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_DOMA_01 (Level 5069517) base 3513 Battalion 0 ModelChara 0
- QB101 INIT_POP_COMPANION_DOMA_02 (Level 5069518) base 3513 Battalion 0 ModelChara 0
- QB72 INIT_POP_2_DRGON_HEART_01 (Level 4287059) base 1593 Battalion 0 ModelChara 480
- QB95 INIT_POP_ACTOR_EXPLOSION (Level 5110373) base 3517 Battalion 4 ModelChara 480
- QB9 INIT_POP_01_P1 (Level 3906892) base 598 Battalion 0 ModelChara 0
- QB92 BNPC_PERIMU (Level 5039790) base 3413 Battalion 0 ModelChara 0
- QB92 BNPC_VKEBBE (Level 5039791) base 3414 Battalion 0 ModelChara 0
- QB97 INIT_POP_OBORO_01 (Level 5045544) base 3475 Battalion 0 ModelChara 0
- QB98 BNPC_P2_OBORO_01 (Level 5126473) base 3482 Battalion 0 ModelChara 0
- QB98 BNPC_P2_TSUBAME_01 (Level 5126474) base 3483 Battalion 0 ModelChara 0
- QB99 INIT_POP_OBORO_01 (Level 5143462) base 3520 Battalion 0 ModelChara 0
- QB100 BNPC_OBORO (Level 5112967) base 3387 Battalion 0 ModelChara 0
- QB100 BNPC_TSUBAME (Level 5112968) base 3388 Battalion 0 ModelChara 0

### 4.4 Rows the project does not have

- QB87: Quest -> ArrayEventHandler 852276 (66655-66663, 67115 復甦的上古武器 x10, Lv50 job quests), LevelSync 50, TimeLimit 30; no TerritoryType row; 15 params, INIT/BNPC/NAME: INIT_POP_1_CHM_01=4298779, INIT_POP_THUNDER_BALL=4322336, INIT_POP_THUNDER_BALL_BIG=4322337, BNPC_STATE_CHIMERA_BLIZZARD=14, BNPC_STATE_CHIMERA_THUNDER=15
- QB88: Quest -> ArrayEventHandler 852277 (66655-66663, 67115 復甦的上古武器 x10, Lv50 job quests), LevelSync 50, TimeLimit 30; no TerritoryType row; 14 params, INIT/BNPC/NAME: INIT_POP_1_HYD_01=4297305, INIT_POP_WYBARN_01=4301722, INIT_POP_WYBARN_02=4301723, INIT_POP_WYBARN_03=4301725, INIT_POP_CENTER_OF_ROOM=4301811, BNPC_DAMAGE_RANGE_FIRE=4309916, BNPC_DAMAGE_RANGE_ICE=4309918
- QB87/88 placements (MEASURED TC Level sheet): 4298779 Object 1699, 4322336 Object 1700, 4322337 Object 2222 in Level.Territory 333; 4297305 Object 1697, 4301722/4301723/4301725 Object 1698 in Level.Territory 334. TerritoryType 333 and 334 are EMPTY rows in TC (Name, Bg, QuestBattle all blank: MEASURED), so the arena is unresolved. REF Sapphire layout (e0088 `QB_JobWar001_001`, e0089 `QB_JobWar001_002`; group name matches native id JobWar001_01119): 4298779 -> 2162 死化奇美拉 Lv50; 4322336, 4322337 -> name 0; 4297305 -> 2161 海德拉 Lv50; 4301722/23/25 -> 656 雙足飛龍 Lv49. These are the relic battles of 復甦的上古武器; the client territory for them is OPEN (record the gap; do not invent one).
- QB1 (Quest 65775, empty Quest row: no name, no Id) and QB49 (Quest 65824, zero params; 65824 uses QB19 through AEH 852184) are not playable rows (MEASURED).

## Appendix C. 5060 / 5061 / 5063 (InstanceContent, not QuestBattle)

MEASURED ContentFinderCondition: 865 里塔提恩強攻戰 (ec043, TerritoryType 1049, Content 5060, ContentLinkType 1, ContentMemberType 1, Lv 49 / sync 50); 867 拉哈布雷亞討伐戰 (ec044, 1052, 5061, Lv 50/50); 885 皇都伊修加爾德保衛戰 (ec045, 1068, 5063, Lv 50/50). Quests 70057 賢者行軍行動, 70058 超越幻想，究極武器, 70127 皇都伊修加爾德保衛戰. The project files `quest-battles/5060|5061|5063.json` have null sheet data and must be moved to the InstanceContent path.

| CFC | boss (REF BossMod ModuleInfo NameID / OID) | TC BNpcName text (MEASURED) | other OIDs (REF, no name) |
|---|---|---|---|
| 865 | NameID 2160, OID 14581 | 里塔提恩・薩斯・阿維納 | 14582 ImperialCenturion, 14583 ImperialPilusPrior (spawn during fight), 9020 helper |
| 867 | NameID 2143, OID 14643 | 拉哈布雷亞 | 14644 Firesphere, EObj 2012984 SeaOfPitch |
| 885 | NameID 3330, OID 14943 | 維剎普巨龍 | - |

Source: `tables/bossmod_all_modules.jsonl.gz` and `bossmod_all_enum_ids.jsonl.gz` (awgil/ffxiv_bossmod 6e74941, RealmReborn/Quest/OperationArchon.cs, TheUltimateWeapon.cs, TheStepsOfFaith.cs). Placement: none.

## Appendix D. How this was produced

- Inputs: `data/original-client/quest-battles/index.json` and `<qb>.json` (enemies.layout, allies, sheet, entry), `work/quest-data/cache/records.json` (steps, listenerParamsRaw, nativeId, section), `data/story/quests/quests/<quest>.json` `text` (local TC quest text sheet export), installed TC sheets QuestBattle, TerritoryType, PlaceName, BNpcName, BNpcBase, ModelChara, ENpcResident, Status, ContentFinderCondition, ArrayEventHandler (`D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`, read only), world evidence pack tables listed above, R10 modules/enemies/data (clue).
- Probe scripts were throw-away (session scratchpad); to reproduce: join each `<qb>.json enemies.layout[].levelRow` to `sapphire_legacy_layouts.jsonl.gz layout_instance_id` (name, group) and to raw `bnpcs/<code>/<code>.json` instanceId; search each candidate TC name as a substring in every text row of the quest(s) using the battle; read BNpcBase.ModelChara/Battalion for the base.
- Not done: `tools/job_audit/check_enemy_names.py` (no source was generated); client check of any name (L-5 of wp-quest-battle.md).
