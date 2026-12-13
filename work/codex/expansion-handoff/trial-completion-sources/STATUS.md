# 三件第二場的終局資料來源

MEASURED　基準 c4939197。從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/trial-completion-sources/verify.py`。本機表讀取前核對 R10 欄型與位移。[逐列資料](verified.json)含 101 筆 CFC、16 個場景物件與 3 組任務對照。

以台服 ContentType 4「討伐殲滅戰」為母體，101 筆 CFC 都能雙向對上 InstanceContent。101 筆的 ContentTodo、BNpcBaseBoss 均為 0。95 筆為成員類型 3、實例類型 4，5 筆為 2、4，另 1042 為 3、17。若只按實例類型 4 篩選會漏 1042。

|任務|首場 CFC 與 ContentTodo|第二場 CFC 與內容|階段／監聽槽|ContentDirectorManagedSG|
|---|---|---|---|---|
|69179|659／4|666／20064|5／26|0|
|70495|827／77|984／20095|4／14|164 共 5 筆|
|70840|1027／96|1030／20100|4／22|202 共 11 筆|

回查區域 1202、1270 的 LVB 列出之 LGB。兩組的 Unknown0 共 16 筆各有唯一 Type 6 物件，位移和圖層見 managed。無法由這些物件推出同名敵人的生成與死亡。原本候選見[漆黑](../../shb-base/69179-boundary/STATUS.md)、[黃金](../../dt-base/dual-duty-boundary/STATUS.md)。

INFERRED　這兩個零值是整類資料的共通現象。繼續以首場 ContentTodo 套第二場不會補到終局條件。OPEN　仍需同一場次經宿主核實的終局事件、勝利結果與派送順序。若依賴死亡還要形態與個體對應。69179 要確認直接交件，另兩件要分別觀察第 5 段返區 1185、1274。三件均保留末段，沒有新增通關規則或調整八人條件。
