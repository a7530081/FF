# QB11、QB35 入場資料核對

**兩場均有獨立試驗綁定，預設關閉，實機 OPEN。** QB11 在 OF_QB11=1 及 OF_QUEST_EOBJ=1 時載入，戰鬥另需 instance、提示與副本開關。這份檢查只驗資料。QB11 的 3802252 是唯一距兩階段物件都小於 0.5 公尺的 Type 40 點，起點仍屬推定。

在本目錄以專案既有 Python 執行 `python -I -B -X utf8 entry_check.py`。程式只讀，不呼叫產生器。透過 work/quest-data/common.py 重讀 TC TerritoryType、QuestBattle、ContentFinderCondition、Level、BNpcName、Quest，未報缺頁。work/e26/tools/build_qb_bindings.py 第 45、47、49 行的三份清單均未含兩場，quest-battles/instance-bindings.json 亦無兩場。另逐列比對 instance-qb11.json 和 instance-qb35.json 的獨立試驗內容，並檢查預設表未新增兩場。

| 核對項目 | QB11 追蹤可疑者 65981 | QB35 海詞石窟的潛伏者 66079 |
|---|---|---|
| 一般區域 → 戰鬥場地 | 148 → 233，背景一致 | 134 → 252，背景一致 |
| CFC、短碼 | 296、e0001 | 332、e0038 |
| Type 40 全部候選 Level | 3802252、3854496、3986523 | 4083620 |
| 接取與回報 NPC | 1000421，1145504，已列 | 1002626，3906890，已列 |
| 第 1 段場景 3 提示 | 2000953，3802075，未列 | 2001582，4081044，已列 |
| 第 2 段結果監聽 5020000 | 無場景 | 場景 4 為 order-exact 推定 |
| 敵人及友方 | 13 敵、2 友均用位置綁定 | 7 敵、1 友。敵人 4083606 僅 territory-base，其餘為位置綁定 |
| 交付 | 第 3 段 2001194，4202446 未列，場景 5 僅 order-dp 推定。回報 9 → 10，交 2000229 | 回報 5 → 6，交 2000522 |
| Quest 獎勵 | 132 gil | 128 gil、眼藥 4565 ×5，選項為治療劑 4551 ×3 或乙太藥 4555 ×3 |

兩場要求等級 5、職業類別 130，同步 9、CFC 成員類型 1、ContentLinkType 5，QuestBattleScene 值 1。時間原值 30，分鐘單位為推定。經驗係數 400，沒有據此計算實得經驗。已列或未列指 data/original-client/npcs/{148,134}.json，Level 表均有上述物件。程式第 91 行（build_qb_bindings.py）以最小 Level 編號取起點，僅屬推定，唯一候選也未實機確認。所有頭頂名稱仍待驗。

## 需要的實機證據

- 確認第 1 段提示取消可重試、接受後的落點與朝向。場景 3 提示和 5020000 結果列本身無法證明完成入場或勝利。
- encounters/e28-arr-qb/qb-{11,35}.json 的 winCondition 只以參考腳本支持最後一波生成後消滅所有已生成敵人。玩家倒下或逾時失敗、任務不變屬改編。需要確認實際勝敗、回程、是否可重試，以及 QB35 場景 4 與結算的先後。
- 確認戰後取得任務物品、回報與選獎，取消不扣除、完成只結算一次。兩份 tests/fixtures/e28-replay/msq-1/{65981,66079}.json 皆為 OPEN。

交叉來源另含 data/original-client/ 下的 quests/definitions-e25d.json、quest-battles/{11,35}.json、e27-1/qb-11.json 與 e27-2/qb-35.json（後兩份位於 quest-battles 下），以及 quest-battles/blk-qb-enemies/enemy-bindings.json。以戰鬥編號、Level、param 比對全部 23 筆，核對 TC 位置、基底與名稱文字。未寫入任何登記或變更遊戲行為。
