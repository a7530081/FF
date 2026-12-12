# 多物件取得、交付與回報

MEASURED　基準 4e1d9456。從根目錄執行 `py -3 -B work/codex/expansion-handoff/job-collection-report/verify.py`。依 job-items-sweep 的 38 份修補順序，再加 [link.patch](link.patch)。兩個方法須同時啟用 enabled 與 linkCollection 才使用連結模式，預設關閉。交付時必須有同一次嘗試的收集紀錄及正確數量，核對成功後才清除。見 [verified.json](verified.json)。

|任務|取得到交付|合成排列|
|---|---|---:|
|67242|2001816 三件，UI8CH 轉 UI8BH。交付後訪談三人、對話、互動及回報|6|
|67599|2001876 四件，UI8BH。交付後物件事件、戰鬥、接觸與回報|24|
|68120|2002189 至 2002191 各一件，對應 UI8BH、UI8BL、UI8CH。再取得與交付 2002192 後回報|36|

1,428 項斷言，66 個獨立合成角色各完成一次。驗證交付前後重開、提前交付、錯誤嘗試、缺件、取消、重送及重複領獎。多物件部分由宿主一次提交整組結果，尚未保存逐點部分進度。

INFERRED　68120 的六種物品指派只測試整組數量守恆，沒有認定每個目標的掉落。戰鬥及事件由合成回執提供。

OPEN　正式 JobData 無法以 MCH 建角。測試用 GLA 並注入前置與等級，沿用原 QuestAccept 仍放行三個任務。這是已知職業缺口，未啟用 job-eligibility，不能當作職業資格通過。未測自然前置、實際背包、實機或主程式整合。
