# 飛行／潛水／多人坐騎座位：靜態分析結果（2026-12-07，未實機）

由離線分析線回報、主線代為存檔。只分析 `work/original-client-run/game/ffxiv_dx11.exe` 副本（image base 0x140000000）與本機資料表；沒有啟動、輸入或連線。
標記：MS＝MEASURED-STATIC（有 exe RVA 或資料表列）；INF＝推論；REF＝取自 world-evidence-pack 內 Kawari 原始碼（未驗證，僅供名稱與版面參考）。
資料與工具：`mounts.json`（451 坐騎；351 可飛；20 有額外座位；僅列 198 的 FlyingCondition=3）、`territories-flight.json`（1234 地圖；47 有 AetherCurrentCompFlgSet）、`build_data.py`、`flight_packets.py`（自檢 11 ok）、`regen_dumps.py`（17 個關鍵函式）、`_lf.py`、`s1_gates.py`、`s2_dispscan.py`、`s3_callers.py`、`s9_sheet_probe.py`。

## 1. 飛行

用戶端閘門 GetFlightAllowedStatus 0x17222f0，回傳 0 才可飛（MS）。依序：
1. 無本機玩家 → 8。
2. 未騎乘（chara+0x678==0）→ 3。
3. 待下坐騎（0xa4e2d0）→ 2。
4. TerritoryInfo（0x27293f0）+0x1e/+0x1f/+0x20 → 1（用戶端地圖範圍旗標，伺服器管不到，INF）。
5. Mount+0x44 FlyingCondition==3 → 直接 0（只有坐騎 198）。
6. PlayerState+0x5e9（全域 0x2940c31）==0 → 4。**這是伺服器控制的「此地可飛」位元組。**
7. FlyingCondition==0 → 5；否則 MountFlyingCondition 列的任務（只測低字，0x17223d5）須在 QuestManager 完成表（0x295a0e0+0x2e0，測試 0xc6c500，MSB 先）否則 5。列 2＝任務 66060「超越幻想，究極武器」；坐騎 1「專屬陸行鳥」FlyingCondition=2，所以 503 完成清單要含 66060。
8. 有 Director（[0x295d9b8]）且 0x1661bb0 為假 → 7（副本內禁飛，INF）。

寫入 +0x5e9 的 SetCanFly 0x9e46a0（MS，4 個呼叫點、3 個來源）：
- InitZone flags 位元 0x10（0x820130–0x820141），**每次 InitZone 都重算**；目前 zone_c.py 預設 --initzone-flags 0x2，所以飛行一直關著。
- ACS 165 {p1=0/1}：執行期無條件切換。
- ACS 164（AetherCurrent，0xa7e3cf）：僅 p2==1（或 p6==1 移除路徑）時呼叫 SetCanFly(p4)。
- 未追：其他對 +0x5e9 的寫入（0x1392c4f、0x5b842d 等，基底暫存器不明）。
- PlayerSetup 不寫 +0x5e9（MS）。

風脈（MS）：
- ACS 164：p1 低字＝位元索引（列−0x2B0000）寫入 PlayerState+0x599（56 B）；p2==1 設完成旗標（set id＝p3>>24）；p3 位元 8..23＝ScreenImage；p5==1 說明視窗；p6==1 移除。
- PlayerSetup：0xa2 → PS+0x5d1（set 1–8）；0x99c..0x99e（set 9–32）；0x99f..0x9d6（各風脈位元）。
- IsAetherCurrentZoneComplete 0x9e42e0 不在飛行閘門內，只供介面／地圖。
- 資料表：2.0 所有野外共用 set 19（摩杜納 156 持有；1 個風脈 2818308，任務 70058）。3.0 之後各區有自己的 set（613 紅玉海＝8、818＝18、1187＝26）。

用戶端 → 伺服器：起飛送 CT 616（0x1722280，狀態 0 之後；起飛時間軸 0xfd3 本機播放，MS）；沒找到必需的伺服器回覆（INF）；位置照舊走 911／603；沒找到降落封包（CT 602–615 掃描，604/605/611/613/615 意義不明）。

狀態位（讀取點 MS、後果 INF）：
- MoveController.IsFlying 0x17066d0／IsDiving 0x1707270 只有在角色為模式 10（乘客）時才讀 Condition 77 InFlight（0x295b8dd）／81 Diving（0x295b8e1）；否則用 MoveController+0x40c（1 飛、2 潛）。
- 792 中的位元：cond 77＝位元 47（byte 5，0x80）、80＝位元 50（byte 6，0x04）、81＝位元 51（byte 6，0x08）。
- 用戶端沒有以常數設 77/80/81 的程式（MS）。
- 後果（INF）：駕駛飛行／潛水時伺服器要設 InFlight／Diving，乘客才跟著；**每個 792 都要保留這些位元。`bridge_front._conditions_release` 目前只重建 byte0 會把它們清掉——飛行啟用前要改。**

## 2. 潛水

閘門 0x1721100（MS）：
- 需 UnlockLink 340：PlayerSetup 0x363 區塊的 byte 0x38d 位元 0x10，或執行期 ACS 41 {340,1}。
- 必須正在飛行或游泳（chara+0x618 & 0x20）；水域與幾何判定在用戶端。
- 變身時 Transformation 表（id 315）+0x3b bit1 → 否則 7；Permission 列 151 → 6；chara+0x680&2 → 1。
- 不測任何 TerritoryType 位元組，故 diveAllowed 為 null（水域是版面資料 WaterRange，REF）。

用戶端 → 伺服器（MS）：
- 下潛：opcode 599（32 B，0x1720bf0）＝f32 旋轉 @0、目標 xyz @4、起點 xyz @0x10；時間軸 0x1376 本機播放。
- 上浮：opcode 220 WorldInteraction（32 B，0xa6eee0）＝action 0x25f @0、p1 量化旋轉、p2 是否找到調整點、xyz @0x14；時間軸 0x1378。
- 游泳：CT 608／609（意義 REF）。CT 614 {0}（潛水狀態 7）／{1}（上浮狀態 5），意義不明。
- 599、220 目前都不在 zone_c.CLIENT_HANDLED。

伺服器 → 用戶端（僅 REF，TC 未量測）：PrepareZoning 474 {同地圖、warp type 26、載入特效 474 下潛／483 上浮}，再 ActorSetPos 937 {u16 旋轉、u8 26、u8 2、u32、xyz}。TC 的 937 處理未反組譯，旋轉量化未驗證。不回覆時用戶端是否卡在轉場：未知。

## 3. 乘客座位

除註明外皆 MS：
- AC 89（由**乘客**角色發）：passenger+0x88＝駕駛 entity id（0xa335e0）。
- AC 2 SetMode（0x8bfc20）：+0x2354 模式、+0x2355 參數；模式 10＝RidingPillion（0x892110）。
- 814 Mount 由乘客發、帶**駕駛的**坐騎列 → CreateAndSetupMount 0x866880；列 < 0x1c3；chara+0x22e8==0 時只對 ObjectKind 2/3 且模式 10 者繼續；座位＝參數−1、上限 < 7（0x865c35／0x8664ac，表 0x20554d0）。
  - 同一條 +0x22e8 規則可能讓現有「NPC 自己騎一隻」的路徑對 BattleNpc 隊友無效（INF，待探針）。
- AC／ACS 400 {seat<7, actor id} → 0x29444e8+4 待定表；AC 401 清除；0xa331b0 待定→生效；0xa332d0 對找不到的角色送 CT 108（伺服器回覆或忽略，INF）。
- AC 928 → PS+0x768 浮點（意義不明）。0xa33430 是玩家自己要求搭別人：CT 106 {駕駛 id, 座位}，隊友搭玩家不需要。
- HasExtraSeats 0xa333a0：chara+0x1cd2&1、模式 4、Mount+0x51≠0。坐騎 151 ExtraSeats=3 → 乘客座位 0..2。
- E14 失敗原因（INF）：用了 1 起算的座位 3（越界）、沒送 AC 2 {10, seat+1}、沒由乘客送 814。
- 封包順序（INF；各封包作用 MS），`flight_packets.board_steps(owner, passenger, seat0, mount_row)`：
  1. 乘客 AC 89 {駕駛 id}
  2. 駕駛 AC 400 {seat0, 乘客 id}
  3. 乘客 AC 2 {10, seat0+1}
  4. 乘客 814 {駕駛的坐騎列}
  `alight_steps` 反向：AC 2 {0}、AC 401、清坐騎。

## 未知
- CT 616 是否需回覆；CT 604/605/611/613/614/615 與 AC 928 的意義。
- TC 937 版面與旋轉編碼；下潛／上浮回覆只有 REF。
- 降落訊號；911／603 是否帶飛行旗標。
- +0x5e9 的其他寫入者。
- CT 108 是否要回。
- BattleNpc 隊友能否通過 0x866880 的 +0x22e8／ObjectKind 檢查。
- 座位上限只量到 < 7。TerritoryInfo +0x1e..+0x20 的意義。
- 沒有任何實機觀察。
