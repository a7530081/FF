# 曉月 69987 兩個效果及同步

**離線重播通過，預設關閉。** 兩種順序、四次效果確認、792 項檢查、452 次拒絕。實際效果與計數關係仍 OPEN。

候選場景 17、18 的 PC2 播 2706、2707，PC7、14 寫 ALIS／ALPH_CHECKED，PC11、18 同步。20、24 同名對話沒有寫入。需宿主另證當次可見、派送及同步前後計數。不能由 QuestEffect 60、61 推定效果值。場景分派、位元與計數關係及 EOBJECT0 至 2 的啟用仍 OPEN，未提高領獎總數。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/ew-base/69987-effects/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
