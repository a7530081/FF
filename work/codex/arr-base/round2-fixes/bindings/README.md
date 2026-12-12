# 三份替代修補

用這三份替換舊清單第 19–21 份。舊版僅供隔離回歸，兩套不可疊加。新版以 2e94889 的獨立副本驗證，見[驗證紀錄](../verified.json)的 revised。沒有新查敵名。

|替代檔|行為|剩餘證據|
|---|---|---|
|[modern-6.patch](modern-6.patch)|只新增 tools/quest-trials/duty-candidates/6.json，現行 1040 及副本檔未改|255 與 14504 都是候選，待現場辨別|
|[modern-8.patch](modern-8.patch)|只新增同目錄 8.json，現行 1041 及副本檔未改|保留原修補的舊值與推定值供核對，其他同名位置未排除|
|[final-binding.patch](final-binding.patch)|另列 57.json，程式不接受 CFC 6、8、57。無泰坦基底常數，未改 cfc-57.json|泰坦 246／4039257 與 434／4145900 皆 OPEN。驗兩組即使明確開啟也不會綁定|

只有 CFC 11 可測試條件式綁定。須獨立選用 enabled、現場確認 hostConfirmed、進場完成且場內只有一個相符擺位。回報死亡須使用同一綁定物件、同一來源場次、正確區域與身分及 confirmedDeath。拒絕只給名稱、重送和其他場次。仍缺現場證明，未串入主線。
