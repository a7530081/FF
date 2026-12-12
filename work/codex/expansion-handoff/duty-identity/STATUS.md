# 副本首領欄位和同區觀察

**結論** 73 個副本都缺少既有產生器要求的區域遭遇檔。R10 另有 230 組可核對的候選身分，191 組能同時對上全球 7.3 時期的參考和本機同區觀察，涵蓋 55 場。另 26 組只有後版參考和本機觀察相符，13 組沒有同區的相同配對。**已證明的生成位置為 0。** 查詢預設關閉，沒有配置敵人、選定最終首領或推進任務。

[73 場逐筆清單](candidates.md)　[候選、原生表列位移和 R10 行號](verified.json)　[入口及啟用設定](../../reference/r10-duty-settings/STATUS.md)

## 為何欄位是空的

- **MEASURED-static** `c7c326c` 的 work/lane-duty/tools/build_duties.py 第 382–410 行只從 data/original-client/spawns/encounters/ 下相應區域的 ambient 與 points 產生敵群。第 413–419 行另列觀察資料。第 270–280 行的五個預設 CFC 不在這 73 場。第 577–588 行對其他副本還要求名稱候選和非空的同名擺位。該版及 f850f82 都只有 29 個數字區域檔，與這 73 區交集為零。
- 既有提案共 2,092 筆同區觀察，含 1,311 個 BNpcName 和 1,802 個 BNpcBase。逐筆重查台服表的名稱、模型編號和 Rank，並比對 R10 的 legacy/r6/catalog/data/rows。單是模型 480 就出現在 240 個不同名稱的記錄中。禁止由相同模型、名稱或觀察中心點直接配置。
- R10 的 legacy/r6/encounters/data/cfc_evidence.jsonl.gz 逐場核對 CFC、台服名稱、區域和內容編號。只採同 CFC 的正整數名稱與 primary_oid_candidate，排除 4 筆其他群組和 1 筆不完整配對。依 CFC、名稱、實體編號去重，再核對本機同區觀察、BNpcName 和 BNpcBase。不同快照共用來源，不能當成多次實測。全部 73 場的圖層啟用及完整戰鬥行為未驗，實機通關數皆為零。
- **INFERRED** 既有工具把 InstanceContent 欄 13 的值當成 BNpcName 搜尋。23 個非空候選中，3 個只對上一個觀察實體編號、18 個對上多個、2 個沒有同名觀察。再交叉核對後，20 個有唯一 7.3 時期的相符候選、279 只有後版、611 和 656 沒有相符候選。這項比對不能確立欄 13 的正式語義。

## 蒼天兩場

|副本|已核對|保留限制|
|---|---|---|
|38 蒼天聖戰 魔科學研究所|區域 1110，InstanceContent 38。原生文字 8604 指名至尊無影，名稱 3823。R10 戰鬥索引第 38 行與同區觀察對上 BNpcBase 15783，模型 1047。|同名 9020 使用共用模型 480，BNpcBase 3823 則是模型 1359。不能把名稱編號當實體編號。|
|90 圓桌騎士殲滅戰|區域 437，內容 20035，欄 13 為 0。ContentFinderConditionTransient 第 90 列提到托爾丹七世和騎神。R10 的第 91 行原始描述位元組與本機一致。同區有騎神托爾丹 3632 的 4211 和 4228。|戰鬥索引第 88 行只有後版對到 4211、模型 1067，4228 是模型 480。兩者都不進 7.3 查詢。|

## 交接與下一步

1. 執行 `py -3 -B -X utf8 work/codex/expansion-handoff/duty-identity/verify.py`。基準 f850f82，隔離套用 [identity.patch](identity.patch)。只新增 tools/duty-candidate-review 下的 identity.py、identities.json。5,065 項合成檢查通過。has_reference 只比較五個欄位，回傳真也只供身分審查。
2. R10 的 modules/enemies/data/spawn_candidates.jsonl.gz 共 12,683 行，這批區域僅 293 命中 32 行。第 9190–9221 行均為 s1fa_2，nonpop 為 1，台服實機驗證為 0。對應到的四組名稱和實體編號都可在 CFC 60 的同區觀察找到，不能直接視為生成點。
3. **OPEN** 下一步核對 293 的 32 個 instance_id 能否在自有圖層找到，確認不同版面、啟用條件及召喚事件。38、90 另缺直接擺位、觸發相位和死亡至勝利的實際來源。
