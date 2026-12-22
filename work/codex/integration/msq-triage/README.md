# 先查首個阻礙

下列指令只讀編表來源與隔離測試摘要，沒有主機程序、連線或角色檔。從專案根目錄執行。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$tool = 'work/codex/integration/msq-triage/locate.py'
& $py -I -S -B -X utf8 $tool 67774 --seq 255
& $py -I -S -B -X utf8 $tool 68023
& $py -I -S -B -X utf8 $tool --top 5
& $py -I -S -B -X utf8 $tool --priority 5
& $py -I -S -B -X utf8 $tool --priority 100 --single-step
& $py -I -S -B -X utf8 $tool --priority 3 --version 4x
```

## 先看既有結果，再決定是否重跑

```powershell
& $py -I -S -B -X utf8 $tool --batch open
& $py -I -S -B -X utf8 $tool --batch 67142,69174,68009,67530,70427
```

- `open` 只查指定基準中未領獎的任務。可加 `--result msq-host-…` 指定新基準。指定編號時，同一任務只讀一次。若要看單一阻礙能解開幾個任務，接著用 `--priority`。
- 批次模式逐任務對照編譯結果和已驗證的歷史收據。一次查詢內依檔名及 SHA-256 共用收據解析，不再逐任務追蹤程式執行行號。若要找精確程式行號，用單筆查詢。批次不啟動主機，也不更新基準。
- `manifest-blocked` 代表任務資料在該步明確停止，應先處理對應資料或規則。`previously-paid` 表示已有歷史領獎結果。`review-host` 列出其他實際阻礙。`source-only` 缺少歷史證明。若已更新共用程式或地形，請依影響範圍用[增量檢查或功能抽測](../msq-delta/README.md)，不要憑歷史結果判定新版本。
- `sourceHints` 只顯示本機資料可交叉比對的任務戰鬥位置或道具缺口。戰鬥欄位 `atStop` 標明戰鬥結果所在階段是否剛好就是卡點。位置、入口、擊倒、結算分開判讀。68009 的 5 個交件點無法推導初始發放數、消耗、區域啟動或計數重置。
- `supplemental.json` 只索引另有設定的歷史測試。查詢會驗收據雜湊、任務、設定與當時封裝五份模組，並分別比對目前基準的版本及目錄。缺少收據或封裝標記為 `unavailable`。已通過的替代設定不會覆蓋預設結果。
- 以 `msq-host-1ae78bcc573940349b8b7702f9371c74` 為基準，`--batch open` 共讀取 49 份有雜湊的收據，重用 16,083 次。386 筆中 380 筆停在資料判定，另 6 筆涉及移動或地形。全程無需啟動主機。見[跨區交接](../host-transit.md)。
- 2 筆 `synthetic-solo-paid` 用合成戰鬥結果，仍未驗證實際敵人和客戶端操作。見[單人戰](../host-chapter-solo.md)。
- 15 筆 `synthetic-duty-paid` 保留原入口阻礙。只驗證伺服器判定與交件，見[副本規則](../expansion-duty/host-steps.md)。
- `OF_DIVE` 各份補充收據只讀一次。68022、68023、69183、69304 在新版領獎且拒絕重領。68020、69951 沿用先前收據。預設判定仍保留原位置與原因。見[水下交接](../host-water-contacts.md)。

## 單筆及排序結果

- `lastSuccess` 是最後成功操作。`sequence` 是實際停止點，`requestedCompleted` 只按收據內操作紀錄計算。指定較後序號不能跳過前置。
- `manifest` 表示資料編譯時關閉。`source-only` 的物件、座標和場景僅供定位，還不能判定主機已接受。只有拿到主機拒絕才列 `hostCode`。`placement` 表示測試角色無法就位。
- `--priority` 先列出只剩一種編譯阻礙的任務，再按首個卡點數排序。`firstStops` 表示第一次停在此處的筆數，`singleCause` 和 `ids` 只收錄其餘步驟也沒有其他已知原因的候選。每筆只算一次，未走到的後續操作仍可能被主機拒絕。`--version` 可限定 2x 到 7x。
- `--top` 按原批次首個卡點統計，排除專用路線。沒有本機收據只能看靜態來源。若來源或索引已變更，需查符合的增量結果。
- 若改了規則，再執行[單筆主機測試](../msq-focus/README.md)。把輸出中的 `result` 名稱帶入 `--focus msq-host-…`。核對同一任務、目錄名、資料索引、主機版本與五份模組摘要。單筆結果不會覆蓋全表統計。
- `--result` 可指定既有批次結果 ID。沿用的資料顯示其實際驗證版本。驗收用 `test_locate.py`，同樣帶 `-I -S -B -X utf8`。

早期單筆工具的七次查詢，首次解析 232 毫秒，後六筆各 16 到 46 毫秒，不含 Python 啟動。這是本機觀察值。用新版主機實跑 67774 則含建置及載入共 12.55 秒，當時最後成功序號為 3。第 4 段交付在後續版本已通過，現以指定的驗收基準為準。

## 全量核對

用專案 Python 執行 `-B -I -S work/codex/integration/msq-triage/audit.py`，標準輸出可和 [offline.json](offline.json) 比對。需要本機轉換表、既有主機收據與服務測試日誌。只核對既有結果與目前編譯資料，不啟動服務。舊收據跨版本，不能解讀為重新跑過本版戰鬥。

通用清單 723 筆逐筆比對，另 66726 走獨立流程。一般領獎 337 筆，另有水下 6 筆、模擬單人戰 2 筆、模擬副本事件 15 筆。其餘 363 筆按第一個阻礙列於 firstBlockerQuestAndSeq，每組為任務編號及階段。舊提案的隔離成果不抵銷正式清單缺口。

服務紀錄中 12 組設定各自同時符合全部 8 場施法表的區域與敵人套數，共 11 套。22 個施法步驟是規則檔數量，尚未逐招驗證實際施放。CFC 66、72、77 有各自的綁定紀錄。不同設定載入內容不同，不能推論所有場次都啟用。資料片 72 場清單與通用施法表無交集，15 筆模擬結算均未證明戰鬥或實機註冊。
