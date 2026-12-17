# 理髮、玩家改名與自訂 NPC 對話

**已驗證的是主機查詢與舊商城的開關保護。** 理髮確認、扣款、玩家改名和正式對話演出仍為 OPEN。沒有使用真實角色、啟動遊戲或連線。

## 主機查詢

`OF_APPEARANCE=1` 才註冊 `AppearanceActivity.Attach(ctx)`。請求類型為 `appearance-op`，回覆為 `appearance-result`。回覆含 `op`、`ctx`、`accepted`、`reason` 和成功時的 `data`。`accepted` 僅表示查詢成立。主機重新核對當前角色、擁有者和區域，拒絕自報等級、任務、地點、金額、名稱或外觀。

| 操作 | 額外欄位 | 主機可核對的範圍 |
|---|---|---|
| `status` | 無 | 兩項任務有無掛入、等級、職業類別、前置、任務欄空位、進行中、完成與領獎分列。背包票據及髮型解鎖數另列。未知職業保留未判定。 |
| `hairstyle` | `item` | 核對商城解鎖資料和當前角色已存的解鎖列。持有道具不代表已使用。 |
| `npc` | `instance`、`handler` | 限目前區域的常駐 NPC，須吻合實例、Level 位置列及 CustomTalk 關聯。未判斷可互動距離或開啟場景。 |

[主機查詢](../../../../src/Reimagined.OriginalFront/AppearanceActivity.cs) 與[角色唯讀投影](../../../../src/Reimagined.Runs/RunService.AppearanceActivity.cs) 不呼叫任務同步、商城同步或外觀變更。領獎狀態獨立於任務完成。前置依原有任務規則承認已設定的別名。費用回覆為 `null`，`canApply` 與 `canRenamePlayer` 為 `false`。

## 本機證據

資料以下均相對於 `data/original-client/`。

- `quests/e27-side-lanoscea/66746.json` 的等級為 15，前置 66209 或 66210，發行者 1003601 在區域 128。第一步僅由順序對應，仍缺實機確認。
- `quests/e27-side-lanoscea/67109.json` 的等級為 50，職業類別 34，前置 66746，發行者 1009153 在區域 129。郵差任務條件尚未接通。兩份獎勵皆列出一張票據 7005，無法據此推定消耗規則。
- `store/unlock-items.json` 與 `store/catalogue.json` 核對出 44 件髮型解鎖道具。13703 對應 290，表情道具 12041 排除。商城列出的 15 件髮型商品都暫停販售，商品價格不作理髮費用。
- `npcs/128.json` 至 `npcs/133.json` 共 114 筆 CustomTalk 關聯，68 筆常駐且位置列吻合，12 筆受任務限制，34 筆常駐但缺精確位置列。129、130、132 的 721030 均為陸行鳥改名。
- `e27-sys-npc/evidence.json` 的 Addon 8451 說明美容師傳喚鈴，2888、2980、3480 為改名標籤。這份檔案只用於交叉檢查，沒有提供玩家改名資格或費用。

## 舊商城保護與離線重跑

[StoreHost.cs](../../../../src/Reimagined.OriginalFront/StoreHost.cs) 需已掛入商城，且 `OF_STORE=1`、`OF_STORE_SALON=1` 同時成立，才允許原本的實驗性外觀流程繼續驗證。僅接受 26 個 0 至 255 的整數，禁止額外欄位與混用其他商城操作。原有角色擁有權檢查保留。實驗開關請維持關閉，它沒有核對正式服務資格、允許值與費用。

從專案根目錄執行 `& ./work/codex/integration/appearance/Run-Checks.ps1`。只用本機 SDK 及套件，輸出在本目錄的 `.artifacts/`。直接呼叫方式為 `AppearanceActivity.SelfTest(project, dir, check)`，測試前後還原程序開關。

獨立測試 **43/43 通過**，建置零警告、零錯誤。涵蓋任務前置的兩條分支、未領獎、持有與使用道具、缺檔與資料衝突、換區、次要角色、冒用擁有者、輸入隱私、拒絕不改角色或儲存版本，以及合成角色重開。舊商城的成功案例僅在合成角色驗證原格式。

## 需要實機的證據

1. 同一場次確認 66746 第一步、交任務和客房傳喚鈴何時出現，分別記有票與無票時顯示的費用、取消、確認及重登結果。先核實允許修改的範圍。無須保存外觀位元組。
2. 玩家改名只有在找到可重現的入口後才測。只記資格、取消或確認結果，不記使用者輸入的舊名或新名。
3. 自訂對話需同場的區域、實例、處理器和開始、分支、取消與收尾觀察。[既有對話分派](../../../original-client-run/event_flow.py) 的預設場景只含 DefaultTalk 和可選的 SwitchTalk。缺少專屬路由時即使事件收尾，也無法據此判定播放過對話。
