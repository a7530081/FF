# 蒼天三職共用規則與離線驗證

**資格結算、實體武器與水晶、入場檢查已編入正式規則庫。主機可查詢進度，三職尚未開放自然轉職。** 2026-12-17 在 `work/e27/suite/results/job-entry-90cff450c77c4bd5878acd227e2da5a3` 直接編譯原始碼，0 警告、0 錯誤。668 項檢查、515 次受控拒絕、176 次非法技能請求遭拒，計數彼此有交集。未讀玩家存檔、開遊戲或監聽。

| 職業與 ClassJob | 前導 → 轉職 | 回報場景 | 實體主手 | 實體水晶 | 測過的結果 |
|---|---|---:|---:|---:|---|
| MCH 31 | 67645 → 67232 | 21 | 10462 | 8574 | 兩種儲存模式均過 |
| DRK 32 | 67646 → 67589 | 5 | 10400 | 8839 | 兩種儲存模式均過 |
| AST 33 | 67659 → 67548 | 21 | 10524 | 8840 | 兩種儲存模式均過 |

[官方 3.0 說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/464263b3ce6026cdf98a49bf8f98c204c6199e5a)列出三職沒有母職，起始等級為 30。三個官方任務頁列出 50 級戰鬥職業資格及設限職業例外，見[機工士](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/8b4a18330a8/)、[暗黑騎士](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/92c86ebbdc7/)、[占星術士](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/6b00e8264b7/)。[社群資料](https://ffxiv.consolegameswiki.com/wiki/Soul_Crystals)記載無母職者以主手帶入水晶。台服客戶端實際請求順序待測。上表的所有物品 ID 都經專案資料比對，沒有根據數值相似性推論。

## 主機與規則邊界

- [唯讀查詢](../../../../src/Reimagined.Runs/OptionalJobEntry.cs) `ReadOptionalJobEntries` 從主機目前角色及已核對的技能包判斷現職條件、前置是否完成且已領獎、路線是否掛載、裝備、職業資格及未滿足的條件。[主機](../../../../src/Reimagined.OriginalFront/BridgeServices.cs) 在 `service-index` 的 `progress` 回覆附上 `reviewedEntries`，未選入三職時為空陣列。不提供角色識別資料或交易憑據，不建立任務簿或背包。一般 `status` 仍只列出目錄。
- [回報交易](../../../../src/Reimagined.Runs/RunService.Quests.cs) 在付款前執行[資格檢查](../../../../src/Reimagined.Runs/OptionalQualification.cs)，發獎後在同一交易核對實物、資格、30 級起點及專屬憑據。任務 65964 和各職前導須完成且已結算。一般 `UnlockJob` 加上職業旗標也無法直接發放三職。
- 正式主機仍使用原 19 職。測試才會建立三職合併目錄並提供合成的任務兩端與完成憑據。正式 `playable.json` 仍缺三個前導、三個轉職及其可信的中間步驟。單開 `OF_HW_ENTRY` 或 `OF_HW_QUALIFICATION` 無法啟用。
- [主手交易](../../../../src/Reimagined.Runs/OptionalJobEntry.cs) 核對同角色資格及實體水晶，原子交換主手、裝備欄 13 和需卸下的裝備。預覽不修改角色。主機日後需在 [InventoryHost](../../../../src/Reimagined.OriginalFront/InventoryHost.cs) 一般武器分流前核對伺服器允許的狀態，禁止外部傳入資格、授權與選用職業。

## 已驗範圍

在專案根目錄使用 PowerShell 執行 `& ./work/codex/integration/job-entry/Run-Checks.ps1`。使用既有 SDK、離線來源、單一建置程序、全新 GUID 目錄，只操作新建的模擬角色。沒有修改執行中服務的開關。

1. `EntryProjection` 將 19 職與三職、128 項能力合併到新目錄。原目錄未變。改由 [測試專案](JobEntryChecks.csproj) 直接編譯正式程式碼，不再改寫五個檔案的副本。故障注入與合成角色只存在測試程式。
2. [資格與結算](../optional-qualification/README.md) 另跑 2,487 項。轉職與入場核對付款、角色綁定、原始主手與唯一水晶，採用既有 `optional-stats` 的 30–50 級資料存在性檢查。實際能力值尚未校準。
3. [測試](EntryTest.cs) 以 50 級 THM 合成角色在兩種儲存模式回放三職。驗證缺回報、關閉入口、跨角色、回滾與重載，另測同角色跨三職六個方向、反向拖曳、滿包時整筆拒絕。裝備損壞、51 級、能力值未備或中途關閉選項，仍可憑合法原職主手、原水晶及付款紀錄退回起始職，不能再次進入未驗證職業。此保護限同一已掛載的規則目錄，未做正式存檔遷移。
4. 實際[技能包戰鬥](../optional-engine/README.md)使用隔離角色。三職單套技能包與完整目錄均拒絕任意 `UnlockJob`。

## 下次接手

- 優先補足三條前導與轉職的中間目標、可信的接取至回報憑據，確認沒有錯誤授職。合成的兩端點不可直接公開為可玩路線。
- 尚缺現任母職水晶轉換、換用其他武器、重啟後未掛載三職時恢復原職、舊角色憑據遷移及職業 ID 映射。
- 正式接線另需檢查主手分流、原職業表與技能欄刷新、任務職業 ID 映射、屬性計算、進場與重連。用戶端實機只需記錄換主手時主手與水晶的請求順序、職業與技能欄刷新、重新登入和換回原職。這些尚未驗證，勿據離線結果宣稱正式可用。
