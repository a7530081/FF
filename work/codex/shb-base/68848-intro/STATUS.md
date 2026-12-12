# 68848 接取、門前互動和 68849 接取

基準 311e292。主執行緒已重跑靜態核對。兩個發起人都沒有發起監聽槽。**第 1 段互動門與第 2 段入場門是兩個實體，相距約 2.29665。** 兩者不能按最近距離選取。沒有啟動遊戲、變更任務或註冊服務。

## 實體與階段

各列均在 816，原生 Level 與 `bg/ex3/01_nvt_n4/fld/n4f4/level/planevent.lgb` 位置差小於 0.001。LVB 的圖層集合 154387 指向 816。偏移為 LGB 內的十進位位元組位置。各圖層當下是否啟用仍須分別觀察。

|任務與階段|物件／Level|圖層／偏移|依據|
|---|---|---|---|
|68848 發起|1030535／8052484|242989／41028|68847 TargetEnd 相同，ENpcBase 關聯兩任務。槽 0 至 4 為旁人，場景 1 和 8 各六次 CreateCharacter，無 BindCharacter。|
|68848 第 1 段|2009828／7929755|242995／41912|EOBJECT0 與 Todo 第 0 列，槽 5，EObj 欄 9 為 68848。Condition 與 Visible 為真，Accept 為假。|
|68848 第 2 段|2009829／7929754|242995／41844|EObj 欄 9 為 853993。沿用 [duty-dawn-bindings](../../expansion-handoff/duty-dawn-bindings/STATUS.md) 的導引 1900746、內容 65、CFC 649、副本區 821。槽 11 是 5010000 的結果監聽。|
|68849 發起|1029162／7921804|242995／41668|前置 68848。與 [68848 交件者](../68848-receiver/STATUS.md) 1031669／8051701 分開。|
|68849 場景 1 綁定|1029163／8004112、1029164／8004113|243022／44628、44716|槽 0、1，BindCharacter 依序引用 BIND_ACTOR0、1，PC 0、3。|

68848 的後續 Todo 依序為 2 的 7935378、3 的 8037087、255 的 8004087，均為類型 51 的範圍標記。第 3 段監聽 5020000 在槽 17。

## 接取與互動證據

兩任務均要求上一任務完成，PreviousQuestJoin 為 1，73 級，類別 142。QuestListener 的 64 槽均無各自 ACTOR0。對兩份註冊回呼 IsAcceptEvent 和 IsAnnounce 分別核對，發起需已知且命中 SEQ_0、UI8AL 為 0、旗標 1 為假。68848 第一扇門先排除 SEQ_0 才可進入 SEQ_1，階段 PC 59、目標 PC 62，UI 與旗標限制相同。QuestSystemDefine 有 SEQ_OFFER 為 0，未提供 SEQ_0，禁止代填。

- `scripts_readable/game_script/quest/033/luckmb111_03312.txt` 第 33–43、329、406–409、617–623、1151–1167、1190–1206、1280–1296、1319–1335 行。場景 0 的 QuestOffer 成功回傳 1、拒絕回傳 0。場景 1 的 QuestAccepted 在 PC 1167。場景 7 空白，場景 8 的 PC 897 顯示圖 743、905 提示開放內容 65。第 1 段僅保留場景 8 候選。
- `scripts_readable/game_script/quest/033/luckmb112_03313.txt` 第 44–74、1250–1266、1465–1481 行。場景 0 同樣回傳 1 或 0，場景 1 綁定兩人後在 PC 68 呼叫 QuestAccepted。
- R10 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 第 3313、3314 列作交叉提示。68848 第 1 段多列 1030838 的 AcceptQuest，其台服 ENpcData 僅列 68940 至 68943，這四筆同以 7960782 為發起位置，首任依賴 68847，後三任逐一相接。未見必須先接該支線的依據。

## 重跑與限制

從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/shb-base/68848-intro/verify.py`。只解析台服資料、既有定義與回呼指令，不執行遊戲位元碼。重建本層 [verified.json](verified.json)，包含兩組指令位置、來源與定義雜湊、九個圖層實體及門的對照。

**OPEN** 仍需可信的 SEQ_0、實體當下啟用、完整受理資格、場景派發與成功、權威進度。場景內提示不能證明授權入場或任務已推進。
