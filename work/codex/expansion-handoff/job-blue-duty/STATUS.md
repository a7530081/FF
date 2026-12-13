# 青魔道士四個副本條件

MEASURED　基準 3d06c150。從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-blue-duty/verify.py`。在 job-blue-learning/learning.patch 之後試套 [duty.patch](duty.patch)。LF SHA-256 2cddbd24d824b766504d55d76a33d302d1c1013879a10ef932db0276feca2fd5。沿用預設關閉的 EnableBlueQuestProgress。[核對結果](verified.json) 記錄接取及獎勵場景。

|任務|CFC|InstanceContent|本機名稱|
|---|---:|---:|---|
|68735|635|35025|邪惡青魔道士——啟示者|
|69273|699|35030|世界第一劍士——齊格弗里德|
|69530|754|35031|黃金頭巾——模仿師格格|
|70314|948|35032|黃金鬥士——金德爾|

MEASURED　台服 Quest 只有一個非零 InstanceContent、InstanceContentJoin 為 1。ContentFinderCondition 的 Content 與此一致，ContentLinkType 為 1。四個定義都只有 0 與 255。164 項含既有回歸，拒絕缺證、他人、錯角色、錯 CFC、錯內容與未通關。68735 沿用 68734 回報，其餘三件以測試前置接取，重載後完成回報。

INFERRED　接取前向宿主查通關紀錄。RunService.Store.cs 的 ClearedDuties 隨商城發獎更新，未直接採用。OPEN　證據回條、等級與選職為合成輸入，原版判定時點、實際副本戰鬥及主機入口未驗。
