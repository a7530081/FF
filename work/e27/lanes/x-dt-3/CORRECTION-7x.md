# CORRECTION: 7.1-7.3 main story IS in the installed TC data (read-only check, 2026-12-12)

The x-dt-3 claim "7.1-7.3 main story is not in the installed TC data; last Dawntrail MSQ is 70909" is half right and wrongly concluded.
70909 is the last quest, but it IS the 7.3 finale. The 125-quest chain = 100 (7.0) + 7 (7.1) + 8 (7.2) + 10 (7.3).

Sources (local only): named_tables/exd Quest, ScenarioTree (Column4 key `T_VERnnn_xx_yy`, Column6 sort key), JournalGenre;
data/original-client/catalogue/msq.json (already carries `patchSectionKey` / `patch` per quest) and duties.json.

| Patch | ScenarioTree key | JournalGenre | Quests (id first..last) | Count |
|---|---|---|---|---|
| 7.0 | T_VER700_01..04 | 13 黃金遺產 | 70396 前往未知的冒險 .. 70495 黃金遺產 (lv 90-100) | 100 |
| 7.1 | T_VER710_01 | 14 黃金遺產終章 | 70780 來自亞歷山德里亞的消息 .. 70786 與未知的邂逅 | 7 |
| 7.2 | T_VER720_01 | 14 | 70835 來自過去的微光 .. 70842 探究永久之人 | 8 |
| 7.3 | T_VER730_01 | 14 | 70900 暗夜的邀請 .. 70909 迎向明日的路標 | 10 |

7.0 ends at 70495 (sort key 39390, last of 100 genre-13 rows). Sort keys 39400 / 39500 / 39600 start the 7.1 / 7.2 / 7.3 blocks; ids 70787-70834 and 70843-70899 are non-MSQ (side/feature) or empty rows.
Quest.Expansion=5 rows above 70909 (70916-70918) are genre 90 幻影武器, not MSQ; 70945-70950 are Expansion 4 (genre 107/108).

Patch-added content that exists in the sheets (ContentFinderCondition ids, TerritoryType):
- 7.1: 廢棄據點玉韋亞瓦塔實驗站 cfc 1008 (terr 1242, dungeon, via 70782); 王的家人 cfc 1009 (QB, terr 1244, via 70785); 滅 黑暗之雲激鬥戰 1010; 極 永恆女王殲滅戰 1017; 蜃景幻界新月島 1018.
- 7.2: 王城遺跡永護塔底 cfc 1027 (terr 1266, dungeon, via 70840); 澤蓮尼亞殲滅戰 1030 (terr 1270, via 70840) + 極 1031; 阿卡狄亞次重量級 1019-1026; 朱諾：第一巡行 1015.
- 7.3: 永久幽界中央終端 cfc 1028 (terr 1292, dungeon, via 70907); 永恆黑暗殲滅戰 1061 (terr 1295, via 70907) + 極 1062; 桑多利亞：第二巡行 1058; 幻 青龍征魂戰 1042.
- All are also named in duties.json (expansion 5, level 100). Highest MSQ-linked duties are 1028 / 1061.

Version markers: ffxivgame.ver = 2026.11.05.0000.0000 (file mtime Dec 3 18:29, install index files Dec 3 18:30-18:36); the exd export (Quest.exh etc.) was written Dec 3 19:24-19:54, AFTER the install, and contains the 7.3 rows, so it does NOT predate the install. The catalogue README already labels the data "TC 7.3 client sheets".
No quest or duty for 7.4 or later exists in these sheets (max Quest row 70952 is blank/other; max MSQ ScenarioTree key T_VER730_01_10). So the installed TC client is at 7.3 for this data; the TC release at that ver stamp ships up to 7.3 and no further.

Therefore: the lane's "inferred: the installed client is the 7.0 line" is WRONG; the "7.1-7.3 missing, left OPEN" item should be closed. Correct state: the 125 quests cover 7.0-7.3 completely (as far as the TC data goes), the slice-3 range 70480-70909 contains 7.0 tail + all of 7.1/7.2/7.3.
