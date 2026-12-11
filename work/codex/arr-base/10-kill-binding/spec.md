# 10 擊殺綁定與原生配置校正

**本層新增 0 個 BNpcName 綁定，確認 21 個普通任務怪的配置鍵。** 歷史 59 個候選組合涉及 34 個任務。路線圖的 37 個綁定缺口涵蓋這 34 個任務，另有 65824、65843 的計數器問題與無可採用途綁定的 69407。37 筆都還有其他類型缺口；本層沒有開放新能力，名單仍為 187，通過能力篩選 171，三城條件式連續長度 1／1／0。

基準 `186bee62e940c3e4fd26746cda8b5bd18d9b93b2` 與本層驗證疊層。詳見 `tuple-map.json` 的每組候選、每個任務的附帶缺口及 `native-levels.json` 的原生槽。既有候選報告核過 153 個台服名稱選項，59 個歷史組合中有 56 個 Level 與預期 base 相符；名稱本身存在不能證明哪個名稱用在這一隻怪。

## 三個爭議任務與第 37 筆

- **65855（seq3／4／5）**　原來三筆都指向 Level 3631814。此次直接核對原生 Quest 同一 Base9 的三個 Type3 槽與可見起點，分別為 3631814、3631816、3631818，Level.Type 均為 9，Level.Object 卻是 12、2、179，區域都是 135。三個配置都無法證實 Base9；兩個 BNpcName 候選也無從定案。R10 的檔名及 quest_dispatch/data 已定界的三個索引查不到 65855／ClsExc300。該搜尋範圍列在 tuple-map.json。
- **65824（seq1／ToDo0）**　原生需求為 1，文字表示與劍術士交談並作戰；兩個敵人配置 3976825、3976826 均屬 base 1245，在區域 141。R10 `modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/GLA/ClsGla101.cpp:102` 起按這兩個實例累積內部 UI8AL。兩個配置已核實，台服伺服器是否用相同欄位及閾值仍 OPEN。
- **65843（seq1／ToDo0）**　原生 qty=0，步驟涉及把銀礦石放在岩縫中。3785130、3785131、3785134 都是區域 141 的 base 187。R10 `modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_central/SubWil064.cpp:84` 起在第一隻死亡後生成另兩隻，以 UI8AL 及 UI8BH 控制流程，包含閾值 4。這與三個實例的簡單計數不一致；台服來源未確認該值。
- **69407（seq1／Base55）**　沒有對應 Level，舊研究的 decision=none。數個相同 base 的名稱配對來自其他任務或區域，沒有本步驟名稱命中，不採用。

兩個爭議計數列的原始 luaCounter 為 null，現行 187 筆與舊 R0 均未列入兩任務。第 10 層防護應區分本機重生資料與合成衝突測試：原生／快取已有 UI8、KB 新增同鍵，或 R0 將被封鎖列項帶回時，不能靜默放行。舊 counter-policy.patch 在 09 副本 `git apply --check --ignore-space-change --recount` 於生成器第 105 行上下文失敗。現行補丁及驗證報告記錄 08 NPC 分類、07b QB35 與 09 擊殺去重的相容行為。

## 為什麼 09 少了六個配置鍵

舊中介產生器 `work/quest-data/build_quest_steps.py:384` 將**整個任務**中相同 Listener/base 的槽全部放入每個步驟；406–411 固定取第一個 Type3 ConditionValue。後續 `work/e25d/tools/spawn_groups_e25d.py` 只使用已展平的 layoutLevelRowDetail。於是同階段的第二個敵人被第一個覆蓋，同一 base 橫跨數個階段時也可能一直誤用首階段的座標。09 的同一次死亡防重計數仍然成立。

`native-levels.py` 限定讀取 09 現有群組、04 候選與 10 歷史候選所涉及的 **78 個 Quest、135 個任務／seq／base、211 個不同 Level**。直接核對 Quest 槽的欄位布局、實際值及來源檔雜湊；全部 211 個 Level 均存在。`verified-placements.py` 另要求原生成檔中確有這個組別，Type3、可見起點、BNpcBase、區域與座標一致，且原版解碼 IsAcceptEvent 在該 seq 明確接受同一 ENEMY 常數，才輸出配置。普通計數的 15 組共有 21 個合格鍵；7 組須置換，剩餘 8 組已相符。65646／6 只有六個社群觀察點，沒有原生槽，保持排除。

|需要校正的組別|同版查到的配置|
|---|---|
|65797／1、65824／1|各為 3976825、3976826，區 141、base 1245|
|65798／1|3982631、3982632，區 145、base 1244|
|65843／1|3785130、3785131、3785134，區 141、base 187|
|65917／1|3838969 (104.967, −16.465, 194.324) 與 3838970 (97.980, −16.865, 198.716)，區 148、base 12。兩個原生位置均存在，沒有證據要求靠重生達成兩次擊殺。|
|65977／3、／5|應分別用 3876179、3876180；／1 的 3876178 本已正確。三列區 153、base 294，原版腳本依各自 seq 接受對應的 ENEMY。|

重建順序為 `python -B tuple-map.py`、`python -B native-levels.py`、`python -B verified-placements.py`。三者只在本層重產證據；`verified-placements.json` 明列原本各組包含哪些列、可置換的目標欄位與原生槽、被排除的群組。此離線輸出不改動主線、補丁或上游未追蹤產生器。未改 BNpcName、ToDo、計數閾值或能力。原生可見起點與 IsAcceptEvent 能支持一項配置屬於某個階段，但實際出生觸發、受擊、死亡、任務獎勵仍待實機。
