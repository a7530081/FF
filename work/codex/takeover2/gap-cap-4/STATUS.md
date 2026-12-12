# gap-cap-4 第三波替代資料

**待確認**。缺少原線 REVIEW.md，第三波摘要第 80 行的修正內容截斷。此處只處理可重現的重疊與封閉檢查。保留 65749、65769、66154、66322、66422、66477、66540、69419 共八份關閉定義；所有 registrable、mergeable 均為 false。

### MEASURED-static

原線分組為 164 筆，索引除以 4 餘 3 取 41 筆，原先跳過 16 筆。原 patch、STATUS.md、register 皆有 25 份定義，和第三波摘要的 24 份有差異。共排除 17 份，逐筆比較見 verified.json 的 comparison，原始選取範圍保留在 register，實際輸出以 quests 為準。

|優先來源|此次不重複交付的 ID|
|---|---|
|gap-cap-1|65879、65915、65954、66055、66895|
|gap-cap-2|65620、65899、66274|
|gap-cap-3|66346|
|gap-data-3|65589、70127|
|gap-data-5|65682|
|gap-data-6|65798、65993、69398|
|gap-order-3|67255|
|playable.json|65660，已列入可玩表，v2 為 playable-untested|

65682 初次讀取 v2 時寫 gap-cap-4；本機 gap-data-5 已同時交定義及場景，依資料優先原則交由該線。最後複驗時 v2 已更新為 gap-data-5。65660 的 v2 definitionLane 仍是本線，但不取代既有可玩表。其餘八份逐筆核對 v2 封閉能力、原始 definitions-e25d 的非能力欄位和場景編號。替代版未帶入原建置器、檢查程式或任何機器路徑。

**INFERRED / OPEN**　保留資料推導的額外封閉條件，未提供能力實作。其他線缺少的能力標記列在 extraTokensForReview 供整合前查核，未改其他線。原審查缺項及實機皆待確認。

### 離線複驗

只替代原線補丁，勿和原版同套。從儲存庫根目錄執行

```powershell
py -3 -I -B -X utf8 work/codex/takeover2/gap-cap-4/verify.py
git apply --check --whitespace=error-all work/codex/takeover2/gap-cap-4/replacement.patch
```

以上兩項、SHA256SUMS 實檔比對及帶 `--sources` 的完整來源核對均已通過。預設只讀本目錄及專案已追蹤的定義與可玩表，核對固定的 verified.json 摘要、修補 SHA-256（UTF-8 LF）、目標與資料門檻。加 `--sources` 才需原線補丁、本機場景和 Git 忽略的 arr-quest-status-v2.json，會重算來源差異。加 `--write` 須原始比對結果相符，才重產同目錄三個產物。未執行原線程式、套用修補、建置或實機驗證。
