# lane-duty-data gaps: what a live measurement or another source must fill

Paths checked for every duty: installed TC sheets (InstanceContent, InstanceContentTextData, BNpcName, Action, EObjName, catalogue duties/msq), world-evidence-pack tables (bossmod_all_*, cactbot_*, stats_monster_hp_*, stats_lodestone_*, stats_duty_chest_*, sapphire_legacy_layouts, boss_aggro_distances, tw_client_placement_references not used), Aku catalogue, v5-runtime live_logs (only territory 293 has a session), state/conversion-cache markers (own bg only).

## Gap classes (count of gap lines; HP/mechanic lines are per boss, the others per duty)

- HP missing: 112
- no timeline source (no cactbot timeline, BossMod has no delays): 30
- entry position unknown (no own-bg markers): 27
- no mechanic source: 23
- exit object position unknown: 8
- entrance marker not matched: 3
- Lodestone lists 4 boss sections but 2 distinct names: a same-named boss may be missing from the list: 1
- Lodestone lists 3 boss sections but 2 distinct names: a same-named boss may be missing from the list: 1
- cactbot timeline not attributable to every listed boss (action-id overlap rule): 1

## What fills each class

- Boss HP: no TW-valid HP source exists in the pack. Needs (a) a live measurement in the owner's client (target HP at the duty's level sync) or (b) derivation from BNpcBase HP rate x ParamGrow at the sync level (formula not applied here). The only value present (泰坦 349333, Global 2024 log) is not TW 7.3.
- Timelines: cactbot timeline exists only for a few territories (Global, overlay). Everything else needs a recording of the owner's client (cast starts with timestamps) or a trusted TW log. BossMod gives actions and shapes, no schedule.
- Entry/exit positions: entry needs the client's PopRange pick at arrival (opcode capture, measurement M4 in lane-duty duty-flow.md); exit object positions come from observation of EObj 2000139 only where AkuTrack has rows; 2.x/3.x trials and Crystal Tower territories have no own-bg converted markers.
- Boss identity: no listed boss is left without a BNpcName id in this run, but some got it through an inferred English-name join (count in summary.md) (Lodestone name = AkuTrack Singular_en of a name observed in the territory) and some from the earlier deep file. Confirming them needs the encounter's Level/ENpc rows of that territory (not scanned here) or a client capture. - Mechanic source: bosses with no BossMod module have no actions, shapes or add list at all (gap lines 'no mechanic source'); they need a recorded fight.
- Placement caveat: AkuTrack rows with BNpcBase 434 and 9020 recur in many territories (shared/generic bases); they are listed as observed, never as boss identity or model evidence.
- Same-named boss sections: Lodestone shows N sections but fewer distinct names for some duties; a live pass through the duty must list the bosses.
- Adds: counts, spawn timing and add base ids are not in any source; BossMod OID rows only give candidate bases.
- Mechanic timing/targeting/enrage: not in any source here (BossMod has no delays).
- 24-player alliance raids: boss rosters come from BossMod/Lodestone; no timeline, no HP, no placement rows beyond AkuTrack.

## Per duty

### 4 天然要害沙斯塔夏溶洞
- HP missing for boss 銳牙夸爾
- HP missing for boss 麥迪森船長
- HP missing for boss 海虎牙 鄧恩
- no timeline source (no cactbot timeline, BossMod has no delays)

### 2 地下靈殿塔姆・塔拉墓園
- no mechanic source for boss 遺恨者 奧克塔韋爾
- no mechanic source for boss 衛月祭司
- Lodestone lists 4 boss sections but 2 distinct names: a same-named boss may be missing from the list
- HP missing for boss 虛無魂魔
- HP missing for boss 主宰者 加爾梵斯
- HP missing for boss 遺恨者 奧克塔韋爾
- HP missing for boss 衛月祭司
- no timeline source (no cactbot timeline, BossMod has no delays)

### 3 封鎖坑道銅鈴銅山
- HP missing for boss 憤怒的科托斯
- HP missing for boss 怒水腐液
- HP missing for boss 強腕的居格斯
- no timeline source (no cactbot timeline, BossMod has no delays)

### 56 伊弗利特討伐戰
- entrance marker not matched
- HP missing for boss 伊弗利特

### 1 監獄廢墟托托・拉克千獄
- exit object position unknown
- no mechanic source for boss 豹尾花
- Lodestone lists 3 boss sections but 2 distinct names: a same-named boss may be missing from the list
- HP missing for boss 豹尾花
- HP missing for boss 霸星蛛蠍
- no timeline source (no cactbot timeline, BossMod has no delays)

### 6 名門府邸靜語莊園
- exit object position unknown
- no mechanic source for boss 莊園的小丑
- HP missing for boss 隨從女工
- HP missing for boss 莊園的小丑
- HP missing for boss 莊園的總管
- HP missing for boss 阿芒迪娜女士
- no timeline source (no cactbot timeline, BossMod has no delays)

### 8 休養勝地布雷福洛克斯野營地
- HP missing for boss 大黃鵜鶘
- HP missing for boss 獄炎火蛟
- HP missing for boss 水棲蠑螈
- HP missing for boss 阿傑特
- no timeline source (no cactbot timeline, BossMod has no delays)

### 57 泰坦討伐戰
- entrance marker not matched
- HP missing for boss 泰坦

### 11 對龍城塞石衛塔
- exit object position unknown
- HP missing for boss 丘都尤都
- HP missing for boss 柯西切
- HP missing for boss 足枷冰龍
- no timeline source (no cactbot timeline, BossMod has no delays)

### 58 迦樓羅討伐戰
- exit object position unknown
- entrance marker not matched
- HP missing for boss 迦樓羅
- no timeline source (no cactbot timeline, BossMod has no delays)

### 15 神兵要塞帝國南方堡
- exit object position unknown
- HP missing for boss 莉維亞・薩斯・尤尼烏斯
- HP missing for boss 魔導死神改
- HP missing for boss 魔導先鋒強襲型
- no timeline source (no cactbot timeline, BossMod has no delays)

### 16 最終決戰天幕魔導城
- exit object position unknown
- HP missing for boss 蓋烏斯・范・巴艾薩
- HP missing for boss 魔導巨兵二型
- HP missing for boss 尼祿・托爾・斯卡艾瓦
- no timeline source (no cactbot timeline, BossMod has no delays)

### 830 究極武器破壞作戰
- entry position unknown (no own-bg markers)
- HP missing for boss 究極武器
- no timeline source (no cactbot timeline, BossMod has no delays)

### 66 善王莫古爾・莫古XII世殲滅戰
- entry position unknown (no own-bg markers)
- no mechanic source for boss 茸茸之癒 庫普洛・奇普
- no mechanic source for boss 柔柔之力 普庫啦・普奇
- no mechanic source for boss 蓬蓬之障 普庫吶・帕叩
- no mechanic source for boss 綿綿之音 普庫嘻・皮叩
- no mechanic source for boss 毛毛之斧 庫普塔・咔帕
- no mechanic source for boss 絨絨之壁 庫普迪・庫普
- no mechanic source for boss 軟軟之弓 庫普括・叩吉
- HP missing for boss 茸茸之癒 庫普洛・奇普
- HP missing for boss 善王莫古爾・莫古XII世
- HP missing for boss 柔柔之力 普庫啦・普奇
- HP missing for boss 蓬蓬之障 普庫吶・帕叩
- HP missing for boss 綿綿之音 普庫嘻・皮叩
- HP missing for boss 毛毛之斧 庫普塔・咔帕
- HP missing for boss 絨絨之壁 庫普迪・庫普
- HP missing for boss 軟軟之弓 庫普括・叩吉
- no timeline source (no cactbot timeline, BossMod has no delays)

### 72 真 利維坦殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 利維坦
- no timeline source (no cactbot timeline, BossMod has no delays)

### 77 真 拉姆殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 拉姆
- no timeline source (no cactbot timeline, BossMod has no delays)

### 27 凜冽洞天披雪大冰壁
- entry position unknown (no own-bg markers)
- HP missing for boss 冰錐萬迪爾
- HP missing for boss 雪人
- HP missing for boss 芬里爾
- no timeline source (no cactbot timeline, BossMod has no delays)

### 79 真 濕婆殲滅戰
- entry position unknown (no own-bg markers)
- no mechanic source for boss 濕婆
- HP missing for boss 濕婆

### 59 真 伊弗利特殲滅戰
- exit object position unknown
- entry position unknown (no own-bg markers)
- HP missing for boss 伊弗利特
- no timeline source (no cactbot timeline, BossMod has no delays)

### 60 真 泰坦殲滅戰
- entry position unknown (no own-bg markers)

### 61 真 迦樓羅殲滅戰
- exit object position unknown
- entry position unknown (no own-bg markers)
- HP missing for boss 迦樓羅
- no timeline source (no cactbot timeline, BossMod has no delays)

### 32 幻龍殘骸密約之塔
- entry position unknown (no own-bg markers)
- HP missing for boss 獨爪妖禽
- HP missing for boss 魔導砲艇
- HP missing for boss 幻龍米德加爾特
- no timeline source (no cactbot timeline, BossMod has no delays)

### 84 那布里亞勒斯討伐戰
- entry position unknown (no own-bg markers)
- no mechanic source for boss 那布里亞勒斯
- HP missing for boss 那布里亞勒斯
- no timeline source (no cactbot timeline, BossMod has no delays)

### 92 水晶塔 古代人迷宮
- entry position unknown (no own-bg markers)
- HP missing for boss 骸骨龍
- HP missing for boss 塔納托斯
- HP missing for boss 凶惡巨獸王
- HP missing for boss 提坦
- HP missing for boss 亞特蒙斯
- HP missing for boss 亞拉戈炸彈
- no timeline source (no cactbot timeline, BossMod has no delays)

### 102 水晶塔 希爾科斯塔
- entry position unknown (no own-bg markers)
- HP missing for boss 妖艷無比的六獸妖
- HP missing for boss 金剛不壞的守護者
- HP missing for boss 才思敏捷的亞蒙
- HP missing for boss 始皇帝贊德
- no timeline source (no cactbot timeline, BossMod has no delays)

### 111 水晶塔 暗之世界
- entry position unknown (no own-bg markers)
- HP missing for boss 安格拉・曼紐
- HP missing for boss 五頭巨龍
- HP missing for boss 地獄三頭犬
- HP missing for boss 黑暗之雲
- HP missing for boss 加姆
- HP missing for boss 六獸妖女王
- HP missing for boss 叫聲的亞特蒙斯
- no timeline source (no cactbot timeline, BossMod has no delays)

### 86 真 羅波那殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 羅波那
- no timeline source (no cactbot timeline, BossMod has no delays)

### 37 天山絕頂索姆阿爾靈峰
- entry position unknown (no own-bg markers)
- HP missing for boss 破鎖花王
- HP missing for boss 邁思
- HP missing for boss 刁曼

### 39 邪龍王座龍巢神殿
- entry position unknown (no own-bg markers)
- HP missing for boss 琅妲巫龍
- HP missing for boss 格亞斯庫圖斯
- HP missing for boss 尼德霍格
- no timeline source (no cactbot timeline, BossMod has no delays)

### 34 聖教中樞伊修加爾德教皇廳
- entry position unknown (no own-bg markers)
- HP missing for boss 光輝劍 阿代爾斐爾
- HP missing for boss 戰爭狂 格里諾
- HP missing for boss 殘忍無情 沙里貝爾

### 88 真 俾斯麥殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 俾斯麥
- no timeline source (no cactbot timeline, BossMod has no delays)

### 31 學識寶庫迦巴勒幻想圖書館
- entry position unknown (no own-bg markers)
- HP missing for boss 惡魔書牆
- HP missing for boss 比布羅斯
- HP missing for boss 永世珍本
- no timeline source (no cactbot timeline, BossMod has no delays)

### 38 蒼天聖戰 魔科學研究所
- entry position unknown (no own-bg markers)
- no mechanic source for boss 以格約姆
- cactbot timeline not attributable to every listed boss (action-id overlap rule)
- HP missing for boss 雷古拉・范・休著斯
- HP missing for boss 赫魯瑪奇斯
- HP missing for boss 以格約姆
- HP missing for boss 拉哈布雷亞
- HP missing for boss 至尊無影

### 90 圓桌騎士殲滅戰
- entry position unknown (no own-bg markers)
- HP missing for boss 騎神托爾丹
- no timeline source (no cactbot timeline, BossMod has no delays)

### 141 星海空間顛倒塔
- entry position unknown (no own-bg markers)
- no mechanic source for boss 布莉娜
- no mechanic source for boss 卡爾克
- HP missing for boss 歌聖 茲羅・羅格
- HP missing for boss 瑞吉
- HP missing for boss 布莉娜
- HP missing for boss 卡爾克
- HP missing for boss 卡爾克布莉娜
- no timeline source (no cactbot timeline, BossMod has no delays)

### 171 天龍宮殿憶罪宮
- entry position unknown (no own-bg markers)
- no mechanic source for boss 護衛團長莫古森
- no mechanic source for boss 護衛團砍砍斧
- no mechanic source for boss 護衛團柔柔歌
- no mechanic source for boss 護衛團絨絨幻
- no mechanic source for boss 護衛團軟軟魔
- no mechanic source for boss 護衛團刺刺弓
- no mechanic source for boss 護衛團搗搗亂
- HP missing for boss 護衛團長莫古森
- HP missing for boss 長老莫古靈
- HP missing for boss 護衛團砍砍斧
- HP missing for boss 護衛團柔柔歌
- HP missing for boss 護衛團絨絨幻
- HP missing for boss 護衛團軟軟魔
- HP missing for boss 護衛團刺刺弓
- HP missing for boss 護衛團搗搗亂
- HP missing for boss 卜奇喇吉
- HP missing for boss 赫拉斯瓦爾格
- no timeline source (no cactbot timeline, BossMod has no delays)

### 169 尼德霍格征龍戰
- entry position unknown (no own-bg markers)
- HP missing for boss 尼德霍格
- no timeline source (no cactbot timeline, BossMod has no delays)

### 182 險峻峽谷塞爾法特爾溪谷
- entry position unknown (no own-bg markers)
- HP missing for boss 飛天槍 奴札爾・懷羅克
- HP missing for boss 旋風扇德托里・西羅克
- HP missing for boss 晴天霹靂 托佐爾・法托特爾

### 219 堅牢鐵壁巴埃薩長城
- entry position unknown (no own-bg markers)
- HP missing for boss 魔導獵手
- HP missing for boss 武裝重甲
- HP missing for boss 鐵面公卿 伊爾伯德
