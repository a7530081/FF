結論：已掃描 925374a 的全部 12 份 Codex 修補，3 份碰到 Git index 的 CRLF 檔，已在4個全新獨立本機 sparse clone，按正確前置套用共10次並還原換行。**core.autocrlf=false 會重現「plain失敗、--ignore-whitespace通過、套後混合換行」；true 時本次 plain 便通過且 Git 保持純 CRLF。**兩種設定都實測，不能一概說一定要加 ignore。全為 MEASURED-static，未建置、未跑遊戲／服務／程式測試。

來源與邊界：主工作目錄保持 Claude 的 dirty 修改與索引不動。補丁由 `git show 925374a:<path>` 直接取得 bytes，assert CR數=0，沒有用實體工作目錄可能含CR的patch做驗證。基準檔由local `git clone --local --shared --no-checkout`後精確sparse checkout取得；只共用唯讀Git objects，沒有網路fetch／下載，沒有git worktree或改共用metadata。每個副本套用前追蹤檔status乾淨；禁用global/system config/hooks/fsmonitor並明設core.autocrlf及safecrlf，排除隱含環境差異。

|補丁（均work/codex/下）|基準|前置|基準Git blob CRLF路徑|
|---|---|---|---|
|data-inventory/gitignore.patch|f5eac3c|無|無（新檔或LF）|
|data-upload/gitignore.patch|7f70045|無|無（新檔或LF）|
|event-enemy/event-enemy-wiring.patch|d48e4a4|無|無（新檔或LF）|
|kill-binding/counter-policy.patch|a55dd3f|無|data/original-client/quests/kill-bindings.json|
|pack11/effect-result-draft.patch|a55dd3f|無|無（新檔或LF）|
|pack11/fifo-gauge.patch|a55dd3f|無|無（新檔或LF）|
|paths/local-quest-data.patch|a55dd3f|relocatable-paths.patch|無（新檔或LF）|
|paths/relocatable-paths.patch|a55dd3f|無|無（新檔或LF）|
|takeover/patches/01-offline-01.patch|2311627|無|無（新檔或LF）|
|takeover/patches/02-cutscene.patch|2311627|01-offline-01.patch|data/original-client/quests/data-ready-e25d.json<br>data/original-client/quests/playable-before-after-e25d.json<br>data/original-client/quests/playable.json|
|takeover/patches/03-event-enemy.patch|2311627|01-offline-01.patch、02-cutscene.patch|無（新檔或LF）|
|takeover/patches/04-event-enemy-capability.patch|2311627|01-offline-01.patch、02-cutscene.patch、03-event-enemy.patch|data/original-client/quests/data-ready-e25d.json<br>data/original-client/quests/playable-before-after-e25d.json<br>data/original-client/quests/playable.json|

此表是 **Git blob/index** 換行，與工作副本不同：core.autocrlf=true可使i/lf的Python/C#檔在磁碟呈w/crlf；不能把「目前磁碟有CRLF」等同「儲存庫blob存CRLF」。完整55個既有target的SHA、BOM與計數見 eol-inventory.json。paths的舊925374a補丁另有A1 BOM問題，由同伴修正與驗證；它不在本輪3份index-CRLF組內，A2沒有改它或其產生器。

實走結果（core.autocrlf=false）：

|補丁|plain check|ignore check|套後 data 的 CRLF＋bareLF|統一後|備註|
|---|---:|---:|---|---|---|
|counter-policy|1|0|kill-bindings：15068＋20|15088＋0|只有此data檔需CRLF還原|
|takeover02|1|0|data-ready：3161＋95；before-after：578＋24；playable：47425＋9316|3256＋0；602＋0；56741＋0|先套01，playable187|
|takeover04草稿|1|0|data-ready：789＋4；before-after：601＋36；playable：56565＋18085|793＋0；637＋0；74650＋0|先套01→02→03，playable222|

01與03本身的plain check均0；沒有直接在裸基準強套03/04。02後187、03後仍187、04後222只由JSON計數，不是執行遊戲驗證。04仍有三個一般quest-placed生成缺口（65584、65917、65629），本輪只確認套用/EOL，不推薦全域啟用。

core.autocrlf=true對照：counter與takeover01–04的plain check全部0，套後data已是純CRLF；正規化仍做冪等確認。每次正規化前後的logical-LF SHA一致，BOM不變，bareCR=0。false組最後均由git ls-files --eol讀到 `i/crlf  w/crlf  attr/`，例：

```text
i/crlf  w/crlf  attr/  data/original-client/quests/kill-bindings.json
i/crlf  w/crlf  attr/  data/original-client/quests/data-ready-e25d.json
i/crlf  w/crlf  attr/  data/original-client/quests/playable-before-after-e25d.json
i/crlf  w/crlf  attr/  data/original-client/quests/playable.json
```

最小結構化結果：verification.json列4個乾淨副本、10次套用、各步plain/ignore exit、依賴、data混合前後計數及實際ls-files--eol行。較詳細逐檔結果留在本機ignored的 *-results.json；clone/canonical亦不提交。

可重現小腳本（需要現有venv Python與本機Git，不安裝東西）：

```powershell
& work/codex/apply-notes/apply-counter-crlf.ps1
& work/codex/apply-notes/apply-takeover02-crlf.ps1
& work/codex/apply-notes/apply-takeover04-draft-crlf.ps1
```

三支皆只在 apply-notes/clones/<新label> 操作，沒有主目錄套用模式；可傳 `-AutoCrlf true` 做對照，預設false重現需ignore的環境。每次GUID新label，不刪舊資料；明確label若已存在便停止，不覆蓋。這些wrapper先scan取得canonical補丁，然後依賴順序：git apply --check；失敗才檢查 --ignore-whitespace；同參數實際apply；只把套用前已是純CRLF的受影響檔以bytes還原成CRLF，保留BOM；最後git ls-files --eol與logical內容雜湊核對。新檔不硬套舊換行；ls-files只列已追蹤檔，另以bytes核對新檔。

亦可直接以現有python `-B work/codex/apply-notes/apply-eol.py counter --label <新的簡單名稱> --autocrlf false`；case也可takeover02／takeover04。重跑會再次從固定Git show取LF，不能拿工作目錄實體patch替代。三份PowerShell已Parser檢查0錯誤，Python已AST檢查。完整行為核心是apply-eol.py，所有寫入限apply-notes。

.gitattributes建議：保留 work/codex/.gitattributes 的 *.patch text eol=lf；補丁作為交換文字應維持canonical LF。若日後要統一 data/original-client/quests/*.json 的儲存／工作副本政策，可由擁有者另開變更選擇 `text eol=crlf` 並審閱renormalize所造成的index內容變動；這會改Git blob政策，應與目前Claude功能修改分開處理。本輪不改任何根目錄設定／.gitattributes，也不執行renormalize。

限制：乾淨歷史基準成功不表示Claude正在修改的主目錄可以直接套用；任務20 E仍待Claude把01–03提交後再以新提交重新核對。沒有讀state／存檔／原安裝、沒有監聽連接埠或桌面視窗；本報告不能當作服務或原版客戶端相容性證據。

A1後續：root已提交／推送21fc5e6；修正後paths canonical patch SHA256=5d4aa8e25f16421d0e785815bb2357a65f5c8fd24f7a18a04f65f9c2bfa145b3，A1以乾淨a55副本套用並確認run_e1/e3保留BOM。A2的12份掃描仍固定925374a，CRLF碰觸集合不變；沒有拿A1 dirty實體檔替代驗證。

小腳本入口另實走：apply-counter-crlf.ps1於新wrapper-counter-check副本成功，plain1／ignore0，data最後i/crlf w/crlf（wrapper-smoke.json）；不只做Parser檢查。直接呼叫apply-eol.py時，canonical()也會從Git show自行建立缺的ignored fixture，既有fixture則逐bytes核對。
