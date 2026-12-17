# 金碟櫃台與主機重啟驗證

**更新**　[金碟交通與練習測試](../gold-activity/README.md)已在啟用正式地形時通過八條往返航線與兩個櫃台的唯讀查詢。下文記錄未啟用額外地形時的測試。65970 自然解鎖和原版視窗仍待核對。

**櫃台交易可在合成情境完成，正常進入金碟仍受阻。** 2026-12-17 共跑三批，每批通過 684 項檢查。每批有三個獨立程序、七次獲准寫入和 79 次拒絕。建置零警告、零錯誤。未啟動遊戲或監聽網路。

## 真實缺口

- [區域清單](../../../../data/territories/served-index.json)沒有 `w1eb`，本機也沒有對應的靜態地圖快取。測試在 130 區啟動，呼叫 [EnterTerritory](../../../../src/Reimagined.OriginalFront/Program.cs#L960) 嘗試進入 144，得到 `territory not served: 144`。摘要為 `zone144Registered=false`、`syntheticTown=true`。
- [測試專用情境](Check.cs#L19)先核實進區失敗，再為離線的櫃台規則單獨設定區域。位置經過原有 `pos` 處理。沒有替主線增設傳送、地圖、獎勵或解鎖途徑。未來主機已正式載入 144 時，測試會改用正式區域入口。
- 65970 [目前仍待核對順序](../../../../data/original-client/quests/e27-side-thanalan/65970.json)，66024 有[場景資料](../../../../data/story/scenes/66024.json)。未證明兩者可自然完成。合成樣本預先具備對應完成及領獎紀錄，另驗只有完成紀錄、只有兌換資格時的拒絕行為。
- [原版視窗接點](../../../original-client-run/e27_gold_saucer_front.py#L121)仍只記錄主機回覆。待地圖、進區、任務和視窗接通，桌面只需核對一趟兌換、開票、關窗重開與選線，確認票面和餘額。重送與錯誤狀態不用玩家重測。

## 重播流程

[既有單元測試](../saucer/README.md)分別核對擺位和錢包。這次走 [Bridge.Handle](../../../../src/Reimagined.OriginalFront/Program.cs#L1226) → [SaucerResult](../../../../src/Reimagined.OriginalFront/BridgeServices.cs) → [SaucerCounters](../../../../src/Reimagined.OriginalFront/SaucerCounters.cs) → [SaucerServiceHost](../../../../src/Reimagined.OriginalFront/SaucerServiceHost.cs) → [RunService](../../../../src/Reimagined.Runs/RunService.Saucer.cs)。[GoldSaucerHost](../../../../src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs)負責開關和舊訊息，實際錢包由角色持有。

| 程序 | 核對結果 |
| --- | --- |
| 購買 | 5,200 Gil 兌換 500 枚後剩 200 Gil，開一張票後剩 490 枚。原先一格可見，再揭一格。送出 `event-abort` 後持票與金額不變。沒有支援退款的 `mini.cancel`，此操作回覆 `unknown-op`。 |
| 續玩 | 新程序先查錢包，原票兩格與票號相同。再揭兩格，離櫃時拒絕結算。回到櫃台後選左上至右下線，按主機實際九格另算合計與基礎獎金，餘額只增加一次。 |
| 再登入 | 第三個程序核對票已清空、金額一致，舊版號和已結算票都不能再領獎。另用獨立角色驗證權限和狀態。 |

每筆有效寫入都再送一次原要求與一次新要求，兩者使用原本的錢包版號，均回覆 `stale-saucer-revision`。拒絕前後皆比對角色版號、錢包及可見牌面。各程序只使用新建的合成紀錄，對照檔只保存主機已回覆的票面與必要測試資料。未模擬斷電或網路封包。

[狀態檢查](Check.cs#L262)包含服務關閉、櫃台表無法載入、同座標錯區、錯櫃、水平與垂直越界、偽造位置或角色、載入中、死亡返回、騎乘、野外 140 區實際進入戰鬥，以及經由登記與確認進入 CFC 4。死亡返回是測試設定的過渡狀態，騎乘由合成角色提供，沒有假造任何戰果。

本機採用三維 4 公尺容差，4.01 公尺拒絕。兩處 NPC 的身分與擺位來自[區域 144 清單](../../../../data/original-client/npcs/144.json)。[官方金碟手冊](https://jp.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/)核對兌換後最多 500 枚，[官方微彩手冊](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/cactpot/)核對每張 10 枚、初始一格、再揭三格與八條可選線。4 公尺只是本機設定，台服實際互動距離、重置時刻與中斷處理仍待確認。

## 離線執行

在專案根目錄選用以下指令。`-Repeat 2` 會重跑兩批。舊參數 `-ServerV2` 僅供相容，使用同一套建置。測試沿用專案內的 SDK 和本機套件來源。

```powershell
& ./work/codex/integration/saucer-counter-flow/check.ps1
& ./work/codex/integration/saucer-counter-flow/check.ps1 -Repeat 2
```

[隔離編譯](SaucerCounterCheck.csproj)在新目錄連同主機原始碼編入測試專用的部分類別，保留原組件名稱以使用既有的內部介面，入口固定為 `SaucerCounterCheck.Main`。不執行產品的 `Program.Main` 或 `Serve`。建置、每批合成資料、三份階段日誌及 `summary.json` 皆在當次 `work/e27/suite/results/saucer-counter-<隨機值>/` 內。結果不部署。
