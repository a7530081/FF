結論：65643 的靜態場景與候選順序已整理；中段 order-dp 配對仍需擁有者逐一試播，不能因切換 cutscene 就宣稱解鎖。

讀到的類型、NPC/物件與場景號為 MEASURED-static；playPlan 的排序來源為結構／推論，下面試播策略標 INFERRED。

| 序列 | Actor/類型 | 候選場景 | 資料信心 |
| --- | --- | --- | --- |
| 0 | 1001028 / talk-issuer | 0 對話/空handler, 1 對話, 2 對話 | structure |
| 1 | 1002732 / talk | 5 對話 | order-dp |
| 1 | 2001679 / interact-eobj | 10 對話/空handler | order-dp |
| 1 | 2001680 / interact-eobj | 11 過場 | order-dp |
| 255 | 1002697 / talk | 12 對話 | structure |
| 255 | 1002732 / talk | 13 對話 | order-dp |

建議試播（INFERRED）：先 0→1→2，確認接受時的 EventReturn 與任務 seq=1；這段有 offer 結構依據。中段先獨立測 scene 5 的 NPC 對話，再於同一狀態獨立測 scene 10（空handler）與 11（Cutscene 202），逐次關閉事件，記錄回傳狀態與畫面；不要把獨立測試直接當遊戲中的自動連播順序。最後才試 12（reward）及另一 NPC 的 13，對照 seq=255／完成回覆。

理由：scene 5、10、11、13 只有 order-dp；scene 10 的空handler 與 scene 11 的事件物件不能直接按數字拼成 NPC 對話鏈。場景由伺服器選，客戶端不會主動請求正確順序。實機前仍需Claude提供受控試播入口；本批未新增繞過規則的公開指令。

來源：data/original-client/quests/scenes/65643.json interactions[*]、unusedScenes、readiness；src 對話選取由 event_flow._scene_begin / scene_flow.SceneRun 執行。完整擷取見 scene-evidence.json。
