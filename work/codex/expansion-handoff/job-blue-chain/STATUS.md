# 青魔道士 26 件連續重播

MEASURED　基準 982ebfe1，執行 `py -3 -B -X utf8 work/codex/expansion-handoff/job-blue-chain/verify.py`。先套 job-blue-duty 堆疊，再試套 [chain.patch](chain.patch)，LF SHA-256 97ecb0ba38aa9df358cfe9b24a85cc3c474897f5d8c2a59604dcf8467ec6b461。沿用預設關閉的 EnableBlueQuestProgress。詳見 [verified.json](verified.json) 的 chain 及 direct。

同一測試角色從 68728、68729 走到 70314。後續 24 件都先驗上一件完成，四個副本節點不再補入同職前置。僅補外部前置 67783、68612、69318 和最初 70058。共 379 項，新增 15 件，含 69527 由片段升為完整條件重播。

- 69527 第 2 段要求兩人，逐人記錄，拒絕重談及提前推進。第 4 段交易 2003047。70310 用合成跟隨證據驗三段，70311 驗連續張望。
- 69527 至 69529 用 REWARD_AOZ_ACTION_001，各對 183、193、197。70313 有 LV80 參數 192，場景 0 未見 IsReward，sceneCheck 為 false。INFERRED　保守要求宿主確認 192，原版是否必須仍 OPEN。
- OPEN　等級、技能習得、跟隨、實例與戰鬥證據是合成輸入。未驗自然升級、實際通關、選職、前端或實機。主程式未修改。
