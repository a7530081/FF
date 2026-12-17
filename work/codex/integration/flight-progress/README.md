# 資料片風脈進度

本功能只讀取指定角色在當區的風脈證據。沒有新增飛行授權、交感或獎勵，也不會改變既有的搭乘和起飛判定。官方 [3.0 更新說明的飛行段落](https://na.finalfantasyxiv.com/lodestone/topics/detail/8fe819184fa9f441fe018c134584e3bd75a7a4d1) 將區域風脈分成野外與任務來源，起飛另需可飛行坐騎。本版數量與身分均以專案的台服資料為準。

## 核對結果

| 資料片索引 | 主線任務 | 風脈主線 | 其他風脈任務 | 野外列 | 區域 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 138 | 10 | 20 | 20 | 6 |
| 2 | 162 | 6 | 24 | 24 | 6 |
| 3 | 157 | 6 | 24 | 24 | 6 |
| 4 | 155 | 6 | 24 | 24 | 6 |
| 5 | 125 | 6 | 24 | 60 | 6 |
| 合計 | 737 | 34 | 116 | 152 | 30 |

- `verify.py` 依 `data/story/msq/chain.json` 核對 1,035 份 `data/story/msq/quests/<id>.json` 的任務與資料片身分。資料片主線中 `rewards.otherReward.id == 2` 的 34 項都落在 `data/original-client/travel/flight.json`，反向檢查也無多餘主線。
- `main.json` 保留每筆任務、資料片、區域、群組及風脈列編號。舉例來說，70424 屬於 1188 的 2818414，70431 屬於 1187 的 2818399。402 五項全部是主線 67200–67204，野外需求為零。
- `config/travel/flight.json` 以相同群組、區域與風脈編號交叉比對。152 個野外項目的物件、場景列與三維座標欄位均有效。這項檢查未驗證實際落點和客戶端互動。
- 2.0 共用群組 19 的任務 70058 不計入資料片。116 項代表風脈表內其他任務，沒有另外假定這些任務已能遊玩。

## 查詢入口

[FlightActivity](../../../../src/Reimagined.OriginalFront/FlightActivity.cs) 由 `OF_FLIGHT_PROGRESS=1` 及資料核對共同啟用。`OF_LOCAL_SERVICES=systems` 亦選取此項。前端 [services flight](../queries/README.md) 只問本角色當區的數量。主機隔離檢查另可指定區域編號，不可指定角色或注入交感結果。在過區期間拒絕讀取。

38 組主機設定已重播。合成角色位於區域 130 時查詢不適用，402 要求五筆任務且無野外需求，1188 未有野外紀錄時不產生已交感數。越權欄位、異常區號與文字型數字均被拒絕。這是主機與前端的離線測試，原版介面及交感事件仍待驗證。

## 服務端行為

`RunService.AttachFlightProgress(project, report)` 只載入 `main.json` 和 `data/original-client/travel/flight.json`。前者的 SHA-256 固定於 `RunService.FlightProgress.cs`，後者的 SHA-256 固定於前者，僅容許 Git 換行轉換。檔案缺漏、格式損壞、重複、替換或超出上限時，掛接失敗並清空舊對照。錯誤訊息僅記例外類別。資料改版須先重新核對並審查兩個摘要。

`ReadFlightProgress(ownerId, characterId, territory)` 在未掛接或缺少當區資料時回傳 `null`。已掛接區域透過 `Own` 檢查角色歸屬，並在同一次唯讀交易中計算下列欄位。

| 欄位 | 判定 |
| --- | --- |
| `RequiredQuests`、`VerifiedQuests` | 全部當區任務數及同時存在於 `ClientQuests.Completed` 與 `RewardedQuestIds` 的數量。 |
| `RequiredQuestIds`、`VerifiedQuestIds`、`MissingQuests` | 當區要求、已有雙重證據、仍缺證據的編號。 |
| `MainQuests`、`VerifiedMainQuests` | 當區主線編號及已有雙重證據的主線數。 |
| `RequiredField`、`VerifiedField` | 當區野外列數與可證數量。無需求時為 0，有需求但無當區紀錄時為 `null`。 |
| `RequiredFieldIds`、`VerifiedFieldIds` | 只計算 `Career.AttunedAetherCurrentIds` 和當區野外列的交集。 |
| `Gaps` | `quest-incomplete` 缺完結、`reward-unverified` 完結但未見發獎、`field-unverified` 未見當區野外紀錄、`field-incomplete` 僅見部分紀錄。 |
| `EvidenceComplete` | 僅表示上述當區要求皆有紀錄。起飛仍由既有規則判定。 |

既有 `src/Reimagined.Server/AuthorityHost.cs` 的 `field-attune` 先檢查野外互動，再由 `RunService.AttuneFieldCurrent` 寫入角色。原版客戶端路線是否產生同一筆紀錄仍待實機核對。乙太水晶交感、已開放區域及飛行狀態不會折抵野外風脈。

## 離線重跑

在專案根目錄執行以下命令。

```powershell
& ./work/codex/integration/flight-progress/check.ps1
```

沿用專案內 Python 和 .NET，停用外部套件來源與建置服務。每次於 `work/e27/suite/results/flight-<GUID>/` 建立獨立輸出，只使用全新合成角色，不開遊戲或監聽。首次驗證通過 20 項來源異常拒絕與 552 項程式斷言，涵蓋 30 區、兩種儲存模式、缺資料、跨區、越權讀取、無效重新掛接及回傳陣列隔離。9 個合成存檔在關閉服務後仍逐位元相同。

實機只需核對三種差異。交件後是否只增加正確的一項、野外互動與重登後是否保有同區紀錄，以及任務齊全但野外未齊時是否仍顯示缺口。若該路線沒有寫入野外紀錄，應保留未驗證狀態。
