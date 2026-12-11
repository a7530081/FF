# E17: append the E17 section to docs/original-client-play.md and an entry to docs/progress.md (UTF-8, keeps existing bytes).
import os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
suite = open(os.path.join(ROOT, 'work', 'e17', 'suite-lines.txt'), encoding='utf-8').read().strip()
play = r'''

# E17（2026-12-07）：792 保留伺服器狀態位、飛行／潛水／多人坐騎座位（全部預設關、全部離線，沒有實機）

> **本輪沒有啟動用戶端、沒有送出任何輸入、沒有喚醒或查詢螢幕、沒有電腦操控。** 本節所有新行為都是「code only, never run live」。依據：`work/lane-flight/findings.md`、`proposal.md`（靜態分析，未實機）。標記：**MEASURED**（離線測試）／**MEASURED-STATIC**（exe RVA 或資料表列）／**INFERRED**／**REF-unverified**（Kawari 版面，TC 未見過）。

## 1. 任務狀態

| 任務 | 狀態 | 內容 |
|---|---|---|
| 1 792 保留位元（預設生效） | 完成 | `bridge_front._conditions_release` 以 byte0 重建後，再 OR 入 `cond_held` 中的位元 47（InFlight，byte 5 0x80）、50、51（Diving，byte 6 0x08）（MEASURED-STATIC 位元對應）。預設沒有任何路徑設這些位元，輸出與 E16 逐位元相同（MEASURED：golden 與並排比對）。持有位元變更時以 `hold_update` 送出，不受 `OF_EVENT_COND_RELEASE=0` 影響。 |
| 2 飛行 `OF_FLIGHT=1` | 完成（code only） | 登入：`zone_c.burst_a` 先向規則要 `flight-state`（`TravelHost.FlightSync`），再送 PlayerSetup（完成的風脈組旗標 0xa2／0x99c 與各風脈位元 0x99f）與 InitZone（開放區 flags \|= 0x10，MEASURED-STATIC 0x820141）。換區：`zone_change` 依快取的開放清單重算 0x10；副本 InitZone（`_initZone`）一律不設。區內中途解鎖（66060 完成、`travel unlock-flight`）→ 新的 `flight-state` → ACS 165 {1}（或 {0}）＋ quest-sync 重送 503。503 在封包層加入坐騎的 MountFlyingCondition 任務（TC 7.3 只有 66060「超越幻想，究極武器」），不改任務鏡像、不改存檔。CT 616：記錄、標記飛行；有乘客時設位元 47，下坐騎／被迫下坐騎／傳送／換區／乘客全下時清除。 |
| 3 潛水 `OF_DIVE=1` | 完成（code only，回覆 REF-unverified） | PlayerSetup UnlockLink 340（byte 0x38d bit 0x10，MEASURED-STATIC 閘門 0x1721163）。用戶端 599（下潛）／220 action 0x25f（上浮）→ 規則 `water`（`fromFlight` 只在此開關下送，可從飛行中下潛）→ 接受後送 PrepareZoning 474（同地圖、warp 26、載入特效 474／483）＋ ActorSetPos 937（warp 26、arg 2、目標座標）；下潛設位元 51、上浮清除。**5 秒安全釋放**：收到 599／220 時就起計時（世代標記）；5 秒內用戶端沒有回報目標 3 m 內的位置、規則拒絕或沒回答，就送 937 warp 0 回原點、ACS 200 淡入、792 清除位元 51。 |
| 4 多人坐騎 `OF_PILLION=1` | 完成（code only，順序 INFERRED） | 以 `flight_packets.board_steps` 取代 E14 上座：乘客 AC 89 {駕駛}、駕駛 ACS 400 {seat0, 乘客}、乘客 AC 2 {10, seat0+1}、乘客 814 {駕駛的坐騎列}。座位 0 起算＝規則座位−1，上限為 exe 讀出的 ExtraSeats（`flight-e17.json`）且 < 7。騎乘被接受後自動依隊伍順序上座；座位不夠的隊友維持現有行為（自己的 814）。下座（下坐騎、戰鬥強制下坐騎、傳送、換區）用 `alight_steps` 反向（814 {0}、AC 2 {1}、ACS 401；REF-unverified，findings 寫 {0}，依程式為 1）。 |
| 5 量測輔助＋批次 | 完成（只做 dry run） | `work/e17/flight_probe.py`（唯讀記憶體探針，`--self-check` 離線通過）；`run_e3.ps1 -FlightProbe`；`work/e16/live-batch.ps1` 新增 f1／f4／f6／f7（量測 1–7），`-WhatIf` exit 0（會拒絕：WinDisc）。TESTAID：`flight canfly 0\|1`、`flight current [row] [set]`、`flight state`、`flight cond47 0\|1`、`dive unlock`（只在任一 E17 開關開時才接）；`OF_FLIGHT_TEST_ZONES=141`（前端把這些地圖當作已開放）。 |
| 6 測試 | 完成 | `test_e17_flight.py` 60/60（含預設逐位元比對）；Travel.Checks +5（30/30）。 |

## 2. 開關（全部預設關）

| 開關 | 作用 |
|---|---|
| `OF_FLIGHT=1` | 規則端掛上 `flight-e17.json`（坐騎可飛旗標與飛行條件任務改用 exe 讀出的值：351 可飛，E14 的 mounts.json 只標 92）；前端如上第 2 列。 |
| `OF_FLIGHT_TEST_ZONES=141,…` | TEST AID：前端把列出的地圖當作已開放（量測 1 用），503 也加入 66060。規則端不知道，所以 CT 616 的 `fly` 會被規則拒絕（只影響規則狀態）。 |
| `OF_DIVE=1` | 如上第 3 列；規則端也掛上飛行資料。 |
| `OF_PILLION=1` | 如上第 4 列。 |

## 3. 解鎖規則（改編 implementation_choice）

- 一個 AetherCurrentCompFlgSet 的所有地圖，在主線里程碑任務完成時一次開放，不逐一收集風脈（`FlightUnlock`，`ClientTravel.cs`）。
- 只有 set 19（全部 17 張 ARR 野外，1 個風脈）有資料表連得到的任務：MountFlyingCondition 列 2＝66060。其他 set 沒有確認過的里程碑（缺口），只能透過 `ClientTravelState.FlightZones`（`travel unlock-flight`）開放；而且 E14 旅行資料只有 369 張 ARR 地圖，3.0 之後的地圖目前規則端一律不開放。
- 永不在副本內（`InDuty`）、永不在沒有風脈組的地圖（城鎮、副本實例）。
- 飛行開放後 503 把 66060 視為完成（只在封包，改編 b）。規則端起飛仍以存檔為準：未完成 66060 時 `flight-quest-missing`。
- 潛水解鎖隨 `OF_DIVE`（改編 d）。

## 4. 預設路徑不變的證明（MEASURED，離線）

- `work/e17/golden-default.json`：任何 E17 修改前由原始程式產生（PlayerSetup、登入與換區 InitZone、503、792 四種 byte0、E14 上座／下坐騎／騎乘、599/220/616 無封包）；`test_e17_flight.py` 在開關全關時逐項比對，13 項相同。
- 並排比對：同一情境（騎乘、上座、CT 616、599、220、戰鬥下座、下坐騎、兩次 792、503、`flight canfly 1`）在 `work/e17/premerge/` 的 E16 `bridge_front` 與新版各跑一次，封包與送給規則的訊息完全相同（`flight canfly 1` 仍以 command 轉給規則）。
- `zone_c.burst_a` 登入封包與 E16 版本逐位元相同，且不送 `flight-sync`。
- .NET：預設 `TravelCatalog` 沒有飛行資料、坐騎旗標不變（Travel.Checks）；`Water` 預設呼叫不變；`flight-sync` 只有 OF_FLIGHT 前端會送。

## 5. 工程檢查（`sh work/e14/run-suites.sh work/e17/suites-final all`；`work/e17/suites-final/logs/summary.txt`）

SUITE_LINES

另：`sh work/original-front-build.sh test` BUILD OK、SELFTEST 47/47；`work/lane-flight/flight_packets.py` 自檢 11 ok；`work/e17/flight_probe.py --self-check` ok；`live-batch.ps1 -WhatIf` exit 0。

## 6. 擁有者清單追加（接在 E16 第 6 節之後；每步截圖，交回 `play-<時間>-front.log` 與 `-rules.log`）

17. 執行 `work\e16\live-batch.ps1 -Only f1,f4,f6,f7`（零輸入，約 9 分鐘），交回 `live-batch-result.md` 與 `logs\e16-f*-flight-probe.txt`。（首次實機）
18. 量測 8：`OF_FLIGHT=1`，先 /say 或控制檔 `travel unlock-flight 141`（或完成 66060），在 141 騎可飛坐騎（如 專屬陸行鳥）後按跳躍升空：紀錄應出現 `FLIGHT client CT 616`；`OF_PILLION=1` 載隊友時看乘客是否一起飛（位元 47）。（首次實機）
19. 量測 9：降落後在空中嘗試下坐騎：應顯示不能在空中下坐騎的訊息（ACS 915 模式 2）；落地後確認沒有降落封包、位元 47 只在下坐騎後清除。（首次實機）
20. 量測 10：`OF_DIVE=1`，到可潛水的水域下潛（規則端目前沒有服務 613 紅玉海，需先加入地圖與 TERRITORY_MAP；ARR 野外可能沒有可潛水域）：紀錄 `DIVE client 599`、回覆 474＋937；若卡住，5 秒後應自動回到原點；上浮抓 220（0x25f）。（首次實機，可能無法執行）

## 7. 缺口（依優先順序）

1. 全部沒有實機；批次腳本在只有 WinDisc 時拒絕。
2. 潛水回覆（474 warp 26＋937）只有 REF 版面；TC 937 旋轉量化與 warp 26 是否被接受未知；安全釋放的效果也未知（INFERRED）。
3. 沒有降落訊號：位元 47 在降落後仍保留到下坐騎；規則端 `land` 從未被送出。
4. 乘客順序與 AC 2 {1}／814 {0} 下座為推論；BattleNpc 隊友能否通過 0x866880 的 +0x22e8／ObjectKind 檢查未知（量測 5、6）。
5. 3.0 之後的地圖不在旅行資料，也沒有確認過的里程碑任務；`OF_FLIGHT_TEST_ZONES` 只改前端。
6. `OF_DIVE` 時 599／220 仍在 `zone_c` 記一次 UNHANDLED（只是紀錄）。
7. 可潛水的水域（WaterRange 版面資料）沒有掃描；規則端以 diveAllowed=true 接受。

## 8. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/original-client-run/bridge_front.py` | 792 保留位元；`Link.request_flight`；`r_flight_state`；CT 616／599／220；潛水安全釋放；乘客座位；503；TESTAID |
| `work/original-client-run/zone_c.py` | 登入 flight-state、PlayerSetup／InitZone（只在開關下） |
| `work/original-client-run/flight_front.py`（新）、`test_e17_flight.py`（新） | 前端封包組裝；測試 |
| `work/original-client-run/run_e3.ps1` | `-FlightProbe` |
| `src/Reimagined.Runs/ClientTravel.cs`、`RunService.Travel.cs` | `FlightData`、`FlightUnlock`、`WithFlight`、`FlightSync`、`Water(fromFlight)` |
| `src/Reimagined.OriginalFront/TravelHost.cs`、`Program.cs` | `flight-sync`、開關下掛飛行資料 |
| `tests/Reimagined.Travel.Checks/Program.cs` | +5 |
| `data/original-client/travel/flight-e17.json`（新） | 由 `work/e17/build_flight_data.py` 自 lane-flight 資料產生（來源雜湊在檔內） |
| `work/e16/live-batch.ps1`、`README-live-batch.md` | f1／f4／f6／f7 |
| `work/e17/` | `golden-default.json`、`golden_cases.py`、`make_golden.py`、`premerge/`、`flight_probe.py`、`s_lookup.py`、`s_uistate.py(.txt)`、`patch_live_batch.py`、`suites-final/` |
'''.replace('SUITE_LINES', suite)
prog = r'''

## 2026-12-07 原版用戶端路線 E17：792 保留伺服器狀態位、飛行／潛水／多人坐騎座位（全部預設關、全部離線）

細節：`docs/original-client-play.md` E17 節。

**沒有實機：** 沒有啟動用戶端、沒有輸入、沒有喚醒螢幕；新行為全是 code only, never run live。

**改動（工程）：** `_conditions_release` 保留位元 47／50／51（預設不設，輸出不變）。`OF_FLIGHT=1`：InitZone 0x10、ACS 165、503 加 66060、PlayerSetup 風脈位元、CT 616 與乘客的 InFlight；解鎖規則改編為主線里程碑（ARR set 19 ← 66060），永不在副本內。`OF_DIVE=1`：UnlockLink 340、599／220 → 474＋937（REF-unverified）、Diving 位元、5 秒安全釋放。`OF_PILLION=1`：0 起算座位、board_steps／alight_steps。量測 1–7 的唯讀探針與批次 f1／f4／f6／f7（只做 dry run）。

**預設不變：** golden（E17 修改前產生）13 項、與 E16 前端並排比對、登入封包逐位元相同（MEASURED，離線）。

**工程檢查：** SUITE_SHORT

**下一步：** 擁有者執行 `live-batch.ps1 -Only f1,f4,f6,f7` 與 E17 第 6 節的量測 8–10；依結果修正潛水回覆與乘客順序；為 3.0 以後的地圖補旅行資料與里程碑。
'''.replace('SUITE_SHORT', open(os.path.join(ROOT, 'work', 'e17', 'suite-short.txt'), encoding='utf-8').read().strip())
for name, text in (('original-client-play.md', play), ('progress.md', prog)):
    p = os.path.join(ROOT, 'docs', name)
    raw = open(p, 'rb').read()
    nl = b'\r\n' if raw.count(b'\r\n') > raw.count(b'\n') // 2 else b'\n'
    add = text.encode('utf-8').replace(b'\n', nl)
    if b'E17' in raw and ('E17' in text.split('\n')[2]) and raw.find('# E17（2026-12-07）'.encode('utf-8')) >= 0 and name == 'original-client-play.md':
        sys.exit('already appended: ' + name)
    open(p, 'wb').write(raw.rstrip(b'\r\n') + nl + add)
    print('appended', name)
