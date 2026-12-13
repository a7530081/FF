# 第二波水晶擺放補證

MEASURED　基準 12be57b8。重驗 wave2、wave2-entry、cities 通過。以 INTEGRATION-MANIFEST 第 816–817 行選定的 FINAL 為來源，未重套舊修補。68 筆中原有 45 筆擺放，在剩餘 23 筆用台服 Aetheryte、Level、TerritoryType、LVB 連出的 LGB 補到 11 筆。每筆均為 Type 12，物件欄等於水晶 ID，圖層 mode 1 唯一指向本區域。

|區域|水晶|實例|圖層|
|---|---|---|---|
|180|16|4142059|89589|
|250|55|4265666|92508|
|144|62|5673555|111632|
|144|63–68|5673548–5673553|111635|
|388|69、89|5673542、6099365|111661|

每筆的檔案、位移與座標見 [placement.patch](placement.patch)。只用 Level 表按類型、物件與區域連接會漏掉其中 10 筆。另核 23 筆合計 32 個 Level 引用，全部為 Type 40，與水晶本體分開。INFERRED　可作到達位置線索。

OPEN　31、32、38–40、45、46、54、88、93–95 的 Invisible 為真，指定區域的 planmap、planner、planevent、planlive 中未對出本體。未推定其他圖層或啟用條件。11 筆也沒有證明可交談、共鳴、傳送或解鎖。僅新增預設關閉的證據檔，未登記。

根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/wave2-map/verify.py`。重算後核對 [LF SHA-256](SHA256SUMS) 與 git apply --check --whitespace=error-all。未套用。
