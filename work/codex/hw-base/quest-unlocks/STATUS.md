# 交件後的副本與其他獎勵

**MEASURED-static** 5 個副本解鎖編號與天書奇談的獎勵編號均能由台服表和 R10 核對。已在隔離副本從接取方開始選場，6 次正式接取皆自然到 255，交件各付一次，重新開啟同一合成資料的服務後仍能查出 6 項條件，跨任務的 30 次查詢均拒絕。**INFERRED** 將完成與給獎兩種紀錄的交集作為條件。**OPEN** 原版選場、任務實際解鎖時點、正式副本准入、通知、天書介面與週期狀態。

|任務|對應的副本或其他獎勵|InstanceContent／CFC／區域|隔離淨增 Gil|
|---|---|---|---:|
|67644|亞歷山大零式機神城 啟動之章1|30025／116／449|550|
|67739|蒼天幻想 圓桌騎士殲滅戰|20036／91／448|485|
|67790|亞歷山大零式機神城 律動之章1|30034／147／529|1056|
|67825|極 尼德霍格征龍戰|20040／170／566|453|
|67876|亞歷山大零式機神城 天動之章1|30043／190／584|518|
|67928|天書奇談|QuestRewardOther 7，圖示 25987|103|

## 全版對照

- [來源表](mapping.json) 的每組行號及位移分別是 R10 `legacy/r6/catalog/data/rows` 下對應壓縮列的一起算行號及列位移。Quest 用 quest_tc，InstanceContent 用 instancecontent，ContentFinderCondition 用 contentfindercondition_tc，QuestRewardOther 用 questrewardother_tc，副檔名均為 .jsonl.gz。另查本機 EXH 雜湊、欄位實體型別與位置及 EXD 值。
- 5,239 個具名任務中，42 個有 Quest.InstanceContentUnlock，39 筆能沿 InstanceContent 回到具名 CFC 且 CFC.Content 相符。66640、66641、66642 皆指向 40001，反查 CFC 121 卻是空列，保持 OPEN。這 42 個的對應 CFC.UnlockQuest 都是 0。
- 反向 CFC.UnlockQuest 有值的另 84 列含 70 個類型 1、7 個類型 2、7 個類型 3。CFC 1042 指向 20060，未能在具名任務中找到。反向列只供核查前置，不能據此讓所有樓層或場次通行。163 個具名任務有 OtherReward，其中只有 67928 對到 7。以上全表只做靜態核對。
- 6 個候選的來源、場景、資格與擺位沿用 [兩站場景](../two-step-scenes/STATUS.md)。QuestParams 類似 UNLOCK 開頭的指令名仍不構成新增效果的證據。

## 重跑與整合

根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/quest-unlocks/verify.py`。用 ca04c6e 的固定快照在新目錄先套前一層 scenes.patch，再套 [effects.patch](effects.patch)。前端、服務和重新開啟的資料皆在同一獨立副本，透過標準輸入輸出測試。無網路、遊戲或既有存檔。[重播結果](verified.json)

1. effects.patch 只新增 OptionalQuestEffects.cs。預設關閉，由宿主取得當前角色的 Career，先檢視完成、給獎與進行中紀錄，再精確核對副本三個編號或 OtherReward。
2. 測具只在副本把前一層封鎖的 6 個效果候選送交正式服務，既有防護仍在。模擬 60 級騎士只設定職業、等級與必要前置。接取前、接取後、交錯角色、錯誤端點、取消、重送、只完成未給獎或僅有給獎紀錄均已檢查。
3. 不新增存檔欄位，關閉後查詢沒有結果。這是可重算的交件條件，沒有註冊內容、發入場許可或建立天書。請 Claude Code 先核對原版通知及介面，再決定是否掛接。
