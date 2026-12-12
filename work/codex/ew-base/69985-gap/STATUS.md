# 69985「所有的孩子們」入口與交件缺口

**第 2 階段的第二個入口可定位在區域 956。第 255 階段交件仍為 OPEN。** 基準 06a465d。新增證據是任務圖層內的實體與座標。Level 表仍無 9062515 這一列。保留 `instance=9062515`、`level=null`，沒有為 Level 造列或改既有服務。

## 入口位置

台服 TerritoryType.Bg 956 對應 `bg/ex4/03_kld_k5/fld/k5f1/level/k5f1.lvb`。其圖層集合記錄在位移 216、228 分別給出集合 257097 及區域 956。檔案清單含同目錄 `planevent.lgb`。由 LGB 圖層偏移表到第 59 層（從 0 起算），位移 65128 是圖層 263336 `QST_AktKmf111_001`，位移 67792 的 Include 清單只含 257097。

|DawnContent 16|物件／LGB 實體|圖層內索引|實體起點／BaseId 位移|位置 XYZ|
|---|---|---:|---|---|
|第 10 欄|2012229／8957150|9|66068／66116|−232.5435，−224.4028，340.6561|
|第 11 欄|2012742／9062515|23|67724／67772|−238.2583，−221.5127，341.3062|

兩者均為型別 45，擺放在同一層，三維直線距離為 6.4369 個座標單位。對照本機 `raw/lgb/ex4/020403/d1ea8f37_0_00001eb64c80.lgb`，與索引讀出的原檔逐位元組一致。核對實體時有走圖層與物件偏移表，不以裸位元組命中定位。EObj 列的處理器 854520 → ArrayEventHandler 第 0 欄 → Guide 1900790 → 內容 81 → CFC 786 → 實例區 978。DawnContent 16 把兩者列在任務 69985 第 2 段。R10 的 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 第 4450 列只支持 956、786，沒有給第二個實體的有效時機。

[原盤點](../../expansion-handoff/duty-dawn-bindings/STATUS.md)按 Level 計仍為 75 條已定位、1 條缺列。這 1 條現在另有 LGB 位置證據。[既有入口提案](../../expansion-handoff/duty-physical-entry/STATUS.md)的 Entrance.Level 僅接受 Level，仍應拒絕第二實體。第 2 段玩家監聽槽為 17。第 4 段的槽 31、CFC 790、區域 1030 的 2012230／8994535 是另一場。沒有證據表示兩個入口同時啟用或哪一個用於重入。缺實際可見性、互動、選擇、成功及入場紀錄。

## 交件仍缺分支

- 第 6 段 1040503／8957153 在區域 956 與兩個入口同層。待交件接收者 1038588／8929174 位於區域 962 的公用圖層 262571 `QST_MAIN_PUB`。69986 發起人 1040276／8929024 另在圖層 262713。這些位置不會補上交件授權。
- 第 255 段槽 52 的 VisibleBool 與 ConditionBool 均為 false。原始註冊的 IsAcceptEvent、IsAnnounce 階段分支只到 SEQ_6，尾端 PC 436、388 回傳 false，沒有 ACTOR37 或 SEQ_FINISH 分支。前面的 SEQ_0 常數未解，不能代填。兩處 SEQ_FINISH 僅出現在 GetGimmickState 的 PC 33 與 _GetFreeWorkInfo 的 PC 42。
- 可對照 `scripts_readable/game_script/quest/044/AktKmf111_04449.txt` 行 1766、2063、2385、2444。場景 53 行 1648–1655 可核到詢問、取消、領獎及完成呼叫。未見能證明場景派送、取消契約或預設交件處理器接手的資料。[交件核對](../../expansion-handoff/contact-receivers/STATUS.md)與[結算提案](../../expansion-handoff/contact-settlement/STATUS.md)的拒絕結果不變。

## 重跑

自專案根執行 `py -3 -B -X utf8 work/codex/ew-base/69985-gap/verify.py`。僅寫本層 [verified.json](verified.json)。包含三個區域的檔案雜湊、六個實體、原生註冊回呼與判定界線。未執行遊戲腳本、未實機。

主執行緒重跑通過。第二入口的靜態位置成立，Level 缺列與交件缺分支仍保留。
