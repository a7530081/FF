# 11 職入門對話與工具領取

已將 8 個生產職與 3 個採集職的入會和入門任務接入既有事件流程。共 22 個任務、33 次 NPC 互動。預設關閉，原版客戶端尚未驗證。此處不開放製作、採集或普通物品交件。

## 啟用範圍

- 規則端和前端同時要求 `OF_SCENES_NEW=1`、`OF_DOH=1`、`OF_DOH_INTRO=1`。沿用原本的事件、背包及任務同步。原先個別試驗清單可獨立使用。
- 主機 `src/Reimagined.Runs/RunService.Artisan.cs` 核對兵裝系統或符合條件的 10 級戰鬥職業任務。只有 `quest-state` 提供的 `artisanEligible` 公會任務才會出現。僅有角色等級不會開放。
- 入會對話確認後完成入會，沒有日誌格與獎勵。向同一名 NPC 接下一題，日誌進入 255，再向職業導師交付。前端確認區域、NPC 角色與場上實例、三維距離 6 以內、任務階段和當前場景。若有主機生成的 NPC，也核對雙向對應。
- 取消、回傳失敗、錯場景、失去資格或缺背包時不送出結算。完成與物品變更只接受本次已驗證的主機回覆一次。外觀解鎖、既有個別試驗與擴充任務可同時使用。
- `plans.json` 僅含既有場景、NPC 位置與來源摘要。由 `verify.py` 交叉核對 `data/original-client/systems/doh-stage1/stage1.json`、`data/original-client/npcs/{128,129,131,132,133}.json`、`data/story/scenes/<任務>.json`。前端 `artisan_routes.py` 與主機 `ArtisanRouteGate.cs` 共用同一份摘要。來源改變時需重新核對，不能直接換掉摘要。

## 離線驗證

在專案根目錄以現有 Python 逐一執行。全部使用靜態資料或合成角色。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/integration/artisan-front/verify.py
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/integration/artisan-front/handins.py
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/test_artisan_routes.py
```

入門測試含全部職業、角色資格、取消、錯 NPC、距離、重登、重送、錯誤回覆、工具及餌料疊加、金額核對、個別試驗 65643 與 65949。漁師測試另採主機 `QuestHost.ResultMessage` 的合成範例，重播既有 920 Gil、魚竿落在兵裝第 10 格、餌料落在背包第 0 格的案例。實際格位與餘額隨角色而異，不寫入規則。

## 普通物品交件的單獨重播

`artisan_routes.py` 只提供明確呼叫的 `handin_replay`。既有 NPC 路由不會註冊這 32 題，也不會把試驗回覆當成一般任務結果。專用 `artisan_handins.py` 接受已解讀、綁定同一互動的合成決定，產生供測試比對的規則請求，逐次驗證主機回覆。它不送訊息、不改日誌、不扣背包。單獨設開關無法開啟原版交件。

- 共用 `handin-plans.json` 與規則端 `src/Reimagined.OriginalFront/ArtisanHandInHost.cs` 核對 32 題、64 個 NPC 位置與場景序列。32 題分為 11 筆直接指定物品、15 筆單格、6 筆三格。66149 欠缺多階段驗證，未列入。72 筆相關物品的堆疊、品質與可放置欄位另對過 `data/original-client/items/items.json`。
- `OF_DOH_HANDIN` 須是逗號分隔的完整任務編號，三個入門開關與同職前置均需成立。例如 65741 可單列，65675 需一併列出 65741。禁止通配、布林、重複、空白、缺前置或跨用其他已註冊的試驗。
- 選取時必須提供每格的容器、欄位、物品、原數量、選取數量、品質。確認必須對上同一次選取的識別碼及獎勵選項。檢查互動、NPC、位置、職業、等級、日誌、背包與重送。主機另驗證角色、朝向、60 秒和 3600 個遊戲更新週期。回覆須同時符合所有選取位置的最終數量、獎品與金錢變更，包含獎品覆用剛清空的欄位。
- 規則端提供的合成結果已在前端重播。65741 保留原疊的 3 件，65675 使用三個欄位並將獎品放進第一格，66644 從單格交 5 件。其他組合用合成回覆核對。這些都未證實原版的選取回傳方式。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/test_artisan_handins.py
```

## 一次必要的客戶端確認

優先漁師。已開放兵裝、尚未入會的角色到區域 129，向 1000859（位置列 2470138）點入會 66670，先取消一次再同意。確認取消不推進、同意後同一位 NPC 可接 66643。接受後向 1000857（位置列 1673578）領取工具。確認回報用場景 2，沒有錯播空的場景 1，日誌完成，魚竿 2571 一把與魚餌 2585 共 99 個各發一次。換區後確認保留且無法重領。有異常時只需記錄所在步驟、場景號、確認或取消及畫面反應。

其餘 33 筆普通背包交件的本機證據與缺口見 [handins.md](handins.md)。未接入客戶端，先不用逐題實測。
