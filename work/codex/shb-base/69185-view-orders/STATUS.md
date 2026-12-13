# 69185 他們的都城

MEASURED　基準 e0ba9513。執行 `py -3 -B -X utf8 work/codex/shb-base/69185-view-orders/verify.py`。獨立副本依 [verified.json](verified.json) 重播，替代 69185-look 的同名提案。預設關閉，未註冊。

- [來源核對](verify.py) 第 2 段槽 2、3 僅 ActorDespawnSeq、QuestUInt8A 不同，槽 7、8 僅 QuestUInt8A 不同。IsEventItemUsable 讀取 GetLayoutId 仍不足以指定槽位。IsAcceptEvent 指令 33 至 44 還檢查 BH 和 bit 2。物品允許使用不能單獨證明已推進。
- [重播](Probe.cs) 將兩種行動順序、兩個物件槽及三個答案分別交叉不查看、只看 7、只看 8、先 7 後 8、先 8 後 7。各 12 路，每路重新建合成角色。14,052 項檢查，11,652 次預期拒絕，60 次取消，72 次查看，120 次目標進度，60 次結算。沒有檔案重試。
- [規則](Look69185Journey.cs.in) 加入事後旗標，拒絕僅有使用成功、事後旗標未變或缺漏、BH 已為 1 但 bit 2 仍假的重複操作。查看圖 731 不推進，仍須獨立張望證明。

INFERRED　旗標變真是本次測試條件。OPEN　待同場查明兩組槽位的路由、實際旗標與計數變動次序、物品消耗、查看是否可略過和張望轉段。未將場景 6 的文字當作實際成功或失敗。
