# 70282 選項對照

MEASURED　基準 dc4266d7。從根目錄執行 `py -3 -B -X utf8 work/codex/ew-base/reward-audit/verify.py` 唯讀重驗 [proposal.json](proposal.json)。另加 --export 才重建對照。原始 Quest 的 OptionalItemReward 與 OptionalItemCountReward 第 0 至 4 欄、離線定義和 Item 表逐項一致。38076 至 38080 在本機 items.json 均缺列。若該表有更新，檢查會要求重新審核。

測試以五筆選項的陣列索引核對資料。預設關閉時拒絕 960 組。僅在記憶體開啟時 5 組匹配，955 組拒絕。另驗 5 組格式錯誤、30 組欄位偏差與 5 組缺列。名稱只在本機比對。

OPEN　陣列索引不代表客戶端傳值。未建立裝備屬性、修改物品表、送出獎勵或寫入存檔。70282 仍待完整重播。

## 曉月接續點

[前置核對](../source-audit/STATUS.md) 及 [69895 既有測試](../object-routes/STATUS.md) 顯示 69894 之後須保留 69895 的完成條件，才能核對 69896。舊測試涵蓋 27 組合成答案，成功由宿主確認。正確答案、場景順序與跨站自然銜接仍 OPEN。
