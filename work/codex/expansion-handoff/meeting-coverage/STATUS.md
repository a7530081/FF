# 五版會合、搜尋與分支合驗

**63 份修補在同一份獨立副本編譯通過。** 52 套提案對 737 個任務 ID 及一個無效 ID 逐一查詢，76 條定義完全符合、38,300 次無關查詢皆未取得路線，並檢查各入口預設關閉。這是定義與路由核對，逐場重播另見各層紀錄。

[套用順序](apply-order.md) · [十五件實機核對](live-batch.md) · [修補摘要、各層重播及未決條件](verified.json)

五版 737 件中，62 件副本相關任務維持 46 件條件式整段、5 件末段、11 件缺證。其餘 675 件有 308 件條件式領獎、17 件待補證、350 件待重播。沿用前次五版清單，另計先前獨立的 69172。69971、69987、69996、67201、69185 有補充重播，原缺口仍未完全排除，保留待補證。

[蒼天](hw-quest-status.json) · [紅蓮](sb-quest-status.json) · [漆黑](shb-quest-status.json) · [曉月](ew-quest-status.json) · [黃金](dt-quest-status.json)

舊 OrbitObject 另有四件任務，包括這次獨立補強的 69996。[僅 69971](only-69971.patch) 從原提案產生，保留該任務與共用規則，排除其他四行定義。此套用清單只適用獨立副本，不能同時套用舊版 OrbitObject。

基準 68e145e，從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/meeting-coverage/verify.py`。只驗本機合成資料，未註冊，實機 OPEN。
