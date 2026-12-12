# 五版到區、詢問與戰鬥合驗

**68 份修補在同一份獨立副本編譯通過。** 56 套路線對 737 個任務及一個無效 ID，87 條編譯後定義吻合，41,241 次無關查詢沒有傳回路線。另核 45 條戰鬥定義，與上述 87 件沒有重疊。其戰鬥轉段另在 [BattleTransition](../battle-transitions/STATUS.md) 重播。

[套用順序](apply-order.md) · [實機清單](live-batch.md) · [各層結果及修補 SHA-256](verified.json)

五版 737 件。副本 46 件條件式整段、5 件末段、11 件缺證。其餘 675 件有 319 件條件式領獎、17 件待補證、339 件待整段重播，後者含新增戰鬥轉段的 45 件。這份清單包含先前逐層的結果，合驗本身只核對編譯後的定義、預設關閉與跨任務選路。

[蒼天](hw-quest-status.json) · [紅蓮](sb-quest-status.json) · [漆黑](shb-quest-status.json) · [曉月](ew-quest-status.json) · [黃金](dt-quest-status.json)

基準 5525a4fe。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/arrival-coverage/verify.py`。沿用前次的單一 69971 定義，勿與完整舊 OrbitObject 重複套入。這是補充層清單，未含所有舊提案。所有入口未註冊，實機 OPEN。
