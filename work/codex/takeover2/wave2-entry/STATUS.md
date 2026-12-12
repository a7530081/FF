# 第二波入會任務與工具證據

MEASURED　基準 70ecea5d。從專案根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/wave2-entry/verify.py`。讀三份 FINAL/doh-*.patch 的定義、data/story/scenes 同號檔與台服 Quest、ClassJob、Item。以本機欄位型別和偏移核對 R10 schema。重建內容與 [evidence.patch](evidence.patch) 逐字比對並通過 git apply --check --whitespace=error-all。LF SHA-256 為 f21605b2fe96d1cdb149f7779b3a86348835b17c10646c1ceae0b43b84c94c83。只新增審查資料，預設關閉，不含登記及解鎖。

|前置 → 後續|接洽者|首件獎勵 → ClassJobUse|完成所需場景及條件|
|---|---:|---|---|
|65725 → 66070|1002283|2442 風化縫針 → 13 WVR|1，ret#8 成立並取得 ret#15|
|65728 → 66133|1002282|2519 風化十字鎬 → 16 MIN|1，ret#10 成立並取得 ret#17|
|66670 → 66643|1000859|2571 風化釣竿 → 18 FSH|2，ret#7 成立並取得 ret#18|

MEASURED　六筆 ClassJobUnlock、ClassJobRequired 與三筆反向 UnlockQuest 都為 0。三個前置場景只有詢問，漁師指向 BLACKSMITH，保留原文。三件主手均 1 件。INFERRED　工具可佐證職業歸屬。OPEN　仍缺前置完成寫入、換職條件及實機取消後狀態。維持六件不登記。

[整合計畫](../../../e27/lanes/INTEGRATION-MANIFEST.md) 第 399、426、452、487、816、832 行選合併版，894、1040 選 Codex，854 選原線，1478–1479 改由 wire-shops 和 wire-teleport。先前 11 件不重套。第二波舊驗證器重跑通過，選版不代表已整合。
