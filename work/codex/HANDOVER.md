# 2026-12-12 任務 26 交接

**範圍 A。** Claude Code 是主程式、測試與實機的寫入者。Codex 只交 work/codex 提案，這批整合數為零。任務 25 接續點見 [PROGRESS](PROGRESS.md)。

## MEASURED　接手快照

- 依 origin/claude/handbook ee2b389e。第 0 步 main 與 origin/main 都在 c8be4ac6。Claude Code 最近一筆 src 提交 b6b1cf8f，第二波 6ab75b63、第一波 f353b0fe 是支線交回。工作樹中的 E27 戰鬥、任務交付、站點、腳本、測試及說明仍在變動。沒有清理或提交他人修改。
- 只有第二波摘要。第一波 23 條已交回，第一、三、四、五波各類判定仍 OPEN。沒有 arr-quest-status-v2.json。舊表 521 件，189 等實機，332 OPEN。
- [第二波索引](takeover2/wave2/STATUS.md) 至 95e2d89a。55 條判定中 34 條原列可整合、10 條先修、1 條擱置、10 條僅審查。11 條缺完整複查，含水晶、陸行鳥與傳送。舊狀態保留。十條先修的替代或補充修補共 80 個不同新增檔。商店另補 runner，須以 Claude Code 定稿重產，維持 HOLD。
- 208 筆空名目標移出派生清單，666 次有效引用沒有斷鏈。房屋排除根目錄 patch.diff。四條採集生產線 52 件未新增啟用。三條 open 純資料版不附原程式。城內傳送 302 組跨區，來源區真值待量測。
- [副本入口](takeover2/xrev-markers/STATUS.md) 在攜帶版的 74 份中替換 25 份，150 份 JSON 已靜態核對。不得扁平化 CFC 60，見 [Checks.cs](expansion-handoff/Checks.cs#L197)。蒼天 67881 序列 8，與新生 65899 的空序列不同。正式宿主綁定 OPEN。五版合編見 [172 份順序](expansion-handoff/e27-service-order/apply-order.md)，不代表遊戲能啟用。
- 65589 已由第三波部分處理，此處不重做。[66241](takeover2/quest-66241/STATUS.md) 逐欄比對 1525 欄、十件後續，未登記。至 7f38cdb8，BTN、FSH 三支工具已加匯入保護及重算雜湊。

## OPEN　驗收與決策

- [三城下一場](takeover2/cities/STATUS.md) 各十站。16 主表、5 有試驗檔、9 未列。65856 有檔但 prompt 不放行，段 3 缺場景。工作樹試驗資料尚未提交，舊版遠端缺檔時不可用舊結果冒充新結論。只在擁有者在場時驗。3 級交件前至少 110/300，交件 190 才能升 4 級。
- 等擁有者決定生產與採集的職業類別、等級經驗和入會解鎖。WVR、MIN、FSH 六個候選暫不登記。八人討伐維持原規則。未指定實機時間，不代操作。
- 本輪只執行自寫靜態核對和修補試套檢查。未跑原線程式、未建置主樹、未碰存檔。其他複查缺件、ALC 原測試、FSH 場景對應、實機能力及後續各波整合仍需 Claude Code 確認。
