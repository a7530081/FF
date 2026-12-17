# 狩獵通緝令與討伐筆記

`OF_E27_HUNTS=1` 才註冊 `hunts-op`。主機透過 `HuntActivity.Attach` 接入，本機回覆為 `hunts-result`，附 `ctx`、`accepted`、`reason`。只有 `ActivityRouter.Observe` 會收到主機確認的擊殺。

## 已核對的資料

- `data/original-client/e27-open-hunting-log/hunting-log.json` 有九職業 450 頁和三軍團 90 個非空頁。依 `consumerPolicy` 保持唯讀。以 `log` 或 `company-log` 加 `page` 查當前職業基職或已驗證的初始軍團。回傳目標、候選區域及已領獎的來源任務。軍團頁對應與生成區域均屬推定，不解鎖、不計分、不發獎。
- `data/original-client/e27-sys-hunts/hunts-table.json` 內的訂單、目標和 267 個子列互相核對。一般目標 150 條有生成線索。100 條 FATE 缺參與證明，17 條每週目標缺生成點，均拒絕計分。
- `data/original-client/npcs/{128,132,130}.json` 分別提供告示板實例 4889754、4889750、4889667 及座標。距離暫沿用同專案互動範圍 8 公尺。

## 僅有受信任派單才可領取

`board` 要求 `instance` 與 `orderType`（每日 0、每週 4），`accept` 再附主機剛發的 `offer`，`status` 以 `orderType` 查進度。各次均重新核對角色、場景、`OF_E27_GC=1` 的 `CompanyActivityRules.VerifiedRank`、軍階至少 9、當前職業至少 50 級，以及所屬軍團已完成並領獎的 67099、67100 或 67101。缺資料即拒絕。

主機仍缺正式派單排程。僅接受內部 `Post(kind, order, starts, ends)` 提供互不重疊的有效期，不由玩家選單號或指定時刻。合成測試供應期別，正式未提供時拒絕領單。每種每期一張、到期停止計分均為保守推定。通緝令暫存於當次主機工作階段，未跨重啟保存。未接官方視窗、原生訊息、同盟徽章及任何結算。

## 離線驗收與待實機項目

專案根目錄執行 `pwsh -NoProfile -File work/codex/integration/hunts/Run-Checks.ps1`。使用專案內 SDK、本機套件、隔離輸出與合成角色。2026-12-17 建置零警告、零錯誤，55 項檢查通過，其中一項重播現有 `HuntBills.SelfCheck` 的 29 個斷言。涵蓋錯配資料、偽造請求、距離、跨角及過期回覆、每日與每週分離、時鐘回撥、死亡回條去重及無獎勵。

待可用權威派單及軍階後，由擁有者在本機客戶端核對一次告示板領單、一次一般目標死亡後畫面變化、重登及跨期狀態。討伐筆記另核對解鎖前後同一頁、一次擊殺及完成時經驗變化。本次未啟動客戶端、監聽或連線。
