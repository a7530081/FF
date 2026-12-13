# 格里達尼亞 65737 → 65981 → 69390

**離線試驗已接線，實機 OPEN。** Play-Trial 的基本設定加 OF_QUEST_TRIAL=65981、OF_QB11=1、OF_QUEST_EOBJ=1、OF_QUEST_EOBJ_SPAWN=1、OF_QUEST_REPORT_TRADE=1。兩端由 instance-qb11.json 的 questTrial 載入，與早期觀察檔分開。資料重建用 work/e26/tools/build_qb_bindings.py --gridania --check。

062908-fast 的 18 條森林路線由 65737 完成狀態接取，必要時補至 5 級。驗證取消、失敗、逾時後階段不變，合成勝利到第 3 段，回收後才可交件、領獎和重載。063214-fast 前端各階段獨立驗證物件生成、朝向、點擊與場景，未驗同一客戶端返場、實際戰鬥及舊物件消失。69390 後續由 063452-fast 接續驗證。

## 69390 沙蚤的卵袋

三職共 18 條試驗路線接續 65981。定義與 playable 均為接取、擊殺、回報，交件位於回報的場景 2，確認才到場景 3，沒有另加序列。前端獨立重播包含取消交件與取消領獎。試驗交件開啟時，保留 UI8BH 的實際收集數，關閉預填仍可交件。錯誤目標不加數、每次加數後重載、第四次不再計數、錯誤 NPC、未交先領、重複領獎均已驗證。合成結果為 151 gil 和物品 4552 一件。測試以名稱編號 43 模擬擊殺，區域 148 的 54 個參考位置與實機觸發仍待確認。

## 65711 尋找測量器材

沿用森林試驗並指定 OF_QUEST_TRIAL=65981,65711。TC Level 在區域 148 的四筆 Type 45 依序為 2538891、2648853、2648854、2648855，對應物件 2000141、2000147、2000148、2000149。兩工具箱共用進度欄位，仍須各取一次。GetEventItems 收集時用 CH、CL、DH，回報時改為 BH、BL、CH。場景 5 的 NpcTrade 明列 1、2、1，修正原產生表的 2、2、2。

064037-fast 三職 18 條合成路線，每職六種順序，逐次重載，驗錯位、重複點擊、漏交件、三種選獎及重複領取。064413-fast 八組通過，含前端 1452 項。場景 1、2、99、100 都只有空回傳，沿用既有場景表的推定次序。5 → 92 由交易與發獎動作及參考鏈推定。客戶端顯示、已取物件是否消失、實際選獎回傳均 OPEN。下一站 69391 見下節。

## 69391 森林面對的威脅

沿用森林試驗並指定 OF_QUEST_TRIAL=65981,65711,69391。比對 work/codex/live-support/objectives/verified.json 的圖層檔雜湊及本機 planner.lgb 偏移 27712，物件 2000010 的實例 1450121 沒有 Level 列。收集記 AL、BL，擊殺 120 三次記 BH。兩者完成後第 2 段和回報時 BH 改表示蛋的數量 1。場景 3、4 為推定。

064801-fast 三職 18 條森林路線以合成擊殺測四種取蛋時機，每步重載並驗證重複取蛋、錯誤目標與額外擊殺，交件後領 186 gil 與 5824 兩個。前端 1474/1474，另有 065113-fast 七組通過。實機顯示、同場物件消失和野外歸屬 OPEN。

## 65665 牢獄之影

森林設定加入 65665，兩端直接讀 e27-gap-order-4。核對區域 148 的位置 1475678–1475682、腳本 ACTOR2–6、對話鍵 KIKOKUA–C 及 CONJURERA–B。五人場景依序採 4、7、10、13、16。未滿五人時不能由 1000740 進場。第 3 段採場景 19 詢問 QB15，沒有把場景 18 或 23 自動串入。對話順序、場景 23 觸發點、實際轉場、戰鬥與其他系統獎勵仍 OPEN。

065325-fast 三職 18 條森林路線以合成角色補到 9 級，五人重談不加數，失敗、逾時及放棄留在 3，模擬勝利到 5，回報 206 gil 後重載。test_qb_prompt.py 1495/1495。065637-fast 發現獨立測試目錄不屬試驗，調整 QB15 入口限制後 065717-fast 七組全過。65712、65912 目前只核對接取條件。

## 早期觀察範圍

65737 已列入 playable。65981 在 station-trial.json 的 notListed，沒有正式登記。candidate.json 只供離線觀察，預設關閉，不能安裝。69390 的前置包含 65981。

- data/original-client/quests/{playable,definitions-e25d}.json 和 tests/fixtures/e28-replay/msq-1/{65737,65981}.json 一致顯示 65737 回報場景 1 後，65981 接取場景為 0、1。同一位加爾弗里德（1000421，區域 148，Level 1145504）。65981 要求完成 65737、等級 5、職業類別 130。不能由 65737 等級 4 推定交付後必達 5 級，需確認實際等級及可接取狀態。
- station-battle-observations.json 列兩把劍。第 1 段 2000953（3802075）場景 3 有 QB11 提示。任務定義頂層 questBattles 雖空，步驟 2 與重播動作仍明示 QB11。data/original-client/quest-battles/{11,e27-1/qb-11}.json 把結果監聽 5020000 列在第 2 段，分別以數字和文字表示。提示本身不代表成功進場。
- QB11 的 e27-1 資料標記 closed，敵人綁定 0/13、友方 0/2。需確認出生點、參戰者及勝敗條件，並驗證取消、敗退與勝利後的實際階段。第 3 段 2001194（4202446）對場景 5 僅靠排序推定。仍缺實機確認第二把劍出現、取得含有魔力的劍 2000229、回報場景 9 → 10 與後續解鎖。未補造任何結果。

## QB11 補核

**15 筆位置綁定通過，正式登記仍缺。** candidate.json 保留原 e27-1 閘門快照。新結果另列 bindings-check.json。

1. data/original-client/quest-battles/e27-1/qb-11.json 的 0/13 敵、0/2 友是舊版綁定統計。其 TC Level 摘錄仍可逐筆核對基底、區域和座標。
2. data/original-client/encounters/e28-arr-qb/qb-11.json 的 6A 遭遇有 13 個敵方點及 2 名友方。名稱來源已引用 blk-qb-enemies，兩者吻合僅表示資料一致，不能算兩次獨立觀察。
3. 新的 data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json 若尚未落地，驗證使用 work/e27/lanes/blk-qb-enemies/stage/ 下同一路徑。兩檔並存時只容許 sources.sheets 不同。以 (questBattleId, levelRow, param) 核對以上三份與 quest-battles/11.json，15 組無重複或缺漏。全部為 position bound。重算區域 233 同基底內嵌觀察最近距離 0–2.40 公尺，符合 5 公尺內及最近距離加 1 公尺內無不同名稱的條件。名稱與既有 TC 文字摘錄吻合。只核對內嵌國際版參考觀察，沒有重掃原始觀察庫或直接讀遊戲表。
4. 15 筆 nameplateCheck 皆 OPEN。quest-battles/instance-bindings.json 內無 QB11 或 65981。資料綁定沒有啟用戰鬥，出生點、勝敗與任務銜接仍待驗證。

## 離線重跑

在本目錄用既有 Python 執行 `python -I -B verify.py`。加 `--write` 僅重建本目錄 candidate.json、verification.json、bindings-check.json。兩種模式均已通過。重用 work/e26/tools/station_battle_support.py，以區域 148 的記憶體副本分別驗證兩個階段的擺放與合成觀察，拒絕 28 個負例，包括關閉、跨次、重複、取消、錯位、舊劍殘留與戰鬥中放劍。兩次觀察都沒有推進、進場或勝利，playable 雜湊前後相同。沒有啟動遊戲或服務。
