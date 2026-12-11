> 這份檔案由專案總整理文件轉出。內容依對話紀錄與公開資料寫成，沒有對過實際磁碟，動手前請先對照實際檔案。

### 三、副本離開、名稱與通關（第 5、9 包）

退出物件

- Kawari：退出物件 2000139 與捷徑 2000700 一開始以隱藏生成，事件狀態值是 7，註解寫之後由導演顯示。通關時用「設定事件狀態」（ActorControl 類別 106）帶空狀態，把退出物件顯示出來。（Kawari master，servers/world/src/server/zone.rs、director.rs）
- Kawari 的物件生成欄位：不可選取取自物件資料表的可選取欄，版面編號填版面實例編號，處理器編號留 0。推論：客戶端自己從物件資料表找處理器。
- 使用時客戶端送開始交談事件，處理器類型是機關存取，編號 15。伺服器開交談事件、播場景 1、旗標是隱藏快捷列。回傳的第一個值為 0 代表玩家選了「是」。（Kawari master，servers/world/src/events/gimmick.rs）
- Sapphire master 的沙斯塔夏腳本用的版面編號是退出 3281180、捷徑 4033735，退出的編號和你量到的一致。它的退出腳本同樣播場景 1。（Sapphire master，src/scripts/instances/dungeons/Sastasha.cpp、src/scripts/common/eobj/InstanceExit.cpp）
- 離開的動作：對每個導演送結束導演（ActorControlSelf 類別 101），再換區到進場前記下的區域、位置、朝向。

任務搜尋器的離開

- 客戶端觸發 819。Kawari 把它命名為放棄內容，處理方式和退出物件完全相同。Sapphire develop 也把同一個編號標為任務搜尋器的離開鍵。（Kawari master，core/src/ipc/zone/client/client\_trigger.rs；Sapphire develop，src/world/Network/Handlers/ClientTriggerHandler.cpp）

名稱與流程

- 導演編號是類型左移 16 位再加內容編號。副本內容的類型是 0x8003，沙斯塔夏的內容編號是 4。
- 區域初始化封包有任務搜尋條件編號欄位，以及副本旗標 0x002，註解寫其他旗標要有它才生效。
- 初始化導演（ActorControlSelf 類別 100）帶處理器編號、內容編號、旗標。Kawari 對副本導演填的是副本內容編號。
- 副本名稱空白的原因，兩個專案都沒有寫。推論是上面兩處有一處是 0。
- 開始：導演事件（類別 109）帶 0x40000001 與時間限制的秒數，註解寫它會顯示任務開始並啟動倒數。Kawari 接著再送 0x80000004 設定剩餘時間。
- 通關：Kawari 送 0x40000003，Sapphire master 送 0x40000002 並帶通關音樂。背景音樂兩邊都是 0x80000001。
- 首領房間封鎖的訊息編號是 2012、2013、2014。Kawari 在仇恨後 15 秒封鎖。
- 通關獎勵、經驗、自動離開倒數，兩個專案都沒有。

寶箱

- Kawari 有寶箱的生成結構，開箱沒有做。Sapphire 沒有寶箱處理。
- 取得物品的提示：Sapphire master 在加入物品後送 ActorControlSelf 類別 0x84，帶物品編號與數量。（Sapphire master，src/world/Actor/PlayerInventory.cpp）
