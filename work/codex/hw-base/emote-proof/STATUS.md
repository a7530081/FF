# 67775 表情資格

MEASURED　基準 875044fd。本機 Quest 67775 的 EmoteReward=122，Emote 122 的 UnlockLink=306。對照 data/story/msq/quests/67775.json 第 150–153 行與 ClientStore.cs 的欄義。來源表證明編號，未證明授與時機。

INFERRED　[預設關閉提案](derived.patch) 只回傳資格候選，呼叫端須從同一角色的同一交易取得兩份紀錄。任務已完成、已領獎且不在進行中才回傳 306。不寫商城、沒有直接發放、沒有更改前端。

重跑 py -3 -B work/codex/hw-base/emote-proof/verify.py。獨立副本先套用[缺列保護](../late-endpoints/require-row.patch)，再試套本提案。25 項檢查，三個合成角色重開後結果一致。QuestGrant 測試完成不放行，選缺列物品 14392 被拒絕時不放行，選 5825 交件成功才回傳候選。預設均無輸出。

OPEN　直接建立交件段。紀錄交集無法證明兩筆紀錄的來源與先後，宿主須確認可信的結算來源。舊紀錄、派送、實機和連續流程仍待驗。
