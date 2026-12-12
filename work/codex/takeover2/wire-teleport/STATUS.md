# 第四波傳送入口

MEASURED　以 a071209f 的七個掛接點為準。本提案只修 HOOKS.md 和對應的插入腳本，未直接套用。F1、F3 遇 ImportError 回到未載入，F2、F4 先判空再查開關。插入多行時沿用目標檔的換行。在記憶體重建兩份 Python 的 LF 與 CRLF 版本後解析語法，沒有匯入原線程式。

OPEN　仍需整合者另行確認模組缺失時的執行行為、拒絕提示與來源區。OF_E27_TELEPORT 保持未設。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/wire-teleport/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
