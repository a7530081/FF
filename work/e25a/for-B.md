# E25-A -> E25-B notes

## 已完成（A 端）

- R6 副本通關推進任務：Program.DutyAnswer 在 clear award（op event, action award）時呼叫 `questHost.Handle(quest-op duty-cleared {cfcId})`，把結果 `updated` 的每個 entry 以 `{"type":"quest-update","entry":...}` 送前端（event_flow 的 quest-update 路徑送 UpdateQuest）。規則記錄 `DUTY quests duty-cleared cfc <n>: <k> quest entries advanced`。工程驗證：self-test；實機：E25 dsasdir 批次的通關（見 docs/original-client-play.md E25）。
- 沒有新增 capability：SUPPORTED_CAPABILITIES／FrontServedCapabilities 未變（instance-entry 只在有導演的副本可玩；目前只有沙斯塔夏 cfc 4 有 director-4.json）。
- R8 隊友數值：E25-A 在 Program.ApplyCompanionStats 接 `RecommendedGear.Load/For/Stats`（`COMPANION gear <job> Lv<n> set<k> items=... out=... hp=...`，OF_COMPANION_STATS=0 關閉）。外觀（ModelMain/Sub 與部位模型）尚未接：待查前端 companionLook 的欄位對應，列為 E25 未完成。

## 尚未接（A 端，依序）

- R1/R2 任務 EObj 互動與區域抵達、R3 0x35、R4 情感動作 target 格式、R5 任務戰鬥導演、R7 場景號量測：本輪未做（A 本輪專注副本導演、怪物技能與返回凍結）。

## 給 B 的觀察

- 副本內隊伍輸出（同步 18 級）對 Kawari planmap 的首領 HP（銳牙夸爾 3828）過低：self-test 量到約 11 點/秒，12 分鐘打不倒。A 暫以 OF_DUTY_PLACEMENT_HP_SCALE=0.35（implementation_choice）縮放副本配置 HP；隊友／玩家在等級同步下的輸出校準屬於數值管線，請 B 評估（玩家 THM Lv24 的 k=0.0816、隊友 Stone 每發約 16–18）。

## E25-A 後段（2026-12-09）

- 隊友等級同步：Program.ApplyCompanionStats 現在把隊友等級夾在目前區域的 FieldWorld.LevelSync（副本同步等級）之下，再取 RecommendedGear 套裝（e25-dsasdir2 量到隊友在 Lv18 同步的沙斯塔夏仍用 Lv44 套裝、out 1.47、HP 2313，首領 13–18 秒倒下）。隊友的技能組（run kit）是否也照同步等級，A 沒有查，請 B 在規則端確認。
- 副本配置 HP 縮放 0.35 仍是暫定；batch 4（e25-dsasdir3）的首領存活秒數會寫在 docs/original-client-play.md「E25-A」第 5 節，供 B 校準。
- 已依 E25-C for-A 第 6 節把 work/original-client-run/test_event_flow.py 的任務數改為 164（62/62）。
