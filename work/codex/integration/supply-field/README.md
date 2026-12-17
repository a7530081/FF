# 67121 征龍將軍的雕像　397 區限定試驗

**逐點入場 411 項、同場換點 638 項離線檢查均通過。** 兩輪共用主測項目，逐點模式另驗收收據過期，同場模式另計 241 次移動輸入、停止輸入及恢復視線。兩輪的 14 筆落地結果逐位元一致。

| 測試 | 結果與逐次證據 |
|---|---|
| 每點各自進場，首點另等重生 | [摘要](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-d45863f0aff347e2a52fe721d7a30212/summary.json) · [座標與碰撞](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-d45863f0aff347e2a52fe721d7a30212/placements.json) · [15 次死亡](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-d45863f0aff347e2a52fe721d7a30212/defeats.json) · [建置](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-d45863f0aff347e2a52fe721d7a30212/build.log) |
| 同場換點，依即時位置步行 | [摘要](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/summary.json) · [遮蔽繞路](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/approach-2039700493-0.json) · [15 次死亡](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/defeats.json) · [建置](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/build.log) |
| 來源及地形條件 | [18 項對照](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-d45863f0aff347e2a52fe721d7a30212/controls.json) · [測試程式](GuardChecks.cs#L21) |

## 主機介面與限制

[FieldWorld.Supply397.cs](../../../../src/Reimagined.Server/FieldWorld.Supply397.cs) 只處理野怪擺位及死亡身分。預設關閉，未加入任何任務發放、掉落、交件或獎勵規則。

- `FieldWorlds.ReviewedSupplyDataset(project)` 僅在 `OF_HW_SUPPLY_397=1` 且現有 397 檔案的完整 SHA-256、區域、群組及編號全數符合時回傳絕對路徑。主機還須明確傳入這份資料。對照組找不到深瞳。載入端會再檢查實際解析的同一批位元，避免選取後換檔。
- [載入器](../../../../src/Reimagined.Server/FieldWorld.OriginalSpawns.cs#L32) 只挑 `397.ambient.3471.4803`。565 個候選擺位中僅 14 個進入本試驗，保留原本的 6 單位漫遊。資料缺漏、編號重複、來源更名、區域或類型不符均拒絕。記憶體內移除第一處小塊地面後，其他 13 點仍可站立，整批輸出為 0。未改動快取。
- `FieldWorlds.SupplySite(instanceId)` 僅回答實例編號是否屬於這 14 點。對應角色與世界的 `TakeDefeats` 只可取件一次，再交 `FieldWorlds.IsConfirmedSupplyDeath(death)` 核對已通過整批驗證的原始生成物件及死亡身分。這項身分檢查本身不消耗事件。核發收據由下列獨立方法負責。
- [Places](../../../../src/Reimagined.Server/FieldWorld.cs#L127) 讀舊快取，明確提供新資料後 `Places(397,3471)` 仍為 false。應依 [實際載入的區域](../../../../src/Reimagined.Server/FieldWorld.cs#L484) 和死亡事件判斷。
- 在記憶體反向比對本次載入器的修改後，原檔摘要仍為 `F511D86F9927BB09F31331B14AF28F2E77B686FDC21C364ED63EECF402F2A1DF`。沙斯塔夏六犬條件及函式保持原樣，本次未執行其他區域的實戰。

## 資料與範圍

- [任務定義](../../../../data/original-client/quests/e28-xdef-hw-1/67121.json#L318) 第 2 段要求 3 份，對應 4803／3471 深瞳。第 24 行列前置 67120，職業類別 142，等級 50。第 648–699 行與 [場景資料](../../../../data/story/scenes/67121.json) 的 `hooks.getNpcTradeItemInfo` 支持 `UI8BH`、2001572 黯淡硬毛 × 3 及交給 1011241。這些只做資料核對。
- [397 區候選表](../../../../data/original-client/e27-xter-hw/spawns/397.json) 第 1 行的 `ambient[].groupKey=397.ambient.3471.4803` 有 40 筆觀測，聚成 14 點。位置是各群的代表觀測，實例編號是合成值。表頭明列 `runtime_ready=false`。巡邏、重生、索敵設定屬工程假設。
- 只讀專案內 `state/conversion-cache/territories/r2f1/` 的既有 `collision/collision.rcol` 與 `scene/markers.json`。隔離目錄內的副本經 SHA-256 核對。其他區域快取和既有角色存檔都未使用。原始地形總表的 [r2f1](../../../../data/territories/geometry-gate.json#L208) 仍為未執行，本次只測指定點。
- [Checks.cs](Checks.cs#L89) 使用原始區域索引、預設怪物表與真實服務端載入器。僅測試程序傳入候選檔，未變更正式目錄、啟動服務或遊戲，沒有新增遊戲素材。

## 每個位置的結果

[既有載入器](../../../../src/Reimagined.Server/FieldWorld.OriginalSpawns.cs#L104) 以輸入高度上方 1.5、下方 6 為範圍找地面。5 個原始高度已符合站立容差，另外 9 個需校正。14 個都保留原 X/Z，落地後均在搜尋圈 5856617 的 304 單位半徑內，沿 X/Z 正反向各移動 1 單位共 56 次都可站立。兩次獨立建置後的逐點紀錄完全一致。

| 合成實例 | 觀測筆數 | 原高度可站 | 主機高度減原高度 | 落地後距搜尋中心 |
|---:|---:|:---:|---:|---:|
| 2039700483 | 10 | 是 | -0.018 | 166.61 |
| 2039700484 | 7 | 否 | +0.127 | 33.91 |
| 2039700485 | 4 | 否 | -0.519 | 95.97 |
| 2039700486 | 3 | 是 | +0.039 | 135.59 |
| 2039700487 | 2 | 是 | +0.097 | 32.58 |
| 2039700488 | 2 | 否 | +0.362 | 109.33 |
| 2039700489 | 2 | 是 | -0.059 | 50.58 |
| 2039700490 | 2 | 否 | -0.573 | 53.06 |
| 2039700491 | 2 | 否 | -0.184 | 71.66 |
| 2039700492 | 2 | 否 | -0.226 | 100.22 |
| 2039700493 | 1 | 否 | +0.274 | 76.83 |
| 2039700494 | 1 | 否 | -1.074 | 79.55 |
| 2039700495 | 1 | 否 | -0.184 | 100.56 |
| 2039700496 | 1 | 是 | -0.095 | 25.63 |

## 擊殺與取件

[戰鬥檢查](Checks.cs#L176) 使用新建的 50 級咒術師、起始咒杖與三名隊友。以 `EnterAt` 或 `Relocate` 進入每一處附近的可站立地面，再經 `territory-engage` 和主機的時間推進交戰，沒有修改怪物血量或代送擊殺。

- 14 個不同位置各擊倒一次，2039700483 在同一場次重生後再擊倒一次。每輪的 [KillListener、KillEvents 與 RecentKills](../../../../src/Reimagined.Server/FieldWorld.cs#L1678) 逐次吻合，15 個死亡鍵均相異。重生令首點世代編號從 0 變成 1。
- [取件檢查](GuardChecks.cs#L92) 只在測試程序用反射呼叫既有內部方法，未改寫物件或替換組件。錯角色、錯世界、早於擊殺的時間點及重複取件均無結果。關閉開關、複製生成物件、改變實例、世代為負、區域、怪名編號或等級錯誤都無法通過死亡核對。
- 每次重打已死目標都收到 `invalid-living-target`。再推進 120 個時間刻度，擊殺數和經驗維持不變。每次職業經驗 +87，每輪共 1,305。
- [血量規則](../../../../src/Reimagined.Server/FieldMonsterHp.cs#L69) 將 6,679 的觀測值判為 2 倍等級基準，`original-front-monster-hp-v5` 實際給 5,180。未修改數值，兩者都不能證明台服當前血量。

## 一次性死亡收據

[FieldWorlds.TakeDefeats](../../../../src/Reimagined.Server/FieldWorld.Defeats.cs#L55) 成功取件後，只有符合條件的實際死亡事件帶有主機私有標記。可核對 [FieldWorld.ExpansionDeath.cs](../../../../src/Reimagined.Server/FieldWorld.ExpansionDeath.cs#L30)。角色及當前場次、死亡與生成物件參照、世代及身分必須相符。標記以弱參照連至場次及主機，一般死亡不配置額外的收據物件。

呼叫 `FieldWorlds.TryTakeExpansionDeath(characterId, death, out receipt)` 成功時回傳一個 32 位小寫十六進位 GUID，失敗一律回傳空字串。多份事件複本共用同一個原子消費狀態。重建同一對物件無法複製標記。請在任務端核實當前角色、前置、任務段落及目標後取得收據。此方法只保障同一死亡事件最多領取一次，任務進度寫入及跨重啟重試仍須由接收端處理。

- [逐點取件結果](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-d45863f0aff347e2a52fe721d7a30212/receipts.json) 及 [同場取件結果](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/receipts.json) 各有 15 筆真實戰鬥事件。每筆由 4 個執行緒同時取件，每輪共受理 15 次、拒絕 45 次。之後 15 次重放全部拒絕。測試只保留統計，不記下收據值。
- [收據反例](Receipts.cs) 每輪驗證錯角色、手工重建、偽造標記、沿用標記但替換死亡或生成物件、變更世代、已領收據重放。另確認獨立的 `DefeatWindow` 無法簽發收據。退場不算擊殺，前一刻度仍可取件，兩刻度前的事件已失效。原 `DefeatWindow` 區塊經反向比對無變更。
- 逐點模式在前述 15 筆之外另打 2 次，分別將未領事件留到下次重生，以及同角色重入同一區後再領，兩次都拒絕。額外兩場的經驗不計入上面的 1,305。
- 本套實戰限 397。401 僅接受 `quest.67128`、`qq67128.2.*` 與基底 4380、4381 或 4382 的任務敵人。此處未實戰驗證 401，也未啟動遊戲或正式主機。

## 2039700493 的視線遮蔽

[舊重播的現場紀錄](../../../e27/suite/results/supply-field-57cc4917e02b473da95ea3f2a96e6ab9/run-02914ef0a42847d5a5f2cb20d909eb9e/probe-2039700493-0.json) 顯示第 8,716 個時間刻度，深瞳已漫遊至高度 164.428，玩家在 167.351，直線距離 4.35。留在出生點附近攻擊時，31 次取樣全部被遮蔽，150 秒內深瞳維持 5,180 HP。

用同一個合成亂數種子重播，[即時位置](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/approach-2039700493-0.json) 可站立，地形圖正向 51 個節點、反向 47 個節點。測試角色依移動指令繞坡行走 22.61 單位後恢復視線，戰鬥再經 3,812 個時間刻度成功擊倒。[交戰取樣](../../../e27/suite/results/supply-field-015330bfa5b649ffb849a5cf5485dc6d/run-b1ef965857b74ead88f3fbb36a697f85/probe-2039700493-0.json) 14 次均可見。只修改測試的接近方式，主機保留原有漫遊與追擊。

## 重跑與未測項目

在專案根目錄使用獨立 PowerShell 程序。

```powershell
pwsh -NoProfile -File ./work/codex/integration/supply-field/Run-Checks.ps1
pwsh -NoProfile -File ./work/codex/integration/supply-field/Run-Checks.ps1 -Mode sweep
```

[執行腳本](Run-Checks.ps1) 使用專案附帶的 .NET 8 SDK，套件來源清空，不下載。每次輸出至 `work/e27/suite/results/supply-field-<GUID>/run-<GUID>/`。兩輪建置均零警告、零錯誤。SDK 另印出工作負載驗證提示，沒有安裝或更新元件。

各點之間以隔離場次或直接換位測試，沒有驗證全路線徒步可達。未測自然接取、掉落機率、任務道具入袋、任務進度、交件、任務獎勵或原版遊戲畫面。