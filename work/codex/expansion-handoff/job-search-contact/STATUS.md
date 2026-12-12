# 職業任務搜尋範圍與實體

MEASURED　555e91cb 獨立副本。17 個定義欠缺直接位置的階段均核到待辦 Type 51 範圍、同區同圖的唯一 Type 8 目標，以及區域圖層的目標編號、位置列與檔案偏移。verified.json 中 identity 依序為任務、階段、槽、NPC、區域、實例、範圍，horizontal 為實例和範圍中心的水平距離。沒有將 Radius 當作可互動距離。

14 站的搜尋、會合、交談條件通過 392 項檢查，包含 266 組錯誤欄位。交換範圍與實例、僅抵達範圍或缺少成功觀察均不推進。每筆從指定階段開始，重開後核對下一段與拒絕重複採計。餘 154 站尚缺規則。

INFERRED　ObserveJobSearch 由宿主獨立核對當次目標、啟用狀態、搜尋成功、事件派送與結束。Found 不是距離判斷。未自動註冊。OPEN　67557 第 2、7 段的宣傳和邀請、68119 第 4 段的救助缺少各自的效果結果，保留圖層證據待核。全部未實機。

依序套用 job-quests/job-quests.patch、job-interviews/contacts.patch、job-single-contact/single.patch 及本目錄 search.patch。從根目錄以 py -3 -B 執行本目錄 verify.py、rollup.py。
