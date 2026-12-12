# 職業交談後的敵人紀錄

MEASURED　基準 803185b7。10 個階段的 IsAcceptEvent 與 IsAnnounce 同時檢查 NPC 的旗標 1、個別 ENEMY 位置和 UI8AL 上限。19 個 Type 9 位置與該站 NPC 同區，逐筆位置及基底編號見 verified.json。程式依序核對原生指令，沒有用文字推定敵人身分。

|任務|階段|所需不同位置數|
|---|---|---|
|67234|2、3、4|2、3、1|
|67244|5|3|
|67595|1|2|
|67948|2|1|
|68452|3|3|
|68733|1|1|
|68760|4|2|
|69269|2|1|

獨立副本合成重播 28 種排列，1,364 項檢查，1,140 組錯誤欄位拒絕。每站各自設定合成起點，缺一筆、重複位置、混用場次、生成與死亡實體不符、無歸屬或沒有宿主確認都不能推進。重開後同操作可取原回條，換操作不得再領進度。

INFERRED　ObserveJobGroup 預設停用。由可信宿主獨立提供當次接取、交談與整組結果。只在同一次操作收齊位置、實體、歸屬、計數及成功回執才前進一段。每位置一次是保守提案。沒有生成敵人、逐次存部分擊倒或實測實際派送。

OPEN　另 17 站兩支回呼都無對應階段比較，且目標槽 ConditionBool 為假。70385 第 7 段有同行條件。均列於 gaps，未開放。原 240 個無適用規則階段尚餘 144 站。

從根目錄用 py -3 -B 依次執行本目錄 verify.py、rollup.py。套用次序為 job-quests/job-quests.patch、job-interviews/contacts.patch、job-single-contact/single.patch、job-search-contact/search.patch、本目錄 groups.patch。
