# 商店、傳送與坐騎的預設關閉替代版本

本目錄三份 patch 各自取代第 3、4、5 包中的同名 patch，未接入遊戲、網路或其他已部署服務。原方法的參數、呼叫入口及原本的操作去重資料形狀不變。只有宿主選用多一個 bool 的 overload 並傳 true 才切到新行為；請勿允許客戶端自行選布林值。啟用模式有獨立操作識別，確認重送使用同一模式。

|替代修補|既有呼叫（預設）|可信宿主顯式啟用後|
|---|---|---|
|shops.patch|依原買回行與索引驗證；無效索引仍回 bad-index|validateShop 在取買回行前檢查商店存在；無效商店拒絕且保留金錢與買回列，有效商店可完成交易|
|teleport.patch|保留原本以太網路與共鳴資格規則|validateSource 額外要求起點區域與當前角色區域相符，拒絕時位置不變|
|mounts.patch|入水時解除角色坐騎及座位，保留同伴獨立坐騎與原通知行為|releasePartyMounts 清除獨立坐騎，回報下座成員，其他水中動作沿用既有處理|

獨立八包重播命令為 py -3 -B -X utf8 work/codex/systems/handoff/replay.py --base origin/main --label 新標籤 --variant default-off。三包的 off/on 測項位於各自 patch 內，Quests 與 Travel 檢查均實際執行，結果見 verified.json。build.py 只從基準 Git 物件產生三個提案。歷史 --variant original 使用既有直接變更呼叫行為的修補，供重現以前的測試，勿與這個版本混套。
