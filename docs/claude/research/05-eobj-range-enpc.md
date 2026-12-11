> 這份檔案由專案總整理文件轉出。內容依對話紀錄與公開資料寫成，沒有對過實際磁碟，動手前請先對照實際檔案。

### 五、物件互動、抵達區域、事件 NPC（第 4、7 包）

第五到第八小節是 12 月 11 日第二輪查證補上的，針對先前還沒對過公開資料的卡點。證據層級與前四節相同：社群來源，沒有對過你的程式，也沒有在 7.3 上量過。

貫穿這一節的觀念

- 互動屬於哪個處理器由客戶端決定。每個開始事件的封包都已經帶著處理器編號，任務就是 0x0001 左移 16 位再加任務列號，例如 65981。伺服器不必找「這個物件屬於哪個任務」，照收到的編號分派即可。（Sapphire master，src/world/Script/ScriptMgr.cpp 的 onTalk；Kawari master，servers/world/src/event.rs 的 dispatch\_event）
- 兩個專案都不生成任務的事件 NPC，野外也沒有任何「這一步顯示或隱藏某個 NPC 或物件」的封包。Sapphire 的腳本註解直接寫：客戶端自己處理能不能互動。（Sapphire master，src/scripts/quest/mainquest/gridania/ManFst008.cpp 的 onTalk；src/world/Territory/Territory.cpp）
- 推論：客戶端依版面檔加上伺服器送的任務狀態，也就是序列與任務的旗標位元組，自己決定任務 NPC 與物件的顯示、隱藏、能否選取。這一點在 7.3 成立的話，第 4、7 包的主要工作會從「生成物件」變成「把任務狀態送對」。

調查物件

- 調查事件物件和對 NPC 交談是同一種封包。目標是 64 位元，由物件編號加一個類型位元組組成。只存在客戶端的物件，編號是版面實例編號，類型是 1。（Kawari master，core/src/common/object.rs 的 ObjectTypeId；core/src/ipc/zone/client/mod.rs 的 StartTalkEvent）
- 伺服器先把版面實例編號轉成基底編號，再交給任務邏輯。Sapphire 依序查 Level 表、事件物件、事件 NPC。Kawari 在載入區域時建兩張對照表。（Sapphire master，src/world/Manager/EventMgr.cpp 的 getActorBaseId；Kawari master，servers/world/src/server/zone.rs 的 get\_event\_objects）
- 回應順序：事件開始（類型是交談、旗標 0、參數 0），接著播場景。沒有場景也沒有讀條，就立刻送事件結束。（Sapphire master，src/world/Network/Handlers/EventHandlers.cpp 的 eventHandlerTalk）
- 沒有持有該任務的玩家也會走到任務邏輯，序列當作 0。

讀條

- 調查前的讀條是 EventAction 表的一列，時間取該列的 Time 欄，單位是秒。腳本裡看到的編號有 1、3、15、19，Kawari 的沙斯塔夏用 24。任務自己用哪一列，寫在任務的定義表裡。（Sapphire master，src/world/Action/EventAction.cpp）
- 開始：角色控制類別 3，參數是 1、動作編號、0x4000004E，送給玩家與周圍的人。完成：先執行回呼，再送類別 3，參數是 0 與動作編號。回呼沒有播場景就結束事件。
- 中斷：角色控制類別 0x0F，參數是 0x219、4、動作編號。再對自己送類別 0x8A 帶事件編號，然後事件結束。
- Kawari 的同一個控制只送兩個值，時間寫死 2 秒，而且只有副本導演在用。第三個參數 0x4000004E 的來源沒有說明。（Kawari master，core/src/ipc/zone/server/actor\_control.rs；servers/world/src/server/director.rs）

步驟完成怎麼記

- 一個步驟有多個物件時：每個物件完成就設任務的一個 8 位元旗標，第 n 個物件設第 n 位，計數加一並送任務提示，數量到了才換序列。例子是 65577 的六個物件。（Sapphire master，src/scripts/quest/subquest/gridania/SubFst014.cpp）
- 推論：那個旗標位元就是讓客戶端知道「這個物件做完了」的訊號。腳本沒有再送任何和物件有關的封包。
- 其他例子：65981 的物件先播場景，再讀條，再播場景。66054 的物件讀條後播場景，場景返回才設旗標並生成敵人。65584 的物件不讀條，直接播場景。（Sapphire master，ManFst005.cpp、ManFst401.cpp；ThreePointOh，src/scripts/quest/classquest/CNJ/ClsCnj001.cpp）

物件的生成與顯示

- Sapphire 完全不生成野外的事件物件，只有副本與任務戰鬥的腳本會加。每個客戶端最多顯示 40 個。（Sapphire master，src/world/Territory/Territory.cpp 的 addEObj；src/common/Common.h 的 MAX\_DISPLAYED\_EOBJS）
- Kawari 會從版面生成物件，但只生成 EObj 表 PopType 等於 1 的，其餘只記對照不送。物件的生成索引和角色的索引是分開的兩組。（Kawari master，servers/world/src/server/zone.rs；core/src/ipc/zone/server/spawn\_object.rs）
- 生成後切換顯示用角色控制類別 106，狀態 7 是隱藏，0 是顯示。兩個專案都只在副本裡用。
- 推論：紀錄裡「把區域的物件全部生成，客戶端會卡在載入畫面」，很可能是超過物件索引的上限，或送了不該由伺服器送的物件。

把任務道具用在物件上

- 客戶端送的是動作請求，不是事件封包。動作種類是 3，動作編號是 EventItem 表的列號，目標是物件。（Sapphire master，src/world/Network/Handlers/ActionHandler.cpp；Kawari master，core/src/ipc/zone/client/action\_request.rs）
- 處理器編號取自 EventItem 表的 EventHandler 欄，讀條時間取自 CastTime 欄。執行時送事件開始，master 用類型 18，develop 用類型 8，再交給任務的道具處理。例子是 65628。（Sapphire master，src/world/Action/EventItemAction.cpp；ThreePointOh，classquest/CNJ/ClsCnj003.cpp）
- 對客戶端物件施放一般技能，例如弓術士打靶，走另一條路：每個持有的任務都會收到「物件被命中」，帶基底編號與技能編號。例子是 65582。（ThreePointOh，classquest/ARC/ClsArc001.cpp）

抵達區域

- 客戶端自己判斷走進或走出範圍，然後送封包，內容是範圍的版面實例編號、處理器編號、座標。欄位順序從 3.x 到 7.x 沒有變。沒有「向客戶端註冊範圍」的封包。（Sapphire master，src/common/Network/PacketDef/Zone/ClientZoneDef.h；Kawari master，core/src/ipc/zone/client/mod.rs 的 StartWalkInEvent 與 WalkOutsideEvent）
- Sapphire 的處理：送事件開始，目標是玩家自己，類型 10 是走進、11 是走出，旗標 1，參數是範圍編號。玩家持有該任務才交給任務的範圍處理，沒有播場景就自動結束。伺服器不檢查座標。（Sapphire master，EventHandlers.cpp 的 eventHandlerWithinRange）
- Kawari 先送一個收起武器的角色控制，再開始事件。走進和走出呼叫同一個回呼。
- 沒有找到任何任務腳本實作範圍步驟，能參考的只有開場處理器。65983 與 65628 宣告了範圍但沒有用到。
- Kawari 另有伺服器端的範圍判定，支援方盒與圓柱，只用在休息區、機關、副本入口，沒有接到任務。（Kawari master，servers/world/src/server/zone.rs 的 get\_overlapping\_map\_ranges）

表情步驟

- 客戶端送表情事件封包，內容是目標、處理器編號、表情編號。伺服器以類型 2 開始事件，表情編號放在事件參數。例子是 65576，表情 5、18、11 各推進一步。（Sapphire master，EventHandlers.cpp 的 eventHandlerEmote；subquest/gridania/SubFst013.cpp）
- Kawari 沒有處理這個封包。

NPC 忙碌中的回應

- 交談路徑上沒有找到專用的忙碌回應。場景返回的錯誤碼列舉裡有 0x35，名稱是腳本執行緒忙碌，但那是客戶端送給伺服器的，兩個專案都只記錄不處理。（Sapphire master，src/common/Common.h 的 EventSceneError）
- 推論：你在 R3 記下的 0x35 和這個名稱吻合。方向與用法要在實機確認。

擊殺步驟

- 讀到的擊殺處理只有兩種。一種是直接換序列，下一步是交談。另一種是只加計數，數量到了才換序列。「只設旗標、等第二次交談才推進」的寫法沒有找到。（Sapphire master，ManFst401.cpp、subquest/gridania/SubFst002.cpp；ThreePointOh，ClsCnj001.cpp、ClsArc001.cpp）
- 旗標是在敵人生成時設的，不是在擊殺時。推論：它標記物件已經用過，讓客戶端在敵人活著時不再提供互動。

還要在 7.3 實機量的

- 調查客戶端自己畫的任務物件與任務 NPC 時，封包裡的目標編號與類型。
- 客戶端會不會自己畫任務步驟的物件。需要伺服器生成的話，哪一組狀態值讓它只在該步驟可以選取。
- 客戶端讀哪個任務旗標位元決定每個物件與 NPC 的狀態，只設旗標能不能讓互動提示消失。
- 讀條開始的參數、需不需要完成控制、中斷的順序、實際用到的 EventAction 時間。
- 走進與走出範圍的封包代碼。客戶端是否只在任務到了對應序列才送，重新走進會不會再送，之後期待場景還是直接結束。
- 表情事件的封包代碼與目標編號的形式。
- 任務道具的動作請求欄位、事件開始該用的類型、客戶端需要哪些動作結果封包才不會卡住。
- 會讓客戶端顯示忙碌訊息的伺服器回應。
- 有沒有「擊殺後序列不變、再交談才推進」的步驟。離線可以先查任務的待辦與監聽資料，找和交談共用同一個序列的擊殺監聽。
