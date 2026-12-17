# 第二版主機

可查閱[整合結果與重驗](../integration/README.md)和[核對摘要](../integration/verification.json)。建置程式只會放入新版候選。外部輸入與原測試報告亦須核對，既有啟動路徑不會自動切換。

在遊戲目錄的 codex 根目錄執行。預設只做本機建置與無監聽測試。加上 --publish 才會將通過檢查的版本放到相鄰的 server/releases。套件目錄名稱取自內容雜湊，不覆寫既有版本。

```powershell
work/original-client-study/venv/Scripts/python.exe -B work/codex/server-v2/build.py --publish
```

一般建置與候選封裝都編譯 [同一份 BatchWriter](../../../src/Reimagined.OriginalFront/BatchWriter.cs)，不再依賴 `ServerV2` 編譯屬性。部分舊測試仍接受相容參數，代表相同程式碼。每批在鎖內取出訊息，釋放鎖後重用字元與 UTF-8 緩衝區，保留原本的順序和行尾。[基準測試](bench/Program.cs)在記憶體核對位元組，再以 Stream.Null 量各批次的中位數。結果不含網路、客戶端渲染或完整遊戲迴圈。

[日常入口](../../../Play-Original.ps1)會重建正式來源，先檢查設定，再將相同選項交給兩端。關閉時先停前端，給規則端最多十秒處理斷線與寫完進度。逾時或異常退出會顯示警告。未驗證實際遊戲關閉過程。下方版本、計時與提案為歷史紀錄，最新數字以[整合驗收](../integration/README.md)為準。

建置會從空目錄編譯，核對五個執行用 DLL、兩個描述檔與本機 .NET 8 和 ASP.NET Core 8 執行環境。Domain 是另外建置的獨立專案。待發布目錄本身需通過至少 384 項主機自測。詳細輸出在 work/e27/suite/v2-*/。舊版發布清單只列主機檔與 SHA-256。新版另記錄外部依賴的相對路徑和 SHA-256。套件不含角色存檔、認證資料或遊戲客戶端。

## 2026-12-17 副本血量候選

`v2-afbf00230b27c36f` 已放入相鄰的 `server/releases`，未啟動。建置輸出 `work/e27/suite/v2-neq7cu7z`。輸出位元組比對通過，主機自測 425/425，獨立複驗 7 個套件檔、40 個外部檔。

`arr-duty-v1` 固定核對 13 份副本、13 份生成資料、8 份戰鬥資料、怪物等級與技能表、4 份血量或施法表。外部檔案留在專案內，套件本身不能取代資料目錄。新血量開關預設關閉，見[分組與離線重播](../takeover3/duty-hp/README.md)。使用下列檢查不會啟動服務。若資料有變動，需重新建置並驗收新候選。

```powershell
work/original-client-study/venv/Scripts/python.exe -B work/codex/server-v2/build.py --verify v2-afbf00230b27c36f
```

## 2026-12-17 本地驗證

版本 v2-2b5f2d987fcfa24a。v2-ly55olv2 自測 384/384，逐檔核對成功。64 筆一批的時間由 620.7 降至 423.5 奈秒，每批配置由 8272 降至 3072 位元組。主機沒有實際開啟監聽。另以新工作區跑 082916-fast，修正離線工具把換區同步排在接取回覆之前的錯誤，主機重播 26/26，R8.2、R9 缺實機證據。

## 已發布套件唯讀檢查

在 codex 根目錄執行以下命令。依固定檔名重算七個檔案的 SHA-256 與版本目錄名稱，拒絕缺檔、額外項目或重新導向。檢查清單中的歷史自測結果，不執行套件。版本名稱只涵蓋主機七檔，不涵蓋外部設定、資料、測試結果或實機連線。

    work/original-client-study/venv/Scripts/python.exe -B work/codex/server-v2/build.py --verify v2-2b5f2d987fcfa24a

## 路徑與回退

開發、測試、執行環境及資料根目錄在 codex。主機需要明確的專案根目錄、獨立狀態目錄，以及外部 Python 前端和地圖快取。尚未切換舊啟動入口。舊目錄仍有暫存工作、未追蹤備份及使用者存檔，請保留。主機更新只新增版本目錄，切回原版不需覆寫任何套件。

## 3.0 至 7.3 的現行載入器驗證

在 codex 根目錄執行 `work/original-client-study/venv/Scripts/python.exe -B work/codex/server-v2/check_proposals.py --catalogs`。工具以暫存 Git 索引套基本提案，用本機依賴建置目前的 Runs 專案，將副本原文交給 DutyCatalog。只在暫存目錄建立索引和任務集合，不改正式目錄。報告在 work/e27/suite/results/expansion-patch-check.json 的 loader 欄。由於採用目前工作區的 Runs 原始碼，請在該目錄沒有未提交修改時比對提交。

2026-12-17，基準 ffb782b7。737 筆任務與正式表無重號，74 筆副本定義全部能讀取，包括以前需移除空入口標記的 25 筆。保留空值意味尚無該入口座標。使用 PLD 100 建立記憶體任務紀錄，測試空前置、全部前置、逐個移除前置，2,225 項通過。

|資料片|任務|前置檢查|副本|空標記|預設至少一項能力不支援|
|---|---:|---:|---:|---:|---:|
|蒼天|138|417|14|0|48|
|紅蓮|162|492|13|0|74|
|漆黑|157|474|15|9|94|
|曉月|155|466|18|10|117|
|黃金至 7.3|125|376|14|6|80|

最後欄按暫存提案無 OF_ 覆寫時逐筆呼叫 ServedFor，未驗場景、正式註冊、前置遞迴可達性或實機。另有 401 筆超出一般能力集合，與最後一欄重疊。

7.3 的 70900、70901、70902、70904、70905、70907 缺 eobj-interact，70907 另缺 instance-duty。70908 第二段場景 10 有靜態候選，第三段 11860975 是提示，11860973 是候選 NPC 實例。不能將兩者混用。仍缺同場啟用與互動證據，詳見 [位置核對](../expansion-handoff/active-locations/EVIDENCE.md)。即使能力清單沒有缺項，也不代表可以自然完成。

## 7.3 規則提案的合併建置

以本機 Python 執行 `-B work/codex/server-v2/check_dt_rules.py`。基準 7c3def03，從 lab-objects、escort-bridge、object-routes、multi-talk、fixed-meals、70909-bindings 六份 verified.json 取得歷史修補順序，去重後逐份檢查原順序，限定規則專案。313 份修補涉及 214 個檔案。暫存 Git 索引逐份檢查及套用，匯出單一 Runs 專案，Release 建置零警告零錯誤。

只證明提案能共存編譯。未將測試專用憑據當成玩家操作，未自動註冊或重跑六份合成重播。70907 的副本流程與 70908 的啟用證據需分開處理。正式專案和角色資料不隨此檢查變動。
