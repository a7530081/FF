# 副本／任務戰鬥／過場／倒地／經驗：靜態分析結果（2026-12-07，未實機）

由離線分析線回報、主線代為存檔。只分析 exe 副本與本機參考；無啟動、輸入、連線。
標記：MS＝靜態量測（exe RVA 或表列）；REF＝Sapphire／Kawari 原始碼（本版未驗證）；INF＝推論；UNK＝未知。
opcode 對應方式：vtable slot 順序（依 Sapphire 3.x 宣告順序）＋ e2 大小表。詳見 `opcodes.json` 與 `s1`–`s9` 腳本輸出。

## 共用機制（MS）
- ActorControl：AC／ACS／ACT 都進 0xa73d80，以 0xa811a4 跳躍表依 category 分派。
- Director 初始化鏈：
  1. AC 100 InitDirector：0xb6a240 → 0xb49810(handler, contentId, flags)。
  2. 玩家或地圖未就緒時用戶端會排隊，故可在進圖完成前送。
  3. 只有 handler 類型 0x8003（InstanceContent）、0x8004、0x800C 會成為 content director（+0x98），驅動計時器與副本 UI。
  4. 用戶端回 CT 801 DirectorInitReturn：p1=1 已存在；p1=2 無此類型工廠。
  5. 伺服器送 834 DirectorVars（slot 405，24 B）：+0 handler、+4 Sequence（存 Director+0x348，變動呼叫 vfunc 0x920）、+5 flags、+6 十二個變數位元組。
- AC 109 DirectorUpdate（0xb6a8e0）：
  - category ≥0x80000000 → 共用處理 0xb5b890；0x80000001＝SetBGM。
  - 其餘 → InstanceContent 處理 0x1895300：0x40000001 DutyCommence（p1＝時限秒，啟動計時 UI）；0x40000002 DutyComplete（p1＝BGM，之後 vfunc 0xbb0(p2) 通關演出）；0x40000003 p1=1 觸發 UI 事件 0x5a；0x40000005 滅團黑幕；0x40000006 重新開始。
- 其他 AC：101 TerminateDirector、106 SetEventState（0x99b570→0x855fc0）、130 SetContentClearFlag、131 UnlockInstanceContent、516 CutsceneSeen、87 TreasureScreenMsg、210 InstanceSelectDlg、170 ScreenFadeOut。
- 用戶端送出的 ClientTrigger（opcode 119）：801 DirectorInitReturn；808 DirectorTrigger（0xb573b0 p2=0x80000003；0xb57700.. p2=0x80000004 p3=0..3）；819 離開副本（0xb570e0，p1 u8）；816 EnterTerritoryEventFinished（REF 名）；200 {8} 返回據點／接受復活（0xa0fee0、0xa10992）；205 拒絕復活；307 SeenCutscene；500 Emote；2650–2654 Duty Support；830、832 未知。

## A. 副本生命週期
- MS opcode：822 SetupMapEffects64（136 B）、380 SetupMapEffects128（264 B）；106 DirectorMapEffect（16 B，TC 欄位順序 UNK，需讀 0xb6b8d0）；content-director 封包 295（24 B）、904（48 B）、356（64 B）意義 UNK。
- 寶箱族（slot 322–331）：240 CreateTreasure（112 B：+0 base、+4 entity、+8 layout、+0xe index、+0x10 state；0xa84920）；940 OpenTreasure（24 B：xyz、+0x10 entity）；338 LootRight；696 LootActionResult；307 TreasureOpenRight；970 OpenTreasureKeyUi；334 LootItems；926 TreasureFadeOut（8 B）。
- Content Finder 模組 0x2953570 擁有 server slot 11–22：447、196、260、871、241、388、539、120、178、725、730（名稱對應 UNK）。InitZone 會重設 CF 狀態（MS）。
- REF：開場場景旗標與參數；EnterTerritory 場景返回即 ReadyToCommence（Kawari）；入口圈以 AC 106 切換；首領牆以 LogMessage＋顯示／隱藏 EObj；等級同步 Sapphire＝AC 109 {0x00110001, 0x80000000, 1}，Kawari＝SyncMaxLevel 後重送屬性。
- UNK：0x40000002 與 0x40000003 哪個播通關音樂；Duty Finder 排隊與開寶箱的用戶端 opcode；TC 的等級同步載體；24 人聯盟隊伍列載體。
- 建議順序（直接換圖、跳過 Duty Finder）：
  1. 474 PrepareZoning → 916 InitZone（flags 0x80、instance id 與 CFC；0x10 關）。
  2. ACS 100 {(0x8003<<16)|InstanceContent 列, contentId, flags}。
  3. 用戶端 CT 801 → 834 DirectorVars、822 MapEffects（可能加 295）。
  4. 用戶端 EnterTerritory（client opcode 506，INF）→ EventStart 721（type 15）＋ EventPlay 場景 1（開場旗標）。
  5. 場景返回 → AC 109 {h, 0x40000001, 時限}，入口 EObj AC 106。
  6. 首領房：封牆（牆 EObj／106）。首領倒下：解封 → AC 109 {h, 0x40000002, ClearBGM} 及／或 0x40000003 {1}、AC 130、AC 131、DirectorVars sequence 遞增。
  7. 寶箱：240；玩家開啟 → 940 → 334（單人可直接入包）→ 926。
  8. 離開：用戶端 CT 819 或出口 EObj 選「是」→ AC 101 → 474＋916 回原圖 → ACS 200。
  9. 滅團：AC 109 0x40000005 → 重置位置 → 0x40000006。

## B. 任務戰鬥（多為 REF）
1. 任務場景選「是」→ 換圖。
2. AC 100 {(0x8006<<16)|QuestBattle 列} → CT 801 → 834。MS：0x8006 不是 content director，無自動計時 UI。
3. 進場：EventStart GameProgress（13）＋場景 60000 {0x40000}，Sequence=2。
4. 勝利：場景 60001 → 場景 6 → EventFinish 177 → 離開並推進任務。
5. 失敗／重試：失敗場景後 yes/no（0x8006 未驗證）。難度選擇在 EventReturn 參數。

## C. 過場與事件
- MS（專案事件文件已有）：EventPlay 502/221/647/588/764/349/626/946；EventStart 721；EventFinish 177；EventReturn 族 710/486/702/921/522/791/589/872 與 512（帶物品區塊的返回，用於交付）；Yield 147/335/…；字串 yield 895/775/454/639；Talk 766；ProcessEventPlay 0xb67d90。
- REF：Sapphire 旗標位（NO_DEFAULT_CAMERA 0x1 … DISABLE_SKIP 0x80000 … INVIS_COMPANION 0x80000000）；director 過場＝場景 3 參數 {cutsceneId, 1, 38, 1, 0}；Kawari 離開提示 params[0]==0 為「是」。
- UNK：跳過過場的返回（可能 CT 307）；伺服器如何開啟交付視窗；QuestCompletion 獎勵選擇的載體。
- 順序：EObj 對話 766 → 721 → EventPlay → EventReturn → 177。跨圖場景鏈 177 → 474/916 → 506 → 721（type 15）→ 下一場景。

## D. 倒地與復活
- MS：AC 14 Kill（0x8c1880）、AC 39 DeadFadeOut（0x8c1de0）、AC 81 RaiseAnimation（0x8c1e00）；用戶端 CT 200 {8} 接受返回／復活、CT 205 拒絕復活。
- REF：衰弱為一般狀態。UNK：CT 200 的 p1 是否區分返回與復活；哪個 Condition 位表示倒地。
- 順序：HP 0 → AC 14 → AC 39 → 用戶端 CT 200 {8} → 復活並換圖到返回點（或副本起點）、回復 HP、加衰弱。復活術改送 AC 81 不換圖。

## E. 經驗與升級
- MS（level_packets.py 已有）：AC 7 GainExpMsg、AC 43 UpdateUiExp、AC 10 LevelUpEffect、AC 9 ClassJobUpdate＋PlayerStats、AC 265 ActionLearnMsg、AC 41 ToggleUnlock。
- INF：任務經驗用同樣的 AC 7／AC 43。

## 零輸入實機量測（依序）
1. ACS 100（InstanceContent handler）→ 記 CT 801 的 p1；送 834 後讀 DirectorModule+0x98、Director+0x348。
2. AC 109 0x40000001 → 擷計時器與橫幅；0x40000002 對 0x40000003 A/B 比較哪個播通關演出。
3. 106 MapEffect 欄位順序變體打在已知牆 EObj → 擷圖。
4. 240 CreateTreasure → 寶箱是否顯示；再 940、926。
5. AC 109 0x40000005 → 0x40000006 → 擷黑幕。
6. ACS 100 類型 0x8006 → 確認無計時 UI。
7. 副本開場 EventPlay（Kawari 參數）→ 記 EventReturn opcode 與參數；清除 DISABLE_SKIP 再試。
8. 倒地：HP 0 屬性更新 → AC 14 → AC 39 → 擷提示。
需擁有者點擊：確認返回據點／接受復活、跳過過場、交付道具選擇、獎勵選擇、離開副本的「是」、開寶箱（除非伺服器端注入 Talk）。

## 最大未知
1. 0x40000002／0x40000003 哪個播通關音樂。2. 106 欄位順序與 295/904/356 的意義。3. 交付視窗開啟方式與獎勵選擇載體。4. 跳過過場的返回值。5. Content Finder／Duty Support 的 opcode 名稱（可用直接換圖避開）。6. 等級同步載體。7. 聯盟隊伍列。8. 開寶箱的用戶端 opcode。

## 對主線解鎖量的排序（INF）
1. EventPlay 旗標、EventReturn 處理、跨圖場景鏈（幾乎每步都用）。
2. 交付視窗（512）與獎勵選擇返回。
3. Director 初始化鏈（0x8006 任務戰鬥、0x8003 副本）。
4. 副本通關（AC 109、130、131）與離開。
5. 倒地／復活與寶箱屬體驗項，不擋進度。
