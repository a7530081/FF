# 第 6A 波總結（2026-12-13）

範圍：15 條支線。工具 1 條（tool-walker），錯誤 2 條（bug-deferred-writer、bug-geometry-a2f1），資料 1 條（data-role-actions），研究 1 條（research-values），副本與任務戰鬥的遭遇資料 7 條（enc-arr-d1~d4、enc-arr-qb、enc-x2-d1、enc-x2-d2），主線重播用的固定資料 3 條（replay-msq-1~3）。

內容是依各 lane 資料夾的 READY.md、REVIEW.md、STATUS.md 和 HOOKS.md 核對的。另外讀了 proposed-corrections.json 和 tool-walker/baseline.md，也查了 .gitignore（`git check-ignore`）。全部只是工程檢查，沒有一條在原版用戶端跑過，也沒有人實際玩過。

寫這份總結時沒有建置、沒跑套件、沒跑 `git apply --check`，也沒寫 git、沒啟動遊戲或伺服器。各 patch 的 apply 檢查是 lane 自己在不同的 HEAD 上做的（4f1717d6、182ae008、aea32d93、c40df4f4 等）。現在 HEAD 是 e1ac4ad1，整合前要在當時的 HEAD 上重跑一次 `--check`。

## 一、決定

1. **15 條全部可以整合。**
   - 直接整合（11 條）：tool-walker、bug-deferred-writer、research-values、enc-arr-d1、enc-arr-d2、enc-arr-d3、enc-arr-d4、enc-x2-d2、replay-msq-1、replay-msq-2、replay-msq-3。research-values 只有文件，不需要套任何東西。
   - 先修再整合（4 條）：bug-geometry-a2f1、data-role-actions、enc-arr-qb、enc-x2-d1。要修的內容見第二節。
2. **存檔錯誤是真的產品錯誤，必須修。** 用 bug-deferred-writer 的 `0001-product-fix.patch` 取代清單第 1 組第 1 步的 runs-flake FINAL/01，兩個不能同時套。
   - 如果 FINAL/01 已經套上了，改套 `0001b-delta-on-top-of-runs-flake-FINAL-01.patch`。
   - runs-flake FINAL/02、03 照舊套。
   - 不要套 `work/codex/test-fixes/runs-timing.patch`，它會把資料遺失當成時序問題蓋掉。
3. **.gitignore 要先補，否則新資料不會進 git。** 這件事所有遭遇資料 lane 和 data-role-actions 都適用，不只 enc-x2-d1。實測 `git check-ignore`：
   - `data/original-client/encounters/**` 被第 121 行 `/data/**` 排除，影響 enc-arr-d1~d4、enc-arr-qb、enc-x2-d1、enc-x2-d2。
   - `data/jobs/role-actions/**` 也被排除，影響 data-role-actions。
   - 要補 `!/data/original-client/encounters/`、`!/data/original-client/encounters/**/`、`!/data/original-client/encounters/**/*.json`，以及 data/jobs/role-actions 的同樣三行。
   - tests/fixtures/e28-replay 和 tools/claude/walk_arr 沒有被排除。
4. **CFC 12 樵鳴洞重複了，只能留一份。** enc-arr-d2（cfc 12，territory 1303）和 enc-arr-d3（CFC 12，1303）都有這個副本的檔案。
   - 建議採 enc-arr-d3。它的技能列是 7.3 改版後的 bossmodreborn D091-D093，87 個技能名稱都完整比對過 TC 表。
   - enc-arr-d2 的 cfc 12 檔案先不讀（hook 排除）。這要擁有者或整合者確認。
5. **主線重播資料有缺口，格式也不一致。**
   - msq-1 和 msq-2 把 218 個「2.0」任務切三份，涵蓋 orders 1-72 和 73-145。
   - msq-3 用的是 expansion 0 全部 298 個任務的最後三分之一，涵蓋 orders 200-298，包含 2.1-2.5。
   - 所以 **orders 146-199（54 個任務）沒有固定資料**。下一波要補一條 replay lane。
   - 格式也不同：msq-1、msq-2 用同一格式，放在子資料夾 `msq-1/`、`msq-2/`。msq-3 用自己的 `e28-replay-quest/1`，放在 `tests/fixtures/e28-replay/<questId>.json`。路徑不衝突，但 walker 要讀兩種格式，或者之後把 msq-3 轉成同一格式。

## 二、逐條結論與對 2.0 的貢獻

### tool-walker：整合
- 一個新工具，6 個新檔，都在 `tools/claude/walk_arr/`。沒有 `--dll` 時只印 SKIP，產品不需要 hook。用假主機的檢查是 14/14。
- 基準是在 HEAD c40df4f4 用 live3 開關組跑的，8 個起始職業並行，每職業約 3000-3330 秒。結果在 `tool-walker/baseline.md` 和 `evidence/walk-results-compact.json`。數字如下，都是主機的回應（MEASURED），不是用戶端行為：

| 項目 | 數字 |
|---|---|
| 每職業目標任務 | 265-274 |
| 已登記 | 117-125 |
| 未登記 | 142-154 |
| 正常流程能走到 | 烏爾達哈 7、格里達尼亞 6、利姆薩 0 |
| 正常流程完成 | 烏爾達哈與格里達尼亞各 6，利姆薩 0 |
| 靠標示過的測試輔助完成 | 已登記的只差 1-9 條沒完成（CNJ 到時間上限，停在 Lv49，剩 86 個目標） |
| 等級關卡 | 每職業 32-34 個；60 秒打怪只升 0-4 級；EXP 缺口合計約 75k-80k（缺口大小是推算的） |
| 打怪計數停在 ToDo 以下 | 46 場（65747、65912、66004、66094、66310、66382、69397、69400、69405） |

- 三個城市正常流程第一個斷點：
  - 利姆薩：65643 歡迎來到海洋之都沒在 playable.json 裡，主機回 unknown-quest。
  - 烏爾達哈：66086 大霸王樹下的任務戰鬥沒有服務，回 `quest-battle-entry-not-served`。66079 也一樣。
  - 格里達尼亞：65981 追蹤可疑者沒登記。
- 其他發現：
  - GLA、LNC、THM 沒有魂晶，轉職任務被 `class` 拒絕。
  - ACN 把魂晶移到裝備欄時，主機丟出 `Stored operation receipt is invalid.`，原因 OPEN。
  - 351、212、205 和跨海沒有區線路徑；傳送常被 `in-combat` 拒絕。
  - 69389 的事件敵人沒有放置點。
- 打怪只有在 walker 先選目標、再回 `intent` confirm 時才會計數。這和 Program.cs:1783 一致，但「用戶端一定會 confirm」是推論。

### bug-deferred-writer：整合（產品錯誤，修正已附）
- 這是真的資料遺失錯誤，測試是對的。
- `File.Replace`（SaveStore.cs:442）是兩次改名：先把存檔改成 `.previous`，再把 tmp 改成存檔。如果程序剛好在兩次改名之間被殺，就不會留下存檔。下一次 `Load`（:397）會從空的狀態開始，然後把空狀態寫回去。
- 「在資料落地前就回報完成」這個假設被排除了（PersistenceChecks.cs:199-200、SaveStore.cs:606-621）。
- 修正方式（0001 是 FINAL/01 的超集）：
  - `Load` 先呼叫 `RecoverInterruptedReplace()`。只有完全符合「沒有存檔、有 `.previous`、有 `<save>.*.tmp`」時，才把 `.previous` 還原回來。
  - 清掉殘留的 `.restore`，以及這次沒寫完的 tmp。
  - 新增一個決定性的檢查。
- 修正前後同一負載各跑 72 輪：修正前失敗 37 次，修正後失敗 0 次（59 次命中中斷窗口並成功還原）。Runs.Checks 共 38 項全過。
- 沒有開關，這是刻意的。一般情況（存檔存在）只多一次 `File.Exists`。
- 還沒修的地方：`work/original-client-run/chara_lobby.py:226-237` 有一樣的兩段改名，而且沒有 fsync。`read_careers` 讀檔時沒上鎖，在兩次改名之間會讀到 `{}`。
- 文件要改：docs/server-v31.md:105 和 docs/run-system-v31.md:72 說這個替換是原子的，應改成「兩次改名；載入時還原 `.previous`」。

### bug-geometry-a2f1：先修再整合（測試專案限定）
- 原因是測試的預期寫錯了，資料和移動規則都沒問題。
  - 同一個傾斜的牆面三角形（a2f1_v1_wall1.pcb tri 960058，normal.Y 0.14）被抽到兩次，所以得到 298/300。
  - 移動者其實停在離牆 0.41 m 的地方。舊檢查用經過三角形中心的垂直面來量，傾斜的牆在腳的高度離身體近了 0.87 m。
- 修正後改從探測射線碰到牆面的點量。a2f1、f1f2、d2f1 都變成 300/300。
- 加了快速模式，59 個 pack 從 38 分鐘降到 11 分鐘。`FFXIV_GEOMETRY_FULL=1` 會回到原本的 300 萬節點。
- 整合時要做的事：
  - 手動加 Program.cs 第 47、67、366、467 行的 hook。
  - 第一次用 `FFXIV_GEOMETRY_FULL=1` 跑，免得證據檔裡的 graphNodes 被悄悄降級。
- 還沒解決（不在這條 lane 的範圍）：a2f2 299/300；d2t1、r2f1 各有一條路線不通；4 個 pack 的 NPC 地面比例不到 90%；3 個 pack 沒有牆面樣本。

### data-role-actions：先修再整合
- 補齊 24 個職能技能的資料。其中 8 個原本沒有規則能力，這次補上：
  - 浴血 7542、牽制 7549、親疏自行 7548、真北 7546（近戰）
  - 傷腿 7554、傷足 7553、速行 7557（遠程）
  - 雪仇 7535（坦克）
- 另外有 8 筆職業清單擴充，以及 14 個職業的授予。
- 修好 live3 的缺陷 7：PGL Lv12 按浴血時被回 `no-rule-ability`。
- 18 個名稱和 TC 表逐字相符。
- 要修或決定的事：
  - hook H1-H8 要手動加上，H9 可選。
  - 加了 H1 之後預設就是開的（`OF_ROLE_ACTIONS=0` 才關）。擁有者要決定是接受預設開，還是改成要主動打開。
  - MRD、WAR 的 JobSim golden 會因為雪仇而改變，要跑 `JobSim roles --update` 和 `JobSim starters --update`。
- 推論或未決的值：
  - 浴血吸血比例 0.25 是推論的（TC 文字只寫「一部分」）。
  - 傷腿、傷足射程 25 m 是推論的。
  - 速行的速度、牽制在 Lv98 以上的 15 秒、傷足會停自動攻擊、頭目對束縛和加重免疫，這些都 OPEN，沒有做進規則。
- 和 6B 的關係：kit-RPR 的 rpr.bloodbath 用的是 PvP 狀態列 1982。比較好的做法是把 RPR 加進 melee.* 的 jobIds。

### research-values：整合（只有研究，12 條提議，都還沒套用）
- 每擊殺約 100 EXP 不是 bug。這是擁有者 x3 改編的結果（FieldMonsterHp.cs:75-85，Lm2/Lp3 = 108）。本機和網路都找不到原版每擊殺的數值，維持原狀並保留 implementation_choice 標籤。
- 任務 EXP 不改，因為 ParamGrow 第 6、14 欄和存的陣列一致。
- 建議修正的有 4 條：
  1. 衰弱和瀕死：改成 STR/DEX/INT/MND -25% 和 -50%。現在是輸出 x0.75 和 x0.5，在屬性管線能做之前先當替代。
  2. 衰弱時間膨脹（99→285→393 秒）：換區時要以剩餘秒數重新計算 Until（Program.cs:3164-3168、3226-3237）。原因是推論的。
  3. 任務物件詠唱：從任務的 EVENT_ACTION 定義讀詠唱時間（EventAction 第 5 欄；SEARCH 2 秒、PROCESS_MIDDLE 5 秒）。66003 該用哪一個是 OPEN。
  4. 戰鬥中拒絕物件互動：最接近的訊息是 LogMessage 7726。
- 維持不改的有 6 條：衰弱時間 100 秒（網路來源，待確認）、瀕死的升級規則（時鐘修好後再驗）、69389 男爵只有本體是事件敵人、名稱規則交給用戶端、登出回角色列表是啟動器的行為、建角版面要在實機用 1920x1080 對照。

### 遭遇資料 7 條：全部是不會生效的資料（registered/enabled 為 false）
共通點：
- 名稱都是 BNpcName 逐字。
- HP 幾乎都 OPEN，沒有編造的數字。
- 沒有時間軸的頭目，一律用標示「改編」的備援：自動攻擊，加上技能列依 recast 施放。

| lane | 範圍 | 有來源的劇本 | 用備援的 |
|---|---|---|---|
| enc-arr-d1 | 沙斯塔夏、塔姆・塔拉、銅鈴銅山、伊弗利特（9 頭目，248 名稱，47 Action） | 伊弗利特：cactbot 時間軸 49 筆 | 三個迷宮的頭目全部；只有沙斯塔夏有 HP（推論） |
| enc-arr-d2 | cfc 1、6、12、57（10 頭目，43 組雜兵） | 泰坦：cactbot 分階段時間軸 | 其餘頭目 |
| enc-arr-d3 | CFC 9、11、12、13、58（13 頭目，87 技能） | 迦樓羅的階段順序（網路來源，待確認） | 9、11、12 用改編冷卻備援；13 只有自動攻擊（TC 7.3 沒有 7.4 改版的列，不能當真劇本） |
| enc-arr-d4 | CFC 15、16、27、32、59、60、61、77、830 | CFC 60：cactbot 時間軸；15、16 的階段門檻（網路來源） | 其餘都是只有頭目的改編循環，觸發條件 OPEN |
| enc-arr-qb | 99 場任務戰鬥（1200 個放置點，46 頭目） | QB11、35、37 有 REF 時間軸；QB15 只有劇本註解；QB11、15、19、35、37 的波次觸發來自 REF | 其餘波次是改編；46 頭目 HP 全 OPEN；23 個頭目只有自動攻擊 |
| enc-x2-d1 | CFC 17-25（2.1-2.3 迷宮） | 沒有時間軸 | 全部改編；21、23、25 的尾王保留不做；25 沒有放置點 |
| enc-x2-d2 | 4 個迷宮加 14 個討伐戰 | 64、68、73、80 有 cactbot 時間軸（589 筆）；28、63、64、65、68、81 有 TC 技能列 | 其餘頭目；CFC 29 的頭目名稱列（3274 或 3275）OPEN |

要修的地方：
- enc-arr-qb：99 個資料檔裡的 `sources.sheets` 存的是絕對路徑，要改成相對的標籤。產生器和檢查器的根目錄要改成從參數或環境變數取得。
- enc-x2-d1：要補 .gitignore（見決定 3）。

### replay-msq-1~3：整合（不會生效的測試資料）

| lane | 範圍 | 狀態 |
|---|---|---|
| replay-msq-1 | orders 1-72，共 72 個固定資料 | 7 個步驟沒有完成動作；66039 的事件敵人沒有名稱；8 個任務和尚未合入的 lane 覆蓋版本不一致 |
| replay-msq-2 | orders 73-145，共 73 個 | 66196 seq 4 沒有完成動作；66280、66282、66284 是從 msq-b 和 blk-msq-missing 的覆蓋版本產生的（推論） |
| replay-msq-3 | orders 200-298，共 99 個 | 98 個完整；70058 只到 seq 6；39 個內嵌了 lane 的定義 |

- msq-1 的測試要設 `E28_DATA_ROOT`，否則會因為找不到資料路徑而失敗。

## 三、整合順序（相對於 INTEGRATION-MANIFEST.md）

清單的 183 步不變，第 6A 波的東西插在下面這些位置：

0. 在所有步驟之前：補 .gitignore 的 encounters 和 role-actions 規則。
1. 第 1 組第 1 步（runs-flake）：01 換成 bug-deferred-writer 0001，02、03 不變。這一步一套上就會改變行為，要排在整合者自己的時段。
2. 任何時候都可以：bug-geometry-a2f1（只動測試專案，加 hook 後用 FULL 模式跑一次）、tool-walker（新工具）、research-values（只有文件）。
3. 第 1 組（2.0 主線 msq-a/b/c、gap-*、blk-msq-missing）合入之後：套 replay-msq-1~3，再依各自的 HOOKS 用覆蓋版本重新產生。msq-2 是 H3，msq-3 是 item 3，msq-1 是 `--overlay`。
4. 第 3 組（qb-1..4、blk-qb-enemies）之後：套 enc-arr-qb。它的資料依賴 blk-qb-enemies 的綁定。開關 `OF_QB_ENCOUNTERS` 和 instance host 都還不存在。
5. 第 4 組（duty-1~3、duty2x-a/b/c、blk-duty-bosses）之後：依序套 enc-arr-d1 到 d4，再套 enc-x2-d1、enc-x2-d2。
   - enc-arr-d4 的 HOOKS item 1 和 blk-duty-bosses 的修改是同一件事，只做一次。
   - d2 的 cfc 12 依決定 4 處理。
   - enc-arr-d1 不要和 spawn 資料集的環境點一起生成，因為 instance id 相同。
   - 套完後把新的檢查器接進來，並跑 tools/job_audit/check_enemy_names.py。
6. 第 5 組（rotation-*）之後、第 6B 波 kit-* 之前：套 data-role-actions（H1-H8），再更新 JobSim golden。這樣 kit 的檢查就會在已經有職能技能的狀態下跑。
7. 每合完一組就重跑 tool-walker（live3 和 all-on），拿第二節的數字當基準比較。

## 四、待解問題

- 擁有者要決定：
  - data-role-actions 要預設開還是要主動打開。
  - CFC 12 採 d3 還是 d2。
  - 浴血 0.25 能不能先用。
- 下一波要做：
  - 補 replay orders 146-199。
  - 統一 msq-3 的格式。
  - chara_lobby.py 的兩段改名和沒上鎖的讀取。
  - 65643 和 65981 的登記。
  - 任務戰鬥 instance host（66086、66079，以及 CT 9003 卡住的問題）。
  - 69389 事件敵人的放置點。
- 原因還沒查清：
  - ACN 魂晶移動時的 receipt 錯誤，以及 GLA、LNC、THM 魂晶的來源。
  - 打怪計數停住的原因：存活目標的數量或重生時間。
  - 2.0 的 EXP 缺口約 75k-80k，要靠補登記任務還是調整打怪。
- walker 本身的缺口：
  - 還不會用房間傳送和渡船。
  - 傳送前要先等戰鬥結束。
  - 還沒跑過 all-on、`--no-aids` 和 `--live`。
- 遭遇資料：
  - 所有頭目的 HP、通關觸發、寶箱流程、名牌。
  - CFC 29 的名稱列。
  - CFC 13 的技能。
  - 15、16 的階段門檻（網路來源，待確認）。
  - 實機要先驗證 PGL Lv12 在野外按浴血。
- 實機量測都還沒做。這一波的結果沒有一項是用戶端證據。
