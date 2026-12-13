# 兩個用物階段的可觀測條件

MEASURED　ccac7b84，從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-item-observation/verify.py`。讀本機 Quest 與原始腳本，解析 IsEventItemUsable 和 GetEventItems，不執行腳本。[verified.json](verified.json) 記錄來源雜湊、目標、旗標與指令位置。預設關閉的 [observation.patch](observation.patch) 只供檢查，LF SHA-256 f040d503127450228718166fd101be146a6ff46994848201be5f6a6b789e153b。獨立副本 126 項，沒有寫入任務進度。

|任務段|使用物品|取得物品|下一段顯示欄位|
|---|---|---|---|
|69611／2|2003077 UI8CH|2003078 UI8CL|2003077 UI8BH、2003078 UI8BL|
|70393／3|2003559 UI8DL|2003502 UI8DH|2003501 UI8BH、2003502 UI8BL|

69611 有 3 個物件、1 個敵人擺放。70393 有 5 個物件、11 個敵人擺放。物件走 GetBaseId 與未設旗標，敵人走 GetLayoutId。動態物件是否實際存在未驗證。測試用合成編號區分兩種欄位，不能作為擺放證據。

INFERRED　同段只觀察取得物品數量的正向變化，使用成功不自動發物品、不推進段落。跨段不可直接沿用前段欄位。

OPEN　仍需同一角色及實例的使用目標、前後旗標、取得事件、數量與實際轉段紀錄。70393 第 4 段 UI8BH 代表另一物品，不能推定第 3 段消耗數量。未驗實機。
