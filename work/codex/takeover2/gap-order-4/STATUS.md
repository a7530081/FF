# 第三波 gap-order-4 場景核對

**OPEN｜缺原複查，禁止據此解除門檻。** work/e27/lanes/WAVE3-SUMMARY.md 第 10、74 行僅留摘要，修正內容截斷。原線 REVIEW.md 缺件。應先取得完整修正清單或由整合者補審。此次獨立核對不能取代缺失的裁決。

**MEASURED｜預設關閉。** gap-order-4-audit.patch 只新增 data/original-client/proposals/takeover2/gap-order-4/order-evidence.json。enabled、registered、live 均為 false，quests 為空。原始 gates、能力、共享場景表及正式任務清單不動。候選與待量測清單分別在 candidates、pending。只讀原線補丁內 JSON，不載入或執行其程式。

## MEASURED｜29 件任務

10 件有候選，10 件原線標為其他分工（本次未替其背書），9 件原列 OPEN。10 件共 66 筆變動，含重新標註 26、重新綁定 29、新增 8、縮短鏈 3。逐筆核對候選鏈在任務定義及場景表的起點、解碼回呼、文字鍵、空回呼與等價群組。**INFERRED**　65603、66216 僅有行為等價證據，其餘 8 件也不能因此認定場景實際分派。

| 任務 | 交叉核對結果 | 尚缺的證明 |
| --- | --- | --- |
| 65665 | 與 gap-data-3 有 11 筆相同。第 3 段 1000740 分別為 [19] 與 [18,19]。場景 19 對 QB15。 | 是否先走 18，記錄遇到提示前的完整鏈。 |
| 65697 | 與 gap-data-2 包裝在 definition 的 12 筆一致。第 3 段 1003002 的場景 5 對 QB14。 | 是否真的由該 NPC 觸發，而非接在第 2 段場景 4 後。 |
| 65888 | 與 gap-data-3 有 16 筆相同。第 5 段 2001757 分別為 [21] 與 [20]，兩者均僅 return。場景 15 對 QB42。 | 需記錄物件事件選用的場景。gap-data-4 僅見摘要指向 gap-data-3，無獨立定義。 |

上述比較以「階段、對象、首場、播放鏈」多重集合為準，不宣稱其他欄位相同。場景證據含原始行號與步驟雜湊。原列 OPEN 為 65769、65957、65981、66057、66357、66412、66476、66995、70058。

## 重現與限制

自寫 verify.py 依 work/codex/arr-base/quest-status.json 的 173 筆 OPEN 且含 order-dp 的任務重新分組。核對 data/original-client/quests/definitions-e25d.json、該目錄 scenes 及 data/story/scenes 的逐列資料。audit.json 記錄 LF 來源雜湊及統計，SHA256SUMS 記錄補丁雜湊。兩次皆執行 git apply --no-index --check，未套用、建置或執行遊戲。第一行生成，第二行唯讀比對。

```powershell
py -3 -B -X utf8 work/codex/takeover2/gap-order-4/verify.py --generate
py -3 -B -X utf8 work/codex/takeover2/gap-order-4/verify.py
```

**OPEN**　實際點選後的首場、續場、取消與成功回傳、進度變化都需實機證據。未新增擁有者決策。
