結論：任務20 A1完成。修後canonical LF補丁在Git追蹤的乾淨`a55dd3f`副本可嚴格apply-check並實際套用；run_e1.ps1與run_e3.ps1的UTF-8 BOM都保留。未套用主目錄，未暫存或提交，未執行遊戲、服務、目標腳本或測試套件。

|項目|MEASURED-static結果|
|---|---|
|基準|a55dd3f59114adab7bce6e92b7b5fc5f2add43f7|
|舊canonical補丁|從925374a:work/codex/paths/relocatable-paths.patch以git show讀出，CR=0、LF=412|
|舊版重現|完整apply-check退出1，run_e1.ps1第1行上下文對不上；排除它的其餘16檔退出0|
|唯一補丁差異|run_e1第一個context行補回EF BB BF；其餘補丁內容逐byte相同|
|修後canonical SHA256|`5d4aa8e25f16421d0e785815bb2357a65f5c8fd24f7a18a04f65f9c2bfa145b3`|
|實際套用|嚴格git apply --check退出0，接著git apply退出0；未用--ignore-whitespace|
|BOM|run_e1原／套後檔頭均efbbbf706172；run_e3均efbbbf232053|
|換行|兩PS基準blob均LF，乾淨副本套後git ls-files --eol均i/lf w/lf；A1不是CRLF data修復|
|語法|套後兩PS用內建Parser解析，0錯誤；12個core Python檔AST解析通過|

上一輪的refresh-paths.py以utf-8-sig解碼所有Git來源，連before副本也去掉BOM，造成它的apply-check不能代表真正Git簽出。此次修補這個來源處理：**只有.ps1改用utf-8解碼，保留原BOM；其他來源仍沿用utf-8-sig**。run_e3的hunk沒有碰第1行，Git實際套用本來就應保留BOM；現在也由乾淨副本確認，不只看產生器的proposed檔。

patch-base.json的source_hashes_lf_utf8語意已明列：PS是正規化LF的UTF-8，**包含原BOM**，所以兩PS hash與上一輪不同；其他來源政策不變。新增source_hash_policy說明，不改基準提交、不改提案路徑集合。補丁的17檔範圍沒有擴大，local-quest-data.patch也沒有內容變更。

驗證副本為`work/codex/apply-notes/bom-verification-02`。以本機`git clone --local --shared --no-checkout`建立，sparse checkout只取17檔補丁既有的15個來源檔；core.autocrlf=false保證簽出byte與Git blob相同，逐檔比對後才驗證。沒有簽出state、遊戲或大素材。clone HEAD始終為a55dd3f；主目錄work/codex/以外的工作檔與共用index均沒有由A1改動。

為避免使用實體CRLF工作補丁而假通過，候選先透過私有clone的獨立GIT_INDEX_FILE、write-tree、commit-tree形成未發佈候選提交，再用**git show該commit:path**讀出canonical LF bytes才實際套用。候選commit `d0d96a7f5b90f17dd4308a39d5099ee9eeb6f4a2`與blob `9f5211a8f23af20d10fee270e87bfdecb0728d7f`只留在該私有clone，沒有推送或改主repo ref。正式提交後root應再以git show正式commit:path核對SHA256與上表相同。

重現：使用既有Python執行`python -B work/codex/apply-notes/bom-verify.py bom-replay-03`。必須取新的bom-*標籤，腳本不覆蓋或刪除舊副本；省略標籤則使用時間戳。它只clone本機固定提交、讀Git來源、git apply及Parser/AST，輸出bom-results.json。bom-parse.ps1只供驗證器取內建Parser命令內容，驗證器以PowerShell -Command呼叫ParseFile，不執行被解析的run_e1／run_e3。

第一次bom-verification-01的apply已成功，但用-File跑Parser小腳本被系統Restricted execution policy擋住；沒有修改policy，也沒有使用Bypass。第二個全新副本改用允許的命令列內建Parser解析後完成，結果列於bom-results.json。兩個副本都保留本機不上傳，未刪檔。

建議：A1不需要改.gitattributes；保留正確BOM上下文即可。*.patch canonical LF及碰到原始CRLF data的套用／正規化由A2分別處理，不能以A1的PS LF結果概括。主資料夾仍有Claude併行修改，固定基準通過不代表現在可直接套用；此輪不啟動實機，原版用戶端行為仍OPEN。
