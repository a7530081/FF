# 2.0 第二輪補缺口

**給下一場實機。** 先核對角色出生本職及交件前的職涯經驗。正常公式下，3 級至少已有 **110/300** 才能靠起始任務的 190 點升到 4 級。109/300 只到 299/300。未修改經驗公式。八職業場景與宿主接法見 [Lv1 清單](jobs/README.md)。所有新入口都預設關閉，未接前端、未註冊或實機測試。

依據 [Claude Code 的審查](../../../e26/review/codex-round2-review.md)及 [E26 計畫](../../../e26/plan)。[30 份合驗](combined.json)按 patches 順序在 6523c97 的獨立副本套入 25 份新版、1 份測試、2 份職業與 2 份站點提案，再跑套用後測試。正式任務清單、定義、副本索引、1040 和 1041 的檔案雜湊未變。合驗涵蓋編譯相容性，職業與站點行為分別由專項測試驗證。

|項目|結果|仍缺證據或實機觀察|
|---|---|---|
|1　25 份測試|已完成。[套用後測試](offline-tests.patch)及[兩組驗證](verified.json)涵蓋 17 份副本、結果規則、三份替代案、三層試驗與蒼天 94 件。合約投影和結果規則各 17 組通過，94 件與現有 playable 無 ID 重疊。|舊版只作隔離對照。死亡、離場、任務推進與獎品仍需現場驗收。|
|2　六份路徑|已改原 27、32、72、77、79、84 修補及重建、比對工具，統一從 scenes/lgb/ 起算。[六份雜湊](paths.json)每列先列移除數再列 SHA-256。17 份重新產生的內容在記憶體比對一致。|舊版 verified.json 保留歷史雜湊，當前值見新版。|
|3　順序|已修正 [apply-order.md](../apply-order.md)。原聯合驗證 132b596，單層試驗 333027d。12、13、14 各有修補，2、13、3 列預設關閉。|本次兩組重播基準 2e94889，非原始基準。|
|4　59、60、61|[OPEN，保留三個空序列](clear/README.md)。65899 只有關聯內容與兩個 NPC 目標，未找到單一區域的 5010000 通關結果。另驗三組正控制。|需要明確結果綁定或通關史門檻及當場前後段證據。合驗只放入未註冊資料，勿據此推進。|
|5　三份重做|[已拆開](bindings/README.md)。兩份現版提案只加觀察資料。程式未寫死泰坦，246、434 皆 OPEN。6、8、57 拒絕綁定，11 只在雙重確認下合成結算一次。|待 Claude Code 確認場內實體及死亡事件。[既有敵名證據一頁](enemy-evidence.md)不新增名稱推斷。|
|6　職業|[Lv1](jobs/verified.json) 八職業 768 項，136 次合成擊殺、16 次交件、8 次升級。[Lv5–15](jobs/advance/README.md) 33 件 4,273 項，28 件可通過交件前檢查。|65824、66090、65583、65884、65885 計數或生成證據不全，固定拒絕。5–15 級尚需宿主接入、實際發獎與技能解鎖。|
|7　兩站|[兩份獨立資料提案](stations/STATUS.md)共 41 項檢查。重現 66039 載入例外，修正三個擺位並測六種順序。65856 第三段新增場景 15 候選，不自動推進。|66039 表列 2、回呼 3。65856 第四段也指向 15。實機記錄擊倒後 AH、交付數及各段 NPC 與場景。|

## Claude Code 套用及驗證

以下均從儲存庫根目錄執行。要直接重驗整包，可執行 `py -3 -B -X utf8 work/codex/arr-base/round2-fixes/combined.py`。它只在暫存副本套用，使用既有本機 SDK，清空套件來源。要另比對修正前後兩組則執行同路徑的 `verify.py`，歷史版本只會進隔離副本。

手動套入時，使用 [verified.json 的 revised.patches](verified.json)，路徑以 work/codex 為起點。逐個 git apply --check 通過才套用。先套 17 份資料及 result-rule，再用 bindings 下的 modern-6、modern-8、final-binding，接著 k2、emote、event_npc、hw-300 定義。**不要套用 historical 的第 19–21 份**，也勿覆蓋現行 encounters。八人規則未變。套完新版 25 份後，再於獨立副本執行下列命令。

```powershell
git apply --check work/codex/arr-base/round2-fixes/offline-tests.patch
git apply work/codex/arr-base/round2-fixes/offline-tests.patch
py -3 -B -X utf8 tests/ArrRound2/check.py
```

若 SDK 不在既有位置，可在命令尾指定本機 dotnet.exe。測試先核對雜湊，若出現漂移應查明差異再重新驗證。合成索引、角色與檢查用替身都留在隔離副本。重跑專項可分別執行本目錄下的 clear/verify.py、jobs/verify.py、jobs/advance/advance.py、stations/verify.py。
