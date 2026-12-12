# 67159 莫古靈的答覆

**MEASURED-static** 正式載入器在原蒼天提案讀到 Qty 0。補回任務表的計數欄後讀到 1，單用通用 Talk 仍會只談一人就進第 2 階段。新規則在獨立副本驗完五人全部 120 種順序，服務另以 R10 順序接取、關閉重開、交件和重送，合計 11,693 項檢查。預設關閉，沒有註冊或實機。

## 原始檔與條件

原生 Quest、Level、ENpcResident、任務檔 `data/story/quests/quests/67159.json` 與 `data/story/scenes/67159.json` 對照後，再讀原始腳本驗證各函式呼叫。見[逐人數據與雜湊](verified.json)及[獨立目標讀取位置](../../expansion-handoff/multi-talk-evidence/STATUS.md)。全部在區域 400。

|原生目標|NPC|Level|讀取欄位|候選場景|同名發話的後段場景，不能計入|
|---|---:|---:|---|---:|---:|
|阿爾菲諾|1013586|5888306|UI8CL|2|13|
|艾斯蒂尼安|1013587|5888308|UI8AL|3|12|
|伊塞勒|1013588|5888309|UI8BH|4|14|
|嘉恩・艾・神納|1013589|5888310|UI8BL|5|15|
|咕波洛・叩普|1013590|5888311|UI8CH|6|16|

**INFERRED** 第 1 階段候選依發話鍵、監聽槽與離場動作分配，場景 2–6 都有 WalkOut。5 另綁定兩名白蛇守護人，原生順序為 5888314、5888313。場景 7、8 不能代替嘉恩・艾・神納。第 2 階段與接取均在莫古靈 1012077、5814707，必須按當前階段識別。候選 10 呼叫過場 823，假設成功結束才進 255。在莫古唐 1012078、5814708 回報的候選 11 同時包含 QuestReward、QuestCompleted。

R10 `modules/quests/data/route_steps.jsonl.gz` 第 8256–8266 行，五人依索引 0、1、3、2、4 排列。CompletionQuestVariablesFlags 的遮罩全部在第六個位元組，無法代替 GetTodoArgs、IsAcceptEvent 與 IsAnnounce 實際讀取的五個欄位。重播只借用路線順序。各人成功時分別寫 1、全部完成後清空是規則假設。

## 套用與驗收

1. 以 [94 站定義](../01-definitions/README.md) 的未註冊副本為輸入。依序套用 [independent.patch](independent.patch)、[mog.patch](mog.patch)、[counters.patch](counters.patch)。最後一份的 project 只在 enabled=True 時產出新物件。未指定開關時，原資料不動。
2. 宿主核實同一角色、當前任務、場景回傳與綁定實例後才可呼叫 MogDialogueConfirmed。接取、交件前再核對 Endpoint 與正式服務條件。必須攔住通用 Talk 的舊路徑，拒絕後不可回退。這三份提案不更動現有分派。
3. 執行 `py -3 -B -X utf8 work/codex/hw-base/mog-dialogues/verify.py`。基準 a4bc1d5。驗全部 8 組前置集合、600 次逐人合法交談、錯場與交換守護人、重複及失敗回傳。正式服務在獨立副本以騎士 60 級和三筆前置 67156、67157、67158 起跑。第 2 人後重開服務，確認原計數，完成第 5 人後仍拒絕缺少 823 的回報。合成交件淨增 485 Gil 僅一次，正式規則認可 67160 前置。

**OPEN** 採用合成的場景成功收據與過場完成。未測用戶端實際選場、畫面、地圖移動、原生寫入時機或 67160 的實際接取。下一場先核對 5 的兩名守護人、回到莫古靈時的 10 與 823、回報時的 11。
