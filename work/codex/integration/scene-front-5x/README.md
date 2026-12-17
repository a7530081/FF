# 5.x 過場試驗前端

正式實作與專屬測試已移到 `work/original-client-run/expansion_scene_proof.py` 與 `test_expansion_scene_proof.py`。這裡只記錄驗證結果。

`OF_SCENES_NEW=1` 且 `OF_EXPANSION_QUEST_TRIAL` 明確選取任務並開啟 `OF_EXPANSION_SCENE_PROOF=1` 才會載入對應路線。關閉過場試驗時，僅略過 69546、69550。原 16 筆 `plans.json` 不變，每次在記憶體中對已核對的路線套用 [過場對照](../scene-review-5x/clips.json)。

| 任務 | 階段 | 場次 | 完成的過場號碼 | 影片編號 |
| --- | --- | --- | --- | --- |
| 69546 | 1 | 3 → 4 | 4 | 2430 |
| 69546 | 255 | 8 → 9 | 9，需同場選獎成功 | 2431 |
| 69550 | 1 | 4 → 5 | 5 | 2436 |
| 69550 | 255 | 11 | 不附 `cutsceneDone` | 無 |

只在末場正常結束後送出一次原有階段操作。過場取消、跳過前置對話、選獎無效或收到過期回覆時，前端不得自行推進日誌。67778 的兩段影片仍只對應場 4。70062 的三段影片仍同屬接取場 2，沿用原接取結果，不增設傳送。

## 離線驗證

在 `work/original-client-run/` 以既有 Python 執行 `python -B -m unittest -q test_expansion_scene_proof test_expansion_quests test_expansion_fields`。三組共 35 項通過。測試使用本機定義、既有前端與合成的主機回覆。

## 待實機確認

需確認兩條路線實際播放順序、跳過與取消時的返回值、69546 場 9 選獎及 69550 場 11 獨立回報。過場與對話的相鄰關係屬試驗推定。未啟動遊戲或連線。
