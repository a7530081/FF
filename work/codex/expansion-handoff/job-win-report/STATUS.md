# 七段戰後接續至回報

MEASURED　基準 f9c4c7a5。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-win-report/verify.py`。在獨立副本依 job-coverage/stack.json、job-direct-wins/direct.patch、job-emote-locations/locations.patch、job-site-credit/sites.patch、[postwin.patch](postwin.patch) 試套，使用 job-battle-steps 守衛投影。85 項斷言、7 條路線、8 次戰後事件、7 次回報。每次戰後互動與回報前重開，拒絕提前回報、錯誤 NPC 與二次領獎。見 [verified.json](verified.json)。

|任務|合成起點與銜接|
|---|---|
|67553|第 1 段取物、交付、第 3 段戰鬥、地點 5932009、回報|
|67236|第 4 段戰鬥，接同一 NPC 1014762 兩次對話再回報|
|67240|第 2 段戰鬥，接搜尋會合再回報|
|67599、67561、68113|分別自第 5、3、2 段戰鬥接對話再回報|
|68121|第 3 段戰鬥，接第 4 段交付與回報。另拒絕 9 種錯誤交易|

更正　先前 job-direct-wins 記為缺條件的 68121，第 4 段在 job-item-steps 已有交付證據。重核 getNpcTradeItemInfo 指定 1021783、2002194 一件，Level 6872725。OnScene00011 的 PC 28、31、34、40 有交易呼叫。

INFERRED　68121 的場景 11 是交易候選，段落定義 scenes 為空，未證實派發。預設關閉，僅接受可信宿主證實該次交易成功、持有量由 1 到 0 的回報，不自行扣物。

OPEN　實際派發、取得來源、宿主事件與戰鬥勝利、職業資格、自然受理及實機仍待驗。僅測既有合成資料，沒有整合主程式。
