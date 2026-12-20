# 新角色買裝與換裝的主機驗收

八個起始職業各用全新的獨立角色。驗收直接呼叫正式 Python 商店與裝備處理器、C# `Bridge.Load` 和 `Bridge.Handle`，再關閉主機物件並重新載入同一角色。不啟動遊戲或網路服務。商店的操作輸入由測試提供，因此實機點擊、顯示、傳輸與實際走到商店仍待確認。

## 本次結果

正式套件 `v2-03f1496dca856630`（暫存目錄 `v2-d0sw5_99`）複驗通過。**8 個獨立角色共買入及穿戴 49 件裝備，逐次對帳扣除 275,071 Gil，重開後每名角色餘額均為 0。** 另驗 112 次購買拒絕和 16 次錯誤裝備拒絕。主機共通過 1,045 個程式檢查點，未將檢查點當成實機場次。

| 職業 | 件數 | 花費 Gil | 平均品級 | 戰場 HP 上限 |
| --- | ---: | ---: | ---: | ---: |
| 咒術師 THM | 6 | 31,813 | 1 → 25 | 1284 → 1898 |
| 劍術師 GLA | 7 | 39,720 | 1 → 26 | 1833 → 2775 |
| 幻術師 CNJ | 6 | 31,745 | 1 → 26 | 1284 → 1898 |
| 格鬥家 PGL | 6 | 32,517 | 1 → 26 | 1354 → 2014 |
| 槍術師 LNC | 6 | 36,673 | 1 → 26 | 1551 → 2233 |
| 弓箭手 ARC | 6 | 33,887 | 1 → 26 | 1284 → 1944 |
| 斧術師 MRD | 6 | 36,311 | 1 → 26 | 1903 → 2829 |
| 秘術師 ACN | 6 | 32,405 | 1 → 26 | 1284 → 1898 |

51 級的八職戰場屬性均使用 51 級數值。報名檢查均回報 `item-level`、`quest-locked`、`not-loaded`，實際報名命令回覆 `unknown-duty`。因此本組沒有驗到 CFC 77 正式入場。

三次都用獨立新角色，驗收程式建置均為零警告、零錯誤。上表是單次結果。複驗使用的五個 DLL 與正式套件 manifest 相符，四個前端模組與本輪 `summary.json` 記錄相符。和上一套件相比，五個 DLL 的雜湊均有變更，四個前端模組中只有 `event_flow.py` 變更。新舊兩包的 `jobs` 逐欄比對一致，含八職的逐件貨品與價格、裝等、HP、餘額、拒絕次數及副本報名結果。

| 驗收來源 | `work/e27/suite/results/` 下的本機目錄 | `summary.json` SHA-256 |
| --- | --- | --- |
| `v2-03f1496dca856630` | `gear-bridge-48d0e05bddbe4023b87946f21a071c4f` | `71AC66E447FCF822986D77B926D99CF9B09DFC0BDE3BA3438CD72B214864726D` |
| `v2-6b12dbec55250cb5` | `gear-bridge-309082e81dbd404aae66c8381bc29fbe` | `03EA911AA7D14D82D257D4755CB93871BB445FA271E5B52B52E58385A0570B18` |
| 原始碼建置 | `gear-bridge-7008f4c5ecbc42fdabe46ed901021406` | `ACC5B1E0269853118D8916DEC385146A75068CD2A4279C28CE8652F61365674D` |

## 重跑

在專案根目錄以 PowerShell 7 執行。指定來源模式或一個既有套件的暫存目錄名稱，可加 `-Single` 只驗咒術師。

```powershell
pwsh -NoProfile -NonInteractive -File work/codex/integration/gear-bridge/check.ps1 -Source
pwsh -NoProfile -NonInteractive -File work/codex/integration/gear-bridge/check.ps1 -Stage v2-d0sw5_99
```

若要複驗其他版本，請把套件暫存目錄名換成 `work/e27/suite/` 下的 `v2-` 加八碼目錄名稱。套件模式會核對 manifest 的自測狀態和五個主機 DLL 的 SHA-256，並核對建置後與執行後的測試副本。兩種模式都從目前工作樹讀前端與資料。每次輸出在 `work/e27/suite/results/gear-bridge-<GUID>/`，其中 `build.log` 為建置結果，`check.log` 為主機輸出，完整通過時另有 `summary.json` 列出組件和前端檔案雜湊、逐件購買清單、品級、HP 與報名結果。失敗會結束並回傳非零狀態。

必要條件包括專案既有的 `work/engine_route/dotnet`、`work/engine_route/nuget`、`work/original-client-study/venv`、原前端模組、商店和區域 138 的資料與地形。建置只讀本機套件來源，暫存、輸出與每職各自的角色檔都留在這次產生的目錄。未讀取既有玩家存檔。

## 驗收依據

1. 使用 `Bridge.Owner` 全新建角，只預置升到 51 級的經驗與當職清單的精確金額。保留正常起始裝備。確認背包和裝備中均沒有待購物品。未授與飾品或任務完成條件。
2. 把角色放在區域 138 的 NPC 1005180 旁，物件 4255857。確認可見、兩個商店 262343 和 262344 均對應且無商店任務門檻。從各職可用的武器與五部位防具擇最高品級，同品級依售價與索引排序。劍術師另買盾，其他七職選雙手武器。此處只驗位置與選單對應，無法證明無效距離會被主機拒絕。
3. [商店前端](../../../original-client-run/event_flow.py#L3422)根據測試對話與購買選項產生 `shop-op`。經 [QuestHost](../../../../src/Reimagined.OriginalFront/QuestHost.cs) 和 [RunService](../../../../src/Reimagined.Runs/RunService.Quests.cs) 逐筆回覆後，核對商品、數量、扣款、背包與商店回應。
4. [裝備前端](../../../original-client-run/inventory_flow.py#L174)產生 `inv-op`，經 [InventoryHost](../../../../src/Reimagined.OriginalFront/InventoryHost.cs) 處理，再核對 `InventoryActionAck`、`ModelEquip`、`ActorControlSelf` 的品級通知。另按裝備品級加總、雙手武器計兩份、除以 12 無條件捨去的專案規則逐件獨立核算。核對換裝後的即時戰場血量上限與重新進場回覆，再重開 [Bridge](../../../../src/Reimagined.OriginalFront/Program.cs) 比對角色、位置、所有欄位、錢包、前端鏡像與戰鬥屬性。
5. 逐項試錯誤商店、索引、數量、商品身分、來源物品、目標部位與餘額不足，驗拒絕原因、變更清單為空與完整庫存快照不變。舊格式省略商品欄位也要保留餘額檢查。
6. 只開 `OF_DUTY=1` 與 `OF_DUTY_DIFFICULTY=1`，檢查 CFC 77 真實報名被拒絕、未進副本且無消耗。這批角色沒有完成前置任務，無飾品，低於門檻 65。[另一路驗收](../duty-77/README.md)使用不同先決條件。

## 舊版回歸證據

舊套件 `v2-74f916c76ef1ab9f` 的測試目錄 `gear-bridge-6e6c3196db004b1e8431ba658c8b78a8` 中，`check.log` 記錄刻意構造的不一致購買。商店 262343 第 0 列是 1659，請求聲稱是 1728。舊主機仍買入 1659，扣了 6,577，餘額 31,813 降至 25,236。此為測試重現，不代表玩家曾遇過。本次正式套件對相同測試回覆 `item-mismatch`，八職金錢與物品均保持不變。
