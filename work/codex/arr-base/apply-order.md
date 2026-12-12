# 修補套用與重驗

第 11 層已在開場區提交 04f6a82 後重新驗證。原始套用順序如下；以 c7c326c 為基準時直接驗證已納入的層。見 [獨立重播紀錄](round2-alignment/verified.json)。

|次序|修補或盤點|原驗證基準|套用／檢查|主線狀態|
|---|---|---|---|---|
|前置|takeover 01–03|5235e88 已納入原主線|從包含提交的主線開始|已在 c7c326c|
|1|05-attune-align|d86be35|prepare.py；Quests、event_flow|已在 c7c326c|
|2|06-scene-order|8faef36|同上；65643 保持 OPEN|已在 c7c326c|
|3|07-quest-battle|47afe28|同上；quest_battle_result|已在 c7c326c|
|4|08-eobj|c62ae17|同上；event_flow|已在 c7c326c|
|5|07b-catalog-sync|c62ae17|同上；核對 E25d 重建|已在 c7c326c|
|6|09-event-enemy|605a2ad|同上；Quests、scene_flow|已在 c7c326c|
|7|10-kill-binding|186bee6|同上；重新產生定義及封鎖清單|已在 c7c326c|
|8|10b-placement-sync|186bee6|同上；七組原生配置|已在 c7c326c|
|9|11-instance-duty|4e6d583|同上；Duty、Quests、duty_flow；注意 OriginalFront/Program.cs 死亡處理|已在 c7c326c|
|10|10c-legacy-names|27f4109|同上；verify-scope.py、verify-stack.py|已在 c7c326c|
|11|07c-entry-supplement|c3050c6|prepare.py；verify-native.py、verify-generation.py、verify-suites.py|已在 c7c326c|
|11b|07d-e25d-prompts|e3ce9ac 全鏈重播|在 07c 後用 catalog-sync/apply-07d.py；四個入口清空、518 筆定義核對|已在 c7c326c|
|12–14|K2、emote、event-npc|各層 verification.json|維持能力關閉；audit.py、12 的 verify-open.py 與原生分支工具|未套用；此基準只有三份 OPEN 盤點，尚無正式修補。|

四組 JobSim 的實跑檔和 SHA-256 見 10c。之後只重驗既有檔案雜湊的層，驗證紀錄內會載明。套用修補、規則測試通過與原版實機須分別記錄。

B2 在 07d 後以 quest-battle-coverage/apply-07e.py 套用 07e-battle-results.patch，以 matrix.json 的 103 組配對核對勝敗。規則探針及原版前端狀態機重跑方式見該層 report.md。 已在 c7c326c。

B3 在 07e 後用 15-duty-coverage/apply-15.py 套用 15-duty-coverage.patch。使用該目錄 verify.py 隔離跑 Duty、Quests 與地形，清單內 17 個 candidates 供實機交叉比對。 已在 c7c326c。

B4 在 15 後套 16-eobj-placement.patch（quest-objects/apply-16.py）；verify-stack.py 從 bdf94f5 新副本實際重播全鏈並跑 Quests 與 event_flow。 已在 c7c326c。

B5 是核對資料，無新增修補。執行 event-enemy-coverage/verify.py，核對事件基底與原生 Level 後再由實機確認重生。

B6 只交證據，scene-coverage/index-scenes.py 逐互動分級；check-observations.py 檢查實機記錄能否定位唯一項目。

B7 不新增正式修補。以 data-coverage/verify.py 比對 63 個資料缺口；三個無定義的階段保留給原生回報驗收。

B8 是逐任務核對，jobs-other/audit.py 驗證 223 個非主線任務的前置、入門、轉職與其他解鎖。

## 任務 24 候選層

17 個副本以 333027d 獨立重播。各層未套入正式服務；先執行 round2-duties/apply.py <獨立副本> <CFC>，對照同目錄的 result.json 與 live-checklist.md。結算只接受有實例與階段依據的事件。

* round2-duties/cfc-6/cfc-6.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-8/cfc-8.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-57/cfc-57.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-11/cfc-11.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-58/cfc-58.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-15/cfc-15.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-16/cfc-16.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-830/cfc-830.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-27/cfc-27.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-32/cfc-32.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-72/cfc-72.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-77/cfc-77.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-79/cfc-79.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-59/cfc-59.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-60/cfc-60.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-61/cfc-61.patch — 未套用，尾王死亡或正式完成事件待驗。
* round2-duties/cfc-84/cfc-84.patch — 未套用，尾王死亡或正式完成事件待驗。

第 12–14 層的單欄規則未套用。基準 333027d，使用 round2-trials/verify.py 分層驗證。以下欄位控制離線規則，正式入口仍待整合。

* round2-trials/k2.patch
* round2-trials/emote.patch
* round2-trials/event_npc.patch

round2-duties/result-rule/result-rule.patch — 未套用。候選結算規則限可信的當場完成結果，與任務步序及副本資料一起重播；正式來源與離場仍待驗。
round2-duties/final-binding/final-binding.patch — 未套用。先套 11、57 場次資料及 result-rule，再以 final-binding/verify.py 驗證。宿主需從同一場的死亡物件取得身分；只收到名稱時維持關閉。
round2-duties/cfc-6/modern-binding/modern-binding.patch — 未套用。先套 CFC 6 候選層，再核對校正後的場內實例與結算來源。
round2-duties/cfc-8/modern-binding/cfc8-modern-binding.patch — 未套用。先套 CFC8 資料，再套本層；共用 final-binding 現含 6、8、11、57，測試涵蓋兩個同名錯誤實例。
