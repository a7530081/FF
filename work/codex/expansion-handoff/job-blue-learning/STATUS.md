# 68730 至 68734 的習得條件

MEASURED　基準 2a6eb643。在 job-blue-first/selection.patch 後試套 [learning.patch](learning.patch)，LF SHA-256 79226f50633a43ba14bf8e3bda463b98b98e183103600b5f10630fd9592619c5。執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-blue-learning/verify.py`。沿用預設關閉的 EnableBlueQuestProgress。見 [direct 與 result](verified.json)。

|任務|等級|Quest 腳本參數與 Action.UnlockLink|動作|
|---|---:|---:|---|
|68730|10|114|11395 吸血|
|68731|20|113|11394 精神衝擊|
|68732|30|122|11403 拍掌|
|68733|40|116|11397 千根針|
|68734|50|123|11404 怒視|

MEASURED　逐件核對本機 Quest、Action、AozAction 及 data/story/scenes 同號檔的場景 0。五件都有 IsReward 的否定分支。從 68728 開始沿用前件成功紀錄。112 項含少一級、僅有水槍、回報後重送、重載及一般職業經驗不變。

INFERRED　提案要求宿主 HasBlueReward 同時核對角色、解鎖編號及動作。場景分支本身不足以證明原版必然拒絕接取。OPEN　等級、選職、習得及事件結果皆為合成輸入，尚未驗自然習得或客戶端。68735 含 instance-duty，不能依兩段定義直接判為可交件。
