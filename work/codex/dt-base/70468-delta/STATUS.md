# 70468 攜手之路

MEASURED　基準 16c85243，與 fixed-meals 在不同副本並行。執行 `py -3 -B -X utf8 work/codex/dt-base/70468-delta/verify.py`。依 [verified.json](verified.json) 重播，取代 70468-quality，未註冊，預設關閉。

- 44089 數量兩件，可有 HQ。兩種回答分別測普通與 HQ。792 項檢查，444 次預期拒絕，普通兩路、HQ 兩路各得兩件。每路測品質缺值、錯誤任務嘗試、作業與交件人不符、負值、混合品質和寫入前失效。
- [規則](Quality70468Journey.cs.in) 比對宿主觀察的兩種品質前後差額，僅當指定品質增加二且另一品質不變才接受。合成角色獨立核對實得數量與品質。

INFERRED　測試回條以普通 3、HQ 4 為假設初值。OPEN　需實際交件前後的同場數量及品質，未用 Unknown0 決定是否為 HQ。
