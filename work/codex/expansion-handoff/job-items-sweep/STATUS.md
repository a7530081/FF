# 27 段物品共用副本重播

MEASURED　基準 6d8d1f8e。執行 `py -3 -B work/codex/expansion-handoff/job-items-sweep/verify.py`。從基準提交讀取 5 支測試與證據，檢查磁碟檔案一致後組成 [Probe.cs](Probe.cs)。同一獨立副本套用 38 份提案並共用守衛投影。順序、LF SHA-256、各組結果與逐段命中見 [verified.json](verified.json)。

|來源|成功事件|不同物品段|
|---|---:|---:|
|job-item-pairs|3|3|
|job-item-counts|5|5|
|job-range-objects|12|2|
|job-battle-sweep|4|4|
|job-item-progress|14|14|

每次成功斷言後才記錄任務與段落。67553／2 同時在取得交付、戰後回報測到。67598／4、5 各測六種順序。38 次成功事件去重為 27 段，與 job-coverage 中僅有 item credit 的集合完全一致。合計 1,742 項檢查包含 47 條戰鬥路線及前置事件，不能全算作物品斷言。

INFERRED　物品效果與數量由可信宿主提供，展示、交付、使用的條件見各原提案。全部預設關閉，未註冊。

OPEN　各組有獨立合成角色檔。尚未驗證從任務開頭到取得物品的所有中間段、實際背包與原版實機。69611／2 及 70393／3 仍只有使用允入依據。
