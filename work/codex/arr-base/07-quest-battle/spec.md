# 07 任務戰鬥：進場、有效內容與結果

**結論**　這一層的修補用途是拒絕缺少可用敵群或缺少有效綁定的戰鬥，並保留有資料的離線戰鬥模型。原版客戶端的進場、導演啟動、自然勝負與返區尚未接通。兩端的 quest-battle 能力維持關閉；名單 187 筆、能力篩選 170 筆，三城條件式連續長度仍為 1／1／0。

基準 `47afe283d8441ce6d27431c9d57612488ac8bfde`，離線副本先套 05、06，再驗證 07。以下的表格、原生腳本與程式行為均屬 MEASURED-static；進場的完整流程與實際戰鬥體驗未測。

## 哪些任務會受影響

路線圖共 99 筆含 quest-battle，94 筆另有缺口。只缺這個分類的五筆如下。表內的入口信心指生成資料的分級；玩家能否走到入口仍須另外看主線、前置與場景。

|任務／QB|現行名單|入口資料|結果監聽列|
|---|---|---|---|
|65681／92|未列|seq1，場景 3，structure|有|
|65976／56|未列|seq3，場景 11，join|無|
|66347／59|已列|seq1，場景 2，order-exact|無|
|66633／83|已列|seq1，入口 2 接提示 3，join；提示關聯含位置推定|無|
|66635／84|未列|seq1，場景 2，order-dp|無|

見 `data/original-client/quest-battles/index.json:385`、1212、1909、2557、2584 與 `83.json:41`、47、55。全域提高能力會額外放行 66347 和 66633 的能力篩選，這兩筆都缺明確的結果序列。

## 烏爾達哈早期範例 66086／QB37

- 任務表 `data/story/msq/quests/66086.json:161` 綁定 QB37。227 的 Level 3970361 在區域 141，對應「穿袍子的少女」1003996。320–349 顯示 seq1 的 ToDo0 是此 NPC；附近 EObj 2001853 標為 present、todoIndex=255。到了 seq2 才出現 5020000 content-result。
- 台服腳本 `data/story/scenes/66086.json:1` 的場景 2 有少女的台詞與 YesNoQuestBattle；hooks.IsAcceptEvent 在 seq1 同時接受 NPC 與 EObj。既有生成表 `data/original-client/quest-battles/37.json:32` 把場景 2 的提示配給 EObj，並註明對齊含推定。僅靠對話角色無法排除物件代為觸發。
- R10 的 `modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/uldah/ManWil005.cpp:85` 將任務分派給 NPC；其 182–189 於提示同意後啟動 QB37，134–138 以 seq2 返區觸發場景 5。這是和生成資料競爭的候選。原版台服實際傳回哪個互動目標、何時改為 seq2，以及何時返區仍待觀察。
- `37.json:20` 列戰鬥區域 270；敵群有七個擺放與三個改編波次。BNpcBase 和位置、參考來源的名稱候選、原生勝敗邏輯的證據各不相同。288 起標記的勝敗規則及 310 起的波次都是專案改編。R10 的 `modules/quest_dispatch/source/sapphire/src/scripts/instances/questbattles/UnderneaththeSultantree.cpp:145` 與 216–217 也留有敵友數值的 TODO。66086 未列在可玩清單，另有 scene-order 缺口。

## 原版路徑與修補邊界

|接點|本機可核對的行為與缺口|
|---|---|
|提示與進場|前端 `work/original-client-run/event_flow.py:352` 避開含 startsQuestBattle 的場景。`scene_flow.py:231` 的低階場景元件可在同意時產生 battle-enter；原版主機 `src/Reimagined.OriginalFront/QuestHost.cs:98` 支援 battle-result，未處理 battle-enter。|
|區域與導演|`scene_flow.py:283` 的 QuestBattleRun 只產生 travel 與 rules 請求，標明 solo duty 區域進出與導演封包未驗。既有 `src/Reimagined.Server/FieldWorld.QuestBattle.cs:99` 有另一條 FieldWorld 啟動路徑；該路徑的模型測試不能當作原版主機已接線。|
|內容完整度|`src/Reimagined.Runs/QuestBattles.cs:18` 核對可用波次及怪物名稱綁定。防護應避免缺資料時仍送出進場、產生敵人或判定勝利。QB53 配置為零；QB72、76 的敵人名稱／擺放仍有未綁定部分。有效的離線定義與可用的原版場次須分別驗證。|
|結果與回報|`src/Reimagined.Runs/ClientQuests.cs:370` 核對進行中戰鬥步驟、QB ID 與勝負，`RunService.Quests.cs:133` 寫入結果。應拒絕缺有效綁定的結果；敗北、退出或缺資料不可推進。只有可核對來源的成功結果才能連回任務。|
|其他入口缺口|`work/codex/lookups/report.md:63` 列 192 筆 CFC type5 連結。65592、65975、66103 第二場只有 order-dp；65612、65662、65886、70127 缺入口互動映射。CFC 關聯不能補足觸發證據。|

離線驗證以 QB37 作有資料控制，QB53 及不完整敵群作拒絕控制。實際通過範圍以同層驗證紀錄為準；沒有原版場次支持進場封包、戰鬥時序、傷害、勝負或區域轉場。

## 99 筆任務與戰鬥定義交叉核對

inventory.py 從固定 Git 物件一次讀取任務圖、可玩清單與數字檔名的戰鬥定義，結果在 inventory.json。99 筆中 96 筆可以用戰鬥定義內的 quest.id 直接對上。65627、65797、65992 沒有此種直接連結，其他關聯仍待查。每筆保留同時缺少的能力、入口 actor／seq／場景、結果 seq 及敵人配置列數；配置列數本身不能證明波次或名稱完整。

### 實作後的結果綁定

66079 第 2 階段的原始任務表與戰鬥定義均明列 QB35 及結果監聽 5020000。07 將這個 ID 補到可玩清單與規則定義的相同步驟；check-qb35.py 可在重新產生資料後核對。這個改動只校正結果歸屬，沒有建立戰鬥入口。規則端會拒絕零、未知或不符合目前步驟的戰鬥 ID，敗北保留當前進度。離線規則走查仍有 177 筆可走到回報。

載入器保留敵群缺資料的原因；空波、缺配置成員或無有效綁定不能生成部分敵群或判為獲勝。C# 可使用職業任務補充名稱表；Python 的離線模型只採已提供的明確名稱候選。只憑 Python 的拒絕不能推定兩端可用的名稱綁定相同。詳見 test-results.json。
依實際參戰成員逐筆比對，QB10、91、92 要使用補充名稱表後才可在 C# 成為完整配置；Python 只接收單份戰鬥定義時會保守拒絕。QB72 與 76 使用補充資料後仍有未解配置。
