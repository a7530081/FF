# 69987「最後的小憩」階段 4

**MEASURED-static。兩個目標的 IsAcceptEvent 與 IsAnnounce 都需要三項條件，缺少位元檢查會誤判。** 對應的 IsQuestEffect 查詢回傳真、各自的計數小於 1、GetQuestBitFlag8 回傳布林假。兩人的條件分開判定。IsAnnounce 僅是提示判斷。角色實際可見性、宿主選場、旗標同步和推進仍 OPEN。

| 人物 | ENpcBase／Level | 目標 | 原生效果查詢 | 計數與旗標 | 關聯候選 |
|---|---|---:|---|---|---|
| ACTOR5 阿莉塞 | 1039823／8959091 | 3 | IsQuestEffect(EFFECT0, 69987, false) | UI8BH ＜ 1，BitFlag8(1) 為假 | 場景 17／過場 2706 |
| ACTOR6 阿爾菲諾 | 1039825／8959093 | 4 | IsQuestEffect(EFFECT1, 69987, false) | UI8AL ＜ 1，BitFlag8(2) 為假 | 場景 18／過場 2707 |

## 回呼與顯示

- 本機 `data/story/scenes/69987.json` 的 source.raw 指向原生 `game_script/quest/044/AktKmg102_04451.luab`。以專案 `tools/story/luab_decode.py` 靜態解碼。PC 從 0 起算。IsAcceptEvent、IsAnnounce 的 PC 137–139 選出 SEQ_4。PC 143、171 分別查兩個效果，最後參數均為 false，表示呼叫參數，不能據此將狀態取反。PC 151、179 讀各自計數，達 1 即返回假。
- **既有摘要漏掉旗標。** 場景 JSON 內這兩個 hooks 的步驟 17、19 展現為真。原生 PC 158–166、186–194 另有 GetQuestBitFlag8、EQ、JMP 和兩個 LOADBOOL。只有讀到布林假才跳至真值分支。提案保留這項限制，未知值不予猜測。
- GetTodoArgs PC 35–50 讀 UI8BH 或 UI8AL，回傳該數值與 0。IsTodoChecked PC 43–64 以 LE、跳轉、兩個 LOADBOOL 比較是否達 1。這兩個顯示回呼沒有讀效果或位元。另有 SEQ_0 特例，回傳兩個 0 與未勾選。QuestSystemDefine 未見 SEQ_0，未提供其值時，顯示欄保持未知。測具中的常數只供分支比較。
- QuestEffectDefine 的 (69987,0)、(69987,1) 分別連到 QuestEffect 60、61，首組三欄各為 (1,0,9)、(1,0,10)。三個欄位的意義未解。EFFECT0、EFFECT1 在任務參數與 QuestSystemDefine 內均無直接數值定義。**INFERRED** 尾碼與子列的對應可供定位，不能把 9、10 或 60、61 當成角色的效果值。提案只接受宿主提供的相同符號、相同最後參數、同一份角色狀態下的查詢結果。

## 同名角色與可見性

9 個位置全部在區域 962 舊薩雷安、地圖 693，Level 為 Type 8，ENpcBase.ENpcData[0] 都是 69987。任務的監聽槽 13–21 都設有 VisibleBool、ConditionBool，AnnounceBool 為假，但只有前兩名是目標，另外七人的原生監聽索引為 255。**OPEN** 這些旗標無法單獨決定角色何時生成、顯示或切換。位置來自 Level，未證明同場出現。

| 其餘角色 | 效果與最後參數 | 原生判定 |
|---|---|---|
| ACTOR7 古・拉哈・提亞 | EFFECT0，false | 效果查詢為真可接受互動，無提示 |
| ACTOR8、9、10 阿莉塞、古・拉哈・提亞、可露兒 | EFFECT0，true | 同上 |
| ACTOR11 艾斯蒂尼安 | EFFECT1，false | 同上 |
| ACTOR12、13 阿爾菲諾、艾斯蒂尼安 | EFFECT1，true | 同上 |

ACTOR8 的 1041252 及 ACTOR12 的 1041255 不能代替兩個同名任務目標。原生 PC 196–286 依序判斷這七人，沒有目標的計數及位元條件。不能將模式 true 的效果結果推為模式 false 的反值。本提案範圍只涵蓋階段 4 的九個效果分支。

## 場景選擇

- 原生原型 0.2 的兩個 SETTABLE 將 PLANDEF_FWINDEX_U8_1_ALIS_CHECKED 與 PLANDEF_FWINDEX_U8_1_ALPH_CHECKED 分別設為 1、2。場景 17 在過場 2706 後的 PC 7、11 呼叫 SetFreeWorkBitFlag(1,1)、SyncWorkOperation。場景 18 在過場 2707 後的 PC 14、18 對索引 2 做同樣操作。_GetFreeWorkInfo 對 SEQ_4 回傳 (2,3)。沒有將這組值解釋成位元組位移。
- **INFERRED** 場景 17、18 是個別目標的候選。過場投影的同名說話者為 1036119、1036118，跟街上兩位 NPC 的 ID 不同。另有同名 Talk 文字鍵分別出現在場景 20、35 及 24、37，不能依名字選場。尚無證據證明寫入與 GetQuestBitFlag8 使用同一份持久狀態，或 SyncWorkOperation 一定會令 UI8BH、UI8AL 變化。
- R10 只作對照。`modules/quests/data/quest_script_bindings.jsonl.gz` 第 2922 行與本機腳本雜湊相符。`quest_callback_contracts.jsonl.gz` 第 72864–72867、72889、72890 行提供函式位置及指令雜湊。`modules/quest_execution/data/quest_progress_execution.jsonl.gz` 第 4452 行列出兩位互動者，沒有官方進度驗證、明確場景編號或狀態寫入指令。既有 `multi-talk-evidence/sample.json` 同樣沒有選場方案。

## 重建與交接

從儲存庫根目錄執行下列命令。

```powershell
py -3 -B -X utf8 work/codex/ew-base/effect-talk/verify.py
```

[verify.py](verify.py) 重新核對 TC 及 R10 的原始資料，寫出 `effect.patch` 及 `verified.json`。只在本目錄的暫存副本檢查及試套。補丁只新增 `tools/ew-effect-talk/effect_talk_69987.py`，不註冊、不改宿主。檢查涵蓋九個位置、兩位目標共 128 種效果／旗標／計數組合、未知讀取、不同角色、接取、修訂版、區域及階段。重播的 128 種組合、9 個位置均通過，預設關閉且未啟用場景分派。可核對 [重建結果](verified.json) 與 [待審補丁](effect.patch)。

[effect.py](effect.py) 的 preview 預設關閉。它只預覽四個回呼結果，不能直接用為授權。visible、scene、credit 一律未知。由 Claude Code 核對同輪角色的效果讀值、兩組同名 NPC 何時切換、選場與跳過、同步前後的位元和計數、回覆重送及重登。未證實前不得自動完成任何目標。
