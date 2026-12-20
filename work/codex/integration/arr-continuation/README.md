# 三城銅鈴銅山之後的主線試驗

**三城可分段選到 66058。泰坦擺位仍屬推定，需明確選用。** 這批用本機既有任務比對前端接取提示和主機受理條件。主機能載入場地、任務可供接取、角色實際打完是三項不同的驗收。沒有啟動遊戲、服務、連線或讀玩家存檔。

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
|aftermath|66053、66412|69403、66414|66412 分兩趟，每趟四人|
|highlands|66054、66422、66425、66426、66446、66447|66419、66420、66423、66433|每職七個事件敵人|
|vigil|66448、66463、66475、66476、66477、66488|69404、66460、69405、66474|QB60、QB61、DUTY_VIGIL_TRIAL，66488 第 3 段需要 CFC 11|

- [主線前置](../../../../data/story/msq/chain.json) 的順序 82–143 合計 62 筆，共 32 筆試驗和 30 筆原表。單一路線只會走到其中 58 筆。66216 對應 QB46 和 66219，66217 對應 QB48 和 66220，66218 對應 QB47 和 66221。只可選一支，之後 66049 三選一合流。66322 與 66323 則必須兩個都完成，次序不限。
- 三城共同需要的 62 筆原場景都存在，29 筆有對應試驗任務和試驗場景。66336、66345、66346 要用原場景。65808 正好相反，任務沿用原表，啟用 QUEST_EXCHANGE 時讀取單獨的試驗場景，見 [scene_flow.py](../../../original-client-run/scene_flow.py) 92–94 行。預檢要求兩份 65808 場景均存在，另以正式讀取函式比對實際內容。利姆薩的 65951 採用船具定義，格里達尼亞的 65665、65697 使用指定場景分支。
- 前端透過 [quest_trial.py](../../../original-client-run/quest_trial.py) 載入，接著套用當前服務支援的站點、入門及多項交件規則。[verify.py](verify.py) 比對每一個接取條件時，只建立記憶體內的角色快照，依前置圖提供已完成集合。檢查不發出完成指令、不打怪、不寫入角色。前置足夠時採用任務最低等級，不計算取得經驗來源。

## 仍需解決

1. `*-coast` 仍拒絕 66347，新增的 `*-contest`、`*-banquet` 選用[競賽規則](../route-qb59/host/README.md)。[長程測試](../../takeover3/arr-city-rules/Program.cs.inc) 已改用同一套場地與判勝流程。角色對話無法代替實際戰果。還需實機確認提示、時序、選取與重試。
2. 宴會設定在海岸之後增加 9 個試驗 ID。從 `*-titan` 開始納入 66393。任務 66056 的第 255 段需要 `OF_SPARK_REPORT=1` 才有候選場景。離線已對照開關兩種狀態，實際演出、淡入與恢復操作未知。66537 與 69407 都完成才可接 66540，不可只取其中一支。
3. [主線盤點](../story-coverage/report.md) 仍列 70057 缺入口。不能將 66058 後的戰鬥結果視為已具備，亦不可直接放行 66573、69408、69409、70058。
4. QB57、QB58 的候選名稱只在選用後生效，4261155、4252790 仍待確認。與現有實機清單合併，在合法走到該段時順手觀察提示、名牌及結算。若走到 66004 或 65808，再核對提交物品和取消後的背包變化。現階段不用玩家重跑整條路線。

## 重跑

[共用設定](../../../original-client-run/content_profiles.py)提供 60 組選項。前 12 組為起始路線，30 組為銅鈴銅山至海岸，另 18 組為競賽、宴會、泰坦與後續三段。[啟動器](../../../../Play-Original.ps1)會將所選 `OF_ARR_PROFILE` 展開後同時傳給兩端。獨立呼叫舊 `continuation.py` 時只處理中間 30 組，適合重跑舊測試。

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

## 泰坦後至石衛塔

[主線表](../../../../data/story/msq/chain.json) 順序 162–185 共 24 站。每個後續設定包含前一段。共用腳本依序建置，三段測試使用各自的合成角色與暫存路徑。三段分開預置前置和等級，未驗證連續升級。下表是每種 systems 開或關設定各自的接取檢查次數，前端和主機一致，重複計入之前的路段。

|設定|48 條路徑受理|拒絕|八職主機檢查|合成存檔開啟次數|
|---|---:|---:|---:|---:|
|aftermath|5,250|15,750|841|224|
|highlands|5,730|17,190|2,081|424|
|vigil|6,210|18,630|2,227|368|

- [前四站](aftermath-host/Program.cs) 將 66393 設為已完成，35 級。驗證 212 區到達、交件取消、重開後不重計與獎勵保存。[66412 前端](verify_66412.py) 兩趟各 24 種順序，192 次拾取、48 次交付。第 2 段重複拾取由主機拒絕，第 4 段前端已有逐項旗標。
- [高地十站](highlands-host/Program.cs) 預設 38 級、對應裝備及 66414。使用測試定位到敵人附近，八職共 56 次由場地戰鬥實際擊殺，含範圍、重載、重複拒絕及 66447 回報。未驗證沿途尋路。
- [最後十站](vigil-host/Program.cs) 預設 41 級與 66447。野外擊殺、QB60、QB61 戰果與石衛塔尾王回呼使用合成事件。驗證失敗、放棄、重試與錯誤對象拒絕。[前端](verify_vigil.py) 檢查戰鬥提示及取消、11 組衝突設定和回區演出回覆。[另行實跑尾王](../duty-availability/README.md#石衛塔尾王與武器)。
- 三城四階段 12 組整合主機均能載入。vigil 設定載入烏爾達哈 279、格里達尼亞 282、利姆薩 283 份任務定義，各 10 份副本定義。這包含其他系統定義，不能換算為通關率。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$dir = 'work/codex/integration/arr-continuation'
& $py -I -S -B -X utf8 "$dir/verify_titan.py" --all
foreach ($name in 'verify_aftermath_scenes','verify_66412','verify_highlands','verify_vigil') {
    & $py -I -S -B -X utf8 "$dir/$name.py"
    if ($LASTEXITCODE) { throw $name }
}
& "$dir/check-host.ps1"
```

下次實機只需補齊無法由離線回覆判定的部分。先看 66412 兩趟交付後的提示及互動解鎖，再核對 QB60、61 自然進場與戰果、石衛塔沿路通行、隊友跟隨、尾王技能預警和 132 區場景 7 結束後交任。

## 石衛塔之後的八站

三城選用設定 `uldah-return`、`gridania-return`、`limsa-return` 延續 vigil。第 186–193 站依序為 66489、66491、66492、66495、66496、66497、66498、66499。只有 66492 需額外載入試驗任務與場景。其餘七站使用既有任務表。沒有自動補前置或調整正式角色等級。

三城各載入 280、283、284 份任務定義，各 10 份副本定義。開啟與關閉 systems 各驗 48 條接取路徑，各有 6,594 次受理、19,782 次拒絕，包含此前路段。逐站檢查等級、前置清單及判定方式。合成回覆涵蓋每城 8 次接取、2 個水晶物件、7 次交件、12 個島嶼場景及取消重試。66492 的畫面順序仍為推定，66498 渡船轉場與地圖提示需實機驗證。

八職主機重播使用等級 41 的合成角色，僅預置 66488。測試在 66496 前視需要補入升級經驗，兩組訪談均涵蓋六種順序。四段重播均在重複交任被拒後重新開啟測試資料，確認獎勵金額、獎勵物品及職業進度無重複。本輪 aftermath、highlands、vigil、return 分別通過 993、2,497、2,587、1,537 項檢查，合計 7,614 項，包含前面三段的回歸檢查。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$dir = 'work/codex/integration/arr-continuation'
& $py -I -S -B -X utf8 "$dir/verify_titan.py" --return
& $py -I -S -B -X utf8 "$dir/verify_return.py"
& "$dir/check-host.ps1" -Stage return
```

## 從營火到議會

本輪將既有 19 站資料加入四段三城選用設定。舊的 camp 與 limsa-rescue 維持原意。每段的主機測試各用一份合成前置、初始等級及角色。前端採模擬回覆。三城共 12 組離線主機載入通過，前端與規則逐站的接取比對則涵蓋九段、三城、兩種系統設定，共 54 組。議會段含先前路段，每種系統設定共有 48 條路徑，7,506 次接取及 22,566 次拒絕。

|選用設定後綴|範圍|八職檢查|證據與限制|
|---|---|---:|---|
|campfire|66503、69406、66511|913|43 級配 42 級裝備，輔助定位。QB86 六波 22 隻及守衛由場地戰鬥結算。失敗、放棄及逾時為注入。|
|wind|66055、66056、66514、66516|758|風神場地 1047，核對 4246177/239，拒絕同名 4246419/1570。這組測試注入擊殺回呼。66056 交任啟用既有 SPARK_REPORT，畫面淡入仍待驗證。|
|breakout|66517 至 69407|2,447|66522 後的 66537、66538 分支可交換順序。含足跡、敬禮、交付及 QB62 重試。擊殺與戰果為注入。|
|council|66540、66541、66057、66058|2,929|66540 必須同時完成 66537 和 69407。驗證制服、工房、乘騎、塔門及回區。QB63、64、65 以合成戰果驗進度。|

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$dir = 'work/codex/integration/arr-continuation'
& $py -I -S -B -X utf8 "$dir/verify_titan.py" --all --workers 3
if ($LASTEXITCODE) { throw 'offer checks' }
foreach ($stage in 'camp','wind','rescue','council') {
    & $py -I -S -B -X utf8 "$dir/verify_$stage.py"
    if ($LASTEXITCODE) { throw $stage }
    & "$dir/check-host.ps1" -Stage $stage
}
```

[70057 的戰果驗證](../stage-receipts/README.md)另跑 456 項通過，含另外八個離線邊界。此路線在 66058 結束。70057 目前只透過 LoadOfflineContinuation 使用隔離資料，沒有正式的戰鬥事件來源，不接受直接報勝。實機清單保留營火自然進場與重試、風神入退場與 66056 的畫面恢復、工房乘騎和回區。

## 2026-12-20 終章與八職接續複驗

重跑 `check-host.ps1 -Stage relay77`，七段共 10,699 項檢查及 1,728 次開啟合成角色資料。第八段另有 287 項檢查，含裝等不足的預期拒絕。以下表格是最新數字，後面的較早輪次保留作為歷史對照。

| 程序 | 檢查 | 開啟次數 | 限制 |
|---|---:|---:|---|
| 終章 | 2,708 | 272 | 70057 的正式入口拒絕，後半用合成戰果。70058 另有[單一主機實戰模擬](../duty-availability/README.md) |
| 護送 | 1,153 | 200 | 合成護送和八人戰回報 |
| 後續四站 | 1,276 | 280 | 含測試定位 |
| 利維坦前 | 3,068 | 568 | 含 136 次野外擊殺 |
| 交接與回報 | 392 + 112 | 24 + 24 | 合成通關 |
| 九站後續 | 1,990 | 360 | 含 56 次野外擊殺 |

八個職業各有前 36 站的唯一領獎紀錄。第八段[沿用原有裝備](../duty-77/README.md)走到 69421 第 5 段，全部因平均裝等 1 未達 65 被拒。這次沒有補發裝備、代購或穿戴。不能將這批驗證列為 36 站連續實機通關。

終章新增三項檢查。70057 先驗正式入口及兩種直接報勝都不能越過戰鬥，才開始合成事件。70058 的 1053 區兩次抵達分別核對第 3 段場景 10、第 5 段場景 19，最後 212 區為第 7 段場景 30，場景順序沿用現有試驗。5061 入場前先用生成時相同的地面查詢，確認角色與敵人能落地。勝利要求指定敵人狀態為 `dead`，移除敵人不能算擊倒。

## 終章至護送

`& work/codex/integration/arr-continuation/check-host.ps1 -Stage relay` 在專案快取下建立全新的合成角色目錄。四段都使用 OriginalFront 的 SaveMode.Deferred。Finale 跑到 66711 後關閉，Dawn 接手原本的八個角色到 66726，Trail 到 69415，Tidal 接續到 66896。每次交接都核對職業、前置、未交任務和重複領獎。Tidal 只能在接續重播中執行。`-Stage all` 保留原本可單獨跑的組合，單跑 `-Stage dawn` 或 `-Stage trail` 會預置該段前置。四段分別通過 2,468、1,153、1,276、3,068 項檢查，共 7,965 項。合成資料分別開啟 264、200、280、568 次，共 1,312 次。

- [Finale](finale-host/Program.cs) 以合成等級和前置 66058、66236 驗證 70057、66573、69408、69409、70058、66711。IC5060 的成功路徑由 BattleStageReceipt 逐筆接收合成觀測，驗證參與者世代、階段切換、重複事件、末段存活和結束確認。只打到首領沒血無法推進。舊版以整批軌跡驗證，當時為 2,268 項。新版本保留舊軌跡做拒絕與重讀檢查，增加 200 項，仍缺正式戰鬥觀測。CFC 15、16、830 注入擊倒事件。IC5061 由場地戰鬥模擬，包含主動放棄重試，必要時使用 50 級測試裝備。
- [Dawn](dawn-host/Program.cs) 接續 69410、69411、69412、69413、66725、66726。69410 使用測試定位與場地戰鬥。護送事件核對舊場次失效、失敗重試及重複交任。八人戰採合成結果，拒絕七人、舊場次、錯誤內容和重複回報。仍需另驗[莫古力討伐戰改版後的機制](https://ffxiv.consolegameswiki.com/wiki/Thornmarch_%28Hard%29)。
- [Trail](trail-host/Program.cs) 讀回 66726 的結果，先驗 66726 不能重交、缺少 69414 時不能接 69415，再走 66727、66728、69414、69415。重載確認四項完成且無殘留任務。野外戰鬥由測試定位後交給 FieldWorld，這只能驗接敵後的規則，未驗自然導航。
- 測試發現 WriteThrough 每次操作重讀資料，無法保留刻意不寫入存檔的 EscortAttempt 和 TrialRegistration。這組重播依正式主機模式執行，不更改持久化格式。跨程序測試在 66711 結束後重啟，另於 66726 護送中重啟，不能沿用舊護送狀態。

這些是既有離線規則的連續性驗證，不會將 70057 或 66726 加入正式角色目錄。

## 水晶失竊事件到利維坦簡報

[Tidal](tidal-host/Program.cs) 沿用[三城離線規則測試](../../takeover3/arr-city-rules/Program.cs.inc)的四種流程，在同一批合成角色依序切換任務表。只接受 Trail 結束時的八個角色，不發放任務進度、經驗或裝備。三城的[路線表](../../../../data/story/msq/chain.json)須一致。重載前後核對背包、金幣、重複回報和新增的完成清單，結束時每人恰好多 10 筆，沒有未交的任務。未傳參數、識別碼格式錯誤或交接目錄不存在時，另驗三種情況均拒絕啟動。

|順序|覆蓋的任務|主要檢查|
|---|---|---|
|1|66882|拒絕錯誤物件、場景和重複觸發。四名敵人的死亡須分別對應當前配置列。|
|2–4|66883、69416、69417|旋轉範圍的樓層與邊界、兩種交件順序、三個孩子的交談順序和重載後的計數。|
|5–7|66888、69418、66892|監視點、敵人、兩位車伕、交件與獎勵選項。|
|8|66894|用藥、三名敵人、兩次回收及交件。拒絕數量不足與未交件領獎。|
|9–10|66895、66896|兩次分流共四種組合。每人擊倒 2、4、3 名敵人並完成三次簡報交談。|

八職各確認 17 次場地擊殺，合計 136 次。用預置的測試座標接敵，擊殺則由 FieldWorld 結算，直接報殺、錯名、同一事件重送與舊場次回覆都必須被拒絕。尚未驗證自然走位、原版畫面與正常設定的連續遊玩。

`-Stage relay` 在 66896 結束，下一站 66897 由下方延伸測試接續。前面三段已記錄的合成前置、測試定位及部分注入戰果仍然適用。

## 利維坦收據與後續九站

用 `pwsh -NoProfile -NonInteractive -File work/codex/integration/arr-continuation/check-host.ps1 -Stage relay72` 從專案根目錄重跑。原 `-Stage relay` 仍止於 66896。`relay72` 先跑這四個程序，再讓 [Undertow](undertow-host/Program.cs) 以三個新程序依序讀回同一批八職合成角色。每個程序在交接時都檢查職業、前 26 站、待交階段及已完成清單。這段不授予前置、不補等也不更換裝備。

**66897 用的是合成戰果。** 沿用 [CFC 72 的離線驗證](../duty-availability/LeviathanChecks.cs)和現有結果投影。驗證八人配置、場地 281 和內容列 20017。沒有建立敵人、進行利維坦實戰或新增正式入口。地形候選點有可站立平面，尚未證實實際起點和可用的戰鬥結算來源。

|程序|檢查|合成資料開啟|結果|
|---|---:|---:|---|
|project|392|24|拒絕撤退、滅團、舊房間、同房重開前的舊收據、重載前的登錄、缺員、錯誤內容列與候選首領。只接受綁定當次的合成收據一次，任務由第 1 段到 255，未發獎。|
|report|112|24|重開時 66898 仍因前置未滿被拒，向正確對象回報後只發 2,908 金幣與 5 件 7060。重載拒絕重領。|
|follow|1,990|360|再次重開，確認 66897 已交且不能再領。走完 66898、66899、66978、66979、69419、69420、66982、66983、66984。|

這三個程序合計 2,494 項檢查、408 次開啟合成資料。連同前四段，七個程序總共 10,459 項檢查、1,720 次開啟。另驗缺少參數、目錄外字串、未知階段及不存在的交接目錄都會拒絕啟動。

66898 驗信件數量與對象，66979 驗兩位衛兵、目標與安撫動作，69419 沿用現有七個事件敵人的配置，八職合計 56 次 FieldWorld 確認擊殺。其他各站驗對話、領獎與重載。模擬位置與互動不能證實原版操作和自然導航。結束時 69421 未接，下一個需要單獨驗證的是 [CFC 77](../duty-77/README.md)。
