# 八職獨立買裝、穿戴與報名

**八職已能在新版主機買裝、穿戴和重載，啟用 `thunder-check` 後都能進入 77。** 以 `v2-6b12dbec55250cb5` 的 [Bridge.Handle](../../../../src/Reimagined.OriginalFront/Program.cs#L1134) 處理 49 筆購物與 89 筆穿戴，裝等從 1 提升到 70 至 72。進入區域 374 時，場內有一名玩家、七名同伴與一個存活敵人。另八個裝等 1 的角色全遭拒。這次直接呼叫正式主機程式，全程未啟動遊戲、連網或監聽。預設設定仍未開放此入口。

## 第二包重驗

`v2-d0sw5_99` 的 `v2-03f1496dca856630` 重新建立八職角色，1,484 項檢查通過。結果在 `work/e27/suite/results/gear-purchase-927bfca029b946bc918e1042e1c361b1/summary.json`。逐項比對前包摘要只有 release 改變。八職逐人核對購物明細、金幣差額、重登裝等、卸裝拒絕、穿回後進場與離場。所有輸入資料均為本輪產生的隔離角色。沒有使用玩家存檔。

## 重跑方式

在 Codex 專案根目錄使用本機 PowerShell 7。直接驗目前主機時，建置會寫進這批測試結果的獨立子目錄。

```powershell
# 第二批
pwsh -NoProfile -NonInteractive -File work/codex/integration/gear-purchase/check.ps1 -Build v2-d0sw5_99 -Release v2-03f1496dca856630

# 第一批
pwsh -NoProfile -NonInteractive -File work/codex/integration/gear-purchase/check.ps1 -Build v2-hn1a59ea -Release v2-6b12dbec55250cb5

# 使用目前原始碼重新建置
pwsh -NoProfile -NonInteractive -File work/codex/integration/gear-purchase/check.ps1 -FromSource
```

這兩種跑法擇一。驗其他封裝時，同時更換 `-Build` 與 `-Release`，兩者必須對應。[腳本](check.ps1) 核對套件識別與已記錄的自測，兩種模式都記錄五個 DLL 的 SHA-256，執行各階段前再比對載入目錄中的檔案。只使用本機 SDK、套件來源及既有 Python。每次建立新的 `work/e27/suite/results/gear-purchase-<GUID>`，結果見 `summary.json` 與 `purchase.log`。腳本不接受存檔或舊場次路徑。

- [已有的七段重播](../arr-continuation/check-host.ps1)在新目錄從頭產生八個角色。使用測試程式的臨時副本，只將合成角色的擁有者名稱對齊 `Bridge.Owner`、輸出改到本批專用目錄。保留測試專用的起始等級、前置任務和部分模擬戰果。前置流程的 [5061 重試](../arr-continuation/finale-host/Program.cs#L723) 與 [追緝段落](../arr-continuation/dawn-host/Program.cs#L128) 會用規則層試驗裝。交易前另驗正式物品欄，裝等必為 1，所有欲購物品的持有量必為 0。每名角色須已有 70057 至 66984 共 36 站的領獎記錄。這項前置作業不能當成 70057 的正式戰鬥證據。
- [每職兩份獨立資料](Program.cs#L84)都出自這次剛生成的角色，同職控制組和交易組起始雜湊相同。逐職核對控制組遭裝等拒絕，且交易組不改變控制組。八個新來源在執行前後的雜湊一致。沒有讀取玩家資料或先前的測試角色。
- [商店與地形](Merchant.cs#L13)比對 [138 的角色配置](../../../../data/original-client/npcs/138.json) 與 [商店](../../../../data/original-client/items/shops.json)。以測試位置進入商人 1005180、配置 4255857 的兩公尺範圍。核對可站立地面、視線及實際主機所見座標。武器、劍術師盾牌購自 262343，五件防具購自 262344。五件飾品從已持有的任務選項裝備挑選。三個武器箱 31337、31691、31696 原樣保留。
- [正式交易](Merchant.cs#L101)以 `shop-op` 經 [QuestHost](../../../../src/Reimagined.OriginalFront/QuestHost.cs#L2895) 呼叫 [ShopBuy](../../../../src/Reimagined.Runs/RunService.Quests.cs#L1265)。逐筆驗扣款、單價、數量、物品與背包，購買本身不提升裝等。穿戴以 `inv-op` 走 [InventoryHost](../../../../src/Reimagined.OriginalFront/InventoryHost.cs#L66) 與 [InventoryOperate](../../../../src/Reimagined.Runs/RunService.Items.cs#L237)。重新計算 [平均裝等](../../../../src/Reimagined.Runs/ClientInventory.cs#L130)，核對原有物品及交易前後總量。沒有用直接授予裝備或金錢代替購買。
- [入口驗證](Trial.cs)呼叫[主機對應的設定解析器](../../../original-client-run/content_profiles.py#L532)，逐項核對 `thunder-check`。停用所有外來測試開關，未指定重播、發裝、加錢或解鎖。由 [Bridge](../../../../src/Reimagined.OriginalFront/Bridge.Thunder.cs) 載入 69421、場地與 [77 的兩次裝等檢查](../../../../src/Reimagined.OriginalFront/DutyHost.cs#L269)。指定任務與入口所需的實際地面座標，使用 `quest-op` 及 `duty-op` 接取任務、與三名 NPC 對話、到達 8361398、報名及出發。遠端交談、遠端抵達與提前報名須被拒絕。控制組和交易組互相隔離。

## 已驗收結果

每個角色 51 級，起始 87,049 Gil。八個購裝角色合計 696,392 Gil，支出 289,030 Gil，餘額 407,362 Gil。這組價格與 [原先盤點](../duty-77/README.md) 的試算一致，未比較最低花費。

| 職業 | 花費 Gil | 餘額 Gil | 裝等 | 卸耳環後裝等 | 初始 HP 上限 | 裝備後 HP 上限 |
|---|---:|---:|---:|---:|---:|---:|
| GLA | 46,071 | 40,978 | 72 | 62 | 1,833 | 4,345 |
| MRD | 39,476 | 47,573 | 72 | 62 | 1,903 | 4,399 |
| PGL | 33,156 | 53,893 | 70 | 61 | 1,354 | 3,140 |
| LNC | 39,838 | 47,211 | 70 | 61 | 1,551 | 3,233 |
| ARC | 34,526 | 52,523 | 71 | 62 | 1,284 | 3,092 |
| THM | 31,813 | 55,236 | 71 | 62 | 1,284 | 3,013 |
| CNJ | 31,745 | 55,304 | 70 | 61 | 1,284 | 2,990 |
| ACN | 32,405 | 54,644 | 70 | 61 | 1,284 | 2,876 |

進入副本前從 152 的觸發範圍中心找可站立地面。8361398 的中心比地面高約 3.92 公尺。由 [FieldTerritory.Stand](../../../../src/Reimagined.Server/FieldWorld.cs#L111) 算得地點約 `(198.366, -31.531, -221.861)`，[觸發範圍](../../../../src/Reimagined.Runs/RunService.QuestRange.cs#L186)允許水平 13、高低差 4。逐職核對退場回覆與實際站位，兩者均須距出發地小於 0.05 公尺。

這批核對 1,484 項條件。八職逐一測試數量為零、顯示商品與索引不符、來源道具過期三種錯誤，全部遭拒，逐欄比對背包和金額沒有改變。[重建整個 Bridge](Merchant.cs#L193) 後再次取得同角色、裝備、物品、金額與 HP 上限。已報名時移除先前任務取得的耳環，八職出發時都被拒絕，隊列仍在。裝回原耳環後即能進入原先報名的場次。八人編制都須符合 2 坦、2 補、4 輸出。放棄後回到 152，追加的出發請求全部被拒絕。重讀仍在第 5 段，同伴已解隊，沒有誤發獎勵或通關紀錄。

### 實際收到的操作回覆

[依照實際回覆計數](Program.cs#L42)記在 `summary.json` 的 `transactions`。合計 290 次接受與 120 次預期拒絕。登入、讀取背包及定位未納入計數。

| 操作 | 接受 | 拒絕 | 拒絕條件 |
|---|---:|---:|---|
| 商店買裝 | 49 | 16 | 8 次數量為零、8 次品項不符 |
| 購裝後初次穿戴 | 89 | 8 | 8 次來源品項過期 |
| 報名後取下與重新穿戴耳環 | 16 | 0 | — |
| 69421 任務 | 80 | 32 | 16 次不在 NPC 附近、16 次未抵達事件範圍 |
| 讀取副本清單 | 32 | 0 | — |
| 報名 | 8 | 40 | 32 次尚未解鎖、8 次裝等 1 |
| 出發 | 8 | 24 | 8 次裝等降至 61 或 62、16 次無有效報名 |
| 放棄並退場 | 8 | 0 | — |

## 版本與範圍

- 正式套件驗收批次為 `42263918c5ff4aa48192cdcbd69a64bc`，套件清單記載主機自測 1,536/1,536。另以原始碼 `source-408f85dd474fce98` 跑過相同角色結果，批次 `4ced67dcdb4a42b4aa78f92c99ec6f79`。舊版 `v2-74f916c76ef1ab9f` 的報名測試只經獨立的 `DutyHost`，當時野外能力計算仍封頂 50。這版要求八職在 138 的 [CurrentStats](../../../../src/Reimagined.OriginalFront/Program.cs#L3961) 都按 51 級計算，並使用正式 `Bridge` 進出副本。
- 138 的商店與 152 的接任務地點由測試定位，並未驗證交通路線。進入 374 使用實際報名回覆。此項只驗裝備、入場與放棄。實際客戶端商店介面、搜尋器畫面、戰鬥判勝和回場交件另驗。
