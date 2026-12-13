# 70493 追尋一切未知

MEASURED　基準 f995173c。執行 `py -3 -B -X utf8 work/codex/dt-base/70493-zero/verify.py`。獨立副本依 [verified.json](verified.json) 重播，取代 escort-gifts，未註冊，預設關閉。

- 場景 27 指令 93 與 99 有 QuestReward 及 QuestCompleted。ItemRewardType 1，固定物品 41759，表列數量零，金錢 1,012。三個選項 41769、41757、41761 各三件。不能據此推算固定數量。
- [重播](Probe.cs) 枚舉五目標 120 種排列。每個合成角色到 255 後以不同操作編號嘗試九組答覆與三項選擇，合計 3,240 組全部回傳 missing-fixed-reward-count。非法選項另行拒絕。每輪核對金錢與四種物品，重開後再確認仍可辨識待交件狀態。
- 三件合計 37,392 項檢查。denied 26,904 與 blocked 3,240 分列。paid 120 全是另外兩件 70784、70837 的回歸測試，70493 零次付款。

OPEN　須同場記錄固定物品與三項選獎前後數量、選擇編號、實收金錢、任務完成及重開後狀態。缺此資料維持封鎖。
