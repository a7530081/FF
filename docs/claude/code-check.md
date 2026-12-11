# 對照實際程式後的修正（12 月 11 日）

寫給今晚接手的 Claude Code 與 Codex。docs/claude 裡其他檔案都是依對話紀錄與公開資料寫的，當時沒看過程式。
這一份是第一個還原點（main 的 16f0fd6）上傳後，逐項對照實際程式的結果。**和其他檔案衝突時以這一份為準，和磁碟衝突時以磁碟為準。**

可信度標示：

- 【已複核】寫這份檔案的人親自打開該行確認過。
- 【審閱】來自分區審閱的讀碼結果，動手前請再打開該行看一次。
- 行號是 16f0fd6 當時的行號，之後會位移，用旁邊的關鍵字搜尋。

這裡的環境沒有 dotnet，也沒有 data/ 與 config/（兩者都不在儲存庫），所以沒有任何 .NET 檢查被跑過，前端測試只跑得動兩支（見第 7 節）。

## 1. 上傳內容檢查【已複核】

- 2801 個檔案。沒有執行檔、程式庫、遊戲資料檔、壓縮檔、封包擷取檔。沒有 state/、data/、evidence/ 底下的檔案。素材包只有一份說明文件 docs/nj4h96-requests.md，沒有素材本身。
- 金鑰樣式掃描 0 筆。兩筆含 token 字樣的是測試腳本在解析命令列參數，不是密碼。
- 21 個檔案的內容含 Windows 使用者資料夾路徑，會露出電腦的使用者名稱。儲存庫是私人的，風險低。要清的話集中在 work/original-client-run（3）、work/lane-items、work/lane-duty-data、work/lane-duty-data-2、work/e21（各 2）。
- config/ 被 .gitignore 排除（第 109 行，註記是來源不明先留在本機）。規則端啟動時要讀 config/dungeons、config/job-trials.json、config/story、config/travel（src/Reimagined.OriginalFront/Program.cs:114-119）。**只靠儲存庫無法啟動規則端，config/ 目前也沒有備份。** 這是擁有者的決定，不要自己加進去。
- 12 月 11 日晚上擁有者傾向把 data 與 config 也放進儲存庫。先做 codex-tasks/14-data-config-inventory.txt 的唯讀盤點，他看過報告同意後才提交。存檔、遊戲本體、素材包、封包擷取、虛擬環境與 dotnet 仍留在本機。
- 12 月 11 日 20 時 Codex 已把 config（24 個檔案）與主線會讀的 data（8,441 個檔案）推上 main（3009797、eb2fa9d、9a7c772）。上面「config 不在儲存庫、沒有備份」那一條已經過時。主線會讀的地圖快取（1.13 GiB）仍只在本機。現況與今晚的分工看 now.md。

## 2. 今晚的順序要改的地方

原本排第一的是「第 2 包過場動畫加離開開場區」。對照後前提有兩處不成立：

1. **角色從來不在開場區。** 新角色直接出生在主城 129、130、132 的以太之光旁，不是 181 到 183（work/original-client-run/chara_lobby.py:140-150【已複核】，start_point 回傳的 territory 是主城，opening_territory 只是附帶欄位）。所以沒有「離開開場區」這件事要做。真正的缺口相反：66130 的 NPC 站在 182，而規則端不提供 182（Program.cs:2344-2348【審閱】）。
2. **過場動畫卡在能力閘門，不是卡在播放。** 場景播放鏈已經完整（Talk、EventStart、EventPlay、等 EventReturn、EventFinish，event_flow.py:691-760【審閱】）。前端與規則端的能力清單都只有 guild-join、scene-zone-move、hand-over 三項（event_flow.py:358、src/Reimagined.Runs/ClientQuests.cs:90【已複核】），沒有 cutscene，所以 66130 與 65575 被列出但不發放。

順序以 Codex 用實際資料算出的結果為準（main 上的 work/codex/unlock/report.md 與 semantic-rank.json，標示為靜態量測）。它算的是「從頭一路走得到」的任務，不是單看哪一項缺的任務最多：

- 三個主城的第一個主線任務現在都過不去。烏爾達哈的 66130 與格里達尼亞的 65575 缺過場動畫能力，利姆薩・羅敏薩的 65643 缺場景順序。
- 所以過場動畫仍然排第一，雖然它直接解開的只有 2 個。事件敵人解開的多（主線優先的算法下約 30 個），但要等前面的閘門開了才走得到。

| 順位 | 做什麼 | 在哪裡 | 需要實機嗎 |
| --- | --- | --- | --- |
| 0 | 套用 claude/offline-01 分支的小修正並跑完整測試 | 見第 8 節 | 不用 |
| 1 | 過場動畫能力（第 2 包）：前端與規則端同一批加上 cutscene，再提供 182 讓 66130 走得通 | 第 3 節第 2 包 | 要量一次旗標 |
| 同時 | 事件敵人的規則端接線（第 1 包）。全是 C#，不必開遊戲，適合在等實機的空檔做或交給 Codex 出修補檔 | 第 3 節第 1 包 | 寫完後一次實機驗證 |
| 2 | 利姆薩・羅敏薩 65643 的場景順序：逐一播放候選場景 | 第 3 節第 3 包 | 要 |
| 3 | 資料缺口（約 10 個任務，內容混雜，看 semantic-rank.json 的 unknown_requires） | Codex 的報告 | 不用 |
| 4 | 副本進場、物件互動的前端路由、任務戰鬥先接一場 | 第 3 節第 4、5、6 包 | 要 |

**能力清單一定要兩邊同一批改。** 產生器用正則表達式讀 C# 那一份（work/e25d/tools/build_playable_e25d.py:85【審閱】），兩邊不一致會鎖住技能（work/e25b/for-A.md:7【審閱】）。可用 `python tools/claude/check_capabilities.py` 檢查（在 claude/offline-01 分支）。

## 3. 各開發包的修正

### 第 1 包：事件敵人

- 怪物與擊殺都在 .NET 規則端，不在 Python 前端。pack-01 寫「前端載入生成組資料並生成」「敵人死亡時向規則端送出擊殺回報」都不對。
- 已經有的：依 Level 列記擊殺的規則與檢查（ClientQuests.cs:397-428、src/Reimagined.Runs/RunService.Quests.cs:78-90【已複核】、tests/Reimagined.Quests.Checks/Program.cs:730-817【審閱】）。依任務放怪與清怪的函式 FieldWorlds.SetQuestSpawns（src/Reimagined.Server/FieldWorld.QuestSpawns.cs:21-56【審閱】），離區清理已包含在內，不必另外設計。
- 缺的只有接線：
  1. src/Reimagined.OriginalFront/QuestHost.cs 的 quest-op 分支沒有 event-enemy-kill【已複核，第 75-88 行】。先決定接在哪一層：規則的註解假設怪物由前端生成、由前端送這個 op，但實際上怪物與擊殺都在規則端，所以比較合理的是直接在擊殺回呼（QuestHost.cs:177 的 OnEnemyDefeated）裡處理，不經過前端。這一項沒有寫進 claude/offline-01。
  2. Program.cs:2435-2437 的擊殺回呼目前只給名稱（Program.cs:2379）。要從怪物編號取出任務與 Level 列（src/Reimagined.Runs/StoryQuests.cs:96），改呼叫 QuestEventEnemyKill【審閱】。
  3. 接受任務、步驟推進、進區時呼叫 SetQuestSpawns（Program.cs:700-706 附近）【審閱】。目前唯一的呼叫者是另一條路線的 StoryQuestHost.cs:59。
  4. ClientQuests.cs:126-131 要讀 eventEnemy.placement（由 build_playable_e25d.py:287 寫出）【審閱】。
  5. 成員沒有等級與血量（work/e25d/for-A.md:47），任務戰鬥那邊用任務等級（FieldWorld.QuestBattle.cs:212），可以照做。
- 資料檔是 spawn-groups-e25d（172 組），不是 e25c（96 組）。
- 驗收任務改用 65938（work/e25d/click-items.md:7）。65584 與 65646 是一般計數擊殺，而且還各缺 cutscene 與 eobj-interact。
- 「功能開關關閉時行為完全相同」做不到：兩邊的能力清單都是常數。要嘛加一個同時切換兩邊的開關，要嘛接受這是不可逆的一批。
- 測試裡寫死的任務數 164 有兩處（work/original-client-run/test_event_flow.py:863、tests/Reimagined.Quests.Checks/Program.cs:52），解開任務後要一起改。

### 第 2 包：過場動畫，第 3 包：錄場景順序

- 繁中版 66130 的場景 1 是對話，唯一的過場動畫是交任務時的場景 4（docs/quest-scenes.md:310、docs/opening-flow.md:48【審閱】）。pack-02 寫「接受後播場景 1」不對。
- 場景結束是 EventReturn，不是讓出。實機接受任務時收到的是 EventReturn 486，參數 [1,f,f]（event_flow.py:739-740【已複核】）。
- 錯誤狀態已經有檢查：非零狀態直接結束工作階段，不送規則、不播下一場（event_flow.py:731-738【已複核】）。還沒做的是需求 R3 的後半：收到 0x35 時重送同一場景。
- 150 秒與 45 秒的保底只在副本開場動畫有。任務場景沒有逾時，expire() 只涵蓋等規則回覆（event_flow.py:680-688【審閱】）。
- 新的場景執行器 SceneRun 要 OF_SCENES_NEW=1 才啟用，預設關（scene_flow.py:126-267、event_flow.py:577、bridge_front.py:764【審閱】）。過場動畫場景送出的旗標是 0，0xC01 是可選值但 EventFlow 沒有傳（scene_flow.py:46-48、155、event_flow.py:609【審閱】）。
- 場景的換區請求目前被丟掉，只留一行記錄（event_flow.py:628-629【已複核】）。scene-zone-move 雖然列在能力清單，實際上是半成品。
- 要改的地方：
  1. event_flow.py:358 與 ClientQuests.cs:90 同一批加上 cutscene。
  2. event_flow.py:609 的 _scene_begin 傳入可切換的 cutscene 旗標。
  3. expire()（:680）涵蓋等待 EventReturn 的場景。
  4. bridge_front.py 的 _events_apply（:830）在過場動畫期間呼叫 _scene_hold。
  5. 規則端提供 182：城鎮資料（Program.cs:2344）。
- 第 3 包的前提不成立：客戶端從不請求場景，場景是伺服器選的（work/lane-scenes/PATCH.md:23、docs/original-client-quests.md:80【審閱】）。被動錄不出順序。要改成逐一播放候選場景，看回傳狀態或由擁有者判斷。客戶端的原始封包本來就全部有記錄（zone_c.py:384-385）。

### 第 4 包：物件互動與抵達區域

- 需求 R11 點名的是 66728 與 67636，不是 69421（work/e25d/for-A.md:92-97【審閱】）。66728 另外還等事件敵人。
- 任務物件的資料不在 eobj-gimmicks.json（那是副本機關表）。任務目標在步驟的 targetEobj（ClientQuests.cs:135-136）與 eobjs[].questUses（event_flow.py:497-500）【審閱】。
- 「全部生成會卡在載入畫面」是副本物件占用角色索引造成的，已用獨立的索引池修好（bridge_front.py:2462-2463、docs/original-client-play.md:3404【審閱】）。
- 規則端的 interact 已經有（QuestHost.cs:79【已複核】，註解寫前端路由未定）。前端從不送 interact，任務對話只解析 NPC（event_flow.py:319-330、910-913【審閱】）。
- 伺服器生成任務物件的路徑存在但預設關，沒實機跑過（event_flow.py:496-512、bridge_front.py:776、786【審閱】）。
- 抵達區域：客戶端封包 434 與 364 已能解碼，標為推測（event_packets.py:153-154、181-183），目前只回一組開始加結束當保底（event_flow.py:1135-1140）【審閱】。
- 「客戶端會不會自己畫任務物件」還沒有答案。站著的 NPC 會自己出現，副本物件不會。做這個實驗前要先繞過能力閘門，因為需要 eobj-interact 的任務目前接不到（event_flow.py:384-387）。

### 第 5 包：副本進場與通關回報

- 通關回報（需求 R6）已完成：首領死亡、發獎、duty-cleared 加每筆任務更新（Program.cs:2048-2055、2438-2445【審閱】）。
- 退出提示已經會出現（docs/original-client-play.md:3395）。只差擁有者實際按一次「是」（work/e25a/plan.md:16）。自動離開是刻意不做的。
- 沒有新增 instance-duty 能力。進場目前只有聊天指令 `duty start <編號>`，要 OF_DUTY=1。任務搜尋器的封包未知（duty_flow.py:167-168）。
- 只有 4 號副本有導演（bridge_front.py:2527-2529）。
- 副本內任務更新會被丟掉，進區時再同步（bridge_front.py:885-887、552、2249-2262【審閱】）。

### 第 6 包：任務戰鬥

- 三塊各自存在但沒接起來：規則狀態（src/Reimagined.Runs/QuestBattles.cs:14-124）、主機端 battle-result（QuestHost.cs:81【已複核】）、前端的 QuestBattleRun（scene_flow.py:283-330）。
- 兩個已確認的錯【已複核】：
  1. 前端送 `'result': 'win'`（scene_flow.py:325），主機端讀的是布林欄位 `won`（QuestHost.cs:81）。打贏會被當成打輸。claude/offline-01 已修。
  2. 前端送 battle-enter（scene_flow.py:231），主機端沒有這個分支，會回 unknown-op。還沒修，要先決定主機端怎麼進場（可重用 Program.cs:2065 的 DutyWorldEnter）。
- 缺的不是 7 筆戰鬥資料。7 筆是找不到進場場景，缺戰鬥資料的是 3 筆：53、72、76（work/e25b/doc-section.md:81、work/e25d/doc-section.md:125-127【審閱】）。
- 開打訊號已由靜態分析回答（docs/original-client-play.md:3022【審閱】）：計時器用 Notice 編號 0，戰鬥列由區域類型決定，0xFE 是失敗。
- duty_director.py:182 已接受任務戰鬥的處理器種類（:37）。event_packets.py:33-34 還缺 GameProgress 13。

### 職業任務的技能解鎖

- 手冊寫「57 個職業任務完成後技能沒有解鎖」不對。實際是 57 個閘門任務還不能玩，目前用過渡規則直接給技能（docs/original-client-play.md:2783-2785【審閱】）。
- 不必寫發放技能的程式。任務完成時本來就會重新發放整套技能並通知客戶端（Program.cs:707-712、event_flow.py:835-838）。把閘門任務做成可到達（ClientQuests.cs:95-106），過渡規則就逐個任務自動退場。

### 第 7 包：事件 NPC 與零星項目

- 0x35 是客戶端回給伺服器的狀態，不是伺服器要回的忙碌訊息。pack-07 的驗收「看到忙碌訊息」沒有依據。
- 表情步驟（需求 R4）：前端送的是規則端的角色編號，客戶端自己擺的 NPC 沒有這個編號（bridge_front.py:1909、2183-2187）。主機端要的是 ENpcBase 編號（QuestHost.cs:162-164）【審閱】。
- 站著的 NPC 是客戶端自己擺的，所以「步驟結束後移除」這條驗收不適用。目前的做法是依任務狀態控制看不看得見（event_flow.py:304-317），沒有移除（bridge_front.py:890）。

### 第 8 包：隊友裝備

- 數值已經套用（Program.cs:2691-2717），只缺外觀。

### 第 9、10 包：副本離開、怪物技能

- 怪物技能已在引擎裡，野外與首領都有（src/Reimagined.Server/MonsterSkills.cs:31、docs/original-client-play.md:3407-3408【審閱】）。
- 沙斯塔夏的導演已跑完整個流程（:3405）。隊友在副本內以等級同步運作（:3409）。
- 結束導演要在回傳後 3 秒才送。先結束再換區會卡住（bridge_front.py:2955-2965【審閱】）。
- 還沒解決的：副本名稱空白（:3403）、過場動畫 175 與 176（:3406）、寶箱訊息（:3416）。

## 4. 實機線的需求 R0 到 R11【審閱，R5、R9 已複核】

| 需求 | 狀態 | 依據 |
| --- | --- | --- |
| R0 兩邊能力清單一致 | 維持中 | event_flow.py:358 等於 ClientQuests.cs:90 |
| R1 物件互動 | 前端沒開始 | 只有規則端，QuestHost.cs:79 |
| R2 進入區域 | 沒開始 | work/e25a/for-B.md:11 |
| R3 0x35 | 做了一半 | 中止已處理，沒有重送，event_flow.py:730-737 |
| R4 表情 | 做了一半 | 編號格式對不上，bridge_front.py:1909 |
| R5 任務戰鬥 | 沒開始 | win 與 won 不一致，battle-enter 沒有分支 |
| R6 副本通關 | 完成 | Program.cs:2051-2055 |
| R7 場景量測 | 沒開始 | work/e25a/plan.md:12 |
| R8 隊友裝備 | 做了一半 | 數值有，外觀沒有 |
| R9 事件敵人 | 前端沒開始 | 規則有，QuestHost 沒有路由 |
| R10 事件 NPC | 沒開始 | work/e25d/for-A.md:69-75 |
| R11 抵達區域 | 沒開始 | work/e25d/for-A.md:92-97 |

work/e25c/for-A.md 另外還有需求（過場動畫 29 個任務、一般擊殺 28 個任務）。

## 5. 手冊其他說錯的地方【審閱】

- 「實機線沒留報告」不對。E25-A 有收尾：work/e25a/plan.md:14-16、五份 live-batch-result、work/e25a/for-B.md、docs/original-client-play.md:3387-3464。
- 「沒有 git 提交、work/ 全被忽略」已過時。.gitignore:55-64 放行了前端、eNN 與 lane-* 資料夾。
- display_check.ps1 在 work/original-client-run，不在 work/e16。
- Domain 專案不是規則端的相依項，只有它自己的檢查在用。Geometry 才是（Combat 參考它）。
- playable.json 永遠會載入（bridge_front.py:762）。13 個舊任務是疊在上面的，不是取代。
- AGENTS.md 只有 8,964 位元組、39 行，不必擔心超過大小上限。被後來的修訂取代的段落：第 5、39 行（Roguelike、先做咒術與黑魔），第 33 行（多人），第 35 行（繪圖），第 21 行裡的 Roguelike 子句。連接埠、不提交、寫入範圍這三條規則不在 AGENTS.md 裡。
- 檢查套件是 12 個加 JobSim，不是 11 個。執行腳本會跳過 Geometry。
- 功能開關共有 132 個 OF_ 開頭的。E25-A 新增三個預設開的：OF_MOB_SKILLS、OF_DUTY_DIRECTOR、OF_COMPANION_STATS。
- 只缺事件敵人的任務數有兩個版本：docs/tasks.md:28 寫 34，work/e25d/for-A.md:63 寫 32。動手前以產生器的輸出為準。
- 已確認正確的：啟動鏈、連接埠（54994、54995、54996、17480、17449，17431 保留）、可玩 164、主線 102/298、職業 39/183、資料齊全 91。

## 6. 執行時實際載入什麼（搬移與刪除前必讀）【審閱】

啟動鏈：Play-Original.cmd → Play-Original.ps1 → 顯示檢查 → 規則端 OriginalFront（54996，帶 Server、Runs、Combat、Geometry）→ zone_c.py（一個行程同時提供大廳 54994 與區域 54995）→ run_e1.ps1（launch_mem.py 與 net_guard）。

**手冊把 work/lane-* 與 work/original-client-study 歸為非伺服器資料，這不對。下面這些刪了或沒搬會壞：**

- work/lane-flight：flight_front.py:16-19 從這裡匯入 flight_packets。資料夾不在時 bridge_front.py:48-51 會吞掉匯入錯誤，飛行功能無聲消失。
- work/original-client-study：Python 虛擬環境在這裡（Play-Original.ps1:20、run_e1.ps1:8）。不在儲存庫。
- work/lane-items：event_flow.py:30 的備用匯入路徑。
- work/lane-gauges：gauge_wire.py:24，只有 --build 時用。
- work/e10/automove：Play-Original.ps1:54，只有 -MoveProbe 時用。
- work/e17：run_e3.ps1:60。
- config/、state/conversion-cache、data/jobs/generated：規則端啟動或執行時讀取。

只有測試或工具會用到的：e13 到 e16、e19、e21、e22、e24、e25c、codex、e9、lane-events、lane-travel、lane-store、lane-store-impl、lane-store-prices、lane-store-verify、lane-wf、lane-timing-audit、lane-instance-wire、lane-batch2-prep、lane-dmg-research、lane-jobquests、lane-blu、lane-rotations。刪掉的話對應的測試會失敗。

目前沒有任何程式參照的：e11、e12、e18、e20、e23、e25、e25a、e25b、e25d、lane-attune、lane-audit、lane-catalogue、lane-duty、lane-duty-data、lane-duty-data-2、lane-e15-re、lane-gauge-audit、lane-gear-audit、lane-jobs、lane-leves、lane-mobdata、lane-msq、lane-quest-wire、lane-research、lane-rules、lane-scenes、lane-store-names、lane-store-re、lane-world-data。其中 e25a、e25b、e25d 是還沒做完的需求與報告，lane-quest-wire、lane-scenes 是今晚要查的分析，**是文件不是垃圾**。

這份清單是靜態搜尋路徑得到的，動態組出來的路徑搜不到。刪除前仍要照 Codex 任務 11 在實際磁碟上再確認一次，由擁有者自己刪。

寫死的磁碟路徑：執行相關的程式裡有 20 個檔案，.NET 原始碼 0 個。最要緊的是 run_e1.ps1:3、8、13，run_e3.ps1:15、25，work/e14/run-suites.sh:4，work/original-front-build.sh:4，level_packets.py:233，weather_front.py:142，sheets/_s.py:3-6，sheets/build.py。搬資料夾前要先處理這些。

## 7. 測試怎麼跑

- 完整測試：`sh work/e14/run-suites.sh <輸出資料夾> [dotnet|python|all]`，在 Git Bash 裡跑，用可攜版 dotnet 與虛擬環境。
- 前端測試不是 unittest，是各自獨立的檢查腳本，寫法是 `@check('名稱')` 或 `check(條件, 訊息)`，一支一支用 python 執行。
- 幾乎所有前端測試都要 data/original-client 底下的 JSON，那些不在儲存庫。在沒有 data/ 的環境實測結果【已複核】：test_travel_flow.py 通過，test_event_packets.py 68/68 通過，其餘九支試過的都因為缺資料檔而中止。
- 資料上傳後（main 4228793）在同一個環境重跑【已複核】：33 支前端檢查有 23 支全過。沒過的 10 支：test_bridge、test_e3（Windows 專用模組），test_charamake（要 dotnet），test_zone_c 44/45（一項要虛擬環境的套件），test_event_flow 60/62（一項缺 work/e24 的 out 檔，一項是換行差異，見 now.md），test_e17_flight、test_event_hooks、test_world_e19、test_store_web（缺沒上傳的本機檔案），test_store_page（要素材提取）。沒有一支是資料內容出錯。
- 所以從儲存庫寫出來的前端修改，**一定要在擁有者的電腦上跑過完整測試才算數**。

## 8. claude/offline-01 分支

從 main 的 16f0fd6 開出，不是合併請求，由 Claude Code 審過再決定要不要套用。內容與驗證狀態寫在該分支的 docs/claude/offline-01.md。套用後請跑第 7 節的完整測試。

- 任務戰鬥打贏時多帶 `'won': True`（scene_flow.py），附一支不需要資料檔的檢查，這裡 12/12 通過。
- `tools/claude/check_capabilities.py`：比對兩邊的能力清單。對實際程式跑過，目前一致。
- 其餘都沒做，原因是這裡沒有 dotnet 也沒有 data/，寫了也驗證不了。

## 9. 只有實機能回答的問題

live-measurements.md 裡已經有答案、可以劃掉的：陣營值與敵對旗標、任務更新與追蹤（bridge_front.py:3114-3116）、退出物件的處理器與狀態（處理器 0、隱藏狀態 7，再送狀態 0，bridge_front.py:2488-2497）、任務戰鬥的開打訊號。

還要量的，依今晚順序：

1. 事件敵人：名牌上的任務標記欄位。每一組的生成時機（work/e25d/for-A.md:52-57）。
2. 過場動畫：旗標用 0、0xC01 還是副本那一組，要在 66130 進行中的存檔上量。真正的過場動畫播完或被跳過時的回傳狀態與參數。
3. 182：客戶端會不會為 0x130003 送 506，帶什麼場景參數。182 到 130 的換區參數。
4. 物件互動：客戶端會不會自己畫任務物件。實際點物件時送的是不是 Talk（bridge_front.py:2800）。434 與 364 哪一個是進入。
5. 技能：419 能不能不重登就解鎖技能。用過渡規則給的閘門任務不在 503 裡，客戶端會不會拒絕那些技能（bridge_front.py:1133-1148）。
6. 任務戰鬥：CT 801 的回覆、計時器介面、重試提示。每場閘門戰鬥的進場場景編號。
7. 副本：通關變體 2 還是 3（bridge_front.py:2937）。
- 任務 14 的盤點結果（12 月 11 日 19:31，在 main 的 work/codex/data-inventory/）：config 24 檔 1.6 MB，data 17512 檔約 1.06 GiB，state 391848 檔約 144.75 GiB。沒有私鑰、權杖、帳號或電子郵件形狀的命中。Codex 提議的上傳白名單是 8285 檔 556 MiB。主線啟動必讀的 config/dungeons 與 data/original-client 的物品表被列在「要擁有者決定」，原因只是找不到唯一的產生工具。主線還會讀 state/conversion-cache 裡各地圖的碰撞、標記與出生點，這部分太大，留在本機。上傳照任務 15 做，要擁有者貼出才算同意。
