# 任務 24 全鏈交接

重播命令為 py -3 -B -X utf8 work/codex/arr-base/round2-handoff/apply.py --base origin/main。預設建立並清理專屬本地 Git 副本；加 --keep 可保留已套用且通過檢查的副本。依賴本機已安裝的 Python、專案既有 .NET SDK、歷史驗證輸入與先前 Codex 交付物。套用至全新的主線若失敗，先查第一個不符的修補和其目標路徑。

|順序|修補檔（相對於 work/codex）|依賴與用途|
|---|---|---|
|1|[cfc-6.patch](../../arr-base/round2-duties/cfc-6/cfc-6.patch)|逐場候選資料及原生結果條件|
|2|[cfc-8.patch](../../arr-base/round2-duties/cfc-8/cfc-8.patch)|逐場候選資料及原生結果條件|
|3|[cfc-57.patch](../../arr-base/round2-duties/cfc-57/cfc-57.patch)|逐場候選資料及原生結果條件|
|4|[cfc-11.patch](../../arr-base/round2-duties/cfc-11/cfc-11.patch)|逐場候選資料及原生結果條件|
|5|[cfc-58.patch](../../arr-base/round2-duties/cfc-58/cfc-58.patch)|逐場候選資料及原生結果條件|
|6|[cfc-15.patch](../../arr-base/round2-duties/cfc-15/cfc-15.patch)|逐場候選資料及原生結果條件|
|7|[cfc-16.patch](../../arr-base/round2-duties/cfc-16/cfc-16.patch)|逐場候選資料及原生結果條件|
|8|[cfc-830.patch](../../arr-base/round2-duties/cfc-830/cfc-830.patch)|逐場候選資料及原生結果條件|
|9|[cfc-27.patch](../../arr-base/round2-duties/cfc-27/cfc-27.patch)|逐場候選資料及原生結果條件|
|10|[cfc-32.patch](../../arr-base/round2-duties/cfc-32/cfc-32.patch)|逐場候選資料及原生結果條件|
|11|[cfc-72.patch](../../arr-base/round2-duties/cfc-72/cfc-72.patch)|逐場候選資料及原生結果條件|
|12|[cfc-77.patch](../../arr-base/round2-duties/cfc-77/cfc-77.patch)|逐場候選資料及原生結果條件|
|13|[cfc-79.patch](../../arr-base/round2-duties/cfc-79/cfc-79.patch)|逐場候選資料及原生結果條件|
|14|[cfc-59.patch](../../arr-base/round2-duties/cfc-59/cfc-59.patch)|逐場候選資料及原生結果條件|
|15|[cfc-60.patch](../../arr-base/round2-duties/cfc-60/cfc-60.patch)|逐場候選資料及原生結果條件|
|16|[cfc-61.patch](../../arr-base/round2-duties/cfc-61/cfc-61.patch)|逐場候選資料及原生結果條件|
|17|[cfc-84.patch](../../arr-base/round2-duties/cfc-84/cfc-84.patch)|逐場候選資料及原生結果條件|
|18|[result-rule.patch](../../arr-base/round2-duties/result-rule/result-rule.patch)|17份結果條件|
|19|[modern-binding.patch](../../arr-base/round2-duties/cfc-6/modern-binding/modern-binding.patch)|對應場次資料及舊版區域配置|
|20|[cfc8-modern-binding.patch](../../arr-base/round2-duties/cfc-8/modern-binding/cfc8-modern-binding.patch)|對應場次資料及舊版區域配置|
|21|[final-binding.patch](../../arr-base/round2-duties/final-binding/final-binding.patch)|前20項、可信任死亡事件|
|22|[k2.patch](../../arr-base/round2-trials/k2.patch)|預設關閉的逐列規則|
|23|[emote.patch](../../arr-base/round2-trials/emote.patch)|預設關閉的逐列規則|
|24|[event_npc.patch](../../arr-base/round2-trials/event_npc.patch)|預設關閉的逐列規則|
|25|[01-definitions.patch](../../hw-base/01-definitions/01-definitions.patch)|94站蒼天提案清單|

## Claude Code 介接點

**副本註冊**  
依實際區域載入碰撞與敵人清單，把區域及生成實體交給 DutyFinalBindings.CanRegister。場地未載入、首領缺失或擺位重複時拒絕。17 場目前均不加入正式索引；57 的地形缺口需先複驗。

**死亡實體**  
宿主從當次權威場地的死亡物件取得 Name、Base、穩定擺位編號與該物件的 DutySession。以 CreditDeath 核對場次與三個欄位。相同姓名可能分屬多個敵人，八人場按原規則處理。

**勝利與離場**  
只接受當次場次由 Entered 變成 Cleared 的結果，讓 DutyQuestResults 按區域、原生目標與現行階段推進一次。死亡、離場與重試各驗一次；返回位置沿用本場開始時記錄。八人場的同名多階段仍須實機確認。

**12–14 與蒼天**  
K2、emote、event_npc 保持逐列關閉；宿主掛接前需量同一對象、任務階段與正反例。蒼天 94 筆只載入提案目錄，可承接與流程分派待主端驗收。

**重播資料**  
fixture.json 提供四組首領與任務階段。17 份完整原生結算條件嵌於前 17 個修補，重播時逐步載入。臨時索引獨立於正式資料，測試不會授予正式註冊。每層雜湊與測試輸出見 verified.json；本包只有離線證據。
