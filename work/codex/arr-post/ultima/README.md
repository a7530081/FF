# 70058「超越幻想，究極武器」與拉哈布雷亞討伐戰

**已驗證原生任務在階段 6 辨識 InstanceContent 5061 的 director 結果。** 這個 ID 不在 QuestBattle 表，在 InstanceContent 表反向連回 CFC 867「拉哈布雷亞討伐戰」與區域 1052。原生任務將它命名為 QUESTBATTLE0。不能只以同名欄位查 QuestBattle 表。整場仍待實機。

| 任務常數 | 原生 InstanceContent | CFC | 場地 |
|---|---:|---:|---:|
| INSTANCEDUNGEON0 | 86 | 16 最終決戰天幕魔導城 | 1044 |
| INSTANCEDUNGEON1 | 20082 | 830 究極武器破壞作戰 | 1048 |
| QUESTBATTLE0 | 5061 | 867 拉哈布雷亞討伐戰 | 1052 |

## 入口、監聽與結果

- 原生 Quest 監聽列 24 指定 ACTOR5＝1039201「拉哈布雷亞」，出現序列 6。Level 9164247 指到 1053 的該角色。IsAcceptEvent 原生指令 215–237 在序列 6 檢查 ACTOR5；當 UI8AL 為 0 且第 1 位旗標為 false 才接受該角色事件。
- OnScene00024 讀取當前職等，以 50 比較；低於門檻時呼叫 SystemTalk 與 CancelEventScene。其後可見 YesNoQuestBattle(QUESTBATTLE0,true)，選否時也會呼叫 CancelEventScene。靜態資料無法證明 ACTOR5 直送場景 24。既有 scenes/70058.json 將 24 推定給階段 5 畢格斯（列 20），且把 6 列為未對應。兩者不能合併成實測入口。
- 結果辨識有較強證據。IsAcceptDirectorResult 原生指令 50–64 明確比對階段 6、director 種類 DIRECTOR_RESULT_ID_INSTANCE_CONTENT 及第一個可變參數 5061，再返回 true。失配返回 false。原生腳本是接受結果的條件，沒有在該函式寫入下一階段。較早兩個分支為序列 2 比對 86、序列 4 比對 20082，符合同任務的三種活動分流。
- 內容監聽列 4、9、14、19、29 分別是序列 2 的 5010000、3 的 5020000、4 的 5010000、5 的 5020000、7 的 5020000。列 29 自身沒有填 5061，僅憑編號不足以證明收到任意結果就前進。
- InstanceContentTextData 33708 明示「打倒無影拉哈布雷亞」。這是戰鬥目標文字，尚未取得死亡觸發、演出復甦、勝負回傳、離場與實際 6→7 的同場紀錄。

## 提案與驗證

rules.patch 僅新增兩個預設關閉、無副作用的條件。其輸入為已解析的具名 director 種類，實際數字未測；不啟動副本或修改任務。使用 py -3 -B -X utf8 audit.py，重讀台服表、固定雜湊的 Lua 位元碼，在本目錄的暫存副本套補丁並重播正反例。evidence.json 保留三組實例對應、位置、原生監聽列及唯一接受的測具結果。

實機需同場記下階段 6 的角色、UI8AL、位元 1、實際開啟的場景、選是後进入的 CFC/區域；再分別核對成功與失敗所回傳的 director 種類及 payload、離場位置、序列是否仍為 6 或轉為 7。未執行遊戲或讀取存檔。