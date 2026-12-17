# 三城銅鈴銅山之後的主線試驗

**可選到 66346。下一個 66347 暫停。** 這批用本機既有任務比對前端接取提示和主機受理條件。主機能載入場地、任務可供接取、角色實際打完是三項不同的驗收。沒有啟動遊戲、服務、連線或讀玩家存檔。

## 可選階段

[continuation.py](continuation.py) 接續 [arr_profile.py](../../../original-client-run/arr_profile.py) 的 `*-copperbell`。從 `uldah`、`gridania`、`limsa` 選一個城市，後接連字號和下表名稱。每列累加前面設定，只選一個。各列仍需要實際前置、職業、等級及交件。啟用時固定 `OF_QUEST_LOCK_INTERIM=0`，停用臨時授技。利姆薩另開 `OF_LIMSA_TOOLS=1`，使 66004 的檢查量與交付量同為 3，見 [StationTurnIn.cs](../../../../src/Reimagined.Runs/StationTurnIn.cs) 11–22 行。未指定設定時沒有覆蓋值。

|階段|新增試驗 ID|這段還需的原表 ID|本段追加開關，前綴為 OF_，省略的值為 1|
|---|---|---|---|
|camp|66154、66156、66157、66158、66110|66045、66046、66155、65808|QUEST_EVENT_ENEMIES、QUEST_REPORT_TRADE、QUEST_ALLOW_HANDOVER、QUEST_TRADE_MULTI、QUEST_VARS、QUEST_EOBJ、QUEST_EOBJ_SPAWN、QUEST_VARS_SEED、QUEST_RANGE、QUEST_RANGE_FALLBACK、ROOM_WARP、QUEST_EXCHANGE|
|ifrit|65879|無|QB45，接續 CFC 56|
|companies|66047、66216、66217、66218|66219、66220、66221 三選一|QB46、QB47、QB48、E27_GC|
|sylph|66246、66251|66049、69392、66245、69393|MILKROOT、CONTACT、QUEST_EMOTE|
|sylph-rescue|69394、66255、66260|66261|MUSHROOMS、SUPPLY、QB57、QB57_NAMES=candidate|
|wine|無|69395、69396、69397、66273|TAVERN、KEEPSAKE、WINE|
|toto|66274、69398、66050|66279|SURVEY、QB13、DUTY_TOTO_TRIAL，接續 CFC 1|
|wilred|66280、66282、66292、66311、66314、66318|66283、66284、66293、66297、66298、66299、66301、66310、66312、66313、66319|SYLPH_LETTER、BEACON、AMBUSH、QB58、QB58_NAMES=candidate|
|manor|69399、66322、66323、66335、66336、66337|69400、66052|FLOATING、DUTY_MANOR_TRIAL，接續 CFC 6|
|coast|66345、66346|無|沿用上一組|

- [主線前置](../../../../data/story/msq/chain.json) 的順序 82–143 合計 62 筆，共 32 筆試驗和 30 筆原表。單一路線只會走到其中 58 筆。66216 對應 QB46 和 66219，66217 對應 QB48 和 66220，66218 對應 QB47 和 66221。只可選一支，之後 66049 三選一合流。66322 與 66323 則必須兩個都完成，次序不限。
- 三城共同需要的 62 筆原場景都存在，29 筆有對應試驗任務和試驗場景。66336、66345、66346 要用原場景。65808 正好相反，任務沿用原表，啟用 QUEST_EXCHANGE 時讀取單獨的試驗場景，見 [scene_flow.py](../../../original-client-run/scene_flow.py) 92–94 行。預檢要求兩份 65808 場景均存在，另以正式讀取函式比對實際內容。利姆薩的 65951 採用船具定義，格里達尼亞的 65665、65697 使用指定場景分支。
- 前端透過 [quest_trial.py](../../../original-client-run/quest_trial.py) 載入，接著套用當前服務支援的站點、入門及多項交件規則。[verify.py](verify.py) 比對每一個接取條件時，只建立記憶體內的角色快照，依前置圖提供已完成集合。檢查不發出完成指令、不打怪、不寫入角色。前置足夠時採用任務最低等級，不計算取得經驗來源。

## 仍需解決

1. [現有長程測試](../../takeover3/arr-city-rules/Program.cs.inc) 的 66347 由接取、對話、回報直接通過。實際 [前端](../../../original-client-run/event_flow.py) 的 `unsupported_capabilities`、`_available` 仍要求 [QB59](../../takeover3/arr-battle-coverage/report.md) 生效。原表步驟只有對話，沒有可受理的戰鬥。48 條最長組合都擋在此，仍保留原有能力要求。應先釐清這是失效的舊分支還是少了必要戰鬥。
2. 其餘 39 筆延伸試驗僅在診斷中確認資料能讀取，不列入選單。任務 66056 的第 255 段需要 `OF_SPARK_REPORT=1` 才有候選場景。離線已對照開關兩種狀態，實際演出、淡入與恢復操作未知。66537 與 69407 都完成才可接 66540，不可只取其中一支。
3. [主線盤點](../story-coverage/report.md) 仍列 70057 缺入口。不能將 66058 後的戰鬥結果視為已具備，亦不可直接放行 66573、69408、69409、70058。
4. QB57、QB58 的候選名稱只在選用後生效，4261155、4252790 仍待確認。與現有實機清單合併，在合法走到該段時順手觀察提示、名牌及結算。若走到 66004 或 65808，再核對提交物品和取消後的背包變化。現階段不用玩家重跑整條路線。

## 重跑

在專案根目錄執行。第一列只列出可選名稱，第二列只顯示本次應共用的環境覆蓋值，沒有更改啟動器或機器設定。若環境已有其他設定，應另開乾淨的測試行程。覆蓋值須在兩端啟動前一起交付，單獨設 `OF_ARR_PROFILE` 不會自動套用。

```powershell
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/arr-continuation/continuation.py --list
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/arr-continuation/continuation.py --profile limsa-coast
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/arr-continuation/verify.py --rules
```

省略 `--rules` 時只驗前端和依賴。附加 `--core` 可縮為三城最長組合。`--rules` 只建置 [測試專案](ArrContinuation.csproj)，引用既有的 [QuestTrial.cs](../../../../src/Reimagined.OriginalFront/QuestTrial.cs) 和 [規則庫](../../../../src/Reimagined.Runs/ClientQuests.cs)，輸出與合成目錄均在 `work/e27/suite/arr-continuation`。不執行服務進入點。內部驗證不包含地形，場地由 [verify_host.py](../verify_host.py) 另驗。

## 2026-12-17 離線結果

|最長組合|試驗筆數|單一職業及分支的主線 ID 數|主機登錄任務|另加 systems 的主機登錄任務|
|---|---:|---:|---:|---:|
|uldah-coast|44|88|233|255|
|gridania-coast|47|87|236|258|
|limsa-coast|48|87|237|259|

中央合成主機核對三城及追加 `systems` 共六組，每組載入 7 份副本定義，具場地的 6 份為 CFC 1、2、3、4、6、56。CFC 66 仍缺場地。上述合成主機與 [CheckOffers.cs](CheckOffers.cs) 的職業條件測試分開計算。

完整 30 組設定涵蓋 256 條職業、軍團選擇及雙任務順序組合。兩端分別通過 17,008 次受理和 50,832 次拒絕，包括最低等級、移除前置、重複接取和第二支軍團的排除。前端另通過 48 次拒絕 66347，共 50,880 次拒絕。設定衝突、缺檔及額外覆蓋共通過 6,228 次拒絕。各階段會重複測同一筆任務，這些是測試次數。

僅跑三城最長組合時，共 48 條路徑、兩端各 4,194 次受理和 12,582 次拒絕。另計前端的 48 次 QB59 拒絕與 864 次設定反例。兩次建置均零警告、零錯誤。
