# 靜語莊園現版尾王

尾王名 422 只有一個舊版生成點 3632938。現版區域 1040 的 16 筆海外觀測全部指 Base 14504；4 筆離舊點不到 1 公尺，最近 0.536 公尺。16 筆是觀測次數，無法由聚合資料推定場次數。原版區域觀測的可走動座標散布至 27.8 公尺。TC BNpcBase 六個原生欄值與前端模型表均支持沿用模型 18、裝備 429 和縮放 1.8。舊 Base 255 保存在 legacyBNpcBase，groupKey 保留讓既有 pack 可解析。actor Base 的替換屬 INFERRED。

先套 cfc-6.patch 與 result-rule.patch，再於獨立副本用 git apply --check --ignore-space-change 核對 modern-binding.patch，然後用相同參數去掉 --check 套用。build.py 讀取既有 17 場重建與觀測資料並重產修補，verify.py 使用 round2-duties 獨立副本驗證套用。主線基準 c7c326c；後續工作提交均只在 work/codex。

實測離線 FieldTerritory 登記區域及投影地板後產生 89 個敵人，僅一個同名尾王。其位置 [-17.55,17.000015,-0.0153]、Base 14504、實例 3632938 均已核對。用這個實例的名稱送入實際 DutySession，套用 DutyQuestResults 後 66337 階段 2 到 3；重送、錯區與離場後均拒絕。測試索引只列 CFC6，任務定義由原資料取出單列；沒有宣稱完整通關或正式可承接。

正式入場仍須由 Claude Code 先整合受保護的任務規則路徑。c7c326c 的正式可玩清單無 66337，definitions-e25d 其第 2、3 階段皆 instance-entry，均未設 dutyClearCfcId；既有 RunService.Quests.cs 的 DutyCleared 會接受這兩段上的同一 CFC。孤立測試已證明結果規則能拒收第 3 階段，但直接登錄正式索引會先暴露舊行為。需同場量測尾王擊倒與勝利、離場和第 3 階段的戶外回報。此層僅修正遭遇資料與場次資料。
