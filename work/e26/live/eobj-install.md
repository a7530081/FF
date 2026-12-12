# E27 事件物件點擊與試驗任務一起安裝（eobj-install）實機步驟（由擁有者操作）

狀態：本檔內容只經過工程檢查（Python 與 .NET 測試），**沒有任何一項在遊戲裡跑過**。代理人沒有啟動遊戲、前端或規則端。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論；OPEN＝未知，要靠這次實機回答。工程說明：docs/original-client-play.md 的「E27 eobj」。規格：work/e26/specs/wp-handover-eobj.md 的 WP-B（B-3 載體表、B-4 要記的七項）。
既有的 65913 步驟（work/e26/live/stations.md 第 3 節）照樣適用；本檔只補「兩個任務一起裝（S1／S2）」、66003 的步驟，以及新的記錄行與載體子開關。

## 0. 準備

1. **先重建規則端**（QuestTrial.cs 改了：每個試驗檔先單獨載入，壞掉的檔只拒絕它自己），指令同 work/e26/live/00-merged-checklist.md 第 0 節第 1 點。
2. 用存檔副本（放在 `state\original-client-runs\<名稱>` 底下，`setlevel` 才能用），啟動時 `-State <副本資料夾>` 照樣傳給 Play-Trial.cmd。
3. 啟動前可先跑檢查工具，確認要裝的任務、要開的開關與測試輔助（只讀檔，不改任何東西）：

```
work\original-client-study\venv\Scripts\python.exe -I -B -X utf8 work\e26\tools\check_trial_install.py S1
```

4. 同一個 PowerShell 視窗、啟動**之前**設定（`OF_SCENES_NEW=1` 已由 Play-Trial.cmd 設定；`OF_QUEST_TRIAL` 前端與規則端都讀，其他只有前端讀）：

```
$env:OF_QUEST_TRIAL='65913,66003'
$env:OF_QUEST_EOBJ='1'
$env:OF_QUEST_TEST_AID='1'
$env:OF_OWNER_TEST='1'
$env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

這一輪**不要**設 `OF_QUEST_EOBJ_CARRIER`（第 4 節才用）。

## 1. 啟動後先看記錄

| # | 看哪裡 | 預期（INFERRED） | 要記下 |
| --- | --- | --- | --- |
| 0 | 規則端記錄開頭 | `QUEST TRIAL: 65913 蒼月茸的威脅 added`、`QUEST TRIAL: 66003 芳香的陸上勇者 added`、`rules load ... playable.json + 65913,66003`；**沒有** `rejected` | 這幾行原文；若有 `rejected: ...` 就把整行回報（代表該試驗檔讓規則端載入失敗，其他任務仍可用） |
| 1 | 前端記錄 | `TRIAL quest 65913 ... added`、`TRIAL quest 66003 ... added`、`STATION quest 65913 ... waived`、`STATION quest 66003 ... waived` | 原文 |
| 2 | 前端記錄（第一個客戶端封包之後） | `EOBJPROBE on (OF_SCENE_PROBE=1): ...` | 有沒有出現 |

## 2. S1：65913 與 66003 一起裝，各點一次物件

先做 65913（照 work/e26/live/stations.md 第 3 節第 1–5 步：`/say setlevel 10`、`/say questgrant 65912`，148 歐夏・嘉布 1000435 (-127.0, 4.1, -44.3) 接任務，蒼月茸 ×4：(-189.2, 30.4, -98.8)、(-164.1, 23.0, -86.2)、(-151.2, 14.4, -73.0)、(-169.3, 18.6, -72.1)，回報 希歐多爾 1000436 (-193.2, 56.3, -116.5)）。
再做 66003「芳香的陸上勇者」（134，MEASURED-static：npcs/134.json、definitions-e25d.json）：

| # | 做法 | 預期（INFERRED） | 要記下 |
| --- | --- | --- | --- |
| 1 | `/say setlevel 5`（已 5 級以上可略）、`/say questgrant 66002`（前置任務不在 playable.json，測試輔助標成完成、不給報酬）。 | 聊天欄回覆成功 | 回覆原文 |
| 2 | 134 加肯特 1002627 (203.4, 111.7, -213.9) 接任務。 | 接任務場景，日誌出現任務 | 規則端 `quest-result accept` |
| 3 | 找 羅特威達 1002629 (52.8, 64.5, -185.7) 對話。 | 任務進到 seq 2，目標「獲取潮濕的黑土」0/3 | 規則端 entry（seq 2） |
| 4 | 三個「潮濕的黑土」：2001237 (-129.4, 46.7, -192.5)、2001238 (-121.8, 46.0, -210.8)、2001239 (-132.9, 45.4, -228.9)。每個點一次。 | 各播一段場景（2／3／4），目標 1/3→3/3；第三個之後 seq 255 | 每一次都記第 3 節的七項 |
| 5 | 回報 佛茹阿爾 1002631 (0.0, 57.9, -308.8)。 | 只播報酬場景 94（交出黑土的交付視窗屬 WP-A，見 work/e26/live/trade-multi.md 第 2 節；這一輪沒開 `OF_QUEST_TRADE_MULTI` 就不會出現） | 報酬與記錄 |

## 3. 每個任務的「第一次點物件」都要記的七項（規格 B-4）

1. 物件有沒有畫出來、能不能選取（滑鼠移上去有沒有亮、Tab 選不選得到）。
2. 從點擊到下一個伺服器封包之間，前端記錄的原始 `IPC#<n> op=<操作碼> len=<長度>` 行（不論哪個操作碼）。
3. `EOBJPROBE ...` 行（新的，見下表），以及 `SCENEPROBE start ...` 行。
4. `station eobj:` 行（`target type N`、plan、`completesStep`）。
5. 有沒有施法條或任何動作。
6. 規則端 `quest-result interact accepted` 或 `refused: <原因>`。
7. 同一個物件再點一次（預期：前端再播一次場景，規則端回 `already-credited`，事件以結果 0 結束；這是已知缺口，記下即可）。

`EOBJPROBE` 行代表哪一種載體（規格 B-3）：

| 記錄開頭 | 載體 | 意思／下一步 |
| --- | --- | --- |
| `EOBJPROBE C1 talk ... handler=0x1....` | C1：Talk 766、事件編號＝任務編號 | 假設成立，什麼都不用加 |
| `EOBJPROBE C2 talk ... handler=` 不是 0x1 開頭 | C2：Talk 766 但事件編號是別的 | 第 4 節加 `handler-any` 重做 |
| `EOBJPROBE C3 action-result ...` | C3：953 | 第 4 節加 `953` 重做 |
| `EOBJPROBE C4 emote ...` | C4：994 | 第 4 節加 `994` 重做（規格認為不可能，出現就回報） |
| `EOBJPROBE C6 range ...` | C6：範圍事件 | 不是點擊載體；回報原文 |
| `EOBJPROBE C7 select CT 3 object ...` 接著 `followed by <種類>` | 選取後客戶端有送事件開始 | 看 `followed by` 後面是哪一種 |
| `EOBJPROBE C7 select ...` 接著 `no event start within 5 s` | C7（只選取）或 C8（什麼都沒送） | 第 4 節加 `select`（測試輔助）重做；同時試 `OF_QUEST_EOBJ_SPAWN=1`（stations.md 第 3 節表格最後幾列） |
| `EOBJPROBE C7/C8 after select ... undecoded op=...` | 選取後出現一個沒解碼、但內容含物件或任務編號的封包 | **把這一行原文回報**：可能是未知的載體 |
| `EOBJPROBE C7 select ... unknown layout object` | 選到的物件不在任何配置表或 Level 列 | 回報原文（物件編號），這代表資料缺口，不是點不到 |
| 都沒有 `EOBJPROBE`，連 `C7 select` 也沒有 | 點不到（沒選取）或物件沒畫出來；選到的是 NPC 或戰鬥對象時也不會有 | 回報第 1 項；看 `IPC#` 行與 `CT3 target ...` 行 |

C5（使用事件道具）目前找不到客戶端送出的位置，不會有記錄行。

## 4. 只在第 3 節找出非 C1 載體時才做：載體子開關（新的存檔副本）

在第 0 節的開關之外再加一行，再照第 2 節重做該任務（值可用逗號列多個；`all`＝953、994、handler-any，**不含** `select`，要用 select 必須明寫；建議一次只開一個；沒有 `OF_QUEST_EOBJ=1` 時完全不起作用）：

```
$env:OF_QUEST_EOBJ_CARRIER='953'          # 或 handler-any、994、select
```

| 子開關 | 做什麼（INFERRED） | 要記下 |
| --- | --- | --- |
| `953` | 953 開始事件且目標是任務物件時，用同一個事件類型（18）開事件並播該物件的場景，完成後送 `interact` | 場景有沒有播、`station eobj carrier C3` 行、規則端回應 |
| `994` | 同上，事件類型 2 | 同上（`carrier C4`） |
| `handler-any` | Talk 的事件編號不是任務時，先結束那個事件，再由伺服器開該物件所屬任務的事件 | `carrier C2 handler-any` 行；有沒有畫面閃一下或卡住 |
| `select` | **測試輔助**：選取任務物件（CT 3）時，由伺服器直接開該任務的事件（和 `travel evtalk` 同樣的做法；同一物件 3 秒內不重複） | `carrier C7 select` 行；場景有沒有播；若規則端回 `already-credited` 也記下 |

## 5. S2：再加 65938（另一個存檔副本，S1 做完之後）

```
$env:OF_QUEST_TRIAL='65913,66003,65938'
$env:OF_QUEST_EOBJ='1'
$env:OF_QUEST_EVENT_ENEMIES='1'
$env:OF_QUEST_TEST_AID='1'
$env:OF_OWNER_TEST='1'
$env:OF_SCENE_PROBE='1'
.\Play-Trial.cmd -State <副本資料夾>
```

`OF_QUEST_EVENT_ENEMIES` 前端與規則端都讀。規則端記錄要有三個 `QUEST TRIAL: ... added`，沒有 `rejected`。65938「土地的希望」：`/say setlevel 10`、`/say questgrant 65933`，134 維爾克里特 1003239 (-283.7, 10.6, -249.3) 接任務；之後照 work/e26/live/stations.md 的 65938 步驟。它的物件（多實玉米幼苗 2001255 等）在 seq 1 都不完成步驟，點了只記第 3 節的七項。

## 6. 反向測試（新的存檔副本）

| # | 開關 | 預期 | 要記下 |
| --- | --- | --- | --- |
| 1 | 第 0 節，但**不設** `OF_QUEST_EOBJ` | 65913、66003 已裝入但不出現在可接清單（前端沒有 `STATION ... waived`） | 前端記錄 |
| 2 | 第 0 節照設 | 65915、65938、66207 都不在可接清單（沒有列在 `OF_QUEST_TRIAL`）；若用控制檔的測試輔助 `questop accept 65915 1000436`（寫進 play-control.txt）硬接，規則端回 `unknown-quest` | 拒絕那一行 |

通過標準：第 1 節沒有 `rejected`；兩個任務各至少有一次第 3 節的完整七項記錄；能說出是哪一個載體。其他一律 OPEN，結果回傳時一併記下。
