# 青魔法教學怪物（Garland 補充版）

**結論先行：Garland 公開 mob 文件沒有任何「怪物使用技能（Action）清單」**（所有已抓文件的鍵只有 name/id/zoneid/lvl/quest/coords/drops/instance/currency）。因此無法用「哪些怪物使用該 Action」把教學怪物自動解出來；本檔只提供：(a) 既有 lane-blu 已用 BossMod 施法者＋TC 名稱解出的結果，(b) 對尚未解出的法術，用 Garland 英文名→id 拆出 BNpcBase／BNpcName → TC 顯示名、區域、等級的**候選**（以 id 為鍵、名稱僅作為入口，不是教學證明），(c) 本機證據包（BossMod／cactbot／Aho）中該法術同名 Action 的施法者命中，供人工核對。

統計：{"n/a (starter/totem)": 14, "candidates-only": 53, "resolved-by-action(prior lane)": 53, "unresolved": 4}

狀態說明：`resolved-by-action(prior lane)` = lane-blu 已有 medium/high 的 Action＋施法者證據；`candidates-only` = 僅有名稱／同名 Action 候選；`unresolved` = 連候選也沒有（例：懸賞專屬怪 Angry Sow 不在 Garland 清單）。

| No | TC 法術名 | 狀態 | 既有信心 | 既有 Action | Garland 候選（garlandId／TC名／等級／區域）| 同名 Action 在證據包的命中數 |
|---|---|---|---|---|---|---|
| 2 | 火炎放射 | candidates-only | low | 12925,31501 | 27960000002547／6號哥布林坦克（name 2547）／Lv50／布雷福洛克斯野營地；36880000003373／魔導砲艇（name 3373）／Lv50／密約之塔；64770000005559／魔導砲艇（name 5559）／Lv60／巴埃薩長城；Omega: 無 | 32 |
| 3 | 水紋吐息 | resolved-by-action(prior lane) | medium | 3133 | 33670000003047／奧爾特羅斯（name 3047）／Lv50／日影地修練所；80580000003047／奧爾特羅斯（name 3047）／Lv30／東拉諾西亞；26630000002550／利維坦（name 2550）／Lv50／對利維坦雙體船；28020000002550／利維坦（name 2550）／Lv50／對利維坦雙體船 | - |
| 4 | 狂亂 | candidates-only | unresolved |  | 22920000002261／祖（name 2261）／Lv50／天狼星燈塔 | 0 |
| 5 | 鑽頭砲 | candidates-only | unresolved |  | Magitek Vanguard H-2: 無；16550000002089／魔導先鋒重裝型（name 2089）／Lv45／庫爾札斯中央高地；19580000002089／魔導先鋒重裝型（name 2089）／Lv46／摩杜納；21770000002089／魔導先鋒重裝型（name 2089）／Lv47／摩杜納；19660000002089／魔導先鋒重裝型（name 2089）／Lv50／天幕魔導城；27930000002549／3號哥布林裝甲（name 2549）／Lv50／布雷福洛克斯野營地 | 2 |
| 6 | 高壓電流 | candidates-only | low | 1447 | 21830000001459／自衛系統（name 1459）／Lv50／隕石勘查坑表層；20090000001459／自衛系統（name 1459）／Lv50／隕石勘查坑深層；Bestial Node: 無 | 26 |
| 7 | 若隱若現 | candidates-only | unresolved |  | Flame Sergeant Dalvag: 無；30910000002846／但他林（name 2846）／Lv50／塔姆・塔拉墓園；30920000002847／幻影騎士（name 2847）／Lv50／塔姆・塔拉墓園；27060000002573／巴爾澤芬（name 2573）／Lv50／無限城市街古跡 | 0 |
| 8 | 最終刺針 | resolved-by-action(prior lane) | medium | 919 | Killer Wespe: 無；17630000001575／聖堂蜂（name 1575）／Lv35／喀恩埋沒聖堂 | - |
| 9 | 苦悶之歌 | candidates-only | low | 1486 | 22870000002265／賽蓮（name 2265）／Lv50／天狼星燈塔 | 4 |
| 10 | 怒視 | resolved-by-action(prior lane) | medium | 629 | 14700000001533／數幣巨人（name 1533）／Lv47／黃金谷 | - |
| 11 | 平原震裂 | candidates-only | low | 1682,14765,28148 | 300000000030／泥土魔像（name 30）／Lv28／黑衣森林北部林區；5490000000030／泥土魔像（name 30）／Lv10／中拉諾西亞；300000000280／砂石魔像（name 280）／Lv29／南薩納蘭；300000000365／玄岩魔像（name 365）／Lv34／拉諾西亞外地；42870000000365／玄岩魔像（name 365）／Lv30／拉諾西亞外地；23810000002285／哥革魔像（name 2285）／Lv50／銅鈴銅山；Azulmagia: 無 | 7 |
| 12 | 怒髮衝冠 | candidates-only | unresolved |  | Angry Sow: 無；150000000016／狂野疣豬（name 16）／Lv18 - 21／黑衣森林東部林區 | 0 |
| 14 | 5級石化 | candidates-only | low | 29710 | 2580000000428／莊園的守衛（name 428）／Lv28／靜語莊園；2750000000428／莊園的守衛（name 428）／Lv28／靜語莊園；23700000000428／莊園的守衛（name 428）／Lv50／靜語莊園；24220000000428／莊園的守衛（name 428）／Lv50／靜語莊園 | 2 |
| 15 | 鋒利菜刀 | resolved-by-action(prior lane) | medium | 945 | 8840000001547／提燈怪王（name 1547）／Lv50／放浪神古神殿 | - |
| 16 | 冰棘屏障 | resolved-by-action(prior lane) | medium | 859 | 210000000021／小頑童（name 21）／Lv9／黑衣森林中央林區；210000001198／破壞小頑童（name 1198）／Lv16／東薩納蘭；2730000000426／莊園的小丑（name 426）／Lv28／靜語莊園；24120000000426／莊園的小丑（name 426）／Lv50／靜語莊園；Azulmagia: 無 | - |
| 17 | 吸血 | candidates-only | unresolved |  | 2680000000430／閣樓蝙蝠（name 430）／Lv28／靜語莊園；13620000000430／閣樓蝙蝠（name 430）／Lv28／靜語莊園；16150000001592／沙漠蝙蝠（name 1592）／Lv38／樵鳴洞 | 2 |
| 18 | 橡果炸彈 | candidates-only | unresolved |  | 14460000000128／幼體樹妖（name 128）／Lv12 - 17／黑衣森林北部林區 | 4 |
| 19 | 投彈 | candidates-only | unresolved |  | 7690000000367／哥布林漁師（name 367）／Lv5／中拉諾西亞；7690000003099／哥布林賭徒（name 3099）／Lv7／中拉諾西亞；40320000003601／哥布林滑翔兵（name 3601）／Lv58／德拉瓦尼亞河谷地；44610000003601／哥布林滑翔兵（name 3601）／Lv58／德拉瓦尼亞河谷地；40190000003598／哥布林揮刀者（name 3598）／Lv58／德拉瓦尼亞河谷地；27910000002548／青藍之手指揮官（name 2548）／Lv50／布雷福洛克斯野營地 | 3 |
| 21 | 自爆 | candidates-only | unresolved |  | Glide Bomb: 無；Cherry Bomb: 無 | 73 |
| 23 | 拍掌 | candidates-only | unresolved |  | 7710000000266／盧恩族護甲手（name 266）／Lv9／中薩納蘭；7710000000350／盧恩族拍岸手（name 350）／Lv13／拉諾西亞低地；1700000000351／盧恩族烘鷗手（name 351）／Lv32／東拉諾西亞 | 0 |
| 24 | 投擲沙丁魚 | candidates-only | low | 573 | 3140000000341／碧企鵝（name 341）／Lv30／東拉諾西亞 | 0 |
| 25 | 鼻息 | candidates-only | unresolved |  | 33660000003046／杜彭（name 3046）／Lv50／日影地修練所 | 8 |
| 26 | 4星噸 | resolved-by-action(prior lane) | medium | 3131 | 33670000003047／奧爾特羅斯（name 3047）／Lv50／日影地修練所；80580000003047／奧爾特羅斯（name 3047）／Lv30／東拉諾西亞 | - |
| 27 | 詭異視線 | resolved-by-action(prior lane) | medium | 1072 | Denizen of the Dark: 無；14840000001696／阿難塔波嘉（name 1696）／Lv50／無限城古堡；60030000005223／拜書魔（name 5223）／Lv60／迦巴勒幻想圖書館 | - |
| 28 | 臭氣 | candidates-only | low | 15074 | 3040000000238／套索花（name 238）／Lv34／黑衣森林南部林區；21930000002057／臭套索花（name 2057）／Lv31／黑衣森林中央林區；1400000000237／毛爾波爾（name 237）／Lv50／西拉諾西亞；Reflective Rebekkah: 無 | 10 |
| 29 | 超硬化 | candidates-only | unresolved |  | 30000000002775／庫卡龍龜（name 2775）／Lv50／石衛塔 | 4 |
| 31 | 滑舌 | candidates-only | unresolved |  | 260000000216／毒蟾蜍（name 216）／Lv14／中薩納蘭；260000000217／笑蟾蜍（name 217）／Lv23／西薩納蘭；260000000026／巨蟾蜍（name 26）／Lv33／東拉諾西亞；15560000001653／韌骨夜蟾蜍（name 1653）／Lv44／澤梅爾要塞 | 0 |
| 32 | 油性分泌物 | unresolved | unresolved |  | Giggling Gigantoad: 無 | 0 |
| 33 | 冰凍咆哮 | resolved-by-action(prior lane) | medium | 1104 | 16120000001590／奇美拉（name 1590）／Lv38／樵鳴洞；16990000002162／死化奇美拉（name 2162）／Lv??／聖人淚；Apademak: 無；Azulmagia: 無 | - |
| 34 | 雷電咆哮 | resolved-by-action(prior lane) | medium | 1442 | 16120000001590／奇美拉（name 1590）／Lv38／樵鳴洞；16990000002162／死化奇美拉（name 2162）／Lv??／聖人淚；Apademak: 無；Azulmagia: 無 | - |
| 35 | 飛彈 | candidates-only | low | 10093,10122 | 36220000003304／恩奇都（name 3304）／Lv50／無限城古堡；Guardian: 無 | 19 |
| 36 | 千根針 | candidates-only | unresolved |  | Sabotender Bailaor: 無；16220000001594／仙人掌怪逃兵（name 1594）／Lv38／樵鳴洞 | 0 |
| 37 | 噴墨 | candidates-only | low | 3069 | 32640000002904／克拉肯（name 2904）／Lv50／沙斯塔夏溶洞 | 0 |
| 38 | 火投槍 | candidates-only | low | 3212,39869 | 35300000003091／折角騎士 寇黑加（name 3091）／Lv50／放浪神古神殿 | 0 |
| 40 | 甩尾 | resolved-by-action(prior lane) | medium | 3060 | 32580000003014／棘刺殼蝦（name 3014）／Lv50／沙斯塔夏溶洞；69120000006059／倒影龍蝦（name 6059）／Lv61／賽蓮海；66030000005705／峭壁巨鉗蝦（name 5705）／Lv61／基拉巴尼亞山區；44340000003764／巨鉗蝦（name 3764）／Lv60／戈耳狄俄斯之臂 | - |
| 41 | 精神衝擊 | resolved-by-action(prior lane) | medium | 987 | 760000000073／主宰者 加爾梵斯（name 73）／Lv16／塔姆・塔拉墓園 | - |
| 43 | 驚奇光 | candidates-only | low | 982 | Lentic Mudpuppy: 無；66730000005730／湖區南加（name 5730）／Lv69／基拉巴尼亞湖區；10480000001294／衝浪水蜥（name 1294）／Lv32／布雷福洛克斯野營地；4270000001286／水棲蠑螈（name 1286）／Lv32／布雷福洛克斯野營地 | 2 |
| 44 | 飛翎雨 | resolved-by-action(prior lane) | medium | 1550 | 2390000001644／迦樓羅（name 1644）／Lv??／呼嘯眼石塔群；2420000001644／迦樓羅（name 1644）／Lv50／呼嘯眼石塔群；2450000001644／迦樓羅（name 1644）／Lv50／呼嘯眼石塔群 | - |
| 45 | 噴發 | resolved-by-action(prior lane) | medium | 1677 | 2090000001185／伊弗利特（name 1185）／Lv50／炎帝陵；2070000001185／伊弗利特（name 1185）／Lv??／炎帝陵；2110000001185／伊弗利特（name 1185）／Lv50／炎帝陵 | - |
| 46 | 山崩 | resolved-by-action(prior lane) | high | 1464 | 2460000001801／泰坦（name 1801）／Lv??／歐・葛莫羅火口神殿；2470000001801／泰坦（name 1801）／Lv50／歐・葛莫羅火口神殿；2480000001801／泰坦（name 1801）／Lv50／歐・葛莫羅火口神殿 | - |
| 47 | 轟雷 | candidates-only | low | 19361,19392,19393 | 29870000002832／拉姆（name 2832）／Lv50／神判古樹；29900000002832／拉姆（name 2832）／Lv50／神判古樹 | 3 |
| 48 | 冰雪亂舞 | resolved-by-action(prior lane) | high | 3039 | 31000000002994／濕婆（name 2994）／Lv50／無盡輪迴劇場；33290000002994／濕婆（name 2994）／Lv50／無盡輪迴劇場 | - |
| 49 | 水神的面紗 | resolved-by-action(prior lane) | high | 2165 | 26630000002550／利維坦（name 2550）／Lv50／對利維坦雙體船；28020000002550／利維坦（name 2550）／Lv50／對利維坦雙體船 | - |
| 50 | 高山氣流 | candidates-only | low | 4505 | 40480000003526／獅鷲（name 3526）／Lv59／阿巴拉提亞雲海；66020000005711／真獅鷲（name 5711）／Lv68／基拉巴尼亞山區；37250000003409／獅身巨鷹（name 3409）／Lv51／暮衛塔 | 2 |
| 51 | 萬變水波 | resolved-by-action(prior lane) | high | 4848 | 39340000003765／有生命活水（name 3765）／Lv60／戈耳狄俄斯之臂；49090000003765／有生命活水（name 3765）／Lv60／戈耳狄俄斯之臂；Shikigami of the Undertow: 無 | - |
| 52 | 狂風暴雪 | candidates-only | low | 4500 | 39920000003483／孤獨雪人（name 3483）／Lv51／庫爾札斯西部高地；39920000003490／板岩雪人（name 3490）／Lv56／庫爾札斯西部高地；33380000003040／雪人（name 3040）／Lv50／披雪大冰壁 | 4 |
| 53 | 生物電 | candidates-only | low | 4546,7094,7161 | 48150000003496／雷牙（name 3496）／Lv50／阿巴拉提亞雲海；69410000006228／一日海蛇（name 6228）／Lv63／紫水宮 | 4 |
| 54 | 寒光 | candidates-only | low | 3644,3709,5836,4052 | 37740000003745／浮士德（name 3745）／Lv60／戈耳狄俄斯之拳；44480000003745／浮士德（name 3745）／Lv60／戈耳狄俄斯之拳；53900000003745／浮士德（name 3745）／Lv60／彌達斯之拳；55530000003745／浮士德（name 3745）／Lv60／彌達斯之拳；37750000003746／風暴人偶（name 3746）／Lv60／戈耳狄俄斯之拳；44490000003746／風暴人偶（name 3746）／Lv60／戈耳狄俄斯之拳；53870000003746／風暴人偶（name 3746）／Lv60／彌達斯之臂；55700000003746／風暴人偶（name 3746）／Lv60／彌達斯之臂；38500000003759／狩獵人偶（name 3759）／Lv60／戈耳狄俄斯之袖；38990000003759／狩 | 58 |
| 55 | 深淵貫穿 | candidates-only | unresolved |  | Arch Demon: 無；24150000002341／阿修（name 2341）／Lv50／靜語莊園；37160000003930／永世珍本（name 3930）／Lv59／迦巴勒幻想圖書館；70650000003930／永世珍本（name 3930）／Lv65／迦巴勒幻想圖書館 | 3 |
| 56 | 嘰嘰喳喳 | candidates-only | low | 32637,39080,42974 | 48110000003499／猴面雀（name 3499）／Lv47 - 50／阿巴拉提亞雲海 | 6 |
| 57 | 怪音波 | candidates-only | low | 10961 | 36220000003304／恩奇都（name 3304）／Lv50／無限城古堡；40720000003541／疫蟲（name 3541）／Lv59／魔大陸阿濟茲拉；27010000002560／阿里奧克（name 2560）／Lv50／無限城市街古跡 | 1 |
| 58 | 澎澎療傷 | resolved-by-action(prior lane) | medium | 29212 | 2230000000720／茸茸之癒 庫普洛・奇普（name 720）／Lv50／荊棘之園；2310000000720／茸茸之癒 庫普洛・奇普（name 720）／Lv50／荊棘之園 | - |
| 59 | 哥布防禦 | candidates-only | unresolved |  | 61420000005206／亞歷山大伏兵（name 5206）／Lv60／亞歷山大之息；61430000005175／亞歷山大揮刀兵（name 5175）／Lv60／亞歷山大之息 | 0 |
| 60 | 魔法錘 | candidates-only | low | 8980 | 60180000005238／阿班達（name 5238）／Lv60／迦巴勒幻想圖書館；74010000006056／阿班達（name 6056）／Lv70／德爾塔幻境3；Epilogi: 無 | 3 |
| 61 | 防禦指示 | candidates-only | unresolved |  | 51700000004656／鷹蜂女王（name 4656）／Lv60／聖茉夏娜植物園 | 1 |
| 62 | 蛙腿 | candidates-only | low | 4461 | 40250000003607／智蛙（name 3607）／Lv59／德拉瓦尼亞河谷地 | 0 |
| 63 | 音爆 | candidates-only | unresolved |  | 22920000002261／祖（name 2261）／Lv50／天狼星燈塔；40640000003524／安祖（name 3524）／Lv59／阿巴拉提亞雲海 | 1 |
| 64 | 口笛 | candidates-only | unresolved |  | 40690000003505／長頸駝（name 3505）／Lv56／阿巴拉提亞雲海；66050000005712／長頸駱（name 5712）／Lv68／基拉巴尼亞山區 | 0 |
| 65 | 白騎士之旅 | resolved-by-action(prior lane) | medium | 4152 | 41980000003845／白騎士（name 3845）／Lv57／伊修加爾德教皇廳 | - |
| 66 | 黑騎士之旅 | resolved-by-action(prior lane) | medium | 4153 | 41990000003846／黑騎士（name 3846）／Lv57／伊修加爾德教皇廳 | - |
| 67 | 5級致死一擊 | candidates-only | low | 3787 | 42790000003915／64頁（name 3915）／Lv59／迦巴勒幻想圖書館；37910000003915／64頁（name 3915）／Lv59／迦巴勒幻想圖書館 | 1 |
| 68 | 火箭砲 | resolved-by-action(prior lane) | high | 7356 | 74280000006453／致命武器（name 6453）／Lv68／基拉巴尼亞山區；64580000005562／武裝重甲（name 5562）／Lv60／巴埃薩長城；69710000005562／武裝重甲（name 5562）／Lv66／太陽神草原；71430000006220／多瑪武裝重甲（name 6220）／Lv67／多瑪王城 | - |
| 69 | 永恆射線 | candidates-only | unresolved |  | 38920000003772／操縱者（name 3772）／Lv60／戈耳狄俄斯之擔；39020000003772／操縱者（name 3772）／Lv60／戈耳狄俄斯之擔 | 12 |
| 70 | 仙人盾 | candidates-only | unresolved |  | 33470000003074／仙人掌怪守衛（name 3074）／Lv50／喀恩埋沒聖堂 | 0 |
| 73 | 蛻皮 | candidates-only | low | 1897,7077,19270 | Abalathian Wamoura: 無；27120000002579／瓦魔蛾（name 2579）／Lv50／無限城市街古跡 | 0 |
| 74 | 逆流 | resolved-by-action(prior lane) | medium | 3894 | Cloud Wyvern: 無 | - |
| 75 | 捕食 | resolved-by-action(prior lane) | medium | 1454 | 26880000002556／腐壞貪吃鬼（name 2556）／Lv50／無限城市街古跡；Nullchu: 無 | - |
| 76 | 小窺伺探測 | resolved-by-action(prior lane) | medium | 6541 | 60160000005236／自走人偶抄寫員（name 5236）／Lv60／迦巴勒幻想圖書館；Arena Scribe: 無 | - |
| 77 | 乙太複製 | candidates-only | unresolved |  | 51800000004567／流光晶片（name 4567）／Lv60／天狼星燈塔 | 0 |
| 78 | 穿甲散彈 | resolved-by-action(prior lane) | medium | 3739 | 37640000003660／羅波那（name 3660）／Lv53／武神鬥技場；37650000003660／羅波那（name 3660）／Lv60／武神鬥技場 | - |
| 79 | 類星體 | candidates-only | low | 6791 | 60260000005199／索菲亞（name 5199）／Lv60／抑制絕境P1T6；60330000005199／索菲亞（name 5199）／Lv60／抑制絕境P1T6 | 46 |
| 80 | 正義飛踢 | resolved-by-action(prior lane) | medium | 5974 | 54250000004708／殘暴正義號（name 4708）／Lv60／彌達斯之擔；55970000004708／殘暴正義號（name 4708）／Lv60／彌達斯之擔 | - |
| 81 | 魚叉三段 | candidates-only | low | 8596,12329,13364 | 66270000005769／惠比壽鯰魚精（name 5769）／Lv64 - 67／延夏 | 3 |
| 82 | 霹靂霹靂 | candidates-only | low | 8597,12330 | 66270000005769／惠比壽鯰魚精（name 5769）／Lv64 - 67／延夏 | 3 |
| 83 | 掀地板之術 | candidates-only | low | 7837 | 67740000006087／道順丸（name 6087）／Lv70／黃金閣 | 10 |
| 84 | 冷霧 | resolved-by-action(prior lane) | medium | 12609 | Mist Dragon: 無 | - |
| 85 | 讚歌 | resolved-by-action(prior lane) | high | 9347,9374 | 73100000006385／吉祥天女（name 6385）／Lv70／美神地下神殿；77120000006385／吉祥天女（name 6385）／Lv67／美神地下神殿；81460000006385／吉祥天女（name 6385）／Lv70／阿拉米格 | - |
| 86 | 聖光射線 | resolved-by-action(prior lane) | high | 10410 | Phantom Train: 無 | - |
| 87 | 污泥潑灑 | resolved-by-action(prior lane) | medium | 12604 | Tokkapchi: 無 | - |
| 89 | 玄結界 | candidates-only | unresolved |  | 83830000006996／玄武（name 6996）／Lv70／獄之蓋 | 0 |
| 90 | 鬥靈彈 | resolved-by-action(prior lane) | high | 8174 | 69980000006117／雙豹伊沃恩（name 6117）／Lv70／星導寺 | - |
| 91 | 鬥爭本能 | candidates-only | unresolved |  | Master Coeurl: 無；69960000006120／凶豹所憶（name 6120）／Lv70／星導寺 | 1 |
| 92 | 超振動 | candidates-only | low | 8701,13674,42907 | 66520000005714／恐甲螞蜓（name 5714）／Lv68／基拉巴尼亞山區 | 0 |
| 93 | 冰焰 | resolved-by-action(prior lane) | high | 9185 | 67680000005629／老者（name 5629）／Lv70／德爾塔幻境1；67670000005629／老者（name 5629）／Lv70／德爾塔幻境1 | - |
| 94 | 芥末炸彈 | resolved-by-action(prior lane) | high | 12935 | Omega: 無 | - |
| 96 | 乙太火花 | candidates-only | unresolved |  | 66100000005722／陀魯婆（name 5722）／Lv69／基拉巴尼亞湖區 | 3 |
| 97 | 水力吸引 | resolved-by-action(prior lane) | high | 9809 | 81070000006907／凱爾派（name 6907）／Lv70／斯卡拉遺跡 | - |
| 98 | 水脈詛咒 | unresolved | unresolved |  | Sai Taisui: 無 | 0 |
| 99 | 陸行鳥隕石 | unresolved | unresolved |  | Courser Chocobo: 無 | 0 |
| 101 | 生成外設 | resolved-by-action(prior lane) | medium | 12912 | Omega: 無 | - |
| 102 | 如意大旋風 | resolved-by-action(prior lane) | medium | 11176,11177,11182,11183 | Qitian Dasheng: 無 | - |
| 103 | 鬼宿腳 | resolved-by-action(prior lane) | high | 12849,12851 | Suzaku: 無 | - |
| 104 | 月下彼岸花 | resolved-by-action(prior lane) | high | 11246,11440 | Tsukuyomi: 無 | - |
| 105 | 哥布林拳 | resolved-by-action(prior lane) | medium | 17488 | Hobgoblin: 無；Hobgoblin Guard: 無 | - |
| 106 | 大迴旋 | resolved-by-action(prior lane) | medium | 15591 | Greater Armadillo: 無 | - |
| 107 | 刺陣 | unresolved | low | 17959,27773,34795 | Long-tailed Armadillo: 無 | 0 |
| 108 | 補水 | candidates-only | low | 16776,34794 | Slippery Armadillo: 無；Pack Armadillo: 無 | 3 |
| 110 | 獸魂的憤怒 | resolved-by-action(prior lane) | high | 20994 | Spectral Berserker: 無 | - |
| 111 | 玩泥球 | resolved-by-action(prior lane) | medium | 21634 | Mudman: 無 | - |
| 112 | 大掃除 | candidates-only | unresolved |  | Seeker of Solitude: 無 | 1 |
| 113 | 紅寶石電圈 | resolved-by-action(prior lane) | high | 19104 | The Ruby Weapon: 無 | - |
| 114 | 魔之符文 | resolved-by-action(prior lane) | high | 15707 | Titania: 無 | - |
| 115 | 空間轉換 | resolved-by-action(prior lane) | high | 15772 | Eden Prime: 無 | - |
| 116 | 加強信音 | resolved-by-action(prior lane) | high | 15642 | Forgiven Obscenity: 無 | - |
| 118 | 斷罪飛翔 | resolved-by-action(prior lane) | medium | 16572 | Innocence: 無 | - |
| 119 | 激射眼 | resolved-by-action(prior lane) | medium | 19271 | Eden's Promise: 無 | - |
| 120 | 糖果手杖 | resolved-by-action(prior lane) | high | 8857 | Aenc Thon, Lord of the Lingering Gaze: 無 | - |
| 121 | 必滅之炎 | resolved-by-action(prior lane) | high | 18265 | Lugus: 無 | - |
| 122 | 咕嚕咕嚕 | resolved-by-action(prior lane) | medium | 22923,22924 | Nixie: 無 | - |
| 123 | 默示錄 | resolved-by-action(prior lane) | medium | 15575 | Therion: 無 | - |
| 124 | 終有一死 | resolved-by-action(prior lane) | high | 15697 | Titania: 無 | - |
