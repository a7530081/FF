# 金碟單人練習與活動前置檢查

**離線通過 113／113。** 三張桌各完成一局，380 個摸牌、棄牌及自摸動作逐一符合[原有重播](../../systems/gold-saucer/activities/mahjong/solo-hand/replay.json)。其他活動只能查詢入場條件。這批驗證使用合成角色，未啟動原版遊戲，沒有更動金碟幣、Gil 或獎勵紀錄。

## 接入條件

[主機](../../../../src/Reimagined.OriginalFront/BridgeServices.cs) 在 `OF_SAUCER=1` 和 `OF_SAUCER_GAMES=1` 同時啟用時載入[活動](../../../../src/Reimagined.OriginalFront/SaucerGamesActivity.cs)，預設關閉。[144 區擺位](../../../../data/original-client/npcs/144.json) 或 [388 區機台核對表](../../systems/gold-saucer/round25-challenge/verified.json) 缺失、重複、物件或位置不符時拒絕註冊。本機訊息使用 `type=saucer-games-op`、非負整數 `ctx` 和 `op`。回覆含 `type=saucer-games-result`、`ctx`、`op`、`accepted`、`reason` 及結果 `data`。

角色及位置取自當前主機。正式通關同時檢查場景與角色任務完成集合、角色領獎紀錄。未完成 65970、戰鬥中、騎乘、換區、死亡返回、副本中、持有未結微彩或機台場次時拒絕。牌桌與追加機台採本機 4 公尺容許距離。離桌、角色切換、斷線或閒置達 5 分鐘便放棄練習。距離及逾時屬本機設定。

| 操作 | 伺服器行為 |
|---|---|
| `status` | 查附近擺位及本角色練習進度，可取回本次操作票。 |
| `table.prepare`、`table.start` | 另需完成 68737。在 144 區傳入擺位 `placement`，依序為 7742737、7780979、7780980。先確認桌號 0、1、2，再持 `ticket` 開局。 |
| `table.discard`、`table.tsumo`、`table.leave` | 每步核對最新 `ticket`。棄牌另帶自己手上的 `tile`。操作後舊票作廢。只提供己方手牌、公開棄牌、剩餘張數與結果。牌號 0–135 限本機使用。 |
| `challenge.inspect` | 388 區依 `placement`、`difficulty` 0–2 檢查礦脈探索的 4／5／6 次，或孤樹無援的非常快／快／慢。未取得入場費與命中判定。 |
| `fashion.inspect`、`minions.inspect` | 已完成 68617 才檢視時尚的 11 個裝備部位。萌寵依實際收藏檢查至少三種。未取得每週配分或競技場的權威事件。 |
| `race.inspect`、`gate.inspect` | 競賽教學 481 與一般賽 `rank` 2–14 分流。定時活動按 `pool` 36–38 查候選。未取得參賽鳥、賽道與實際排程。 |

所有 `.inspect` 即使查詢成功也會回應 `playable=false` 及 `missing`，沒有開始、扣款或判分。既有[四種機台](../../../../src/Reimagined.Runs/RunService.SaucerArcade.cs)、微彩、卡牌、每週彩票和錢包維持原路徑。

## 可重跑驗證與缺口

在專案根目錄執行 `& .\work\codex\integration\saucer-games\check.ps1`。只用專案現有套件，輸出與合成資料放在本資料夾的 `.scratch/`。主機自測 109 項，獨立檢查再核對 4 項參考檔證據。含重送、兩筆同時出牌、錯人、未領獎、錯桌、假分數、失效票、斷線與無效欄位。

- [牌形](../../systems/gold-saucer/activities/mahjong/rules.patch)和[單局規則](../../systems/gold-saucer/activities/mahjong/solo-hand/rules.patch)支援門前自摸、四風子連打、荒牌平局。三桌固定案例分別在第 57 摸由玩家七對子自摸、第 63 摸由電腦第二席一般牌形自摸、第 70 摸後荒牌。電腦捨牌沿用同一估算，未支持鳴牌、榮和、立直、點數、桌別策略與多局結算。
- [65970](../../../../data/original-client/quests/e27-side-thanalan/65970.json) 第 12 行為 `HELD-ORDER`，[68737](../../../../data/original-client/quests/e27-side-thanalan/68737.json) 和 [68617](../../../../data/original-client/quests/e27-side-thanalan/68617.json) 第 12 行為 `BLOCKED`。正常任務解鎖、原版視窗及原生判定皆未驗，不使用測試旗標替角色補進度。
- **下次實機只需優先記一條**。待任務可自然完成且原版事件已接通，記錄 68737 交件、點初級桌、確認入座、首次摸打及離席。若卡住，保留同場的任務階段、桌擺位和最後事件即可。其他活動等權威判定來源接通再測。
