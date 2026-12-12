# 68847、68850、68851　捕獲與掉落

基準 b688cdf0。只在獨立副本依 verified.json 的 patches 順序疊加。未註冊，AttachCaptureRoute 和 VisitCaptureRoute 均預設關閉。

## MEASURED

執行 `py -3 -B -X utf8 work/codex/shb-base/capture-68847/verify.py`，再執行同目錄的 rollup.py。1,611 項檢查含 1,185 次預期拒絕，27 次領獎含 0 次 HQ，0 次檔案操作重試。

- 68847 的 IsEventItemUsable 在 9、12、15 查 SEQ_1、ENEMY0、ITEM0。getNpcTradeItemInfo 的 18–19 指向 2002573 一件，場景 14 的三段為 1990、1991、1992。測三種選項與五種獎勵組合。
- 68850 的 GetTodoArgs 與 IsAcceptEvent 核到 2002537 兩件。測兩筆各一件、單筆兩件，拒絕重複掉落與溢量。兩站的 8581、8578 為 ConditionType 1 的值，不推算生成座標。
- 68851 的三物件對應 BL、AL、BH，AH 合計三。測六種順序、重開後重複回執和固定獎勵 26845 一件。

## INFERRED / OPEN

模擬主機提供活體、削弱、捕獲成功、交付和場景回執。生命值門檻、每次掉落量、選項實際分支和 68851 第 2 段觸發來源未定。該段缺少 IsAcceptEvent 對應，必須另有主機確認。領獎檢查不涵蓋實機生成、演出或封包。
