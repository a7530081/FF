# 第 3–5 包的主樹接線提案

基準 5a6fe5bfa3b03eeb9dd22ef345793f3b2f073138。只套 pack-345.patch 一次。它已包含 work/codex/systems/handoff/default-off 下 shops、teleport、mounts 三份原提案的規則及測試。請勿疊套原始版本或另一版三包。

| 宿主開關（僅精確值 1） | 入口 | 開啟後與仍待確認事項 |
|---|---|---|
| OF_SHOP_BUYBACK_VALIDATE | E27ShopsWire.Guard → QuestHost → RunService.ShopBuyback | 過濾無效商店。未證明已綁定當下對話中的店號，未驗特殊兌換。OF_E27_SHOPS_PROBE 只供觀察。 |
| OF_E27_TELEPORT | TeleportWire.Before → TravelHost → RunService.Aethernet | 先保留既有拒絕回覆，再覆蓋直接呼叫。來源取宿主區域，為 0 時規則改查已記錄城鎮，仍未知則拒絕非 0 來源。 |
| OF_E27_MOUNTS_MINIONS | E27MountsMinionsHost.Wrap → TravelHost → RunService.Water | 移除游泳前逐人 Alight，改由成功的游泳操作同時解除乘客及獨騎並回報，保留既有下馬回覆。寵物沿用 OF_STORE，未改。 |

開關無值時保留原操作與指紋。測試覆蓋直接請求帶相反布林值，宿主仍以環境設定為準。整合後改開關請重建宿主，避免啟動時的 E27 物件與當次讀值不一致。

## 已核對

- 獨立 LF 副本依序對 3、4、5 各執行 git apply --check --whitespace=error-all 與 git apply --whitespace=error-all。3 的原始偏移為 8、34 行，4 無偏移，5 在 4 之後偏移 4、5 行。未使用忽略空白選項。
- 加上接線後輸出合併提案，獨立副本檢查 git diff --check、基準索引正向、已套用副本反向。主樹唯讀檢查命令為 git apply --check --whitespace=error-all work/codex/takeover3/pack-travel/pack-345.patch。
- 僅於獨立目錄編譯，NuGet 來源清空，Travel.Checks 32/32、Quests.Checks 57/57。另以本機測試宿主連結 QuestHost、TravelHost 和對應 E27 類別，依序執行 TeleportWire.SelfCheck、E27ShopsChecks.Run、E27MountsMinionsChecks.Run，共 36/36（SelfCheck 以失敗列表空白計一項）。僅使用測試新建角色。
- 整合後請以既有套件重跑 Reimagined.Travel.Checks、Reimagined.Quests.Checks 和 Reimagined.OriginalFront 自測，後者已補入 TeleportWire.SelfCheck。整體 OriginalFront 建置、實際遊戲及三項實機驗收仍待主程序確認。
