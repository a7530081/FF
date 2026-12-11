|項目|結論|標記|
|---|---|---|
|1 技能解鎖|57個獎勵技能全部UnlockLink=各自Quest列號，65591–68128，沒有0。|MEASURED-static；僅此57項|
|2 血量|兩公式已實算204組Lv1/50裸裝候選；GLA種族0甲111/2210、乙118/1027。支持的欄位解讀都未重現159。|欄值MEASURED-static；公式/輸入INFERRED；159 OPEN|
|3 開場任務|指定7筆都存在且對到三城首任務後續；Limsa兩項確實缺指定指令，不需換任務ID。|MEASURED-static；換區行為OPEN|
|4 任務戰鬥|192個CFC type5連結全對到Quest，4個ArrayEventHandler展開；不能補好7個入口場景。53/72/76內容缺口另列。|MEASURED-static join；實機/內容OPEN|
|5 讀條時間|46個參數候選中45列EventAction存在；1071（65967 EVENT_ACTION1）查無列。原生欄名CastTime。|MEASURED-static；單位/namespace/consumer OPEN|
|6 物件數量|23個ARR野外/城鎮直接LGB都有資料；只有148的PopType1>40（70）。|MEASURED-static；啟用層/巢狀SGB OPEN|
|7 兌換商店|有界查326份說明，未定位唯一失敗NPC、handler或分頁列；不能猜另一個商店ID。|MEASURED-static搜尋；答案OPEN|
|8 擊殺後交談|28份原生Quest監聽與cache吻合，28/28解析步驟同序列共存；不證明先殺後談條件。|欄值MEASURED-static；分類INFERRED；server predicate OPEN|

結論：本輪完成可離線查得的欄位與公式重算，保留可核對的OPEN；沒有啟動遊戲、監聽或改主資料。原始八項以01–08的JSON為主，06主檔已合併直接LGB與既有markers兩種口徑。

## 1. 技能解鎖

01-unlocks.json逐項保留Quest.ActionReward、Action.ClassJobLevel及UnlockLink。57/57非零獎勵均直接等於該Quest列號；不能只看數值範圍推斷整張Action表的命名空間。原讀取程式collect.py使用專案tools/story/_msq_schema.py與tools/job_audit/local_excel.py，後續直接相等核對見mapping_validation。

## 2. 血量公式

02-health.json保留ParamGrow第1/50列全部15欄、6個測試職業的ClassJob HP/VIT與16個Tribe VIT加值，另有204組完整輸入及運算。種族0為無加值比較基準；未加任何裝備或食物。轉職職業Lv1只作公式比較，不宣稱可在該等級轉職。

公式甲的候選：基礎血量/MAIN取收錄Sapphire等級表（Lv1=86/20，Lv50=1700/202），每點耐力百分比候選取ParamGrow.HpModifier（18/927）。Sapphire舊欄名ParamBase與TC7.3的對應尚未證實，因此結果是有明列假設的INFERRED，不能當遊戲原值。裸裝VIT=floor(MAIN×ClassJob.VIT/100)+Tribe.VIT。

公式乙照收錄Kawari的實際運算順序：100+HpModifier+(VIT−BaseVit)×LevelModifier/100×(ClassJob.HP/100)，最後取最近整數；BaseVit=BaseSpeed×ClassJob.VIT/100，該處程式是近似法，不證明BaseSpeed就是原版MAIN。JSON另保留把職業百分比130直接乘入時的字面運算，避免單位差100倍被藏起來。參考註解把整段放進括號乘職業係數，與實際運算順序不同，此處依實際程式。

|職業|等級|甲（候選）|乙（正規化職業倍率）|現行專案HP規則（比較用）|
|---|---:|---:|---:|---:|
|GLA|1|111|118|92|
|CNJ|1|85|118|70|
|THM|1|85|118|70|
|PLD|1|120|118|100|
|WHM|1|90|118|74|
|BLM|1|90|118|74|
|GLA|50|2210|1027|1820|
|CNJ|50|1598|1024|1276|
|THM|50|1598|1024|1276|
|PLD|50|2565|1027|2270|
|WHM|50|1785|1027|1470|
|BLM|50|1785|1027|1470|

159核對：收錄Kawari的spawn_player.rs:64–73只斷言封包範例HP159、MP10000、Lv1、ClassJob1，另有高地人族別；沒有裸裝或食物狀態的斷言，也未證明該範例版本就是台服7.3。Lv1 GLA所有16族別，在以上甲/乙欄位解讀皆無159。算式round(100+18+(56−0)×56/100×1.3)=159只是把基礎耐力任意設0才得到的數字巧合，與參考程式明定56矛盾，拒絕採用。需要同版本、族別與裝備/食物完整的實測向量才能判定，保持OPEN。

公式來源只讀行為，沒有複製外部程式：Sapphire/CalcStats.cpp:22、123；Kawari/zone_connection/stats.rs:184、238。完整本地相對路徑見JSON source_refs。現行PlayerStatPipeline.cs:134、141與level-health.json自身明標低等級LevelHP/K為INFERRED；它算出的GLA92/1820也不作為159的證明。

## 3. 開場區域指令

03-opening.json七項已用現有local_excel讀表器直接重讀Quest欄位核對；R10只提供同EXH雜湊與offset/type吻合的欄名線索，未執行其程式。

|任務|TERRITORYTYPE0|POPRANGE0|發任務區|
|---|---:|---:|---:|
|65621 冒險者入門|132|2280858|183|
|65659 冒險者入門|132|2280858|183|
|65660 冒險者入門|132|2280858|183|
|65644 冒險者入門|無該指令|無該指令|181|
|65645 冒險者入門|無該指令|無該指令|181|
|66104 冒險者入門|130|4110794|182|
|66105 冒險者入門|130|4110794|182|

七個ID全屬同版首任務的直接後續，不因Limsa缺指令而換成別項。三城鏈與問題漏列的烏爾達哈THM變體66106保留於JSON。依code-check§2，現行新角色直接出生主城129/130/132，所以本表不是已完成離開181–183的證據。

## 4. 任務戰鬥連結與缺口

04-quest-battle.json完整192列：CFC.ContentLinkType=5→QuestBattle→Quest。四個ArrayEventHandler候選為CFC/QB 311/13→69398、314/19→65824、345/50→65993、349/54→65683；以展開陣列最後非零值回Quest，全部為有效Quest列。

歷史七筆缺的是進場場景：65592、65975、66103第二場（QB55/10/34）只有order-dp；65612、65662、65886、70127入口場景未對到互動。見work/e25d/doc-section.md:125及small-gaps.json。表連結展開不能取代這些實機驗證。53檔有表資料但敵人配置0個；72、76留在JSON的敵人名稱/配置綁定仍有缺口，不能因有檔案或nameCandidate就算內容完整。

## 5. EventAction時間

05-event-actions.json列46個詞彙候選、每列完整六欄及來源Quest/指令；45列存在，1071只見於65967的EVENT_ACTION1，原生EventAction查無該列。Time要求以同版schema實際欄名CastTime回報，原始值不擅自換成秒。單位、該指令值是否確屬EventAction命名空間、runtime consumer仍OPEN；R10的QB40/EventAction16例子不是消費端驗證。

## 6. 事件物件數量

06-event-objects.json主rows為23個ARR/fld/與/twn/的直接LGB事件物件計數，無缺資料；分母不包含住宅136與PvP250。只有148超過40：269個事件物件、PopType1=70；180為288/4。原22個已烘焙markers口徑保留cached_marker_counts，148為199/69，兩者不混用。直接LGB計數不展開巢狀SGB，也不代表當次啟用/可見層；完整原生物件總量仍有這個邊界。

## 7. 第二分頁失敗的兌換NPC

07-special-shop.json記錄326份限定md/txt的搜尋範圍與命中行號。精確「第二頁/分頁失敗」只回到docs/claude的需求與可能原因，沒有唯一ENpc、handler或run id。故handler右移16位的類型、分頁表列/物品數、同列或另一店ID都維持null/OPEN，不以自製商城或泛用InclusionShop當替代答案。此輪未讀玩家實機原始log或存檔。

## 8. 擊殺與交談監聽的序列

08-kill-talk.json及08-listener-summary.md逐一列28個K2。透過同版Quest欄位結構，直接讀回原始槽位index、Listener、ConditionType/Value、ActorSpawnSeq/DespawnSeq、QuestUInt8A/Behavior及額外operator/旗標；既有cache的7欄28/28全部吻合。kill_sequences與talk_sequences是現有解析步驟歸類；原始可見窗口另外保留，不能假裝它是server on-kill credit的序列。

28/28有擊殺/交談同解析序列；IsAcceptEvent條件分支的seq及threshold也逐項保存，但這只證明互動可接受條件，不證明伺服器一定先殺光才完成交談。需要server腳本／未失真的Lua完成判斷才可決定K2規則，這一點仍OPEN。

## 重跑與來源限制

supplement-listeners.py只讀36筆指定Quest列，寫03/08；calculate-health.py只讀既有表值/參考輸入，寫02；finish-lookups.py整理八項報告並重用既有LGB計數，不重掃大素材。舊collect.py/probe.py/r10-supplement.py是先前輸出產生器，會讀非存檔schema/markers，這次沒有再跑它們。所有讀到的參考說法都保留原生欄位或專案資料核對結果；沒有執行R10、外部參考程式或任何遊戲入口。
