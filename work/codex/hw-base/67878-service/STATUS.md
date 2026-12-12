# 蒼天 67878 至 67879

**離線重播通過，預設關閉。** 92 項檢查含 79 次拒絕，CFC 182 返 155，交件後獲 5000 Gil 與普通品質 16818 一件，另接 67879。

[台服靜態證據](../67878-intro/STATUS.md) 可分出開場的兩次同型角色建立。各自以 6432928 後方 5 與 6432927 右側 0.4 為參數，初始隱藏。重播核對兩筆不同場上識別及綁定順序，沒有把參數當成角色實際位置。角色出現與可見時機 OPEN。

[valley.patch](valley.patch) 只新增 Runs 的 ValleyJourney.cs。使用 [WalkPlan 的獨立紀錄](../67153-service/STATUS.md)，由宿主依序提供 ValleyOffer、ValleyContact、ValleyWon、ValleyBack 和 ValleyReport 所需觀察。開場測試只預置 67877 和 60 級。兩次對話後必須取得實例 1113 的獨立勝利和玩家返區 155 的證據，交件時槽 15，接取下一件時不沿用該槽，第三個綁定角色 1044904 也不加槽。重啟後重試不重領。

R10 將副本步驟標為停用且略過返區。MEASURED-static 台服有對應的結果與玩家返區回呼，保留兩者。INFERRED 場景 4、6、12、16 按宿主成功紀錄驗證。實際派送、SEQ_0 常數、過場內容、入場、勝利與 R10 提到的吊橋及升降梯機關仍為 OPEN。下一項核對 67881。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/67878-service/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
