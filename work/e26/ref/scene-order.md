# scene-order：任務步驟播哪個 Lua 場景（order-dp 卡點）— 參考資料夾 R10 的可用內容

日期 2026-12-12。全部是離線靜態比對，沒有啟動遊戲或伺服器，沒有改專案資料。
參考資料夾（`D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`，下稱 R10）只讀，沒有執行其中任何程式。

## 1. 結論

1. **R10 沒有「伺服器選場景」的答案。** 它自己逐筆標 `server_dispatch_proven:false`、`official_tw_server_verified:false`。專案已對照的 521 個任務裡，用戶端 Lua 的非場景 hook 只有 22 種名稱（`IsAcceptEvent`、`IsTodoChecked`、`GetTodoArgs`…），沒有選場景的 hook。R10 在其他任務列出的 `OnSequenceNNN`（193 個任務）不在這 521 個之內，沒有看內容。
2. **R10 的 Sapphire 3.3 原始碼與專案已有的是同一份**（439 個檔 sha256 全同，commit `620aed10…`）。不是新證據，不用重抽。
3. **真正新的有三樣**，都能在本機交叉核對：
   - R10 把同一份 TC 7.3 Lua 位元碼實際跑過（VM），每個場景有 `engine_call_count`。與專案靜態解碼互相印證「空場景」。
   - R10 帶了 Questionable（ffxiv-tc-port 分支）全量路線：每步的 `DataId`、`DialogueChoices` 提示鍵、`CompletionQuestVariablesFlags`。專案的場景對照沒用過這兩個欄位。
   - Sapphire 以數值常數解析後，多出 34 個觸發（專案目前用 define 名稱比對會漏）。
4. **可縮小實機量測量的靜態規則**（第 4 節）：最小量測清單 344 個互動裡，98 個（28%）嚴格符合「空場景等價」（對到的場景是空的、Sapphire 若有鍵其場景在 TC 也是空的、兩側高信心錨點之間沒有任何非空場景），選哪個號碼畫面上沒有差別；20 個任務整個任務只剩這一類，做完一次實機確認後可不必逐一量。加上「同序列內容完全相同」是 21 個任務。另有 47 個互動對到空場景但不符合嚴格條件，多半是 DP 排錯，要優先量。Sapphire 同意的只填候選，仍留在量測清單。
5. **六個首卡任務都有候選**（第 5 節）；65643、66207 三方一致，65582、66090 全是空場景，65883 Sapphire 有明確答案而專案現況不同，65849 沒有參考鍵、只能靠順序加一次實機。
6. 以上候選全部是 INFERRED。只有「空場景」「檔案相同」「沒有選場景 hook」是 CONFIRMED-local。

## 2. 分母（避免混用）

| 數字 | 來源 | 意義 |
|---|---|---|
| 1,869 個互動／291 個任務 | `data/original-client/quests/scenes/*.json` 現況（521 個任務、4,881 個互動） | 任何 order-dp 互動 |
| 184 個任務（主線 92＋職業 92） | `docs/tasks.md:17,33` | 覆蓋表上被 order-dp 擋住 |
| 103 個任務／344 個互動 | `work/e25c/live-scene-list.md` | 唯一卡點是 order-dp，且只算完成步驟必經的互動 |
| 實機量過的場景號 | `coverage-arr.json` `liveVerified` | 只有 65881、65719 兩筆，且不是逐場景對話驗證；**沒有可用的實機真值集** |

## 3. R10 相關內容與核對結果

| R10 來源 | 內容 | 本機核對 | 判定 |
|---|---|---|---|
| `modules/quest_dispatch/source/sapphire/`＋`SAPPHIRE_MANIFEST.json` | Sapphire 3.3，439 個任務 handler | 與 `work/world-evidence-pack/v2/.../sapphire_quest_scripts_all.jsonl` 的 `source_file_sha256` 比對：439／439 相同 | 重複，無新資訊 |
| `modules/quest_dispatch/data/all_scene_vm_0..3.jsonl.gz` | 每個（任務、場景、輸入情境）的原位元碼執行結果：呼叫數、回傳值 | Lua 檔 sha256：521 個任務的 nj4h96 原檔與 R10 記錄的 `raw_sha256` 521／521 相同；逐場景比「空」：雙方都空 2,500、雙方都非空 5,111、不一致 59、R10 無資料 168 | CONFIRMED-local（空場景） |
| `modules/quest_execution/data/quest_progress_execution.jsonl.gz` | Questionable 路線 4,299 個任務：每步互動類型、DataId、提示鍵、完成旗標 | 提示鍵對回專案解碼的場景文字鍵；旗標順序對回 Lua define 順序與既有對照 | INFERRED（規則在高信心對照上驗過） |
| `modules/quest_dispatch/data/community_event_graph.jsonl.gz` | Sapphire 常數對 TW Quest 表常數（65643：12 個全同、0 個不符） | 專案自己算：Sapphire 觸發的 1,200 個場景在 TC Lua 全部存在，其中 114 個（9.5%）在 TC 是空場景 | INFERRED |
| `modules/quest_dispatch/data/quest_event_graph.jsonl.gz` | 5,417 個任務的 hook／場景清單、listener 列 | 專案解碼的 521 個任務 hook 名稱共 22 種，都在 R10 名單內，沒有場景選擇 hook；`OnSequenceNNN` 只出現在這 521 個以外 | 521 個任務內 CONFIRMED-local；其餘 INFERRED |
| `HANDOFF_CODEX_CLAUDE.zh-TW.md` §3、`CODEX_CLAUDE_HANDOFF.zh-TW.md` §5–6 | 指向上面模組；說「actor／sequence→scene 要接手者自己建」 | — | 無新資訊 |
| `legacy/r4/lua_native` | 引擎數值常數（OPENING_SEQ_1=1 等） | — | 與場景順序無關 |

59 個不一致：專案算空、R10 有 1–3 個呼叫。看過的例子是只有 `Wait`，或只做 `GetQuestSequence` 判斷（65792 場景 13：R10 有 `GetQuestId`、`GetQuestSequence` 兩個呼叫，專案解碼只剩 `return`）。都沒有畫面內容，但表示專案解碼不列條件式裡的呼叫。

空場景的回傳值（R10 VM）：2,500 個裡 2,486 個回傳 0 個值。

## 4. 規則與測試結果

真值集只有參考等級：Sapphire 3.3 鍵、專案自己的高信心對照（structure／join／order-exact，本身也是推論）。沒有實機真值。

| 規則 | 內容 | 測試 | 結果 | 等級 |
|---|---|---|---|---|
| E 空場景等價（嚴格） | 三個條件都成立才算：對到的場景全空；Sapphire 若有鍵，其場景在 TC 也空；上下兩個高信心錨點之間的場景全空 → 號碼對畫面無差別 | 1,869 個 order-dp 互動 | 208 個；最小清單 344 個裡 98 個，20 個任務全是 E | 空：CONFIRMED-local；「播空場景無副作用」：待實機一次 |
| E 不成立 | 對到空場景但嚴格條件不過 | 同上 | 全部 336 個（錨點之間有非空場景 314、Sapphire 的場景非空 22）；最小清單 47 個、22 個任務 | 多半是 DP 排錯，優先量 |
| D 內容相同等價 | 同一序列裡另一個 order-dp 目標的頭場景解碼內容完全相同（非空）→ 互換無差別 | 同上 | 全部 193 個；最小清單 37 個 | INFERRED |
| S Sapphire 同意 | 專案頭場景在 Sapphire 鍵內 | 依信心分 | structure 388／406（95.6%）、join 128／147（87.1%）、order-exact 188／194（96.9%）、**order-dp 187／410（45.6%）** | INFERRED |
| S 以數值解析 | Sapphire 角色常數用數值對，而不是 define 名稱 | 1,277 個觸發 | 名稱可解 1,200、數值可解 1,234；多 34 個；7 個 order-dp 互動因此有鍵（4 同意、3 不同，都在 65883） | INFERRED |
| Q1 提示鍵接合 | Questionable 該步的 `DialogueChoices.Prompt` 文字鍵只出現在某一場景 → 該場景屬於這個（序列、DataId）互動 | 高信心對照上，鍵唯一者 | structure 25／27、join 24／25、order-exact 15／16，合計 64／68（94.1%） | INFERRED |
| Q1 用在 order-dp | 同上 | 鍵唯一 28 筆 | 13 筆與現況相同、15 筆不同（清單見 5.2） | INFERRED，要抽測 |
| Q2 旗標位元順序 | 同序列多目標時，Questionable 的 byte6 位元（0x80 為第 1）順序 | 73 組 | 等於 define 編號順序 70／73；等於專案頭場景遞增 66／67；等於 Sapphire 頭場景遞增 36／37 | INFERRED（支持既有 F2 規則） |
| R 獎勵前過場 | 領獎場景前一號是純過場且未被使用 → 接收者先播過場再播領獎 | 12 個任務符合形狀 | Sapphire 只涵蓋 2 個：65883 是（10→11），65808 否（只播 3） | INFERRED，弱 |
| R′ 獎勵鏈 | structure:reward 的頭場景對 Sapphire | 178 筆 | 頭相同 167；Sapphire 先播更早的場景再接專案的頭 7（含 65643：11→12）；其他 4 | INFERRED |

依最小清單（102 個任務有對到資料）計算，做完一次實機確認後可免逐一量測的任務：只用嚴格 E 是 20 個（65582、65603、65604、65670、65901、66090、66158、66384、66392、66625、66655–66663、67115）；E＋D 是 21 個。Sapphire 同意不算免量，只當候選。

優先量的兩類：
- E 不成立的 47 個互動（22 個任務：65606、65711、65749、65799、65849、65957、65960、66003、66091、66156、66234、66318、66323、66393、66447、66476、66492、66517、66540、66597、66632、69401）。例：66517 專案給五個物件 2、10、16、22、28（都空），Sapphire 給 2、3、4、5、6；66323 專案給 4、5、6、12、13，Sapphire 給 4、6、8、10、12。
- 非空場景上 Sapphire 與現況不同的任務。

（放寬算法的舊數字：只看「對到的場景是否空」會得到 544／145／24，這個算法會把 65883 序列 3、65849 序列 9 這種排錯也算進去，不要用。）

反例：66043／66082（海都與沙都、森都與沙都）中，提示鍵 `Q7_000_1` 只在場景 12，Questionable 卻在序列 8 對 1004434 用到；66064 則在序列 4。同一場景在不同序列被不同 NPC 使用，**場景號隨序列遞增的假設在這三個使節任務不成立**（INFERRED）。

## 5. 候選

### 5.1 六個首卡任務

| 任務 | 序列／目標 | 現況頭場景 | 候選 | 依據 |
|---|---|---|---|---|
| 65643 | 1／1002732 古雷海法爾 | 5 | 5 | Sapphire `ManSea001.cpp` onTalk：Seq1→5；Questionable 提示鍵 `Q1_000_1` 在場景 5、13；三方一致 |
| 65643 | 255／1002697 巴德龍 | 12（領獎） | **11（過場 202）→12** | Sapphire：SeqFinish→`Scene00011`→Return 呼叫 `Scene00012`。專案現在把 11 給了序列 1 的 EOBJECT1 |
| 65643 | 255／1002732 | 13 | 13 | Sapphire 同 |
| 65643 | 1／2001679、2001680 | 10（空）、11 | 不必對 | 不在 Questionable 路線；Sapphire 沒有處理；TC 場景 3、4、6–10 全空 |
| 66207 | 1／1004599、1004600、1004601 | 1、4、7 | 1、4、7 | Sapphire 鍵 [1,3]／[4,6]／[7,9]；Questionable 旗標 0x80／0x40／0x20 對 ACTOR1／2／3 |
| 65582 | 1／八個靶子 | (1,2)(11,12)…(23,24) | 任一；建議照 Sapphire：EOBJECT0..7→1..8 | TC 場景 1–24、26、27 全空（專案解碼與 R10 VM 一致）。Sapphire 走 `onEObjHit`，先 `eventStart(…Nest…)` 再播 |
| 66090 | 1／五個古舊金幣 | 1、2、8、9、10 | 任一 | 全空；無 Sapphire handler |
| 65849 | 1／1002680 | 2 | 2 | 無 Sapphire；offer 與 RHOTGEIM 之間唯一非空場景 |
| 65849 | 2、4、6／1002108 | 3、17、28 | 3、17、28 | 文字鍵 `_20`／`_30`／`_50`；場景 16、27 是重說前一句的待機版 |
| 65849 | 3／三塊岩石；5／三塊岩石 | (8,9)(10,11)(12,13)；(21,22)(23,24)(25,26) | 同現況 | 每對內容相同（SystemTalk `SYSTEM_000_21`＋`PlayQuestGimmickReaction`），目標互換無差別；對內哪個是對話、哪個是擊中反應要量一次 |
| 65849 | 8／1002679；9／2000284 | 30；31（空） | 30；**2000284 很可能是 32→33，不是 31** | 31 後面緊接未指派的 32（演出）、33（`YesNoQuestBattle`）；嚴格 E 不成立；沒有來源，要量 |
| 65883 | 2／2001468 | 2 與 5 | **2**（`Inventory(true)`；回傳 1 後做用道具動作） | Sapphire `ClsThm050.cpp`（常數名非標準，專案的名稱比對沒抓到） |
| 65883 | 3／2001469 | 6（空） | **事件動作 11 之後播 5**（`POP_MESSAGE`），再生怪 | 同上；嚴格 E 不成立的例子 |
| 65883 | 255／1001709 | 11 | **10（過場）→11** | 同上；專案現在把 10 列在未使用 |

### 5.2 Q1 規則指出與現況不同的 order-dp 互動（15 筆，待抽測）

65607 序列 3／2000951（現 4→鍵在 5）、65614 序列 3／1000460（7→6）、65799 序列 5／1001739（16→17）、65963 序列 1／1010997（4→3）、66043 序列 3／2001666（9→7）、66043 序列 7／2001669（31→29）、66043 序列 8／1004434（38→12）、66064 序列 3／2001667（8→7）、66064 序列 4／1002703（14→12）、66082 序列 3／2001668（9→7）、66082 序列 4／1000109（15→12）、66082 序列 7／2001671（31→7）、66082 序列 8／1004434（38→12）、66426 序列 1／1006383（3→2）、66993 序列 5／1009138（17→14）。

「鍵在某場景」只證明該場景屬於這次互動的鏈，不保證它是頭場景（可能是頭場景之後接著播）。

## 6. 專案可以改的地方

| 位置 | 建議 | 前提 |
|---|---|---|
| `work/e25c/tools/scene_event_order.py:259-269`（`ref_key`） | Sapphire 角色改用 `sapphire_quest_scripts_all.jsonl` 的 `constants_and_enum_values` 數值解析，名稱比對當後備。多 34 個觸發，65883 因此有鍵 | 無 |
| `work/lane-scenes/build_scenes.py:301`（`stepsWithOrderDpOnly`） | 嚴格 E（三個條件，見第 4 節）或 D 時不列為弱步驟，另記 `equivalence: empty｜identical`；對到空場景但嚴格條件不過的，另標 `suspectMisplaced` | 先做 7.1 的一次實機 |
| `work/e25c/tools/live_list.py:17` 之後 | 清單加「類別」欄，E／D 每個任務只留一筆代表；E 不成立的排最前；候選欄填 Sapphire 與 Q1 的場景 | 無（只是清單） |
| `work/lane-scenes/scene_mapper.py:220` 起的 `compat()` | 加一個錨點來源：Questionable 提示鍵唯一出現的場景（basis `join:questionable-prompt`） | 先抽測 5.2 兩三筆 |
| `work/lane-scenes/scene_mapper.py:329-334`（空單位成本） | 同序列多個 eobj 目標、候選全空時，不要兩個一組硬配（65582 的 (1,2)(11,12)… 沒有依據） | 無 |
| `data/original-client/quests/scenes/65643.json`、`65883.json`（由產生器重建，不手改） | 接收者鏈：65643 為 11→12；65883 為 10→11；65883 序列 3 的 2001469 對 5 | 實機確認後 |
| `work/original-client-run/scene_flow.py:89-98`（`min_rank`） | E 類可視為 rank 2 | 7.1 之後 |
| `tools/story/luab_decode.py`（解碼器） | 條件式裡的呼叫目前不列成步驟（65792 場景 13）；判空時應分「真空」與「只有序列判斷」 | 無 |

## 7. 仍須實機量測（最小集合）

1. **空場景一次**：65582 序列 1 對一個靶子播場景 1（或 66090 的金幣）。要看：用戶端回傳什麼、事件是否正常結束、完全不播場景只送事件開始／結束是否也可以。這一次決定嚴格 E 的 208 個互動（清單內 98 個、20 個任務）。
2. **65643**：場景 5 回傳 1 之後的換位；巴德龍 11→12 是否連播。
3. **65883**：2001468 播 2 的回傳與用道具動作；2001469 事件動作後播 5；10→11。
4. **65849**：岩石一對（8、9）各是什麼觸發；2000284 是 31 還是 32→33。
   其餘「E 不成立」的 21 個任務照第 4 節名單排在前面。
5. **Q1 抽測**：65607 序列 3、65614 序列 3 各一筆，決定 15 筆是否照鍵改。
6. 66207 的 1／4／7 已三方一致，併入既有交付視窗量測（M2）。

版本提醒：Sapphire 是國際版 3.3；Questionable 是 TC 移植分支（commit `d846d276…`），比較接近但不是從 7.3 TC 封包來的。兩者都不能單獨升級成已確認。

## 8. 附帶發現（不屬本題，交給對應主題）

- 66090：Questionable 用 byte6 位元旗標（0x80、0x40…）表示各金幣完成；TC Lua 的 `IsAcceptEvent` 卻讀每個目標各自的 `UI8AL`／`UI8BH` 計數，總數在 `UI8AH`。兩種表示法要在任務進度主題核對，不能只照 Questionable 的旗標寫。
- R10 hook 名單裡有 `OnSequence001…`（193 個任務）、`IsActionTarget`（156）、`IsTargetingPossible`（356）、`IsEventVisible`（219）。ARR 用得少，之後的資料片會遇到。
- 說話者代號（BROENBHAR、RHOTGEIM）等於英文 NPC 名。R10 和專案都沒有英文 ENpcResident 名表（搜過未壓縮檔，無）。若日後從 Garland Tools 取得英文名，可以把大量 talk 類 order-dp 升成 join。

## 9. 工具（`work/e26/ref/tools/`，venv python `-I -B -X utf8`，全部唯讀）

| 檔案 | 用途 |
|---|---|
| `scene-order_eval.py` | Sapphire 同意率、Q1、Q2、獎勵鏈；另有放寬版 E／D 分類（已被 eval4 取代）；輸出暫存到 `%TEMP%/scene-order_eval.json` |
| `scene-order_eval2.py` | 最小清單重分類、六個首卡、Sapphire 檔案相同性 |
| `scene-order_eval3.py` | Sapphire 數值解析、獎勵前過場 |
| `scene-order_eval4.py` | 嚴格 E／D、521 個 Lua 檔 sha256 比對、本機 hook 名稱統計（第 1、4 節採用的數字） |
| `scene-order_emptyx.py` | 專案空場景 對 R10 VM 呼叫數 |
| `scene-order_lua.py`、`_projstat.py`、`_sapcov.py` | 專案資料摘要 |
| `scene-order_peek.py`、`_qpe.py`、`_qpe2.py`、`_hooks.py`、`_sqlite.py` | R10 資料唯讀檢視 |
