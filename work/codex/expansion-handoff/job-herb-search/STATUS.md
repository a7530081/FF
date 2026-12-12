# 70387 尖槍瀑布搜尋

MEASURED　基準 fa4d6848。接在 job-range-objects/combined.patch 後試套 [herbs.patch](herbs.patch)，預設關閉。根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-herb-search/verify.py` 與同目錄的 rollup.py。

[本機核對](verified.json) 第 6 段槽 25–27 依序為 2013573、2013574、2013575，配置 10208572–74。後兩個共用標記 10208589。IsAcceptEvent 第 233、254、275 指令起分別查三個物件，旗標為 1、2、3。總數 UI8AH 門檻為 3。GetEventItems 中 2003478 的數量從第 6 段 UI8CH 改讀第 7 段 UI8BH。

INFERRED　槽 28 另有配置 10208575。場景 38 只查歸屬與提示，無法證明由哪個物件觸發。提案只接受宿主另證第三物件與同次遭遇有關、結果歸屬正確且物品數量增加一件的情形。每次成功都需獨立物品證據。僅記進度，未發放物品。

MEASURED　由第 6 段夾具重播六種次序，378 項檢查、300 次負例計數。含缺遭遇、錯次、誤歸屬、重複、重開及第 7 段對話。原 240 段缺規則階段剩 1。

OPEN　第三物件與敵人關聯、每次所得、旗標實際寫入及場景派發未實測。不可只依位置或敵人死亡推進。
