# 69938 固定物品 27854

MEASURED　基準 6b6cde21。執行 `py -3 -B -X utf8 work/codex/ew-base/69938-quality/verify.py`。依 [verified.json](verified.json) 在獨立副本重播，使用 fixed-quality-15，替代 trail-proof 的同名規則。未註冊，預設關閉。

- 保留原先十五組對話分支並核對同一任務的實收差額。固定物品每次兩件，普通及 HQ 各驗 15 路，重新開啟合成角色後分別核對數量和相反品質。缺觀察、取消未明、未完成、混合、零差額、未隔離及多餘選項均拒絕。
- 全包含回歸共 11760 項檢查、9480 次預期拒絕、90 次結算。本件 HQ 次數看 mealCount。原有 high 欄未累計本件固定獎勵。

OPEN　需同一操作的實收前後兩種品質件數與當次事件派送，未推定實際品質。
