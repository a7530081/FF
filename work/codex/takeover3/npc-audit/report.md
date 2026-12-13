# NPC 139–143 合併核對

**OPEN**　合併後 SB 嚴格檢查有 429 筆 layerSets 不符，分布於兩張地圖。沒有改動 NPC、登記、版型或檢查門檻。其餘衝突圖的合併判斷另行核對。

|地圖|主樹 / SB stage NPC 筆數|差異數|instanceId 範例|主樹 layerSets|SB stage layerSets|
|---|---:|---:|---:|---|---|
|399|185 / 185|177|8907352|[3]|[105225]|
|621|261 / 261|252|6955576|[38]|[127487]|

比對 data/original-client/npcs 與 work/e27/lanes/blk-npcs-sb/stage/data/original-client/npcs 同名 JSON。SB 依 sblayout.py 讀原始 LGB 的 LayerSetReferencedList，主樹數值與此讀法不一致。尚待消費端和原始格式證據判定哪一種值適合使用。

## 隔離驗證

採 Python -I -B -X utf8，在專屬暫存目錄限制寫入、封鎖子程序與連線，未讀存檔。以下僅為離線結果。

- HW　tools/original-client/e27_blk_npcs_hw/check.py 與 test_check.py 通過。19 個 NPC 檔、26 條換區線、21 個水晶，713/740 任務 Level NPC 完備。同樹比較無法證明新增覆蓋量。
- SB　tools/original-client/npcs_sb/check_blk_npcs_sb.py 對原 stage 50 張圖執行 --selftest，乾淨輸入零錯，10/10 異常被偵測。對主樹檢查 3431 筆 NPC、46 條換區線、43 筆水晶，以上述兩圖失敗。
- EW　work/e27/lanes/blk-npcs-ew/check_blk_npcs_ew.py --root <repo> --selftest 通過。65 檔、5330 筆 NPC、60 個水晶、13 條換區線，14/14 異常被偵測。
- SHB　未執行。原檢查器鎖定 stage 並呼叫 git ls-files，要求檔案未出現在主樹，無法直接驗證合併後內容。
- DT　未執行。原檢查器會啟動三支 x-dt 產生器，--no-provenance 仍有此動作，且未重導共享 schema 輸出。自動審核拒絕執行裁剪流程的 SHB / DT 副本，兩者維持 OPEN。

HW 產生器僅做語法檢查，未重建。新增工具以專案位置推導路徑，外部索引可用 E27_NJ 指定。舊 lane 及共用模組未改，跨主機整體可攜性未驗證。
