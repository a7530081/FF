# 交接總表獨立驗證

521 個唯一任務、521 列實機批次均通過。主線 298、職業 183、其他 40。烏爾達哈 242 站、格里達尼亞及利姆薩各 241 站，任務站序已逐一比對。

狀態分布為OPEN 351、等實機 170、離線就緒 0。
核對 7 份來源共 891 項任務證據引用。來源值、關聯任務與引用次數一致。已確認 15 份修補可在套用說明中找到。

|來源|任務引用數|
|---|---:|
|15-duty-coverage/coverage.json|23|
|data-coverage/quests.json|63|
|event-enemy-coverage/quests.json|127|
|jobs-other/quests.json|223|
|quest-battle-coverage/matrix.json|103|
|quest-objects/quests.json|144|
|scene-coverage/schedule.json|208|

以 Python 直接執行 check-handoff.py 可重驗。驗證讀取已發布檔案，不呼叫生成器。
