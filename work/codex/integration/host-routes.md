# 70057 與八職購裝的伺服器驗收

**新版主機已能受理 70057、結算戰鬥及交付，八個獨立角色也都在主機買裝、穿戴、重讀並通過 77 的裝等檢查。** 這些功能採明確選用的隔離設定。客戶端畫面與實際走路另驗。

## 可重現的版本

- 建置 `v2-hn1a59ea`，套件 `v2-6b12dbec55250cb5`，主機紀錄 `services-u2bwx8hh`。主機的七個套件檔及五個實際載入模組均核對雜湊。內建自測 1,536 項，另以沙斯塔夏功能開啟時複驗共 1,540 項，兩次檢查高度重疊。
- `verify_host.py` 透過實際封裝的 `--integration-check --self-test` 核對 103 組設定。三城各有 `-archon` 與 `-finale`，另有 `thunder-check`。預檢會檢查場地實體、血量、技能與回區位置。這 103 組計的是設定。
- 角色驗收從空白的專用目錄開始，透過 `Bridge.Load`、`Handle` 與 `Tick` 驅動實際任務、背包和戰鬥。未開啟網路監聽，未啟動原版客戶端。合成前置、裝備、定位及場景輸入限制見各套測試。沒有讀寫使用者的遊玩角色。

## 70057 判定

[本機場景原表](../../../data/story/scenes/70057.json)及[任務資料](../../../data/original-client/quests/trial/70057.json)都指向 XxcUsc901_04521、賢者行軍行動。[官方任務頁](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e4d0db943cb/)把 Operation Archon 列在 49 級主線。[官方前置變更](https://na.finalfantasyxiv.com/lodestone/topics/detail/3707bac4274c4afcf278b368a8212c93764795da)列出前一個主線與三個陸行鳥任務擇一。[6.1 改版](https://na.finalfantasyxiv.com/lodestone/topics/detail/c73cd284013587066d8f9e697fab1db9f007372c)將舊討伐戰改為單人戰。只看放棄舊任務和前置提示會漏掉實際任務內容。

[入口檢查](../../../src/Reimagined.OriginalFront/Bridge.Archon.cs)要求任務在第 3 段、人物可互動、位於 140 的調查點 4301817，且具備完整的單人戰設定。戰場 1049 由[伺服器](../../../src/Reimagined.Server/FieldWorld.Archon.cs)依本次場次和生成實體收取戰果。一般勝利回報、自報擊殺、退出、逾時或舊票均不能代替這張戰果。正確離場後任務才推進到第 4 段。回區採 140 的 9169125 候選點。

| 實測對象 | 主機結果 | 證據 |
|---|---|---|
| 49 級咒術師，裝等 48 | 在真實場地運算下擊倒六名實體，最後判定生還時 HP 1,110 / 2,247 | [70057 驗收](archon-live-host/README.md) 中的 Minimum |
| 50 級咒術師，裝等 115 | 第一場擊倒一名即中斷，第二場完成，回區、選獎與重開不重複發獎 | 同上 Full |
| 中斷重啟 | 增援剛出現、戰果尚未結算各重開一次，均回到第 3 段且無任務獎勵，正常清除野怪後可重新挑戰 | 同上 Restart，與開關及兩種裝備合計 503 項 |
| 2.0 終章接續 | 三城來源各用一名角色從 70057 到 66711。南方堡、天幕魔導城、神兵戰由場地程式處理，包含八次首領定位輔助 | [接續驗收](finale-live-host/README.md) |

[公開攻略](https://ffxiv.consolegameswiki.com/wiki/Operation_Archon)與[另一份戰鬥說明](https://www.ginx.tv/en/beat-rhitahtyn-sas-arvina)都記載四名支援和後段束縛。現有本機資料只能對出舊戰場的一個頭目位置及四個副官位置。這版沿用六次實體生成、三組波次、殘血保護、回復至 55%、束縛與存活驗證。增援組成、演出時點、起點與回程屬本機改編，攻擊沿用專案傷害模型。尚未核對原版所有範圍技能、場景 7 的肯定回傳、8 與 11 的播放時點，未將連打按鈕設為通關條件。

專案舊的 `tools/job_audit/check_enemy_names.py` 因缺 `tools/engine_route/evidence/enemies/enemy-bindings.json` 無法執行全域核對。另直接對本機 TC 的 BNpcName、BNpcBase、ModelChara、NpcEquip、BNpcCustomize 核對本次六個 5060 實體與一個 77 頭目名稱，並逐欄核對三個顯示索引。未以頭目外觀推定增援身分。

## 裝備與 77

| 試驗 | 實際結果 |
|---|---|
| [八職空裝起點](gear-bridge/README.md) | 49 次購買與穿戴，裝等從 1 升到 25 或 26。驗過商店錯誤商品、錯誤欄位與未授權購買不扣款。此組未選 77。 |
| [另八職保留前段任務獎勵](gear-purchase/README.md) | 49 次購買共 289,030 Gil、89 次初次穿戴，重讀後裝等 70–72。卸下耳環降到 61–62，八職都遭拒。穿回後八職各進入一場 374，由 1 人和 7 名同伴組隊。主動離場後任務保留第 5 段。 |
| [另一名角色的完整戰鬥](thunder-host/README.md) | 購裝六件至裝等 67，八人實際作戰 150.8 秒。三招施放時間為 0、0、3 秒。擊倒後任務及獎勵各入帳一次，回到 152，完成回報並重讀。 |

[官方入場條件](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/520ffafb60d/)為 50 級、平均裝等 65、八人。血量 349,520 由本機[同級 60 號參考](../../../data/original-client/encounters/e28-arr-d4/60.json)的 349,333 推估，取 50 級基準 2,589 的 135 倍再取至十位。未取得台服 77 實測血量。[官方 4.56 說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/e597114c5473edae40f259a45abe138f4d2a46e6)指出仲裁者存活時的保護與制裁之雷。首包只驗單一首領。[次包](host-dawn.md)的 `thunder-phases-check` 另開 `OF_THUNDER_PHASES=1`，接上三名增援與制裁之雷。出現時點、放置、傷害與血量仍是估算。

## 後續

[主線盤點](story-coverage/report.md)的 218 / 218 指 2.0 有任務來源及前置關係。實機從開場到結局的連走尚未驗收。第二批已從 66711 接續 69410 至 66725，另驗交付後重登。合併前置圖另有 66726 和 66897 兩個缺口。獨立驗收 77 時已預置其前置，前面的每一站仍要在主機逐段接上。
