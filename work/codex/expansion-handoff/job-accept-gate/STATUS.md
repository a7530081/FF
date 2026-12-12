# 153 個新職任務的接取檢查

MEASURED　基準 906346d2。在根目錄執行 `py -3 -B work/codex/expansion-handoff/job-accept-gate/verify.py`。先依 job-items-sweep 順序，再依序加 job-collection-report/link.patch、job-eligibility/eligibility.patch、class-job-identity/identity.patch 與 [accept.patch](accept.patch)。只供獨立副本。驗證副本的 MockPrereqs 不進修補。

- 從本機 Quest、ClassJob、ClassJobCategory 重新計算 153 個任務的准入。對照原 RunService.QuestAccept 與初始化時明示 EnforceReviewedJobAcceptance=true 的結果。預設關閉，只涵蓋列出的 153 個任務。
- 合成 GLA 角色滿足等級與前置時，關閉可接 153 個，啟用可接 15 個、拒絕 138 個，包括 67242、67599、68120。低一級、錯誤發放者、同一操作重送及重新開檔後的任務數共納入 [1,836 項斷言](verified.json)。
- 啟用時依當事角色的已解鎖職業、正式目錄及原生分類判斷，不接收外部指定的職業編號。未改原職業資料，沒有寫入主樹程式。

OPEN　MCH、DRK、RDM 都缺正式 JobData 所需的完整職業紀錄或技能組。因此上一份 66 條流程是關閉此限制下的合成測試。尚未證明三職正向接取、實機、其他入口或前端提示。未套用至主程式。
