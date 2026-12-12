# 蒼天兩階段任務的接取、交談與回報

**正常入口目前仍有兩道卡點。** 67747「其名聖靈武器」的正式服務能為符合條件的合成角色接取任務，接取本身自然進到回報階段 255。但現有補冊在前端未獲准提供；即使規則已接取，與正確回報者對話也找不到已映射的場景。這次沒有把任務登錄為可玩。

## 為什麼改驗 67747

優先核對的 67279「紅葉傳情」含實際物品交付。原生 Quest 與腳本 ACTOR0 指向托爾斯費爾 1012217，ACTOR1 指向拉妮艾特 1011952。場景 2 呼叫 getNpcTradeItemInfo、SetNpcTradeItem、NpcTrade；條件要求 SEQ_FINISH 與 ACTOR1，交付 ITEM0（2001806）一個。場景 3 才處理獎勵與完成。只以 NPC 交談將它結案會漏掉物品門檻。

67747 僅有兩個正式步驟。原生 ToDo 文字要求「和螺旋港的阿爾達希爾對話」。接取端是田園郡羅薇娜 1013713／Level 5900430，回報端是魔大陸阿濟茲拉阿爾達希爾 1016135／Level 6084431。Quest 要求等級 60、前置 67205「蒼天伊修加爾德」、職業類別 107；原生類別允許 PLD，排除 GLA。已核對腳本的 QuestOffer（場景 0）、QuestAccepted（場景 1）、QuestReward（場景 2，PC 230）與肯定結果後的 QuestCompleted（PC 236）。其餘對話 NPC 也可能通過 IsAcceptEvent，因此不能用「NPC 可互動」推定它會結算。這一列沒有已登錄的資格或交付物品回呼，亦無任務戰鬥、副本宣告。原生場景方法與 R10 回呼原型及指令摘要逐項相符。

**場景選擇仍 OPEN。** R10 的 `modules/quests/data/quest_script_bindings.jsonl.gz` 將 67747 綁到 `game_script/quest/022/jobrel100_02211.luab`；`quest_callback_contracts.jsonl.gz` 將 OnScene00002 綁到原型 0/0/2 與指令雜湊。本機 `data/story/scenes/67747.json`、其 source 指向的原生腳本，以及 Quest 表與 `data/story/quests/quests/67747.json` 的 ToDo/Level 6084431，分別證明「場景 2 肯定回覆可交件」與「seq255 的 ToDo 目標是 1016135」。兩者中間仍缺伺服器選場證據。原生 IsAcceptEvent 允許同一階段的 ACTOR1、ACTOR2、ACTOR0 互動，布林返回沒有場景編號；本機正式場景索引沒有 `data/original-client/quests/scenes/67747.json`，R10 的具名 native_scene_cases_65886 是另一個任務。要唯一綁定，還需權威選場表或原版同一場次連續觀測：該角色任務 67747 在 seq255，對阿爾達希爾 1016135 的 Level 6084431 觸發事件，宿主選出場景 2，並把該場景的回覆與同角色的結算對上。沒有這條連續證據前不新增自動選場。

## 隔離重播結果

| 步驟 | 已驗結果 |
|---|---|
| 合成起點 | 使用新的 PLD 60 角色，指定前史只有 67205 已完成；新任務、下一站、領獎記錄全部尚未建立。另有缺前置、等級 59、不同角色及錯擁有者對照。 |
| 接取前端 | 呼叫已提交的正式 _available 與 _route_Quest，在當前未註冊補冊因 unverified-optional-quest 拒絕。 |
| 規則接取 | 在獨立服務掛入未改寫的兩筆蒼天定義，錯 NPC、等級不足、缺前置均拒絕。QuestAccept 接受 67747 後回傳 seq 255。從正式 GetQuestSnapshot 送回這一結果給前端測具，全程沒有指定活動階段或呼叫 QuestGrant。 |
| 回報者正常互動 | 使用該快照呼叫前端 _route_Quest，記錄為「quest 67747 seq 255 has no mapped scene」。正式 QuestTalk 回覆 not-a-talk-step，沒有付款或改變階段。這是正常交談能到的最遠一步。 |
| 分開驗證回報回呼 | 在已知原生場景 2 的條件下，給正式 _on_return 合成的拒絕回覆，沒有送出進度要求；肯定回覆則產生 complete／67747／1016135／choice 0。將這一筆要求交給上述同一角色的正式 QuestComplete，實付 1,071 gil，重送同識別仍只付款一次。錯角色、錯擁有者與錯 NPC 均拒絕。 |
| 下一站 | 67748「創造新武器」原先因缺前置拒絕。條件式交件後，正式服務允許同一角色向 1016135 接取，回傳 seq 1。不同角色仍缺前置。67748 後面的 IsQualified 與物品交付未走通。 |

**其餘候選。** 621 份定義中只有 38 份恰有兩步；其中 36 份為 accept/report，67650 與 67658 為 accept/unresolved。[逐任務核對表](candidates.md) 列全部 38 個 ID、前置、職業等級、額外資格、物品回呼及接取／回報端點。除本輪規則案例外，其他任務均未做角色流程重播。sources.json 附各列原生腳本路徑、雜湊與選定案例的指令位置。

**重跑。** 從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/optional-talk-route/verify.py`。基準 f9594ae。測具只在本子目錄內的暫存副本建置、本機呼叫既有前端判斷與服務，沒有開視窗、監聽、讀玩家存檔或更動主線。實機選場、原版場景往返及自然發獎仍 OPEN。
