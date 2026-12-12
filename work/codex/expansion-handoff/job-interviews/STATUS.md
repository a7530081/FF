# 十二條職業鏈的交談進度

MEASURED　基準 013cc687，獨立副本。依序套用 [職業定義](../job-quests/job-quests.patch) 和本目錄 contacts.patch。後者完整取代 [蒼天起始交談](../../hw-base/job-start-contacts/STATUS.md) 的同名修補，兩份擇一。未註冊。RunService.ObserveJobInterview 預設停用。

|覆蓋範圍|結果|
|---|---|
|蒼天起始流程回歸|13 條由前置完成至發放獎勵的合成路線，52 筆物品回條|
|單站測試|19 站含前述三站，101 種順序，297 次交談。每次重開確認進度與計數|
|合計|3,832 項檢查，其中 2,077 組針對錯誤欄位的拒絕案例|
|原 240 站無適用規則|19 站有條件式規則，餘 221 站。以 [stage-delta.json](stage-delta.json) 疊加原 catalog.json，不改原表|

每個目標對照 IsAcceptEvent、IsAnnounce、Quest 監聽槽與唯一 Level 實例。verified.json 的 targets 依序記錄槽、NPC、區域、實例、旗標位次、計數欄、上限、提示與受理指令位置。共用 UI8AL 的站按已接觸人數計算。分欄站依對應目標各自寫 UI8BL、UI8AL、UI8BH。接取批次及 NPC 合併存入該段 Credited，不新增客戶端變數。

INFERRED　只在宿主獨立核實當次互動、場景派送及結果後接受正規化觀察。單站測試從指定階段初始化，除三個起始任務外未驗整條任務。只驗服務進度，未證實原版顯示或職業切換。

OPEN　67552 第 3 段有兩項待辦。67560 第 7 段和 70310 第 3、4 段的人數與數量不一致。68099 第 1 段的 1000184 缺唯一位置。未將提示順序當成任選或必選條件。

根目錄依次以 py -3 -B 執行本目錄 verify.py 和 rollup.py。
