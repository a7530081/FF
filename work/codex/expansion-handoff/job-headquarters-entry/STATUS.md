# 69609 夜遊魂總部入口

MEASURED　基準 a210bd5b。在 job-planner-interview/interview.patch 後試套 [entry.patch](entry.patch)。根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-headquarters-entry/verify.py` 和同目錄的 rollup.py。預設關閉，未登記。

- 第 2 段槽 2 與第 3 段槽 8 均為夜遊魂成員 1036632。位置 8777001 在區域 131。
- 第 3 段槽 5 為區域事件 5020000。IsAcceptEvent 指令 71–89 核對玩家、區域 971 與第一旗標。8792120 為 Type 51 標記，非 NPC 位置。IsTodoChecked 與 GetTodoArgs 均讀 UI8AH。
- 場景 4、10、12 均有入內確認和取消分支。[逐段資料](verified.json)

INFERRED　宿主需提供同角色、同次、不同操作的同意與到達紀錄。第 3 段只接受到達結果，不能重複點人推進。三個候選分別從第 1 段夾具起跑，經兩次對話與重開至 255 待回報。96 項合成檢查、63 次拒絕。原 240 段缺規則階段剩 5。

OPEN　候選實際派發順序、換區與計數同步、回報和實機未驗。未設定固定場景，無宿主確認時不推進。
