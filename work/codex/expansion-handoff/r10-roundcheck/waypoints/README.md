# 33 場單人劇情的進場前互動位置

R10 的 modules/quests/data/route_steps.jsonl.gz 可用來找進場前應觀察的 NPC 或物件。以 [33 條已核實的 director 結果](../../director-families/README.md) 起查，每條在相同任務與階段都找到一筆 SinglePlayerDuty 步驟。33 筆的 DataId 均對上台服 Quest 的同階段監聽列，且在該區域的原生 Level 找到唯一距作者標點不超過 0.05 座標單位的擺位。29 筆為 Level Type 8，另 4 筆為 Type 45。門檻僅供比對兩份位置資料。遊戲的互動半徑、進場觸發與戰場內出生位置仍待實機。

以 70058 第 6 段為例，路線指向來源區域 1053 中的 1039201。台服原生 Level 9164247 是同一角色，相距 0.02815；進入後應驗的戰場為 1052、CFC 867。R10 的 quest_progress_execution 記了 45 個回呼，腳本 SHA-256 與本機原生一致；該列也明記伺服器推進未驗。其作者路線缺第 3、5、7 段。R10 的 required_cfc_evidence 在 16、58、830 各記錄 58、1、3 步，三場均為零筆實機通關；此表沒有 61、867。

執行 py -3 -B -X utf8 verify.py 可重算 [逐場明細](verified.json)，並在獨立副本套用 [來源互動條件](entrances.patch)。預設關閉。啟用後只有任務、階段、互動前區域、目標、Level 均相符時回傳候選 CFC；33 個正例與 198 個關閉或欄位不符的反例通過。它不啟動場次，未將作者的行走座標當作傳送點。
