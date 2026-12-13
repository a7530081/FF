# 6A 七線遭遇資料核對

七條線皆為預設關閉的資料。沒有修改原 lane、主樹、登記或開關。以下結果限於獨立副本，未啟動遊戲或服務。

## 套用

在儲存庫根目錄以本機 Python -I -B -X utf8 執行 work/codex/takeover3/enc-audit/prepare.py。它從 work/e27/lanes 的七份新增檔修補產生 170 個唯一檔案的七份新修補，輸出於 work/e27/suite/tmp/enc6a-codex/patches。命令本身不套用修補。enc-arr-qb/portable.py 與 enc-x2-d1/portable.py 是兩條修正線的轉換模組。

整合者先處理共用 .gitignore 的 encounters JSON 例外。建議 .gitattributes 為 data/original-client/encounters/**/*.json 指定 text eol=lf。預設 Windows git apply 使 x2-d2 出現 CRLF 及 SHA-256 不符，保留原驗證標準。以下以每次命令的 Git 設定確保 LF，未改全域設定。

```powershell
$folder = 'work/e27/suite/tmp/enc6a-codex/patches'
$lanes = 'enc-arr-qb','enc-arr-d1','enc-arr-d2','enc-arr-d3','enc-arr-d4','enc-x2-d1','enc-x2-d2'
$patches = $lanes | ForEach-Object { Join-Path $folder "$_.patch" }
git -c core.autocrlf=false apply --check --whitespace=error $patches
if ($LASTEXITCODE -ne 0) { throw '套用檢查失敗' }
git -c core.autocrlf=false apply --whitespace=error $patches
```

七份已用 git apply --check 核對當時的工作樹，再用 --directory 定位至獨立暫存副本實套。勿再套原版。d2 移除 enc-12.json，同步調整 index.json、檢查器清單及施法秒數負例。加驗 d2 目錄不得有 enc-12.json。樵鳴洞只保留 d3/cfc-12.json。

## 驗證

使用本機 Python -I -B -X utf8。E27_EXD、E28_TABLES 指向本機 named_tables/exd。隔離副本複製所需表格讀取器、靜態 Action.yml 與生成點資料。d4 以 --root 指向主樹唯讀參考、--data 指向暫存副本，測試用 E28_ROOT 與 E28_DATA。QB 以 E28_ARR_QB_ROOT 指向唯讀來源。整合後可直接以主樹為根目錄按下表執行。測試檔位於各自的 tests/E28Enc... 目錄。

|線|檢查器與參數|結果|
|---|---|---|
|enc-arr-qb|tools/quest-battles/e28_arr_qb/check_e28_arr_qb.py --selftest|99 份戰鬥零錯，負例通過|
|enc-arr-d1|tools/e28/check_enc_arr_d1.py|248 名稱、47 技能，test_enc_arr_d1.py 9 項|
|enc-arr-d2|tools/e28/check_enc_arr_d2.py --selftest|剩 CFC 1、6、57，7 個變異，test_enc_arr_d2.py 2 項|
|enc-arr-d3|tools/e28/enc_arr_d3/check_enc_arr_d3.py --selftest|5 檔、8 個變異，test_enc_arr_d3.py 2 項|
|enc-arr-d4|tools/e28/check_enc_arr_d4.py --selftest|9 場、16 個變異，test_enc_arr_d4.py 6 項|
|enc-x2-d1|tools/e27/check_enc_x2_d1.py|9 檔，test_check_enc_x2_d1.py 9 項|
|enc-x2-d2|tools/e28/enc_x2_d2/check_enc_x2_d2.py --selftest|零錯、7 個變異，test_enc_x2_d2.py 2 項|

QB 來源標籤改為 named_tables/exd，產生器與檢查器皆不再寫入個人路徑。驗證時主樹尚無預設 enemy-bindings.json，故執行 tools/quest-battles/e28_arr_qb/build_e28_arr_qb.py --bindings work/e27/lanes/blk-qb-enemies/stage/data/original-client/quest-battles/blk-qb-enemies/enemy-bindings.json --out <專屬暫存目錄>。輸出的 data/original-client/encounters/e28-arr-qb 共 99 份戰鬥與一份索引，逐位元組與修補一致。打包前需留意原 lane stage 在新環境的可用性。

## OPEN

QB 的 46 名頭目 HP、23 名只有自動攻擊的頭目與推定波次，還有 x2-d1 的 CFC 21、23、25 尾王以及 25 生成點均未補證。所有線的實機觸發、傷害、勝利與離場仍待驗證。
