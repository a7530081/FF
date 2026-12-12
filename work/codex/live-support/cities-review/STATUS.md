# E26-live1 三城各十站複核

**以[更新後的三城清單](live-batch.md)為準。** 保留[前版](../cities/STATUS.md)供比對。30 站的順序不變，16 件正式列入、3 件試驗、11 件未列。所有站實機仍為 OPEN。[24 項交接](../STATUS.md)及[第一場直接證據](../evidence.md)另列。

- 前次只看能力清單漏了 65938 的物件分支。現逐一查正式與試驗定義內的 interact-eobj。65938 的 2001257 場景 6 另需物件及交付開關。[試驗定義](../../../../data/original-client/quests/trial/65938.json)第 218–231 行與 [station_flow.py](../../../original-client-run/station_flow.py)第 264–267、292–293 行相符。K1 出現與實際交付分開驗。
- 65645 原生可作前置，但未列入。7 種入門登錄和 65643、入門開關併用分開列。已補試驗會寫入存檔的提醒。
- 66086 先詢問 QB37，同意才淡出。利姆薩出城按換區線分兩段，格里達尼亞標出缺少落點的出口。E26-enter 屬後續診斷，未納入第一場成功紀錄，也未改動相關程式。

從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/live-support/cities-review/verify.py`。讀取前版清單和 Git 內的 6f32a13 定義，輸出[機讀核對](verified.json)。開場與拒絕復原的額外提示依 dc3b8a6 手冊。
