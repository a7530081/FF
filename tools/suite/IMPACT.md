# 離線增量回歸

在專案根目錄使用原有的 Python。每次只執行 [已核對清單](impact.py) 內的測試。這些是工程檢查，實機驗收和完整回歸仍另行記錄。

```powershell
$python = 'work/original-client-study/venv/Scripts/python.exe'
& $python -B -X utf8 tools/suite/run.py impacted --path work/original-client-run/test_expansion_quests.py
& $python -B -X utf8 tools/suite/run.py impacted --base HEAD~1 --list
```

- 可以重複指定 `--path` 傳入完整的專案相對檔名，適合多人同時修改時只驗自己負責的部分。檔名只用於比對。
- 省略 `--path` 時會比對 `--base` 指定的提交與目前工作目錄，預設用 `HEAD`。包含未追蹤且未忽略的檔案、暫存變更及改名前後的路徑。不會抓取遠端或切換分支。
- `--list` 只預覽。移除它即可跑選到的組合。大型批次可加 `--parallel-offline`，先單獨量測戰鬥再並行跑其他組。工具不會從程序清單讀取其他工作的命令列。
- 共用核心、未映射路徑，或沒有對應離線測試的程式改動會回退到整份已核對清單。只改 Markdown 時會明列未執行，並保留前次報告。測試通過只涵蓋實際執行的項目。
- 使用 [map.json](map.json) 的最長前綴與前端靜態匯入關係。僅 `impacted` 套用 `impact_rules`。動態匯入可能無法推導，新功能需同步檢查對照表。新發現的測試腳本不會自動執行。已核對清單的成員遺失、變成連接埠組、需要桌面或名稱重複時會拒絕執行。
- 只建置本次選中的 .NET 專案及相依項目，使用原有 SDK 與本機套件來源。每次從空目錄建置，避免共用 DLL 被覆寫。純 Python 組合不需建置。若同時有其他人修改來源而被標成 `stale`，原始碼穩定後只重跑受影響的組合。
- 結果在 `work/e27/suite/results/<日期>-<時間>-impacted-<編號>/result.json`。每組的第一個觸發路徑見 `changed_reason`，整批輸入、回退、排除項目見 `impact`。Combat 的報告在該次 `evidence/`，Server 的合成測試輸出在 `tmp/server-checks/`，如要保留後者及編譯檔可加 `--keep-tmp`。

再驗選取規則可跑 `& $python -B -X utf8 tools/suite/check_selection.py`，涵蓋改名、非 ASCII 檔名、遞迴匯入、未核對腳本、連接埠與桌面排除、隔離建置及共用程式的回退。

## 2026-12-17 驗證

- `20261217-171548-impacted-5e045df8` 只指定一個前端測試檔，選出直接與間接相關的兩組並通過，建置專案數為 0。
- `20261217-171637-impacted-c2680999` 只選到 Duty 的測試專案，建置 5.4 秒、執行 4.1 秒通過。
- `20261217-171914-impacted-d18dbef1` 的 Server 在建置後遇到共用來源更新，依規則標示 `stale`。單獨重跑 `20261217-172039-impacted-cf02665c` 通過，無失敗、無略過。
- `20261217-172204-impacted-2a581f1f` 四個輸入路徑選到五組，全過。包含 Combat 的 145 項斷言、內容設定、過場與選取器。另驗不合規輸出路徑正常回傳退出碼 2，不開錯誤視窗。

完整清單共 75 組。本次核對選取結果和部分實跑，未執行全部 75 組。
