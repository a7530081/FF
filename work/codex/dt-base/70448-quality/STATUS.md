# 70448 固定物品 44085

MEASURED　基準 da6a943d。執行 `py -3 -B -X utf8 work/codex/dt-base/70448-quality/verify.py`。依 [verified.json](verified.json) 在獨立副本重播，使用 fixed-quality-15，替代 desert-items 的同名規則。未註冊，預設關閉。

- 三十個流程同時驗證後續任務，70450 的選項獨立處理。固定物品每次兩件，普通及 HQ 各驗 30 路，重新開啟合成角色後分別核對數量和相反品質。缺觀察、取消未明、未完成、混合、零差額、未隔離及多餘選項均拒絕。
- 全包含回歸共 26580 項檢查、21360 次預期拒絕、180 次結算。本件 HQ 次數看 mealCount。

OPEN　需同一操作的實收前後兩種品質件數與當次事件派送，未推定實際品質。
