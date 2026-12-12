# 70495、70840 的第二場證據界線

**兩件都停在第 4 段。** 同場入場與末項都需要核對時，已核實入口、同區首領候選及內容回呼仍不足以進到第 5 段。[69179](../../shb-base/69179-boundary/STATUS.md) 有相同的末項缺口。這兩件在第二場後還各有獨立玩家返區事件。素材與既有重播範圍內，不能提前交件或切換成只驗入場的流程。

## 四場的對應

依 [既有實體索引](../../expansion-handoff/duty-dawn-bindings/matrix.md#L76) 反查原生 Level 類型 45、EObj、ArrayEventHandler 槽 0、InstanceContentGuide、內容與 CFC。另查 Quest 監聽、兩份 Lua 的實例結果與玩家地域分支。下表的返區是靜態候選，未確認宿主實際派送。

|任務與階段|入口區／Level、物件、處理器 → Guide|CFC／內容／實例區及監聽槽|開放提示場景／圖|返區階段、區／槽|
|---|---|---|---|---|
|70495 黃金遺產第 2 段|1192／10406999、2013791、854751 → 1900853|827／95／1199 槽 7|5／1254|3，1221／12|
|70495 第 4 段|1221／10601213、2013792、854752 → 1900856|984／20095／1202 槽 14|13／1257|5，1185／17|
|70840 前往塔底第 2 段|1186／11555207、2014676、854988 → 1900861|1027／101／1266 槽 12|7／1387|3，1275／20|
|70840 第 4 段|1275／11556915、2014677、854992 → 1900870|1030／20100／1270 槽 22|21／1388|5，1274／26|

兩件 IsAcceptDirectorResult 均在 PC 6、28 分別進入 SEQ_2、SEQ_4，核對 INSTANCEDUNGEON0、1 及未設旗標。70495 使用 LogMessageContentOpen，70840 使用 InstanceDungeonOpenDisplay。兩者的開放提示都不可代替入場或勝利。返區另由 IsAcceptEvent 在 PC 125、191 或 173、245 核對玩家來源 5020000 及當前區域。

## 支援與目標

- **首場**　827、1027 的 DawnContent 分別為 31、33，綁定各自第 2 段與入口。OpenDawnUI 的場景分別為 9、11、12 和 15、17、18。兩場四人副本原生 ContentTodo 77、96 各有六個子列，末列 38705 清除者 12729／16846、42119 靈變柱 13749／18318。[末項表](../../expansion-handoff/duty-objective-roles/matrix.md#L73) 以最後一項配對同區身分，仍須宿主提供同一生命的出現與死亡。
- **第二場**　984、1030 的 ContentMemberType 同為 3，八人，AllowUndersized 為假。DawnContent 查無同 CFC 列。R10 的 quest_progress_execution.jsonl.gz 第 4960、5305 行都將第 4 段 DutyOptions.Enabled 標為假，沒有解釋原因。無法據此宣稱遊戲禁用，更不能推導單人替代或支援名單。
- **缺少末項**　InstanceContent 20095、20100 欄 13、64 都是 0。欄 70 是戰鬥對話 16、44，分別有 29、40 個子列。39800–39838 沒有永恆女王名稱。42300–42338 有五處澤蓮尼亞名稱，另有對話 44 的一列超出範圍到 42339。都未建立 ContentTodo 到死亡實體的關係。

## 同區觀察與同場判定

|同名觀察|BNpcBase（觀察列數）|R10 同版相符的候選|
|---|---|---|
|[永恆女王 13029](../duty-results/cfc-984.patch#L746)|9020（56）、16832（4）、16833（39）、16834（14）、16836（41）、17527（2）|cfc_evidence.jsonl.gz 第 740 行，16832|
|[澤蓮尼亞 13861](../duty-results/cfc-1030.patch#L838)|9020（26）、18371（7）|第 781 行，18371|

兩場各有一個 global73 配對能對上同區觀察和 TC 模型，比 69179 第 5 段的後版候選多一項同版依據。但觀察列數無法區分場次或單一生命，兩份候選的 bosses 與 monsterGroups 都是空陣列。缺少實際出場、形態切換、死亡與獨立勝利事件，不能把 Rank、出現次數或名稱當作終局。

## 為何只驗入場時可達 255

1. [入場核對](../../expansion-handoff/duty-admission/admission.patch#L36) 限同角色、當次任務、獨立登記票據與相異實例。第二場須重核第一場勝利與返區回執。舊合成入場對照組可以進到待交件，沒有驗第二場末項。
2. [目標規則](../../expansion-handoff/duty-evidence/objective-win.patch#L51) 只有首場 827、1027 的目標與候選。第二場缺列會回傳未知。[雙場交集](../../expansion-handoff/duty-paired-evidence/paired-objective.patch#L21) 空目標回覆 `missing-paired-evidence`。即使提供非空目標及合法入場，第 32–36 行仍因目標不成立回覆 `unverified-objective`，無法抵達勝利呼叫。
3. [隔離對照](../../expansion-handoff/duty-paired-evidence/Probe.cs#L106) 以另一個合成角色確認第二場入場通過而進度留在第 4 段。此處比對舊紀錄及原碼，不會在拒絕後重試較寬鬆的入口。

## 重跑與缺口

基準 `30c8f4d`。從儲存庫根執行 `py -3 -B -X utf8 work/codex/dt-base/dual-duty-boundary/verify.py`。主執行緒靜態核對通過。70495、70840 均停在第 4 段，同名實體候選分別為 6 與 2，拒絕碼均為 `unverified-objective`。腳本重讀本機表、解析 Lua 指令與 R10 線索，鎖定三份補丁及原合成案例原碼的 LF 雜湊，輸出 [verified.json](verified.json)。不新增服務、不套補丁、不重跑遊戲或舊測試。

**OPEN**　須補同場權威終局條件、執行期身分與形態對應、死亡或具同等證據的原生完成事件、獨立勝利與返區派送。實際支援選項、SEQ_0、進度和交件均未實測。
