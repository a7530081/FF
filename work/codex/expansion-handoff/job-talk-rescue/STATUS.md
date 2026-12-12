# 68119 隔段救助

MEASURED　基準 d869aa48。在 job-headquarters-entry/entry.patch 後試套 [rescue.patch](rescue.patch)，沿用預設關閉的物件事件及救助入口。從根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-talk-rescue/verify.py` 和同目錄的 rollup.py。

[逐段依據](verified.json) 以原生腳本雜湊核對第 2 段物件 2008220 與三個遭遇目標。第 3 段交談對象 1021774，第 4 段兩個回呼的指令 99、103、110 對應 ACTOR4、UI8AL、第一旗標。救助對象為區域 399 的 1021775，位置 6872617。第 5 段同名艾莉亞的編號改為 1021778。

INFERRED　救助開關啟用時第 2 段成功才記同次遭遇憑據。第 3 段仍須另行交談，重開後驗證憑據才能救助。獨立副本由第 2 段定位，至第 5 段交談。原十條路線與本次合計 284 項檢查，166 次負例計數。原 240 段缺口剩 4。

OPEN　未證明正式宿主會按此順序派發，未驗場景、救助動畫、移動、實機或領獎。
