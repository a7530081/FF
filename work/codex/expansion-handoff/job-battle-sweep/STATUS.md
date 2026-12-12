# 職業戰鬥 47 條路線共用副本驗證

MEASURED　基準 e9653a86。根目錄執行 `py -3 -B work/codex/expansion-handoff/job-battle-sweep/verify.py`。完整試套次序與 LF SHA-256 見 [verified.json 的 stack](verified.json)，37 份修補，另用 job-battle-steps/rule.py 的 protect 建立離線守衛投影。所有提案預設關閉。

以 job-battle-steps 的 47 個任務編號逐筆對照，23 條直接離場與 24 條返區無重複也無遺漏。每一條先送往不適用的處理方法，確認不能以直接離場跳過返區，或把直接離場誤記成待返區。共 600 項檢查，47 次錯誤分流拒絕，27 次錯誤交付拒絕，40 次後續互動與 47 次回報。逐筆見 proof 的 returnRequired、route、steps、report。

INFERRED　條件同 [直接離場](../job-release-sweep/STATUS.md) 及 [返區](../job-return-complete/STATUS.md)。每條在同一程式副本中使用獨立合成角色檔，67553 從取物起測，68098 包含戰前交易，其餘從戰鬥段起測。沒有把之前各批數字累加。

OPEN　未測同角色跨任務連玩、自然職業資格、事件來源、客戶端或實際戰鬥。宿主必須獨立提供成功證據，不能只依結果類型推進。此清單僅供離線重播與審查。
