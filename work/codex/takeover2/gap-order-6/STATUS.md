# 第三波 gap-order-6 場景核對

**OPEN｜缺原複查，禁止據此解除門檻。** work/e27/lanes/WAVE3-SUMMARY.md 第 10、76 行僅留摘要，修正內容截斷。原線 REVIEW.md 缺件。應先取得完整修正清單或由整合者補審。此次獨立核對不能取代缺失的裁決。

**MEASURED｜預設關閉。** gap-order-6-audit.patch 只新增 data/original-client/proposals/takeover2/gap-order-6/order-evidence.json。enabled、registered、live 均為 false，quests 為空。原始 gates、能力、共享場景表及正式任務清單不動。候選與待量測清單分別在 candidates、pending。只讀原線補丁內 JSON，不載入或執行其程式。

## MEASURED｜28 件任務

8 件有候選，11 件原線標為其他分工（本次未替其背書），9 件原列 OPEN。候選 65605、65901、66003、66384、66446、66522、67096、69401 共 41 筆。核對每個頭場在共享表的對象與階段。逐項驗證原線所引 72 次證據，包含重複引用。

| 類型 | 次數 |
| --- | ---: |
| 對話文字／文字鍵／任務日誌 | 9／12／5 |
| 空回呼／相同步驟內容 | 19／4 |
| 方法／說話者鍵 | 6／6 |
| 定義／交易回呼／原生繁中名稱 | 2／1／8 |

使用既有 tools/job_audit/local_excel.py 限列核對 ENpcResident、EObjName 的 Column0，EXD_ROOT 可指定本地表根目錄。相同步驟只略過步驟序號 i。每個標成 EQUIV 的首場必須在相同內容或空回呼群中。sourceLabel 保留原線判讀，dispatch 一律 OPEN。

**INFERRED**　65605 的 4、12、17 可由「離開了、又離開了、再次離開了」與文字鍵區分，但尚無實機分派。69401 的場景 10 有 NpcTrade，交易回呼條件含 SEQ_3 與 ACTOR0；不因此推定已交付。66003 額外的場景 5 交易流程仍待核實。原列 OPEN 為 65682、65792、65884、65962、65992、66080、66318、66488、66883。

## 重現與限制

自寫 verify.py 依 work/codex/arr-base/quest-status.json 的 173 筆 OPEN 且含 order-dp 的任務重新分組。核對 data/original-client/quests/definitions-e25d.json、該目錄 scenes 及 data/story/scenes 的逐列資料。audit.json 記錄 LF 來源雜湊及統計，SHA256SUMS 記錄補丁雜湊。兩次皆執行 git apply --no-index --check，未套用、建置或執行遊戲。第一行生成，第二行唯讀比對。

```powershell
py -3 -B -X utf8 work/codex/takeover2/gap-order-6/verify.py --generate
py -3 -B -X utf8 work/codex/takeover2/gap-order-6/verify.py
```

**OPEN**　實際點選後的首場、續場、取消與成功回傳、進度變化都需實機證據。未新增擁有者決策。
