# claude/offline-01 分支的內容

從 main 的第一個還原點（16f0fd6）開出。**不是合併請求**，由 Claude Code 審過再決定要不要套用。
背景與行號在 claude/handbook 分支的 docs/claude/code-check.md。

寫這些修改的環境沒有 dotnet，也沒有 data/ 與 config/，所以只做了不需要資料檔就能驗證的部分。

## 內容

| 檔案 | 改了什麼 | 這裡驗證過什麼 |
| --- | --- | --- |
| work/original-client-run/scene_flow.py | 任務戰鬥打贏時送給規則端的訊息多帶 `'won': True`。原本只帶 `'result': 'win'`，而規則端讀的是布林欄位 won（src/Reimagined.OriginalFront/QuestHost.cs 的 battle-result），打贏會被當成打輸 | 新檢查 12/12 通過。拿掉修正後同一支檢查會失敗 1 項 |
| work/original-client-run/test_quest_battle_result.py | 新的檢查腳本，不需要資料檔。寫法和其他 test_*.py 一樣，可被 work/e14/run-suites.sh 一起跑 | 同上 |
| tools/claude/check_capabilities.py | 比對前端與規則端的任務能力清單是否一致（需求 R0）。只讀兩個原始檔，不寫任何東西。結束代碼 0 一致、1 不一致、2 找不到清單 | 對這個分支的實際程式跑過，兩邊都是 3 項，一致 |
| tools/claude/tests/test_capabilities.py | 上面工具的 6 項測試 | tools/claude 全部 37 項測試通過 |

## 沒有驗證的

- 沒有在擁有者的 Windows 電腦上跑過。
- 沒有跑完整測試。test_scene_flow.py 需要 data/ 才跑得動，這裡沒有。套用後請跑 `sh work/e14/run-suites.sh <輸出資料夾> python`。
- 任務戰鬥整條路還沒接通：前端送的 battle-enter 在規則端沒有分支，場景執行器的請求也還會被丟掉。這個修正只是拿掉其中一個已確定的錯，不會讓任務戰鬥能玩。

## 刻意沒做的

- 事件敵人的規則端接線（QuestHost.cs、Program.cs 的擊殺回呼、SetQuestSpawns 的呼叫）。那是 C#，這裡無法編譯，而且接在哪一層需要先看過擊殺回呼的實際資料，做法寫在 code-check.md 第 3 節。
- 把 cutscene 加進能力清單。兩邊要同一批改，而且旗標要先在實機量一次。

## 套用方式

```
git fetch origin claude/offline-01
git diff main FETCH_HEAD --stat
git checkout FETCH_HEAD -- work/original-client-run/scene_flow.py work/original-client-run/test_quest_battle_result.py tools/claude/check_capabilities.py tools/claude/tests/test_capabilities.py
```

套用前先確認 scene_flow.py 在 main 上沒有比 16f0fd6 更新的修改。有的話改用 `git cherry-pick`，或手動加上那一個欄位。
