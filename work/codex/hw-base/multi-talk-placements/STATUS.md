# 多目標交談的原生擺位

**MEASURED-static** 67248「瞄準！我們的未來」第 1 階段的四個 Type 51 標點各有一個可核對的 Type 8 實例。其餘 11 個任務的 32 位目標也都能對上。12 個任務分布於新生至曉月，沿用 [36 位目標和計數欄位的原始證據](../../expansion-handoff/multi-talk-evidence/STATUS.md)。場景、計數何時寫入與實機流程仍 **OPEN**。

|ToDo|原搜尋標點|實例 Level|NPC|計數欄|範圍中心到該人|此任務範圍內人數|
|---:|---:|---:|---|---|---:|---:|
|0|5918764|5918719|1014834 羅斯特恩斯塔爾|UI8CH|15.5016|3|
|1|5918765|5918720|1014835 喬伊|UI8AL|7.1261|1|
|2|5918767|5918721|1014836 塞萊斯特|UI8BH|15.2998|4|
|3|5918769|5918722|1014837 博朗杜安・德・艾因哈特伯爵|UI8BL|9.6102|1|

原始任務指令 ACTOR1–4 與監聽槽 0–3、ENpcBase.ENpcData[0]、Type 8 的 Level.Object、LGB 實例 BaseId 和轉換快取逐一對上。原生 bg/ex1/01_roc_r2/twn/r2t1/level/planevent.lgb 的四個實例都在 QST_JobMch600_1，LayerId 116948，Include 108858 對應區域 418。快取內的 layerSets 值不能代替原生清單，理由見 [原生圖層核對](../../arr-base/entry-proof-round4/STATUS.md)。

**INFERRED** 以搜尋標點的 Radius 欄原值 203、103、203、103 分別比較四人的三維直線距離，僅用於說明搜尋範圍重疊。第 2 號標點內有四名目標，不能靠該標點的中心或接近程度識別 NPC。這不確定實際互動半徑或搜尋區形狀。

## 其他任務的差異

- 67159、67198、67698 分別為 5、3、3 名。與 67248 一樣從 planevent.lgb 比對，但四組任務計數欄排列不同。應使用既有逐目標欄名。
- 67189 的蓋娃 1000691、艾・斯密・雅恩 1000692 在 133 的 planner.lgb，實例分別是 1170781、1170796，Include 67906。彙總 eventNpcs 漏列；分層 state/conversion-cache/territories/f1t2/scene/layers/planner.json 的 markers 仍保有實例與 BaseId，原生 ENpcData[17] 都指回 67189。
- 紅蓮 68064、68087、68089，漆黑 68816，曉月 69928、69987 合計 17 個目標，未找到相應地圖的彙總快取。直接用本機原生 LGB 與 Level 比對。69987 的兩人還需對應的 EFFECT0 或 EFFECT1，本層只報出此前確認的條件。
- R10 modules/quests/data/route_steps.jsonl.gz 的 36 筆 Interact，均可依任務、階段、角色、區域比對。67248 在第 8853–8856 行，ToDo 順序為 1、3、2、0。每筆均標為未經實機驗證。全體最大點位差約 0.18712，這些作者標點不能當成權威位置或指定對話順序。

## 交接

1. 只使用宿主觀察到的任務、階段、區域、ENpcBase、實際 layout instance。保留原始 ToDo，禁止將 Type 51 的標點當作角色實例。以 67248 第一人為例，參數為 67248、1、418、1014834、5918719。
2. [rule.py](rule.py) 的 `identify(catalog, quest, sequence, territory, npc, instance, enabled=True)` 以 verified.json 載入後的物件作為 catalog。預設關閉或找不到唯一匹配時回傳 None。通過只提供 ToDo、計數欄、原始標點、角色常數和未驗的效果需求。
3. 原有交談計數與選場需獨立驗證。只有先前 65855 的兩個場景候選在舊證據可對到 Talk，其餘擺位正確亦不足以選場。沒有寫入角色、獎勵、進度或正式目錄。

## 驗證結果

已從專案根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/multi-talk-placements/verify.py`。[原生核對程式](collect.py) 讀取 10 份 LVB、10 份 LGB 及上述表格與索引，17 個目標在彙總快取、2 個在分層快取另有印證，17 個未見對應快取。詳細資料見 [逐人清單](targets.md) 及 [驗證證據](verified.json)。

[驗證器](verify.py) 在獨立暫存副本套入 [預設關閉的辨識提案](placements.patch)。合成案例 2,308 項通過，包含 36 次正確辨識、72 次關閉、900 次非法欄位、1,260 次其他目標實例、36 次歧義、4 次誤傳搜尋標點。未執行遊戲或實機測試。
