# 69971 話語無聲

MEASURED　基準 096a1cb8。執行 `py -3 -B -X utf8 work/codex/ew-base/69971-flags/verify.py`。依 [verified.json](verified.json) 於獨立副本重播，取代 69971-sync，預設關閉，未註冊。

- 十二個物件的 IsAcceptEvent 各自檢查 AL 與第 1 至 3 位旗標之一。GetGimmickState 讀取位置後四段都跳至指令 28 的 IsBattleNpcTriggerOwner，沒有在此直接選出正解。場景 6、16、26 有 ProgressTodo 和 SyncWorkOperation，36 只有提示，末段仍要求獨立採計。
- [重播](Probe.cs) 四段各三個候選共 81 條路線。每條交叉四種其餘兩位旗標組合，合計 324 路。每一段測缺前後值、超界、已查過、沒有改變與誤改另一位。36,288 項檢查，28,512 次預期拒絕，其中 24,624 次為憑據反例。324 次合成結算，無重試。
- [規則](SearchProof.cs.in) 的遮罩只表示當段三個候選。INFERRED　假設成功後只設對應一位，未將四段的完整旗標狀態做笛卡兒積。OPEN　成功後是否先清除旗標、實際目標、場景 36 採計及同步時機均需同場記錄。不可用此測試自動指定正解。
