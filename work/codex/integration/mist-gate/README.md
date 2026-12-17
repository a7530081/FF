# 海霧村的渡輪入口

**離線主機已驗通 129 → 339。** 角色未滿 50 級、持有 0 Gil，且在隔離測試中已完成 66750，搭船只換區一次。抵達座標為 (-64.066, 2.066, 93.610)。未完成 66750 時拒絕搭船。任務自然取得和實機互動仍待驗。

| 用途 | 已核對的限制 |
| --- | --- |
| 步行參觀 | 拉諾西亞低地 135 入口可步行進入。未完成 66750 也可進出，詳見[步行重播](../mist-landing/README.md)。[台服指南](https://www.ffxiv.com.tw/web/intro/guide/contentsguide/housing_land/)列入口 X33.4 Y19.2。 |
| 從下層甲板搭船 | 129 的雷雷納斯，NPC 1000868，放置編號 2470161，航線 131160。條件 25 要求已完成 66750、船資 0、無職業等級要求。此條件來自本機表。相同船夫的 131109 和 131111 各收 40 Gil，走各自的流程。 |
| 都市乙太之光網 | [官方 2.1 說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/03843d6bf7ba69adc37d7955ff7af43f3c43828a)列出住宅區傳送的解鎖任務。這次只驗渡輪和一般旅行無法直達 339。 |
| 個人購地 | [台服購地條件](https://www.ffxiv.com.tw/web/intro/guide/contentsguide/housing_land/)另有任一職業或特職 50 級以上、軍階及同世界持有條件。由 [EstateHost](../../../../src/Reimagined.OriginalFront/EstateHost.cs) 獨立判定。搭船不賦予購買權。 |

## 已接入的檢查

- `OF_HOUSING=1` 啟用。未選服務組態且未設定時預設關閉。現有 `OF_LOCAL_SERVICES=systems` 已包含此開關。
- [住宅前端](../../../original-client-run/e27_housing_front.py) 第 58、77 行先排除錯誤對象。[HousingHost.cs](../../../../src/Reimagined.OriginalFront/E27/HousingHost.cs) 第 73–122、125–162 行另驗既有五欄訊息、唯一船夫與航線、三維距離、狀態、任務、地圖與回程。8 公尺為既有主機互動上限。缺欄、夾帶位置或任務完成資訊、錯誤型別、重複鍵、不同船夫均拒絕。
- 主機沿用已載入的 `data/territories/npcs/s1t2.json`、`data/territories/travel-index.json`。離線 [front.py](front.py) 再獨立對照 `data/original-client/npcs/129.json` 和 `data/original-client/travel/warps.json`。資料表僅提供候選航線，目的地要由 [Territories.cs](../../../../src/Reimagined.Server/Territories.cs) 第 375 行成功登錄，且具備專屬落點 4664433 與兩條回 135 的出口。
- [Program.cs](../../../../src/Reimagined.OriginalFront/Program.cs) 第 1303、2611–2659 行提供主機即時狀態和專用抵達路徑。未更動共用主程式、一般旅程、其他住宅區或購地服務。

## 離線重跑

在專案根目錄執行。測試只呼叫隔離主機的 Handle 和 Tick，不啟動遊戲或監聽。兩次建置各 0 警告、0 錯誤，139 項斷言通過，已含 32 項住宅回歸檢查。

```powershell
& ./work/codex/integration/mist-gate/check.ps1
& ./work/codex/integration/mist-gate/check.ps1 -ServerV2
```

- 每次使用全新的 `work/e27/suite/results/mist-gate-<GUID>`。[BridgeReplay.cs](BridgeReplay.cs) 只複製指定靜態資料到隔離目錄，建立兩個臨時角色分別驗開關。暫停無關的任務、戰利品、一般旅行服務。測試專用程式僅對新建角色設定 66750 已完成及 0 Gil。
- 第 111–139 行覆蓋無任務、傳送直達、裸航線、錯目標、過遠、正常搭船、換區中重送、抵達後重送、金額與任務保存。測試不使用真實角色。成功後不會觸發房屋內部或土地交易。

## 仍待驗證

[官方任務資料](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/ea31dd080c0/)和本機 [66750](../../../../data/original-client/quests/e27-side-lanoscea/66750.json) 都標 5 級。後者第 7、20–24 行仍為空步驟、`closed`、`STEPS-NOT-TYPED`。本機 NPC 表有 135 的 1002579/3882427（接交任務）、1005529/4505904 與 339 的 1005881/4575561（後二者由任務控制）。`data/story/scenes/66750.json` 有場景 0 提供、1 接取、3 過場、6 獎勵及完成，仍缺各任務階段與互動的完整對應。

待任務接通後，實機一次核對接取、步行參觀、交付、船夫互動與落地。現有主機能拒絕欄位偽造，無法單靠五欄訊息證明使用者親自點擊。實機選項、住宅分區與房屋內部仍未驗證。
