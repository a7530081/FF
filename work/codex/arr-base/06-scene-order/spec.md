# 06 場景順序：利姆薩 65643

**結論（OPEN）**　可以靜態核對任務目標、進度條件及每個候選場景的行為。第 1 段的場景分派仍有兩個來源互相衝突，其中場景 5 與 13 的解碼指令完全相同。保留現行閘門，待同場實機記錄。05 後的名單與連續主線長度並未因這份核對增加。

基準 `8faef362e7446e0d8a68e6f803f69e22be2a3428`。核對的三份 Git blob 前綴為 `72a1ba21`（原生腳本解碼）、`8918062e`（任務表）、`2268aa5b`（生成場景表）。路線圖標記 scene-order 的 208 個任務中，22 個只有這類缺口，186 個另有缺口。本節只對 65643 作逐場景歸因，不能從這一筆將其他 207 筆升級為已驗證。

## 任務、NPC 與場景

|階段|本機資料可確認（MEASURED-static）|待確認的分派|
|---|---|---|
|接任務|發放者 1001028，Level 4102039，區域 181。場景 0 詢問接取，1 含其對話，2 有 QuestAccepted。|0→1→2 為有結構佐證的候選流程；需分別記錄同意與拒絕的返回與 seq。|
|seq1 古雷海法爾|ACTOR1=1002732，Level 4107186，區域 181，ToDo0；UI8AL 未達 1 時可接受事件。場景 5 與 13 都詢問是否使用烏鴉之梯，拒絕時取消事件。兩者整個解碼 steps 陣列相同。|單靠提問、返回值或畫面無法辨識 5、13 哪個對應 seq1。候選配置是 seq1 用 5、seq255 用 13。|
|seq1 兩個物件|EOBJECT0=2001679、EOBJECT1=2001680。任務表將兩者列為 present，todoIndex=255。IsAcceptEvent 在本階段允許兩者，IsAnnounce 對兩者均為 false。|生成器把兩者依序配給 10、11，但場景 10 只有返回，3、6、7、8、9 也只有返回。場景 11 播放過場 202，腳本未指定啟動者。|
|seq255 回報|ACTOR2=1002697 巴德龍，Level 4102072，區域 181，ToDo1。此階段也允許與古雷海法爾互動。場景 12 發放並完成獎勵。|11 的來源、是否必須先於 12，以及場景 13 的實際觸發仍需觀察。|

依據：`data/story/msq/quests/65643.json:52`、193、228、259、267、275、288、296；`data/story/scenes/65643.json:1` 的 defines、hooks.IsAcceptEvent、hooks.IsAnnounce、hooks.GetTodoArgs 與 scenes[*].steps。例外：場景 4 有 HowTo，和純返回的場景分開。生成器輸出的 order-dp 標記在 `data/original-client/quests/scenes/65643.json:213`、273、342、477；526 標記 seq1 只有順序推定，535 的連播順序源自參考實作。

## R10 線索與衝突

參考樹下的 `modules/quest_dispatch/source/sapphire/src/scripts/quest/mainquest/limsa/ManSea001.cpp:77` 將古雷海法爾的兩次互動分為場景 5、13；87–91 與 195–197 指向 seq255 巴德龍先啟動 11，返回後才到 12。該 onTalk 沒有這兩個 EObj 的分支。本機生成表卻將 11 配給 seq1 的 EOBJECT1。台服解碼可核實 NPC、物件、YesNo、過場 202 與獎勵功能，無法在兩個啟動者間定案。R10 隨附 `modules/quest_dispatch/validation/compiler/65643.txt:1` 也記下該參考實作的編譯錯誤。此處只讀行為，未採用其程式或座標。

## 前端與規則端

`work/e25d/tools/build_playable_e25d.py:194` 與 196 在缺映射或僅有 order-dp 時保留拒絕原因。前端由 `work/original-client-run/event_flow.py:337` 選取互動、623 啟動場景；規則依任務與 seq 接收對話及完成事件。scene-order 是路線圖的缺口分類，沒有可直接加入兩端的同名能力。若在指定受控配置取得證據，應只更正已證明的「任務、seq、觸發者、場景、返回條件」並驗證領獎只發一次；開場區進出與傳送維持 Claude Code 的工作範圍。
