# 單人劇情實例的正式載入核對

33 條導演結果綁定中，任務 70058／CFC 867 已有專項。其餘 32 場與正式副本索引、ARR 第二輪候選及五版整合重播的 CFC 均無重疊。本次將這 32 場做成獨立、未註冊的資料補丁。在基準 `b0c4c16bad742d4718ac9144f10d8be27b399da8` 的乾淨副本，正式 `DutyCatalog.Load` 逐場 32 次及合併一次都成功。正式索引沒有新增任何一場。

|任務所屬版本|新增場次（CFC）|
|---|---|
|重生之境 2 場|865、885|
|蒼天 3 場|167、194、222|
|紅蓮 7 場|237、246、269、282、582、609、648|
|漆黑 7 場|681、680、702、724、743、764、780|
|曉月 8 場|812、793、795、804、798、874、910、960|
|黃金 5 場|828、983、982、998、1009|

**原生資料。** 對每個任務及原生階段，先取 `director-families/bindings.json` 的內容列與 CFC，再回查台服 EXD。ContentFinderCondition 的內容類型欄 2 均為 1、內容列欄 3 對應 InstanceContent，該表欄 8 回指同一 CFC。CFC 區域欄 1 與 TerritoryType 欄 10 再次形成雙向對應。名稱取 CFC 欄 43 的本地文字。成員類型欄 10 均為 1，ContentMemberType 第 1 列的每隊人數與隊數均為 1。進入等級與同步等級直接保留原值，包括兩筆進入等級為 0。時限為 30 或 60 分鐘。逐項數字、每個本機頁的 SHA-256、原生欄號、既有候選集合及來源相對路徑見 [verification.json](verification.json)。

**正式載入範圍。** 比對每一場的識別碼、名稱、區域、人數、等級、同步等級與時限；再用同一臨時索引裝入 32 場，確認鍵值完整且無覆寫。CFC 欄 14 的 UnlockQuest 與 InstanceContent 欄 47 的 InstanceClearGil 在這些列均為零。載入器的 `UnlockQuest` 另外讀取 `duty.unlock.msqQuest.id`；此處沒有將綁定任務當成解鎖任務。通關旗標、取得獎勵或額外腳本給付仍未驗。

**OPEN。** 此批沒有證據可給出每場實際入場座標、返回座標、最後敵人的實例與勝利條件、寶箱、行為腳本或特殊同步流程。正式載入時 `Entrance`、`Exit` 為 null，`Bosses`、`Coffers` 為空。每場另外呼叫正式 `DutyParty.Plan(1, "damage")` 均回傳 null。現有正式組隊規則只支援 4 人及 8 人，單人資料可被目錄讀取，進場派發仍待宿主另行整合。程式沒有建立勝利、派發結算或推進任務；任務綁定保留作來源。

[solo-instances.patch](solo-instances.patch) 僅新增 `data/original-client/proposals/solo-instances/<版本>/cfc-<編號>.json`。重跑命令為 `py -3 -B -X utf8 work/codex/expansion-handoff/solo-instances/verify.py <提交>`。腳本會在本目錄的暫存副本套用補丁、以本機 SDK 離線編譯正式載入器、核對資料與實際回傳；遊戲、網路服務與存檔均不參與。
