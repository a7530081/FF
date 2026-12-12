# 無人島製作

從 28 筆 MJIRecipe 逐欄跟到 MJIRecipeMaterial → MJIItemPouch → Item 或 MJIKeyItem。26 筆可驗證扣料及產出。配方 8 用 3 個無人島蘋果換 3 份無人島果實飼料；材料不足或未解鎖時庫存快照不變。一次性關鍵物品已擁有時拒絕。配方 9、10 的材料引用包含尚未解釋的第二欄，兩個都保持關閉。

主端負責提供真實解鎖與消耗前庫存，回傳的新快照須在同一份交易中提交；持久化、跨請求重送辨識、工房輪期和實機 UI 待接。根目錄執行 py -3 -B -X utf8 work/codex/sb-base/system-round2/verify.py ew --base 最新主線，以原生資料重建預設關閉的 system.patch 並重播。
