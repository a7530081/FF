# 68089 停用時不留回執

在獨立副本套用 multi-talk-handoff/dispatch.patch、68089-replay/bridge.patch 及原依賴後追加 off-guard.patch。兩個入口先檢查開關再進入 store.Mutate，維持預設關閉。以本目錄 verify.py 重建隔離測試。

合成重播 291 項檢查，包含 20 次停用保護呼叫，核對版本、回執、落盤位元組與時間，啟用後原操作可重用。另驗證 84 項反例、進度至 255、獎勵差額 7500 與後續 68498。詳見 verified.json。此結論只涵蓋兩個入口，實機與主程式註冊 OPEN。
