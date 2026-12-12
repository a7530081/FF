# ARR 六筆任務的擊殺資料載入

**六筆原定義各自載入都失敗；獨立資料修補可讓正式 QuestCatalog.Load 載入全部六筆。七個缺名字的階段保留 unresolved。** 15 個原生放置列全部能對上當階段的 Quest 監聽列、Level.Type 9、BNpcBase 和區域，仍無一筆可唯一對上當場的 BNpcName。沒有新增擊殺正例，六筆未註冊 playable。

| 任務 | 保留 OPEN 的階段 | 本機資料發現 |
|---|---|---|
| 65589 | 4 | 3566 的三個原生 Level 為 5045957、5046029、5046030；舊投影將三筆併到第一個。 |
| 65610 | 1 | 基底 724、725 各涉及兩個實例，726 涉及一個；舊投影五筆只記三個 Level。 |
| 65613 | 5 | 726／5040708 無該實例的名稱配置。 |
| 65900 | 2 | 363／5589283、2844／5589286 無名稱配置。 |
| 65904 | 3、4 | 同為 3566，第 3 階段列 21 對 5589315，第 4 階段列 27 對 5589332。舊投影第 4 階段沿用第 3 階段的 Level。 |
| 65959 | 7 | 130 的兩個原生 Level 為 5607530、5607531，舊投影併到第一個。 |

逐一核對 10c 的 no-exact-instance 判斷；在 145、147、153、155、156 五區的 data/original-client/spawns 下查 separate.legacyQuest.points[].instanceId。另依本機原生 TerritoryType.Bg 核對 32 份已整理的 LGB，以及 R10 的 spawn_candidates.jsonl.gz。15 個原生 Level 都沒有精確命中。任務文字與同 Base 的其他區觀測仍不足以選名。evidence.json 列出投影、原生監聽列、候選名稱 ID、比對檔名及命中數。

修補僅新增 proposals/arr-six-kill-definitions.json。對七個階段保留整組原始資料為 unresolvedKillEvidence，活動型別改為 unresolved；既有組員也不接受部分擊殺信用。其他階段逐欄比對原檔。正式規則重播 140 組名稱／放置反例，涵蓋候選名、錯名、原生放置與錯位；普通擊殺、事件擊殺、與 NPC 交談、交付與提前回報均未推進，計數維持不變。讀取來源時另有 17 個範圍外任務帶 null 名稱，這份六筆補丁不宣稱整本 definitions-e25d 可直接載入。

執行 py -3 -B -X utf8 generate.py 產生資料補丁及稽核，再執行 py -3 -B -X utf8 verify.py。驗證器在私有副本使用現有 SDK 和主線 Reimagined.Runs。沒有讀存檔、註冊任務或啟動遊戲。