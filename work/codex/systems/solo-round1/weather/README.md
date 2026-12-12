# 天氣與時間
區域時段種子與伺服器換期時刻待驗；核對時段最後一秒、下期第一秒與重登的天氣。
本包未部署。先由 catalog.py 對本機 EXH 雜湊及欄位抽樣，replay.py 在獨立目錄套用 weather.patch 後讀取 sample.json 驗證 checks.py。呼叫端必須明確啟用並提供可信狀態。仍需原版實機對照。
