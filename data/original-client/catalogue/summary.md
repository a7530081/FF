# Content catalogue summary (TC 7.3 client sheets, offline)

Generated 2026-12-06 by work/lane-catalogue/build_summary.py from duties.json, msq.json, job-quests.json. Client version file 2026.11.05.0000.0000. Every number is an engineering count of sheet rows; nothing was run in a client. Labels: sheet values are verified reads of the installed TC sheets; column meanings marked INFERRED are listed in README.md.

## 1. Main-scenario quests per expansion (ScenarioTree sheet, 1,035 quests)

| Expansion (Quest.Expansion) | Quests |
|---|---|
| ARR 新生 | 298 |
| HW 蒼天 | 138 |
| SB 紅蓮 | 162 |
| ShB 漆黑 | 157 |
| EW 曉月 | 155 |
| DT 黃金 | 125 |
| Total | 1035 |

ARR count 298 includes the three start-city branches (Gridania / Ul'dah / Limsa) and their opening quests; the three branches have 3 distinct opening quests and converge. By start branch (quests whose ScenarioTree key names a city): Gridania start: 25, Limsa Lominsa start: 24, Ul'dah start: 26.

### By JournalCategory (the client's own story section) and patch key

| Category id | Name (TC) | Quests | Patch keys (INFERRED from ScenarioTree key) |
|---|---|---|---|
| 1 | 新生艾奧傑亞主線任務 | 215 | 2.0 .. 2.0 |
| 2 | 第七星曆主線任務 | 80 | 2.1 .. 2.5 |
| 3 | 蒼天伊修加爾德主線任務 | 94 | 3.0 .. 3.0 |
| 4 | 龍詩戰爭終章主線任務 | 25 | 3.1 .. 3.3 |
| 5 | 龍詩戰爭尾聲主線任務 | 19 | 3.4 .. 3.5 |
| 6 | 紅蓮解放者主線任務 | 122 | 4.0 .. 4.0 |
| 7 | 解放戰爭戰後主線任務 | 40 | 4.1 .. 4.5 |
| 8 | 漆黑反叛者主線任務 | 106 | 5.0 .. 5.0 |
| 9 | 拂曉回歸主線任務 | 32 | 5.1 .. 5.3 |
| 10 | 末日序曲主線任務 | 19 | 5.4 .. 5.55 |
| 11 | 曉月之終途主線任務 | 108 | 6.0 .. 6.0 |
| 12 | 嶄新的冒險主線任務 | 47 | 6.1 .. 6.55 |
| 13 | 黃金遺產主線任務 | 100 | 7.0 .. 7.0 |
| 14 | 黃金遺產終章主線任務 | 25 | 7.1 .. 7.3 |
| 58 | 拉諾西亞支線任務 | 1 | 2.0 .. 2.0 |
| 59 | 黑衣森林支線任務 | 1 | 2.0 .. 2.0 |
| 60 | 薩納蘭支線任務 | 1 | 2.0 .. 2.0 |

By patch key: 2.0:218, 2.1:10, 2.2:14, 2.3:14, 2.4:18, 2.5:24, 3.0:94, 3.1:8, 3.2:11, 3.3:6, 3.4:10, 3.5:9, 4.0:122, 4.1:11, 4.2:8, 4.3:7, 4.4:7, 4.5:7, 5.0:106, 5.1:10, 5.2:10, 5.3:12, 5.4:10, 5.5:6, 5.55:3, 6.0:108, 6.1:10, 6.2:9, 6.3:9, 6.4:9, 6.5:7, 6.55:3, 7.0:100, 7.1:7, 7.2:8, 7.3:10.

**Chain end:** 70909 「迎向明日的路標」 Lv100, ScenarioTree key `T_VER730_01_10` (7.3 section, 10th and last entry; the highest sort key in the sheet 39690). No key of the form T_VER74x/75x exists. Evidence is the sheet only.

## 2. All duties (ContentFinderCondition sheet: 1066 rows = 799 with a name + 201 blank-name rows that carry a territory (192 quest battles of link type 5, 9 PvP) listed here, plus 66 id-only rows skipped)

Party size = ContentMemberType total players (column 6). Expansion = TerritoryType.ExVersion of the duty's territory; 'n/a' where the row has no territory.

| Duty class (INFERRED from ContentType + size) | Players | ARR 新生 | HW 蒼天 | SB 紅蓮 | ShB 漆黑 | EW 曉月 | DT 黃金 | n/a | Total |
|---|---|---|---|---|---|---|---|---|---|
| Bozja/Zadnor | 24 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| Bozja/Zadnor | 48 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| Bozja/Zadnor | 72 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 2 |
| Eureka | 144 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 4 |
| Masked Carnivale | 1 | 32 | 0 | 0 | 0 | 0 | 0 | 0 | 32 |
| Occult Crescent | 72 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| PvP | 10 | 72 | 0 | 0 | 0 | 0 | 0 | 0 | 72 |
| PvP | 48 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| PvP | 72 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| alliance raid | 24 | 3 | 3 | 3 | 3 | 3 | 2 | 0 | 17 |
| chaotic alliance raid | 24 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| deep dungeon | 4 | 4 | 16 | 10 | 0 | 10 | 0 | 0 | 40 |
| disciples of the land/hand content | 24 | 12 | 0 | 6 | 0 | 0 | 0 | 0 | 18 |
| disciples of the land/hand content | 144 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 3 |
| dungeon | 4 | 31 | 18 | 15 | 13 | 13 | 11 | 0 | 101 |
| gold saucer | 1 | 47 | 0 | 0 | 0 | 0 | 0 | 0 | 47 |
| gold saucer | 2 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| gold saucer | 4 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 8 |
| gold saucer | 8 | 41 | 0 | 0 | 0 | 0 | 0 | 0 | 41 |
| gold saucer | 24 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| gold saucer | 72 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| gold saucer | 144 | 27 | 0 | 0 | 0 | 0 | 0 | 0 | 27 |
| guildhest | 4 | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 13 |
| guildhest | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| island/diadem-type exploration | 72 | 1 | 6 | 0 | 0 | 0 | 0 | 0 | 7 |
| quest battle | 1 | 103 | 53 | 56 | 28 | 19 | 15 | 0 | 274 |
| raid | 8 | 17 | 24 | 24 | 24 | 24 | 16 | 0 | 129 |
| special event | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| special event | 4 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| special event | 144 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| treasure hunt | 8 | 1 | 0 | 3 | 2 | 2 | 2 | 0 | 10 |
| trial | 4 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 5 |
| trial | 8 | 22 | 14 | 17 | 16 | 16 | 11 | 0 | 96 |
| tutorial | 1 | 19 | 0 | 0 | 0 | 0 | 0 | 0 | 19 |
| ultimate | 8 | 0 | 0 | 2 | 1 | 2 | 1 | 0 | 6 |
| variant/criterion dungeon | 4 | 0 | 0 | 0 | 0 | 9 | 0 | 0 | 9 |

Totals by class: quest battle 274, raid 129, gold saucer 128, dungeon 101, trial 101, PvP 78, deep dungeon 40, Masked Carnivale 32, disciples of the land/hand content 21, tutorial 19, alliance raid 17, guildhest 14, treasure hunt 10, variant/criterion dungeon 9, island/diadem-type exploration 7, ultimate 6, special event 4, Eureka 4, Bozja/Zadnor 4, chaotic alliance raid 1, Occult Crescent 1.

### Party composition (ContentMemberType rows in use)

| ContentMemberType id | Total players | Parties | Per party | Roles per party (INFERRED order T/H/Melee/Ranged) | Duties |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | none | 372 |
| 2 | 4 | 1 | 4 | T1/H1/M1/R1 | 122 |
| 3 | 8 | 1 | 8 | T2/H2/M2/R2 | 242 |
| 4 | 24 | 3 | 8 | T1/H2/M3/R2 | 17 |
| 7 | 72 | 9 | 8 | none | 4 |
| 8 | 72 | 9 | 8 | T1/H2/M3/R2 | 3 |
| 10 | 2 | 1 | 2 | none | 3 |
| 11 | 4 | 1 | 4 | none | 53 |
| 12 | 72 | 9 | 8 | none | 3 |
| 13 | 8 | 1 | 8 | none | 2 |
| 16 | 72 | 9 | 8 | none | 4 |
| 18 | 48 | 12 | 4 | none | 2 |
| 19 | 144 | 18 | 8 | none | 35 |
| 20 | 2 | 1 | 2 | none | 1 |
| 23 | 8 | 1 | 8 | none | 39 |
| 25 | 24 | 3 | 8 | none | 18 |
| 26 | 24 | 3 | 8 | none | 1 |
| 28 | 48 | 6 | 8 | none | 1 |
| 29 | 10 | 2 | 5 | none | 66 |
| 30 | 10 | 2 | 5 | none | 6 |
| 31 | 4 | 1 | 4 | T1/H1/M1/R1 | 3 |
| 32 | 24 | 3 | 8 | none | 1 |
| 33 | 24 | 3 | 8 | T2/H2/M2/R2 | 1 |
| 35 | 72 | 9 | 8 | none | 1 |

Roles are per party. Alliance rows (total 24) read T1/H2/M3/R2 per party of 8 in the sheet; the meaning of this triple (minimum or composition) is not confirmed.

## 3. Duties required by the main scenario (98 duties: 95 direct, 3 only through a prerequisite gate)

Definition (sheet evidence, parameter meaning INFERRED from names): an MSQ quest has an `INSTANCEDUNGEON#` quest parameter whose argument is an InstanceContent row (mapped to ContentFinderCondition through InstanceContent.ContentFinderCondition), or lists the duty in `Quest.InstanceContent[]` (accept prerequisite: duty must be cleared; only quest 65899 艾奧傑亞的支柱 uses it, with the three Hard primals). A parameter equal to the quest's own `InstanceContentUnlock` would be an unlock reward, not an entry; none of the MSQ references turned out to be of that kind (`msqReferencedOnly` = 0). **Gates:** the sheet `QuestAcceptAdditionCondition` adds accept conditions to 4 MSQ quests; two of them (65961 慶功會為誰而開 and 69307 光之戰士的起源) require the non-MSQ quest 66031 希望之光, whose prerequisite chain contains the three Crystal Tower quests 古代人迷宮 / 希爾科斯塔 / 暗之世界 that enter the three 24-player Crystal Tower alliance raids. These three are counted as required with role 'transitive gate' (`msqGateRequiredBy`, `msqRequiredViaGateOnly`). Quests 67199, 70057 and 69307 (and non-MSQ 66572) also carry an accept-condition value 17 that is not a quest id; its meaning is unknown (gap).

Counts below include the 3 gate-only alliance raids in the 24-player column.

| Duty expansion | 4 players | 8 players | 24 players | Total |
|---|---|---|---|---|
| ARR 新生 | 15 | 8 | 3 | 26 |
| HW 蒼天 | 9 | 4 | 0 | 13 |
| SB 紅蓮 | 8 | 4 | 0 | 12 |
| ShB 漆黑 | 11 | 4 | 0 | 15 |
| EW 曉月 | 11 | 7 | 0 | 18 |
| DT 黃金 | 9 | 5 | 0 | 14 |
| Total | 63 | 32 | 3 | 98 |

Combined view requested (solo = MSQ quest battles counted by the quest's expansion; 4/8/24 = required duties counted by the duty's territory expansion; 24 = Crystal Tower alliance raids via the 希望之光 gate):

| Expansion | solo (quest battles) | 4 (dungeons+4-man trials) | 8 (trials) | 24 (alliance raids) |
|---|---|---|---|---|
| ARR 新生 | 33 | 15 | 8 | 3 |
| HW 蒼天 | 13 | 9 | 4 | 0 |
| SB 紅蓮 | 15 | 8 | 4 | 0 |
| ShB 漆黑 | 11 | 11 | 4 | 0 |
| EW 曉月 | 8 | 11 | 7 | 0 |
| DT 黃金 | 5 | 9 | 5 | 0 |
| Total | 85 | 63 | 32 | 3 |

Same, by class and size:

| Class | 4 players | 8 players | 24 players |
|---|---|---|---|
| alliance raid | 0 | 0 | 3 |
| dungeon | 59 | 0 | 0 |
| trial | 4 | 32 | 0 |

## 4. Client NPC party systems (DawnContent) versus MSQ-required duties

| Party size | MSQ-required duties | With a DawnContent row | Without |
|---|---|---|---|
| 4 players | 63 | 63 | 0 |
| 8 players | 32 | 4 | 28 |
| 24 players | 3 | 0 | 3 |
| All | 98 | 67 | 31 |

DawnContent rows total: 74 (rows 1-35 carry member NPC lists = Trust; rows 200-238 carry none = Duty Support; split INFERRED). Rows by kind among covered MSQ duties: {'duty support': 32, 'trust': 35}.

| Duty expansion | MSQ-required | With DawnContent row |
|---|---|---|
| ARR 新生 | 26 | 15 |
| HW 蒼天 | 13 | 9 |
| SB 紅蓮 | 12 | 8 |
| ShB 漆黑 | 15 | 11 |
| EW 曉月 | 18 | 12 |
| DT 黃金 | 14 | 12 |

The DawnContent sheet gives which duties the client covers and (Trust rows only) the candidate member NPC rows with names. It does not give the party's role composition; Duty Support rows list no members.

## 5. Quest battles in the main scenario

| Expansion (of quest) | Quests with a quest battle | Quest-battle parameters |
|---|---|---|
| ARR 新生 | 33 | 33 |
| HW 蒼天 | 13 | 13 |
| SB 紅蓮 | 15 | 15 |
| ShB 漆黑 | 11 | 11 |
| EW 曉月 | 8 | 8 |
| DT 黃金 | 5 | 5 |
| Total | 85 | 85 |

Resolution: QuestBattle sheet row = param arg: 52; ContentFinderCondition(ContentType 7).Content = param arg: 33. Party size of the quest battle (from the territory's ContentFinderCondition ContentType 7 row where resolved):

| Players | Quest battles |
|---|---|
| 1 | 85 |

The QuestBattle sheet has 201 rows (ids 0-200); later quest battles (params 5001..5082) exist only as ContentFinderCondition rows of ContentType 7 (82 rows). Every one of the 85 resolves to a ContentFinderCondition row that is listed in `duties.json` (field `questBattle`; the 192 blank-name link-type-5 rows are included).

MSQ quests whose sheet marks a duty entry (listener 5010000) but carry no INSTANCEDUNGEON/QUESTBATTLE parameter: 66280 蠻神拉姆, 68009 二人的足跡, 68022 海底探索, 68047 藍色的宿敵, 68052 響徹草原的歡呼聲, 68822 最後的享樂城市, 68824 迫近的誘惑, 68829 大概可以吃, 68839 水晶都的氣魄, 68875 搖曳的燈火, 69149 躍動於枕木之上, 69185 他們的都城, 69938 不分喜惡, 69961 最大的貢獻, 70271 尋味拉札漢, 70473 嗷嗷有勁能量特飲. These may be instanced areas without a ContentFinderCondition or duties not resolvable from the sheet; **gap**.

## 6. Everything required by the main scenario with more than 4 players (35 duties)

| CFC id | Name (TC) | Class | Players | Expansion | Lv | Unrestricted/undersized flag | DawnContent | Required by MSQ quest(s) |
|---|---|---|---|---|---|---|---|---|
| 59 | 真 伊弗利特殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 65899, 68025 |
| 60 | 真 泰坦殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 65899, 67881 |
| 61 | 真 迦樓羅殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 65899 |
| 66 | 善王莫古爾・莫古XII世殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 66726 |
| 72 | 真 利維坦殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 66897 |
| 77 | 真 拉姆殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 69421 |
| 79 | 真 濕婆殲滅戰 | trial | 8 | ARR 新生 | 50 | yes | no | 65620 |
| 84 | 那布里亞勒斯討伐戰 | trial | 8 | ARR 新生 | 50 | yes | no | 65905 |
| 86 | 真 羅波那殲滅戰 | trial | 8 | HW 蒼天 | 53 | yes | no | 67152 |
| 88 | 真 俾斯麥殲滅戰 | trial | 8 | HW 蒼天 | 57 | yes | no | 67183 |
| 90 | 圓桌騎士殲滅戰 | trial | 8 | HW 蒼天 | 60 | yes | no | 67205 |
| 92 | 水晶塔 古代人迷宮 | alliance raid | 24 | ARR 新生 | 50 | yes | no | ; via gate 65961 (gate 66031), 69307 (gate 66031) |
| 102 | 水晶塔 希爾科斯塔 | alliance raid | 24 | ARR 新生 | 50 | yes | no | ; via gate 65961 (gate 66031), 69307 (gate 66031) |
| 111 | 水晶塔 暗之世界 | alliance raid | 24 | ARR 新生 | 50 | yes | no | ; via gate 65961 (gate 66031), 69307 (gate 66031) |
| 169 | 尼德霍格征龍戰 | trial | 8 | HW 蒼天 | 60 | yes | no | 67781 |
| 239 | 神龍殲滅戰 | trial | 8 | SB 紅蓮 | 70 | yes | no | 68089 |
| 243 | 須佐之男殲滅戰 | trial | 8 | SB 紅蓮 | 63 | yes | no | 68025, 68068 |
| 263 | 吉祥天女殲滅戰 | trial | 8 | SB 紅蓮 | 67 | yes | no | 68068 |
| 537 | 月讀殲滅戰 | trial | 8 | SB 紅蓮 | 70 | yes | no | 68610 |
| 657 | 緹坦妮雅殲滅戰 | trial | 8 | ShB 漆黑 | 73 | yes | no | 68856 |
| 666 | 無瑕靈君殲滅戰 | trial | 8 | ShB 漆黑 | 79 | yes | no | 69179 |
| 687 | 黑迪斯殲滅戰 | trial | 8 | ShB 漆黑 | 80 | yes | no | 69190 |
| 738 | 光之戰士殲滅戰 | trial | 8 | ShB 漆黑 | 80 | yes | no | 69314 |
| 790 | 海德林殲滅戰 | trial | 8 | EW 曉月 | 89 | yes | yes | 69985 |
| 796 | 終結之戰 | trial | 8 | EW 曉月 | 90 | yes | no | 70000 |
| 802 | 佐狄亞克殲滅戰 | trial | 8 | EW 曉月 | 83 | yes | no | 69934 |
| 832 | 艷翼蛇鳥殲滅戰 | trial | 8 | DT 黃金 | 93 | no | yes | 70430 |
| 870 | 巴爾巴莉希亞殲滅戰 | trial | 8 | EW 曉月 | 90 | yes | no | 70133 |
| 886 | 盧比坎特殲滅戰 | trial | 8 | EW 曉月 | 90 | yes | no | 70213 |
| 949 | 高貝扎殲滅戰 | trial | 8 | EW 曉月 | 90 | yes | no | 70278 |
| 964 | 澤羅姆斯殲滅戰 | trial | 8 | EW 曉月 | 90 | yes | no | 70284 |
| 984 | 永恆女王殲滅戰 | trial | 8 | DT 黃金 | 100 | no | no | 70495 |
| 995 | 佐拉加殲滅戰 | trial | 8 | DT 黃金 | 99 | no | yes | 70481 |
| 1030 | 澤蓮尼亞殲滅戰 | trial | 8 | DT 黃金 | 100 | no | no | 70840 |
| 1061 | 永恆黑暗殲滅戰 | trial | 8 | DT 黃金 | 100 | no | yes | 70907 |

All other >4 requirements are 8-player trials (Hard and normal 8-player trials). The three 24-player entries are required only through the 希望之光 gate and are listed with the gate quest in `msqGateRequiredBy`. No 8-player raid is required in this sheet. Duties reached only through cutscene or Lua flows are invisible here (README gaps).

## 7. Job quests (job-quests.json)

| Id | Name | Abbr | Kind | Role | Start Lv | Unlock quest | Own chain | Parent-class chain | Role quests |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 劍術士 | GLA | base class | tank | 1 | - | 10 | 0 | 11 |
| 2 | 格鬥士 | PGL | base class | melee DPS | 1 | - | 10 | 0 | 11 |
| 3 | 斧術士 | MRD | base class | tank | 1 | - | 10 | 0 | 11 |
| 4 | 槍術士 | LNC | base class | melee DPS | 1 | - | 10 | 0 | 11 |
| 5 | 弓術士 | ARC | base class | ranged DPS (physical/magical) | 1 | - | 10 | 0 | 11 |
| 6 | 幻術士 | CNJ | base class | healer | 1 | - | 10 | 0 | 11 |
| 7 | 咒術士 | THM | base class | ranged DPS (physical/magical) | 1 | - | 10 | 0 | 11 |
| 8 | 木工師 | CRP | crafter | - | 1 | - | 22 | 0 | 0 |
| 9 | 鍛造師 | BSM | crafter | - | 1 | - | 22 | 0 | 0 |
| 10 | 甲冑師 | ARM | crafter | - | 1 | - | 22 | 0 | 0 |
| 11 | 金工師 | GSM | crafter | - | 1 | - | 22 | 0 | 0 |
| 12 | 皮革師 | LTW | crafter | - | 1 | - | 22 | 0 | 0 |
| 13 | 裁縫師 | WVR | crafter | - | 1 | - | 22 | 0 | 0 |
| 14 | 鍊金術師 | ALC | crafter | - | 1 | - | 22 | 0 | 0 |
| 15 | 烹調師 | CUL | crafter | - | 1 | - | 22 | 0 | 0 |
| 16 | 採掘師 | MIN | gatherer | - | 1 | - | 22 | 0 | 0 |
| 17 | 園藝師 | BTN | gatherer | - | 1 | - | 22 | 0 | 0 |
| 18 | 漁師 | FSH | gatherer | - | 1 | - | 22 | 0 | 0 |
| 19 | 騎士 | PLD | advanced job | tank | 1 | 66591 自由騎士的誓約 Lv30 | 19 | 10 | 29 |
| 20 | 武僧 | MNK | advanced job | melee DPS | 1 | 66597 亡國的雷鳴 Lv30 | 19 | 10 | 29 |
| 21 | 戰士 | WAR | advanced job | tank | 1 | 66585 責任與使命 Lv30 | 20 | 10 | 29 |
| 22 | 龍騎士 | DRG | advanced job | melee DPS | 1 | 66603 龍眼 Lv30 | 20 | 10 | 29 |
| 23 | 吟遊詩人 | BRD | advanced job | ranged DPS (physical/magical) | 1 | 66621 詩與弓交織的旋律 Lv30 | 19 | 10 | 29 |
| 24 | 白魔道士 | WHM | advanced job | healer | 1 | 66615 偉人的後繼者 Lv30 | 20 | 10 | 29 |
| 25 | 黑魔道士 | BLM | advanced job | ranged DPS (physical/magical) | 1 | 66609 罪人的低語，命運的神諭 Lv30 | 19 | 10 | 29 |
| 26 | 巴術士 | ACN | base class | ranged DPS (physical/magical) | 1 | - | 11 | 0 | 11 |
| 27 | 召喚士 | SMN | advanced job | ranged DPS (physical/magical) | 1 | 66627 業火的召喚 Lv30 | 19 | 11 | 29 |
| 28 | 學者 | SCH | advanced job | healer | 1 | 66633 被遺忘的學問 Lv30 | 19 | 11 | 29 |
| 29 | 雙劍士 | ROG | base class | melee DPS | 1 | - | 10 | 0 | 11 |
| 30 | 忍者 | NIN | advanced job | melee DPS | 1 | 65748 月與影 Lv30 | 22 | 10 | 29 |
| 31 | 機工士 | MCH | job | ranged DPS (physical/magical) | 30 | 67232 工坊救星 Lv50 | 22 | 0 | 29 |
| 32 | 暗黑騎士 | DRK | job | tank | 30 | 67589 來自深淵 Lv50 | 18 | 0 | 29 |
| 33 | 占星術師 | AST | job | healer | 30 | 67548 通往天界之路 Lv50 | 20 | 0 | 29 |
| 34 | 武士 | SAM | job | melee DPS | 50 | 68095 武士之路 Lv50 | 13 | 0 | 29 |
| 35 | 赤魔道士 | RDM | job | ranged DPS (physical/magical) | 50 | 68112 成為赤魔道士 Lv50 | 13 | 0 | 29 |
| 36 | 青魔道士 | BLU | limited job | ranged DPS (physical/magical) | 1 | 68728 自稱青魔道士的男子 Lv50 | 26 | 0 | 0 |
| 37 | 絕槍戰士 | GNB | job | tank | 60 | 68797 成為絕槍戰士 Lv60 | 7 | 0 | 29 |
| 38 | 舞者 | DNC | job | ranged DPS (physical/magical) | 60 | 68785 舞者降臨 Lv60 | 7 | 0 | 29 |
| 39 | 奪魂者 | RPR | job | melee DPS | 70 | 69609 何謂奪魂者 Lv70 | 6 | 0 | 29 |
| 40 | 賢者 | SGE | job | healer | 70 | 69603 賢者的誓詞 Lv70 | 6 | 0 | 29 |
| 41 | 毒蛇劍士 | VPR | job | melee DPS | 80 | 70384 自稱毒蛇劍士的男人 Lv80 | 6 | 0 | 29 |
| 42 | 繪靈法師 | PCT | job | ranged DPS (physical/magical) | 80 | 70390 繪靈法師的繼承者 Lv80 | 6 | 0 | 29 |
