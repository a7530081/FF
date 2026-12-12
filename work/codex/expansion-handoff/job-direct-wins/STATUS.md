# 職業任務的 23 個戰後轉段

MEASURED　基準 d27fc095。在儲存庫根目錄執行 `py -3 -B work/codex/expansion-handoff/job-direct-wins/verify.py`。依 [30 份前置修補](../job-coverage/stack.json) 的 LF 雜湊逐份核對後加上 [direct.patch](direct.patch)，在獨立副本用 job-battle-steps 投影。未註冊，預設關閉。逐筆來源、結果分支、下一段與接續提案見 [verified.json](verified.json)。

23 份腳本重驗提示與結果分支。合成起點為戰鬥當段，736 項斷言含 460 項反例。重開仍在正確下一段，重送不再推進。8 次回報領獎、8 次對話推進。另 7 次停在 unresolved，拒絕靠普通對話或回報跳過。其中 5 份另有獨立接觸提案，此次未串測。67553、68121 後續仍缺條件。

INFERRED　這批結果分支不帶可核對的內容編號。僅限可信宿主獨立確認當次角色、戰鬥編號、入場、勝利及正常離場後呼叫 ObserveDirectJobWin，current 取自宿主紀錄。不得由結果類型推定勝利。沒有等待返區觸發的假設仍需實測。

OPEN　原版實機、戰鬥本身、主機事件來源、起始職業與前置任務、七段接續。未整合至主程式。
