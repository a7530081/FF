# 第二波副本入口修補

**MEASURED｜靜態核對通過，未註冊。** 以 `work/codex/expansion-handoff/portable-duties/` 的 74 份修補為基準，另交 25 份完整替代版。原版與攜帶版均未變動。不改程式、不補座標、不更動通關或首領契約。

## MEASURED｜替換清單

| 版 | 份數 | CFC |
| --- | ---: | --- |
| shb 漆黑 | 9 | 656、657、666、676、687、692、714、738、746 |
| ew 曉月 | 10 | 783、787、790、792、796、802、844、869、886、964 |
| dt 黃金 | 6 | 826、831、832、984、1030、1061 |

逐項讀取攜帶版清單的 `portable`。若同名相對路徑出現在本目錄的 `manifest.json`，改選本目錄對應修補，否則沿用原攜帶版。合計 25 份替代、49 份沿用。每個目的檔只能新增一次，不可將兩套疊加。每份只省略 `entrance.marker` 明確為 null 的一行，並調整該新增檔區塊行數。CFC 656 保留攜帶版既有的兩個空首領連結欄位。清單記錄原行號和兩版 SHA-256，`SHA256SUMS` 另列 25 份輸出，均以 UTF-8 LF 計。

## MEASURED｜證據與驗證

`work/e27/lanes/WAVE2-SUMMARY.md` 第 195 行及 `xrev-黃金-b/REVIEW-FOR-CODEX.md` 第 63 行指出黃金 6 份。`src/Reimagined.Runs/ClientDuties.cs` 第 43 行會在顯式 JSON null 上呼叫 TryGetProperty，造成 InvalidOperationException。省略該鍵後，短路條件會令 entrance 為 null。既有 `work/codex/expansion-handoff/replay.py` 第 105–112 行僅於索引投影時省略該鍵。本次直接交付省略後的完整提案。

在儲存庫根目錄執行。生成與重讀兩輪均通過。

```powershell
py -3 -B -X utf8 work/codex/takeover2/xrev-markers/verify.py --generate
py -3 -B -X utf8 work/codex/takeover2/xrev-markers/verify.py
```

自寫檢查器核對 74 份來源雜湊、新增檔區塊、150 個目的檔及 JSON 唯一鍵，限定 25 個 CFC。逐份移除預期空鍵後比對所有欄位與順序，核對磁碟內容與 SHA-256 清單。25 份替代組及 74 份合併組分別以 `git apply --no-index --check` 檢查。沒有實際套用、建置或執行正式載入器。

## OPEN

入口座標與原版客戶端入場仍待證實。黃金複查 C1 的首領綁定仍需獨立證據，C2 資料修補通過不代表可以登錄正式索引。無新增待擁有者決定事項。
