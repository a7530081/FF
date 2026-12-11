10 重新核對擊殺綁定與原生擺放。清單 187，通過能力篩選 171，三城條件式連續長度 1／1／0。下一能力層為 11 instance-duty。

|層|能力／產出|修補檔與基準|驗證|三城連續長度|等實機／下一步|
|---|---|---|---|---|---|
|既有01–03／E26|won、cutscene、K1接線|Claude已提交5235e88；不再重套|本輪只讀Git/已交付證據，沒有重跑套件|模型1/1/0|181–183與轉場由Claude|
|22第一部分|完整roadmap/json與腳本|沒有新主程式修補；固定5235e88|靜態來源hash、any/unknown與計數一致性；不等於runtime|基準1/1/0；反事實詳roadmap|下一步05|
|05|attune-align，共鳴任務維持關閉|[05-attune-align.patch](05-attune-align/05-attune-align.patch)，基準 d86be35|Quests 48/48、Python 63/63；戰鬥樣本見同層紀錄|1/1/0，清單 187，能力篩選 170|指定晶體已確認；逐目標更新、商人交付與回報待驗|
|06|scene-order，65643 維持 OPEN|[06-scene-order.patch](06-scene-order/06-scene-order.patch)，基準 8faef36，先套 05|Quests 49/49、Python 64/64；戰鬥雜湊見同層紀錄|1/1/0，清單 187，能力篩選 170|同場記錄兩階段的場景號及場景 11 的觸發者|
|07|quest-battle，QB35 結果綁定、未完成配置防護|[07-quest-battle.patch](07-quest-battle/07-quest-battle.patch)，47afe28 加 05、06|Quests 51/51、Python 64/64、61/61、12/12；四組 SHA 一致|1/1/0，187 筆、170 筆能力篩選|QB37 觸發目標、進場與返區|
|08|eobj，67636 對話分類與多實例計數|[08-eobj.patch](08-eobj/08-eobj.patch)，c62ae17 加 05–07|Quests 53/53、Python 65/65、61/61、12/12；四組 SHA 一致|1/1/0，187 筆、171 筆能力篩選|67636 前置 66632；65913 物件成功／取消|
|07b（套在 08 後）|補齊 QB35 的 E25d 重建結果|[07b-catalog-sync.patch](07-quest-battle/catalog-sync/07b-catalog-sync.patch)，c62ae17 加 05–08|Quests 53/53；六份生成輸出逐欄比較|同 08|原版進場仍待驗|
|09|event-enemy，普通計數與候選擺放|[09-event-enemy.patch](09-event-enemy/09-event-enemy.patch)，605a2ad 加 05–08、07b|Quests 55/55、Python 66/66、61/61、12/12；四組 SHA 一致|1/1/0，187 筆、171 筆能力篩選|物件成功、自然生怪與重生時機|
|10|kill-binding，未決計數器與原生擺放校核|[10-kill-binding.patch](10-kill-binding/10-kill-binding.patch)，186bee6 加 05–09、07b|Quests 55/55、Python 67/67、61/61、12/12；四組 SHA 一致|1/1/0，187 筆、171 筆能力篩選|59 個名稱候選、隱藏計數、原生觸發|
|10b（套在 10 後）|七組普通任務敵人原生擺放同步|[10b-placement-sync.patch](10-kill-binding/placement-sync/10b-placement-sync.patch)，186bee6 加前層|全量重建、Quests 55/55、Python 67/67、61/61、12/12；原戰鬥輸出重驗 SHA|同 10|實機觸發與出現順序|
|11|instance-duty，CFC 4／2／3|[11-instance-duty.patch](11-instance-duty/11-instance-duty.patch)，4e6d583 加前層|Duty 10/10、Quests 55/55、Python duty 44/44；雜湊紀錄見同層|1/1/0，清單 187，能力篩選 171|原版進出場、自然首領死亡與任務更新同場核對|
|10c|14 筆推定擊殺名稱|[10c 修補](10-kill-binding/legacy-name-sync/10c-legacy-names.patch)，27f4109 疊至 11|59 筆候選、64 筆對照；Quests 55/55、Duty 10/10|1/1/0，清單 187、能力篩選 171|出生、歸屬和擊殺計分|
|07c|任務戰鬥入口補充|[07c 補丁](07-quest-battle/entry-supplement/07c-entry-supplement.patch)，c3050c6 疊至 10c|Quests 55/55、四組 Python 通過，七組入口逐項重建|1/1/0，清單 187|入口觸發者與 QB53 波次|
|12|同階段擊殺與交談|OPEN，f7a632c 的完整疊層|28 任務、38 階段、46 目標，六個原生分支；Quests 55/55、事件 67/67|1/1/0|擊殺、位元與交談的寫入順序|
|13|表情目標及交談識別|OPEN，2e43f39 疊層|十任務十四階段、Quests 55/55、前端 24/24|1/1/0|CT500 目標實例到 ENpcBase 與無目標任務|
|14|任務限定 NPC|OPEN，4611c14 疊層|2 任務、3 個階段，Quests 55/55、事件 67/67|1/1/0|接取、出現、消失及回報窗口|
|任務 23|全 521 任務逐能力核對|見 apply-order.md|逐項驗證|三城全站狀態與可遊玩長度分列|主程式套用與實機由 Claude Code 負責|

主表見roadmap.md；roadmap.json含521節點、三城折疊站、八起始分支、每步候選greedy分數、每個卡點、23CFC、data56、source行號/hash。evidence.json是小型可審核摘要。

重跑兩支腳本只讀固定Git與自有patch，寫本目錄，不切分支、不套主程式。大型參考、遊戲、state均未讀取；沒有需要連接埠、視窗或實機的操作。
