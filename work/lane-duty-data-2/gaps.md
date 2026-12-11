# lane-duty-data-2 gaps: what a live measurement or another source must fill

Paths checked for every duty: installed TC sheets (InstanceContent, InstanceContentTextData, BNpcName, Action, EObjName, catalogue duties/msq), world-evidence-pack tables (bossmod_all_*, cactbot_*, stats_monster_hp_*, stats_lodestone_*, stats_duty_chest_*, sapphire_legacy_layouts, boss_aggro_distances, tw_client_placement_references not used), Aku catalogue, v5-runtime live_logs (only territory 293 has a session), state/conversion-cache markers (own bg only).

## Gap classes (count of gap lines; HP/mechanic lines are per boss, the others per duty)

- HP missing: 145
- entry position unknown (no own-bg markers): 59
- cactbot timeline not attributable to every listed boss (action-id overlap rule): 15
- no mechanic source: 11
- exit object position unknown: 4
- no timeline source (no cactbot timeline, BossMod has no delays): 1

## What fills each class

- Boss HP: no TW-valid HP source exists in the pack. Needs (a) a live measurement in the owner's client (target HP at the duty's level sync) or (b) derivation from BNpcBase HP rate x ParamGrow at the sync level (formula not applied here). The only values present are the Global 2024-07-09 ACT-log maxima for CFC 829 and 831 (see boss hp.context); not TW 7.3.
- Timelines: cactbot timeline exists only for a few territories (Global, overlay). Everything else needs a recording of the owner's client (cast starts with timestamps) or a trusted TW log. BossMod gives actions and shapes, no schedule.
- Entry/exit positions: entry needs the client's PopRange pick at arrival (opcode capture, measurement M4 in lane-duty duty-flow.md); exit object positions come from observation of EObj 2000139 only where AkuTrack has rows; 4.x-7.x territories have no own-bg converted markers unless noted per duty.
- Boss identity: no listed boss is left without a BNpcName id in this run, but some got it through an inferred English-name join (count in summary.md) (Lodestone name = AkuTrack Singular_en of a name observed in the territory) and some from the earlier deep file. Confirming them needs the encounter's Level/ENpc rows of that territory (not scanned here) or a client capture. - Mechanic source: bosses with no BossMod module have no actions, shapes or add list at all (gap lines 'no mechanic source'); they need a recorded fight.
- Placement caveat: AkuTrack rows with BNpcBase 434 and 9020 recur in many territories (shared/generic bases); they are listed as observed, never as boss identity or model evidence.
- Same-named boss sections: Lodestone shows N sections but fewer distinct names for some duties; a live pass through the duty must list the bosses.
- Adds: counts, spawn timing and add base ids are not in any source; BossMod OID rows only give candidate bases.
- Mechanic timing/targeting/enrage: not in any source here (BossMod has no delays).
- 24-player alliance raids: boss rosters come from BossMod/Lodestone; no timeline, no HP, no placement rows beyond AkuTrack.

## Per duty

### 238 漂流海域賽蓮海
- entry position unknown (no own-bg markers)
- no mechanic source for boss 盧加特
- no mechanic source for boss 獄長
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 盧加特
- HP missing for boss 獄長
- HP missing for boss 羅蕾萊

### 243 須佐之男殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 須佐之男

### 240 試煉行路巴兒達木霸道
- entry position unknown (no own-bg markers)
- no mechanic source for boss 巴兒達木魔像
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 加魯拉
- HP missing for boss 巴兒達木魔像
- HP missing for boss 胡鷹
- HP missing for boss 巴兒達木的獵人

### 241 解放決戰多瑪王城
- entry position unknown (no own-bg markers)
- HP missing for boss 魔導後衛
- HP missing for boss 魔導六輪裝甲
- HP missing for boss 強化格林瓦特

### 263 吉祥天女殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 吉祥天女

### 242 巨砲要塞帝國白山堡
- entry position unknown (no own-bg markers)
- HP missing for boss 魔導機車大魔
- HP missing for boss 實驗體024號
- HP missing for boss 煉獄炎魔

### 239 神龍殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 神龍

### 247 紅蓮決戰阿拉米格
- entry position unknown (no own-bg markers)
- HP missing for boss 守衛機蠍
- HP missing for boss 奧盧斯・瑪爾・亞希納
- HP missing for boss 芝諾斯・耶・加爾烏斯

### 279 沉沒神殿斯卡拉遺跡
- entry position unknown (no own-bg markers)
- HP missing for boss 凱爾派
- HP missing for boss 舊日靈偶
- HP missing for boss 直言不諱 赫羅德里克

### 537 月讀殲滅戰
- exit object position unknown
- entry position unknown (no own-bg markers)
- HP missing for boss 月讀

### 585 死亡大地終末焦土
- entry position unknown (no own-bg markers)
- HP missing for boss 赫德提特
- HP missing for boss 次品無人機
- HP missing for boss 霧龍

### 611 國境防線基姆利特暗區
- entry position unknown (no own-bg markers)
- no mechanic source for boss 安妮亞・庫奧・索拉努斯
- no mechanic source for boss 茱莉亞・庫奧・索拉努斯
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 魔導巨兵三型B式
- HP missing for boss 普羅米修士
- HP missing for boss 安妮亞・庫奧・索拉努斯
- HP missing for boss 茱莉亞・庫奧・索拉努斯
- HP missing for boss 禁衛巨兵
- HP missing for boss 禁衛巨兵二型
- HP missing for boss 茱莉亞・庫奧・索拉努斯

### 676 殺戮鄉村水灘村
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 得到寬恕的失調
- HP missing for boss 得到寬恕的泰絲琳
- HP missing for boss 斐利亞

### 649 水妖幻園多恩美格禁園
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 美眼 因克・佐恩
- HP missing for boss 格里奧勒
- HP missing for boss 樂聖 因克・佐恩

### 657 緹坦妮雅殲滅戰
- exit object position unknown
- entry position unknown (no own-bg markers)
- HP missing for boss 緹坦妮雅

### 651 文明古跡奇坦那神影洞
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 洛查特爾
- HP missing for boss 大腳野蝠
- HP missing for boss 艾洛斯
- HP missing for boss 隆卡沉睡守衛

### 656 避暑離宮馬利卡大井
- entry position unknown (no own-bg markers)
- no mechanic source for boss 金剛爪 奈寨德・夏
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 大犰狳
- HP missing for boss 水陸兩用塔羅斯
- HP missing for boss 斯托爾戈
- HP missing for boss 金剛爪 奈寨德・夏

### 659 偽造天界格魯格火山
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 得到寬恕的殘忍
- HP missing for boss 得到寬恕的無常
- HP missing for boss 得到寬恕的猥褻

### 666 無瑕靈君殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 無瑕靈君

### 652 終末幻想亞馬烏羅提
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 第一之獸
- HP missing for boss 終末的指引
- HP missing for boss 至大災獸

### 687 黑迪斯殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 黑迪斯

### 692 魔法宮殿宇宙宮
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 宮殿的隱者
- HP missing for boss 涼南茜
- HP missing for boss 盧格斯

### 714 黑風海底阿尼德羅追憶館
- entry position unknown (no own-bg markers)
- HP missing for boss 不明物體
- HP missing for boss 克琉普斯
- HP missing for boss 魯克嘶・蒂母

### 737 漆黑決戰諾弗蘭特
- entry position unknown (no own-bg markers)
- HP missing for boss 幻光盜賊
- HP missing for boss 幻光亡靈法師
- HP missing for boss 幻光狂戰士

### 738 光之戰士殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 光之戰士

### 746 魔術工坊瑪托雅工作室
- entry position unknown (no own-bg markers)
- HP missing for boss 土泥人
- HP missing for boss 水滴精
- HP missing for boss 仙子豬之母

### 777 黃金平原帕戈爾贊草原
- entry position unknown (no own-bg markers)
- no mechanic source for boss 魔導要塞
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 阿姆魯克
- HP missing for boss 魔導要塞
- HP missing for boss 真月巴哈姆特
- HP missing for boss 魔導核心

### 783 異形樓閣佐特塔
- entry position unknown (no own-bg markers)
- no mechanic source for boss 馬格
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 拉格
- HP missing for boss 多格
- HP missing for boss 馬格
- HP missing for boss 梅加斯三姐妹

### 785 魔導神門巴別塔
- entry position unknown (no own-bg markers)
- HP missing for boss 巴爾納伯
- HP missing for boss 盧格
- HP missing for boss 阿尼瑪

### 802 佐狄亞克殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 佐狄亞克

### 789 末日樹海萬相森國
- entry position unknown (no own-bg markers)
- HP missing for boss 終末的搶奪
- HP missing for boss 終末的破壞
- HP missing for boss 斯伐婆奴

### 787 創造環境極北造物院
- entry position unknown (no own-bg markers)
- HP missing for boss 呂薩
- HP missing for boss 拉冬之王
- HP missing for boss 赫密士

### 786 星海深幽尋因星晶鏡
- entry position unknown (no own-bg markers)
- HP missing for boss 迷執愛戀的莉維亞
- HP missing for boss 強執忠義的里塔提恩
- HP missing for boss 邪執外道的亞蒙

### 790 海德林殲滅戰
- exit object position unknown
- entry position unknown (no own-bg markers)
- HP missing for boss 海德林

### 792 最終幻想末世終跡
- entry position unknown (no own-bg markers)
- HP missing for boss 變異的格雷布洛弗
- HP missing for boss 和平捍衛者
- HP missing for boss 拉啦

### 796 終結之戰
- exit object position unknown
- entry position unknown (no own-bg markers)
- HP missing for boss 謳歌終結之物

### 844 近東秘寶阿爾扎達爾海底遺跡群
- entry position unknown (no own-bg markers)
- HP missing for boss 阿蔔迦
- HP missing for boss 裝甲戰車
- HP missing for boss 門奴

### 869 異界孤城特羅亞宮廷
- entry position unknown (no own-bg markers)
- HP missing for boss 夢魔
- HP missing for boss 貝雅特麗齊
- HP missing for boss 斯卡米留尼

### 870 巴爾巴莉希亞殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 巴爾巴莉希亞

### 896 雪山奧窟冥魂石洞
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 白雪獸
- HP missing for boss 大型伽拉忒亞人偶
- HP missing for boss 凱納槽
- HP missing for boss 白嶺獅鷲
- HP missing for boss 成熟的醫官鳥

### 886 盧比坎特殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 盧比坎特

### 822 間歇靈泉哈姆島
- entry position unknown (no own-bg markers)
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 林巴克爾
- HP missing for boss 阿爾卡斯
- HP missing for boss 八足巨妖

### 949 高貝扎殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 高貝扎

### 823 異界深淵月面地下溪谷
- entry position unknown (no own-bg markers)
- HP missing for boss 暗黑精靈
- HP missing for boss 達姆希安蟻獅
- HP missing for boss 杜蘭特

### 964 澤羅姆斯殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 澤羅姆斯

### 826 叢林激流生息河岸
- entry position unknown (no own-bg markers)
- HP missing for boss 首領海牛
- HP missing for boss 瞌睡怪
- HP missing for boss 亞巴頓

### 824 通天絕壁沃克佐莫山
- entry position unknown (no own-bg markers)
- HP missing for boss 遼刻特特雪精
- HP missing for boss 卡德由夜鳥
- HP missing for boss 固伏魯

### 832 艷翼蛇鳥殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 艷翼蛇鳥

### 829 神聖禁地深空天坑
- entry position unknown (no own-bg markers)

### 831 前哨基地先鋒營
- entry position unknown (no own-bg markers)

### 825 魂魄工廠創生設施
- entry position unknown (no own-bg markers)
- HP missing for boss 赫爾佩伽里斯
- HP missing for boss 欺騙者
- HP missing for boss 實驗體安波羅修

### 995 佐拉加殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 佐拉加

### 827 記憶幻想亞歷山德里亞
- entry position unknown (no own-bg markers)
- HP missing for boss 反病毒程式X
- HP missing for boss 軟性融合體
- HP missing for boss 清除者

### 984 永恆女王殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 永恆女王

### 1008 廢棄據點玉韋亞瓦塔實驗站
- entry position unknown (no own-bg markers)
- HP missing for boss 林德布魯姆札戈斧龍
- HP missing for boss 卡尼洛喀站長
- HP missing for boss 魯尼皮亞提

### 1027 王城遺跡永護塔底
- entry position unknown (no own-bg markers)
- HP missing for boss 高康特
- HP missing for boss 士兵S0
- HP missing for boss 靈變柱

### 1030 澤蓮尼亞殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 澤蓮尼亞

### 1028 永久幽界中央終端
- entry position unknown (no own-bg markers)
- no mechanic source for boss 某位處刑人的記憶【枯黃】
- no mechanic source for boss 某位處刑人的記憶【翠綠】
- no mechanic source for boss 某位處刑人的記憶【蒼藍】
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 某位醫療主任的記憶
- HP missing for boss 某位處刑人的記憶【緋紅】
- HP missing for boss 某位處刑人的記憶【枯黃】
- HP missing for boss 某位處刑人的記憶【翠綠】
- HP missing for boss 某位處刑人的記憶【蒼藍】
- HP missing for boss 某些人的記憶

### 1061 永恆黑暗殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 永恆黑暗 
- no timeline source (no cactbot timeline, BossMod has no delays)
