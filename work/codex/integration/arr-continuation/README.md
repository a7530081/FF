# 三城銅鈴銅山之後的主線試驗

**三城可分段選到 66393。泰坦擺位仍屬推定，需明確選用。** 這批用本機既有任務比對前端接取提示和主機受理條件。主機能載入場地、任務可供接取、角色實際打完是三項不同的驗收。沒有啟動遊戲、服務、連線或讀玩家存檔。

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
|contest|無|66347|QB59_CONTEST，需進場競賽、回到 135 再至 137 回報|
|banquet|66348、69401、66357、66358、66368、66384、66386、66391、66392|66350、66367、69402、66376、66379、66381、66382|DUTY_BRAY_TRIAL，66368 第 3 段需要 CFC 8|
|titan|66393|無|DUTY_TITAN_TRIAL，66393 第 2 段需要 CFC 57|

- [主線前置](../../../../data/story/msq/chain.json) 的順序 82–143 合計 62 筆，共 32 筆試驗和 30 筆原表。單一路線只會走到其中 58 筆。66216 對應 QB46 和 66219，66217 對應 QB48 和 66220，66218 對應 QB47 和 66221。只可選一支，之後 66049 三選一合流。66322 與 66323 則必須兩個都完成，次序不限。
- 三城共同需要的 62 筆原場景都存在，29 筆有對應試驗任務和試驗場景。66336、66345、66346 要用原場景。65808 正好相反，任務沿用原表，啟用 QUEST_EXCHANGE 時讀取單獨的試驗場景，見 [scene_flow.py](../../../original-client-run/scene_flow.py) 92–94 行。預檢要求兩份 65808 場景均存在，另以正式讀取函式比對實際內容。利姆薩的 65951 採用船具定義，格里達尼亞的 65665、65697 使用指定場景分支。
- 前端透過 [quest_trial.py](../../../original-client-run/quest_trial.py) 載入，接著套用當前服務支援的站點、入門及多項交件規則。[verify.py](verify.py) 比對每一個接取條件時，只建立記憶體內的角色快照，依前置圖提供已完成集合。檢查不發出完成指令、不打怪、不寫入角色。前置足夠時採用任務最低等級，不計算取得經驗來源。

## 仍需解決

1. `*-coast` 仍拒絕 66347，新增的 `*-contest`、`*-banquet` 選用[競賽規則](../route-qb59/host/README.md)。[長程測試](../../takeover3/arr-city-rules/Program.cs.inc) 已改用同一套場地與判勝流程。角色對話無法代替實際戰果。還需實機確認提示、時序、選取與重試。
2. 宴會設定在海岸之後增加 9 個試驗 ID。只有 `*-titan` 再加入 66393。任務 66056 的第 255 段需要 `OF_SPARK_REPORT=1` 才有候選場景。離線已對照開關兩種狀態，實際演出、淡入與恢復操作未知。66537 與 69407 都完成才可接 66540，不可只取其中一支。
3. [主線盤點](../story-coverage/report.md) 仍列 70057 缺入口。不能將 66058 後的戰鬥結果視為已具備，亦不可直接放行 66573、69408、69409、70058。
4. QB57、QB58 的候選名稱只在選用後生效，4261155、4252790 仍待確認。與現有實機清單合併，在合法走到該段時順手觀察提示、名牌及結算。若走到 66004 或 65808，再核對提交物品和取消後的背包變化。現階段不用玩家重跑整條路線。

## 重跑

[共用設定](../../../original-client-run/content_profiles.py)提供 48 組選項。前 12 組為起始路線，30 組為銅鈴銅山至海岸，另 6 組為競賽和宴會。[啟動器](../../../../Play-Original.ps1)會將所選 `OF_ARR_PROFILE` 展開後同時傳給兩端。獨立呼叫舊 `continuation.py` 時只處理中間 30 組，適合重跑舊測試。

以下在專案根目錄執行。只列選項、重播接取判定和驗證舊路線，不啟動遊戲。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/original-client-run/content_profiles.py --list
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/arr-continuation/verify_banquet.py
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/arr-continuation/continuation.py --profile limsa-coast
& work/original-client-study/venv/Scripts/python.exe -B -X utf8 work/codex/integration/arr-continuation/verify.py --rules
```

省略 `--rules` 時只驗前端和依賴。附加 `--core` 可縮為三城最長組合。`--rules` 只建置 [測試專案](ArrContinuation.csproj)，引用既有的 [QuestTrial.cs](../../../../src/Reimagined.OriginalFront/QuestTrial.cs) 和 [規則庫](../../../../src/Reimagined.Runs/ClientQuests.cs)，輸出與合成目錄均在 `work/e27/suite/arr-continuation`。不執行服務進入點。內部驗證不包含地形，場地由 [verify_host.py](../verify_host.py) 另驗。

## 2026-12-17 競賽與宴會

[接取重播](verify_banquet.py)沿用八職、三個軍團分支和兩種任務順序，共 48 條。開或關 `systems` 各自通過 5,010 次受理和 15,030 次拒絕。這裡的前置完成集合是合成條件，沒有用它代替戰鬥或通關。主機的登記量由[服務驗收](../verify_host.py)核對。

|城市|宴會試驗 ID|加 systems 的競賽登記量|加 systems 的宴會登記量|再加 chapters-scenes|
|---|---:|---:|---:|---:|
|烏爾達哈|53|255|264|299|
|格里達尼亞|56|258|267|302|
|利姆薩|57|259|268|303|

## 2026-12-17 原有海岸組驗收

|最長組合|試驗筆數|單一職業及分支的主線 ID 數|主機登錄任務|另加 systems 的主機登錄任務|
|---|---:|---:|---:|---:|
|uldah-coast|44|88|233|255|
|gridania-coast|47|87|236|258|
|limsa-coast|48|87|237|259|

中央合成主機核對三城及追加 `systems` 共六組，每組載入 7 份副本定義，具場地的 6 份為 CFC 1、2、3、4、6、56。CFC 66 仍缺場地。上述合成主機與 [CheckOffers.cs](CheckOffers.cs) 的職業條件測試分開計算。

完整 30 組設定涵蓋 256 條職業、軍團選擇及雙任務順序組合。兩端分別通過 17,008 次受理和 50,832 次拒絕，包括最低等級、移除前置、重複接取和第二支軍團的排除。前端另通過 48 次拒絕 66347，共 50,880 次拒絕。設定衝突、缺檔及額外覆蓋共通過 6,228 次拒絕。各階段會重複測同一筆任務，這些是測試次數。

僅跑三城最長組合時，共 48 條路徑、兩端各 4,194 次受理和 12,582 次拒絕。另計前端的 48 次 QB59 拒絕與 864 次設定反例。兩次建置均零警告、零錯誤。

## 泰坦試驗

選擇 `uldah-titan`、`gridania-titan` 或 `limsa-titan`，搭配 `OF_LOCAL_SERVICES=systems` 測試整合戰鬥設定。原有 `*-banquet` 不載入 CFC 57。角色仍須完成 66392 且達到 34 級。條件與擺位依據見 [content_profiles.py](../../../original-client-run/content_profiles.py) 及 [DutyCatalog.TitanCandidate](../../../../src/Reimagined.Runs/ClientDuties.cs)。兩組同名對象只有一組符合 rank 2、模型觀察與單一擺位條件。這是推定，實機仍須核對。

[verify_titan.py](verify_titan.py) 在開與關系統兩種設定下，各驗八職、三軍團及兩種順序共 48 條路徑。每種設定前端與規則端各通過 5,058 次受理與 15,174 次拒絕。主機載入三城分別有 265、268、269 份任務和 9 份副本定義，含 1046 的三個配置點。配置點數不等同入場存活數。三城與烏爾達哈宴會控制組均通過。

[戰鬥驗證](../duty-availability/check.ps1) 使用合成 34 級咒術師和三名隊員，從第 2 段報名、進場，以移動訊息模擬步行接敵，從正常戰鬥事件取得一次獎勵、一次任務更新，退回 139 區並交任。兩組均沒有滅團或強制拉怪。[基本組](../duty-availability/verified-titan.json) 為 1,140 HP、557 tick。[系統戰鬥組](../duty-availability/verified-titan-systems.json) 為 26,070 HP、7,657 tick。後者約 127.6 秒。兩組數字均為專案實測值，未驗證原版血量。整合檢查顯示此場地的 castKits 為 0，完整首領機制、原版畫面和由接取至交件的自然連續流程仍未驗證。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/codex/integration/arr-continuation/verify_titan.py
& work/codex/integration/duty-availability/check.ps1 -Titan
& work/codex/integration/duty-availability/check.ps1 -TitanSystems
```
