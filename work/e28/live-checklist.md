# E28 live checklist (what to look at in game; one line per INFERRED behaviour, with the switch that selects the alternative)

## [目前集中實測清單](../codex/takeover3/live-batch-next.md)

2026-12-17 更新。下列 66086 流程已實測，保留舊步驟供日誌對照。

## 歷史行程

工程端先查既有紀錄、確認本機限制與試驗設定，按角色當前進度跳過已驗證部分。下方歷史清單供查證，不逐項重跑。經驗不足、練等、刻意失敗、重登均不列為測項。

| 到達條件 | 玩家只需操作 | 工程端同場核對 |
| --- | --- | --- |
| 還在 66207 交件 | 正常交件，順路重談已交的守衛一次，再回報 | 已交者是否單獨消標、重談是否重開交付、66086 是否開放 |
| 已到 66086 | 和穿袍子的少女交談，先選否，走一步，再談選是 | 詢問窗是否出現，取消後是否能動，重談後是否進場 |
| 進場成功 | 正常打完、回程、交任務 | 畫面是否可操作、敵人是否出現，回到中薩納蘭與任務結算是否一致 |

遇到第一個擋路的異常，告知大約時間和畫面即可，不要求重現或自行整理日誌。工程端依同場時間分辨在哪一步中斷，未到達的步驟維持 OPEN。只有當 66079 已有現成角色、設定且有獨立待證問題時才順帶測石碑。

[三城逐站開關、觀察與實機證據](../codex/takeover3/arr-cities/live-checklist.md) · [521 筆狀態](../codex/takeover3/arr-status/report.md)

Play-Trial.cmd 無額外變數的前置圖，從首任算起，烏爾達哈至第 3 站 66131、格里達尼亞至第 4 站 65737、利姆薩在首任前受阻。扣除首任及入門兩站即三城清單的第 1、2、0 站。這是離線上界，未證實新角連走。下一場優先確認烏城試驗 66207 的交件，再看 66086。

Launcher: Play-Trial.cmd (sets the trial defaults). Earlier sessions only establish the specific steps recorded in the city checklist.

## quest-var-sync (build-1, spec work/e28/specs/quest-var-sync.md; switch OF_QUEST_VARS=1 in Play-Trial.cmd)

- L1 66207 美味的慰勞品 (OF_QUEST_TRIAL=66207 OF_QUEST_TRADE_MULTI=1): after each guard's hand-over the marker over **that** guard disappears, the others stay. Alternative: `set OF_QUEST_VARS=0` (markers stay, as live3). INFERRED.
- L2 66207: talking again to a guard who already got his 黃昏捲餅 plays one short line (scene 3 / 6 / 9) and ends normally, no window. Alternative: `set OF_QUEST_VARS_RETALK=silent` (ends at once, as live3). INFERRED.
- L3 66003 芳香的陸上勇者 (OF_QUEST_TRIAL=66003 OF_QUEST_EOBJ=1): a collected 潮濕的黑土 stops glowing / no longer reacts to a click, and the journal item count rises 1/2/3. Alternative: `set OF_QUEST_VARS=0`. INFERRED.
- L4 item seeds on a hand-over outside trade-multi (65864 or 66164 at seq 255; 66297 seq 1 = 3): the trade window offers the item with the right count. Alternative: `set OF_QUEST_VARS_SEED=off`. INFERRED.
- L4b 66207 accept: the UpdateQuest after the accept carries UI8CH 3 (bytes `000030000000`); live3 showed all zero. If still zero, compare the QUESTVARS line with the packet log. No switch (logging only).
- L5 69393 (regression watch only): markers stay over the three sylphs until the third dance; after it, check whether 伊達 accepts a Talk. Not switched by this capability.
- L6 the `QUESTVARS slot .. quest .. seq .. vars <12 hex> named {...}` front line for every UpdateQuest matches what the journal shows.
- L7 rule 8, e.g. 66245 另類的招呼 / 66433 四大名門 / 66313 秘密企圖 / 66379: the step needs every NPC, the journal ticks each one, the sequence moves only after the last; a second talk to a done NPC does nothing. Alternative: `set OF_QUEST_VARS_COMPLETE=first` (the first NPC ends the step, the earlier rule). INFERRED.
- L8 66297 外來者的奮鬥 (deliver-item to three NPCs, needs OF_QUEST_ALLOW_HANDOVER=1 = Play-Trial): each of the three takes one hand-over, the step ends after the third. Alternative: `set OF_QUEST_VARS_COMPLETE=first`. INFERRED.
- L9 66284 橋上的證言 (new, needs 66283 done; test: `questgrant 66283`): offered by 希希巴魯 only with OF_QUEST_VARS=1; each merchant plays his own lines (scenes 2 / 4 / 6), a second talk plays 3 / 5 / 7, the ToDo shows 0/3 -> 3/3, the report is scene 8. Alternative: `set OF_QUEST_VARS=0` (quest not offered). INFERRED (speaker-pair scene mapping of the msq-b lane).
- L10 OF_QUEST_ALLOW_HANDOVER=1 in Play-Trial offers the 15 hand-over quests of playable.json (65839, 66004, 65916, 66094, 66155, 65808, 69396, 66297, 66310, 69403, 66414, 66497, 66516, 69414, 65906) through the legacy hand-over path (trade-multi off). live3 measured the 702 confirm [1, item, qty] only on 66003 with the trade-multi overlay on; check on one of these (e.g. 65839 預約的禮品) that the window opens, confirm advances and cancel ends cleanly. Alternative: REM the `set OF_QUEST_ALLOW_HANDOVER=1` line (the quests are not offered). INFERRED for this path.

## qb-entry-ct9003 (build-2, spec work/e28/specs/qb-entry-ct9003.md; switches OF_QB_PROMPT=1 OF_QUEST_BATTLE=instance OF_DUTY=1 OF_DUTY_WIRE=spawnid,acs-late in Play-Trial.cmd)

- Q1 66086 大霸王樹下 (Ul'dah Lv4; needs 66207 done, single-session settings in Q10): 帕帕夏恩 offers it; at seq 1 talk to 穿袍子的少女 (Central Thanalan, Level 3970361) -> her lines (scene 2), then the Yes/No window 「要開始「…」的戰鬥嗎？」 after the system text. Front log `QB PROMPT CT 9003 slot 0 kind 10 qb 37` then `QB PROMPT reply acs925 ...`. If no window: `set OF_QB_PROMPT_WIRE=reply=ipc748` (then ipc206, ipc845, ac921). INFERRED carrier; scene 2 on the NPC (not EObj 2001853) is INFERRED too (gap-data-1 HOOKS 2).
- Q2 dialog flag 1 (INFERRED): the window looks normal; note whether CT 823 appears in the front log. Alternative: `set OF_QB_PROMPT_WIRE=dialog=0`.
- Q3 Yes = EventReturn [1] (INFERRED): press 是; the front log shows `battle-enter` for QB37 and the zone-in to territory 270 follows. Record the raw op 710/486 params and any CT 823. If 是 is not recognised: `set OF_QB_PROMPT_WIRE=yes=ct823`.
- Q4 QB37 enemies (data-level binding, nameplate check OPEN): the nameplates read 布蘭伽 (boss) and 布蘭伽的隨從 (six). If a nameplate differs, note it and `set OF_QB_BIND=strict` (the battle is then closed again until the binding is fixed). INFERRED.
- Q5 instance zone-in (E27 spec wp-quest-battle.md L-2): loading completes in territory 270, the player can move, the time limit runs; after the win the character returns to 141 and the journal shows seq 255 (report to 帕帕夏恩, scene 6). Alternative: `set OF_QB_PROMPT=0` (quest not offered). INFERRED.
- Q6 No: press 否 -> the window closes, the player can move, the quest stays at seq 1 and the prompt is offered again on the next talk.
- Q7 refusal (INFERRED refuse=dialog): with the battle not served (e.g. `set OF_QB_BIND=strict` after accepting), press 是 -> the window closes, one system line, the player can move. Alternatives: `OF_QB_PROMPT_WIRE=refuse=ff` or `refuse=finish`.
- Q8 unlock (MEASURED-live recipe L5; EventFinish first INFERRED): a zone change while the window is open (TEST AID travel) leaves the player free. Alternative: `OF_QB_PROMPT_WIRE=unlock=recipe`.
- Q9 OF_DUTY=1 + OF_DUTY_WIRE=spawnid,acs-late are now on in every trial session (live3 B ran OF_DUTY=1 with spawnid,finder-log; acs-late is the documented instance-mode order and was not run live): watch the first normal dungeon entry for a changed InitDirector timing. Alternative: `set OF_DUTY_WIRE=spawnid` before the launcher.
- Q10 單場測試由工程端在啟動 Play-Trial.cmd 前設定 OF_ARR_LIVE_ULDAH=1，載入 66207 與多目標交付。依現有進度走到 66086，不使用任務跳關指令。未啟用此設定時，啟動器不會自動加入 66207。

## event-abort-cleanup (build-3, spec work/e28/specs/event-abort-cleanup.md; switch `set OF_EVENT_ABORT=late,pre,reopen,retry=10,death,prompt=15,cmd` in Play-Trial.cmd, off = `set OF_EVENT_ABORT=0`)

- A1 `pre` (INFERRED): talk to a quest NPC (or open any dialogue) and, while it is open, use a TEST AID `travel ...` / zone line. The new zone must load without a black screen and the player must move; front log `EVENTS abort pre: 1 open event(s) finished before the zone change`. Also try it once while a quest cutscene is playing (O3, the E24 black-screen precedent): after the load the screen must not stay black. With a quest-battle prompt open, qb_prompt closes it instead (`QB PROMPT closed before zone change`, Q8); event_abort then records it finished-pre, so `late` answers the client's 0x38 return (`EVENTS abort late handler ...`). Alternative: `set OF_EVENT_ABORT=late,reopen,cmd` (no pre).
- A2 `late` (INFERRED): as A1 with `pre` removed: the log must show `EVENTS abort late handler ... status 0x38` and FinishZoning (`BRIDGE ready -> rules (client FinishZoning)`) within a few seconds. Alternatives: `late=once`, `late-any`.
- A3 `reopen` (sequence MEASURED-live L5, trigger INFERRED): only for a dropped record (pre off): after the reload the log shows `EVENTS abort reopen handler ...`, the client's own "interrupted" message, then movement. Alternatives: `set OF_EVENT_ABORT_REOPEN_TARGET=orig`, `set OF_EVENT_ABORT_REOPEN_SCENE=<n>`, `reopen=all`.
- A4 `prompt=15` (INFERRED): only when qb_prompt does not answer the prompt (e.g. `set OF_QB_PROMPT=0` with OF_QUEST_BATTLE=prompt): the system text page closes within about 15 s and the stele/NPC can be clicked again; with qb_prompt answering, the Yes/No window must stay open as long as the player wants (no 15 s close). Alternative: `prompt=0` (off) or a longer value; `prompt-noct=<s>` for a prompt without CT 9003.
- A5 `death` (INFERRED): die while a dialogue is open (talk during combat): the Revive dialog must appear and, after the return, the player can talk again. Alternative: drop `death` from the list.
- A6 `/unstick` (MEASURED-live sequence L5): type `unstick` in chat while "occupied in event" (O4: chat may be blocked then; the control file `event unstick` is the fallback). The player must be able to move. Alternative: control `event unstick`.
- A8 `retry=10` (INFERRED, O2: whether the client accepts an EventFinish while it is still loading): if a zone change leaves the client loading for more than 10 s, the log shows `EVENTS abort EventFinish ... retry: no FinishZoning 10 s after the zone change`; note whether FinishZoning follows. Alternative: drop `retry=10` from the list.
- A7 rules HOLD diagnostics: if the client never finishes loading, the rules log prints `HOLD still waiting for the client after 30 s (last event-abort: ...)`, then every 60 s. Log only.

## E28 live3 #1 再次點擊（預設關閉）

- 保留 Q1–Q4。另測 OF_QB_PROMPT=1、OF_QB_PROMPT_WIRE=refuse=finish,retry=guard。未收到規則回覆而結束事件後，兩秒內重點同一物件，確認原計時器不會重播場景 1 或結束新事件。對照組改 retry=legacy。勿以輔助通關驗證副本。
- 66079 在現行 instance 清單未開放，只驗不鎖住、不推進。66086 實際顯示選項、取消後重點及正式進場仍 OPEN。

## E28 live3 #2、#9 登入狀態（待整合）

- 先確認使用包含 build-5 的版本。主線尚未整合，單設開關無效。OF_LOGIN_UNLOCK=1、OF_DUTY=1，OF_LOGIN_CONTENT=ps 作首選，acs、both 分場記錄。記下 65781 前後 CFC 4 是否出現、搜尋器主選單能否打開，兩者分別記錄。
- 同角色重登後換到未解鎖角色，再換回。比對副本列表、傳送點與死亡視窗返回點名稱，確認未互相沿用。OF_MOUNT_LIST=0 時再驗一次。不可將輔助解鎖計入自然進度。

## E28 live3 #4 開場（待整合）

- build-6 開場版 OF_OPENING_ENTER=auto。181、183、182 分別先取消，再重點完成。確認未成功前不記已看、再次進入走場景 40 參數 1，全新角色仍走場景 0。另記畫面是否恢復與後續首次交談。
- 65575 交件確認 2001659 的場景 4 接 5，65643 記場景 11 接 12 與 HUD。取消時核對無重複交件。

## E28 live3 #5 物件

- 66003 在 134，OF_QUEST_TRIAL=66003、OF_SCENES_NEW=1、OF_QUEST_EOBJ=1、OF_QUEST_VARS=1。OF_QUEST_EOBJ_CAST=3 為候選秒數，未設定為對照。核對 2001237、2001238、2001239 的讀條、取消、重點、計數及最後交件。畫面是否顯示仍 OPEN。

## E28 live3 #6 格鬥士

- 區 130 哈蒙 1003817 的 1 級「一擊」為 66089。第 3 場 5 級「堅若磐石」為 66090，沒有安裝，回 5784 且可繼續互動。不得將 66089 當作它的替代。待試煉之岩位置及 5／4 計數核實後再測。

## E28 live3 #7 職能

- 開機前設 OF_ROLE_ACTIONS=1，核對啟動記錄 7542 → melee.bloodbath。格鬥士在野外 11 級確認未取得，升到 12 級再於野外使用「浴血」，記錄成功或拒絕原因、狀態 84、時間及回復量。另以未設定開關作對照。

## E28 live3 #8 任務漫遊 OPEN

對照 -Roam 下 OF_ROAM_QUEST=0 / 1。66069 每種目標打滿後觀察有無再拉同類，全部完成後靠近無關怪，確認沒有自動拉怪及殘留行走。另記已進戰、主動怪與手動選怪，勿混算。

## E28 live3 #9 傳送與回城 OPEN

先對照主線。待 build-5 審查整合後，OF_LOGIN_UNLOCK=1，分別以 OF_LOGIN_HOME 與 OF_LOGIN_ATTUNE 同設 ps、acs、both。觀察 R37 同等資料下兩筆目的地、復活點名稱、跨區重送。分開記錄登入前收到資料及延遲到達兩種時序。

## E28 live3 #10 跨區衰弱 OPEN

OF_WEAKNESS_CLOCK=1。記錄復活時刻、狀態 43 秒數、換區前後秒數。確認倒數不增加、100 秒內再復活為 44、到期再復活回到 43。對照組關閉開關。

## E28 live3 #11 建角與裝備 OPEN

新角開 OF_STARTER_APPEARANCE=1 比對大廳、進場及背包衣服。OF_INVENTORY_RECEIPT=1 並保留 OF_CLASS_CHANGE=1，移動身體裝備到空衣櫃格，確認無無效收據錯誤、無錯誤轉職，換回並重登檢查。

## E28 live3 #12 建角、換區 OPEN

獨立新測試角色開 OF_UNIQUE_CONTENT_ID=1，觀察快捷列是否沿用。開 OF_ZONE_LEVEL=1，分別在換區中及抵達後改等級，對照進場與經驗條。OF_ZONELINE_RESCUE=1 與 OF_ZONE_RESCUE_GUARD=1，比對 130→131、131→141 的 527、進場完成與二次讀取時序。refusezone 不能保證拒絕位置觸發。

## 多目標對話 OPEN

OF_TALK_COUNTER_MAX=1，66284 第一段逐個交談，重點同一人不可多算，第三個不同目標才推進。66313 需四個。66711 五筆獨立目標另記每次任務列變化。

## E24 倒地時序 OPEN

OF_HP_RELEASE_ORDER=1，記錄同一目標最後血量更新及倒地順序，確認沒有倒地後回跳非零血量。

## 65645 利姆薩 ACN 入門 OPEN

暫不排入實機。2d70ec14 的新增資料已退出正式清單。需先隔離試玩任務、入門規則與出口，再測三個計數與回報。

## 65949 利姆薩試玩 OPEN

OF_SCENES_NEW=1、OF_QUEST_TRIAL=65949，僅隔離試玩。先確認 65951 前置，若用授予須記為輔助。看三段對話、第三段計數、獎勵選擇及回報。

## 第四組實機待驗
- OF_E27_LOOT_COFFERS=1。同箱背包滿或疊滿後騰空重試，應只給一次。觀察多箱同時開啟與訊息，仍 OPEN。
- OF_E27_WEATHER_DUTY=1。單一天氣 793/1000 筆才覆蓋，其他保留原值。觀察進場及換區，兩開關均預設關。

## 職業規則第 78–84 步
分開試 OF_MRD_CLASS_SPEC、OF_GLA_SPEC_OVERLAY、OF_ARC_SPEC_OVERLAY、OF_THM_SPEC_OVERLAY、OF_CNJ_SPEC_OVERLAY，各為 1 時開，OF_SPEC_ROTATION 勿設 0。觀察斧術士低級連擊、劍術士雙目標、弓術士範圍選擇、咒術士 35–51 級是否空轉、幻術士持續傷害時機。BRD 舊路徑、THM 0002 仍保留。

## 槍術士
無開關。觀察龍劍後顯示狀態 116 或 2175、穿插動作是否接受。爆擊與回血仍 OPEN。

## 格鬥士與武僧
無開關。功力每次消耗一點為推定。疾風迅雷 GCD、鬥氣顯示與前端 MNK 表仍待實機核對。

## 秘術士與召喚師
第 89 步無開關。觀察召喚、寶石形態與 Action 25798 等效果，以及 66639 前後能否使用 25809。

## 第五組回歸補充
請觀察 25798 詠唱、MP 變動、25800 共冷和個別冷卻、技能效果是否各只出現一次。40 級三目標與 66629 前後對照。離線 23 項已驗，不代表實機已通過。

## 第 91–92 步
OF_BLK_TERRITORIES_ARR=1 只開啟 6 個候選擺放檔。144 的 NPC 與兩筆座標待驗。缺區域包或獨立地圖的情形仍 OPEN，不能據此試傳送。

## 區域建圖
OF_PARALLEL_WALK_GRAPH=1 才開啟，預設循序。離線三區塊相同。實機待比對長距離自動行走的延遲、停滯、CPU 負載。

## 理符與危命任務
理符只驗證日誌，發放條件、經驗公式、任務視窗與 director 仍 OPEN。危命任務缺目標、持續時間、敵人綁定等，所有資料仍關閉，不可當作已可玩。

### 第 103–112 步的限制

OF_E27_TELEPORT、OF_E27_CHOCOBO_COMPANION、OF_E27_GLAMOUR、OF_E27_GC 全部預設關閉。尚缺傳送來源區實測、搭檔出現與計時、投影持久化、軍階欄位及行會令結算證據。暫不加入自然路線。

### 第六組第 113–137 步

先維持三城自然路線，暫不開啟這批系統。修理缺原子結算，尋寶缺解讀與寶箱證據，部族僅記帳。採集缺產量，製作缺規則介面，金碟、住宅、坐騎與商店均未驗證實機操作。郵件與市場為離線改編，未列入原版驗收。

### 第七組

2.0 先做。資料片維持停用，主線清單的 737 個 ID 均未在 playable。待 6B 核對 67891 等候選，尚未安排實機。正式區域與等級上限未擴大。


## 6A 補充

樵鳴洞 CFC 12 僅保留 enc-arr-d3，排除 d2 重複版本。離線資料已核對，進場、最後首領到離場交付仍等實機。其餘未量測選項不變。


## 2.0 八包驗收補充

商店買回沿用 OF_SHOP_BUYBACK_VALIDATE。城內傳送與坐騎開關、正反例見 [三包](../codex/takeover3/pack-travel/README.md)。手動製作限 OF_CRAFT=1 及 OF_CRAFT_MANUAL=1，試鍛鐵配方 1–3，分開看取消、滿包、成功重送及重登。見[製作與採集](../codex/takeover3/pack-craft/report.md)。房屋、金碟、修理僅有[離線規則](../codex/takeover3/pack-python/README.md)結果。


## 目前最少人工驗證（優先於前述完整清單）

不要求測經驗、練等、商店浮窗或重跑三城。由工程端先準備可到 66086 的角色與試驗設定，原始預設缺 66207。若已可接，和穿袍子的少女談話，先看是否出現是／否。沒有就停，記時間與畫面。若有，選否確認可移動，再談選是，確認載入後能操作。只需記第一個異常時間，工程端對同場本機日誌。這是確認客戶端回應，不列為新角色自然通關。其餘候選先做離線，不要求操作。


## 集中取證補充

等擁有者說可測後才安排。優先共用一場 66086 的詢問、取消、重談、進出場與回報。若已有 66079 可接的獨立測試角色且設定備妥，再檢查石碑互動，無須重練。OF_QB35=1、OF_QUEST_EOBJ=1 另需前述任務戰鬥設定。留意讀取 252、回到 134 及回報狀態。兩者共用詢問機制，第一個詢問卡住就先保留同場記錄，不重複操作。


## 擁有者通知可測時的一次操作順序

由工程端先確認限本機環境與當次可用角色。烏城採 OF_ARR_LIVE_ULDAH=1 的試驗設定，不要求練等或重跑已完成任務。已在 66086 就直接從第二步開始。

1. 若正好要交 66207，留意交完的守衛是否消標，重談一次有沒有重新索取。第三人後回報，確認帕帕夏恩是否提供 66086。
2. 和穿袍子的少女談話，確認詢問窗出現，選否、移動、再談選是。卡住時記第一個異常時間即可。
3. 能進場才看載入、能否移動、敵人顯示、打完能否回到中薩納蘭交任務。由工程端對同場日誌，分辨詢問、進區、結算與回程哪一段沒有發生。沒有人工失敗、重登、重複練等要求。


## 65872 銅刃之中的正義（只在已有進度時順帶觀察）

OF_QUEST_TRIAL 清單含 65872，另開 OF_QB39=1、OF_QUEST_BATTLE=instance、OF_DUTY=1、OF_QB_PROMPT=1、OF_SCENES_NEW=1。嚴格名稱模式仍關閉此戰。波德溫場景 2，確認戰鬥區 273、四名敵人及回到西薩納蘭後是否能找 1002058 回報。不要求另練角色。


## 66088 王宮的晚餐會（已有進度才順路觀察）

OF_QUEST_TRIAL 清單含 66088、OF_SCENES_NEW=1。工程端查 66177 發獎與穿戴紀錄。正常戴著義士的耳飾和巴薩羅繆對話，觀察進場後是否恢復操作、能否找勞班回報。不要求刻意丟棄物品或重跑。


## 69399 浮村怪事（已有進度才順帶觀察）

雙端 OF_QUEST_TRIAL 含 69399、OF_SCENES_NEW=1、OF_QUEST_EMOTE=1。區域 154 的梅德羅德 1006240，位置 4256812。觀察指定動作「安撫」35 是否帶目標、是否自動開啟回報。若未開啟則正常重談一次。工程端核對場景 6 提醒與場景 5 領獎。未實測，不要求額外練等。


## 66336 白百合的秘密（已有進度才順路觀察）

雙端 OF_QUEST_TRIAL 含 66336、OF_QUEST_REPORT_TRADE=1、OF_QUEST_ALLOW_HANDOVER=1、OF_SCENES_NEW=1、OF_QUEST_VARS=1，保留預設道具初值。正常出示白百合紐扣，工程端核對 2/3、4/5、6/7、8/9 的場景及每段 UI8BH 是否為 1。毋須特地重練或取消。


## 66345、66346 灰艦風車群（已有進度才順帶觀察）

雙端 OF_QUEST_TRIAL 含 66345、66346，OF_SCENES_NEW=1、OF_QUEST_EVENT_ENEMIES=1、OF_QUEST_EOBJ=1。正常調查巢穴及第二處目標，工程端核對場景 3、第一場四隻小鼠與鼠王、第二場單一敵人及獎勵場景 4、14。不安排額外重登。


## 66348 維斯凱特的考驗（已有進度才順帶觀察）

雙端 OF_QUEST_TRIAL 含 66348，OF_SCENES_NEW、OF_QUEST_VARS、OF_QUEST_EOBJ、OF_QUEST_EVENT_ENEMIES、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_REPORT_TRADE 皆為 1，保留道具初值。正常放置、等待、擊殺及交付即可。工程端核對場景 2 選取結果、場景 6 等待、敵人 4292674、UI8BH 1→0→1 和場景 8、9。未確認時不用重試。


## 69401 堅鋼龜的巨蛋（已有進度才順路觀察）

雙端 OF_QUEST_TRIAL 含 69401，OF_SCENES_NEW、OF_QUEST_EOBJ、OF_QUEST_EOBJ_SPAWN、OF_QUEST_EVENT_ENEMIES、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_VARS 設 1。正常調查、打倒堅鋼龜、取蛋及交付，工程端核對同位置 4335236 換 4330015 時能否點到新物件，場景 3、6、10、11、12 與交付數量 1。


## 66357、66358（已有進度才順路觀察）

沿用 66348 設定，雙端 OF_QUEST_TRIAL 加入 66357、66358。正常放置、等待、擊倒並交付。工程端比對場景 2、6、8、9，66358 先打怪後 UI8BH 應保留一件，放置後歸零，事件擊殺後再變一件。毋須單獨測練等。


## 66368 布雷福洛克斯的乳酪（有現成進度才觀察）

雙端 OF_QUEST_TRIAL 含 66368，OF_DUTY、OF_DUTY_BRAY_TRIAL、OF_DUTY_COMBAT、OF_SCENES_NEW、OF_QUEST_REPORT_TRADE、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_VARS 皆為 1，啟用原始生成資料。正常進場、戰鬥、返回與交件。工程端核對同名敵人、1041 上層死亡與 3→4 是否一致，以及回到 137 後場景 5、6、7。無須特地撤退或重打。


## 66384、66386（已有進度才順路觀察）

雙端 OF_QUEST_TRIAL 含 66384、66386。OF_QUEST_EOBJ、OF_QUEST_EVENT_ENEMIES、OF_SCENES_NEW、OF_QUEST_REPORT_TRADE、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_VARS 設 1，保留完整收集及初值設定。工程端核對 66384 三個椰子酒標記與交付數、66386 場景 5 等待後的擊殺與第三段交件是否直接切換到最後的物品。不必刻意重談或重登。


### 66393 泰坦（自然推進到此時再看）

只在試驗旗標 OF_DUTY_TITAN_TRIAL 與 66393 等條件就緒時觀察。調查蠻風乙太之光後能否選 CFC57、進場是否站穩、核心消失後是否仍在戰鬥、打完回程能否交件。工程端同步查 1046 同名擺位與 seq2→255。場景 3 尚未播放，缺淡出後恢復證據。


### 66425（只在已有進度時順路觀察）

雙端 OF_QUEST_TRIAL 含 66425，OF_SCENES_NEW、OF_QUEST_RANGE、OF_QUEST_EVENT_ENEMIES、OF_QUEST_EOBJ、OF_QUEST_VARS、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_REPORT_TRADE 設 1，保留位置回退、完整收集與物品初值。工程端核對伏擊時機、拾取數與三件交付。不必特地改順序或重打。


### 66426、66433（有現成進度才觀察）

雙端 OF_QUEST_TRIAL 含 66426、OF_SCENES_NEW 和 OF_QUEST_VARS 設 1，保留物品初值與完整收集。正常選「薄雪草」後觀察是否進入場景 3、出現信件及能向奧爾什方回報。三人任選順序。不必刻意答錯。工程端如已有取消紀錄再核對事件狀態。


### 66446（已有進度才順路觀察）

雙端 OF_QUEST_TRIAL 含 66446，OF_SCENES_NEW、OF_QUEST_VARS、OF_QUEST_EVENT_ENEMIES 設 1，保留完整計數。工程端核對到場是否出現巨型龍鳥、擊敗後三人是否各救一次並離場、能否最後救弗朗塞爾。不要求重跑其他順序。


### 66447（已有進度才順路觀察）

雙端 OF_QUEST_TRIAL 含 66447，OF_SCENES_NEW、OF_QUEST_EOBJ、OF_QUEST_VARS、OF_QUEST_REPORT_TRADE、OF_QUEST_ALLOW_HANDOVER 設 1，保留完整計數與物品初值。工程端核對三處貨物、兩次取得提示、送貨員與奧爾什方各顯示兩個念鎖。無須改順序或重做。


### 66448（已有進度才觀察）

雙端 OF_QUEST_TRIAL 含 66448，OF_QB60、OF_QB_PROMPT、OF_SCENES_NEW、OF_DUTY 設 1，OF_QUEST_BATTLE=instance，嚴格名稱模式不開。工程端核對烏爾利內提示、區域 301、回程 155。改編勝利不證明原版念鎖拾取。69404 與 66460 保留 OF_QUEST_VARS、OF_QUEST_ALLOW_HANDOVER、OF_QUEST_REPORT_TRADE 與物品初值。


### QB60 拾取補充（取代上節的清敵直接勝利）

原試驗開關不變。清完最後一波後，走近並點龍眼念鎖。工程端對照 QB60 rosary 4285063 和 accepted，再查勝利、回到 155 與第 255 段。若看不見或點不到，記第一個異常時間即可。


### 66463 至 66474（已有進度才順路觀察）

雙端 OF_QUEST_TRIAL 含 66463，OF_SCENES_NEW、OF_QUEST_EOBJ、OF_QUEST_EVENT_ENEMIES、OF_QUEST_VARS、OF_QUEST_REPORT_TRADE、OF_QUEST_ALLOW_HANDOVER 設 1，保留物品初值與完整計數。工程端核對泉水調查、單隻蠑螈、山果醋是否可用、三份肉排遞減、醫院另交一份。無須測練等。


### 66475（到站才驗，這輪不要求）

OF_QUEST_TRIAL=66475，開啟 OF_QUEST_RANGE、OF_SCENES_NEW、OF_QUEST_EOBJ、OF_QUEST_EVENT_ENEMIES、OF_QUEST_VARS、OF_QUEST_REPORT_TRADE、OF_QUEST_ALLOW_HANDOVER，保留範圍補判與變數初值。觀察進圈後三個敵人、清場後雪堆轉屍體與回報是否順接。實機 OPEN。


### 66476（自然到站再驗）

OF_QUEST_TRIAL=66476，OF_QUEST_EMOTE、OF_QUEST_EOBJ、OF_QUEST_VARS、OF_SCENES_NEW、OF_QUEST_REPORT_TRADE、OF_QUEST_ALLOW_HANDOVER 設 1，保留物品初值和完整步驟。兩次出示後對普呂妮亞質疑，觀察場景 6、7 是否應接續，雪堆轉木箱是否顯示正確，最後各交一件並選獎。場景順序及物品顯示 OPEN。


### 66477（自然到站再驗）

OF_QUEST_TRIAL=66477，OF_QB61=1，OF_QB_PROMPT=1，OF_DUTY=1，OF_QUEST_BATTLE=instance，OF_SCENES_NEW=1，保留預設資料綁定。觀察騎兵場景 2、拒絕後重談、進區 302 與回報場景 10。場景 9、範圍事件與實際戰鬥 OPEN。


### 66488（自然到站再驗）

OF_QUEST_TRIAL=66488、OF_DUTY_VIGIL_TRIAL=1、OF_DUTY=1、OF_DUTY_COMBAT=1、OF_SCENES_NEW=1，需載入生成資料。第 3 段納特朗只提醒，確認 CFC11 進場、足枷冰龍結算、正常離場到格里達尼亞 132、場景 7 和場景 8 交件。實戰、回程落點與過場 OPEN。


### 66489 至 66499（自然到站再驗）

OF_QUEST_TRIAL=66492、OF_SCENES_NEW=1、OF_QUEST_EOBJ=1、OF_QUEST_VARS=1、OF_QUEST_ALLOW_HANDOVER=1、OF_QUEST_REPORT_TRADE=1，保留完整計數與物品初值。觀察同一位置由水晶塊變水晶片、兩次使用道具與絕靈壺出示、港口黃金羽毛換許可證、船程及訪談標記。物品回傳與實際航行 OPEN。


### 66503（自然到站再驗）

OF_QUEST_TRIAL=66503、OF_QB86=1、OF_DUTY=1、OF_QUEST_BATTLE=instance、OF_QB_PROMPT=1、OF_QUEST_EOBJ=1、OF_SCENES_NEW=1、OF_QUEST_ALLOW_HANDOVER=1、OF_QUEST_REPORT_TRADE=1、OF_QUEST_VARS=1。維持預設資料綁定和物品初值。第 2 段對話後在第 3 段篝火檢查場景 9、等待動作、確認與淡出，回程接彌彌德亞。實機 OPEN。


### 69406、66511（自然到站再驗）

OF_QUEST_TRIAL=69406、OF_QUEST_EVENT_ENEMIES=1、OF_QUEST_EOBJ=1、OF_QUEST_VARS=1、OF_SCENES_NEW=1、OF_QUEST_ALLOW_HANDOVER=1、OF_QUEST_REPORT_TRADE=1，保留物品初值。觀察指定地點使用道具、是否需再對守護者使用、擊殺後水晶和兩次交件。實機 OPEN。


### 66055（自然到站再驗）

OF_QUEST_TRIAL=66055、OF_DUTY=1、OF_DUTY_GARUDA_TRIAL=1、OF_SCENES_NEW=1，開啟生成資料與副本戰鬥。希德接取後觀察航行、331 阿爾菲諾、1047 討伐戰、返回 130 的場景與回報。入口及時序推定，實機 OPEN。


### 66056 至 66517（自然到站再驗）

OF_SCENES_NEW=1、OF_SPARK_REPORT=1、OF_ROOM_WARP=1、OF_QUEST_ALLOW_HANDOVER=1、OF_QUEST_TRIAL=66517、OF_QUEST_EOBJ=1、OF_QUEST_VARS=1。留意砂之家回報後畫面、交信與足跡依序顯示、橋下 NPC。實機 OPEN。


### 66518（自然到站再驗）

OF_QUEST_TRIAL=66518、OF_SCENES_NEW=1、OF_QUEST_EOBJ=1、OF_QUEST_EVENT_ENEMIES=1。觀察戰爭神眼指定地點、亡魂的出現時間和數量、最後一隻倒下後能否向威吉回報。實機 OPEN。


### 66519（自然到站再驗）

OF_QUEST_TRIAL=66519、OF_QB62=1、OF_SCENES_NEW=1、OF_QB_PROMPT=1、OF_DUTY=1、OF_QUEST_BATTLE=instance，保留預設資料綁定。觀察伊尼亞思、聖人旅道的實際觸發、保護畢格斯與回程後威吉回報。場景 14 未啟用。


### 66520、66522（自然到站再驗）

OF_QUEST_TRIAL=66522、OF_SCENES_NEW=1、OF_QUEST_EOBJ=1、OF_QUEST_EVENT_ENEMIES=1。留意斯拉佛伯恩對話後畫面、濕地調查點切換與場景 5 後控制權。實機 OPEN。


### 66537（自然到站再驗）

OF_QUEST_TRIAL=66537、OF_SCENES_NEW=1、OF_QUEST_EOBJ=1、OF_QUEST_EVENT_ENEMIES=1、OF_QUEST_REPORT_TRADE=1、OF_QUEST_ALLOW_HANDOVER=1、OF_QUEST_VARS=1，保留物品初值。觀察五處道具選擇、遭遇和計數、希德收回儀器。實機 OPEN。


### 66538、69407（自然到站再驗）

OF_QUEST_TRIAL=66538,69407、OF_SCENES_NEW=1、OF_QUEST_EOBJ=1、OF_QUEST_EVENT_ENEMIES=1、OF_QUEST_RANGE=1、OF_QUEST_VARS=1、OF_QUEST_ALLOW_HANDOVER=1、OF_QUEST_REPORT_TRADE=1，保留範圍偵測和物品初值。觀察指定點、軍禮選單、兩種收集進度、修復與軍裝發放。實機 OPEN。


### 66540（自然到站再驗）

保留 66538 軍禮解鎖，將 66540 加入 OF_QUEST_TRIAL，開 OF_QB63、OF_SCENES_NEW、OF_QUEST_EMOTE、OF_QUEST_EOBJ、OF_QUEST_VARS、OF_QB_PROMPT、OF_DUTY，OF_QUEST_BATTLE=instance，保留物品初值與預設名稱綁定。觀察軍裝敬禮、指定點道具選擇後有無進場提示及工坊通行。場景 11 靜態回傳空，實際選擇格式 OPEN。


### 秘密工坊出口（自然到站再驗）

同時開 OF_ROOM_WARP=1、OF_WORKSHOP_TRIAL=1。觀察工坊內門是否可點，出口應回到摩杜納 4321669。待接入口，未實機。


### 66540 回報前工坊入口

沿用 66540 和工坊出口開關，戰後與斯拉佛伯恩交談。觀察場景 21 確認後是否到達室內、能否找希德回報及離開。未實機。


### 66541（自然到站再驗）

OF_QUEST_TRIAL 加入 66541。OF_SCENES_NEW、OF_QB64、OF_QUEST_RANGE、OF_QUEST_EMOTE、OF_QUEST_VARS、OF_ROOM_WARP、OF_WORKSHOP_TRIAL、OF_QUEST_ALLOW_HANDOVER、OF_DUTY、OF_QB_PROMPT 設 1。OF_QUEST_BATTLE=instance，保留旅行、位置偵測、物品初值與預設名稱綁定。觀察交件場景 7 後位置、試騎與三站、歡迎後畢格斯進場、戰後返回工坊。實機 OPEN。


### 66057（自然到站再驗）

沿用 66541，OF_QUEST_TRIAL 加入 66057，OF_QB65、OF_QUEST_EOBJ 開啟。觀察軍裝進場、敬禮、交鑰匙後位置、塔門提示、勝利抵達飛艇坪與回報。轉場及實機選項 OPEN。


### 66058（自然到站再驗）

OF_QUEST_TRIAL 加入 66058，保留 OF_SCENES_NEW=1。飛艇坪敏菲利亞接取、御道巴薩羅繆引導至兩段過場、砂之家敏菲利亞回報。順序與轉場 OPEN。


### 69408（自然到站再驗）

需先正常完成 70057、66573。OF_QUEST_TRIAL 加入 69408，保留 OF_SCENES_NEW、OF_QUEST_EMOTE、OF_QUEST_VARS。觀察激勵三名士兵的進度和獎勵選項。士兵個別反應尚未接入。70057 尚無正式進場。


### 70058（前置副本接好後再測）

OF_QUEST_TRIAL 加入 70058，OF_QB5061、OF_SCENES_NEW、OF_DUTY、OF_DUTY_COMBAT、OF_QB_PROMPT 設 1，OF_QUEST_BATTLE=instance，保留旅行、預設綁定及單人模式。舊版 1044 候選僅供改編試驗。待前置開通後觀察兩次 1053 抵達、拉哈布雷亞名牌、勝利後 212 抵達與回報。現階段不列入玩家必測。


### 69409 南方堡死戰（進退試驗，暫不排入實機）

OF_QUEST_TRIAL 加入 69409，OF_SCENES_NEW、OF_DUTY、OF_DUTY_COMBAT、OF_DUTY_CASTRUM_TRIAL 設 1，使用專案生成資料。僅在隔離測試確認入口與放棄。未證實尾王死亡與最終階段，勿用正式角色進行此試驗。


### 69409 南方堡更新（取代上段進退限制）

同一組試驗開關可用改編的三首領擊殺結算。保留同名替代配置不生成。原版機制、完整動線及周邊敵人尚待核對，仍不列入下一次玩家必測。


### 70058 終章離線試驗（暫不排入玩家必測）

OF_QUEST_TRIAL 加入 70058，OF_QUEST_BATTLE=instance，OF_SCENES_NEW、OF_DUTY、OF_DUTY_COMBAT、OF_DUTY_PRAETORIUM_TRIAL、OF_DUTY_ULTIMA_TRIAL、OF_QB_PROMPT、OF_QB5061 設 1，使用專案生成資料並開啟移動，非 strict 綁定。兩場副本、單人戰和任務進度目前只有分段離線證據，究極武器兩階段為改編規則。


### 66055 迦樓羅試驗更新（不增加下次必測）

格里達尼亞希德接取成功後，預期場景 1 結束才去 331。若中途取消，留在第 1 段重談同一希德，場景 4 選是可再次出發。只驗過離線回傳，尚未確認實機旗標及過場銜接。


### 70058 進場前檢查（不增加玩家測項）

使用 OF_QB_WIRE=companions 完成前面戰鬥後，5061 自動使用單人模式。noenemies 會阻止試驗載入。缺件先核對兩個副本資料檔、區域 1044 與 1048 生成資料、1053 NPC、5061 綁定及移動表。


### 三城接取清單核對

三城前端條件已由 arr-offers 核對。海都 66079 有試驗綁定，仍只在有現成角色時確認。下一場繼續優先烏城短流程，不需另外練等或新建角色。
