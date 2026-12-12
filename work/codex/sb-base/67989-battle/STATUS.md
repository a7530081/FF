# 67989 戰鬥 159 與區域返回

**離線重播通過，預設關閉。** 2,756 項檢查，1,656 次拒絕，兩個擊倒順序各驗五個選獎。合成測試檔替換重試一次。

基準 f2baac1。第 1 段 2007955 先驗兩個不同敵人 7021908、7021909，兩次擊倒只採計一處。第 2 段場景 12 指令 28、29 以 YesNoQuestBattle 查 QUESTBATTLE0。QuestBattle 159 回指此任務，同步 62、限時 30。IsAcceptDirectorResult 指令 6、10 查 SEQ_2 和 DIRECTOR_RESULT_ID_QUEST_BATTLE_1，須獨立確認勝利才呼叫 BattleResult。

第 3 段 IsAcceptEvent 指令 152 指向區域事件。監聽槽 13 的 5020000 僅作本次 enter-area 採計鍵，不生成實體。Level 0 表示沒有角色位置，拒絕以 Type 51 的 6844522 替代。缺少返回確認、錯戰鬥、失敗、取消、錯事件一律拒絕。

戰鬥區 670 回 612 與場景 12、13、19、20 的順序由參數、回呼推定。未跑戰鬥，勝負來源、同場次歸屬、返回時機與正式派發 OPEN。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/sb-base/67989-battle/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
