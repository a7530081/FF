# 07d 正式定義檔同步

07c 核對並同步了場景檔與工程檢查使用的 `definitions-e25c.json`。E25d 完整重建對照顯示，安裝使用的 `data/original-client/quests/definitions-e25d.json` 還有 65592、65612、65975、66103 四筆歷史互動保留舊戰鬥入口。07d 各清除一個 startsQuestBattle。套後 518 筆定義與 07c 的 E25d 完整重建逐欄相同。可玩名單、能力閘門、遊戲規則與封包均無變更。

獨立副本先套 07c，再執行 `python -B apply-07d.py --root <獨立副本>`。兩種工作樹行尾產出的邏輯 SHA-256 一致，見 verification.json。07c 的工程回歸仍可重跑；本次另做逐欄生成結果對照，沒有重跑 JobSim 或啟動遊戲。
