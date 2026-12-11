結論：任務20 E條件已成立；以Claude新提交`5235e88c02f0f0576cc5b366dd34287ec1b456c6`重新驗證四份補丁，**兩個全新獨立Git副本共8次實際套用全部完成，不需產生重做版補丁**。原補丁與原基準文件均未覆蓋；本報告額外記錄5235e88為已驗證套用基準。只證明Git上下文與換行可處理，沒有建置、程式測試、監聽、視窗或實機驗證。

|補丁（work/codex/下）|已提交canonical來源|autocrlf=false|autocrlf=true|
|---|---|---|---|
|pack11/fifo-gauge.patch|925374a|plain check 0，實際套用0|plain check 0，實際套用0|
|kill-binding/counter-policy.patch|925374a|plain 1，ignore-whitespace 0；同參數實套0，CRLF還原|plain 0，實套0；保留原工作CRLF|
|paths/relocatable-paths.patch|21fc5e6（A1 BOM修後）|plain check 0，實際套用0；兩PS BOM保留|plain check 0，實際套用0；兩PS BOM保留|
|paths/local-quest-data.patch|21fc5e6，需先套paths主補丁|plain check 0，實際套用0；有本機來源例外|plain check 0，實際套用0；同一例外|

四份原本是以a55dd3f製作；此次新基準5235e88已包含takeover01–03與Claude的四項審查修正。此輪沒有再套一次takeover，也沒有帶入尚未建議啟用的04能力草稿。clone固定HEAD為5235e88，不使用Claude dirty工作檔覆蓋來源。

最小證據：`rebase-manifest.json`列各canonical來源提交、SHA、新基準、相依與例外；`rebase-verification.json`列8次exit code、還原範圍、選定bytes/BOM及實際`git ls-files --eol`行。false組counter最後為：

```text
i/crlf  w/crlf  attr/  data/original-client/quests/kill-bindings.json
```

false組兩PS皆`i/lf w/lf`，true組皆`i/lf w/crlf`，兩組都含UTF-8 BOM。BOM修後paths補丁SHA仍為`5d4aa8e25f16421d0e785815bb2357a65f5c8fd24f7a18a04f65f9c2bfa145b3`。counter的plain失敗屬既有CRLF／canonical LF問題，不是5235內容衝突；依A2先檢查ignore-whitespace，成功才用同參數apply，再只把套用前已是純CRLF的目標檔還原。每個目標正規化前後logical-LF SHA與BOM相同，bareCR=0。

本機來源例外：`work/quest-data/common.py`在5235e88沒有Git blob，無法從新基準重建。先唯讀本機這支自有工具，連讀兩次確認沒有當下變動，再核對**原本允許的raw SHA256**：

```text
93bffda5d788d70146d7cf6a2f1e2f141a19f11b8be5f35803b6ca6da52f343e
```

兩組都完全相符，才把來源bytes複製到各自Codex驗證副本，接著套local-quest-data.patch；沒有複製到主目錄、沒有把該本機來源加入提交。這項通過是「5235e88＋同SHA本機工具＋paths主補丁」，不能說是只靠Git新基準即可還原。之後本機SHA改變就停止，不應忽略差異硬套。

可重現程序：以既有Python執行`python -B work/codex/apply-notes/rebase-verify.py rebase-replay-02`，使用新的rebase-*標籤；省略標籤會用時間戳。腳本從固定已提交來源git show取canonical LF bytes，建兩個全新local/shared sparse clone，禁用global/system config、hooks與fsmonitor，分別設定core.autocrlf=false/true。套用前追蹤／未追蹤狀態乾淨，依pack11→counter→paths→本機common順序走，每一步plain check，必要才ignore check，接著實套與EOL還原；最後從Git讀index／working EOL。它不建置、不執行任何被補丁修改的程式，不下載、不連外部伺服器、不簽出state或遊戲。

兩份驗證副本：`work/codex/apply-notes/rebase-5235-check-01-false`與`work/codex/apply-notes/rebase-5235-check-01-true`。clone、canonical fixture與詳細results均只留本機，不刪除、不提交。精選檔案見rebase-submission.json；未改根設定、shared index或work/codex/以外來源。root統一提交前可再次核manifest的canonical SHA；原補丁不用為了改基準文字重寫。

OPEN：套用後的建置、Quests／前端suite、量表校時與FIFO實機呈現、counter政策的實際任務行為及真正搬家啟動，均未在E執行。這些仍由Claude Code在適當時段驗證；八次apply成功不等於八次服務測試通過。
