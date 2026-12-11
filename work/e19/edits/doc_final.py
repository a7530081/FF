import io
PLAY = 'D:/Download/remake/docs/original-client-play.md'
PROG = 'D:/Download/remake/docs/progress.md'
sec = '''

## E19（續，2026-12-08）：擁有者點擊結果的修正、戰鬥節奏、全職業量表、天氣／坐騎／特性、副本 Director、任務接取

本節接在 E19 中途檢查點之後。實機都是零輸入批次（work/e16/live-batch.ps1，前綴 e19c、e19d；結果 work/e19/batch2-result.md、batch3-result.md），
每批結束時 0 監聽、無遊戲行程、0 非迴路連線。量測工具：work/e19/triage2.py（擊殺時間＝第一次玩家 Effect 到 DEATH，前端記錄）。

### 擁有者回報的 8 項
| # | 回報 | 原因（記錄行） | 修正 | 狀態 |
|---|---|---|---|---|
| 1 | Tab 選怪無效 | CT 3 有到，10 次都被規則以 invalid-living-target 拒絕：選的是未交戰的怪（play-1796683808-rules.log 23 起） | PlayerTarget 改走 territory-target（先交戰再設目標），保存玩家選擇，自動交戰優先選它（player-choice-target-v1，implementation_choice） | 程式與離線檢查；需點擊重測 |
| 2 | 賣東西錯格 | 商店 EventReturn 486 的賣出參數是 [2, 容器, 格]，舊碼當成 [2, 索引, 數量]；武器在兵裝庫 3500 被拒 | event_flow 依容器＋格賣出整疊（INFERRED），允許背包 0-3 與兵裝庫；RunService.ShopSell(容器, 格) | 離線（Quests.Checks 22/22）；需點擊重測 |
| 3 | 點任務只開雅雅凱且選了就關 | 沒有計畫的任務在同一毫秒 EventStart＋EventFinish；用戶端提供的是 65719（如何加入咒術士行會），不在 playable.json；Talk 目標是 layout instanceId | 65719／65880 納入；入會對話回傳 [7] 時完成 65719（不給報酬）；instanceId 解析；SwitchTalk 0x1F 走預設對話；無計畫任務改顯示 LogMessage 5784「無法顯示，尚未開放。」 | 實機量測：e19d-xq1 雅雅凱入會對話開啟並停在等待點擊（evidence/original-client/e19d-xq1-075.png）；選項與後續待點擊 |
| 4 | 以太之光共鳴沒有動作與詠唱條、城內傳送瞬間 | EventAction 19「共鳴」5 s（SHEET）；開啟本機詠唱條的封包未知（伺服器 ActorCast 對本機玩家無效，MEASURED） | 未修；列為缺口（需追 exe 的 EventAction 讀取點） | 未完成 |
| 5 | 藥水／食物瞬間生效 | Item 4551／4650 CastTimeSeconds 0（SHEET）：原版也是瞬發；藥水 Cooldowns 25 s；食物參數原本送 0 | 食物狀態 48 帶 ItemFood 列 173 為參數；藥水回復 = min(最大 HP 32%, 160)（ItemAction 1，SHEET） | 實機：e19b-own／e19d-own 物品使用被接受並送 835（滿血，回復 0） |
| 6 | 右鍵取消狀態不確定 | CT 104 有到（食物 48），前端只刪自己那份就返回，規則那份又補回 | 一律通知規則並先刪本地規則副本 | 離線檢查；需點擊重測 |
| 7 | 飛行後下不了坐騎 | 前端開了 141 飛行但規則 FlightZones 沒有，起飛被拒；自動交戰在騎乘中拉怪，規則強制下坐騎卻沒送封包給騎手；之後 CT 101 都回 not-mounted 只送 915 | 測試區也送 travel unlock-flight 給規則；not-mounted 視同已下馬並送 AC 930＋ACS 915；travel-update mounted 0 時送 AC 930；騎乘中不自動交戰 | 離線檢查；需點擊重測 |
| 8 | 怪一兩下就死 | 怪物 HP 用社群觀測值（Lv5 91）而玩家傷害約等於威力 | 新規則 original-front-monster-hp-v2（implementation_choice）：HP＝15 s × 模擬的同級單人 DPS（data/original-client/monster-hp-v2.json，Lv1-19 1111） | 實機量測（下表） |

同級單人擊殺時間（新角色 Lv1 對 140 星點栗鼠／花甲蟲，中位數）：before 為 e19-gla 與 E18 記錄（一擊或兩擊，約 0–2 s）。
| 職業 | run | 擊殺數 | 中位數 s | 範圍 |
|---|---|---|---|---|
| GLA | e19c-xgla | 13 | 12.2 | 11.8–21.8 |
| PGL | e19c-xpgl | 16 | 12.0 | 10.1–12.0 |
| THM | e19c-xthm | 13 | 10.6 | 10.0–28.9 |
| CNJ | e19c-xcnj | 10 | 12.7 | 10.0–35.2 |
| MRD | e19c-xmrd | 17 | 8.9 | 7.7–12.0（低於 10 s） |
| ACN | e19c-xacn | 13 | 10.1 | 10.0–10.5 |
| ARC | e19c-xarc | 16 | 9.6 | 9.5–12.0（略低於 10 s） |
HP 表幾乎不隨等級變化，高等級帶完整技能時會變快（模擬 Lv50 THM 約 7 s）；EXP 每分鐘約降為 1/8；群怪時 THM 偏危險。這些是後續 v3 的工作。

### 全職業量表（ActorGauge 987，gauge_wire.py 依 work/lane-gauges/gauge_wire.json 表驅動）
| 職業 | 已編碼欄位 | 實機（e19c，setlevel 階段） |
|---|---|---|
| THM/BLM | 計時 u16、星極/靈極、靈魂之心、通曉、旗標 | THM Lv1→35：靈極 ff、星極 01→03 實機送出；畫面 e19c-xthm-072.png 量表與大火焰詠唱 |
| GLA/PLD | 忠義 @2 | GLA Lv1-35 全零（職業前沒有資源） |
| MRD/WAR | 獸魂 @2 | MRD 全零 |
| CNJ/WHM | 百合計時、百合、血百合 | CNJ 全零 |
| ACN/SMN | 以太超流 @9 | ACN Lv15：@9 = 02 → 01（實機送出） |
| SCH | 以太超流 @2、妖精 @3 | 未實機 |
| ARC/BRD | 詩心 @6、靈魂之聲 @7 | ARC 全零 |
| 其他 14 職 | 零量表（缺口） | 未實機 |
登入後對所有有量表的職業送零量表（BLU、生產採集不送）。工作與特職階段（PLD/WAR/WHM/SMN/SCH/BRD）需要轉職任務，未實機。

### 其他（零輸入實機）
- 近戰：e19c-xgla 連續戰鬥 216.7 s，最長間隔 7.53 s 發生在 setlevel 測試輔助（離場再入）；e19c-xpgl 同類。
- S152：e19c-xs152 最長戰鬥 66.4 s（怪物 HP v2 之後一群很快清完，移動間隔 > 5 s 被切開），最長 GCD 間隔 10.2 s，隊友卡層回位 3 次，玩家與隊友 0 死亡；OF_PREPULL=1（e19c-xpre）最長間隔 4.1 s、prepull 6 次。
- 副本 Director（OF_DUTY=1，duty_director.py）：e19d-xdir 進沙斯塔夏溶洞 1036，用戶端回 CT 808 與 CT 801 p1 0（director 建立），聊天出現「任務開始」與副本區、畫面出現「開始！」橫幅與任務情報（e19d-xdir-090.png）；計時器、通關演出、寶箱未在已看的畫面確認。
- 天氣：預設開，InitZone 依 TC WeatherRate、每 1400 s 邊界送 233（e19c-xwea WEATHER 7 行）。
- 坐騎：解鎖清單（PlayerSetup 0x2cc＋ACS 903）、速度階段連結改編（任務完成→UnlockLink）預設開，ACS 928 實際速度選用（OF_MOUNT_SPEED）；e19c-xmnt mount accepted、MOUNTSPEED 8 行。
- 飛行：改為預設開，區域由規則的飛行狀態決定（OF_FLIGHT=0 關）；e19c-xwea 登入 flight state、ACS 165。
- 特性任務：達到等級時把 Trait.Quest 標在 503（改編），之後重送 UpdateClassInfo。
- 多人坐騎座位（OF_PILLION，e19c-f6）：auto-seat 2、seat accepted 1、dismount 2。

### 仍為選用與原因
- OF_SCENES_NEW、OF_QUEST_ALLOW_HANDOVER：入會對話已開啟，但選項回傳與交付視窗尚未經點擊證實。
- OF_DUTY：Director 開場已證實，通關／寶箱／離開畫面未確認。
- OF_DIVE、OF_PILLION、OF_PREPULL、OF_MOUNT_SPEED：數值或畫面未證實。

### 擁有者點擊清單（work/e19/Play-OwnerTest.cmd；依價值排序）
1. 咒術士行會找雅雅凱，選加入。看：是否出現完成訊息、之後能接 65880。記：選項文字與結果。
2. 接 65880 後交給可可比格。看：交付視窗按確認後是否關閉、任務是否完成、報酬是否可選。
3. 其他任務 NPC（伊拉斯馬斯、加加庫塔）：看是否出現「無法顯示，尚未開放。」而不是無聲關閉。
4. 戰鬥中按 Tab 換一隻還沒打的怪。看：下一招是否打你選的怪。記：幾秒內改打。
5. 同等級怪自動戰鬥。記：一隻怪大約幾秒打死、自己剩多少血；拉到兩三隻時是否危險。
6. 商店：賣栗鼠肉、賣柔軟毛皮、賣剛買的武器。看：賣掉的是你點的那格、整疊賣出、金錢正確。
7. 吃水煮蛋，再右鍵取消進食狀態。看：狀態有無數值、取消後不再跑回來。
8. 受傷時喝藥。看：回復量（應為最大 HP 32%，上限 160）與 25 秒冷卻。
9. 141 召喚坐騎起飛後降落，再按坐騎鍵或「下坐騎」。看：能否下坐騎；騎乘中角色不再自動拉怪。
10. 登錄新的以太之光。記：有無動作與詠唱條（目前已知沒有，記錄原版應有的樣子即可）。
11. 天氣：記錄進場時天氣與在遊戲中等待 20 分鐘左右是否變化。
12. 登出再登入。看：仍回選角、角色回到原地。
記錄方式同前：項次、看到什麼、時間；異常請截圖。
'''
with io.open(PLAY, 'a', encoding='utf-8', newline='') as f:
    f.write(sec)
prog = '''

## 2026-12-08 原版用戶端路線 E19（續）：擁有者點擊回報修正、怪物 HP v2、全職業量表、天氣／坐騎／特性、副本 Director、入會任務

- 擁有者 8 項：Tab 選怪（territory-target＋玩家選擇優先）、商店賣出（容器＋格）、任務接取（65719/65880、instanceId、SwitchTalk、無計畫提示）、食物參數、右鍵取消狀態、下坐騎同步、怪物 HP v2（同級單人擊殺約 9–13 s 實機量測）；以太之光共鳴動作仍缺。
- 新增：gauge_wire.py（21 個量表類別表驅動）、weather_front.py（TC WeatherRate）、坐騎解鎖清單與速度階段連結、特性任務 503 標記、飛行預設開、duty_director.py（ACS 100／834／AC 109／寶箱）。
- 零輸入實機：e19c（15 run）、e19d（6 run），結果 work/e19/batch2-result.md、batch3-result.md；雅雅凱入會對話開啟（e19d-xq1-075.png）、副本「開始！」橫幅（e19d-xdir-090.png）、THM Lv35 量表（e19c-xthm-072.png）。
- 離線：前端 python 測試全過；套件 work/e19/suites-final。
- 下一步：擁有者點擊清單（docs/original-client-play.md E19 續節）、共鳴詠唱封包、量表的特職階段、怪物 HP v3（依等級與配裝）、副本通關畫面確認。
'''
with io.open(PROG, 'a', encoding='utf-8', newline='') as f:
    f.write(prog)
print('ok')
