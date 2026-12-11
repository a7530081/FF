結論：沒有足夠證據新增綁定或計數器。59 個候選 tuple 全部保留 OPEN；28 個 K2 任務仍缺「擊殺是否為交談完成前置條件」的伺服器語意。固定 a55dd3f 前後重算皆為可玩清單 164、資料齊全但未列出 91，兩項預期增加均 0。這不是完整原版流程的實機驗收。

新增實際卡點：65855 的 seq3／4／5 共 3 個候選使用 Level3631814，但本機 Level.Object=12、Type=9，候選 BNpcBase=9。此推定位置不可直接拿來生成 Base9。原生列及三個 tuple 見 candidates.json；不以相同模型、地區或舊配置替代用途證據。

|項目|本輪結果|標記|
|---|---|---|
|59 個候選|34 任務、59 個(quest,seq,Base,Level) tuple，153個候選名稱逐一回讀；59個Base均存在、名稱未變；56個Level/Object吻合，3個不吻合|MEASURED-static；名稱用途 OPEN|
|28 個 K2|28/28 的導出步驟有 kill/talk 同序列；9個只剩產生器的K2閘門，19個另有閘門；原生可見窗口不能證明擊殺完成前置|MEASURED-static；規則 OPEN|
|65824／65843|釐清目標數量與隱藏伺服器計數不同層；不猜 UI8 閾值，提供 blockedCounters 保守 guard|MEASURED-static / REF / OPEN|
|重新計算|164→164、91→91；data gate passing 254→254；blocked264→264|MEASURED-static，非實機|
|修補／驗證|counter-policy.patch 僅修改產生器與綁定檔的「提案」；固定Codex副本前後產生與9項純Python檢查通過|MEASURED-static|

清單與工具：

- 候選：work/e25d/out/kill-evidence.json（schema e25d-kill-evidence/2，counts.candidate=59）；產生器 work/e25d/tools/kill_evidence.py。已採用的 bind19 + bind-sole60 共79筆不重做。apply_kill_bindings.py 會寫主線，本輪沒有執行。
- K2：work/e25c/for-A.md 第4節；實際閘門為 work/e25d/tools/build_playable_e25d.py:239 起的 event enemies + talk target。重用任務13 work/codex/lookups/08-kill-talk.json 的原生 Quest listener 核對，避免重查同一張表。
- 兩計數器：work/e25d/out/small-gaps.json counters.open；產生工具 work/e25d/tools/small_gaps_e25d.py:38–41。該工具會寫主線，本輪沒有執行。
- 本輪原生讀表用 tools/job_audit/local_excel.py:39，Level schema tools/engine_route/town_schemas/Level.yml；本機 EXH/EXD 雜湊列於 candidates.json 與 k2-readiness.json。36張任務文字表包括34候選任務與2計數器任務；沒有逐檔掃素材。

59 個候選逐筆如下。每筆已查 BNpcName、BNpcBase、Level 及該任務文字表（精確 sheet、EXH/EXD雜湊與被查文字row key均在 candidates.json）。表中的名稱僅是候選，不是採用綁定；原文照台服 BNpcName。候選來源的 Garland／舊 Sapphire 配對只屬 INFERRED／REF，本機名稱存在不能證明用途。未再重掃全素材。

|#|任務／seq|Base／Level|台服候選 BNpcName（列號）|判定|
|---|---|---|---|---|
|1|65583／3|26／3777654|巨蟾蜍(26)、毒蟾蜍(216)、笑蟾蜍(217)、鈍蟾蜍(592)|OPEN：無本步驟名稱命中，配對用途未定|
|2|65589／4|3566／5045957|第七大隊魔導先鋒(3118)、第六大隊魔導先鋒(3179)|OPEN：無本步驟名稱命中，配對用途未定|
|3|65610／1|724／5034793|魯莽異端者(650)、神秘的襲擊者(1989)、翻尋異端者(2990)、憎恨異端者(3182)、男性異端者(3894)、像是旅行商人的男子(5214)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|4|65610／1|726／5034794|詛咒異端者(652)、神秘的襲擊者(1989)、憎恨異端者(3182)、女性異端者(4296)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|5|65610／1|725／5034795|發狂異端者(651)、神秘的襲擊者(1989)、翻尋異端者(2990)、憎恨異端者(3182)、像是護衛的男子(5215)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|6|65613／5|726／5040708|詛咒異端者(652)、神秘的襲擊者(1989)、憎恨異端者(3182)、女性異端者(4296)|OPEN：無本步驟名稱命中，配對用途未定|
|7|65684／1|2864／5110359|法外地靈(2686)、地靈伏兵(3020)、地靈看門人(3185)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|8|65684／1|2865／5110360|法外地靈(2686)、地靈伏兵(3020)、地靈看門人(3185)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|9|65684／1|2866／5110361|法外地靈(2686)、地靈伏兵(3020)、地靈看門人(3185)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|10|65690／1|3570／5110345|斷罪黨的甲板員(3153)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|11|65690／1|3569／5110348|斷罪黨的甲板員(3153)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|12|65690／1|3571／5110352|斷罪黨的船醫(3154)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|13|65768／1|3572／5330180|帝國陰影(3166)|OPEN：無本步驟名稱命中，配對用途未定|
|14|65768／3|3573／5330182|帝國陰影(3166)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|15|65768／5|3572／5330180|帝國陰影(3166)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|16|65768／7|3573／5330182|帝國陰影(3166)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|17|65768／9|3572／5330180|帝國陰影(3166)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|18|65792／6|1390／4148249|蠻橫的保鑣(908)、疾風怒濤 法爾莫爾(1178)|OPEN：無本步驟名稱命中，配對用途未定|
|19|65801／2|1241／3987754|鉗蠍幫節欲術士(929)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|20|65801／2|1242／3987753|不法之徒弓術士(974)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|21|65801／2|1240／3995643|鉗蠍幫寬容術士(1304)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|22|65855／3|9／3631814|靈蛛蠍(9)、薩維奈靈蛛蠍(571)|OPEN：Level.Object=12，與Base9不符|
|23|65855／4|9／3631814|靈蛛蠍(9)、薩維奈靈蛛蠍(571)|OPEN：Level.Object=12，與Base9不符|
|24|65855／5|9／3631814|靈蛛蠍(9)、薩維奈靈蛛蠍(571)|OPEN：Level.Object=12，與Base9不符|
|25|65884／4|166／4074126|蜥蜴人破壞者(1177)、蜥蜴人戟兵(2155)、炎牙破壞者(2300)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|26|65884／4|1238／4184413|蜥蜴人破壞者(1177)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|27|65885／4|166／4074136|蜥蜴人破壞者(1177)、蜥蜴人戟兵(2155)、炎牙破壞者(2300)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|28|65885／4|1238／4184412|蜥蜴人破壞者(1177)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|29|65900／2|363／5589283|骸旅團鬥舞兵(331)、骸旅團兵卒(1997)、黑市商人的護衛(3332)|OPEN：無本步驟名稱命中，配對用途未定|
|30|65900／2|2844／5589286|海蛇三等領航員(2729)、水神的信徒(2737)、黑市商人的護衛隊長(3333)|OPEN：無本步驟名稱命中，配對用途未定|
|31|65904／3|3566／5589315|第七大隊魔導先鋒(3118)、第六大隊魔導先鋒(3179)|OPEN：無本步驟名稱命中，配對用途未定|
|32|65904／4|3566／5589315|第七大隊魔導先鋒(3118)、第六大隊魔導先鋒(3179)|OPEN：無本步驟名稱命中，配對用途未定|
|33|65959／7|130／5607530|狐蝠(112)、小狐蝠(171)、蛻皮蝙蝠(3342)|OPEN：無本步驟名稱命中，配對用途未定|
|34|65991／3|39／4260926|樹生蛞蝓(39)、腐生蛞蝓(188)、海岸蛞蝓(962)、德拉瓦尼亞蛞蝓(4046)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|35|65994／2|317／4261265|賊眉鼠眼的無賴(1107)、月影島甲板員(2732)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|36|65994／2|318／4261272|賊眉鼠眼的無賴(1107)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|37|65996／6|39／4264454|樹生蛞蝓(39)、腐生蛞蝓(188)、海岸蛞蝓(962)、德拉瓦尼亞蛞蝓(4046)|OPEN：無本步驟名稱命中，配對用途未定|
|38|66039／1|187／3952090|鏽蝕礦爬蟲(276)、銅礦爬蟲(277)、鉛礦爬蟲(278)、銀礦爬蟲(575)、棱柱礦爬蟲(901)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|39|66098／2|139／4172347|火焰蜥蜴(391)、泥沼蠑螈(645)、毒水蜥(950)、鈍口螈(1831)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|40|66587／2|12／4295566|兀鷲(12)、禿鷲(13)、築巢禿鷲(299)、峽谷禿鷲(301)、北方兀鷲(590)、盤旋兀鷲(1216)、牲畜暴君(1315)、興奮的鷂鷹(2011)、飢餓禿鷲(2757)|OPEN：無本步驟名稱命中，配對用途未定|
|41|66591／2|18／4302782|腐屍(319)、陣亡士兵(320)、陣亡守衛(321)、腐屍守衛(1218)、徘徊戰士(2018)|OPEN：無本步驟名稱命中，配對用途未定|
|42|66591／2|19／4302787|腐屍貴族(322)、陣亡法師(323)、陣亡巫師(324)、腐屍法師(1219)、徘徊法師(2019)|OPEN：無本步驟名稱命中，配對用途未定|
|43|66593／1|383／4302963|陸魚(640)、泥沼陸魚(642)、鱗齒陸魚(2021)、月影陸魚(2533)|OPEN：無本步驟名稱命中，配對用途未定|
|44|66601／4|348／4308653|羅塔諾海盜(420)、落地海盜(421)、品行不端的傭兵(674)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|45|66601／4|81／4308658|豹爪獵手(139)、疣豬偷獵者(240)、目光敏銳的傭兵(675)、精煉女獵手(2361)、粗暴的不法之徒(4067)、粗暴的不法之徒(4851)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|46|66601／4|345／4308682|輝鱗人滲透者(416)、輝鱗人傭兵(676)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|47|66604／1|58／4307741|死亡凝視(55)、馴養的死亡凝視(2032)|OPEN：無本步驟名稱命中，配對用途未定|
|48|66605／1|11／4307756|禍蛛蠍(11)、流浪禍蛛蠍(2033)|OPEN：無本步驟名稱命中，配對用途未定|
|49|66609／1|305／4308050|亡魂(236)、深空之魂(2038)、古堡幽靈(3344)|OPEN：無本步驟名稱命中，配對用途未定|
|50|66610／1|21／4308253|小頑童(21)、碎鎖小頑童(606)、破壞小頑童(1198)、深空頑鬼(2039)|OPEN：無本步驟名稱命中，配對用途未定|
|51|66611／3|182／4308519|浮游之眼(207)、惡精靈(242)|OPEN：無本步驟名稱命中，配對用途未定|
|52|66611／7|182／4308519|浮游之眼(207)、惡精靈(242)|OPEN：無本步驟名稱命中，配對用途未定|
|53|66613／3|1935／4308912|深空守衛(2041)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|54|66613／3|1936／4308914|深空巫師(2042)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|55|66617／2|1938／4306638|慍怒元精(2043)、慍怒元精(2044)|OPEN：無本步驟名稱命中，配對用途未定|
|56|66629／1|1946／4302608|受雇的格鬥士(2052)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|57|66629／1|1947／4302610|受雇的弓術士(2053)|OPEN：sole配對與任務所指敵人不同，不能強綁|
|58|66637／2|46／4306098|離子電(46)、毀壞的乙太(2056)|OPEN：無本步驟名稱命中，配對用途未定|
|59|66882／2|2853／4620255|不明身份的掠奪者(2670)、神秘的襲擊者(3021)|OPEN：無本步驟名稱命中，配對用途未定|

另有不在這59筆內的無候選項：69407／seq1／Base55，舊 counts.none=1，未冒充已解。153個候選名稱均和本機讀值一致，沒有據此新增任何採用項。動態 SeString 有巨集時不能把移除巨集後的顯示字串當作完整原文；本輪沒有宣稱解出其用途。

K2 需要四層資料：每個對手的 BNpcName＋Base＋正確 Level/位置、生成觸發／波次／去重、交談 NPC 與場景順序、擊殺後是否及如何允許交談完成（含隱藏計數器／旗標）。只讀到 listener spawn/despawn window 或 IsAcceptEvent 分支，只能證明可見性／可互動性，不能代替伺服器完成條件。K1已接線不等於K2完成。

下表的「其他閘門已過」僅指原專案產生器在固定基準的 evaluate() 沒有其餘理由，不代表所有執行時依賴或實機表現已驗。K2步驟內位置與場景的 cache欄位檢查另外保留在 k2-readiness.json，不能把 cache沒有literal position 就說本機沒有資料。部分kill型步驟不走一般talk位置閘門，因此這9個仍須人工查觸發／NPC／場景。

|任務|K2共存seq|其他資料閘門|共同缺口|
|---|---|---|---|
|65589 第四分隊的危機|3|steps [2] have no scene mapping；steps [5] are mapped by order alone (order-dp): measure in the client first；kill target BNpcBase 3566 has no BNpcName；kill target BNpcBase 3566 has no BNpcName；kill target BNpcBase 3566 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|65682 消逝之星|4|quest battle 93: entry only at order-dp (owner check)；steps [7] have no scene mapping；steps [1, 3, 5] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|65768 攻與守|1,3,5,7,9|steps [4, 6, 8, 10] are mapped by order alone (order-dp): measure in the client first；receiver ENpc 2004932 (指定地點) is not in the placement files (territory 134)；kill target BNpcBase 3572 has no BNpcName；kill target BNpcBase 3573 has no BNpcName；kill target BNpcBase 3572 has no BNpcName；kill target BNpcBase 3573 has no BNpcName；kill target BNpcBase 3572 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|65800 利劍與鐵拳的交鋒|1|steps [5] have no scene mapping|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|65900 黑市交易|2|receiver has no placement；kill target BNpcBase 363 has no BNpcName；kill target BNpcBase 2844 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|65994 淒慘的臨檢戰術|2|quest battle 51: entry only at order-dp (owner check)；steps [1, 3] are mapped by order alone (order-dp): measure in the client first；kill target BNpcBase 317 has no BNpcName；kill target BNpcBase 318 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66002 倒賣的疑惑|2|steps [3, 4, 5] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66154 背後的同謀|1|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66157 同謀之影|2|steps [1] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66311 異邦的羈絆|3|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66314 威爾雷德的邀請|1|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66335 推理的熱情|1|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66422 冰雪大地|1|steps [2, 3] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66446 洗清嫌疑|1|steps [2, 3] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66601 無明的內地|4|steps [2, 5] are mapped by order alone (order-dp): measure in the client first；kill target BNpcBase 348 has no BNpcName；kill target BNpcBase 81 has no BNpcName；kill target BNpcBase 345 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66604 戰神之槍|1|kill target BNpcBase 58 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66605 無法抹消的爪痕|1|kill target BNpcBase 11 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66606 雙龍邂逅|3,5,7|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66629 黑色召喚士的暗影|1|kill target BNpcBase 1946 has no BNpcName；kill target BNpcBase 1946 has no BNpcName；kill target BNpcBase 1947 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66630 亞拉戈裝束|2,4,6|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66637 軍事學治療法|2|kill target BNpcBase 46 has no BNpcName；kill target BNpcBase 46 has no BNpcName|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|66726 大逆不道|3,4|steps [5] have no scene mapping；steps [1, 6] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|67225 飛躍極限|1|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|67249 一路向西|4|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|67255 不淨之物|3|steps [2] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|67562 全新的脈輪|3,5|產生器其他閘門已過|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|69398 浮出水面的犯人|2|quest battle 13: entry only at order-dp (owner check)；steps [4] have no scene mapping；steps [3] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|
|69419 手握武器的人們|1|steps [2] are mapped by order alone (order-dp): measure in the client first|OPEN：kill-before-talk predicate、生成觸發／波次與實機驗收|

9個只剩產生器K2閘門：66154、66311、66314、66335、66606、66630、67225、67249、67562。其餘19個的名稱、場景、配置等具體理由如上及 JSON。61個相關 Level 原生列另核對；未因此推定所有可見成員應同時生成。

兩個計數器與修補：

- 65824「折斷長槍的劍光」seq1：本機衍生記錄 ToDo0 qty=1，文字是交談＋戰鬥；有兩個敵人 Level3976825/3976826。收錄 Sapphire ClsGla101.cpp:102–135 以 UI8AL 數兩次擊殺後進 seq2。這兩個數字屬不同層，不必互相矛盾：qty1可以是一組任務目標，UI8AL2則是舊版伺服器隱藏進度。台服 Lua IsTodoChecked 沒有可採用的 UI8 表達式，不能把 qty 改2或直接新增counter2宣稱正確。任務名稱精確值見 counter-findings.json（以本機記錄為準）。
- 65843「礦石狂」seq1：ToDo0 qty=0，目標是把大塊銀礦石放入 EObj2000268；Level3785130/3785131/3785134。Sapphire SubWil064.cpp:84–112 首隻死亡後才生另兩隻、UI8AL設1，另兩隻再遞增，完成條件卻≥4，另有UI8BH旗標。單次走這段分支只得1+2=3，達4的額外來源未證；因此舊腳本也不是可直接採用的完整台服規則。

counter-findings.json 只擷取必要條件與來源行號／雜湊，沒有複製外部來源程式碼。R10 index的敵人/Level線索已參考；其schema本身不能補出上述伺服器predicate，沒有執行R10程式。

counter-policy.patch 是保守防誤綁提案，不是遊戲功能修復完成：在既有 kill-bindings.json 形式保留 bindings/counters，新增 blockedCounters metadata；產生器不採用兩個已知未決 tuple 的普通 UI8 overlay，並把 OPEN 原因記入 gates。counter-proposal.json採既有 bindings/counters形式，新採用陣列皆空。套用需整批審閱兩檔：work/e25d/tools/build_playable_e25d.py、data/original-client/quests/kill-bindings.json。真正的K2或連鎖生成修補須有同版 server語意／實機證據，這輪沒有假填。

重新計算與驗證：

- 固定 Git a55dd3f，618個tracked輸入35,687,247 bytes，另3個非state fixture含 records、歷史164清單及Questionable社群資料，共15,906,798 bytes；逐檔雜湊見 replay-inputs.json。不是讀 Claude 正在變動的主線檔做前後比較。
- 原專案 build_playable_e25d.py先算 before，僅在 Codex副本套guard再算 after，所有寫入已查為明確 OUT下6個JSON（原工具57–58、476–496）。結果集合相同：playable164、data-ready未列91、data-gate-pass254、blocked264，delta全0。164+91與254差1是R0保留65637（原本即有order-dp場景閘門），不能混成全數資料已齊。
- check-proposal.py：9項PASS，包括故意提供兩個錯誤UI8 overlay仍被guard擋下、一般65797 counter保留、其他任務definition完全不變、兩個OPEN原因明列、選取集合不變、59筆名稱與3個Level例外、Codex副本 reverse apply--check。沒有監聽、state或遊戲；不把這些當成原版實機測試。

重跑：用既有venv的 python -B，prepare-replay.py需要尚不存在的replay目錄；recalculate.py也要求新的before/after輸出，不覆蓋既有計算。若已有本輪輸出可直接跑 check-proposal.py檢查，不必重建／重算。replay/out/*.local.log 留本機不提交。所有修改只有本任務目錄，沒有提交／暫存／套用主資料夾。

下一步交給Claude／擁有者：先決定是否接受此保守guard；補65855的listener→Level用途核對、59筆正確Name連結，以及K2與兩計數器同版完成條件。未決語意不能靠增加可玩清單數量略過。
