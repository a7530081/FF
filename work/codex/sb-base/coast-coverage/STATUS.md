# 紅蓮十站合驗

MEASURED　基準 312b42e2。在根目錄執行 `py -3 -B -X utf8 work/codex/sb-base/coast-coverage/verify.py`。核對前 247 份 LF 雜湊後，獨立副本加上 15 份修補，共 262 份合編。本次重播新增五包，逐包核對結果。15,773 項檢查含 11,381 次拒絕，171 次條件式領獎。只有 68011 → 68012 在同一角色銜接，其他站預置前置及等級。

[驗證紀錄](verified.json)・[逐站](quest-status.json)・[順序](apply-order.md)・[實機清單](live-batch.md)・[後續](queue.json)

MEASURED　初次合驗於新兵組 QuestTalk 寫入模擬進度中斷，堆疊經 SaveStore.cs 420、110 行。合驗測試把接取、交談、物件與領獎的直接呼叫也包進各包現有重試，固定操作編號，只限 IOException 低位 1175、32、33，至多重試三次。第二次完整合驗新兵 15 次、港口 1 次、接待室 1 次重試。各包成功與拒絕數均與各自獨立執行相符。沒有修改 SaveStore。

OPEN　檔案操作失敗的根因、未提供模擬回執下的觸發與自然路線、實機結算。所有提案預設關閉。
