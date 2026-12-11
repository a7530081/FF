結論：任務 6 提供 7 檔 FIFO／量表修補與未接線 EffectResult 草稿，只在 Codex 副本驗證。兩份歷史稽核的 114 個表格項目列於 audit-items.md / CSV。原版模式的四個指定數值問題現行已修；沒有為了修改而重寫正確規則。完整量表模型、實機命中點仍有 OPEN。

|項目|現況與證據|處置|
|---|---|---|
|取消的 0.85 詠唱被動|Casting.cs 的 OriginalKit 閘門已停用；純 CombatWorld 原版 Fire + quick_incantation 仍 120 ticks|不改。LeyLines 的 0.85 是另一個有效技能機制，保留|
|魔泉 100 或 120|TC Action158 Recast100ms=1200；Trait463 Lv84 說明縮至100秒；blackmage-v31.json cooldownByPermanentLevel 30:120,84:100|不改，非單一常數|
|失血箭／死亡箭雨|Action110/117 MaxCharges=2；Trait445 Lv84 增至3；BardSong.ArrowPool 共用group10|ARC／BRD50為2，BRD84為3，既有程式已正確|
|冰狀態用火焰|TC 本地描述與 oppositeElementOnlyClears 相符；C#檢查先造 UI 再 Fire，最後 AF=UI=0|不改；沒有多送雲砧|
|生成索引|原先最低可用索引與3秒冷卻仍可能太早重用|改共享 FIFO，free 末端回收；重生繼續用單調增加 entity id。1–199 索引池不變，舊高索引顯示問題仍須實機驗|
|WHM|原規則有百合20秒戰鬥累積，host漏傳progress|snapshot輸出elapsed/active，host傳lilyTimerMs，啟停納入去重。滿層計時策略未改，仍需實機核對|
|BRD|原規則有Song快照，host/encoder漏SongTimer及SongFlags|傳45秒內剩餘ms、低兩位歌種；歌種1/2/3只具本機收錄 REF enum，非台服實機證據。coda/last-played不捏造|
|EffectResult|E24已有HP/死亡延遲，但還沒送結果封包|只做未接線排程草稿；opcode、格式接受度、逐技能延遲由Claude實機驗證|

九職業對照：PLD忠義 AutoAttack 命中+5 已修；GLA不繼承忠義。MNK三身形107/108/109已送，但鬥氣/功力/震腳模型仍缺。BRD此次補timer/flags，讚美歌加速與coda仍缺。BLM核心元素/MP修正已在現行程式，元素球呈現OPEN。WHM補timer，Freecure與部分狀態仍缺。SCH以太流p2與回MP已存在，脫戰限制、更多消耗技與仙女仍缺。SMN以太流p9低兩位既有，寶石/召喚循環未建。NIN結印、忍氣、風纏未建，維持zeroed，不能宣稱修好。

來源：patch-check.json 固定 a55dd3f；fifo-gauge.patch列7檔；native-numbers.json含EXH/EXD雜湊與選定Action列、Trait445/463；data/original-client/gauge-wire.json classjobs 與 work/lane-gauges/gauge-wire.md 只證明offset/copy，歌種語意另見收錄 FFXIVClientStructs/FFXIV/Client/Game/Gauge/JobGaugeEnums.cs:51–61（只讀行為，未複製來源碼）。歷史 tools/timing_audit.py、data/gauge-rules.json 目前實在 work/lane-timing-audit/tools 與 work/lane-gauge-audit/data。

驗證結果見 checks-results.json、golden-comparison.json、timing-comparison.json、offline-results.json。全部 MEASURED-static 工程檢查；此輪無新增遊戲 MEASURED。黃金樣本預期：戰鬥trace不變，僅host gauge新增欄位、timer/歌種封包與索引順序改變。完整戰鬥trace與純編碼測試分開驗證，不把黃金不變等同用戶端HUD正確。

重跑：prepare.py只讀固定Git提交，寫proposed副本（會覆蓋該可丟棄副本）；在副本套用fifo-gauge.patch後執行run-checks.py、test_fifo_gauge.py、test_effect_result_draft.py。需既有SDK/venv，NuGet.Config清空來源；不要套到主目錄。原始*.local.log/out/tmp/dotnet-home/proposed/before留本機。run-checks --update只更新Codex副本golden，隨後以04基準SHA比較。

合併注意：Claude現正在修改同一路徑，補丁基準不包含那些未提交修改。請先審閱／合併，不能直接覆蓋或把apply-check基準通過當成目前主線可無衝突套用。EffectResult草稿不接線、不送猜測封包。

實際結果：C#專用17項、FIFO/量表18項與排程草稿全通過；三項建置0警告0錯誤；JobSim736/12/26/27均0錯誤且SHA相同；24場舊紀錄summary逐欄完全相同。完整golden後僅補保留既有max=0但value非0的snapshot條件、移除過期註解；該metadata保留修正經final-combat再驗，不重跑不讀Resources欄的完整trace。沒有新增遊戲實測。

交叉審查修正：歌曲 ExpiresAt 屬 CombatWorld，不能減 host tick。已改為 BardSongSnapshot.RemainingMilliseconds(snap.Tick)，新增戰鬥tick900／host tick90000的差異時基測例；final build與C#17、Python18均通過。此host輸出錯誤不在JobSim trace內，因此以專用測例補驗，不以golden相同掩蓋。

已知校時缺口 OPEN：過場／loading hold 期間規則tick停止，但用戶端量表可自行tick；resume epoch尚未穿過host和bridge兩層去重。相同歌曲/資源恢復後可能未重送校時，不能宣稱全程同步。需要Claude在實機決定並驗證resume重送策略；既有Polyglot也有類似缺口。
