# 五版副本與交件合併核對

**主線 6acba15 上 17 份修補依序套用成功，13 組離線重播共 25,365 項檢查通過。** 同一份隔離組件載入 5,239 筆任務，含 6c366f6 主線變更。全數為預設停用提案。數字包含各層既有檢查，不能再與單項相加。

執行 `py -3 -B -X utf8 work/codex/expansion-handoff/contact-batch/verify.py`。[順序、修補雜湊與逐組結果](verified.json)依 work/codex 相對路徑列出。沿用[第一批](../duty-batch/STATUS.md)的換行處理、獨立角色與前八組測試，Python 修補只檢查套用。各組 C# 結果和原先重播逐欄比對，僅 70284 增加四次重開後的物品品質與數量檢查。

## Claude Code 整合順序

|情境|使用條件|
|---|---|
|副本與實體入口|沿[原範圍](../duty-batch/coverage.md)逐階段驗證。只有宿主確認經由現場入口才檢查 [PhysicalDuty](../duty-physical-entry/STATUS.md)。73 場的 76 筆入口關聯有 75 筆能用 Level，未列者不能冒用別處位置。開放訊息不代表進入或勝利。|
|雙場與末項目標|同一次接取，兩場不同實例。第一場若有可靠末項目標，另走[配對目標驗證](../duty-paired-evidence/STATUS.md)。缺證據不得降級通過。|
|直接領獎|改用 [QualityDutyReward](../duty-reward-quality/STATUS.md)。42 件可走 74 條獎勵路徑，另七件續拒。舊入口只留作對照，重現 13 個選項品質遺失。70284 的 39872、39873、39874 各兩件高品質，5825 三件普通品質。|
|另有交談|[四件接取到下一站](../contact-complete/STATUS.md)另核對接取身分和交談收據。沿用 [SettleContact](../contact-settlement/STATUS.md)，不得靠一般領獎繞過收件者。69985 保持未交付。|

**OPEN** 實際場景、選項、進出、正式戰果、死亡紀錄、重連時保存證據與客戶端顯示。所有輸入都是隔離副本的合成資料。這次未註冊事件，也未對原有存檔補發任何物品。
