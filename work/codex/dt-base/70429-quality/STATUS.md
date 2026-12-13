# 70429 固定物品 44084

MEASURED　基準 caeb74fe。執行 `py -3 -B -X utf8 work/codex/dt-base/70429-quality/verify.py`。依 [verified.json](verified.json) 在獨立副本重播，使用 fixed-quality-15，替代 escort-stops 的同名規則。未註冊，預設關閉。

- 沿用八種路線，另核 70426 與 70433 回歸。固定物品每次兩件，普通及 HQ 各驗 8 路，重新開啟合成角色後分別核對數量和相反品質。缺觀察、取消未明、未完成、混合、零差額、未隔離及多餘選項均拒絕。
- 全包含回歸共 6564 項檢查、5344 次預期拒絕、32 次結算。本件 HQ 次數看 mealCount。

OPEN　需同一操作的實收前後兩種品質件數與當次事件派送，未推定實際品質。
