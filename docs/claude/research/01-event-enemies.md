> 這份檔案由專案總整理文件轉出。內容依對話紀錄與公開資料寫成，沒有對過實際磁碟，動手前請先對照實際檔案。

### 一、事件敵人（第 1、7 包）

生成

- Sapphire 用「依版面編號生成」：參數是版面實例編號、血量、類型（敵人是 4）、觸發擁有者。位置、朝向、基底編號、名稱編號、等級都從伺服器預先載入的資料取，不由呼叫端給。（Sapphire master，src/world/Territory/Territory.cpp 的 createBNpcFromLayoutId）
- 需要腳本生成的敵人在資料裡標成不自動出現，平時只留在快取。（Sapphire ThreePointOh，Territory.cpp 的 loadBNpcs）
- develop 分支改讀位置資料表：只接受類型 9 的列，基底編號取該列的物件欄，位置取該列座標，名稱編號由呼叫端給。這和你專案「類型 9 的位置列就是任務生成列」的結論一致。（Sapphire develop，Territory.cpp 的 createBNpcFromLevelEntry）
- 腳本範例，幻術師 65584：物件互動的場景結束後生成一隻，血量 1220，原始碼自己註明這個數值待查。設定觸發擁有者為玩家，延遲把玩家加入仇恨。（Sapphire ThreePointOh，src/scripts/quest/classquest/CNJ/ClsCnj001.cpp）
- 同資料夾的 ClsCnj004（65629）是三個物件各生成一隻、逐隻推進序列的例子。主線的例子是 ManFst401（66054）。（Sapphire master，src/scripts/quest/mainquest/gridania/ManFst401.cpp）
- 劍術師與雙劍師的職業任務腳本沒找到。

生成封包裡和任務有關的欄位

- Sapphire master：版面編號填版面實例編號，觸發編號填任務擁有者的實體編號。這是任務敵人和一般敵人唯一不同的欄位。（src/world/Network/PacketWrappers/NpcSpawnPacket.h）
- Kawari：共用生成結構有 combat\_tagger\_id，註解寫任務生成、玩家必須打的敵人會填這一欄，另有 combat\_tag\_type 與 layout\_id。NPC 生成結構有 event\_npc\_instance\_id，註解寫任務裡由事件 NPC 變成的敵人會填原本的版面編號。敵對旗標是 0x2，註解寫它會改變名牌圖示。（Kawari master，core/src/ipc/zone/server/common\_spawn.rs、spawn\_npc.rs）
- 名牌上的任務目標標記由哪一欄決定，兩個專案都沒寫明。

行為

- 範圍內的玩家都看得到，沒有依擁有者過濾。單機不受影響。
- 仇恨由腳本直接加，或延遲 5 秒加。（Sapphire master，src/world/Actor/BNpc.cpp）
- 只有死亡時才移除：10 秒後淡出，12 秒後移除。擁有者離開區域、逾時、放棄任務，都沒找到清除的程式。所以第 1 包的「離區清理」要自己設計，沒有先例可以對照。
- 玩家死亡或離開時，敵人解除仇恨、回到原位並回血，留在場上。腳本有玩家死亡與擁有者脫離兩個掛點，但讀到的腳本都沒有實作，也沒有防止重複生成。（Sapphire master，src/world/AI/Fsm/StateCombat.cpp）

擊殺計分

- 計分對象是仇恨清單上的每個玩家，不是擁有者。每個進行中的任務腳本都會收到擊殺通知，腳本用版面編號比對生成的敵人，用名稱編號比對野外的敵人。（Sapphire master，src/world/Script/ScriptMgr.cpp 的 onBNpcKill）
- 推進後送三樣：任務欄位更新、追蹤更新、事件通知。事件通知就是顯示幾分之幾的那一行，欄位是處理器編號、通知編號、參數。（Sapphire master，src/world/Manager/QuestMgr.cpp、EventMgr.cpp 的 sendEventNotice）
- 野外計數的例子是 ClsCnj000：三種怪各數到 3，全滿才推進。
- 這些腳本在擊殺當下就直接改任務序列，沒有「回去對話才算」的中間狀態。這對第 7 包的 K2 是一個參考，但它是 3.x 的腳本。

Kawari 沒有任務敵人。任務序列的函式是空的，玩家腳本介面沒有生成敵人的方法，只有副本導演與危命任務能生成。它還註明零售版的版面檔不含敵人，所以名稱、等級、血量要另外找來源。（Kawari master，servers/world/src/zone\_connection/quest.rs、servers/world/src/server/director.rs）

還要在 7.3 實機量的

- 名牌任務標記由哪個生成欄位決定。先試 combat\_tagger\_id 加 combat\_tag\_type，再試 layout\_id 對上任務的敵人編號。
- 讓敵人可以被攻擊所需的陣營值與敵對旗標。
- 任務更新、追蹤、事件通知三個封包在 7.3 的格式，以及每一步的通知編號。
- 每隻任務敵人的血量與等級來源。
