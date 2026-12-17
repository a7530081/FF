# 成就與稱號

設定 `OF_E27_ACHIEVEMENTS=1` 後，角色可由本機規則服務讀取已取得成就與稱號，選擇或取消稱號。預設關閉。這輪未啟動遊戲，尚未驗證原版視窗、提示及頭頂稱號。

## 已接入的條件

- 主機在 [BridgeServices.cs](../../../../src/Reimagined.OriginalFront/BridgeServices.cs) 註冊 [AchievementActivity](../../../../src/Reimagined.OriginalFront/AchievementActivity.cs)。[角色規則](../../../../src/Reimagined.Runs/RunService.AchievementActivity.cs) 只採用本機 [E27 資料表](../../../../data/original-client/e27-sys-achievements/achievements.json) 的已核對版本。檔案缺漏或雜湊不符時停用。
- [任務交易](../../../../src/Reimagined.Runs/RunService.Quests.cs) 在首次交件成功或入會完成時更新成就。[職業經驗](../../../../src/Reimagined.Runs/RunService.cs) 只檢查原野及任務獎勵使目前職業實際跨過的永久等級。啟用前的進度、直接補等、試驗用任務標記、隊友與副修不會補發。
- 擊殺只接受 [Program.cs](../../../../src/Reimagined.OriginalFront/Program.cs) 的 `Defeated` 核實結果。每次重新核對角色、現行原野場次、區域與副本狀態，拒絕重送或過期擊殺。同一主機連線保留最近 4,096 個擊殺識別，跨重登保存累計值。識別只在伺服器內部使用。
- 內部 `achievement-op` 的 `sync` 傳回點數、成就、稱號、目前稱號、擊殺數和待領清單。`equip` 需要同一角色最新的 `revision` 及已取得的 `titleId`，傳 0 可取消。角色進度與稱號在同一份角色資料保存。用戶端無法回報獲獎、任務完成、擊殺或領取物品。

## 離線證據

在專案根目錄執行 `& .\work\codex\integration\achievement\check.ps1`。只使用專案既有工具與本機相依項目，合成角色與輸出隔離在此目錄的 `.scratch`。

- [主機驗證](../../../../src/Reimagined.OriginalFront/AchievementActivityChecks.cs) 50/50 通過。先以合成前置建立角色，採用 `playable.json` 原定義驗證任務 65625、66899、65964 的交件及成就 1029、899、1129。驗證錯誤獎勵、撤回、稱號 183、211、重登、跨角色舊請求、同地圖重新入場、滿 100 擊殺、咒術師 10 和 20 級。複合項 318 以合成任務步驟驗證，只列待領物品 2908，背包無變更。
- [逐筆比對](TableChecks.cs) 與 [既有 E27 規則](../../../../work/original-client-run/e27_achievements_rules.py) 的 1,594 筆正反例結果一致，兩次建置皆為 0 警告、0 錯誤。3,824 列中 708 列標有條件。641 列為直接條件，含任務 361、任一任務 10、職業等級 262、擊殺 8。66 列複合成就逐層展開後，只有 136、318、414 的全部前置有來源。例如 203 依賴 190，而 190 又依賴未開放的 185 等列。其餘 63 列保留未開放。另有 1 列 1067 等待 CFC 84 的正式判勝證據。
- 假設全部直接事件都能發生，合成結果為 644 個成就、5,435 點、200 個稱號及 2 件待領物品。實際未加試驗的 `playable.json` 僅有 65625、65691、65964、66608、66620、66899、69414 共 7 個任務編號相符。現有戰鬥職業目錄可對應 90 個等級門檻。這些交集仍需個別核對正常流程能否抵達。

## 需要實機時再做

待原版介面接通後，隨主線自然交付 65625 或 65964 時觀察一次成就提示和點數。在成就頁選取剛取得的稱號，重登後核對清單和角色頭頂，然後取消稱號。若當時沒有適合的任務，只記錄開啟成就頁的結果，無需額外練等或刷怪。物品發放方式、隱藏條件與未確認的副本判勝仍保留 OPEN。
