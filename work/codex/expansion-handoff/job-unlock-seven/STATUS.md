# 七職解鎖與換職後回報

MEASURED　基準 f21c1fb1。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-unlock-seven/verify.py`。在五職合併版 job-unlock-five/grant.patch 的試套順序後追加 [extend.patch](extend.patch)。沿用兩個預設關閉的開關。測試副本另啟用既有救援條件。

|新增職業|解鎖回報|起始等級|首個限職任務|核對技能名稱及等級|
|---|---|---:|---|---:|
|GNB 37|68797|60|68798|43|
|DNC 38|68785|60|68786|46|

七職同副本共 431 項檢查。新增兩職以 60 級合成 GLA 起步，回報後換職。68797 逐段重開並拒絕不同遭遇的救援，68798、68786 拒絕錯誤實例的返區。開關關閉時均未授予，啟用時七職都完成後續回報。見 [verified.json](verified.json)。

INFERRED　依本機 ClassJob 的任務與等級，沿用成功回報授予的提案。只解析參考線的 JSON。GNB 職業 JSON 無裁減，DNC 測試目錄排除 dancer 鍵。前五職限制照舊。

OPEN　實際技能效果、自然升級、授予與實機皆未測。未套用主程式。
