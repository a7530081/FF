# 紅蓮十四站合驗

MEASURED　基準 182ae008。根目錄執行 `py -3 -B -X utf8 work/codex/sb-base/delta-coverage/verify.py`。核對前 262 份 LF 雜湊，在獨立副本加上 15 份修補，共 277 份合編。本次只重播新增五包，逐包核對結果，未重跑原 262 份全部案例。25,261 項檢查含 18,889 次預期拒絕，253 次領獎含 161 次 HQ，26 次檔案操作重試。

## 合編修正

舊 [post-five](../post-five/tide.patch) 的 RunService.TideVisit 方法與新 [tide-deliveries](../tide-deliveries/tide.patch) 的記錄型別同名，首次合編出現 CS0102。保留 post-five，請用本目錄的 [delivery.patch](delivery.patch) 替代新組的 tide.patch，兩份不得一起套用。新型別為 TideDeliveryProof，新附掛為 AttachTideDeliveries。舊組方法與兩組規則不改。合驗會將新組測試的名稱一併替換。後續整批以本目錄 [套用順序](apply-order.md) 為準。

## 可靠性與範圍

更名後一次重播在讀取背包快照時經 GetInventorySnapshot → SaveStore.Mutate → Persist 中斷。測試將背包快照、角色與前置初始化也改成同一操作編號重試。合驗只針對 IOException 低位 1175、32、33，最多五次，未改主線儲存行為。每組檢查結果必須與單跑一致，重試次數另計。

[逐站](quest-status.json)・[實機清單](live-batch.md)・[逐包結果與雜湊](verified.json)・[未重播](queue.json)

OPEN　檔案操作失敗根因、跨包自然銜接、角色正常進度與實機派送。各包預設關閉，未註冊，未在原版客戶端驗證。
