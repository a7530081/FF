# 47 段重載與重送

MEASURED　基準 5d0a75b2。從根目錄執行 `py -3 -B work/codex/expansion-handoff/job-credit-resume/verify.py`。抽取 job-objectives 與 job-item-steps 修補內的資料，沿用 job-stage-catalog/router.py。交付 [checkpoint.patch](checkpoint.patch)，供離線 Python 副本使用，包含路由與預設關閉的 transact。傳入參數範例見 verify.py。

[47 個單站](verified.json) 含 20 動作與 27 用物。110 個不同收據含 55 個無效案例。每次從 JSON 位元組重建，確認部分進度保留、相同收據不可重用、換收據也不能重複計點，另一角色能以新收據獨立受理。未讀取實際存檔。

INFERRED　只適用可信單一寫入者，限 47 段白名單。宿主須將回傳資料與任務段落原子保存，並確保收據全域唯一。這份快照不處理戰鬥或地點。

OPEN　未整合持久儲存、並行操作、物品增減與任務鏈轉段。收據尚無安全清除界線，不能直接長期上線。實機未測。
