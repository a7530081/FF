# 一般商店開發包

MEASURED-static：基準 3c5cfe3239abf9f46a628e525d492f858d7c977c，shops.patch 可在獨立副本套用。已實際跑 Quests.Checks 47/47，涵蓋未知店號不可買回、已知店號可完成原交易。普通買回有規則補丁；一般兌換仍缺台服欄位核對。

以專案既有 Python 加上 -B -X utf8 extract.py 重建三張表，產物在 out/，精簡樣本見 sample.json。套用 shops.patch 後在隔離副本跑 tests/Reimagined.Quests.Checks。後續核對欄位與驗收步驟見 spec.md、live-checklist.md。OPEN：尚未用原版客戶端驗收。
