> 這份檔案由專案總整理文件轉出。內容依對話紀錄與公開資料寫成，沒有對過實際磁碟，動手前請先對照實際檔案。

### 六、任務戰鬥、技能解鎖、任務結算（第 6 包）

任務怎麼對到戰鬥

- 任務的定義表裡有戰鬥編號與兩個區域，一個是戰鬥用的區域，一個是野外的區域。（Sapphire master，src/scripts/quest/mainquest/gridania/ManFst005.cpp）
- 5.x 的對法：ContentFinderCondition 表裡連結類型等於 5 的列，內容欄就是 QuestBattle 的列號，區域取該列的區域欄。QuestBattle 表的任務欄可能是陣列事件處理器的編號而不是任務編號，要再展開一次，取最後一個非零值。（Sapphire develop，src/world/Manager/TerritoryMgr.cpp 的 createQuestBattle）
- 推論：7.x 走 5.x 這條路。紀錄裡對不到資料的 7 筆任務戰鬥，先查是不是卡在陣列事件處理器這一層。

開始

- 任務播「要進入戰鬥嗎」的場景，旗標是隱藏快捷列。第一個結果等於 1 時，先結束任務事件，再建立副本並把玩家傳進去，傳送類型是 0xB。傳送前記下原本的區域、座標、朝向。（Sapphire master，ManFst005.cpp 的 Scene00003Return；TerritoryMgr.cpp 的 createAndJoinQuestBattle）
- 進場座標由每場戰鬥的腳本寫死。
- 區域初始化封包：master 不帶內容編號。develop 帶 ContentFinderCondition 編號與兩個位元遮罩 0xFF 與 0x2A。

導演

- 導演編號是 0x8006 左移 16 位再加 QuestBattle 的列號，例如第 11 場是 0x8006000B。（Sapphire master，src/world/Event/Director.h）
- 進場時對自己送角色控制類別 0x64，參數是導演編號與內容編號。客戶端回指令 0x321。伺服器再送任務提示與導演變數封包，序列從 1 開始。任務提示的參數是當下的時間與 0x0708。（Sapphire master，src/world/Territory/QuestBattle.cpp 的 onInitDirector）
- 離開區域時送類別 0x65 清掉導演。

開場動畫與開打

- 客戶端對導演編號送進入區域事件，腳本播導演的場景 1。旗標是一組過場用的組合，其中包含用途不明的 0x00100000。
- 開打條件：載入完成、導演初始化完成、進場事件播完、不在過場中，再等 1250 毫秒。然後以類型 13 開始事件，播場景 60000，把導演序列設成 2，腳本生成敵人與友方。（Sapphire master，QuestBattle.cpp 的 onUpdate）
- 敵人與友方用定義表裡的版面實例編號生成。友方就是一般的戰鬥 NPC，只在伺服器端標成友方，生成封包裡沒有這個標記。仇恨用手動設定，敵人對友方 10000，對玩家 1。血量是寫死的，腳本裡常標註待查。
- 增援在首領血量降到特定百分比時生成，各用一個變數確保只發生一次。
- 時間限制有存下來，但沒有任何地方檢查。也沒有送副本那種開始與計時的導演事件。

勝利

- 條件是敵方 NPC 的數量為 0。沒有任何「通關」的導演事件：播場景 60001，再播導演的場景 6，然後腳本把任務序列設成 2，把玩家傳回原本的位置，傳送類型是 0xD。（Sapphire master，QuestBattle.cpp 的 success；src/scripts/instances/questbattles/ChasingShadows.cpp 的 onDutyComplete）
- 回到野外後，任務自己的進入區域處理在序列 2 播戰後過場，再換下一個序列。

失敗

- 玩家倒下由戰鬥腳本偵測。導演序列被設成 0xFE，6 秒後把玩家送出去。任務序列不變，所以可以回起點再進一次。
- 沒有重試流程：沒有重來的詢問，沒有播失敗場景。友方倒下不算失敗。

三個可以對照的例子

- 65981：戰鬥 11，戰鬥區域 233，野外 148。
- 66086：戰鬥 37，區域 270 與 141。
- 66079：戰鬥 35，區域 252 與 134。
- 三個腳本裡有完整的版面編號、血量、增援門檻。（Sapphire master，src/scripts/instances/questbattles/ 的 ChasingShadows.cpp、UnderneaththeSultantree.cpp、LurkersintheGrotto.cpp）

Kawari

- 認得 0x8006 這個類型，但不替它建導演，任務序列的設定也是空的。
- 可以借用的是它的副本導演：初始化與結束用類別 100 與 101、變數封包、等開場場景返回才開打的閘門，以及一組導演事件，開始是 0x40000001，通關是 0x40000002 與 0x40000003，音樂是 0x80000001，剩餘時間是 0x80000004。它把這組事件歸在副本導演，任務戰鬥的導演收不收沒有驗證。（Kawari master，core/src/common/director.rs；servers/world/src/server/director.rs）
- 兩個專案對 0x80000008 到 0x8000000A 的解釋不同。Sapphire 說是戰鬥中過場的開始與結束，Kawari 說是 QTE。

技能解鎖

- 任務表有獎勵技能的欄位，5.x 叫 actionReward、generalActionReward、otherReward。技能表有等級與 unlockLink 兩個欄位。（Sapphire develop，src/common/Exd/ExdDataGenerated.h）
- 但兩個專案在任務完成時都不讀這些欄位，也沒有任何地方在使用技能前檢查任務。
- 唯一的機制是一個通用的解鎖位元：設位元，對自己送角色控制類別 41，參數是編號與 1。Kawari 的註解說這個編號對應 UnlockLink，技能、表情、功能共用。登入時整組位元遮罩放在玩家設定封包裡。（Sapphire master，src/world/Actor/Player.cpp 的 setRewardFlag；Kawari master，core/src/ipc/zone/server/actor\_control.rs 的 ToggleUnlock）
- 位元順序：解鎖遮罩是低位在前。完成任務的遮罩是高位在前，索引是任務列號減 65536。（Kawari master，core/src/common/mod.rs）
- 原始碼沒有回答兩件事：7.x 的客戶端看的是完成任務的位元還是解鎖位元，以及技能表的 unlockLink 放的是任務列號還是解鎖位元的索引。
- 推論：客戶端依技能列的等級與 unlockLink，加上收到的狀態，自己決定技能能不能用。職業任務完成時穩妥的做法是兩件都做。第一，設完成位元並送任務完成封包。第二，獎勵技能的 unlockLink 不是 0 而且是位元索引的話，設那個位元並送類別 41。

任務結算

- 最後一個場景返回時，第一個結果是 1 表示接受，第二個結果是玩家選的可選獎勵物品編號。（Sapphire master，ManFst005.cpp 的 Scene00010Return）
- Sapphire 的順序：從任務欄移除，設完成位元，送任務完成封包（任務編號，兩個旗標都是 1），給經驗，給物品，給金幣。經驗對自己送類別 7 顯示數字、類別 0x2B 更新經驗條。物品送物品欄封包加類別 0x84 的取得圖示。金幣只更新貨幣欄，沒有圖示。沒有另外送「任務完成」橫幅的控制。（Sapphire master，src/world/Manager/QuestMgr.cpp 的 onCompleteQuest 與 giveQuestRewards）
- Kawari 只給金幣與經驗，沒有物品與可選獎勵。兩個專案的經驗公式都自己註明是暫代的。
- 推論：橫幅是客戶端收到任務完成封包後自己畫的。

還要在 7.3 實機量的

- 類型 0x8006 的導演能不能用初始化控制建立，內容編號與旗標要帶什麼。
- 區域初始化封包是否要帶 ContentFinderCondition 編號與副本旗標。
- 開打靠哪個訊號：副本的開始事件，還是只要變數封包的序列 2 加場景 60000。
- 場景 60000、60001、6 在 7.x 是否還在，0x40000 的意義。
- 導演序列 0xFE 在客戶端的效果。正式版玩家倒下時送什麼，例如重試詢問與難度選擇。
- 離開時只要傳送類型 0xD，還是還要 develop 多送的那個封包。
- 友方 NPC 的生成封包要不要帶導演編號，旗標怎麼設。
- 技能靠完成位元加任務完成封包就能用，還是一定要類別 41。「習得技能」的畫面訊息是否另外送。
- 兩個位元遮罩在 7.3 的長度與位元順序。
- 任務完成封包兩個旗標的意義。獎勵場景回傳值的個數與意義。
- 金幣與物品獎勵的紀錄訊息。
