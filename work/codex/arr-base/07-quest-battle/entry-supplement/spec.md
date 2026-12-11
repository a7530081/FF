# 07c 任務戰鬥入口與 QB53

三個已解碼的第二場提示用了 `QUESTBATTLE1`。07c 修正場景資料對 QB55、QB10、QB34 的識別。七組候選都能在台服 Quest 表找到指定序列的物件，但沒有一組能由該列證明「互動就播放該提示」。補丁在離線規則中保留這七組入口待驗。QB53 有 18 個原生腳本參數，可對到歷史資料的 16 個敵方候選與 2 個友方候選。其位置與陣營尚待台服觀測，沒有加入可生成的波次。

## 提示、物件與場景

| 任務 | 候選 QB | 原生 ActorSpawnSeq／Listener | 本機 Lua 提示場景與實際引數 | 原場景配置與 07c 處理 |
|---|---:|---|---|---|
| 65592 | 55 | 5／2000978 | 10，QUESTBATTLE1 = 55 | 舊配置在 4／2000089，原標 QB8。修正提示代號，暫停該提示。 |
| 65612 | 3 | 2／2000709 | 11，QUESTBATTLE0 = 2 | 場景 2 與 11 都傳 QB2，Quest 表也定義 QB3。保留 QB2 引數並暫停場景 11；QB3 啟動方式待觀測。 |
| 65662 | 90 | 6／1010213 | 13，QUESTBATTLE0 = 90 | 場景只在 unusedScenes，附提示證據。 |
| 65886 | 40 | 4／2001470 | 13，QUESTBATTLE0 = 40 | 場景只在 unusedScenes，附提示證據。 |
| 65975 | 10 | 2／1000448 | 7，QUESTBATTLE1 = 10 | 原配置 2／1000450、QB9。修正提示代號，暫停該提示。 |
| 66103 | 34 | 4／1003890 | 8，QUESTBATTLE1 = 34 | 原配置 3／1003830、QB33。修正提示代號，暫停該提示。 |
| 70127 | 5063 | 1／1006454 | 2，QUESTBATTLE0 = 5063，第二引數 true | 場景只在 unusedScenes。原生 QuestBattle 表未找到第 5063 列；第二引數含義及服務類型 OPEN。 |

針對索引中 99 個任務的已解碼場景重數 111 個 YesNoQuestBattle 呼叫，其中 108 個傳 QUESTBATTLE0，另 3 個傳 QUESTBATTLE1。每組以「任務＋場景」定位提示，以「任務＋候選 QB」檢查入口。證據的 `native_quest_listener_slots` 保存原始欄位索引、出現與消失序列、條件種類和值。 `decoded_prompt_calls` 保存實際指令位置與引數。現有第一場的 QB8、2、9、33 是防回歸對照；該對照衡量修補範圍，沒有提升舊入口的實機證據等級。

## 補丁行為

- `work/lane-scenes/build_scenes.py` 從每個 `yes_no_battle` 的首個引數取 define，再查該任務的 Quest 指令。缺引數、未知 define 或同一場景多個相異 define 時留下未驗狀態。七個已知候選將實際提示資料記在 promptEvidence，已配置的四組同步清除 startsQuestBattle，並加註 `entryTriggerStatus: unverified`。
- `work/lane-scenes/build_quest_battles.py` 只採用同一個場景已解析的 QB ID；未驗的觸發無法被重建成可用入口。E25c 的 scene_event_order.py 在場景精修時沿用同一組判斷。四份現有配置與三份 unusedScenes 共七個 JSON 可由上述生成器的 `build_one` 核對。
- `work/original-client-run/scene_flow.py` 在即將播放未驗提示時結束該次場景流程。原本低信心配置中的四個提示也會被這道檢查擋住，避免錯誤角色或物件導向該場戰鬥。三個 unusedScenes 只記錄提示本身，沒有新增互動對象。
- E25d 生成器以 10c 場景與 07c 場景分別重建。四組已配置互動的 startsQuestBattle 各由舊 QB 物件改為 null，僅將這四個欄位同步至 definitions-e25c.json。其餘五份生成檔逐位元一致，詳 generation.json。實機觀測到明確的任務、序列、物件、提示與戰鬥對應後，才能替相應入口建立可接受的配對。

## QB53 的 18 個參數

本機 QuestBattle 第 53 列有 43 組非空參數。18 個 `INIT_POP_*` 或 `INIT_P_POP_*` 的值，在相關頁面完整的 TC Level 表皆查無列；同列四個 `INIT_ENPC_POP_*` 對照全數能查到區域 288、類型 8。既有 `53.json` 的敵方 layout 和戰鬥波次皆空。

本機參考包 `work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/sapphire_legacy_layouts.jsonl.gz` 在區域 288、群組 `QB_CLSARC_300_001` 找到 18 個唯一 layout ID。16 個參數屬 `INIT_POP_*`，另兩個是 `INIT_P_POP_01` 與 `INIT_P_POP_PET`。18 筆參考資料共用 9 個不同 Base ID，均可查到 TC BNpcBase；17 個非零 BNpcName ID 的本機名稱與參考記錄一致，寵物的名稱 ID 為 0。完整位置、逐列來源行號、Base、Name、等級與參數對應見 `evidence.json` 的 `qb53.placements`。這些記錄只供核對，包含座標的歷史資料沒有證明台服位置、敵我陣營、波次、勝負或出場條件。

## 證據層級

**MEASURED-static** 涵蓋 TC Quest、QuestBattle、Level、BNpcName、BNpcBase 直接查表，原生 Lua 的專案解碼結果，以及歷史檔案內的實際行。**INFERRED** 涵蓋由歷史 layout 推測的當前台服位置、陣營與等級。**OPEN** 涵蓋七份原生監聽列到提示場景的因果關係、QB3 和 5063 的入口語義、QB53 導演流程。這一層沒有台服客戶端實機結果。
