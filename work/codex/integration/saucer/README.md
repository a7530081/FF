# 金碟遊樂園服務接入

**離線已通過，原版視窗尚未接通。** 2026-12-17 用專案內建 .NET 8.0.428 重建，零警告、零錯誤。五批全新角色分別通過 148／148 項新舊檢查，每批重抽票面。沒有使用現有存檔、啟動遊戲或監聽連接埠。

在專案根目錄執行 `& .\work\codex\integration\saucer\check.ps1 -Repeat 5`。只引用 Runs、金碟宿主和自測，將編譯結果、暫存和合成角色分開放在本資料夾的 `.scratch/`。驗證涵蓋兩筆同時兌換只扣一次、錯人、偽造參數、越界、扣款不足、重開、重送、八條微彩線、每日額度、跨日續玩及四種機台八個擺位的 28 種結算。

## 可用的服務介面

[Program.cs](../../../../src/Reimagined.OriginalFront/Program.cs) 只在啟用 `OF_SAUCER=1` 時轉交 [SaucerServiceHost](../../../../src/Reimagined.OriginalFront/SaucerServiceHost.cs)。訊息共用 `type=saucer-op`、`op`、整數 `ctx`。除了查詢，表內操作都要附上次回覆的 `revision`。角色、擁有者、區域和時鐘取自主機。餘額由 [RunService.Saucer](../../../../src/Reimagined.Runs/RunService.Saucer.cs) 存在角色的 `ClientSaucer`，避免變成可販售的背包物品。

| op | 額外參數 | 結果 |
|---|---|---|
| `mgp-sync` | 無 | 查詢餘額、Gil、當日張數、解鎖狀態及未完成的票。可在其他區域查詢。 |
| `mgp.exchange` | `quantity` | 區域 144，已完成 65970。每枚扣 10 Gil，兌換後最多 500 枚，不能反兌。 |
| `mini.open` | 無 | 另需完成 66024。扣 10 枚，每日三張，每次限一張進行中。 |
| `mini.reveal` | `id`、`cell` 0–8 | 左上起逐列。初始一格，另揭三格，未開格只存 0。 |
| `mini.settle` | `id`、`line` 0–7 | 0–2 為橫列，3–5 為直欄，6 為左上至右下，7 為右上至左下。回傳完整九格、`total` 和 `payout`。 |

回覆 `type=saucer-result`、`ctx`、`op`、`accepted`、`reason`。成功另有 `item=29`、`balance`、`gil`、`revision`、`persisted`、`usedToday`、`unlocked`、`miniUnlocked`、`id`、`cells`，機台進行中另有 `activeMachine`。若收到 `stale-saucer-revision` 或 `saucer-persistence-unconfirmed`，先重新同步，勿以新版號自動重買。原本的 `triad-talk` 只記錄挑戰，`weekly.matches` 只比對尾數，兩者都不發獎。

[機台服務](../../../../src/Reimagined.Runs/RunService.SaucerArcade.cs) 僅供可信的遊戲宿主呼叫。確認距離、入場意願與當次費用後，`SaucerArcadeStart` 核對區域、機台、物件及擺位並保留場次。權威判分後，`SaucerArcadeClose` 核對原始場次、版號和結果等級。取消不退費，未定價的結果保留場次。前端無法自報費用、分數或要求加幣。測試的 3 枚入場費是合成樣本。實際報價和判分來源尚未接通，不能從視窗付費開始遊戲。

## 依據與待驗證

- 台服[機台及兌換資料](../../systems/gold-saucer/round25-event/STATUS.md)記載 4 種機台、8 個擺位、獎勵及兌換規則。[微彩資料](../../systems/gold-saucer/spec.md)記載選格與結算。解鎖條件採用[前往遊樂園](../../../../data/story/scenes/65970.json)和[驚喜！仙人微彩](../../../../data/story/scenes/66024.json)的任務編號。測試只對合成角色設置完成紀錄，自然接取與完成仍須另外接通。
- 每張 10 枚、每日三張及 15:00 UTC 重置依[國際版官方手冊](https://na.finalfantasyxiv.com/lodestone/playguide/contentsguide/goldsaucer/cactpot/)。合計 6–24 的基礎獎金經[微彩計算器](https://cycleapple.github.io/cactpot-helper/)與[獎金表](https://www.thewordfinder.com/cactpot-solver/)交叉核對。台服時刻、活動加成及實際亂數分布未驗證。採均勻不放回抽取，進行中的票可跨日保留。[物品表](../../../../data/original-client/items/items.json)第 43 行的 9,999,999 暫作餘額上限，買票或入場前預留最高獎金空間。
- **先完成離線接線。** [既有前端第 13、121 行](../../../original-client-run/e27_gold_saucer_front.py)記載目前只做記錄。金碟幣的顯示欄位、NPC 互動距離、操作視窗與機台判分須先有接點，再安排桌面測試。
- **桌面合併驗收。** 正常完成解鎖後核對兌換前後的 Gil 與金碟幣顯示，刮一張票並重開視窗確認票面，再選線核對結算和餘額。機台在可信判分接入後，分別確認畫面報價、取消後餘額及每類結果的獎勵提示。錯人、重試與跨日邊界已可離線驗證，無須請玩家重複操作。
