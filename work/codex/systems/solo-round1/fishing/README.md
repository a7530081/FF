# 釣魚
場地原生候選可核對，餌、天氣、咬鉤與消耗由可信事件提供。驗正確水域、無效魚種、取消與重複提竿。
本包未部署。先由 catalog.py 對本機 EXH 雜湊及欄位抽樣，replay.py 在獨立目錄套用 fishing.patch 後讀取 sample.json 驗證 checks.py。呼叫端必須明確啟用並提供可信狀態。仍需原版實機對照。
