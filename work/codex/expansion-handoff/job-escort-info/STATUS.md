# 70385 同行與情報

MEASURED　基準 59c876ea。在 job-listener-contacts/listeners.patch 之後試套 [escort.patch](escort.patch)。根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-escort-info/verify.py` 和同目錄的 rollup.py。未登記，預設關閉。

|段落|監聽列與目標|區域 130 配置|核對|
|---|---|---|---|
|6|16，1046345 克蘇夸|10208150|同行起點，AcceptBool 開啟|
|7|17，1004332|4191868|只見 QST_ENPC_TEST，與標記 10208290 水平相距 7.875|
|8|19，1001288|2360570|QST_ENPC_013，與標記 10208291 水平相距 11.192|

[資料與雜湊](verified.json) 的第 7、8 段目標依 IsAcceptEvent、IsAnnounce 及 IsQualified 核對。後者指令 33、50 開始的分支對 ACTOR8、ACTOR9 檢查 EFFECT0。兩列有 ItemBool，未據此推定消耗物品。原定義的 targetEnpc 只列同行者，不能單靠該欄給情報進度。距離僅供位置比對。

INFERRED　宿主須確認當下配置有效、同次同行與成功交談。第 6 段只要求計數成功，後兩段另需第一旗標變更。以合成效果 777 重播 6 → 7 → 8 → 255，每段重開，108 項檢查、87 次拒絕，排除同行者、其他物件、失效配置及錯次效果。255 仍待回報。原 240 個缺規則階段剩 15，僅反映條件式規則覆蓋。

OPEN　未證實第 7 段 TEST 配置會在正式環境啟用，不自動生成。EFFECT0 實際編號、同行移動、正式場景派發及整段實機待驗。
