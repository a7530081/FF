# 單次張望與等待

MEASURED　基準 d23047c4。接在 job-lookout/look.patch 後試套 [single.patch](single.patch)。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-single-look/verify.py` 再以同路徑執行 rollup.py。未登記，預設關閉。

|任務段|物件|區域|Type 45|下一段|
|---|---:|---:|---:|---:|
|68801 第 6 段|2010302|155|7956071|255|
|69604 第 2 段|2011759|478|8907274|3|
|70389 第 1 段|2014381|132|10842088|2|

[核對資料](verified.json) 依待辦、物件、監聽列及 IsTodoChecked、GetTodoArgs 核對 UI8AL。68801 的 7956072 僅為 Type 51，IsTargetingPossible 在第 6 段回傳真。

INFERRED　單段在宿主確認派發、計數與成功時推進，不留下連續張望的首段憑據。重播含原兩條連續路線，合計五路 183 項檢查、133 次拒絕、七段物件互動。69604 重開後另以既有照顧規則從 3 推進至 4。原 240 段中餘 34。

OPEN　68757 第 1 段閱讀，GetEventItems 的第 1、2 段分別在指令 14–15、25–26 讀 ITEM0（2002579）與 UI8BH。尚缺閱讀前後數量與發放時機，不改物品，不納入修補。其他三段未驗實機派發、距離及動畫。
