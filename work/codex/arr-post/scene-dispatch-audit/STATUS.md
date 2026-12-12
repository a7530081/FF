# 場景重播的輸入與 66614 的分派衝突

**OPEN。** 66614「黑魔的引導，法師的真實」階段 3 有三個原生監聽目標，現有場景表卻把 16、17、18 分給階段 2 的不同對象。R10 對這三幕只提供合成情境，不能裁定誰觸發哪一幕。沿用 [三人對話](../three-talks/STATUS.md) 的拒絕結果，不改場景分派。

|場景|本機表中階段 2 的暫定對象|台詞鍵線索|R10 重播行／原始追蹤行|
|---|---:|---|---|
|16|1007889|KAZAGGCHAH|6455–6456／2202|
|17|1007890|DOZOLMELOC|6457–6458／2203|
|18|1004597|DAZA|6459–6460／2204|

- **MEASURED-static** 本機 `data/original-client/quests/scenes/66614.json` 中三個都是 order-dp。階段 3 的 1007871 卡扎古・春、1007872 德佐爾・梅羅克、1007873 第269團募緣修士 韃札全部在 noScene。原生監聽與讀取計數在 [三人來源](../three-talks/verified.json)。
- R10 `modules/quest_dispatch/data/all_scene_vm_0.jsonl.gz` 上述 6 筆輸入僅有階段 0、255，目標 1006753、區域 0。`original_scene_traces_0.jsonl.gz` 的追蹤雜湊吻合，Talk 接受的是符號 SELF，未回傳選場結果，native_client_engine_executed 為假。
- `quest_event_graph.jsonl.gz` 第 1079 行的 server_dispatch_proven 亦為假。其他五組對話任務同樣未證明伺服器分派。
- 合併檢視 all_scene_vm、shared_scene_vm、scene_profile_attempts 和 native_scene_corpus_cases 的同腳本同場景資料，共 98 筆檔案列，含同一合成樣本的不同表示。沒有一筆同時帶入該對話的階段、該階段目標之一與對應區域。這不推翻原生對話計數，也不能當成 98 場實機。
- **INFERRED** 台詞鍵與名稱可供核對。需先在階段 2 確認實際場景，再在階段 3 逐一對齊擺位、互動 NPC、所選場景與該次計數更新。若前段已採用同一場景，須先確認能否共用。

根目錄重跑 `py -3 -B -X utf8 work/codex/arr-post/scene-dispatch-audit/audit.py`。只讀本機腳本與 R10 壓縮列。[逐筆輸入、原生腳本雜湊與不同階段](verified.json) 已省略對話內容。
