# 園藝師採伐隔離草案

本輪停在靜態位置驗證。未掛入主程式，不可當作可領物的正式路線。原 gather-op 保持封閉。自訂 gather-field-op 預設關閉，未提供伺服器判定時僅供練習。

從專案根目錄在 PowerShell 執行 `& ./work/codex/integration/gathering-action/Check.ps1 -GeometryOnly`。只讀靜態地形，以既有 SDK 單程序離線編譯，輸出在全新 work/e27/suite/results/gather-field-<GUID>。完整模式尚未完成，刻意不回報成功。

- 任務 e27-doh-BTN/65744 需要 10 份 5509。普通樹點 30013、30015 屬 148，30017、30081 屬 154。兩套採集表為 systems/gathering/points.json 與 systems/doh-stage1/stage1.json。各點候選位置來自既有 world-evidence-pack/v5-objects/aku_track_observations/catalogue/all_game_object_observations.jsonl.gz 的靜態投影，首筆對應行依程式順序為 5795、5805、5855、5803、5807、5841、4297、4303、4305、4309、4325、4327。每點三個候選位置共用一個上限。
- 4 次、4 公尺及高度差 2 公尺均是本地試驗限制。未確定台服精確距離、有效點輪替、成功率與重生規則，不可據此啟用收益。
- 已跑 gather-field-9b7e88577a0746ab918c589cdde1a0da，編譯 0 錯誤 0 警告，靜態地形可達 10/12，驗收正確回傳失敗。30017 的第三點與 30081 的第二點未找到合格站位，維持 OPEN。見該次輸出的 verify.log。
- OPEN 下一步用全新合成角色及記憶體判定演練真實場域、裝備、跨角色、滿包重試、重載防重複、65744 交件扣物與任務狀態。只可於全部通過後評估接入。
- 單次必要實機觀察為園藝師裝備入門工具靠近一處普通樹，記錄位置、採集選單的 5509、成功率、採一次前後剩餘次數及背包差額。
