# 市場物品覆蓋核對

**缺少背包資料的 1,977 筆之中，現有已提交表能安全補入 0 筆。** 保留原表，未建立推測物品或額外載入器。

**已驗證市場主機入口隱藏全部 1,977 筆。** `src/Reimagined.OriginalFront/E27AdaptMarketHost.cs` 的 `Handle` 對背包未知的查詢回覆 `not-marketable` 與既有訊息 4249。逐筆核對均無報價、無歷史、無物品交易，拒絕時不產生存檔版本。76 個既有類別各抽一筆均維持相同的掛單數，角色金額與背包不變。原市場整合測試另通過 5/5。

**仍有一項限制。** 直接呼叫 `RunService.E27MarketBoard` 仍接受這 1,977 筆，其他直接使用規則的程式不會自動得到主機的過濾。直接購買時，背包缺少品項仍會回覆 `unknown-item`。此次未更動共用規則檔或上架流程。

## 為何會缺

- 在 `3cfa548d` 核對 `data/original-client/e27-adapt-market/market-items.json` 與 `data/original-client/items/items.json`，市場 16,412 筆，物品 32,337 筆，交集 14,435 筆。交集逐一核對堆疊上限、HQ 及可交易狀態，無不一致。
- `tools/original-client/e27-adapt-market/build_market_items.py` 以名稱非空、有市場分類、可交易為條件。`docs/original-client-items.md` 第 2 節記錄背包物品表另依裝備等級及商店、任務、掉落等引用篩選。兩表篩選口徑不同。現有資料無法判定每筆缺漏的實際裝備等級。
- 1,977 筆的每疊上限全部是 1，1,968 筆可 HQ，9 筆不可 HQ，均無商店最低價。每疊上限不能證明是否唯一持有。42 種市場分類中，既有重疊品項共 5,236 筆且都屬裝備。這些分類有 16 種同時含唯一和非唯一物品，15 種含不同裝備欄位，11 種含不同職業限制，全部 42 種都有不同等級和模型。不可拿同類平均值或首筆直接套用。
- `e27-open-materia/item-materia-slots.json` 可對到 1,918 筆魔晶石欄位，不能由此決定裝備部位。另核對 `work/codex/hw-base/ordinary-trades/items-extra.json` 84 筆、`work/codex/ew-base/satchel-proof/ring-overlay.json` 5 筆與 `data/original-client/quests/e27-doh-WVR/sheet-snapshot.json` 57 筆，均沒有命中缺漏編號。

## 缺少的依據

至少需要同一編號的名稱、圖示、類別、唯一持有、不可交易與不可丟棄旗標、裝備部位與占用欄位、職業與種族限制、裝備等級和品級。若是裝備，還要對齊主副模型、稀有度、陣營限制、武器傷害與間隔、防禦、一般及 HQ 參數、特殊加成等。欄位定義見 `src/Reimagined.Runs/ItemCatalog.cs` 的 `ItemRow` 與 `Load`。市場表只保留七個數值欄位，無法單獨還原這些資訊。

## 離線重跑

在專案根目錄使用 PowerShell 執行以下命令。

```powershell
& ./work/codex/integration/market-coverage/check.ps1
```

腳本使用專案既有 SDK、本機套件及專屬 `obj/`，只建立新的合成角色，不讀玩家存檔、不啟動遊戲或監聽服務。固定模擬時間為 1796000000。每個缺漏編號均經過 `E27AdaptMarketHost`，檢查查詢拒絕、無掛單、無歷史及無物品變更，另從 76 個已知類別各抽一筆核對正常報價，並驗證直接購買未知物品會被拒絕。

基準版本回覆 1,977 筆缺漏品項可查，當時 1,700 筆有模擬掛單，1,977 筆有歷史。這些物品在購買時才被 `RunService.E27AdaptMarket.cs` 拒絕，會造成使用者看到無法成交的價格。修正後的離線結果如下。

| 指標 | 結果 |
| --- | ---: |
| 原始模擬器當下有掛單的未知品項 `rawGenerated` | 1,700 |
| 直接規則接受 `directRulesAccepted` | 1,977 |
| 主機接受 `unknownAccepted` | 0 |
| 主機顯示掛單 `unknownListings` | 0 |
| 主機顯示歷史 `unknownHistory` | 0 |

`rawGenerated` 會隨模擬時間改變。驗收以主機最後三個數字均為零為準。這是訊息入口的離線測試，未驗證原版市場視窗。
