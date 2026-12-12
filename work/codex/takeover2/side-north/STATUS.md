# side-north 北部支線

選用純資料替代版，預設關閉。112 檔中只保留 100 份 JSON，排除含機器預設路徑的建置器、pipeline 和原測試。整合次序接在 side-shroud 後、side-lanoscea 前。不得據此直接合併到 playable.json。

- 91 筆清冊對照同批 sheet-snapshot 的名稱、等級與前置。76 份定義中 55 份擱置，21 份有登記候選與場景，另外 15 筆由其他線負責。
- 基準 playable.json 僅能證明 7 筆沒有缺少的前置 ID，分別為 66454、66465、66470、66526、66528、66846、66957。其他 14 筆逐項列在 verified.json 的 missingPrerequisites。未驗證角色完成紀錄或實際可接。
- 66470、66532、66957 尚需 OF_QUEST_ALLOW_HANDOVER，維持關閉。原 check_defs.py 與 test_check_defs.py 未執行，待整合者移除路徑預設後另行複驗。原生資料逐筆比對和實機仍待確認。

## 離線複驗

依 a071209f 的 WAVE4-SUMMARY、該線 REVIEW 和原補丁核對。此包與原補丁二選一。於本目錄執行 `py -3 -I -B verify.py`，唯讀重算後比對產物，再從儲存庫根目錄用 `git apply --check work/codex/takeover2/side-north/replacement.patch`。未套用、未啟動任何服務。

replacement.patch 的 SHA-256（LF）為 `e662adbde06760f2907e80ab8fd836ac2872a54c25ac20b347040b4b2c164e76`。
