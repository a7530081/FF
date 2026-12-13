# 69151 背負著家人的背影

MEASURED　基準 3b2e6d12。執行 `py -3 -B -X utf8 work/codex/shb-base/69151-active/verify.py`。按 [verified.json](verified.json) 在獨立副本重播，替代 multi-talk 對此任務的處理，未註冊，預設關閉。

- 槽 13 監聽 1029755，ActorSpawnSeq 255、ActorDespawnSeq 2、QuestUInt8A 1、VisibleBool 真、CanTargetBool 假。IsAcceptEvent 與 IsAnnounce 的 143 至 150 都在末段比對 ACTOR10 後回傳真。範圍 7935019 與唯一人物列 7935016 在 815，範圍不能當成角色。場景 16 的 27、33 是領獎與完成。
- [規則](Rule.cs.in) 要求同次作業、前一步、場次、區域代次、可見與可互動、觸發來源均吻合。入圈前已啟用或未啟用兩路各自重載至回報。201 項檢查，150 次預期拒絕，兩路各得 830 與普通品質 26857 一件。包括拒絕單靠舊旗標、換區舊證明及錯誤來源。

INFERRED　沿用場景 0、1 → 7、8 → 12 → 16 及影片 2025 假設。宿主觀察值由測試提供。OPEN　未解讀 CanTargetBool 假的運行語義。需同一場次入圈前後啟用狀態、實例、可互動與場景 16 來源。不能以靜態欄位證明已出現。
