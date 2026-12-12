# 副本尾段的 49 個交件端點

**MEASURED-static** 47 場返區後的下一階段與兩場直接進入 255 的定義共 49 件。42 件有唯一收件角色、直接對應的實體標點、結束階段回呼及一個含領獎成功分支的場景，可交給隔離副本做合成測試。7 件保留 OPEN。全部尚未註冊或實機驗證。

## 合成重播適用範圍

- 由[階段清單](../duty-stage-links/stages.md)挑選最後一場，確認定義雜湊。要求原生 Quest.TargetEnd、角色參數、255 槽位、待辦標點和 Level.Type 8 物件一致。客戶端腳本只解讀已註冊函式，檢查原始檔 SHA-256。
- 將 IsAcceptEvent 和 IsAnnounce 的前置階段比對逐一追至 SEQ_FINISH，再檢查第一個角色判斷是否直接回真。42 件中有 35 件必須先證明 SEQ_0 不遮住 255。其餘 7 件沒有此前置比較。
- 每件都僅有一個已註冊的 OnScene 含 QuestReward 及 QuestCompleted。同一函式中的 TEST 和 JMP 會在領獎失敗時跳過完成呼叫。**OPEN** 唯一場景證據不代表實際派送已發生。不得因角色、場景或領獎提示吻合就自動給獎，須等待同一角色、接取識別、正確階段及成功觀察。未驗證分支後續的演出。
- 42 件中有 26 件沒有固定或選擇物品，其餘 16 件要分開檢查物品／選項。9 件 OtherReward 為 2，另有風脈條件，不能只以 Gil 入帳判斷。R10 的 modules/quest_execution/data/quest_progress_execution.jsonl.gz 只用於核對腳本、監聽槽及 CompleteQuest 角色。67196 另有移動與互動提示，68848、70427 另有風脈提示，不能據此推定額外必要目標。

## 保留拒絕

- 67170、68043、69210、69934、69973、70213 的 255 角色雖有監聽列，但 ConditionBool 為假。兩個事件回呼都缺少 SEQ_FINISH 分支，階段鏈走到預設假。是否存在其他派送方式尚待實機。
- 68848「封印之匙」交給尤里安傑 1031669。待辦 8004087 是區域 816 的 Type 51 範圍，原定義未指定 Level。全表只有 8051701 是吻合的 Type 8 候選，但沒有任務直接綁定此列的證據。BIND_ACTOR0 是 7921806 的另一角色 1029166，不能代用。待確認 255 時實際出現並互動的實例。

從專案根執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-receivers/verify.py`。基準 da8a04d。[端點表](receivers.md)與[逐筆位置及雜湊](verified.json)保留完整證據，rows 僅收合成候選，open 僅供後續核對。
