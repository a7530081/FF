# 紅蓮刺魚筆記

先前系統包能核對漁場鍵值。這個補充層接收主端已證實的捕獲，按 SpearfishingNotebook → GatheringPointBase 的 8 個原生產物槽 → SpearfishingItem → Item 核對並回傳首次筆記記錄。31 筆漁場共 184 個有效配對均通過，含漁場 464 的旋螺（物品 20144）。影子漁場另需主端確認已出現。錯區、錯魚、未捕到、重送均不登記。捕捉碰撞、移速、庫存與重生條件待實機。

在獨立副本套用 system.patch；預設關閉，不會寫入存檔。由倉庫根目錄執行 py -3 -B -X utf8 work/codex/sb-base/system-round2/verify.py sb --base 最新主線，重建資料並重播。verified.json 保存真實欄值與結果。
