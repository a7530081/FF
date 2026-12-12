# 六個規則包與 47 項清單對照

全部為離線規則提案。執行 replay.py 會在獨立目錄套用並重播六包，來源為本機繁中表與原生資產。未開遊戲，也無任何遊戲端註冊。

|優先分數（價值／離線）|系統表列項|規則與缺口|
|---|---|---|
|3／2、2／2|機台、怪物投籃、孤樹無援、重擊伽美什、礦脈探索、莫古抓球機、強襲水晶塔|[機台](arcade/README.md) 核對六列原生計分、三種難度；實際輸入時機待驗|
|3／2、2／2|定時活動、空軍裝甲駕駛員、從天而降的送貨人、舞蹈大師的特訓、登高跳跳樂、必中一閃快刀斬魔、暴風倖存者|[定時活動](gates/README.md) 三組現行池，另含搶救小雛鳥、火眼金睛。舊活動未註冊到現行排程；物理與當期分鐘待驗|
|3／2|陸行鳥競賽|[競賽](racing/README.md) 十三級普通競賽資格與費用，[八項教學與結束訊息](racing/solo-tutorial/README.md) 已重播，普通競速待驗|
|3／2|萌寵之王|[萌寵](minions/README.md) 單人挑戰資格、克制、召喚與門，[場地與兩種勝利條件](minions/arena-evidence/README.md) 已核對，敵方部署待驗|
|2／3|時尚品鑑|[時尚](fashion/README.md) 每週四次、分數與獎勵資格，[兩張原生文字表](fashion/weekly-schema/README.md) 已逐欄核對，裝備計分待驗|
|2／2|多瑪方城戰|[多瑪](mahjong/README.md) 單人桌、三種牌形與兩種流局，[三張桌從發牌到自摸或荒牌](mahjong/solo-hand/README.md) 已重播，鳴牌、計分與半莊仍 OPEN|

金碟指南 CmnGscEstablishmentGuidance_00241 的原生 Lua SHA 為 ca4fafe56b5ccfb9cd129e05e22ebb72f746e622db96630f44bd8c97beab474e。場景開頭 PC16–18 使用 VARARG／SETLIST 收取上游資料，第 36–38 條教學的分鐘參數尚無已驗的固定值。彩券與九宮幻卡另由同目錄上層交付。
空軍裝甲駕駛員另核對 CFC 640、641、642 的排程與靶群，三條路線共九場重播。[逐場證據](gates/airforce/README.md)
萌寵之王第 1 關已依 NpcYell 2584–2600 從召喚重播到敵方中央核石被毀與宿主確認結束。[17 個教學檢查點](minions/solo-tutorial/README.md)
