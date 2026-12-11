# B6 場景順序

208 個任務中，已按原表索引核對全部 2,911 筆已分派互動及 916 筆未分派項。台服靜態 Lua、原始 listener 與參考執行紀錄可以告訴我們候選場景做什麼，正式服對指定進度與角色選哪一個，仍待實機。此層沒有啟用新任務或修改場景資料。

| 分類 | 筆數 | 證據 |
|---|---:|---|
| 結構錨點、角色交集、精確順序 | 1,356 | 分別為 461 筆 structure、585 筆 join、310 筆 order-exact。各列保留原有 basis，包含純順序的推定。 |
| E，嚴格空場窗口 | 172 | 現行鏈、Sapphire 如有對應的場景、相鄰錨點間全部 Lua 場景均只有 return/wait。170 筆另有 R10 已記錄情境引擎呼叫全為零，另 2 筆未達這項條件。仍可能有不同回傳值與任務效果。 |
| D，同序列頭場景指令簽章相同 | 149 | 重現參考算法後，再保留文字、說話者及條件，比較整段播放鏈與返回分支，140 筆有至少一筆整鏈相同。僅有同一頭場景的比對不代表已識別另一個場景號。 |
| e-fail，空場疑似配錯 | 312 | 已配場景為空，但錨點窗口或 Sapphire 候選包含非空場景。優先取得伺服器的選場紀錄。 |
| U，仍待判定 | 922 | 保留動態對齊、原始 Lua、提示鍵與跨版本參考，採不同來源時可回看逐列衝突。 |
| noScene，服務端未配 | 916 | 47 筆有 Sapphire 或提示鍵線索，869 筆無特定候選。含 316 筆 kill；這些有些可能原本就不應播場景。表中另有 304 筆 talk、59 筆 report、50 筆物件互動等，不能概括免測。 |

## 可核對的路徑

- 母體為 `work/codex/arr-base/roadmap.json` 的 `input_graph[].missing` 含 `scene-order`，共 208 筆。102 筆能連到主線站號，106 筆無主線站號。只有 22 筆在此模型沒有其他缺口。
- `interactions.json` 依任務保存 `rows`、`noScene`、`unused`、原始 Lua 場景號與各場景的 VM 情境數/最小呼叫數/最大呼叫數/錯誤數。正式映射路徑為 `data/original-client/quests/scenes/<quest>.json#/interactions/<index>` 或 `#/noScene/<index>`；Lua 核對 `data/story/scenes/<quest>.json` 的 `scenes[].scene`、`steps`。每列保留 phase、actor、候選、head、chain、播放條件、分支與證據。選取候選時先看原始列 `basis`，提示鍵對到同任務 Lua 的場景號才納入，Sapphire 限同角色且同序列或供該角色全序列使用。兩者均是推定。若候選只有目前的 head，表示沒有其他正向線索；在窗口內、未列為候選的場景仍可能是正解。
- `R10class` 重算 `work/e26/ref/scene-order.md` 第 4 節的演算法。 `sameSignature`、`identicalChain` 是同任務 rows 的索引；前者沿用去除文字與說話者等欄位的頭場景簽章，後者保留這些欄位，比對整段指令、分支條件及前一場景。兩者都不證明伺服器派發。錨點窗口為開區間；Sapphire 未列出該角色時可符合 E，`sapphire=[]` 會顯示此情況。
- R10 只讀四份 `modules/quest_dispatch/data/all_scene_vm_[0-3].jsonl.gz` 及 `modules/quest_execution/data/quest_progress_execution.jsonl.gz`，按任務、場景、序列、角色及提示鍵交叉核對本機資料。旗標保留原值，不用旗標替演算法指定場景。Sapphire 使用本機既有 normalized 方法與數值常數；未執行 R10 內的程式。
- 歷史最小清單的 344 個互動在目前母體命中 102 個任務，重算得 E 98、D 37、e-fail 47、U 162。20 個任務的歷史必測項全部為 E；容許 D 時為 21 個。這個分母小於全體 208。任一代表案例成功只能證明當次情境；不能把其場景號或選項結果套給其他任務。

## 怎樣用最少的實機時間

1. [實機清單](live-checklist.md) 按主線 route_stations 的實際一基站號排序，同站優先完成其他門檻少、剩餘個別量測少的任務。非主線保留其分類，不虛填站號。 `schedule.json` 的 `measure` 是需單獨觀察的列索引，`sameEmptyWindow` 是可併在同次遊玩順手留 log 的空窗口。189 個任務共 551 筆屬完成步驟或歷史必測，111 筆嚴格空且有 VM 對證，視覺篩查可先量其餘 440 筆；若要確認正式場景號，551 筆均須留下分派紀錄。其餘 19 個任務須先看 noScene、附帶互動與其他門檻。 `measurement.json` 另含 96 筆有來源衝突的附帶互動，共 647 筆，索引為 [quest, interactionIndex]。
2. 海都第 1 站 65643，同一趟收 seq1 與 255 點 NPC 1002732 的 5/13，另收 seq1 物件 2001679、2001680 與回報 NPC 1002697。辨識誰啟動播過場的 11、11 是否先於 12，以及各選項後的 seq。沙都第 4 站 66207 在同一序列量三位 NPC，分別核對 1/3、4/6、7/9；森都第 5 站 65981 核對 seq3 物件 2001194 的候選 5。相同畫面時以服務端派發 ID 及完成返回值判斷。無主線站號的 65883 優先核對同階 Sapphire 與目前場景不同的物件；65582、66090 可用作空場視覺基準。
3. 回填專用 `observations.json`。每筆鍵為 `任務/interactions/索引` 或 `任務/noScene/索引`，值含 `build`、`traceRef`、`seq`、`actor` 及單一 `observedPlan` 欄；依實測次序填入 `scene`、`returnValues`、`nextSeq`、`outcome`。已實測沒有播場景時明填 `scene:null` 及對應 outcome。條件不同或拒絕/接受分支請在 outcome 與紀錄中區分。空白表示尚無證據。執行 `check-observations.py observations.json` 會核對身分、編號及來源，輸出該改的確切 JSON 路徑，不回寫遊戲資料。
4. 原表 `headScene`、`scenes`、`playPlan` 是相依的衍生欄位。實測後須在產生器的對應 mapping 設正確序列、actor、listener 和場景鏈，重生三欄，由 `work/original-client-run/scene_flow.py` 讀取播放計畫。現行 `work/lane-scenes/build_scenes.py:130` 的 `apply_overrides` 還會移除同序列同演員及重疊場景的映射、建立 NPC report；多物件、同 actor 不同 listener、共享場景及非回報不能直接套用此捷徑。其他能力門檻亦需獨立通過。

## 重跑

使用專案既有 Python 在隔離副本執行 `python -B -X utf8 index-scenes.py <checkout>`，再執行 `python -B -X utf8 render-checklist.py`。本次使用 14 層驗證副本 `07-quest-battle/entry-supplement/verify-open14`，HEAD 為 `4611c1490e0ffbf013cad47dc1c13cc2161673ed`，已重播 05 至 07c 的 11 份補丁。這批修改只產生離線資料與人工量測清單，沒有實機證據。
