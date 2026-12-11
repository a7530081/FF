# 05 共鳴與任務進度

基準為 main 的 d86be35。範圍是清單帶有 attune 的七個「冒險者入門」分支。下列判讀只使用專案資料和程式碼。

|行為|來源（MEASURED-static）|驗收條件|
|---|---|---|
|接取資格|work/original-client-run/event_flow.py 的 SUPPORTED_CAPABILITIES；src/Reimagined.Runs/ClientQuests.cs 的 FrontServedCapabilities|前端正常提供任務與規則端可達性清單須一致。直接呼叫 QuestAccept 的語義另行保留。既有等級、職業與前置仍有效。|
|首次共鳴與重複互動|event_flow.py:1108、1121；src/Reimagined.Runs/RunService.Quests.cs:271–275|互動送出晶體 ID，規則接受後保留該 ID。已共鳴的晶體走既有選單。|
|任務目標|data/original-client/quests/playable.json 及個別任務場景；ClientQuests.cs:454–458|要逐一對應該分支的目標；已共鳴別處、重複交談、只完成一個獨立目標都不應提前推進。|
|交談路由|event_flow.py:337–355 的 scene_interaction|逐一確認對話對象屬於當前階段、所需場景能送達規則，最後才進入回報。|

現有 Talk 檢查整份任務紀錄是否曾有任何共鳴，而 attune-aetheryte 的 Credit 門檻固定為 1。此規則本身無法證明玩家完成了本城的指定目標。切換能力清單前，必須把七筆資料各自的目標、可互動對象和完成條件對起來。精確原版判定仍待實機；本層不新增封包欄位。


七筆 seq 1 各有三個 ToDo、兩名 NPC。這些互動在 playable.json 皆未標示 completesStep，event_flow.py:348 會跳過，:953 的一般交談分支也不處理 attune-aetheryte。主城乙太之光可由原始任務常數與 travel/aetherytes.json 交叉核對（格里達尼亞 2、利姆薩 8、烏爾達哈 9）。本層保留既有直接接取與開場轉移介面；只靠接取成功不能推定任務能完成。
