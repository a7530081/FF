# 五版 40 件副本主線

**離線重播通過，預設關閉。** 70 份提案、46 組、41,632 項檢查。與前次 42 組結果一致，新增四件曉月。

[五版 62 件與 73 場](quests.md)使用同一份 f441f23 的獨立副本。40 件有條件式整段重播，11 件只驗末段，11 件仍缺證。另 675 站不計入。5,239 件提案未註冊，8 件計數投影只在測試副本使用。

比對[前一批 36 件](../thirty-six-journeys/STATUS.md)的前 64 份修補雜湊、42 組輸出摘要及逐件狀態。新增 2,006 個檢查。三答的[拂曉出征](../../ew-base/69913-service/STATUS.md)、四選的[燃燒的天空](../../ew-base/69945-service/STATUS.md)、[追尋阿珠達雅的蹤跡](../../ew-base/70128-service/STATUS.md)、兩答的[風的領域](../../ew-base/70133-service/STATUS.md)各計一件。宿主傳入的成功證據均為合成，場景及實際勝利未驗。

[神之門](../../ew-base/69931-intro/STATUS.md)維持末段驗證。兩人位置極近，第三段等待成功至第四段仍缺依據。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/forty-journeys/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
