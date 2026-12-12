# gap-data-3 第三波複查修訂

**六筆空名已補正。65888 對應 QB42 的入口仍 OPEN，整份定義隔離。** 本目錄 `gap-data-3.patch` 整份取代 `work/e27/lanes/gap-data-3/gap-data-3.patch`，只供獨立副本。七份定義、空登記清單、原檢查器修訂版共九個新增檔，全部維持關閉。未改原線與共用資料。

## 已核對

|任務及段落|BNpcBase|BNpcName 原生表列|補入 name|
|---|---|---|---|
|66039 第 1 段|187|901 棱柱礦爬蟲|3 筆|
|65589 第 4 段|3566|3179 第六大隊魔導先鋒|3 筆|

本機 TC EXH／EXD 的名稱欄與原補丁 `bnpcName` 一致。六筆是重複引用，不能推論為六個生成點。未改數量、生成或擊殺條件。八份來源定義共檢查 52 筆目標、171 筆有物件 ID 的互動、20 筆擊殺，合計 243 筆。43 筆互動原表無名稱，維持空值。另核對場景計畫和候選場景編號存在。原檢查器改為必填 `--exd`，同時核對新增綁定的 `name` 與 `bnpcName`。

## 隔離與 OPEN

- `data/original-client/quest-battles/index.json` 的 QB42 入口為第 4 段可可比格，信心為 structure。原補丁則推定第 5 段可可布奇 1002310。
- `data/story/scenes/65888.json` 的場景 15 步驟 7 確認 QUESTBATTLE0 為 42。IsAcceptEvent 步驟 8、9 支持第 5 段 ACTOR5 在 AL 小於 1 時可互動，仍不足以確認由該互動啟動場景 15。補丁排除 65888.json，候選另存 `QB42-OPEN.json`。實機需記第 4 段交件與第 5 段接觸時的對象、AL、場景及戰鬥提示。
- 65589 事件敵人生成與擊殺計數、66894 空場景對應、70127 QB5063 戰鬥內容仍待核實。65665 合併前尚須與 gap-order-4 對照。

## 重跑

在本目錄執行 `py -3 -B -X utf8 verify.py`，預設只核對來源、替代檔、SHA256SUMS 及 `git apply --check --no-index --whitespace=error-all`。以 LF 計算摘要；`--emit` 可在本目錄重製。靜態核對通過。未執行原線程式、套用、建置或實機。

補丁 SHA-256 為 `5c7261062db81124c274a58b2c96c6bd5c086084810a76f41bd5a54e5d0858b7`。
