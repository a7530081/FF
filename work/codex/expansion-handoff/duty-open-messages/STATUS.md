# 73 場副本的開放內容訊息

基準 e219edf。**MEASURED-static** 62 個任務中有 73 個既有副本階段，71 場的開放呼叫內容與 IsAcceptDirectorResult 的內容相符，1 場指向不同內容，1 場找不到呼叫。相符只代表同一任務中的內容參數一致。場景何時派送、是否顯示、是否解鎖、能否入場與是否勝利都仍為 **OPEN**。

|任務與階段|靜態證據|處置|
|---|---|---|
|68025 第 2 段|場景 4 指令 9 的 LogMessageContentOpen 取 INSTANCEDUNGEON0，值 20004，CFC 59，區域 292。實際副本結果回呼取 INSTANCEDUNGEON1，值 20046，CFC 243，區域 674。|唯一衝突，保留兩組。參見[門與任務文字](../contact-duty-intro/STATUS.md)。|
|67881 第 8 段|回呼為 20005，CFC 60，區域 293。原始腳本各函式都未見這兩種開放呼叫。|保留空白，不能推定已開放或欠缺副本。|
|69190 場景 46|指令 9 的 ScreenImage 取 SCREENIMAGE10，值 829。同場景無開放內容呼叫。|獨立列出，不配給任一場。|

## 補回透過暫存器的五場

初查只比對 SELF 的直接常數，漏了下列五場。[70907 原有驗證](../../dt-base/70907-start/STATUS.md) 提供了另一種指令形態。改以每個原始函式的常數表獨立稽核，逐段確認 LOADK、SELF、GETTABLE、CALL 的暫存器、參數數量與跳躍落點。下表位置從 0 起算，分別列方法名 LOADK、SELF 與 CALL。前四個另有透過暫存器取得的 ScreenImage。

|任務|段／CFC|場景|指令位置|InstanceContent|ScreenImage|
|---|---|---:|---|---:|---:|
|69913|3／783|6|2039、2040、2043|78|996|
|69931|4／785|24|1918、1919、1922|80|997|
|69973|2／787|4|1189、1190、1193|82|999|
|69985|2／786|10|1584、1585、1588|81|1000|
|70907|2／1028|8|1373、1374、1379|102|1467|

## 證據與重跑

- 從 [duty-service](../duty-service/scope.json) 取範圍，對照 [duty-return](../duty-return/verified.json) 的階段與內容。重讀本機原始回呼與 SHA-256，重解 IsAcceptDirectorResult，依同任務內容編號配對，並核對常數名稱。同任務多場不依場景順序分派。
- 2,019 個註冊場景中，67 次 LogMessageContentOpen 各有較早的同場景 ScreenImage，另有 5 次 InstanceDungeonOpenDisplay 直接帶內容與圖號。176 次 OpenDawnUI 只有自身參數，沒有指定內容，排除在開放呼叫之外。ScreenImage 的順序不證明同一條執行路徑，也未檢查實際顯示圖像。
- 讀取 Quest 的 50 組參數及 QuestDefineClient 原始 EXD 子列。後者的字串從整批固定子列結尾尋址，共重核 107 筆。70445、70782、70907 的圖號有使用這張表。R10 只作比對，核對 Quest、QuestDefineClient、ContentFinderCondition、InstanceContent、ScreenImage 的選定欄位與原始資料。R10 的 quest_progress_execution 路線 73 場皆能以任務階段對上 CFC，Enabled 為真 37 場、假 36 場，未作為解鎖條件。官方進度驗證欄全為假。
- 從專案根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-open-messages/verify.py`。主工作線重跑通過。逐場原始指令位置、參數來源、R10 行號與結果見 [verified.json](verified.json)。未新增客戶端接線，未啟動遊戲或讀取存檔。
