# 蒼天三職資格與領獎

**已接入正式結算函式，正式接任與轉職仍待確認中間目標。** [資格規則](../../../../src/Reimagined.Runs/OptionalQualification.cs) 仍為私有函式，呼叫點由[主機規則](../../../../src/Reimagined.Runs/RunService.Quests.cs)持有。預設保留 19 職。單開 `OF_HW_QUALIFICATION=1` 不會新增職業或任務。

## 對照結果

三職需要 50 級戰鬥職，排除設限特職。解鎖後各有獨立的 30 級進度，見[官方 3.0 說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/464263b3ce6026cdf98a49bf8f98c204c6199e5a)以及本機 [ClassJob](../../../../data/original-client/e27-level-cap/classjob.json)。下表的官方連結用來核對資格、經驗和金幣。NPC、生成點、物品及場景編號取自本機資料。

| 職業與 ClassJob | 前置順序 | 接任區／NPC@生成點 | 交件區／NPC@生成點 | 回報場景 | 水晶、武器、身體、腿部，逐件各一 |
|---|---|---|---|---:|---|
| [機工士 31](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/8b4a18330a8/) | 65964 → 67645 → 67232 | 418／1014577@5840378 | 180／1014736@5919714 | 21 | 8574、10462、3100、3367 |
| [暗黑騎士 32](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/92c86ebbdc7/) | 65964 → 67646 → 67589 | 419／1014873@5922554 | 418／1014875@5922556 | 5 | 8839、10400、3102、3370，兩件防具染色 6 |
| [占星術師 33](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/6b00e8264b7/) | 65964 → 67659 → 67548 | 419／1012222@5841369 | 153／1014925@5924268 | 21 | 8840、10524、3090、3355 |

- [職業任務](../../../../data/jobs/job-quests.json) 的 `classJobParent` 為各職自己。[任務草案](../../../../data/original-client/quests/e27-hw-jobs/) 所列三份前導均直接依賴 65964。草案未註冊，測試只讀欄位比對，不載入為可玩定義。占星的草案缺少回報位置，但 [153 區](../../../../data/original-client/npcs/153.json) 的 NPC、實例及 Level 列精確吻合。同樣檢查了 [180](../../../../data/original-client/npcs/180.json)、[418](../../../../data/original-client/npcs/418.json) 與 [419](../../../../data/original-client/npcs/419.json)。
- [本機場景](../../../../data/story/scenes/) 的 67232、67589、67548 都在 0 出現接受選項、1 接任，表列回報場景同時有 `QuestReward` 和 `QuestCompleted`。這些呼叫只證明兩端對應。中間目標順序、進度和實際場景回傳仍未驗。
- [獎勵與原生物品](../../../../data/jobs/quest-rewards.json) 與 [物品表](../../../../data/original-client/items/items.json) 逐項對照。水晶來自其他獎勵欄，整合時須以清單第一件計入且只給一次。每職均為普通品質，無可選物品，金幣 0。[任務經驗表](../../../../data/original-client/quests/quest-exp.json) 的 50 級兩值 300、39 搭配係數 200，算得原表 23,400 經驗。當前職正好 50 級，依既有比例換為 278 內部經驗，給原職。新職從 30 級、0 經驗開始。

## 接入條件

1. 只在伺服器已核實接取、所有中段目標與回報後才提供領獎證據。前置 65964 和該職前導均需完成且已結算。單一完成旗標、任務名稱相同、只有虛擬水晶或持有同款裝備均不足採信。現行保守規則要求接取和回報使用同一職業，現任特職須已登錄資格並穿戴匹配的水晶。沒有足夠等級的經驗表會拒絕，不沿用最後一列。
2. [正式掛點](../../../../src/Reimagined.Runs/RunService.Quests.cs) 在 `QuestCompleteCore` 核對回報以後、發放經驗和物品以前，呼叫 `PrepareOptionalQualification`。需開啟資格選項、實體水晶，並載入獨立的 `OptionalJobCatalog`。由伺服器在同一接取事件的 `StationJournal` 保留選項與接受的兩筆確認，再由 `stationRead` 以操作及任務查回對應角色、同次接取、同場次、正確區域、NPC、實例及回報場景的第三筆確認。這是本機規則的證明格式，不能當作客戶端傳輸規格，不能讓玩家自行填入。
3. 三筆跳過通用職業登錄。物品進入暫存背包、任務紀錄已寫入完成及已領獎、活動任務已移除後，於同一 `SaveStore.Mutate` 內呼叫 `CommitOptionalQualification`。要求原先每件物品維持原狀，正好新增四個合法欄位且與本次回覆一致。兩件染色防具只處理新發的實物。核對完才以 `RecordOriginalJobQuest` 記錄任務與兩項資格，寫入新職 30 級。既有目標職業進度會直接拒絕結算，保留舊等級。不自動換職、穿戴或補發。
4. 核對失敗的例外須離開交易才可轉為一般拒絕回覆，確保背包、經驗、任務及資格一起回滾。不得透過 `FinishJobQuest` 或 `UnlockJob` 代領。正式目錄未登錄三職，測試另驗[主手與水晶互換](../job-entry/README.md)。

## 驗證方式和缺口

在專案根目錄用 PowerShell 執行 `& ./work/codex/integration/optional-qualification/Run-Checks.ps1`。使用已存在的 SDK 與本機套件目錄。每次在 `work/e27/suite/results/optional-qualification-<GUID>/` 直接編譯正式規則原始碼和測試專用角色，測試內的 partial 方法用於刻意中斷結算，正式編譯不會包含其實作。測試只使用合成角色，沒有讀取玩家紀錄、啟動遊戲或監聽。

2026-12-17 的隔離重跑通過 2,487 項檢查，建置無警告或錯誤。同步與延遲寫入各測三次成功結算，共六次。兩種模式都讓四個執行緒同時送出同一要求，只提交一次。重讀後再送同一要求或另送新要求，都不會再發獎或下調舊等級。 這輪隔離輸出為 `optional-qualification-b1e915de2941446a8e57b8340c506944`。

678 次受控拒絕包含 114 次前職核對（19 職 × 3 目標 × 2 儲存模式，通過後刻意拋出錯誤回滾）。另驗未付款的前置、缺少原職實物水晶、過期或跨角色證明、來源資料異常、兵裝庫和背包不足、第四件失敗和結算後中斷。[測試程式](Checks.cs) 用合成的接取及回報端點預置中段已滿足的條件，核對的是結算本身。

**待補證據。** 前導任務的實際進度，以及 67232 的場景 20、67548 的事件與三職中段順序尚未成立。需先讓伺服器只在可信路線完成時產生證明，再由正式目錄處理三職的獨立換裝和能力值。上述條件齊備後，才值得實機檢查回報後是否出現四件物品、兩件染色、武器與水晶能否裝備、30 級技能列和重登後狀態。延伸結果見[三職戰鬥測試](../optional-engine/README.md)。
