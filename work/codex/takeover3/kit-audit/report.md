# 6B 職業資料核對

21 條線的 129 份 JSON 已通過隔離套用與逐檔驗證。766 筆技能引用的來源 ID 及名稱符合本機 TC Action，651 筆技能清單的名稱與等級符合原表。這些是跨線逐列計數，含 Tier A/B 重疊。沒有安裝職業、套用共用 hook、跑 .NET 或開啟任何服務。

inventory.json 逐職業列出來源修補、SHA-256、資料檔、另外處理的四支可攜工具與排除的 111 個其他檔案，並附各分段起訖和數量。PLD 使用 FINAL/kit-PLD.patch，其餘直接讀各線修補。未執行任何 lane 產生器。

## 九項審查

|職業|已核對或修正|仍為 OPEN|
|---|---|---|
|WAR|TC Status 3901 為原初的怒震預備。generated/war/actions.json 36925 的 Lv100 解析值是 780，有對應 potency 綁定。|暴擊、坦克 AI、Inner Release 倍率與範圍閾值未驗。|
|GNB|16162 已有 levelBindings，Lv93 為 380，Lv94 至 100 為 460。|整合時 H1–H4 與 D1/D2 要一起驗證，H1 和 RDM H4 共用。|
|WHM|Action 25860 表名為大神聖，技能資料名稱正確。原文特性描述另寫豪聖，保留來源文字。|E28WhmKit.Apply 會先改 catalog 才驗證，須在程式整合前做完整預驗或複本回復。移除測試中的空斷言，補失敗後狀態不變測試。|
|SCH|直接由 Action 驗 48 筆名稱、等級、詠唱及重施時間，Trait 17 筆名稱與等級一致。abilities.json 註明蠱毒法 potency 1 只供引擎相容。|隊伍治療與減傷未驗。和 rotation-ACN 的接線不可一起生效。|
|NIN|獨立工具修補改由 REPO 相鄰資料夾推導表格位置，保留 --sheets。build-manifest 九個雜湊皆通過。|D1–D7 手動合併 c5-shb-jobs，勿直接覆蓋。E1、E2 待整合。|
|RPR|curated/rpr.json 註明 24 個 draftPool 項目只為滿足載入器，不提供抽選。|需核對引擎沒有 offer 路徑，另查舊 rotations/rpr.json 的 24399、24400 對調。|
|VPR|34606–7 為 180→200，34608–9 為 280→300，門檻 Lv74。34610–13 為 320→340，門檻 Lv84。既有八項均有 levelBindings，工具驗證門檻前一級到 Lv100。|實際輸出與開場未驗。|
|MCH|HOOKS.md 第 2 節實列 Casting 2、Kit 4、GameplayKeys 1，共 7 處引擎修改。第 1 節另有 4 份資料與 1 處 manifest。|READY 的 9 處無對應清單。ClassJob 31 仍待正式接線。|
|SMN|表名為超毀滅（7426）。獨立工具修補去除硬編 EXD 路徑。|先完成 ACN，D2 在 SCH 後。寵物、地面區域與鎖定模式 Lv100 仍待驗。|

靜態程式核對依據為 src/Reimagined.Runs/JobData.cs 第 69–73、236–251 行的 LevelTable 與 SetLevelValues，src/Reimagined.Combat/Kit.cs 第 18 行依等級取值，Casting.cs 第 281 行將數值帶入 potency。GNB、VPR 已有此資料路徑，未另加重複綁定。威力數值取自本機 generated 的描述解析欄位，沒有用戰鬥記錄驗算。

## 分段口徑與重跑

PLD 的實際 spec 為 22 段，DNC 有 17 特性。NIN 資料的兩份 spec 分別為 ROG 6 與 NIN 25 段，合併表 31 段。SMN 的 spec 為 36 段，curated 的 strategyBrackets 為 24 段。工具按每份 spec 和職業分開檢查連續性，四個負例涵蓋缺口、重疊、倒序和超過 Lv100。等級同步、開場、實際運作及超過 Lv50 的成長路徑仍待驗證。

儲存庫根目錄執行以下命令。產生器只寫本目錄的清單與 work/e27/suite/tmp/kit6b-codex/patches，工具修補位於其 tools 子目錄，不會納入下列資料清單。需要時用 E27_EXD 指定 TC 表格。Windows 下應保留 LF，尤其 NIN 的九個檔案。

```powershell
$py = 'work/original-client-study/venv/Scripts/python.exe'
$tool = 'work/codex/takeover3/kit-audit/prepare.py'
& $py -I -B -X utf8 $tool
if ($LASTEXITCODE -ne 0) { throw '資料驗證失敗' }
$files = (Get-ChildItem work/e27/suite/tmp/kit6b-codex/patches/kit-*.patch).FullName
git -c core.autocrlf=false apply --check --whitespace=error $files
```

實際驗證曾以 git apply --directory 在專用暫存副本套用所有 21 份資料及 4 份工具修補，並以 prepare.py --tree <副本根目錄> 重讀 129 檔逐位元組比對。四個工具僅驗證語法及可套用性。整合後可使用 --tree . 檢查現有資料。未改共用忽略規則、套用順序或角色存檔。
