# 副本圖層與過濾鍵

**MEASURED-static** 73 場對上 73 份本機 LVB、75 個同區過濾鍵。41 個區域與其他區域共用場景。名稱含 BNPC 的 225 個 planmap 圖層，201 個的原始與解碼實例數都為零。另 24 個沒有直接列出戰鬥 NPC。**OPEN** 圖層實際啟用、子群組、戰鬥階段切換，以及敵人出現和死亡至勝利的來源。

|CFC|區域|本機共用場景的區域編號|同區鍵|R10 行|
|---|---|---|---|---|
|38|1110|560、702、1110|270416|107|
|90|437|437、448|112696|129|
|60|293|293、296、954、1046|92165|1309|
|676|837|837|210046、243498|374、375|
|783|952|952|256896、256897|550、551|

## 32 個舊實例的核對

[前一層](../duty-identity/STATUS.md)的 32 個候選都來自 R10 的 modules/enemies/data/spawn_candidates.jsonl.gz 第 9190–9221 行，標為 s1fa_2 的 LVD_BNPC_02，nonpop 為 1，均無台服實機證據。

- 台服 293 的 s1fa.lvb 在位移 240 有鍵 92165，planmap.lgb 的圖層 89848 名稱與鍵都吻合，但原始實例數為 0。區域 296 另有鍵 92166。
- 素材索引列出的六份同區 LGB 解碼實例及本機 Level 表均沒有這 32 個編號。另查六份原始 LGB 與一份 LVB，也未見這些編號的小端序 32 位元值。此範圍不涵蓋子資源或執行時才建立的實例。
- 保留 nonpop 原值。無法由此推定開場就能生成，也不能單靠舊圖層和相同名稱決定落點。未產生任何擺位檔。

## 73 場核對與重現

從專案執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-layout-filters/verify.py`，基準 7f24568。唯讀開啟素材索引，比對 R10 的 modules/world_server/data/scene_filters.jsonl.gz 與本機 205 筆過濾列的 SHA-256、位移、7 個原始值。只取 TerritoryType 相同的 75 筆，這些列的 CFC 欄都為 0。CFC 關聯另由[前次副本核對](../duty-return/STATUS.md)取得。

225 個目標圖層都以原生編號與名稱核對。原始數量和解碼後數量相符。170 層的鍵值與該區候選有交集，未據此推論包含或排除。其餘欄位值與來源列詳見 [verified.json](verified.json)。121 個實例含 77 個 EventRange、20 個 CollisionBox、8 個 SharedGroup、7 個 EventObject、7 個 EventNPC、1 個 PopRange、1 個 ClientPath。

隔離副本套用身分核對與 [filters.patch](filters.patch)，只新增 tools/duty-candidate-review 下的 filters.json 和 filter_keys.py。809 次合成檢查通過。查詢預設關閉，僅供核對鍵是否曾出現，不改圖層、場次或角色。676 與 783 必須保留兩個候選。下一步沿 88、1008 的 8 個 SharedGroup 核對子資源，仍無直接證據的保留 OPEN。
